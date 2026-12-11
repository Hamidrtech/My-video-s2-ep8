import os, sys, shutil, subprocess, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "/working_dir/c_897fb9dda246716b/artifacts/file_generation/ttl=63d/output"
UPLOAD_DIR = "/working_dir/c_897fb9dda246716b/user_uploaded_files/ttl=63d/user_uploaded"
GEN_DIR = "/working_dir/c_897fb9dda246716b/user_uploaded_files/ttl=63d/tool_generated"
AI_1080 = "/tmp/s2_ai_v3"
TS_WORK = "/tmp/s2_ts_v3"
TMP_WORK = "/tmp/s2_tmp_v3"
V2_SRC = "/tmp/v2_src.mp4"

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

# 1. Clean AI clip prep: Gemini clips get exact delogo on sparkle + 4% edge trim; Flow clips get clean 3% trim!
def prep_ai_clip(src_name, out_name, target_dur=None):
    src_p = os.path.join(UPLOAD_DIR, src_name)
    out_p = os.path.join(AI_1080, out_name)
    if os.path.exists(out_p) and os.path.getsize(out_p) > 200000:
        return out_p
    orig_d = probe_dur(src_p)
    pts_filter = ""
    if target_dur and target_dur > orig_d + 0.05:
        ratio = target_dur / orig_d
        pts_filter = f"setpts={ratio:.5f}*PTS,"
    is_gemini = src_name.startswith("gemini_generated_video_")
    if is_gemini:
        # Verified exact sparkle bbox on 1280x720: x=1137..1182, y=577..622
        wm_filter = "delogo=x=1132:y=572:w=56:h=56,crop=iw*0.96:ih*0.96:iw*0.02:ih*0.02,"
    else:
        wm_filter = "crop=iw*0.97:ih*0.97:iw*0.015:ih*0.015,"
    vf = (
        f"{pts_filter}{wm_filter}"
        "scale=1920:1080:flags=lanczos,"
        "unsharp=3:3:0.45,"
        "fps=30,format=yuv420p"
    )
    cmd = ["ffmpeg", "-y", "-i", src_p, "-an", "-vf", vf]
    if target_dur:
        cmd += ["-t", f"{target_dur:.3f}"]
    cmd += ["-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30", out_p]
    run(cmd)
    print(f"Prepped AI v3 (0% watermark): {out_name} ({probe_dur(out_p):.2f}s)", flush=True)
    return out_p

def prep_still_zoom(img_path, out_name, dur, zoom_amt=0.05):
    out_p = os.path.join(AI_1080, out_name)
    if os.path.exists(out_p) and os.path.getsize(out_p) > 150000:
        return out_p
    frames = int(round(dur * 30))
    run([
        "ffmpeg", "-y", "-loop", "1", "-i", img_path,
        "-vf", f"scale=2304:1296:force_original_aspect_ratio=increase,crop=2304:1296,zoompan=z='1.0+{zoom_amt}*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps=30,format=yuv420p",
        "-frames:v", str(frames), "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30", out_p
    ])
    print(f"Prepped Still Zoom: {out_name} ({probe_dur(out_p):.2f}s)", flush=True)
    return out_p

def make_corner_hud_png(text_fa, sub_fa, out_png):
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    od = ImageDraw.Draw(im)
    # Sleek top-right RTL pill badge (non-intrusive, 2.5s fade in/out)
    od.rounded_rectangle([1260, 48, 1872, 152], radius=16, fill=(10, 14, 22, 205), outline=(255, 205, 65, 235), width=3)
    od.rectangle([1858, 62, 1866, 138], fill=(230, 60, 45, 255))
    f_t = ImageFont.truetype(FONT_LALEZAR, 44)
    f_s = ImageFont.truetype(FONT_VAZIR_S, 24)
    od.text((1840, 82), text_fa, font=f_t, fill=(255, 220, 75, 255), anchor="rm", direction="rtl", language="fa")
    od.text((1840, 126), sub_fa, font=f_s, fill=(230, 238, 248, 255), anchor="rm", direction="rtl", language="fa")
    im.save(out_png)
    return out_png

# 2. All-AI Opening Hook (100% watermark-free!)
def build_opening_hook(out_ts):
    if os.path.exists(out_ts) and os.path.getsize(out_ts) > 500000:
        print(f"SKIP {os.path.basename(out_ts)}", flush=True)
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
    print(f"Built Opening Hook v3: {probe_dur(out_ts):.2f}s", flush=True)
    return out_ts

def grab_frame_clip(src_mp4, t_sec, out_name, dur):
    out_p = os.path.join(AI_1080, out_name)
    if os.path.exists(out_p) and os.path.getsize(out_p) > 80000:
        return out_p
    jpg = f"{TMP_WORK}/{out_name}.jpg"
    run(["ffmpeg", "-y", "-ss", f"{t_sec:.3f}", "-i", src_mp4, "-frames:v", "1", "-q:v", "2", jpg])
    prep_still_zoom(jpg, out_name, dur, zoom_amt=0.025)
    os.remove(jpg)
    return out_p

