import os, json, subprocess
import numpy as np
from faster_whisper import WhisperModel

os.makedirs("audio_v1", exist_ok=True)
SR = 48000

CHUNKS = [
    ("ep8-01",      "tts_audio/ep8-01.mp3"),
    ("ep8-02",      "tts_audio/ep8v2-02.mp3"),
    ("ep8-03",      "tts_audio/ep8-03.mp3"),
    ("ep8-04",      "tts_audio/ep8-04-trim.mp3"),
    ("ep8-05",      "tts_audio/ep8-05.mp3"),
    ("ep8-06",      "tts_audio/ep8v2-06.mp3"),
    ("ep8-07",      "tts_audio/ep8v2-07.mp3"),
    ("ep8-08",      "tts_audio/ep8-08.mp3"),
    ("ep8-09",      "tts_audio/ep8-09.mp3"),
    ("ep8-10",      "tts_audio/ep8-10.mp3"),
    ("ep8-11",      "tts_audio/ep8-11-trim.mp3"),
    ("ep8-12",      "tts_audio/ep8-12-trim.mp3"),
]

TEMPO_MAP = {
    "ep8-08": 1.04,
    "ep8-09": 1.05,
    "ep8-12": 1.03,
}

TIGHT_PAUSE_CIDS = {"ep8-03", "ep8-06", "ep8-07", "ep8-08", "ep8-09", "ep8-10", "ep8-12"}

def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def compress_long_pauses(sig, sr=48000, thresh=0.012, min_pause_s=0.40, target_pause_s=0.22):
    win = int(0.02 * sr)
    n_frames = len(sig) // win
    rms = np.array([np.sqrt(np.mean(sig[i*win:(i+1)*win]**2)) for i in range(n_frames)])
    silent = rms < thresh
    out = []
    i = 0
    while i < n_frames:
        if silent[i]:
            j = i
            while j < n_frames and silent[j]:
                j += 1
            dur_s = (j - i) * 0.02
            if dur_s >= min_pause_s and i > 0 and j < n_frames:
                keep_frames = max(1, int(target_pause_s / 0.02))
                half = keep_frames // 2
                out.append(sig[i*win : (i+half)*win])
                out.append(sig[(j-(keep_frames-half))*win : j*win])
            else:
                out.append(sig[i*win : j*win])
            i = j
        else:
            j = i
            while j < n_frames and not silent[j]:
                j += 1
            out.append(sig[i*win : j*win])
            i = j
    if n_frames * win < len(sig):
        out.append(sig[n_frames*win:])
    return np.concatenate(out).astype(np.float32)

rng = np.random.default_rng(8808)
model = WhisperModel("small", device="cpu", compute_type="int8")

chunk_wavs = []
asr_all = {}
cum_t = 0.0
GAP = 0.30

for cid, src in CHUNKS:
    wav_clean = f"audio_v1/{cid}_clean.wav"
    tempo = TEMPO_MAP.get(cid, 1.0)
    tempo_filter = f"atempo={tempo:.3f}," if tempo != 1.0 else ""
    af = f"{tempo_filter}highpass=f=70,loudnorm=I=-16.0:TP=-1.5:LRA=11"
    tmp_w = f"audio_v1/{cid}_tmp.wav"
    run(["ffmpeg", "-y", "-i", src, "-af", af, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", tmp_w])

    if cid in TIGHT_PAUSE_CIDS:
        raw_b = subprocess.check_output(["ffmpeg","-v","error","-i",tmp_w,"-f","f32le","-acodec","pcm_f32le","-ar",str(SR),"-ac","1","pipe:1"])
        s_comp = compress_long_pauses(np.frombuffer(raw_b, dtype=np.float32), SR, min_pause_s=0.40, target_pause_s=0.22)
        p_raw = f"audio_v1/{cid}_c.f32"
        s_comp.tofile(p_raw)
        run(["ffmpeg","-y","-f","f32le","-ar",str(SR),"-ac","1","-i",p_raw,"-c:a","pcm_s16le",wav_clean])
        os.remove(p_raw)
    else:
        os.replace(tmp_w, wav_clean)

    dur = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",wav_clean], text=True).strip())
    segs, _ = model.transcribe(wav_clean, language="fa", vad_filter=False)
    seg_list = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()} for s in segs]
    asr_all[cid] = {"offset": round(cum_t, 3), "duration": round(dur, 3), "segments": seg_list}
    print(f"  READY {cid}: offset={cum_t:.2f}s, dur={dur:.2f}s, tempo={tempo}", flush=True)
    chunk_wavs.append(wav_clean)
    cum_t += dur + GAP

with open("asr_ep8.json", "w", encoding="utf-8") as f:
    json.dump(asr_all, f, ensure_ascii=False, indent=2)

