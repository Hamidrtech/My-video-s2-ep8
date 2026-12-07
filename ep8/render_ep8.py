import os, json, subprocess, math
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

IMG_DIR = "/working_dir/c_b8b945f2cf97c0b5/ep8_work/images"
AUDIO_MP3 = "/working_dir/c_b8b945f2cf97c0b5/artifacts/file_generation/ttl=63d/output/S2E8-Audio-v2-FINAL.mp3"
FONT_LALEZAR = "/working_dir/c_b47198a59f972a9a/repo_s2/video/public/fonts/Lalezar-Regular.ttf"
FONT_VAZIR_B = "/working_dir/c_b47198a59f972a9a/repo_s2/video/public/fonts/Vazirmatn-Black.ttf"
FONT_VAZIR_S = "/working_dir/c_b47198a59f972a9a/repo_s2/video/public/fonts/Vazirmatn-SemiBold.ttf"

CLIPS_DIR = "/tmp/ep8_clips"
GEN_DIR = "/working_dir/c_b8b945f2cf97c0b5/ep8_work/cards"
OUT_MP4 = "/working_dir/c_b8b945f2cf97c0b5/artifacts/file_generation/ttl=63d/output/S2E8-Raze-Kife-Doctor-1080p-FINAL.mp4"
OUT_THUMB = "/working_dir/c_b8b945f2cf97c0b5/artifacts/file_generation/ttl=63d/output/S2E8-Thumbnail-FINAL.jpg"
QA_SHEET = "/working_dir/c_b8b945f2cf97c0b5/ep8_work/qa_final_ep8_sheet.jpg"

os.makedirs(CLIPS_DIR, exist_ok=True)
os.makedirs(GEN_DIR, exist_ok=True)

audio_dur = float(subprocess.check_output([
    "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", AUDIO_MP3
], text=True).strip())
print(f"Master audio v2 exact duration: {audio_dur:.3f}s")

def draw_rtl_text(draw, xy, text, font, fill, stroke_width=0, stroke_fill=(0,0,0), anchor="mm"):
    draw.text(xy, text, font=font, fill=fill, anchor=anchor, direction="rtl", language="fa",
              stroke_width=stroke_width, stroke_fill=stroke_fill)

# 1) Create HUD overlay version of Shot #40 (20% bottom translucent dark tactical bar)
im40 = Image.open(f"{IMG_DIR}/40.jpg").convert("RGBA").resize((1920, 1080), Image.Resampling.LANCZOS)
overlay = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
od = ImageDraw.Draw(overlay)
bar_y0, bar_y1 = 870, 1045
od.rounded_rectangle([80, bar_y0, 1840, bar_y1], radius=22, fill=(10, 16, 24, 215), outline=(235, 175, 55, 235), width=4)
od.rectangle([1812, bar_y0 + 22, 1826, bar_y1 - 22], fill=(235, 175, 55, 255))
f_hud_t = ImageFont.truetype(FONT_LALEZAR, 44)
f_hud_b = ImageFont.truetype(FONT_VAZIR_S, 34)
draw_rtl_text(od, (1780, bar_y0 + 52), "نکته بقا در یخبندان روز", f_hud_t, (255, 210, 75, 255), stroke_width=2, stroke_fill=(0,0,0,255), anchor="rm")
draw_rtl_text(od, (1780, bar_y0 + 122), "سرمای شدید عضلات آلوده‌ها رو کرخت می‌کنه؛ اما حس شنوایی همچنان کاملاً فعاله.", f_hud_b, (238, 244, 250, 255), anchor="rm")
hud40_path = f"{GEN_DIR}/40_hud.jpg"
Image.alpha_composite(im40, overlay).convert("RGB").save(hud40_path, "JPEG", quality=92)

# 2) Create cinematic time card: "ساعت ۲ بعدازظهر — شیب یخی باغ"
def make_cinematic_card(bg_img_path, title, subtitle, out_path, accent=(245, 195, 65)):
    bg = Image.open(bg_img_path).convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)
    bg = bg.filter(ImageFilter.GaussianBlur(radius=8))
    bg = ImageEnhance.Brightness(bg).enhance(0.32)
    draw = ImageDraw.Draw(bg)
    # Subtle cinematic frame lines
    draw.line([(360, 420), (1560, 420)], fill=accent, width=4)
    draw.line([(360, 680), (1560, 680)], fill=accent, width=4)
    f_t = ImageFont.truetype(FONT_LALEZAR, 96)
    f_s = ImageFont.truetype(FONT_VAZIR_S, 46)
    draw_rtl_text(draw, (960, 505), title, f_t, accent, stroke_width=6, stroke_fill=(0,0,0), anchor="mm")
    draw_rtl_text(draw, (960, 610), subtitle, f_s, (242, 245, 248), stroke_width=3, stroke_fill=(0,0,0), anchor="mm")
    bg.save(out_path, "JPEG", quality=92)

