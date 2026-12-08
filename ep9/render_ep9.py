import os, json, subprocess, shutil
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont

IMG_DIR = "ep9/images"
AUDIO_MP3 = "/working_dir/c_897fb9dda246716b/artifacts/file_generation/ttl=63d/output/S2E9-Audio-v3-FINAL.mp3"
MANIFEST = "ep9/shot_manifest.json"
CLIPS_DIR = "/tmp/ep9_clips"
OUT_DIR = "/working_dir/c_897fb9dda246716b/artifacts/file_generation/ttl=63d/output"
OUT_MP4 = f"{OUT_DIR}/S2E9-Khayen-dar-Istgah-1080p-FINAL-v2.mp4"
QA_SHEET = "ep9/qa_final_ep9_sheet.jpg"

os.makedirs(CLIPS_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)

audio_dur = float(subprocess.check_output([
    "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", AUDIO_MP3
], text=True).strip())
print(f"Master audio v2 exact duration: {audio_dur:.3f}s", flush=True)

manifest = json.load(open(MANIFEST, encoding="utf-8"))
# Ensure last shot ends cleanly at exact audio_dur (while staying <= 6.0s)
manifest[-1]["end"] = round(audio_dur, 3)

# Optional subtle 20% bottom HUD overlay on Shot #54 if Persian fonts exist
FONT_LALEZAR = "/working_dir/c_b47198a59f972a9a/repo_s2/video/public/fonts/Lalezar-Regular.ttf"
FONT_VAZIR_S = "/working_dir/c_b47198a59f972a9a/repo_s2/video/public/fonts/Vazirmatn-SemiBold.ttf"
hud54_path = None
if os.path.exists(FONT_LALEZAR) and os.path.exists(FONT_VAZIR_S):
    im54 = Image.open(f"{IMG_DIR}/54.jpg").convert("RGBA").resize((1920, 1080), Image.Resampling.LANCZOS)
    overlay = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    bar_y0, bar_y1 = 875, 1045
    od.rounded_rectangle([80, bar_y0, 1840, bar_y1], radius=22, fill=(10, 16, 24, 210), outline=(235, 175, 55, 235), width=4)
    od.rectangle([1812, bar_y0 + 22, 1826, bar_y1 - 22], fill=(235, 175, 55, 255))
    f_hud_t = ImageFont.truetype(FONT_LALEZAR, 44)
    f_hud_b = ImageFont.truetype(FONT_VAZIR_S, 34)
    od.text((1780, bar_y0 + 50), "ساعت ۳:۵۵ صبح — توقف بارش برف", font=f_hud_t, fill=(255, 210, 75, 255),
            anchor="rm", direction="rtl", language="fa", stroke_width=2, stroke_fill=(0, 0, 0, 255))
    od.text((1780, bar_y0 + 118), "کنار رفتن ابرها و نور نقره‌ای ماه: میدان دید از ۲۰ متر به ۲ کیلومتر رسید.", font=f_hud_b,
            fill=(238, 244, 250, 255), anchor="rm", direction="rtl", language="fa")
    hud54_path = "ep9/54_hud.jpg"
    Image.alpha_composite(im54, overlay).convert("RGB").save(hud54_path, "JPEG", quality=92)
    print("Created 20% bottom HUD overlay for Shot #54", flush=True)

TIMELINE = []
max_d = 0.0
for item in manifest:
    p = hud54_path if (item["shot"] == 54 and hud54_path) else item["file"]
    t0, t1 = item["start"], item["end"]
    d = round(t1 - t0, 3)
    assert 0.5 <= d <= 6.00, f"Shot #{item['shot']} dur={d}s violates <= 6.0s!"
    assert os.path.exists(p), f"Missing {p}"
    max_d = max(max_d, d)
    TIMELINE.append((item["shot"], p, t0, t1))

print(f"Verified {len(TIMELINE)} clips! Max shot duration = {max_d:.2f}s (hard <= 6.0s PASS)", flush=True)

MOTIONS = ["zoom_in", "pan_lr", "zoom_out", "pan_rl", "zoom_in_slow"]
FPS = 30

