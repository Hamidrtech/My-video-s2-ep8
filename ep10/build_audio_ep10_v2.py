import os, json, subprocess
import numpy as np
from faster_whisper import WhisperModel

os.makedirs("ep10/audio_work", exist_ok=True)
OUT_DIR = "/working_dir/c_897fb9dda246716b/artifacts/file_generation/ttl=63d/output"
os.makedirs(OUT_DIR, exist_ok=True)
SR = 48000

CHUNKS = [
    ("ep10-01",  "ep10/tts_audio/ep10-01.mp3",  None,  False),
    ("ep10-02",  "ep10/tts_audio/ep10v2-02.mp3",  None,  False),
    ("ep10-03",  "ep10/tts_audio/ep10-03.mp3",  None,  False),
    ("ep10-04",  "ep10/tts_audio/ep10-04.mp3",  None,  False),
    ("ep10-05",  "ep10/tts_audio/ep10-05.mp3",  None,  False),
    ("ep10-06",  "ep10/tts_audio/ep10-06.mp3",  None,  False),
    ("ep10-07",  "ep10/tts_audio/ep10v2-07.mp3",  None,  False),
    ("ep10-08",  "ep10/tts_audio/ep10v2-08.mp3",  None,  False),
    ("ep10-09",  "ep10/tts_audio/ep10-09.mp3",  None,  False),
    ("ep10-10r", "ep10/tts_audio/ep10-10r.mp3", None,  True),
    ("ep10-11",  "ep10/tts_audio/ep10-11.mp3",  18.65, False),
]

TIGHT_CIDS = {"ep10-01","ep10-02","ep10-03","ep10-04","ep10-05","ep10-06","ep10-07","ep10-08","ep10-09","ep10-11"}

def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def compress_long_pauses(sig, sr=48000, thresh=0.012, min_pause_s=0.48, target_pause_s=0.25):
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

rng = np.random.default_rng(1010)
model = WhisperModel("small", device="cpu", compute_type="int8")

def lp(x, k):
    kern = np.ones(max(3, int(k)), dtype=np.float32) / max(3, int(k))
    return np.convolve(x, kern, mode="same")