card_2pm = f"{GEN_DIR}/card_2pm.jpg"
make_cinematic_card(f"{IMG_DIR}/39.jpg", "ساعت ۲ بعدازظهر", "عملیات سکوت روی شیب یخی باغ", card_2pm, accent=(255, 210, 75))

card_note = f"{GEN_DIR}/card_note.jpg"
make_cinematic_card(f"{IMG_DIR}/59.jpg", "برف ساعت ۴ صبح قطع میشه", "حمله سرهنگ: قبل از طلوع آفتاب", card_note, accent=(255, 95, 75))

card_end = f"{GEN_DIR}/card_end.jpg"
make_cinematic_card(f"{IMG_DIR}/65.jpg", "ادامه در قسمت ۹", "به نظر تو خائن داخل اتاق کیه؟ توی کامنت بنویس", card_end, accent=(255, 205, 65))

# 3) Build Thumbnail 1280x720 (Lalezar RTL, zero-spoiler, high-contrast)
def build_thumbnail():
    # Composite dramatic zoomed-in crop of Doctor's open bag + steel canister (#18) blended with Doctor's anxious face (#13)
    left_im = Image.open(f"{IMG_DIR}/18.jpg").convert("RGB")
    right_im = Image.open(f"{IMG_DIR}/13.jpg").convert("RGB")
    # Use high-impact crop of #17 (Protagonist + Doctor opening bag + Deputy) zoomed in cleanly!
    base = Image.open(f"{IMG_DIR}/17.jpg").convert("RGB")
    bw, bh = base.size
    # Slight dynamic zoom crop
    base = base.crop((int(bw*0.04), int(bh*0.04), int(bw*0.96), int(bh*0.96))).resize((1280, 720), Image.Resampling.LANCZOS)
    base = ImageEnhance.Contrast(base).enhance(1.16)
    base = ImageEnhance.Color(base).enhance(1.12)
    # Add dark vignette bottom/top for crisp text readability
    ov = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for y in range(470, 720):
        a = int(225 * ((y - 470) / 250.0) ** 1.35)
        od.line([(0, y), (1280, y)], fill=(6, 10, 16, a))
    for y in range(0, 110):
        a = int(120 * ((110 - y) / 110.0))
        od.line([(0, y), (1280, y)], fill=(6, 10, 16, a))
    thumb = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
    draw = ImageDraw.Draw(thumb)

    # Top-right subtle episode badge
    f_badge = ImageFont.truetype(FONT_VAZIR_B, 30)
    od2 = ImageDraw.Draw(thumb)
    od2.rounded_rectangle([1015, 26, 1252, 82], radius=12, fill=(195, 32, 32), outline=(255, 220, 110), width=3)
    draw_rtl_text(od2, (1133, 54), "فصل ۲ | قسمت ۸", f_badge, (255, 255, 255), stroke_width=2, stroke_fill=(0,0,0), anchor="mm")

    # Main Title: yellow-orange gradient text rendered via mask ("راز کیف دکتر")
    f_main = ImageFont.truetype(FONT_LALEZAR, 146)
    title_txt = "راز کیف دکتر"
    # Draw thick black outline first
    draw_rtl_text(draw, (640, 548), title_txt, f_main, (0, 0, 0), stroke_width=14, stroke_fill=(0, 0, 0), anchor="mm")
    # Create vertical yellow->orange gradient fill
    mask = Image.new("L", (1280, 720), 0)
    md = ImageDraw.Draw(mask)
    draw_rtl_text(md, (640, 548), title_txt, f_main, 255, anchor="mm")
    grad = Image.new("RGB", (1280, 720), (255, 225, 65))
    gd = ImageDraw.Draw(grad)
    for y in range(470, 630):
        t_v = max(0.0, min(1.0, (y - 470) / 150.0))
        r = 255
        g = int(235 - 115 * t_v)
        b = int(65 - 45 * t_v)
        gd.line([(0, y), (1280, y)], fill=(r, g, b))
    thumb.paste(grad, (0, 0), mask)

    # Subtitle: crisp white with thick black stroke
    f_sub = ImageFont.truetype(FONT_LALEZAR, 62)
    draw_rtl_text(draw, (640, 652), "حقیقت شب ۴۲ بالاخره لو رفت", f_sub, (255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0), anchor="mm")

    thumb.save(OUT_THUMB, "JPEG", quality=93)
    print(f"Saved Thumbnail: {OUT_THUMB} ({os.path.getsize(OUT_THUMB)//1024} KB)")

