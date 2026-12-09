import os, shutil, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "/working_dir/c_897fb9dda246716b/artifacts/file_generation/ttl=63d/output"
TS_WORK = "/working_dir/c_897fb9dda246716b/s2_movie/ts_work"
TMP_WORK = "/tmp/s2_build_tmp"
os.makedirs(TS_WORK, exist_ok=True)
os.makedirs(TMP_WORK, exist_ok=True)

FONT_LALEZAR = "/working_dir/c_b47198a59f972a9a/repo_s2/video/public/fonts/Lalezar-Regular.ttf"
FONT_VAZIR_B = "/working_dir/c_b47198a59f972a9a/repo_s2/video/public/fonts/Vazirmatn-Black.ttf"
FONT_VAZIR_S = "/working_dir/c_b47198a59f972a9a/repo_s2/video/public/fonts/Vazirmatn-SemiBold.ttf"

def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

def probe_dur(p):
    return float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p
    ], text=True).strip())

# 1. Trim s2m-rehook-3.mp3 cleanly before its duplicate second read (~10.25s)
def trim_rehook3():
    out_p = f"{TMP_WORK}/s2m-rehook-3-clean.mp3"
    raw = "s2_movie/tts_audio/s2m-rehook-3.mp3"
    wav = f"{TMP_WORK}/rh3.wav"
    run(["ffmpeg", "-y", "-i", raw, "-ac", "1", "-ar", "16000", "-f", "s16le", wav])
    pcm = np.fromfile(wav, dtype=np.int16).astype(np.float32) / 32768.0
    sr = 16000
    win = int(0.05 * sr)
    rms = np.array([np.sqrt(np.mean(pcm[i*win:(i+1)*win]**2)) for i in range(len(pcm)//win)])
    best_t = 10.2
    for i in range(int(8.0/0.05), min(len(rms), int(13.0/0.05))):
        if rms[i] < 0.015 and np.mean(rms[i:i+6]) < 0.015:
            best_t = i * 0.05 + 0.15
            break
    run(["ffmpeg", "-y", "-i", raw, "-t", f"{best_t:.2f}", "-af", f"afade=t=out:st={best_t-0.15:.2f}:d=0.15", "-b:a", "192k", out_p])
    os.remove(wav)
    print(f"Trimmed s2m-rehook-3 at {best_t:.2f}s (dur={probe_dur(out_p):.2f}s)", flush=True)
    return out_p

RH3_CLEAN = trim_rehook3()

# 2. Build Cold-Viewer Option 2 Opening Hook directly to .ts
def build_opening_hook(out_ts):
    if os.path.exists(out_ts) and os.path.getsize(out_ts) > 500000:
        print(f'SKIP {os.path.basename(out_ts)} ({probe_dur(out_ts):.2f}s)', flush=True)
        return out_ts
    hook_mp3 = "s2_movie/tts_audio/s2m-hook.mp3"
    h_dur = probe_dur(hook_mp3)
    tot = round(h_dur + 0.8, 2)
    hook_aud = f"{TMP_WORK}/hook_aud.m4a"
    run([
        "ffmpeg", "-y", "-i", hook_mp3,
        "-f", "lavfi", "-i", f"anoisesrc=color=brown:amplitude=0.022:d={tot}",
        "-filter_complex",
        f"[0:a]adelay=200|200,apad=pad_dur=0.6,loudnorm=I=-16:TP=-1.5:LRA=9[v];"
        f"[1:a]lowpass=f=220,afade=t=in:st=0:d=0.3,afade=t=out:st={tot-0.5:.2f}:d=0.5[bg];"
        f"[v][bg]amix=inputs=2:duration=first:dropout_transition=0,aresample=48000[a]",
        "-map", "[a]", "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-t", f"{tot:.2f}", hook_aud
    ])

    beats = [
        ("ep10/images/02.jpg", "۴ ماه بعد از سقوط...", 3.0),
        ("ep10/images/14.jpg", "یه محفظه‌ی مرموز… ۶۰ بازمونده در خطر", 3.4),
        ("ep10/images/03.jpg", "فقط ۴ تفنگ در برابر ۳۰ سرباز", 3.2),
        ("ep10/images/35.jpg", "و یه خائن توی پناهگاه!", 3.4),
        ("user_uploaded_files/ttl=63d/tool_generated/watermarked_img_12999946219180911706.jpg", "فصل ۲ کامل: زمستان", max(2.2, round(tot - 13.0, 2))),
    ]
    b_clips = []
    f_hook = ImageFont.truetype(FONT_LALEZAR, 78)
    for i, (img_p, txt, d) in enumerate(beats):
        im = Image.open(img_p).convert("RGBA").resize((1920, 1080), Image.Resampling.LANCZOS)
        ov = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.rounded_rectangle([240, 875, 1680, 995], radius=18, fill=(10, 12, 18, 215), outline=(255, 200, 50, 240), width=4)
        od.text((960, 935), txt, font=f_hook, fill=(255, 218, 55, 255), anchor="mm", direction="rtl", language="fa", stroke_width=4, stroke_fill=(0, 0, 0, 255))
        p_png = f"{TMP_WORK}/hook_b{i}.png"
        Image.alpha_composite(im, ov).convert("RGB").save(p_png)
        c_ts = f"{TMP_WORK}/hook_b{i}.ts"
        fr = int(round(d * 30))
        fade = ",fade=t=in:st=0:d=0.35" if i == 0 else (",fade=t=out:st=" + f"{d-0.4:.2f}:d=0.4" if i == len(beats)-1 else "")
        run([
            "ffmpeg", "-y", "-loop", "1", "-i", p_png,
            "-vf", f"scale=2208:1242,zoompan=z='1.0+0.08*on/{fr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={fr}:s=1920x1080:fps=30{fade},format=yuv420p",
            "-frames:v", str(fr), "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-r", "30",
            "-f", "mpegts", c_ts
        ])
        os.remove(p_png)
        b_clips.append(c_ts)

    lst = f"{TMP_WORK}/hook_list.txt"
    with open(lst, "w") as f:
        for c in b_clips:
            f.write(f"file '{os.path.abspath(c)}'\n")
    run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", hook_aud,
        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-ar", "48000",
        "-shortest", "-f", "mpegts", out_ts
    ])
    for c in b_clips + [hook_aud, lst]:
        if os.path.exists(c):
            os.remove(c)
    print(f"Built Opening Hook: {os.path.basename(out_ts)} ({probe_dur(out_ts):.2f}s)", flush=True)
    return out_ts

# 3. Build animated Persian Chapter / Rehook Cards directly to .ts
def make_chapter_card(out_ts, title_fa, sub_fa, badge_fa, bg_img_path, audio_mp3=None, min_dur=3.6, accent=(255, 200, 60)):
    if os.path.exists(out_ts) and os.path.getsize(out_ts) > 300000:
        print(f'SKIP {os.path.basename(out_ts)} ({probe_dur(out_ts):.2f}s)', flush=True)
        return out_ts
    aud_norm = f"{TMP_WORK}/{os.path.basename(out_ts)}.m4a"
    if audio_mp3:
        a_dur = probe_dur(audio_mp3)
        dur = round(a_dur + 0.9, 2)
        run([
            "ffmpeg", "-y", "-i", audio_mp3,
            "-f", "lavfi", "-i", f"anoisesrc=color=pink:amplitude=0.012:d={dur}",
            "-filter_complex",
            f"[0:a]adelay=350|350,apad=pad_dur=0.6,loudnorm=I=-16:TP=-1.5:LRA=9[v];"
            f"[1:a]lowpass=f=320,afade=t=in:st=0:d=0.4,afade=t=out:st={dur-0.5:.2f}:d=0.5[bg];"
            f"[v][bg]amix=inputs=2:duration=first:dropout_transition=0,aresample=48000[a]",
            "-map", "[a]", "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-t", f"{dur:.2f}", aud_norm
        ])
    else:
        dur = min_dur
        run([
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"anoisesrc=color=brown:amplitude=0.025:d={dur}",
            "-af", f"lowpass=f=240,afade=t=in:st=0:d=0.5,afade=t=out:st={dur-0.6:.2f}:d=0.6,aresample=48000",
            "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-t", f"{dur:.2f}", aud_norm
        ])

    card_png = f"{TMP_WORK}/{os.path.basename(out_ts)}.png"
    im = Image.open(bg_img_path).convert("RGBA").resize((1920, 1080), Image.Resampling.LANCZOS)
    dark = Image.new("RGBA", (1920, 1080), (8, 12, 20, 188))
    im = Image.alpha_composite(im, dark)
    od = ImageDraw.Draw(im)
    od.rounded_rectangle([90, 80, 1830, 1000], radius=24, outline=accent + (210,), width=4)
    od.rounded_rectangle([710, 290, 1210, 360], radius=14, fill=(180, 35, 30, 230), outline=accent + (255,), width=3)
    f_b = ImageFont.truetype(FONT_VAZIR_B, 34)
    f_t = ImageFont.truetype(FONT_LALEZAR, 118)
    f_s = ImageFont.truetype(FONT_VAZIR_S, 42)
    od.text((960, 325), badge_fa, font=f_b, fill=(255, 250, 235, 255), anchor="mm", direction="rtl", language="fa")
    od.text((960, 520), title_fa, font=f_t, fill=accent + (255,), anchor="mm", direction="rtl", language="fa", stroke_width=6, stroke_fill=(0, 0, 0, 255))
    od.text((960, 675), sub_fa, font=f_s, fill=(235, 242, 250, 255), anchor="mm", direction="rtl", language="fa", stroke_width=2, stroke_fill=(0, 0, 0, 255))
    im.convert("RGB").save(card_png)

    frames = int(round(dur * 30))
    run([
        "ffmpeg", "-y", "-loop", "1", "-i", card_png, "-i", aud_norm,
        "-vf", f"scale=2112:1188,zoompan=z='1.0+0.04*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps=30,fade=t=in:st=0:d=0.45,fade=t=out:st={dur-0.45:.2f}:d=0.45,format=yuv420p",
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-ar", "48000", "-shortest", "-f", "mpegts", out_ts
    ])
    os.remove(card_png)
    os.remove(aud_norm)
    print(f"Built card: {os.path.basename(out_ts)} ({probe_dur(out_ts):.2f}s)", flush=True)
    return out_ts

# 4. Prepare episode directly to Annex-B .ts (with optional Whisper-synced motions)
def prepare_episode_ts(src_mp4, out_ts, start_s, end_s, motions=None, fast_copy=False):
    dur = round(end_s - start_s, 3)
    if os.path.exists(out_ts) and os.path.getsize(out_ts) > 5*1024*1024 and abs(probe_dur(out_ts) - dur) < 3.0:
        print(f'SKIP {os.path.basename(out_ts)} ({probe_dur(out_ts):.2f}s)', flush=True)
        return out_ts
    if not motions and fast_copy:
        run([
            "ffmpeg", "-y", "-ss", f"{start_s:.3f}", "-i", src_mp4, "-t", f"{dur:.3f}",
            "-c:v", "copy", "-bsf:v", "h264_mp4toannexb",
            "-af", f"afade=t=in:st=0:d=0.25,afade=t=out:st={dur-0.25:.3f}:d=0.25,aresample=48000",
            "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-ar", "48000", "-f", "mpegts", out_ts
        ])
        d_got = probe_dur(out_ts)
        assert abs(d_got - dur) < 3.0, f"Duration mismatch on {out_ts}: got {d_got}, expected {dur}"
        print(f"Fast-copied {os.path.basename(out_ts)} ({d_got:.2f}s)", flush=True)
        return out_ts
    if not motions:
        run([
            "ffmpeg", "-y", "-ss", f"{start_s:.3f}", "-i", src_mp4, "-t", f"{dur:.3f}",
            "-vf", f"scale=1920:1080,fps=30,fade=t=in:st=0:d=0.35,fade=t=out:st={dur-0.35:.3f}:d=0.35,format=yuv420p",
            "-af", f"afade=t=in:st=0:d=0.25,afade=t=out:st={dur-0.25:.3f}:d=0.25,aresample=48000",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-ar", "48000", "-f", "mpegts", out_ts
        ])
        d_got = probe_dur(out_ts)
        assert abs(d_got - dur) < 3.0, f"Duration mismatch on {out_ts}: got {d_got}, expected {dur}"
        print(f"Prepared {os.path.basename(out_ts)} ({d_got:.2f}s)", flush=True)
        return out_ts

    seg_dir = f"{TMP_WORK}/{os.path.splitext(os.path.basename(out_ts))[0]}_segs"
    if os.path.exists(seg_dir):
        shutil.rmtree(seg_dir)
    os.makedirs(seg_dir, exist_ok=True)
    v_parts = []
    cur = start_s
    idx = 0
    for m_path, t0_src in sorted(motions, key=lambda x: x[1]):
        m_dur = probe_dur(m_path)
        if t0_src > cur + 0.05:
            idx += 1
            p_v = f"{seg_dir}/p_{idx:02d}.ts"
            seg_d = round(t0_src - cur, 3)
            run([
                "ffmpeg", "-y", "-ss", f"{cur:.3f}", "-i", src_mp4, "-t", f"{seg_d:.3f}",
                "-an", "-vf", "scale=1920:1080,fps=30,format=yuv420p",
                "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-r", "30",
                "-f", "mpegts", p_v
            ])
            v_parts.append(p_v)
        idx += 1
        p_m = f"{seg_dir}/p_{idx:02d}_mot.ts"
        run([
            "ffmpeg", "-y", "-i", m_path, "-t", f"{m_dur:.3f}",
            "-an", "-vf", "scale=1920:1080,fps=30,format=yuv420p",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-r", "30",
            "-f", "mpegts", p_m
        ])
        v_parts.append(p_m)
        print(f"  Baked {os.path.basename(m_path)} into {os.path.basename(out_ts)} at {t0_src-start_s:.2f}s ({m_dur:.2f}s)", flush=True)
        cur = t0_src + m_dur
    if end_s > cur + 0.05:
        idx += 1
        p_v = f"{seg_dir}/p_{idx:02d}.ts"
        seg_d = round(end_s - cur, 3)
        run([
            "ffmpeg", "-y", "-ss", f"{cur:.3f}", "-i", src_mp4, "-t", f"{seg_d:.3f}",
            "-an", "-vf", "scale=1920:1080,fps=30,format=yuv420p",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-r", "30",
            "-f", "mpegts", p_v
        ])
        v_parts.append(p_v)

    lst = f"{seg_dir}/list.txt"
    with open(lst, "w") as f:
        for vp in v_parts:
            f.write(f"file '{os.path.abspath(vp)}'\n")
    run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst,
        "-ss", f"{start_s:.3f}", "-i", src_mp4, "-t", f"{dur:.3f}",
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy",
        "-af", f"afade=t=in:st=0:d=0.25,afade=t=out:st={dur-0.25:.3f}:d=0.25,aresample=48000",
        "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-ar", "48000", "-shortest", "-f", "mpegts", out_ts
    ])
    shutil.rmtree(seg_dir, ignore_errors=True)
    d_got = probe_dur(out_ts)
    assert abs(d_got - dur) < 3.0, f"Duration mismatch on {out_ts}: got {d_got}, expected {dur}"
    print(f"Prepared {os.path.basename(out_ts)} ({d_got:.2f}s, {len(motions)} motions baked)", flush=True)
    return out_ts

