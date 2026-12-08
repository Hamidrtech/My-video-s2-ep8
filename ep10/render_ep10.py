import os, json, subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont

AUDIO_MP3 = "/working_dir/c_897fb9dda246716b/artifacts/file_generation/ttl=63d/output/S2E10-Audio-v2-FINAL.mp3"
MANIFEST = "ep10/shot_manifest.json"
CLIPS_DIR = "/tmp/ep10_clips"
OUT_DIR = "/working_dir/c_897fb9dda246716b/artifacts/file_generation/ttl=63d/output"
OUT_MP4 = f"{OUT_DIR}/S2E10-Tolou-Akhar-Zemestan-1080p-FINAL.mp4"
QA_SHEET = "ep10/qa_final_ep10_sheet.jpg"

os.makedirs(CLIPS_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)

audio_dur = float(subprocess.check_output([
    "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", AUDIO_MP3
], text=True).strip())
print(f"Master audio v2 exact duration: {audio_dur:.3f}s", flush=True)

manifest = json.load(open(MANIFEST, encoding="utf-8"))
manifest[-1]["end"] = round(audio_dur, 3)

TIMELINE = []
max_d = 0.0
for item in manifest:
    p = item["file"]
    t0, t1 = item["start"], item["end"]
    d = round(t1 - t0, 3)
    assert 0.5 <= d <= 6.01, f"Shot #{item['shot']} dur={d}s violates <= 6.0s!"
    assert os.path.exists(p), f"Missing {p}"
    max_d = max(max_d, d)
    TIMELINE.append((item["shot"], item["kind"], p, t0, t1))

print(f"Verified {len(TIMELINE)} clips (46 images + 3 motions)! Max dur = {max_d:.2f}s", flush=True)

MOTIONS = ["zoom_in", "pan_lr", "zoom_out", "pan_rl", "zoom_in_slow"]
FPS = 30

def render_clip(args):
    idx, kind, path, t0, t1 = args
    dur = max(0.5, t1 - t0)
    frames = max(15, int(round(dur * FPS)))
    out_clip = f"{CLIPS_DIR}/clip_{idx:03d}.mp4"

    if kind == "mot":
        # Normalize motion MP4 to exact 1920x1080 30fps yuv420p and exact dur
        cmd = [
            "ffmpeg", "-y", "-i", path,
            "-vf", f"scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps={FPS},format=yuv420p",
            "-t", f"{dur:.3f}",
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-r", str(FPS), out_clip
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return out_clip

    # Image clip with smooth Ken Burns
    m = MOTIONS[(idx - 1) % len(MOTIONS)]
    if m == "zoom_in":
        vf = f"scale=2304:1296:force_original_aspect_ratio=increase,crop=2304:1296,zoompan=z='1.0+0.07*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps={FPS}"
    elif m == "zoom_out":
        vf = f"scale=2304:1296:force_original_aspect_ratio=increase,crop=2304:1296,zoompan=z='1.07-0.07*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps={FPS}"
    elif m == "pan_lr":
        vf = f"scale=2304:1296:force_original_aspect_ratio=increase,crop=2304:1296,zoompan=z='1.06':x='(iw-iw/zoom)*on/{frames}':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps={FPS}"
    elif m == "pan_rl":
        vf = f"scale=2304:1296:force_original_aspect_ratio=increase,crop=2304:1296,zoompan=z='1.06':x='(iw-iw/zoom)*(1-on/{frames})':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps={FPS}"
    else:
        vf = f"scale=2304:1296:force_original_aspect_ratio=increase,crop=2304:1296,zoompan=z='1.0+0.045*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps={FPS}"

    fade = ""
    if idx == 1:
        fade = ",fade=t=in:st=0:d=0.6"
    elif idx == len(TIMELINE):
        fade = f",fade=t=out:st={max(0.1, dur-1.0):.2f}:d=1.0"

    cmd = [
        "ffmpeg", "-y", "-loop", "1", "-i", path,
        "-vf", vf + fade + ",format=yuv420p",
        "-frames:v", str(frames),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-r", str(FPS), out_clip
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_clip

print("Rendering 49 clips in parallel (4 workers)...", flush=True)
with ThreadPoolExecutor(max_workers=4) as ex:
    clips = list(ex.map(render_clip, TIMELINE))

concat_txt = f"{CLIPS_DIR}/concat.txt"
with open(concat_txt, "w") as f:
    for c in clips:
        f.write(f"file '{c}'\n")

print("Concatenating and muxing final 1080p MP4 with S2E10-Audio-v2-FINAL.mp3...", flush=True)
subprocess.run([
    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt,
    "-i", AUDIO_MP3,
    "-map", "0:v:0", "-map", "1:a:0",
    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
    "-movflags", "+faststart", "-shortest", OUT_MP4
], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

v_dur = float(subprocess.check_output([
    "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", OUT_MP4
], text=True).strip())
a_dur = float(subprocess.check_output([
    "ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration", "-of", "csv=p=0", OUT_MP4
], text=True).strip())
size_mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
print(f"FINAL MP4 READY: {OUT_MP4} | video={v_dur:.3f}s | audio={a_dur:.3f}s | drift={abs(v_dur-a_dur):.3f}s | {size_mb:.1f} MB", flush=True)

# Extract 16-frame QA contact sheet across the full final MP4
qa_dir = "/tmp/ep10_qa"
os.makedirs(qa_dir, exist_ok=True)
stamps = [round(v_dur * (i + 0.5) / 16, 2) for i in range(16)]
thumbs = []
for i, ts in enumerate(stamps):
    fp = f"{qa_dir}/f_{i:02d}.jpg"
    subprocess.run([
        "ffmpeg", "-y", "-ss", str(ts), "-i", OUT_MP4, "-frames:v", "1", "-q:v", "3", fp
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    thumbs.append((ts, fp))

W, H = 4 * 480 + 5 * 12, 4 * 270 + 5 * 12
sheet = Image.new("RGB", (W, H), (14, 16, 20))
draw = ImageDraw.Draw(sheet)
for i, (ts, fp) in enumerate(thumbs):
    r, c = divmod(i, 4)
    x, y = 12 + c * 492, 12 + r * 282
    im = Image.open(fp).convert("RGB").resize((480, 270), Image.Resampling.LANCZOS)
    sheet.paste(im, (x, y))
    draw.rectangle([x, y, x + 120, y + 28], fill=(0, 0, 0))
    draw.text((x + 8, y + 6), f"{int(ts//60):02d}:{ts%60:04.1f}", fill=(255, 225, 90))
sheet.save(QA_SHEET, quality=88)
print(f"Saved 16-frame QA sheet: {QA_SHEET}", flush=True)
