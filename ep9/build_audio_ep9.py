import os, json, subprocess
import numpy as np
from faster_whisper import WhisperModel

os.makedirs("ep9/audio_work", exist_ok=True)
OUT_DIR = "/working_dir/c_897fb9dda246716b/artifacts/file_generation/ttl=63d/output"
os.makedirs(OUT_DIR, exist_ok=True)
SR = 48000

CHUNKS = [
    ("ep9-01",  "ep9/tts_audio/ep9-01.mp3",  None,  False),
    ("ep9-02",  "ep9/tts_audio/ep9-02.mp3",  32.45, False),
    ("ep9-03",  "ep9/tts_audio/ep9-03.mp3",  None,  False),
    ("ep9-04",  "ep9/tts_audio/ep9-04.mp3",  None,  False),
    ("ep9-05",  "ep9/tts_audio/ep9-05.mp3",  None,  False),
    ("ep9-06",  "ep9/tts_audio/ep9-06.mp3",  None,  False),
    ("ep9-07",  "ep9/tts_audio/ep9-07.mp3",  26.65, False),
    ("ep9-08r", "ep9/tts_audio/ep9-08r.mp3", 6.15,  True),
    ("ep9-09",  "ep9/tts_audio/ep9v2-09.mp3",  None,  False),
    ("ep9-10",  "ep9/tts_audio/ep9-10.mp3",  None,  False),
    ("ep9-11",  "ep9/tts_audio/ep9v2-11.mp3",  None,  False),
]

TIGHT_PAUSE_CIDS = {"ep9-01", "ep9-02", "ep9-03", "ep9-04", "ep9-05", "ep9-06", "ep9-07", "ep9-09", "ep9-10", "ep9-11"}

def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def compress_long_pauses(sig, sr=48000, thresh=0.012, min_pause_s=0.48, target_pause_s=0.26):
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

rng = np.random.default_rng(9909)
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
    # Authentic walkie-talkie squelch beep + static burst
    ln = int((0.26 if start else 0.22) * SR)
    tt = np.arange(ln, dtype=np.float32) / SR
    burst = (lp(rng.standard_normal(ln).astype(np.float32), 4) - lp(rng.standard_normal(ln).astype(np.float32), 26)) * 0.55
    if start:
        beep = np.sin(2*np.pi*1320*tt) * (tt < 0.09) * 0.35
        click = np.sin(2*np.pi*2200*tt) * np.exp(-tt*80) * 0.4
        return ((burst * np.exp(-tt*10) + beep + click) * env_fade(ln, 0.005, 0.04)).astype(np.float32)
    else:
        beep = np.sin(2*np.pi*980*tt) * (tt < 0.07) * 0.30
        return ((burst * np.exp(-tt*14) + beep) * env_fade(ln, 0.005, 0.05)).astype(np.float32)

chunk_wavs = []
asr_all = {}
cum_t = 0.0
GAP = 0.28

