import os, shutil, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "/working_dir/c_897fb9dda246716b/artifacts/file_generation/ttl=63d/output"
UPLOAD_DIR = "/working_dir/c_897fb9dda246716b/user_uploaded_files/ttl=63d/user_uploaded"
AI_1080 = "/tmp/s2_ai_1080p"
TS_WORK = "/tmp/ts_work_v2"
TMP_WORK = "/tmp/s2_work_v2"
os.makedirs(AI_1080, exist_ok=True)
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

# 1. Cleanly crop watermark (bottom-right) + upscale 720p -> crisp 1920x1080@30fps with optional target_dur time-fit
def prep_ai_clip(src_name, out_name, target_dur=None):
    src_p = os.path.join(UPLOAD_DIR, src_name)
    out_p = os.path.join(AI_1080, out_name)
    if os.path.exists(out_p) and os.path.getsize(out_p) > 200000:
        return out_p
    orig_d = probe_dur(src_p)
    pts_filter = ""
    if target_dur and abs(target_dur - orig_d) > 0.05 and target_dur > orig_d:
        # Smoothly stretch slightly if shot is slightly longer than clip (e.g. 5.96s -> 6.44s)
        ratio = target_dur / orig_d
        pts_filter = f"setpts={ratio:.5f}*PTS,"
    elif target_dur and target_dur < orig_d:
        # Use exact natural speed and trim cleanly
        pass
    # Symmetric 8% crop shifted slightly up-left (x=0.04, y=0.02) so bottom-right watermark is 100% gone!
    vf = (
        f"{pts_filter}"
        "crop=iw*0.92:ih*0.92:iw*0.04:ih*0.02,"
        "scale=1920:1080:flags=lanczos,"
        "unsharp=3:3:0.45,"
        "fps=30,format=yuv420p"
    )
    cmd = ["ffmpeg", "-y", "-i", src_p, "-an", "-vf", vf]
    if target_dur:
        cmd += ["-t", f"{target_dur:.3f}"]
    cmd += ["-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30", out_p]
    run(cmd)
    print(f"Prepped AI 1080p (no watermark): {out_name} (dur={probe_dur(out_p):.2f}s)", flush=True)
    return out_p

# Pre-render fixed Colonel frame 18 (realistic scale!) to 5.72s 1080p video clip
def prep_fixed_colonel_clip():
    out_p = os.path.join(AI_1080, "ep10_fixed_colonel18.mp4")
    if os.path.exists(out_p) and os.path.getsize(out_p) > 200000:
        return out_p
    dur = 5.72
    frames = int(round(dur * 30))
    run([
        "ffmpeg", "-y", "-loop", "1", "-i", "ep10/images/18.jpg",
        "-vf", f"scale=2304:1296:force_original_aspect_ratio=increase,crop=2304:1296,zoompan=z='1.0+0.06*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps=30,format=yuv420p",
        "-frames:v", str(frames), "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-r", "30", out_p
    ])
    print(f"Prepped Fixed Colonel #18 clip: {probe_dur(out_p):.2f}s", flush=True)
    return out_p