build_thumbnail()

# 4) Exact Whisper-synced shot timeline (every single clip strictly <= 6.00s!)
TIMELINE = [
    # ep8-01 (0.00 - 34.91)
    (f"{IMG_DIR}/01.jpg",  0.00,   5.50),
    (f"{IMG_DIR}/02.jpg",  5.50,  10.16),
    (f"{IMG_DIR}/03.jpg", 10.16,  13.90),
    (f"{IMG_DIR}/04.jpg", 13.90,  19.32),
    (f"{IMG_DIR}/05.jpg", 19.32,  24.80),
    (f"{IMG_DIR}/06.jpg", 24.80,  29.20),
    (f"{IMG_DIR}/07.jpg", 29.20,  34.91),
    # ep8-02 (34.91 - 65.46)
    (f"{IMG_DIR}/08.jpg", 34.91,  39.80),
    (f"{IMG_DIR}/09.jpg", 39.80,  44.80),
    (f"{IMG_DIR}/10.jpg", 44.80,  50.20),
    (f"{IMG_DIR}/11.jpg", 50.20,  55.40),
    (f"{IMG_DIR}/12.jpg", 55.40,  60.40),
    (f"{IMG_DIR}/13.jpg", 60.40,  65.46),
    # ep8-03 (65.46 - 95.45)
    (f"{IMG_DIR}/14.jpg", 65.46,  71.35),
    (f"{IMG_DIR}/15.jpg", 71.35,  77.25),
    (f"{IMG_DIR}/16.jpg", 77.25,  83.15),
    (f"{IMG_DIR}/17.jpg", 83.15,  89.55),  # wait: 89.55-83.15=6.4 -> fix below!
]
# Rebuild TIMELINE cleanly with hard <= 5.95s assertion
TIMELINE = [
    # ep8-01 (0.00 - 34.91)
    (f"{IMG_DIR}/01.jpg",  0.00,   5.50),
    (f"{IMG_DIR}/02.jpg",  5.50,  10.16),
    (f"{IMG_DIR}/03.jpg", 10.16,  13.90),
    (f"{IMG_DIR}/04.jpg", 13.90,  19.32),
    (f"{IMG_DIR}/05.jpg", 19.32,  24.80),
    (f"{IMG_DIR}/06.jpg", 24.80,  29.20),
    (f"{IMG_DIR}/07.jpg", 29.20,  34.91),
    # ep8-02 (34.91 - 65.46)
    (f"{IMG_DIR}/08.jpg", 34.91,  39.80),
    (f"{IMG_DIR}/09.jpg", 39.80,  44.80),
    (f"{IMG_DIR}/10.jpg", 44.80,  50.20),
    (f"{IMG_DIR}/11.jpg", 50.20,  55.40),
    (f"{IMG_DIR}/12.jpg", 55.40,  60.40),
    (f"{IMG_DIR}/13.jpg", 60.40,  65.46),
    # ep8-03 (65.46 - 95.30)
    (f"{IMG_DIR}/14.jpg", 65.46,  71.40),
    (f"{IMG_DIR}/15.jpg", 71.40,  77.35),
    (f"{IMG_DIR}/16.jpg", 77.35,  83.30),
    (f"{IMG_DIR}/17.jpg", 83.30,  89.25),
    (f"{IMG_DIR}/18.jpg", 89.25,  95.20),
    # ep8-04 (95.20 - 119.00)
    (f"{IMG_DIR}/19.jpg", 95.20, 101.15),
    (f"{IMG_DIR}/20.jpg",101.15, 107.10),
    (f"{IMG_DIR}/21.jpg",107.10, 113.05),
    (f"{IMG_DIR}/22.jpg",113.05, 119.00),
    # ep8-05 (119.00 - 156.00)
    (f"{IMG_DIR}/23.jpg",119.00, 124.20),
    (f"{IMG_DIR}/24.jpg",124.20, 129.10),
    (f"{IMG_DIR}/25.jpg",129.10, 134.80),
    (f"{IMG_DIR}/26.jpg",134.80, 140.40),
    (f"{IMG_DIR}/27.jpg",140.40, 145.60),
    (f"{IMG_DIR}/28.jpg",145.60, 150.80),
    (f"{IMG_DIR}/29.jpg",150.80, 156.00),
    # ep8-06 (156.00 - 184.45)
    (f"{IMG_DIR}/30.jpg",156.00, 159.80),
    (f"{IMG_DIR}/31.jpg",159.80, 164.20),
    (f"{IMG_DIR}/32.jpg",164.20, 168.40),
    (f"{IMG_DIR}/33.jpg",168.40, 173.40),
    (f"{IMG_DIR}/34.jpg",173.40, 178.80),
    (f"{IMG_DIR}/35.jpg",178.80, 184.45),
    # ep8-07 (184.45 - 216.42) + 2PM Title Card + HUD #40
    (f"{IMG_DIR}/36.jpg",184.45, 190.20),
    (f"{IMG_DIR}/37.jpg",190.20, 195.80),
    (card_2pm,           195.80, 199.50),
    (f"{IMG_DIR}/38.jpg",199.50, 205.20),
    (f"{IMG_DIR}/39.jpg",205.20, 210.80),
    (hud40_path,         210.80, 216.42),
    # ep8-08 (216.42 - 246.42)
    (f"{IMG_DIR}/41.jpg",216.42, 220.80),
    (f"{IMG_DIR}/42.jpg",220.80, 226.60),
    (f"{IMG_DIR}/43.jpg",226.60, 231.00),
    (f"{IMG_DIR}/44.jpg",231.00, 236.20),
    (f"{IMG_DIR}/45.jpg",236.20, 241.80),
    (f"{IMG_DIR}/46.jpg",241.80, 246.42),
    # ep8-09 (246.42 - 276.87)
    (f"{IMG_DIR}/47.jpg",246.42, 252.20),
    (f"{IMG_DIR}/48.jpg",252.20, 257.90),
    (f"{IMG_DIR}/49.jpg",257.90, 261.60),
    (f"{IMG_DIR}/50.jpg",261.60, 265.20),
    (f"{IMG_DIR}/51.jpg",265.20, 268.30),
    (f"{IMG_DIR}/52.jpg",268.30, 273.00),
    (f"{IMG_DIR}/53.jpg",273.00, 276.87),
    # ep8-10 (276.87 - 303.55)
    (f"{IMG_DIR}/54.jpg",276.87, 281.80),
    (f"{IMG_DIR}/55.jpg",281.80, 287.20),
    (f"{IMG_DIR}/56.jpg",287.20, 292.40),
    (f"{IMG_DIR}/57.jpg",292.40, 297.80),
    (f"{IMG_DIR}/58.jpg",297.80, 303.55),
    # ep8-11 (303.55 - 319.23) + Colonel's Note Card
    (f"{IMG_DIR}/59.jpg",303.55, 309.45),
    (card_note,          309.45, 313.55),
    (f"{IMG_DIR}/60.jpg",313.55, 319.23),
    # ep8-12 (319.23 - audio_dur)
    (f"{IMG_DIR}/61.jpg",319.23, 322.60),
    (f"{IMG_DIR}/62.jpg",322.60, 326.10),
    (f"{IMG_DIR}/63.jpg",326.10, 329.80),
    (f"{IMG_DIR}/64.jpg",329.80, 333.70),
    (f"{IMG_DIR}/65.jpg",333.70, audio_dur),
    # End Card (+5.0s)
    (card_end,           audio_dur, audio_dur + 5.00),
]