# 5. Build all 13 segments cleanly into TS_WORK!
SEGMENTS = []

SEGMENTS.append(("شروع و قلاب فصل ۲", build_opening_hook(f"{TS_WORK}/00_opening_hook.ts")))

SEGMENTS.append(("پرده اول: ورود به زمستان (قسمت ۱ تا ۵)", prepare_episode_ts(
    "/tmp/s2_src/ep1_5.mp4", f"{TS_WORK}/01_ep1_5.ts", 0.0, 2538.0, fast_copy=True
)))
# Immediately free 798 MB in /tmp!
if os.path.exists("/tmp/s2_src/ep1_5.mp4"):
    os.remove("/tmp/s2_src/ep1_5.mp4")

SEGMENTS.append(("پرده دوم: تله‌ی کارخانه (قسمت ۶)", make_chapter_card(
    f"{TS_WORK}/02_card_ep6.ts", "تله‌ی کارخانه", "روز ۱۲۵ — تعقیب در برف عمیق", "پرده دوم",
    "ep10/images/01.jpg", audio_mp3=None, min_dur=3.4
)))
SEGMENTS.append((None, prepare_episode_ts(
    "/tmp/s2_src/ep6.mp4", f"{TS_WORK}/03_ep6.ts", 24.80, 463.80
)))
if os.path.exists("/tmp/s2_src/ep6.mp4"):
    os.remove("/tmp/s2_src/ep6.mp4")