# 3. Surgical Segment Engine for EP1-EP5 (from V2_SRC [23.40s .. 2559.70s])
def build_ep1_5_v3(out_ts):
    if os.path.exists(out_ts) and os.path.getsize(out_ts) > 50*1024*1024:
        print(f"SKIP {os.path.basename(out_ts)} ({probe_dur(out_ts):.2f}s)", flush=True)
        return out_ts

    # Pre-build replacement clips for EP1-5
    ai_01 = prep_ai_clip("gemini_generated_video_582b528c.mp4", "ai_01_ep1_guard.mp4", 5.26)
    ai_02 = prep_ai_clip("gemini_generated_video_80d76211.mp4", "ai_02_ep1_queue.mp4", 4.97)
    ai_03 = prep_ai_clip("gemini_generated_video_ae5ef823.mp4", "ai_03_ep2_advance.mp4", 4.24)
    ai_05 = prep_ai_clip("gemini_generated_video_7fb45cc1.mp4", "ai_05_ep4_ambush.mp4", 5.80)

    fix_0250 = grab_frame_clip(V2_SRC, 170.60, "fix_0250_pebbles.mp4", 1.40)
    fix_0400 = grab_frame_clip(V2_SRC, 240.30, "fix_0400_door.mp4", 0.70)
    fix_0703 = grab_frame_clip(V2_SRC, 421.50, "fix_0703_greenhouse.mp4", 0.85)
    fix_0816 = prep_still_zoom(f"{GEN_DIR}/watermarked_img_8584191164147937504.jpg", "fix_0816_night_wheelbarrow.mp4", 5.00, zoom_amt=0.05)
    fix_1736 = grab_frame_clip(V2_SRC, 1052.00, "fix_1736_guard_kiln.mp4", 2.85)
    fix_1822 = grab_frame_clip(V2_SRC, 1099.00, "fix_1822_guard_kiln2.mp4", 4.50)
    fix_2554 = grab_frame_clip(V2_SRC, 1553.20, "fix_2554_wall.mp4", 0.60)
    fix_2600 = grab_frame_clip(V2_SRC, 1560.20, "fix_2600_wall.mp4", 0.35)

    # Bridge clip for 06:44 jump-cut (narrator bridge over dark shelter interior)
    bridge_ts = f"{TMP_WORK}/ep1_bridge_0644.ts"
    if not (os.path.exists(bridge_ts) and os.path.getsize(bridge_ts) > 200000):
        b_aud = "s2_movie/tts_audio/s2m-ep1-bridge-norm.mp3"
        b_dur = probe_dur(b_aud) + 0.35
        b_vid = grab_frame_clip(V2_SRC, 237.50, "fix_0644_shelter.mp4", b_dur)
        run([
            "ffmpeg", "-y", "-i", b_vid, "-i", b_aud,
            "-filter_complex", f"[0:v]fade=t=in:st=0:d=0.25,fade=t=out:st={b_dur-0.25:.2f}:d=0.25[v];[1:a]adelay=150|150,apad=pad_dur=0.3,aresample=48000[a]",
            "-map", "[v]", "-map", "[a]", "-t", f"{b_dur:.3f}",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-ar", "48000", "-f", "mpegts", bridge_ts
        ])

    # Timeline operations on V2_SRC [23.40 .. 2559.70]:
    # Tuple format: ("seg", t0, t1, speed, video_override_or_None, dynaudnorm_bool, fade_in, fade_out)
    # or ("ts", path)
    ops = [
        # Start EP1 -> before 1:40 stray audio ("عددم یه...")
        ("seg",   23.40,   97.40, 1.00, None, False, 0.30, 0.08),
        # Skip [97.40 .. 98.85] stray audio!
        ("seg",   98.85,  169.05, 1.00, None, False, 0.08, 0.00),
        # Fix 02:50 stray footprint motion flash [169.05 .. 170.45]
        ("seg",  169.05,  170.45, 1.00, fix_0250, False, 0.00, 0.00),
        ("seg",  170.45,  174.80, 1.00, None, False, 0.00, 0.00),
        # Speed up slow pebbles/wall description [174.80 .. 197.00] @ 1.14x
        ("seg",  174.80,  197.00, 1.14, None, False, 0.00, 0.00),
        ("seg",  197.00,  239.20, 1.00, None, False, 0.00, 0.00),
        # Fix 04:00 stray sleeping frame [239.20 .. 239.90]
        ("seg",  239.20,  239.90, 1.00, fix_0400, False, 0.00, 0.00),
        ("seg",  239.90,  259.31, 1.00, None, False, 0.00, 0.00),
        # Re-bake AI-01 Guard (0% watermark!) [259.31 .. 264.57]
        ("seg",  259.31,  264.57, 1.00, ai_01, False, 0.00, 0.00),
        ("seg",  264.57,  402.05, 1.00, None, False, 0.00, 0.12),
        # Insert 06:44 narrator bridge so jump to whiteboard is smooth & logical!
        ("ts",   bridge_ts),
        ("seg",  402.70,  422.00, 1.00, None, False, 0.12, 0.00),
        # Fix 07:03 leftover frame [422.00 .. 422.85]
        ("seg",  422.00,  422.85, 1.00, fix_0703, False, 0.00, 0.00),
        ("seg",  422.85,  464.50, 1.00, None, False, 0.00, 0.15),
        # Cut [464.50 .. 472.80] (freeze + baked-in EP2 card + slow repeated "۲۰ نفر...")!
        # Speed up slow EP2 opening [472.80 .. 490.25] @ 1.10x
        ("seg",  472.80,  490.25, 1.10, None, False, 0.15, 0.00),
        # Fix 08:16 wrong daytime wheelbarrow -> night wheelbarrow at gate! [490.25 .. 495.25] @ 1.10x
        ("seg",  490.25,  495.25, 1.10, fix_0816, False, 0.00, 0.00),
        ("seg",  495.25,  504.00, 1.10, None, False, 0.00, 0.00),
        ("seg",  504.00,  566.61, 1.00, None, False, 0.00, 0.00),
        # Re-bake AI-02 Queue (0% watermark!) [566.61 .. 571.58]
        ("seg",  566.61,  571.58, 1.00, ai_02, False, 0.00, 0.00),
        ("seg",  571.58,  825.00, 1.00, None, False, 0.00, 0.00),
        # Speed up slow ~14:00 segment [825.00 .. 875.00] @ 1.13x
        ("seg",  825.00,  875.00, 1.13, None, False, 0.00, 0.00),
        ("seg",  875.00,  945.00, 1.00, None, False, 0.00, 0.00),
        # Speed up slow ~16:00 segment [945.00 .. 985.94] @ 1.13x
        ("seg",  945.00,  985.94, 1.13, None, False, 0.00, 0.00),
        # Re-bake AI-03 Advance (0% watermark!) [985.94 .. 990.18]
        ("seg",  985.94,  990.18, 1.00, ai_03, False, 0.00, 0.00),
        ("seg",  990.18, 1054.15, 1.00, None, False, 0.00, 0.00),
        # Fix 17:36 duplicate whistle [1054.15 .. 1057.00]
        ("seg", 1054.15, 1057.00, 1.00, fix_1736, False, 0.00, 0.00),
        ("seg", 1057.00, 1100.50, 1.00, None, False, 0.00, 0.00),
        # Fix 18:22 duplicate whistle [1100.50 .. 1105.00]
        ("seg", 1100.50, 1105.00, 1.00, fix_1822, False, 0.00, 0.00),
        ("seg", 1105.00, 1552.35, 1.00, None, False, 0.00, 0.00),
        # Fix 25:54 black flash + volume dip [1552.35 .. 1552.95] & smooth volume [1552.95 .. 1560.55]
        ("seg", 1552.35, 1552.95, 1.00, fix_2554, True,  0.00, 0.00),
        ("seg", 1552.95, 1560.55, 1.00, None,     True,  0.00, 0.05),
        # Fix 26:02 black flash [1560.55 .. 1560.90]
        ("seg", 1560.55, 1560.90, 1.00, fix_2600, True,  0.05, 0.05),
        ("seg", 1560.90, 1722.15, 1.00, None, False, 0.05, 0.12),
        # Fix 28:43 cut-off "و تـ" -> skip [1722.15 .. 1723.15] cleanly!
        ("seg", 1723.15, 2006.81, 1.00, None, False, 0.12, 0.00),
        # Re-bake AI-05 Ambush (0% watermark!) [2006.81 .. 2012.61]
        ("seg", 2006.81, 2012.61, 1.00, ai_05, False, 0.00, 0.00),
        ("seg", 2012.61, 2072.80, 1.00, None, False, 0.00, 0.25),
        # Fix 34:34 transition with smooth fade in/out + 35:00 zombie attack urgency (1.14x)!
        ("seg", 2072.80, 2082.00, 1.00, None, False, 0.25, 0.00),
        ("seg", 2082.00, 2165.00, 1.14, None, False, 0.00, 0.00),
        # Run cleanly to 2559.70 (removes baked-in "ادامه دارد" at 2560.41!)
        ("seg", 2165.00, 2559.70, 1.00, None, False, 0.00, 0.35),
    ]

    seg_dir = f"{TMP_WORK}/ep1_5_v3_segs"
    os.makedirs(seg_dir, exist_ok=True)
    parts = []
    for idx, op in enumerate(ops):
        if op[0] == "ts":
            parts.append(op[1])
            continue
        _, t0, t1, spd, v_ovr, dyn, fi, fo = op
        dur_in = round(t1 - t0, 3)
        dur_out = round(dur_in / spd, 3)
        p_out = f"{seg_dir}/s_{idx:02d}.ts"
        if os.path.exists(p_out) and os.path.getsize(p_out) > 80000:
            parts.append(p_out)
            continue

        af_list = []
        if spd != 1.0:
            af_list.append(f"atempo={spd:.3f}")
        if dyn:
            af_list.append("dynaudnorm=f=150:g=15:p=0.9")
        if fi > 0:
            af_list.append(f"afade=t=in:st=0:d={fi:.2f}")
        if fo > 0 and dur_out > fo + 0.05:
            af_list.append(f"afade=t=out:st={dur_out-fo:.2f}:d={fo:.2f}")
        af_list.append("aresample=48000")
        af = ",".join(af_list)

        if v_ovr is None:
            vf_list = []
            if spd != 1.0:
                vf_list.append(f"setpts=PTS/{spd:.5f}")
            vf_list.append("fps=30")
            if fi > 0:
                vf_list.append(f"fade=t=in:st=0:d={fi:.2f}")
            if fo > 0 and dur_out > fo + 0.05:
                vf_list.append(f"fade=t=out:st={dur_out-fo:.2f}:d={fo:.2f}")
            vf_list.append("format=yuv420p")
            vf = ",".join(vf_list)
            run([
                "ffmpeg", "-y", "-ss", f"{t0:.3f}", "-i", V2_SRC, "-t", f"{dur_in:.3f}",
                "-vf", vf, "-af", af,
                "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "superfast", "-crf", "23", "-pix_fmt", "yuv420p", "-r", "30",
                "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-ar", "48000", "-f", "mpegts", p_out
            ])
        else:
            vf_list = ["scale=1920:1080,fps=30"]
            if fi > 0:
                vf_list.append(f"fade=t=in:st=0:d={fi:.2f}")
            if fo > 0 and dur_out > fo + 0.05:
                vf_list.append(f"fade=t=out:st={dur_out-fo:.2f}:d={fo:.2f}")
            vf_list.append("format=yuv420p")
            vf = ",".join(vf_list)
            run([
                "ffmpeg", "-y", "-i", v_ovr, "-ss", f"{t0:.3f}", "-t", f"{dur_in:.3f}", "-i", V2_SRC,
                "-map", "0:v:0", "-map", "1:a:0",
                "-vf", vf, "-af", af, "-t", f"{dur_out:.3f}",
                "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-r", "30",
                "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-ar", "48000", "-shortest", "-f", "mpegts", p_out
            ])
        parts.append(p_out)
        print(f"  EP1-5 seg {idx:02d}/{len(ops)} ({dur_out:.1f}s)", flush=True)

    lst = f"{seg_dir}/list.txt"
    with open(lst, "w") as f:
        for p in parts:
            f.write(f"file '{os.path.abspath(p)}'\n")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-f", "mpegts", out_ts])
    shutil.rmtree(seg_dir, ignore_errors=True)
    print(f"DONE 01_ep1_5_v3.ts ({probe_dur(out_ts):.2f}s)", flush=True)
    return out_ts