def env_fade(ln, fi=0.05, fo=0.15):
    e = np.ones(ln, dtype=np.float32)
    ni, no = min(int(fi*SR), ln//2), min(int(fo*SR), ln//2)
    if ni > 0: e[:ni] = np.linspace(0, 1, ni)
    if no > 0: e[-no:] = np.linspace(1, 0, no)
    return e

def make_squelch(start=True):
    ln = int((0.26 if start else 0.22) * SR)
    tt = np.arange(ln, dtype=np.float32) / SR
    burst = (lp(rng.standard_normal(ln).astype(np.float32), 4) - lp(rng.standard_normal(ln).astype(np.float32), 26)) * 0.50
    if start:
        beep = np.sin(2*np.pi*1480*tt) * (tt < 0.09) * 0.32
        return ((burst * np.exp(-tt*10) + beep) * env_fade(ln, 0.005, 0.04)).astype(np.float32)
    else:
        beep = np.sin(2*np.pi*1040*tt) * (tt < 0.07) * 0.28
        return ((burst * np.exp(-tt*14) + beep) * env_fade(ln, 0.005, 0.05)).astype(np.float32)

chunk_wavs = []
asr_all = {}
cum_t = 0.0
GAP = 0.28

for cid, src, trim_t, is_radio in CHUNKS:
    wav_clean = f"ep10/audio_work/{cid}_clean.wav"
    tmp_w = f"ep10/audio_work/{cid}_tmp.wav"
    t_args = ["-t", f"{trim_t:.2f}"] if trim_t else []

    if is_radio:
        af = "highpass=f=360,lowpass=f=2750,acompressor=threshold=-20dB:ratio=3.5:attack=5:release=50,loudnorm=I=-16.5:TP=-1.5:LRA=9"
        run(["ffmpeg", "-y", "-i", src] + t_args + ["-af", af, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", tmp_w])
        raw_b = subprocess.check_output(["ffmpeg","-v","error","-i",tmp_w,"-f","f32le","-acodec","pcm_f32le","-ar",str(SR),"-ac","1","pipe:1"])
        sig = np.frombuffer(raw_b, dtype=np.float32).copy()
        sig = np.tanh(sig * 1.65) * 0.68
        hiss = (lp(rng.standard_normal(len(sig)).astype(np.float32), 6) - lp(rng.standard_normal(len(sig)).astype(np.float32), 34)) * 0.038
        sig = np.concatenate([make_squelch(True)*0.5, sig + hiss, make_squelch(False)*0.45]).astype(np.float32)
        p_raw = f"ep10/audio_work/{cid}_rad.f32"
        sig.tofile(p_raw)
        run(["ffmpeg","-y","-f","f32le","-ar",str(SR),"-ac","1","-i",p_raw,"-c:a","pcm_s16le",wav_clean])
        os.remove(p_raw)
    else:
        af = "highpass=f=70,loudnorm=I=-16.0:TP=-1.5:LRA=11"
        run(["ffmpeg", "-y", "-i", src] + t_args + ["-af", af, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", tmp_w])
        if cid in TIGHT_CIDS:
            raw_b = subprocess.check_output(["ffmpeg","-v","error","-i",tmp_w,"-f","f32le","-acodec","pcm_f32le","-ar",str(SR),"-ac","1","pipe:1"])
            s_comp = compress_long_pauses(np.frombuffer(raw_b, dtype=np.float32), SR, min_pause_s=0.48, target_pause_s=0.25)
            p_raw = f"ep10/audio_work/{cid}_c.f32"
            s_comp.tofile(p_raw)
            run(["ffmpeg","-y","-f","f32le","-ar",str(SR),"-ac","1","-i",p_raw,"-c:a","pcm_s16le",wav_clean])
            os.remove(p_raw)
        else:
            os.replace(tmp_w, wav_clean)

    dur = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",wav_clean], text=True).strip())
    segs, _ = model.transcribe(wav_clean, language="fa", vad_filter=False)
    seg_list = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()} for s in segs]
    asr_all[cid] = {"offset": round(cum_t, 3), "duration": round(dur, 3), "is_radio": is_radio, "segments": seg_list}
    print(f"  READY {cid}: offset={cum_t:.2f}s, dur={dur:.2f}s, radio={is_radio}", flush=True)
    chunk_wavs.append(wav_clean)
    cum_t += dur + GAP

with open("ep10/asr_ep10.json", "w", encoding="utf-8") as f:
    json.dump(asr_all, f, ensure_ascii=False, indent=2)

silence_wav = "ep10/audio_work/gap.wav"
run(["ffmpeg","-y","-f","lavfi","-i",f"anullsrc=r={SR}:cl=mono","-t",str(GAP),"-c:a","pcm_s16le",silence_wav])
concat_list = "ep10/audio_work/concat.txt"
with open(concat_list, "w") as f:
    for i, w in enumerate(chunk_wavs):
        f.write(f"file '{os.path.abspath(w)}'\n")
        if i < len(chunk_wavs) - 1:
            f.write(f"file '{os.path.abspath(silence_wav)}'\n")
voice_full = "ep10/audio_work/voice_full.wav"
run(["ffmpeg","-y","-f","concat","-safe","0","-i",concat_list,"-c:a","pcm_s16le",voice_full])

v_dur = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",voice_full], text=True).strip())
N = int(round((v_dur + 1.8) * SR))
raw_v = subprocess.check_output(["ffmpeg","-v","error","-i",voice_full,"-f","f32le","-acodec","pcm_f32le","-ar",str(SR),"-ac","1","pipe:1"])
voice = np.frombuffer(raw_v, dtype=np.float32)
mix_L = np.zeros(N, dtype=np.float32)
mix_R = np.zeros(N, dtype=np.float32)
mix_L[:len(voice)] += voice
mix_R[:len(voice)] += voice

def add_sfx(t0, sig, gain=1.0, pan=0.0):
    i0 = int(t0 * SR)
    if i0 < 0 or i0 >= N: return
    L = min(len(sig), N - i0)
    if L <= 0: return
    gL = gain * (1.0 - max(0.0, pan)*0.5)
    gR = gain * (1.0 + min(0.0, pan)*0.5)
    mix_L[i0:i0+L] += sig[:L] * gL
    mix_R[i0:i0+L] += sig[:L] * gR

# Dynamic Finale Score Drone (shifts from intense battle bass -> warm hopeful dawn chord at ep10-09!)
t = np.arange(N, dtype=np.float32) / SR
t4 = asr_all["ep10-04"]["offset"]
t7 = asr_all["ep10-07"]["offset"]
t9 = asr_all["ep10-09"]["offset"]
t11 = asr_all["ep10-11"]["offset"]

dark_bgm = (
    0.45 * np.sin(2*np.pi*55.0*t + 0.2*np.sin(2*np.pi*0.09*t)) +
    0.28 * np.sin(2*np.pi*82.41*t) +
    0.15 * np.sin(2*np.pi*110.0*t) * (0.5 + 0.5*np.sin(2*np.pi*0.16*t))
).astype(np.float32)
# Warm sunrise pad (D major / suspended hopeful chord)
dawn_bgm = (
    0.40 * np.sin(2*np.pi*146.83*t) +
    0.30 * np.sin(2*np.pi*220.0*t) +
    0.22 * np.sin(2*np.pi*293.66*t) * (0.6 + 0.4*np.sin(2*np.pi*0.11*t))
).astype(np.float32)

dark_env = np.ones(N, dtype=np.float32) * 0.048
dark_env[int(t4*SR):int(t7*SR)] = 0.072
dark_env[int(t9*SR):] = 0.0
dark_env = lp(dark_env, 16000)

dawn_env = np.zeros(N, dtype=np.float32)
dawn_env[int(t9*SR):] = 0.052
dawn_env = lp(dawn_env, 18000)
dawn_env[-int(1.8*SR):] *= np.linspace(1.0, 0.0, int(1.8*SR))

mix_L += dark_bgm * dark_env + dawn_bgm * dawn_env
mix_R += dark_bgm * dark_env * 0.96 + dawn_bgm * dawn_env * 1.04

# Contextual Finale SFX generators
def make_engine(dur, freq=46.0, rev=False):
    ln = int(dur * SR)
    tt = np.arange(ln, dtype=np.float32) / SR
    f = freq * (1.0 + 0.65 * (tt / dur)) if rev else freq * np.ones(ln, dtype=np.float32)
    ph = 2*np.pi*np.cumsum(f)/SR
    eng = 0.5*np.sin(ph) + 0.3*np.sin(2*ph) + 0.2*lp(rng.standard_normal(ln).astype(np.float32), 28)
    return (eng * env_fade(ln, 0.6, 0.9)).astype(np.float32)

def make_valve_creak(dur=1.1):
    ln = int(dur * SR)
    tt = np.arange(ln, dtype=np.float32) / SR
    f = 420 + 260 * np.sin(2*np.pi*2.8*tt)
    ph = 2*np.pi*np.cumsum(f)/SR
    s = (0.5*np.sin(ph) + 0.3*np.sin(2.1*ph)) * env_fade(ln, 0.12, 0.18)
    return s.astype(np.float32)

def make_explosion_fire(dur=9.0):
    ln = int(dur * SR)
    tt = np.arange(ln, dtype=np.float32) / SR
    # Huge initial sub-bass boom + fiery whoosh + crackling flames
    boom = np.sin(2*np.pi*np.linspace(95, 28, ln)*tt) * np.exp(-tt*2.8) * 1.1
    whoosh = (lp(rng.standard_normal(ln).astype(np.float32), 18) - lp(rng.standard_normal(ln).astype(np.float32), 160)) * np.exp(-tt*0.9) * 0.9
    crackle = (lp(rng.standard_normal(ln).astype(np.float32), 4) - lp(rng.standard_normal(ln).astype(np.float32), 22)) * (0.35 + 0.65*(rng.random(ln) > 0.96)) * 0.45
    return ((boom + whoosh + crackle) * env_fade(ln, 0.02, 1.8)).astype(np.float32)

def make_ak_burst(shots=6, dt=0.11):
    ln = int((shots * dt + 0.8) * SR)
    out = np.zeros(ln, dtype=np.float32)
    for k in range(shots):
        i0 = int(k * dt * SR)
        bln = int(0.32 * SR)
        if i0 + bln < ln:
            tt = np.arange(bln, dtype=np.float32) / SR
            snap = (lp(rng.standard_normal(bln).astype(np.float32), 3) - lp(rng.standard_normal(bln).astype(np.float32), 18)) * np.exp(-tt*24)
            thump = np.sin(2*np.pi*115*tt) * np.exp(-tt*20) * 0.6
            echo = (lp(rng.standard_normal(bln).astype(np.float32), 14) - lp(rng.standard_normal(bln).astype(np.float32), 80)) * np.exp(-tt*6) * 0.35
            out[i0:i0+bln] += snap + thump + echo
    return out

def make_glass_shatter(dur=0.75):
    ln = int(dur * SR)
    tt = np.arange(ln, dtype=np.float32) / SR
    n = rng.standard_normal(ln).astype(np.float32)
    hi = n - lp(n, 6)
    sh = hi * np.exp(-tt*7.5) * (0.5 + 0.5*np.abs(np.sin(2*np.pi*35*tt)))
    return (sh * env_fade(ln, 0.01, 0.15)).astype(np.float32)

def make_groan(dur=2.4, f0=112.0):
    ln = int(dur * SR)
    tt = np.arange(ln, dtype=np.float32) / SR
    f = f0 * (1.0 - 0.16*(tt/dur) + 0.04*np.sin(2*np.pi*4.2*tt))
    ph = 2*np.pi*np.cumsum(f)/SR
    g = 0.45*np.sin(ph) + 0.30*np.sin(2*ph) + 0.18*np.sin(3*ph)
    rasp = lp(rng.standard_normal(ln).astype(np.float32), 18) - lp(rng.standard_normal(ln).astype(np.float32), 90)
    return ((0.65*g + 0.35*rasp) * env_fade(ln, 0.4, 0.7)).astype(np.float32)

def make_static(dur=0.8):
    ln = int(dur * SR)
    n = rng.standard_normal(ln).astype(np.float32)
    n = lp(n, 6) - lp(n, 32)
    return (n * env_fade(ln, 0.05, 0.2)).astype(np.float32)

def make_sub_hit(dur=2.6):
    ln = int(dur * SR)
    tt = np.arange(ln, dtype=np.float32) / SR
    sub = np.sin(2*np.pi*np.linspace(75, 34, ln)*tt) * np.exp(-tt*1.5)
    return (sub * env_fade(ln, 0.02, 0.5)).astype(np.float32)

# Place all contextual SFX precisely on scene offsets
t2 = asr_all["ep10-02"]["offset"]
t3 = asr_all["ep10-03"]["offset"]
t5 = asr_all["ep10-05"]["offset"]
t6 = asr_all["ep10-06"]["offset"]
t8 = asr_all["ep10-08"]["offset"]

add_sfx(4.0, make_engine(14.0, 44.0), gain=0.08)                          # 3 quiet Colonel trucks approaching
add_sfx(t2 + 19.5, make_valve_creak(1.2), gain=0.14)                      # Opening rusted diesel tank valve
add_sfx(t3 + 6.0, make_engine(11.0, 48.0), gain=0.09)                     # Lead truck entering open gate
add_sfx(t4 + 0.3, make_explosion_fire(12.0), gain=0.28)                   # MASSIVE fuel fire wall & black smoke!
add_sfx(t4 + 13.5, make_ak_burst(7, 0.11), gain=0.22, pan=-0.25)          # Panic soldiers firing into smoke
add_sfx(t5 + 1.5, make_ak_burst(5, 0.12), gain=0.16, pan=0.3)             # Distant echoing gunfire
add_sfx(t5 + 8.5, make_groan(2.8, 108.0), gain=0.09, pan=-0.4)            # Infected horde drawn to fire
add_sfx(t5 + 11.2, make_groan(2.5, 124.0), gain=0.085, pan=0.4)
add_sfx(t6 + 6.5, make_ak_burst(6, 0.10), gain=0.24, pan=-0.15)           # Masked Guard covering burst
add_sfx(t6 + 7.4, make_glass_shatter(0.8), gain=0.18, pan=0.2)            # Colonel truck windshield shattering
add_sfx(t6 + 13.0, make_sub_hit(1.8), gain=0.22)                          # Masked Guard shot in shoulder
add_sfx(t7 + 2.5, make_engine(14.0, 45.0, rev=False), gain=0.085)         # Saeed's pickup idling in dry riverbed
add_sfx(t7 + 20.5, make_engine(7.0, 52.0, rev=True), gain=0.14)           # Saeed flooring the gas!
add_sfx(t8 + 2.5, make_groan(2.4, 115.0), gain=0.07, pan=-0.35)           # Infected swarming behind them
add_sfx(t9 + 21.0, make_static(1.4), gain=0.075)                          # Dashboard radio static before Northern Lab
add_sfx(t11 + asr_all["ep10-11"]["duration"] - 2.4, make_sub_hit(2.8), gain=0.26) # Season 2 finale closing hit

stereo = np.stack([np.clip(mix_L, -0.96, 0.96), np.clip(mix_R, -0.96, 0.96)], axis=1).astype(np.float32)
out_mp3 = f"{OUT_DIR}/S2E10-Audio-v2-FINAL.mp3"
p = subprocess.Popen([
    "ffmpeg", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "pipe:0",
    "-af", "loudnorm=I=-16.0:TP=-1.5:LRA=11",
    "-c:a", "libmp3lame", "-b:a", "192k", out_mp3
], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
p.communicate(stereo.tobytes())
assert p.returncode == 0
subprocess.run(["cp", out_mp3, "ep10/S2E10-Audio-v2-FINAL.mp3"], check=True)
final_dur = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",out_mp3], text=True).strip())
print(f"DONE! {out_mp3} -> {final_dur:.2f}s ({int(final_dur//60):02d}:{int(final_dur%60):02d})")