SEGMENTS.append(("پرده سوم: شبِ محاصره (قسمت ۷)", make_chapter_card(
    f"{TS_WORK}/04_rehook1_ep7.ts", "شبِ محاصره", "روز ۱۲۶ — ۳۰ سرباز در برابر ۴ تفنگ", "پرده سوم",
    "ep10/images/02.jpg", audio_mp3="s2_movie/tts_audio/s2m-rehook-1.mp3"
)))
SEGMENTS.append((None, prepare_episode_ts(
    "s2_movie/sources/ep7.mp4", f"{TS_WORK}/05_ep7_motions.ts", 0.0, 350.80,
    motions=[
        (f"{OUT_DIR}/EP7-Motion-01-Force-Comparison.mp4", 35.40),
        (f"{OUT_DIR}/EP7-Motion-02-Ice-Slope-Trap.mp4", 98.04),
        (f"{OUT_DIR}/EP7-Motion-03-Temperature-Inversion.mp4", 271.04),
    ]
)))

SEGMENTS.append(("پرده چهارم: رازِ کیفِ دکتر (قسمت ۸)", make_chapter_card(
    f"{TS_WORK}/06_rehook2_ep8.ts", "رازِ کیفِ دکتر", "روز ۱۲۷ — محفظه‌ی سرد و نقشه‌ی حمله", "پرده چهارم",
    "ep10/images/41.jpg", audio_mp3="s2_movie/tts_audio/s2m-rehook-2.mp3"
)))
SEGMENTS.append((None, prepare_episode_ts(
    "s2_movie/sources/ep8.mp4", f"{TS_WORK}/07_ep8_motions.ts", 13.50, 336.00,
    motions=[
        (f"{OUT_DIR}/EP8-Motion-01-Virus-Resistance.mp4", 104.50),
        (f"{OUT_DIR}/EP8-Motion-02-Colonel-Map-Alert.mp4", 295.70),
    ]
)))