# Concatenate clean voice track
silence_wav = "audio_v1/gap.wav"
run(["ffmpeg","-y","-f","lavfi","-i",f"anullsrc=r={SR}:cl=mono","-t",str(GAP),"-c:a","pcm_s16le",silence_wav])
concat_list = "audio_v1/concat.txt"
with open(concat_list, "w") as f:
    for i, w in enumerate(chunk_wavs):
        f.write(f"file '{os.path.abspath(w)}'\n")
        if i < len(chunk_wavs) - 1:
            f.write(f"file '{os.path.abspath(silence_wav)}'\n")
voice_full = "audio_v1/voice_full.wav"
run(["ffmpeg","-y","-f","concat","-safe","0","-i",concat_list,"-c:a","pcm_s16le",voice_full])

v_dur = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",voice_full], text=True).strip())
print(f"Voice v1 duration: {v_dur:.2f}s ({int(v_dur//60):02d}:{int(v_dur%60):02d})")

# Mix SFX + subtle dark winter BGM
N = int(round((v_dur + 1.5) * SR))
raw_v = subprocess.check_output(["ffmpeg","-v","error","-i",voice_full,"-f","f32le","-acodec","pcm_f32le","-ar",str(SR),"-ac","1","pipe:1"])
voice = np.frombuffer(raw_v, dtype=np.float32)
mix_L = np.zeros(N, dtype=np.float32)
mix_R = np.zeros(N, dtype=np.float32)
mix_L[:len(voice)] += voice
mix_R[:len(voice)] += voice

def lp(x, k):
    kern = np.ones(max(3, int(k)), dtype=np.float32) / max(3, int(k))
    return np.convolve(x, kern, mode="same")