# 4. EP6 (from V2_SRC [2565.45 .. 3004.30]) with 2.5s corner HUD + 1.13x faster intro!
def build_ep6_v3(out_ts):
    if os.path.exists(out_ts) and os.path.getsize(out_ts) > 20*1024*1024:
        print(f"SKIP {os.path.basename(out_ts)} ({probe_dur(out_ts):.2f}s)", flush=True)
        return out_ts
    hud = make_corner_hud_png("روز ۱۲۵ — تعقیب در برف", "تله‌ی کارخانه", f"{TMP_WORK}/hud_ep6.png")
    p1 = f"{TMP_WORK}/ep6_p1.ts"
    p2 = f"{TMP_WORK}/ep6_p2.ts"
    # First 50s @ 1.13x with 2.5s corner HUD (fades in 0.4s, out 2.9s)
    run([
        "ffmpeg", "-y", "-ss", "2565.45", "-t", "50.00", "-i", V2_SRC, "-loop", "1", "-t", "3.4", "-i", hud,
        "-filter_complex",
        "[0:v]setpts=PTS/1.13,fps=30,fade=t=in:st=0:d=0.35[v0];"
        "[1:v]format=rgba,fade=t=in:st=0.2:d=0.35:alpha=1,fade=t=out:st=2.6:d=0.4:alpha=1[ov];"
        "[v0][ov]overlay=0:0:eof_action=pass,format=yuv420p[v];"
        "[0:a]atempo=1.13,afade=t=in:st=0:d=0.25,aresample=48000[a]",
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "superfast", "-crf", "23", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-ar", "48000", "-f", "mpegts", p1
    ])
    # Rest of EP6 [2615.45 .. 3004.30]
    dur2 = round(3004.30 - 2615.45, 3)
    run([
        "ffmpeg", "-y", "-ss", "2615.45", "-i", V2_SRC, "-t", f"{dur2:.3f}",
        "-vf", f"fps=30,fade=t=out:st={dur2-0.35:.2f}:d=0.35,format=yuv420p",
        "-af", f"afade=t=out:st={dur2-0.30:.2f}:d=0.30,aresample=48000",
        "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "superfast", "-crf", "23", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-ar", "48000", "-f", "mpegts", p2
    ])
    lst = f"{TMP_WORK}/ep6_list.txt"
    with open(lst, "w") as f:
        f.write(f"file '{os.path.abspath(p1)}'\nfile '{os.path.abspath(p2)}'\n")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-f", "mpegts", out_ts])
    for x in [p1, p2, lst, hud]:
        if os.path.exists(x): os.remove(x)
    print(f"DONE 02_ep6_v3.ts ({probe_dur(out_ts):.2f}s)", flush=True)
    return out_ts