def render_clip(args):
    idx, shot_num, img_path, t0, t1 = args
    dur = t1 - t0
    frames = max(1, int(round(dur * FPS)))
    out_clip = f"{CLIPS_DIR}/clip_{idx:03d}.mp4"
    mot = MOTIONS[idx % len(MOTIONS)]
    if img_path.endswith("_hud.jpg"):
        z_expr = f"1+0.02*on/{frames}"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"
    elif mot == "zoom_in":
        z_expr = f"1+0.07*on/{frames}"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"
    elif mot == "zoom_out":
        z_expr = f"1.07-0.07*on/{frames}"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"
    elif mot == "pan_lr":
        z_expr = "1.06"
        x_expr = f"(iw-iw/zoom)*on/{frames}"
        y_expr = "ih/2-(ih/zoom/2)"
    elif mot == "pan_rl":
        z_expr = "1.06"
        x_expr = f"(iw-iw/zoom)*(1-on/{frames})"
        y_expr = "ih/2-(ih/zoom/2)"
    else:
        z_expr = f"1+0.05*on/{frames}"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "(ih-ih/zoom)*0.45"

    vf = f"scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s=1920x1080:fps={FPS},format=yuv420p"
    if idx == len(TIMELINE):
        vf += f",fade=t=out:st={max(0.1, dur-1.2):.2f}:d=1.2"

    cmd = [
        "ffmpeg", "-y", "-i", img_path, "-vf", vf,
        "-t", f"{dur:.3f}", "-r", str(FPS),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        out_clip
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_clip

tasks = [(i, s, p, t0, t1) for i, (s, p, t0, t1) in enumerate(TIMELINE, 1)]
with ThreadPoolExecutor(max_workers=4) as ex:
    clips = list(ex.map(render_clip, tasks))
print(f"Rendered all {len(clips)} 1080p 30fps clips!", flush=True)

concat_txt = f"{CLIPS_DIR}/concat.txt"
with open(concat_txt, "w") as f:
    for c in clips:
        f.write(f"file '{c}'\n")
vid_only = f"{CLIPS_DIR}/video_only.mp4"
subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", vid_only],
               check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

subprocess.run([
    "ffmpeg", "-y", "-i", vid_only, "-i", AUDIO_MP3,
    "-map", "0:v", "-map", "1:a",
    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
    "-shortest", "-movflags", "+faststart", OUT_MP4
], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

v_dur = float(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=duration","-of","csv=p=0",OUT_MP4], text=True).strip())
a_dur = float(subprocess.check_output(["ffprobe","-v","error","-select_streams","a:0","-show_entries","stream=duration","-of","csv=p=0",OUT_MP4], text=True).strip())
drift = abs(v_dur - a_dur)
sz_mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
print(f"FINAL MP4 READY: {OUT_MP4}")
print(f"  Video={v_dur:.3f}s, Audio={a_dur:.3f}s, A/V drift={drift:.3f}s, Size={sz_mb:.1f} MB", flush=True)

# Extract 16-frame Final MP4 QA Contact Sheet
qa_frames = []
for k in range(16):
    ts = (k + 0.5) * v_dur / 16.0
    fp = f"{CLIPS_DIR}/qa_{k:02d}.jpg"
    subprocess.run(["ffmpeg", "-y", "-ss", f"{ts:.2f}", "-i", OUT_MP4, "-frames:v", "1", "-q:v", "3", fp],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    qa_frames.append((ts, fp))

TW, TH, PAD = 480, 270, 10
canvas = Image.new("RGB", (4*TW + 5*PAD, 4*TH + 5*PAD), (15, 17, 20))
draw = ImageDraw.Draw(canvas)
for k, (ts, fp) in enumerate(qa_frames):
    r, c = divmod(k, 4)
    x = PAD + c*(TW + PAD)
    y = PAD + r*(TH + PAD)
    canvas.paste(Image.open(fp).convert("RGB").resize((TW, TH), Image.LANCZOS), (x, y))
    draw.rectangle([x+6, y+6, x+118, y+34], fill=(0,0,0))
    draw.text((x+12, y+10), f"{int(ts//60):02d}:{int(ts%60):02d}", fill=(255,220,60))
canvas.save(QA_SHEET, quality=88)
print(f"Saved Final QA Sheet: {QA_SHEET}")
shutil.rmtree(CLIPS_DIR, ignore_errors=True)