SEGMENTS.append(("پرده پنجم: خائن در ایستگاه (قسمت ۹)", make_chapter_card(
    f"{TS_WORK}/08_rehook3_ep9.ts", "خائن در ایستگاه", "نیمه‌شب روز ۱۲۷ — شکار جاسوس و نقشه‌ی فریب", "پرده پنجم",
    "ep9/images/01.jpg", audio_mp3=RH3_CLEAN
)))
SEGMENTS.append((None, prepare_episode_ts(
    "s2_movie/sources/ep9.mp4", f"{TS_WORK}/09_ep9_motions.ts", 0.0, 301.80,
    motions=[
        (f"{OUT_DIR}/EP9-Motion-01-Signal-Radar.mp4", 104.60),
        (f"{OUT_DIR}/EP9-Motion-02-Deception-Routes.mp4", 228.50),
        (f"{OUT_DIR}/EP9-Motion-03-Six-Trucks-Split.mp4", 274.50),
    ]
)))

SEGMENTS.append(("پرده پایانی: طلوعِ آخرِ زمستان (قسمت ۱۰)", make_chapter_card(
    f"{TS_WORK}/10_rehook4_ep10.ts", "طلوعِ آخرِ زمستان", "سحرگاه روز ۱۲۸ — تله‌ی گازوئیل و فرار به شمال", "پرده پایانی",
    "ep10/images/14.jpg", audio_mp3="s2_movie/tts_audio/s2m-rehook-4.mp3"
)))
SEGMENTS.append((None, prepare_episode_ts(
    os.path.realpath("s2_movie/sources/ep10.mp4"), f"{TS_WORK}/11_ep10.ts", 0.0, 268.95, fast_copy=True
)))