# 5. Generic Episode Builder with Video Replacements + Optional Corner HUD + Optional Speedup Window
def build_ep_with_inserts(src_mp4, out_ts, start_s, end_s, replacements, hud_info=None, speed_win=None):
    if os.path.exists(out_ts) and os.path.getsize(out_ts) > 10*1024*1024:
        print(f"SKIP {os.path.basename(out_ts)} ({probe_dur(out_ts):.2f}s)", flush=True)
        return out_ts
    dur = round(end_s - start_s, 3)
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
            run([
                "ffmpeg", "-y", "-ss", f"{cur:.3f}", "-i", src_mp4, "-t", f"{seg_d:.3f}",
                "-an", "-vf", "scale=1920:1080,fps=30,format=yuv420p",
                "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "superfast", "-crf", "23", "-pix_fmt", "yuv420p", "-r", "30",
                "-f", "mpegts", p_v
            ])
            v_parts.append(p_v)
        idx += 1
        p_m = f"{seg_dir}/p_{idx:02d}_rep.ts"
        run([
            "ffmpeg", "-y", "-i", c_path, "-t", f"{c_dur:.3f}",
            "-an", "-vf", "scale=1920:1080,fps=30,format=yuv420p",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
            "-f", "mpegts", p_m
        ])
        v_parts.append(p_m)
        cur = t0_src + c_dur
    if end_s > cur + 0.05:
        idx += 1
        p_v = f"{seg_dir}/p_{idx:02d}.ts"
        seg_d = round(end_s - cur, 3)
        run([
            "ffmpeg", "-y", "-ss", f"{cur:.3f}", "-i", src_mp4, "-t", f"{seg_d:.3f}",
            "-an", "-vf", "scale=1920:1080,fps=30,format=yuv420p",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "superfast", "-crf", "23", "-pix_fmt", "yuv420p", "-r", "30",
            "-f", "mpegts", p_v
        ])
        v_parts.append(p_v)

    lst = f"{seg_dir}/list.txt"
    with open(lst, "w") as f:
        for vp in v_parts:
            f.write(f"file '{os.path.abspath(vp)}'\n")

    raw_ts = f"{seg_dir}/raw_full.ts"
    run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst,
        "-ss", f"{start_s:.3f}", "-i", src_mp4, "-t", f"{dur:.3f}",
        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
        "-af", f"afade=t=in:st=0:d=0.25,afade=t=out:st={dur-0.25:.3f}:d=0.25,aresample=48000",
        "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-ar", "48000", "-shortest", "-f", "mpegts", raw_ts
    ])

    # Apply optional corner HUD on first 3.5s and optional speedup window (e.g. EP10 climax!)
    chunks = []
    pos = 0.0
    if hud_info:
        hud_png = make_corner_hud_png(hud_info[0], hud_info[1], f"{seg_dir}/hud.png")
        p_hud = f"{seg_dir}/with_hud.ts"
        run([
            "ffmpeg", "-y", "-t", "3.60", "-i", raw_ts, "-loop", "1", "-t", "3.4", "-i", hud_png,
            "-filter_complex",
            "[0:v]fade=t=in:st=0:d=0.35[v0];"
            "[1:v]format=rgba,fade=t=in:st=0.2:d=0.35:alpha=1,fade=t=out:st=2.7:d=0.45:alpha=1[ov];"
            "[v0][ov]overlay=0:0:eof_action=pass,format=yuv420p[v]",
            "-map", "[v]", "-map", "0:a:0",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-ar", "48000", "-f", "mpegts", p_hud
        ])
        chunks.append(p_hud)
        pos = 3.60

    if speed_win:
        w0, w1, spd = speed_win
        # Part before speedup
        c_pre = f"{seg_dir}/c_pre.ts"
        run(["ffmpeg", "-y", "-ss", f"{pos:.3f}", "-i", raw_ts, "-t", f"{w0-pos:.3f}", "-c", "copy", "-f", "mpegts", c_pre])
        chunks.append(c_pre)
        # Sped-up climax window
        c_spd = f"{seg_dir}/c_spd.ts"
        run([
            "ffmpeg", "-y", "-ss", f"{w0:.3f}", "-i", raw_ts, "-t", f"{w1-w0:.3f}",
            "-vf", f"setpts=PTS/{spd:.5f},fps=30,format=yuv420p",
            "-af", f"atempo={spd:.3f},aresample=48000",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "superfast", "-crf", "22", "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-ar", "48000", "-f", "mpegts", c_spd
        ])
        chunks.append(c_spd)
        # Tail
        c_tail = f"{seg_dir}/c_tail.ts"
        run(["ffmpeg", "-y", "-ss", f"{w1:.3f}", "-i", raw_ts, "-c", "copy", "-f", "mpegts", c_tail])
        chunks.append(c_tail)
    else:
        c_rest = f"{seg_dir}/c_rest.ts"
        run(["ffmpeg", "-y", "-ss", f"{pos:.3f}", "-i", raw_ts, "-c", "copy", "-f", "mpegts", c_rest])
        chunks.append(c_rest)

    flst = f"{seg_dir}/final_list.txt"
    with open(flst, "w") as f:
        for ch in chunks:
            f.write(f"file '{os.path.abspath(ch)}'\n")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", flst, "-c", "copy", "-f", "mpegts", out_ts])
    shutil.rmtree(seg_dir, ignore_errors=True)
    print(f"DONE {os.path.basename(out_ts)} ({probe_dur(out_ts):.2f}s)", flush=True)
    return out_ts