# Trim s2m-rehook-3 cleanly
def trim_rehook3():
    out_p = f"{TMP_WORK}/s2m-rehook-3-clean.mp3"
    raw = "s2_movie/tts_audio/s2m-rehook-3.mp3"
    wav = f"{TMP_WORK}/rh3.wav"
    run(["ffmpeg", "-y", "-i", raw, "-ac", "1", "-ar", "16000", "-f", "s16le", wav])
    pcm = np.fromfile(wav, dtype=np.int16).astype(np.float32) / 32768.0
    win = int(0.05 * 16000)
    rms = np.array([np.sqrt(np.mean(pcm[i*win:(i+1)*win]**2)) for i in range(len(pcm)//win)])
    best_t = 10.2
    for i in range(int(8.0/0.05), min(len(rms), int(13.0/0.05))):
        if rms[i] < 0.015 and np.mean(rms[i:i+6]) < 0.015:
            best_t = i * 0.05 + 0.15
            break
    run(["ffmpeg", "-y", "-i", raw, "-t", f"{best_t:.2f}", "-af", f"afade=t=out:st={best_t-0.15:.2f}:d=0.15", "-b:a", "192k", out_p])
    os.remove(wav)
    return out_p

RH3_CLEAN = trim_rehook3()

# 2. Build All-AI Opening Hook (5 fast AI video beats + Persian text hook + s2m-hook.mp3!)
def build_ai_opening_hook(out_ts):
    if os.path.exists(out_ts) and os.path.getsize(out_ts) > 500000:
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
        (prep_ai_clip("gemini_generated_video_901bd6ab.mp4", "hk_0_convoy.mp4", 3.6), "۴ ماه بعد از سقوط...", 3.6),
        (prep_ai_clip("Trucks_driving_down_snowy_road_b33dde8a_720p.mp4", "hk_1_colonel_trucks.mp4", 3.8), "۶۰ بازمونده در محاصره‌ی ۳۰ سرباز", 3.8),
        (prep_ai_clip("Character_in_winter_night_animation_1479a75a_720p.mp4", "hk_2_radio.mp4", 3.4), "فقط ۴ تفنگ در برابر ارتش سرهنگ", 3.4),
        (prep_ai_clip("gemini_generated_video_29395ccc.mp4", "hk_3_explosion.mp4", 4.0), "و یه خائن توی پناهگاه!", 4.0),
        (prep_ai_clip("Animating_mountain_research_bunk…_33c94ea3_720p.mp4", "hk_4_bunker.mp4", max(3.0, round(tot - 14.8, 2))), "فصل ۲ کامل: زمستان", max(3.0, round(tot - 14.8, 2))),
    ]

    f_hook = ImageFont.truetype(FONT_LALEZAR, 78)
    b_clips = []
    for i, (vid_p, txt, d) in enumerate(beats):
        ov_png = f"{TMP_WORK}/hk_ov_{i}.png"
        ov = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.rounded_rectangle([240, 875, 1680, 995], radius=18, fill=(10, 12, 18, 215), outline=(255, 200, 50, 240), width=4)
        od.text((960, 935), txt, font=f_hook, fill=(255, 218, 55, 255), anchor="mm", direction="rtl", language="fa", stroke_width=4, stroke_fill=(0, 0, 0, 255))
        ov.save(ov_png)

        c_ts = f"{TMP_WORK}/hk_beat_{i}.ts"
        fade = ",fade=t=in:st=0:d=0.35" if i == 0 else (",fade=t=out:st=" + f"{d-0.4:.2f}:d=0.4" if i == len(beats)-1 else "")
        run([
            "ffmpeg", "-y", "-i", vid_p, "-i", ov_png,
            "-filter_complex", f"[0:v][1:v]overlay=0:0{fade},format=yuv420p[v]",
            "-map", "[v]", "-t", f"{d:.3f}",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
            "-f", "mpegts", c_ts
        ])
        os.remove(ov_png)
        b_clips.append(c_ts)

    lst = f"{TMP_WORK}/hk_list.txt"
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
    print(f"Built All-AI Opening Hook: {os.path.basename(out_ts)} ({probe_dur(out_ts):.2f}s)", flush=True)
    return out_ts

# 3. Animated Chapter / Rehook Card
def make_chapter_card(out_ts, title_fa, sub_fa, badge_fa, bg_img_path, audio_mp3=None, min_dur=3.2, accent=(255, 200, 60)):
    if os.path.exists(out_ts) and os.path.getsize(out_ts) > 250000:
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

# 4. Bake BOTH motion graphics AND AI 1080p clips seamlessly onto master audio!
def prepare_episode_ts(src_mp4, out_ts, start_s, end_s, replacements=None):
    """
    replacements: list of (clip_mp4, t0_in_src, dur_override_or_None)
    Replaces ONLY video during [t0, t0+dur] while keeping original master audio untouched!
    """
    dur = round(end_s - start_s, 3)
    if os.path.exists(out_ts) and os.path.getsize(out_ts) > 5*1024*1024 and abs(probe_dur(out_ts) - dur) < 3.0:
        print(f"SKIP {os.path.basename(out_ts)} ({probe_dur(out_ts):.2f}s)", flush=True)
        return out_ts

    replacements = replacements or []
    if not replacements:
        run([
            "ffmpeg", "-y", "-ss", f"{start_s:.3f}", "-i", src_mp4, "-t", f"{dur:.3f}",
            "-vf", f"scale=1920:1080,fps=30,fade=t=in:st=0:d=0.35,fade=t=out:st={dur-0.35:.3f}:d=0.35,format=yuv420p",
            "-af", f"afade=t=in:st=0:d=0.25,afade=t=out:st={dur-0.25:.3f}:d=0.25,aresample=48000",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "superfast", "-crf", "22", "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-ar", "48000", "-f", "mpegts", out_ts
        ])
        print(f"Prepared {os.path.basename(out_ts)} ({probe_dur(out_ts):.2f}s)", flush=True)
        return out_ts

    seg_dir = f"{TMP_WORK}/{os.path.splitext(os.path.basename(out_ts))[0]}_segs"
    os.makedirs(seg_dir, exist_ok=True)
    v_parts = []
    cur = start_s
    idx = 0
    for c_path, t0_src, d_ovr in sorted(replacements, key=lambda x: x[1]):
        c_dur = d_ovr if d_ovr else probe_dur(c_path)
        if t0_src > cur + 0.05:
            idx += 1
            p_v = f"{seg_dir}/p_{idx:02d}.ts"
            seg_d = round(t0_src - cur, 3)
            if not (os.path.exists(p_v) and os.path.getsize(p_v) > 200000):
                run([
                "ffmpeg", "-y", "-ss", f"{cur:.3f}", "-i", src_mp4, "-t", f"{seg_d:.3f}",
                "-an", "-vf", "scale=1920:1080,fps=30,format=yuv420p",
                "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "superfast", "-crf", "22", "-pix_fmt", "yuv420p", "-r", "30",
                "-f", "mpegts", p_v
                ])
            v_parts.append(p_v)
        idx += 1
        p_m = f"{seg_dir}/p_{idx:02d}_rep.ts"
        if not (os.path.exists(p_m) and os.path.getsize(p_m) > 100000):
            run([
            "ffmpeg", "-y", "-i", c_path, "-t", f"{c_dur:.3f}",
            "-an", "-vf", "scale=1920:1080,fps=30,format=yuv420p",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
            "-f", "mpegts", p_m
            ])
        v_parts.append(p_m)
        print(f"  Baked {os.path.basename(c_path)} into {os.path.basename(out_ts)} at {t0_src-start_s:.2f}s ({c_dur:.2f}s)", flush=True)
        cur = t0_src + c_dur
    if end_s > cur + 0.05:
        idx += 1
        p_v = f"{seg_dir}/p_{idx:02d}.ts"
        seg_d = round(end_s - cur, 3)
        if not (os.path.exists(p_v) and os.path.getsize(p_v) > 200000):
            run([
            "ffmpeg", "-y", "-ss", f"{cur:.3f}", "-i", src_mp4, "-t", f"{seg_d:.3f}",
            "-an", "-vf", "scale=1920:1080,fps=30,format=yuv420p",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "superfast", "-crf", "22", "-pix_fmt", "yuv420p", "-r", "30",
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
    d_got = probe_dur(out_ts)
    assert abs(d_got - dur) < 3.0, f"Duration mismatch on {out_ts}: got {d_got}, expected {dur}"
    shutil.rmtree(seg_dir, ignore_errors=True)
    print(f"Prepared {os.path.basename(out_ts)} ({d_got:.2f}s, {len(replacements)} inserts baked)", flush=True)
    return out_ts

# 5. Prepare all 1080p AI clips (watermark removed!) + Fixed Colonel #18
ai_ep1_guard    = prep_ai_clip("gemini_generated_video_582b528c.mp4", "ai_01_ep1_guard.mp4", 5.26)
ai_ep1_queue    = prep_ai_clip("gemini_generated_video_80d76211.mp4", "ai_02_ep1_queue.mp4", 4.97)
ai_ep2_advance  = prep_ai_clip("gemini_generated_video_ae5ef823.mp4", "ai_03_ep2_advance.mp4", 4.24)
ai_ep3_window   = prep_ai_clip("Animating_comic_book_winter_bliz…_fb626c90_720p.mp4", "ai_04_ep3_window.mp4", 6.44)
ai_ep4_ambush   = prep_ai_clip("gemini_generated_video_7fb45cc1.mp4", "ai_05_ep4_ambush.mp4", 5.80)
ai_ep6_boiler   = prep_ai_clip("Hero_animation_in_boiler_room_dacae406_720p.mp4", "ai_06_ep6_boiler.mp4", 5.53)
ai_ep7_convoy   = prep_ai_clip("Trucks_driving_down_snowy_road_b33dde8a_720p.mp4", "ai_07_ep7_convoy.mp4", 7.00)
ai_ep7_radio    = prep_ai_clip("Character_in_winter_night_animation_1479a75a_720p.mp4", "ai_08_ep7_radio.mp4", 5.80)
ai_ep8_bunker   = prep_ai_clip("Animating_mountain_research_bunk…_33c94ea3_720p.mp4", "ai_09_ep8_bunker.mp4", 5.20)
ai_ep10_flare   = prep_ai_clip("Masked_guard_ducking_behind_wall_90edec8a_720p.mp4", "ai_10_ep10_flare.mp4", 5.86)
fix_ep10_col18  = prep_fixed_colonel_clip()
ai_ep10_radio   = prep_ai_clip("Animating_vintage_truck_dashboar…_424bfbad_720p.mp4", "ai_11_ep10_radio.mp4", 3.90)

# 6. Assemble Full Season 2 Movie v2 (Clean Act Breaks + 11 AI Clips + 11 Motions + Fixed Colonel #18!)
SEGMENTS = []

SEGMENTS.append(("شروع و قلاب فصل ۲", build_ai_opening_hook(f"{TS_WORK}/00_opening_hook.ts")))

SEGMENTS.append(("پرده اول: ورود به زمستان (قسمت ۱ تا ۵)", prepare_episode_ts(
    "/tmp/s2_src/ep1_5.mp4", f"{TS_WORK}/01_ep1_5.ts", 0.0, 2538.0,
    replacements=[
        (ai_ep1_guard,   235.91, 5.26),
        (ai_ep1_queue,   543.21, 4.97),
        (ai_ep2_advance, 962.54, 4.24),
        (ai_ep3_window, 1322.14, 6.44),
        (ai_ep4_ambush, 1983.41, 5.80),
    ]
)))
if os.path.exists("/tmp/s2_src/ep1_5.mp4"):
    os.remove("/tmp/s2_src/ep1_5.mp4")

SEGMENTS.append(("پرده دوم: تله‌ی کارخانه (قسمت ۶)", make_chapter_card(
    f"{TS_WORK}/02_card_ep6.ts", "تله‌ی کارخانه", "روز ۱۲۵ — تعقیب در برف عمیق", "پرده دوم",
    "ep10/images/01.jpg", audio_mp3=None, min_dur=3.2
)))
SEGMENTS.append((None, prepare_episode_ts(
    "/tmp/s2_src/ep6.mp4", f"{TS_WORK}/03_ep6.ts", 24.80, 463.80,
    replacements=[(ai_ep6_boiler, 275.47, 5.53)]
)))
if os.path.exists("/tmp/s2_src/ep6.mp4"):
    os.remove("/tmp/s2_src/ep6.mp4")

# Act Break Rehook 1 -> EP7 trimmed from 17.80s (removes duplicate flash-forward!)
SEGMENTS.append(("پرده سوم: شبِ محاصره (قسمت ۷)", make_chapter_card(
    f"{TS_WORK}/04_rehook1_ep7.ts", "شبِ محاصره", "روز ۱۲۶ — ۳۰ سرباز در برابر ۴ تفنگ", "پرده سوم",
    "ep10/images/02.jpg", audio_mp3="s2_movie/tts_audio/s2m-rehook-1.mp3"
)))
SEGMENTS.append((None, prepare_episode_ts(
    "s2_movie/sources/ep7.mp4", f"{TS_WORK}/05_ep7_motions.ts", 17.80, 350.80,
    replacements=[
        (f"{OUT_DIR}/EP7-Motion-01-Force-Comparison.mp4", 35.40, None),
        (f"{OUT_DIR}/EP7-Motion-02-Ice-Slope-Trap.mp4", 98.04, None),
        (ai_ep7_convoy, 139.00, 7.00),
        (ai_ep7_radio,  215.23, 5.80),
        (f"{OUT_DIR}/EP7-Motion-03-Temperature-Inversion.mp4", 271.04, None),
    ]
)))

# Clean silent card -> EP8 (avoids back-to-back spoken rehooks)
SEGMENTS.append(("پرده چهارم: رازِ کیفِ دکتر (قسمت ۸)", make_chapter_card(
    f"{TS_WORK}/06_card_ep8.ts", "رازِ کیفِ دکتر", "روز ۱۲۷ — محفظه‌ی سرد و نقشه‌ی حمله", "پرده چهارم",
    "ep10/images/41.jpg", audio_mp3=None, min_dur=3.2
)))
SEGMENTS.append((None, prepare_episode_ts(
    "s2_movie/sources/ep8.mp4", f"{TS_WORK}/07_ep8_motions.ts", 13.50, 336.00,
    replacements=[
        (f"{OUT_DIR}/EP8-Motion-01-Virus-Resistance.mp4", 104.50, None),
        (ai_ep8_bunker, 150.87, 5.20),
        (f"{OUT_DIR}/EP8-Motion-02-Colonel-Map-Alert.mp4", 295.70, None),
    ]
)))

# Act Break Rehook 3 -> EP9
SEGMENTS.append(("پرده پنجم: خائن در ایستگاه (قسمت ۹)", make_chapter_card(
    f"{TS_WORK}/08_rehook3_ep9.ts", "خائن در ایستگاه", "نیمه‌شب روز ۱۲۷ — شکار جاسوس و نقشه‌ی فریب", "پرده پنجم",
    "ep9/images/01.jpg", audio_mp3=RH3_CLEAN
)))
SEGMENTS.append((None, prepare_episode_ts(
    "s2_movie/sources/ep9.mp4", f"{TS_WORK}/09_ep9_motions.ts", 0.0, 301.80,
    replacements=[
        (f"{OUT_DIR}/EP9-Motion-01-Signal-Radar.mp4", 104.60, None),
        (f"{OUT_DIR}/EP9-Motion-02-Deception-Routes.mp4", 228.50, None),
        (f"{OUT_DIR}/EP9-Motion-03-Six-Trucks-Split.mp4", 274.50, None),
    ]
)))

# Clean silent card -> EP10 (with flare AI + Fixed Colonel #18 + sunrise radio AI!)
SEGMENTS.append(("پرده پایانی: طلوعِ آخرِ زمستان (قسمت ۱۰)", make_chapter_card(
    f"{TS_WORK}/10_card_ep10.ts", "طلوعِ آخرِ زمستان", "سحرگاه روز ۱۲۸ — تله‌ی گازوئیل و فرار به شمال", "پرده پایانی",
    "ep10/images/14.jpg", audio_mp3=None, min_dur=3.2
)))
SEGMENTS.append((None, prepare_episode_ts(
    os.path.realpath("s2_movie/sources/ep10.mp4"), f"{TS_WORK}/11_ep10.ts", 0.0, 268.95,
    replacements=[
        (ai_ep10_flare,  78.38, 5.86),
        (fix_ep10_col18, 104.48, 5.72),
        (ai_ep10_radio,  261.20, 3.90),
    ]
)))

SEGMENTS.append(("پایان فصل ۲ و تیزر فصل ۳", make_chapter_card(
    f"{TS_WORK}/12_end_card.ts", "ادامه در فصل ۳...", "کوهستان شمال و آزمایشگاه مرموز — زمستان هنوز تمام نشده", "پایان فصل دوم",
    "ep10/images/48.jpg", audio_mp3=None, min_dur=4.5, accent=(100, 225, 255)
)))

# 7. Mux all verified TS segments -> /tmp/FINAL_MP4, clean work dirs, move to OUT_DIR!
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

print(f"Muxing v2 movie (~{cur_t:.1f}s) into final MP4...", flush=True)
run([
    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt,
    "-c:v", "copy", "-c:a", "copy", "-bsf:a", "aac_adtstoasc",
    "-movflags", "+faststart", FINAL_OUT
])

shutil.rmtree(TS_WORK, ignore_errors=True)
shutil.rmtree(TMP_WORK, ignore_errors=True)
shutil.rmtree(AI_1080, ignore_errors=True)
pass

v_dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", FINAL_OUT], text=True).strip())
a_dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration", "-of", "csv=p=0", FINAL_OUT], text=True).strip())
sz_mb = os.path.getsize(FINAL_OUT) / (1024 * 1024)
print(f"FULL SEASON 2 MOVIE v2 READY: {FINAL_OUT}", flush=True)
print(f"  video={v_dur:.2f}s ({int(v_dur//60):02d}:{v_dur%60:04.1f}) | audio={a_dur:.2f}s | drift={abs(v_dur-a_dur):.3f}s | {sz_mb:.1f} MB", flush=True)
print("\n=== YOUTUBE CHAPTERS v2 ===")
for ch in chapters:
    print(ch)
with open("s2_movie/youtube_chapters.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(chapters) + "\n")