def env_fade(ln, fi=0.05, fo=0.15):
    e = np.ones(ln, dtype=np.float32)
    ni, no = min(int(fi*SR), ln//2), min(int(fo*SR), ln//2)
    if ni > 0: e[:ni] = np.linspace(0, 1, ni)
    if no > 0: e[-no:] = np.linspace(1, 0, no)
    return e

def add_sfx(t0, sig, gain=1.0, pan=0.0):
    i0 = int(t0 * SR)
    if i0 < 0 or i0 >= N: return
    L = min(len(sig), N - i0)
    if L <= 0: return
    gL = gain * (1.0 - max(0.0, pan)*0.5)
    gR = gain * (1.0 + min(0.0, pan)*0.5)
    mix_L[i0:i0+L] += sig[:L] * gL
    mix_R[i0:i0+L] += sig[:L] * gR

# 1) Dark winter ambient BGM (dynamic curve)
t = np.arange(N, dtype=np.float32) / SR
bgm = (
    0.45 * np.sin(2*np.pi*61.74*t + 0.25*np.sin(2*np.pi*0.08*t)) +
    0.28 * np.sin(2*np.pi*92.50*t + 0.15*np.sin(2*np.pi*0.05*t)) +
    0.14 * np.sin(2*np.pi*123.47*t) * (0.5 + 0.5*np.sin(2*np.pi*0.13*t))
).astype(np.float32)
bgm_env = np.ones(N, dtype=np.float32) * 0.040
t_conf = asr_all["ep8-03"]["offset"]
t_raid = asr_all["ep8-07"]["offset"] + 12.0
t_raid_end = asr_all["ep8-09"]["offset"] + asr_all["ep8-09"]["duration"]
t_twist = asr_all["ep8-10"]["offset"] + 15.0
bgm_env[int(t_conf*SR):int(asr_all["ep8-05"]["offset"]*SR)] = 0.050
bgm_env[int(t_raid*SR):int(t_raid_end*SR)] = 0.062
bgm_env[int(t_twist*SR):] = 0.072
bgm_env = lp(bgm_env, 12000)
bgm_env[-int(1.4*SR):] *= np.linspace(1.0, 0.0, int(1.4*SR))
mix_L += bgm * bgm_env
mix_R += bgm * bgm_env * 0.96

# 2) Winter wind generator
def make_wind(dur):
    ln = int(dur * SR)
    w = rng.standard_normal(ln).astype(np.float32)
    w = lp(w, 60) - lp(w, 460)
    tt = np.arange(ln, dtype=np.float32) / SR
    mod = 0.65 + 0.35 * np.sin(2*np.pi*0.20*tt + 0.5)
    return (w * mod * env_fade(ln, 0.8, 1.0)).astype(np.float32)

# Outdoor wind: dawn drive (ep8-01), stealth raid (ep8-07..09), faint muffled wind indoors
add_sfx(0.0, make_wind(asr_all["ep8-01"]["duration"] + 1.0), gain=0.18)
add_sfx(asr_all["ep8-02"]["offset"], make_wind(asr_all["ep8-06"]["offset"] + asr_all["ep8-06"]["duration"] - asr_all["ep8-02"]["offset"]), gain=0.055)
add_sfx(t_raid, make_wind(t_raid_end - t_raid + 0.5), gain=0.22)
add_sfx(asr_all["ep8-10"]["offset"], make_wind(v_dur - asr_all["ep8-10"]["offset"]), gain=0.065)

# 3) Pickup engine rumble on snowy road (ep8-01)
def make_engine(dur, freq=50.0):
    ln = int(dur * SR)
    tt = np.arange(ln, dtype=np.float32) / SR
    eng = (0.5*np.sin(2*np.pi*freq*tt) + 0.3*np.sin(2*np.pi*freq*2*tt) + 0.2*lp(rng.standard_normal(ln).astype(np.float32), 25))
    return (eng * env_fade(ln, 1.0, 1.2)).astype(np.float32)

add_sfx(12.0, make_engine(20.0, 48.0), gain=0.075)

# 4) Faint radio static at start (ep8-01)
def make_static(dur=0.55):
    ln = int(dur * SR)
    n = rng.standard_normal(ln).astype(np.float32)
    n = lp(n, 8) - lp(n, 40)
    return (n * env_fade(ln, 0.05, 0.25)).astype(np.float32)
add_sfx(0.15, make_static(0.55), gain=0.07)

# 5) Shotgun metallic click + zipper + metal canister clink (ep8-03)
def make_metal_click(dur=0.18, f1=1800, f2=920):
    ln = int(dur * SR)
    tt = np.arange(ln, dtype=np.float32) / SR
    c = (np.sin(2*np.pi*f1*tt)*np.exp(-tt*35) + 0.6*np.sin(2*np.pi*f2*tt)*np.exp(-tt*22))
    n = (lp(rng.standard_normal(ln).astype(np.float32), 4) - lp(rng.standard_normal(ln).astype(np.float32), 20)) * np.exp(-tt*40)
    return (0.45*c + 0.55*n).astype(np.float32)

def make_zipper(dur=0.65):
    ln = int(dur * SR)
    tt = np.arange(ln, dtype=np.float32) / SR
    teeth = np.sin(2*np.pi*65*tt) > 0.3
    n = (lp(rng.standard_normal(ln).astype(np.float32), 3) - lp(rng.standard_normal(ln).astype(np.float32), 16))
    return (n * (0.4 + 0.6*teeth) * env_fade(ln, 0.06, 0.12)).astype(np.float32)

t3 = asr_all["ep8-03"]["offset"]
add_sfx(t3 + 3.2, make_metal_click(0.22, 1650, 780), gain=0.14, pan=-0.2)
add_sfx(t3 + 19.5, make_zipper(0.70), gain=0.13, pan=0.1)
add_sfx(t3 + 25.0, make_metal_click(0.32, 820, 420), gain=0.15)

# 6) Subtle infected groans around the trucks (ep8-07 & ep8-08)
def make_groan(dur=2.4, f0=115.0):
    ln = int(dur * SR)
    tt = np.arange(ln, dtype=np.float32) / SR
    f = f0 * (1.0 - 0.18*(tt/dur) + 0.04*np.sin(2*np.pi*4.5*tt))
    ph = 2*np.pi*np.cumsum(f)/SR
    g = 0.45*np.sin(ph) + 0.30*np.sin(2*ph) + 0.18*np.sin(3*ph)
    rasp = lp(rng.standard_normal(ln).astype(np.float32), 18) - lp(rng.standard_normal(ln).astype(np.float32), 90)
    return ((0.65*g + 0.35*rasp) * env_fade(ln, 0.45, 0.7)).astype(np.float32)

t7 = asr_all["ep8-07"]["offset"]
add_sfx(t7 + 23.0, make_groan(2.6, 108.0), gain=0.065, pan=-0.4)
add_sfx(t7 + 27.5, make_groan(2.2, 126.0), gain=0.055, pan=0.45)

# 7) Heartbeat + sliding wrench + catch (ep8-08)
def make_heartbeat(beats=5, bpm=86):
    period = 60.0 / bpm
    ln = int((beats * period + 0.4) * SR)
    out = np.zeros(ln, dtype=np.float32)
    for b in range(beats):
        for dt, amp, f in [(0.0, 0.85, 52.0), (0.18, 0.55, 44.0)]:
            i0 = int((b*period + dt)*SR)
            bln = int(0.16*SR)
            if i0 + bln < ln:
                tt = np.arange(bln, dtype=np.float32)/SR
                out[i0:i0+bln] += amp * np.sin(2*np.pi*f*tt) * np.exp(-tt*24)
    return out

def make_wrench_slide(dur=0.60):
    ln = int(dur * SR)
    tt = np.arange(ln, dtype=np.float32) / SR
    scrape = (np.sin(2*np.pi*(1450 - 300*tt)*tt)*0.25 + (lp(rng.standard_normal(ln).astype(np.float32), 5) - lp(rng.standard_normal(ln).astype(np.float32), 25))*0.45)
    return (scrape * env_fade(ln, 0.05, 0.12)).astype(np.float32)

t8 = asr_all["ep8-08"]["offset"]
add_sfx(t8 + 4.0, make_metal_click(0.35, 620, 310), gain=0.10)  # trunk latch
add_sfx(t8 + 14.5, make_wrench_slide(0.60), gain=0.14, pan=0.2)
add_sfx(t8 + 16.5, make_heartbeat(5, 92), gain=0.16)
add_sfx(t8 + 25.0, make_groan(2.0, 118.0), gain=0.055, pan=-0.35)

# 8) Grab + silent crowbar thud + gentle panting escape (ep8-09)
def make_thud(dur=0.35):
    ln = int(dur * SR)
    tt = np.arange(ln, dtype=np.float32) / SR
    th = np.sin(2*np.pi*np.linspace(130, 38, ln)*tt) * np.exp(-tt*14)
    cr = (lp(rng.standard_normal(ln).astype(np.float32), 8) - lp(rng.standard_normal(ln).astype(np.float32), 40)) * np.exp(-tt*18)
    return (0.65*th + 0.35*cr).astype(np.float32)

def make_panting(dur=5.2):
    ln = int(dur * SR)
    out = np.zeros(ln, dtype=np.float32)
    step = 0.72
    t_cur = 0.0
    while t_cur + 0.45 < dur:
        for dt, blen, amp in [(0.0, 0.24, 0.8), (0.30, 0.28, 1.0)]:
            i0 = int((t_cur + dt)*SR)
            bln = int(blen*SR)
            if i0 + bln < ln:
                n = rng.standard_normal(bln).astype(np.float32)
                n = lp(n, 16) - lp(n, 85)
                out[i0:i0+bln] += n * amp * env_fade(bln, 0.06, 0.08)
        t_cur += step
    return (out * env_fade(ln, 0.4, 0.8)).astype(np.float32)

t9 = asr_all["ep8-09"]["offset"]
add_sfx(t9 + 2.5, make_groan(1.5, 132.0), gain=0.09, pan=0.3)
add_sfx(t9 + 9.2, make_thud(0.35), gain=0.22, pan=-0.15)
add_sfx(t9 + 14.0, make_panting(5.5), gain=0.085)

# 9) Map unfold + chilling sub-bass hit on final reveal (ep8-10 & ep8-12)
def make_paper(dur=0.85):
    ln = int(dur * SR)
    n = rng.standard_normal(ln).astype(np.float32)
    n = lp(n, 5) - lp(n, 24)
    tt = np.arange(ln, dtype=np.float32)/SR
    mod = 0.5 + 0.5*np.sin(2*np.pi*6.5*tt)
    return (n * mod * env_fade(ln, 0.1, 0.2)).astype(np.float32)

def make_sub_hit(dur=2.4):
    ln = int(dur * SR)
    tt = np.arange(ln, dtype=np.float32) / SR
    sub = np.sin(2*np.pi*np.linspace(72, 34, ln)*tt) * np.exp(-tt*1.6)
    return (sub * env_fade(ln, 0.02, 0.5)).astype(np.float32)

t10 = asr_all["ep8-10"]["offset"]
add_sfx(t10 + 4.5, make_paper(0.9), gain=0.11)
add_sfx(t10 + 16.0, make_sub_hit(2.5), gain=0.24)
t12 = asr_all["ep8-12"]["offset"]
add_sfx(t12 + 0.2, make_paper(0.7), gain=0.10)
add_sfx(t12 + asr_all["ep8-12"]["duration"] - 2.2, make_sub_hit(2.8), gain=0.28)

# Export stereo mix & loudnorm to -16 LUFS
stereo = np.stack([np.clip(mix_L, -0.96, 0.96), np.clip(mix_R, -0.96, 0.96)], axis=1).astype(np.float32)
raw_out = "audio_v1/mix_raw.f32"
stereo.tofile(raw_out)
out_mp3 = "/working_dir/c_b8b945f2cf97c0b5/artifacts/file_generation/ttl=63d/output/S2E8-Audio-v1-PREVIEW.mp3"
run([
    "ffmpeg", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", raw_out,
    "-af", "loudnorm=I=-16.0:TP=-1.5:LRA=11",
    "-c:a", "libmp3lame", "-b:a", "192k", out_mp3
])
os.remove(raw_out)
final_dur = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",out_mp3], text=True).strip())
print(f"DONE! {out_mp3} -> {final_dur:.2f}s ({int(final_dur//60):02d}:{int(final_dur%60):02d})")