# 6. EP7 Special Builder (starts at 20.30s + replaces [38.00..42.40] with weapons-continuity narrator fix + Fixed Giant Colonel at 170.83s!)
def build_ep7_v3(out_ts):
    if os.path.exists(out_ts) and os.path.getsize(out_ts) > 10*1024*1024:
        print(f"SKIP {os.path.basename(out_ts)} ({probe_dur(out_ts):.2f}s)", flush=True)
        return out_ts

    src = "s2_movie/sources/ep7.mp4"
    ai_07 = prep_ai_clip("Trucks_driving_down_snowy_road_b33dde8a_720p.mp4", "ai_07_ep7_convoy.mp4", 7.00)
    ai_08 = prep_ai_clip("Character_in_winter_night_animation_1479a75a_720p.mp4", "ai_08_ep7_radio.mp4", 5.80)
    fix_col7 = prep_still_zoom(f"{GEN_DIR}/watermarked_img_7594354141862570551.jpg", "ep7_fixed_colonel173.mp4", 5.70, zoom_amt=0.05)

    seg_dir = f"{TMP_WORK}/ep7_v3_segs"
    os.makedirs(seg_dir, exist_ok=True)

    # Part A: [20.30 .. 37.95] with 2.5s corner HUD "روز ۱۲۶ — شبِ محاصره"
    hud = make_corner_hud_png("روز ۱۲۶ — شبِ محاصره", "کوره آجرپزی", f"{seg_dir}/hud7.png")
    pa = f"{seg_dir}/ep7_a.ts"
    # Replace [35.40 .. 37.95] with first 2.55s of EP7-Motion-01
    pa_1 = f"{seg_dir}/ep7_a1.ts"
    run([
        "ffmpeg", "-y", "-ss", "20.30", "-t", "15.10", "-i", src, "-loop", "1", "-t", "3.4", "-i", hud,
        "-filter_complex",
        "[0:v]scale=1920:1080,fps=30,fade=t=in:st=0:d=0.35[v0];"
        "[1:v]format=rgba,fade=t=in:st=0.2:d=0.35:alpha=1,fade=t=out:st=2.7:d=0.45:alpha=1[ov];"
        "[v0][ov]overlay=0:0:eof_action=pass,format=yuv420p[v];"
        "[0:a]afade=t=in:st=0:d=0.25,aresample=48000[a]",
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "superfast", "-crf", "22", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-ar", "48000", "-f", "mpegts", pa_1
    ])
    # Part B: [35.40 .. 37.95] ("اونا سی نفرن با کلاشینکف و بی‌سیم") + NEW weapons continuity audio (10.51s) over EP7-Motion-01!
    w_aud = "s2_movie/tts_audio/s2m-ep7-weapons-clean.mp3"
    w_dur = probe_dur(w_aud)
    pb_1 = f"{seg_dir}/ep7_b1.ts"
    run([
        "ffmpeg", "-y", "-i", f"{OUT_DIR}/EP7-Motion-01-Force-Comparison.mp4", "-ss", "35.40", "-t", "2.55", "-i", src,
        "-map", "0:v:0", "-map", "1:a:0", "-t", "2.55",
        "-vf", "scale=1920:1080,fps=30,format=yuv420p", "-af", "aresample=48000",
        "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-ar", "48000", "-f", "mpegts", pb_1
    ])
    pb_2 = f"{seg_dir}/ep7_b2.ts"
    # Hold the rest of EP7-Motion-01 (from 2.55s to end, padding last frame via tpad) to match w_dur!
    m1_dur = probe_dur(f"{OUT_DIR}/EP7-Motion-01-Force-Comparison.mp4")
    pad_s = max(0.5, w_dur - (m1_dur - 2.55) + 0.5)
    run([
        "ffmpeg", "-y", "-ss", "2.55", "-i", f"{OUT_DIR}/EP7-Motion-01-Force-Comparison.mp4", "-i", w_aud,
        "-filter_complex",
        f"[0:v]scale=1920:1080,fps=30,tpad=stop_mode=clone:stop_duration={pad_s:.2f},format=yuv420p[v];"
        f"[1:a]aresample=48000[a]",
        "-map", "[v]", "-map", "[a]", "-t", f"{w_dur:.3f}",
        "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-ar", "48000", "-f", "mpegts", pb_2
    ])
    # Part C: [42.65 .. 350.80] with remaining inserts (Motion-02, AI-07, Fixed Colonel #173, AI-08, Motion-03)
    pc = f"{seg_dir}/ep7_c.ts"
    build_ep_with_inserts(
        src, pc, 42.65, 350.80,
        replacements=[
            (f"{OUT_DIR}/EP7-Motion-02-Ice-Slope-Trap.mp4", 98.04, None),
            (ai_07,    139.00, 7.00),
            (fix_col7, 170.83, 5.70),
            (ai_08,    215.23, 5.80),
            (f"{OUT_DIR}/EP7-Motion-03-Temperature-Inversion.mp4", 271.04, None),
        ],
        hud_info=None, speed_win=None
    )

    lst = f"{seg_dir}/list7.txt"
    with open(lst, "w") as f:
        for p in [pa_1, pb_1, pb_2, pc]:
            f.write(f"file '{os.path.abspath(p)}'\n")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-f", "mpegts", out_ts])
    shutil.rmtree(seg_dir, ignore_errors=True)
    print(f"DONE 03_ep7_v3.ts ({probe_dur(out_ts):.2f}s)", flush=True)
    return out_ts