for cid, src, trim_t, is_radio in CHUNKS:
    wav_clean = f"ep9/audio_work/{cid}_clean.wav"
    tmp_w = f"ep9/audio_work/{cid}_tmp.wav"
    t_args = ["-t", f"{trim_t:.2f}"] if trim_t else []

    if is_radio:
        # Bandpass 340Hz-2650Hz + mild saturation + loudnorm for authentic walkie-talkie Colonel voice
        af = "highpass=f=340,lowpass=f=2650,acompressor=threshold=-20dB:ratio=4:attack=5:release=50,loudnorm=I=-16.5:TP=-1.5:LRA=9"
        run(["ffmpeg", "-y", "-i", src] + t_args + ["-af", af, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", tmp_w])
        raw_b = subprocess.check_output(["ffmpeg","-v","error","-i",tmp_w,"-f","f32le","-acodec","pcm_f32le","-ar",str(SR),"-ac","1","pipe:1"])
        sig = np.frombuffer(raw_b, dtype=np.float32).copy()
        # Subtle tanh radio drive + light continuous radio static bed
        sig = np.tanh(sig * 1.85) * 0.65
        hiss = (lp(rng.standard_normal(len(sig)).astype(np.float32), 6) - lp(rng.standard_normal(len(sig)).astype(np.float32), 34)) * 0.045
        sig = sig + hiss
        # Wrap with squelch start & end
        sig = np.concatenate([make_squelch(True) * 0.55, sig, make_squelch(False) * 0.50]).astype(np.float32)
        p_raw = f"ep9/audio_work/{cid}_rad.f32"
        sig.tofile(p_raw)
        run(["ffmpeg","-y","-f","f32le","-ar",str(SR),"-ac","1","-i",p_raw,"-c:a","pcm_s16le",wav_clean])
        os.remove(p_raw)
    else:
        af = "highpass=f=70,loudnorm=I=-16.0:TP=-1.5:LRA=11"
        run(["ffmpeg", "-y", "-i", src] + t_args + ["-af", af, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", tmp_w])
        if cid in TIGHT_PAUSE_CIDS:
            raw_b = subprocess.check_output(["ffmpeg","-v","error","-i",tmp_w,"-f","f32le","-acodec","pcm_f32le","-ar",str(SR),"-ac","1","pipe:1"])
            s_comp = compress_long_pauses(np.frombuffer(raw_b, dtype=np.float32), SR, min_pause_s=0.48, target_pause_s=0.25)
            p_raw = f"ep9/audio_work/{cid}_c.f32"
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

with open("ep9/asr_ep9.json", "w", encoding="utf-8") as f:
    json.dump(asr_all, f, ensure_ascii=False, indent=2)

silence_wav = "ep9/audio_work/gap.wav"
run(["ffmpeg","-y","-f","lavfi","-i",f"anullsrc=r={SR}:cl=mono","-t",str(GAP),"-c:a","pcm_s16le",silence_wav])
concat_list = "ep9/audio_work/concat.txt"
with open(concat_list, "w") as f:
    for i, w in enumerate(chunk_wavs):
        f.write(f"file '{os.path.abspath(w)}'\n")
        if i < len(chunk_wavs) - 1:
            f.write(f"file '{os.path.abspath(silence_wav)}'\n")
voice_full = "ep9/audio_work/voice_full.wav"
run(["ffmpeg","-y","-f","concat","-safe","0","-i",concat_list,"-c:a","pcm_s16le",voice_full])

v_dur = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",voice_full], text=True).strip())
N = int(round((v_dur + 1.5) * SR))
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

# 1. Atmospheric dark winter tension drone (varies dynamically across scenes)
t = np.arange(N, dtype=np.float32) / SR
bgm = (
    0.45 * np.sin(2*np.pi*55.0*t + 0.25*np.sin(2*np.pi*0.07*t)) +
    0.28 * np.sin(2*np.pi*82.41*t + 0.15*np.sin(2*np.pi*0.05*t)) +
    0.14 * np.sin(2*np.pi*110.0*t) * (0.5 + 0.5*np.sin(2*np.pi*0.12*t))
).astype(np.float32)
bgm_env = np.ones(N, dtype=np.float32) * 0.042
t4 = asr_all["ep9-04"]["offset"]
t5 = asr_all["ep9-05"]["offset"]
t7 = asr_all["ep9-07"]["offset"]
t10 = asr_all["ep9-10"]["offset"]
t11 = asr_all["ep9-11"]["offset"]
bgm_env[int(t4*SR):int(t5*SR)] = 0.058
bgm_env[int(t5*SR):int(t7*SR)] = 0.052
bgm_env[int(t7*SR):int(t10*SR)] = 0.060
bgm_env[int(t10*SR):] = 0.072
bgm_env = lp(bgm_env, 12000)
bgm_env[-int(1.4*SR):] *= np.linspace(1.0, 0.0, int(1.4*SR))
mix_L += bgm * bgm_env
mix_R += bgm * bgm_env * 0.96

# 2. Contextual SFX generators
def make_wind(dur, fi=0.8, fo=1.0):
    ln = int(dur * SR)
    w = rng.standard_normal(ln).astype(np.float32)
    w = lp(w, 55) - lp(w, 440)
    tt = np.arange(ln, dtype=np.float32) / SR
    mod = 0.65 + 0.35 * np.sin(2*np.pi*0.19*tt + 0.4)
    return (w * mod * env_fade(ln, fi, fo)).astype(np.float32)

def make_metal_click(dur=0.20, f1=1800, f2=900):
    ln = int(dur * SR)
    tt = np.arange(ln, dtype=np.float32) / SR
    c = (np.sin(2*np.pi*f1*tt)*np.exp(-tt*35) + 0.6*np.sin(2*np.pi*f2*tt)*np.exp(-tt*22))
    n = (lp(rng.standard_normal(ln).astype(np.float32), 4) - lp(rng.standard_normal(ln).astype(np.float32), 20)) * np.exp(-tt*40)
    return (0.45*c + 0.55*n).astype(np.float32)

def make_paper(dur=0.85):
    ln = int(dur * SR)
    n = rng.standard_normal(ln).astype(np.float32)
    n = lp(n, 5) - lp(n, 24)
    tt = np.arange(ln, dtype=np.float32)/SR
    mod = 0.5 + 0.5*np.sin(2*np.pi*6.5*tt)
    return (n * mod * env_fade(ln, 0.1, 0.2)).astype(np.float32)

def make_led_beeps(count=4, interval=0.55):
    ln = int((count * interval + 0.2) * SR)
    out = np.zeros(ln, dtype=np.float32)
    for k in range(count):
        i0 = int(k * interval * SR)
        bln = int(0.08 * SR)
        tt = np.arange(bln, dtype=np.float32) / SR
        beep = np.sin(2*np.pi*1950*tt) * env_fade(bln, 0.008, 0.02)
        if i0 + bln < ln:
            out[i0:i0+bln] += beep
    return out

def make_snow_steps(steps=8, step_dt=0.62):
    ln = int((steps * step_dt + 0.5) * SR)
    out = np.zeros(ln, dtype=np.float32)
    for k in range(steps):
        i0 = int(k * step_dt * SR)
        bln = int(0.24 * SR)
        if i0 + bln < ln:
            n = rng.standard_normal(bln).astype(np.float32)
            crunch = (lp(n, 4) - lp(n, 28)) * env_fade(bln, 0.03, 0.09)
            out[i0:i0+bln] += crunch * (0.75 + 0.25*(k%2))
    return out

def make_heartbeat(beats=5, bpm=92):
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

def make_sub_hit(dur=2.4):
    ln = int(dur * SR)
    tt = np.arange(ln, dtype=np.float32) / SR
    sub = np.sin(2*np.pi*np.linspace(72, 34, ln)*tt) * np.exp(-tt*1.6)
    return (sub * env_fade(ln, 0.02, 0.5)).astype(np.float32)

def make_static(dur=0.65):
    ln = int(dur * SR)
    n = rng.standard_normal(ln).astype(np.float32)
    n = lp(n, 6) - lp(n, 32)
    return (n * env_fade(ln, 0.05, 0.20)).astype(np.float32)

def make_keys_jingle(dur=0.75):
    ln = int(dur * SR)
    tt = np.arange(ln, dtype=np.float32) / SR
    s = np.zeros(ln, dtype=np.float32)
    for t_hit, f in [(0.05, 4200), (0.14, 5100), (0.24, 3800), (0.36, 4700), (0.48, 5400)]:
        i0 = int(t_hit * SR)
        bln = int(0.12 * SR)
        if i0 + bln < ln:
            t2 = np.arange(bln, dtype=np.float32) / SR
            s[i0:i0+bln] += (np.sin(2*np.pi*f*t2) + 0.5*np.sin(2*np.pi*(f*1.37)*t2)) * np.exp(-t2*32)
    return (s * env_fade(ln, 0.02, 0.12)).astype(np.float32)

def make_ak_bolt():
    # Crisp two-part metallic AK-47 bolt pull + snap forward
    ln = int(0.55 * SR)
    out = np.zeros(ln, dtype=np.float32)
    for t0, f1, f2, amp in [(0.0, 2400, 1100, 0.7), (0.22, 3100, 1450, 1.0)]:
        i0 = int(t0 * SR)
        seg = make_metal_click(0.18, f1, f2) * amp
        out[i0:i0+len(seg)] += seg
    return out

def make_distant_trucks(dur=14.0):
    ln = int(dur * SR)
    tt = np.arange(ln, dtype=np.float32) / SR
    eng = (
        0.50 * np.sin(2*np.pi*44.0*tt) +
        0.30 * np.sin(2*np.pi*88.0*tt) +
        0.20 * lp(rng.standard_normal(ln).astype(np.float32), 35)
    )
    # Growing slowly louder as convoy approaches
    swell = np.linspace(0.35, 1.0, ln).astype(np.float32)
    return (eng * swell * env_fade(ln, 1.5, 1.2)).astype(np.float32)

# Wind layers matching indoor vs outdoor vs snow stopping at 3:55 AM!
add_sfx(0.0, make_wind(t4 + 14.0), gain=0.055)                           # Muffled indoor winter wind (Scenes 1-2a)
add_sfx(t4 + 13.0, make_wind(t7 - (t4 + 13.0) + 1.0), gain=0.17)         # Outdoor snow wind behind storage room (Scenes 2b-3)
add_sfx(t7, make_wind((t10 + 7.5) - t7, fi=0.6, fo=2.5), gain=0.065)     # Indoors Scene 4 -> wind DIES OUT at 3:55 AM when snow stops!

# Scene 1 SFX
t2 = asr_all["ep9-02"]["offset"]
add_sfx(t2 + 1.5, make_metal_click(0.20, 1400, 680), gain=0.11, pan=-0.2) # Rifle stock tap
add_sfx(t2 + 25.2, make_paper(0.9), gain=0.12)                            # Folding the map

# Scene 2 SFX
t3 = asr_all["ep9-03"]["offset"]
add_sfx(t3 + 17.0, make_metal_click(0.15, 2100, 1200), gain=0.09, pan=0.2) # Setting spare walkie-talkie to Ch 4
add_sfx(t4 + 7.2, make_led_beeps(4, 0.58), gain=0.085, pan=0.15)           # Green signal LED blinking!
add_sfx(t4 + 10.5, make_heartbeat(5, 92), gain=0.13)                       # Tension rising
add_sfx(t4 + 15.0, make_snow_steps(9, 0.58), gain=0.14, pan=-0.1)          # Sneaking in snow behind storage room
add_sfx(t4 + 24.5, make_static(1.2), gain=0.045, pan=0.3)                  # Faint pocket radio static near broken tractor

# Scene 3 SFX
add_sfx(t5 + 0.4, make_metal_click(0.12, 2600, 1500), gain=0.14)           # Flashlight click ON
add_sfx(t5 + 4.8, make_sub_hit(2.2), gain=0.22)                            # "Rahimi-ye!" dramatic reveal
add_sfx(t5 + 11.2, make_metal_click(0.22, 1700, 840), gain=0.15, pan=-0.25)# Deputy raising rifle barrel
t6 = asr_all["ep9-06"]["offset"]
add_sfx(t6 + 18.2, make_metal_click(0.22, 950, 480), gain=0.12, pan=-0.15) # Lowering rifle barrel

# Scene 4 SFX
add_sfx(t7 + 5.0, make_metal_click(0.12, 2300, 1300), gain=0.13)           # Rahimi pressing PTT button
add_sfx(t7 + 11.2, make_static(0.5), gain=0.055)                           # Subtle radio bed
add_sfx(t7 + 21.8, make_static(2.8), gain=0.08)                            # Static right before Colonel speaks on Ch 4
t9 = asr_all["ep9-09"]["offset"]
add_sfx(t9 + 6.5, make_metal_click(0.24, 1550, 760), gain=0.13, pan=0.2)   # AK-47 & ammo box clatter
add_sfx(t9 + 25.0, make_keys_jingle(0.75), gain=0.11, pan=-0.2)            # Saeed grabbing second truck keys

# Scene 5 SFX
add_sfx(t10 + 18.5, make_heartbeat(5, 98), gain=0.14)                      # Looking through binoculars at horizon
add_sfx(t11 + 3.5, make_distant_trucks(15.0), gain=0.09, pan=0.1)          # 6 armed trucks silently approaching in snow
add_sfx(t11 + 17.5, make_ak_bolt(), gain=0.24, pan=-0.1)                   # Crisp AK-47 bolt rack (گلنگدن کلاشینکف)
add_sfx(t11 + asr_all["ep9-11"]["duration"] - 2.2, make_sub_hit(2.8), gain=0.28) # Cliffhanger sub-bass hit

stereo = np.stack([np.clip(mix_L, -0.96, 0.96), np.clip(mix_R, -0.96, 0.96)], axis=1).astype(np.float32)
out_mp3 = f"{OUT_DIR}/S2E9-Audio-v3-FINAL.mp3"
p = subprocess.Popen([
    "ffmpeg", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "pipe:0",
    "-af", "loudnorm=I=-16.0:TP=-1.5:LRA=11",
    "-c:a", "libmp3lame", "-b:a", "192k", out_mp3
], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
p.communicate(stereo.tobytes())
assert p.returncode == 0
subprocess.run(["cp", out_mp3, "ep9/S2E9-Audio-v3-FINAL.mp3"], check=True)
final_dur = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",out_mp3], text=True).strip())
print(f"DONE! {out_mp3} -> {final_dur:.2f}s ({int(final_dur//60):02d}:{int(final_dur%60):02d})")