max_d = 0.0
for i, (p, t0, t1) in enumerate(TIMELINE, 1):
    d = round(t1 - t0, 3)
    assert 0.5 <= d <= 6.00, f"Shot {i} duration {d}s violates <= 6.0s rule!"
    assert os.path.exists(p), f"Missing {p}"
    max_d = max(max_d, d)
print(f"Verified {len(TIMELINE)} clips! Max shot duration = {max_d:.2f}s (hard <= 6.0s PASS)")

# Render each clip with smooth Ken Burns camera motion
MOTIONS = ["zoom_in", "pan_lr", "zoom_out", "pan_rl", "zoom_in_slow"]
FPS = 30

def render_clip(args):
    idx, img_path, t0, t1 = args
    dur = t1 - t0
    frames = max(1, int(round(dur * FPS)))
    out_clip = f"{CLIPS_DIR}/clip_{idx:03d}.mp4"
    mot = MOTIONS[idx % len(MOTIONS)]
    # Keep HUD & text cards subtle so Persian text stays rock-steady
    if "cards/" in img_path:
        z_expr = f"1+0.025*on/{frames}"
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
        y_expr = f"(ih-ih/zoom)*0.45"

    vf = f"scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s=1920x1080:fps={FPS},format=yuv420p"
    if idx == len(TIMELINE):
        # Smooth 1.2s fade out on end card
        vf += f",fade=t=out:st={max(0.1, dur-1.2):.2f}:d=1.2"
    cmd = [
        "ffmpeg", "-y", "-i", img_path, "-vf", vf,
        "-t", f"{dur:.3f}", "-r", str(FPS),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        out_clip
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_clip

tasks = [(i, p, t0, t1) for i, (p, t0, t1) in enumerate(TIMELINE, 1)]
with ThreadPoolExecutor(max_workers=4) as ex:
    clips = list(ex.map(render_clip, tasks))
print(f"Rendered all {len(clips)} 1080p clips!")

# Concat video clips
concat_txt = f"{CLIPS_DIR}/concat.txt"
with open(concat_txt, "w") as f:
    for c in clips:
        f.write(f"file '{c}'\n")
vid_only = f"{CLIPS_DIR}/video_only.mp4"
subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", vid_only],
               check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# Pad audio with 5s silence for the end card & mux into final +faststart MP4
subprocess.run([
    "ffmpeg", "-y", "-i", vid_only, "-i", AUDIO_MP3,
    "-filter_complex", "[1:a]apad=pad_dur=5.2[a]",
    "-map", "0:v", "-map", "[a]",
    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
    "-shortest", "-movflags", "+faststart", OUT_MP4
], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

v_dur = float(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=duration","-of","csv=p=0",OUT_MP4], text=True).strip())
a_dur = float(subprocess.check_output(["ffprobe","-v","error","-select_streams","a:0","-show_entries","stream=duration","-of","csv=p=0",OUT_MP4], text=True).strip())
drift = abs(v_dur - a_dur)
sz_mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
print(f"FINAL MP4 READY: {OUT_MP4}")
print(f"  Video={v_dur:.3f}s, Audio={a_dur:.3f}s, A/V drift={drift:.3f}s, Size={sz_mb:.1f} MB")

# Extract 16-frame Final MP4 QA Contact Sheet
qa_dir = f"{CLIPS_DIR}/qa_frames"
os.makedirs(qa_dir, exist_ok=True)
times = [round(t, 2) for t in [2.0, 22.0, 42.0, 68.0, 92.0, 110.0, 138.0, 162.0, 197.5, 213.0, 239.0, 259.5, 284.0, 311.5, 335.0, v_dur - 2.5]]
frames_im = []
for i, ts in enumerate(times, 1):
    fp = f"{qa_dir}/f_{i:02d}.jpg"
    subprocess.run(["ffmpeg", "-y", "-ss", str(ts), "-i", OUT_MP4, "-frames:v", "1", "-q:v", "3", fp],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    frames_im.append((ts, Image.open(fp).convert("RGB").resize((480, 270), Image.Resampling.LANCZOS)))

sheet = Image.new("RGB", (4*480 + 5*10, 4*270 + 5*10), (16, 20, 26))
sd = ImageDraw.Draw(sheet)
for idx, (ts, im) in enumerate(frames_im):
    r, c = divmod(idx, 4)
    x, y = 10 + c*490, 10 + r*280
    sheet.paste(im, (x, y))
    sd.rectangle([x+6, y+6, x+95, y+34], fill=(0,0,0))
    sd.text((x+12, y+10), f"{int(ts//60):02d}:{int(ts%60):02d}", fill=(255, 220, 80))
sheet.save(QA_SHEET, "JPEG", quality=88)
print(f"Saved 16-frame Final MP4 QA Sheet: {QA_SHEET}")