def build_end_card(out_ts):
    if os.path.exists(out_ts) and os.path.getsize(out_ts) > 200000:
        return out_ts
    dur = 4.5
    aud_norm = f"{TMP_WORK}/end_aud.m4a"
    run([
        "ffmpeg", "-y", "-f", "lavfi", "-i", f"anoisesrc=color=brown:amplitude=0.025:d={dur}",
        "-af", f"lowpass=f=240,afade=t=in:st=0:d=0.5,afade=t=out:st={dur-0.6:.2f}:d=0.6,aresample=48000",
        "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-t", f"{dur:.2f}", aud_norm
    ])
    card_png = f"{TMP_WORK}/end_card.png"
    im = Image.open("ep10/images/48.jpg").convert("RGBA").resize((1920, 1080), Image.Resampling.LANCZOS)
    im = Image.alpha_composite(im, Image.new("RGBA", (1920, 1080), (8, 12, 20, 188)))
    od = ImageDraw.Draw(im)
    accent = (100, 225, 255)
    od.rounded_rectangle([90, 80, 1830, 1000], radius=24, outline=accent + (210,), width=4)
    od.rounded_rectangle([710, 290, 1210, 360], radius=14, fill=(180, 35, 30, 230), outline=accent + (255,), width=3)
    od.text((960, 325), "پایان فصل دوم", font=ImageFont.truetype(FONT_VAZIR_B, 34), fill=(255, 250, 235, 255), anchor="mm", direction="rtl", language="fa")
    od.text((960, 520), "ادامه در فصل ۳...", font=ImageFont.truetype(FONT_LALEZAR, 118), fill=accent + (255,), anchor="mm", direction="rtl", language="fa", stroke_width=6, stroke_fill=(0, 0, 0, 255))
    od.text((960, 675), "کوهستان شمال و آزمایشگاه مرموز — زمستان هنوز تمام نشده", font=ImageFont.truetype(FONT_VAZIR_S, 42), fill=(235, 242, 250, 255), anchor="mm", direction="rtl", language="fa", stroke_width=2, stroke_fill=(0, 0, 0, 255))
    im.convert("RGB").save(card_png)
    frames = int(round(dur * 30))
    run([
        "ffmpeg", "-y", "-loop", "1", "-i", card_png, "-i", aud_norm,
        "-vf", f"scale=2112:1188,zoompan=z='1.0+0.04*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps=30,fade=t=in:st=0:d=0.45,fade=t=out:st={dur-0.45:.2f}:d=0.45,format=yuv420p",
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-ar", "48000", "-shortest", "-f", "mpegts", out_ts
    ])
    os.remove(card_png); os.remove(aud_norm)
    print(f"DONE 07_end_card.ts ({probe_dur(out_ts):.2f}s)", flush=True)
    return out_ts