SEGMENTS.append(("پایان فصل ۲ و تیزر فصل ۳", make_chapter_card(
    f"{TS_WORK}/12_end_card.ts", "ادامه در فصل ۳...", "کوهستان شمال و آزمایشگاه مرموز — زمستان هنوز تمام نشده", "پایان فصل دوم",
    "ep10/images/48.jpg", audio_mp3=None, min_dur=4.5, accent=(100, 225, 255)
)))

# 6. Concatenate all .ts segments into /tmp/FINAL_MP4 (3.7GB free in /tmp!), then clean TS_WORK & move to OUT_DIR!
concat_txt = f"{TS_WORK}/ts_concat.txt"
chapters = []
cur_t = 0.0
with open(concat_txt, "w") as f:
    for label, p in SEGMENTS:
        d = probe_dur(p)
        if label:
            mm, ss = int(cur_t // 60), int(cur_t % 60)
            chapters.append(f"{mm:02d}:{ss:02d} {label}")
        f.write(f"file '{os.path.abspath(p)}'\n")
        cur_t += d

FINAL_TMP = "/tmp/S2-FULL-MOVIE-Zemestan-EP1-to-EP10-1080p-FINAL.mp4"
FINAL_OUT = f"{OUT_DIR}/S2-FULL-MOVIE-Zemestan-EP1-to-EP10-1080p-FINAL.mp4"

print(f"Muxing all 13 verified TS segments (expected ~{cur_t:.1f}s) into final MP4...", flush=True)
run([
    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt,
    "-c:v", "copy", "-c:a", "copy", "-bsf:a", "aac_adtstoasc",
    "-movflags", "+faststart", FINAL_TMP
])

shutil.rmtree(TS_WORK, ignore_errors=True)
shutil.rmtree(TMP_WORK, ignore_errors=True)
shutil.move(FINAL_TMP, FINAL_OUT)

v_dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", FINAL_OUT], text=True).strip())
a_dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration", "-of", "csv=p=0", FINAL_OUT], text=True).strip())
sz_mb = os.path.getsize(FINAL_OUT) / (1024 * 1024)
assert v_dur > 4250, f"Final video unexpectedly short: {v_dur:.2f}s!"
print(f"FULL SEASON 2 MOVIE READY: {FINAL_OUT}", flush=True)
print(f"  video={v_dur:.2f}s ({int(v_dur//60):02d}:{v_dur%60:04.1f}) | audio={a_dur:.2f}s | drift={abs(v_dur-a_dur):.3f}s | {sz_mb:.1f} MB", flush=True)
print("\n=== YOUTUBE CHAPTERS ===")
for ch in chapters:
    print(ch)
with open("s2_movie/youtube_chapters.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(chapters) + "\n")