if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    t0 = time.time()

    if stage in ("stage1", "all"):
        build_opening_hook(f"{TS_WORK}/00_opening_hook.ts")
        build_ep1_5_v3(f"{TS_WORK}/01_ep1_5_v3.ts")
        build_ep6_v3(f"{TS_WORK}/02_ep6_v3.ts")
        # Free 1.82 GB on /tmp immediately once V2_SRC is no longer needed!
        if os.path.exists(V2_SRC):
            os.remove(V2_SRC)
            print("Removed /tmp/v2_src.mp4 to free /tmp space!", flush=True)
        print(f"[{time.time()-t0:.0f}s] STAGE 1 COMPLETE!", flush=True)

    if stage in ("stage2", "all"):
        ai_09 = prep_ai_clip("Animating_mountain_research_bunk…_33c94ea3_720p.mp4", "ai_09_ep8_bunker.mp4", 5.20)
        ai_10 = prep_ai_clip("Masked_guard_ducking_behind_wall_90edec8a_720p.mp4", "ai_10_ep10_flare.mp4", 5.86)
        ai_11 = prep_ai_clip("Animating_vintage_truck_dashboar…_424bfbad_720p.mp4", "ai_11_ep10_radio.mp4", 3.90)
        fix_col18 = prep_still_zoom("ep10/images/18.jpg", "ep10_fixed_colonel18.mp4", 5.72, zoom_amt=0.06)

        build_ep7_v3(f"{TS_WORK}/03_ep7_v3.ts")
        build_ep_with_inserts(
            "s2_movie/sources/ep8.mp4", f"{TS_WORK}/04_ep8_v3.ts", 13.50, 336.00,
            replacements=[
                (f"{OUT_DIR}/EP8-Motion-01-Virus-Resistance.mp4", 104.50, None),
                (ai_09, 150.87, 5.20),
                (f"{OUT_DIR}/EP8-Motion-02-Colonel-Map-Alert.mp4", 295.70, None),
            ],
            hud_info=("روز ۱۲۷ — رازِ کیفِ دکتر", "ایستگاه کشاورزی")
        )
        build_ep_with_inserts(
            "s2_movie/sources/ep9.mp4", f"{TS_WORK}/05_ep9_v3.ts", 0.0, 301.80,
            replacements=[
                (f"{OUT_DIR}/EP9-Motion-01-Signal-Radar.mp4", 104.60, None),
                (f"{OUT_DIR}/EP9-Motion-02-Deception-Routes.mp4", 228.50, None),
                (f"{OUT_DIR}/EP9-Motion-03-Six-Trucks-Split.mp4", 274.50, None),
            ],
            hud_info=("نیمه‌شب روز ۱۲۷ — خائن در ایستگاه", "نقشه‌ی فریب")
        )
        build_ep_with_inserts(
            os.path.realpath("s2_movie/sources/ep10.mp4"), f"{TS_WORK}/06_ep10_v3.ts", 0.0, 268.95,
            replacements=[
                (ai_10,     78.38, 5.86),
                (fix_col18, 104.48, 5.72),
                (ai_11,     261.20, 3.90),
            ],
            hud_info=("سحرگاه روز ۱۲۸ — طلوعِ آخرِ زمستان", "فرار به شمال"),
            speed_win=(76.0, 112.0, 1.12)
        )
        build_end_card(f"{TS_WORK}/07_end_card.ts")

        SEGMENTS = [
            ("شروع و قلاب فصل ۲", f"{TS_WORK}/00_opening_hook.ts"),
            ("ورود به زمستان (قسمت ۱ تا ۵)", f"{TS_WORK}/01_ep1_5_v3.ts"),
            ("تله‌ی کارخانه (قسمت ۶)", f"{TS_WORK}/02_ep6_v3.ts"),
            ("شبِ محاصره (قسمت ۷)", f"{TS_WORK}/03_ep7_v3.ts"),
            ("رازِ کیفِ دکتر (قسمت ۸)", f"{TS_WORK}/04_ep8_v3.ts"),
            ("خائن در ایستگاه (قسمت ۹)", f"{TS_WORK}/05_ep9_v3.ts"),
            ("طلوعِ آخرِ زمستان (قسمت ۱۰)", f"{TS_WORK}/06_ep10_v3.ts"),
            ("پایان فصل ۲ و تیزر فصل ۳", f"{TS_WORK}/07_end_card.ts"),
        ]
        concat_txt = f"{TS_WORK}/ts_concat_v3.txt"
        chapters = []
        cur_t = 0.0
        with open(concat_txt, "w") as f:
            for label, p in SEGMENTS:
                d = probe_dur(p)
                mm, ss = int(cur_t // 60), int(cur_t % 60)
                chapters.append(f"{mm:02d}:{ss:02d} {label}")
                f.write(f"file '{os.path.abspath(p)}'\n")
                cur_t += d

        FINAL_OUT = f"{OUT_DIR}/S2-FULL-MOVIE-Zemestan-EP1-to-EP10-1080p-FINAL.mp4"
        print(f"Muxing v3 movie (~{cur_t:.1f}s) -> {FINAL_OUT}", flush=True)
        run([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt,
            "-c:v", "copy", "-c:a", "copy", "-bsf:a", "aac_adtstoasc",
            "-movflags", "+faststart", FINAL_OUT
        ])
        shutil.rmtree(TS_WORK, ignore_errors=True)
        shutil.rmtree(TMP_WORK, ignore_errors=True)
        shutil.rmtree(AI_1080, ignore_errors=True)

        v_dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", FINAL_OUT], text=True).strip())
        a_dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration", "-of", "csv=p=0", FINAL_OUT], text=True).strip())
        sz_mb = os.path.getsize(FINAL_OUT) / (1024 * 1024)
        print(f"FULL SEASON 2 MOVIE v3 READY: {FINAL_OUT}", flush=True)
        print(f"  video={v_dur:.2f}s ({int(v_dur//60):02d}:{v_dur%60:04.1f}) | audio={a_dur:.2f}s | drift={abs(v_dur-a_dur):.3f}s | {sz_mb:.1f} MB", flush=True)
        with open("s2_movie/youtube_chapters.txt", "w", encoding="utf-8") as f:
            f.write("\n".join(chapters) + "\n")
        print("\n=== YOUTUBE CHAPTERS v3 ===")
        for ch in chapters:
            print(ch)
