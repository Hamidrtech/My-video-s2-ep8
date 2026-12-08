import os, json, math, shutil, subprocess
from PIL import Image, ImageDraw, ImageFont

GEN_DIR = "/working_dir/c_897fb9dda246716b/user_uploaded_files/ttl=63d/tool_generated"
OUT_DIR = "/working_dir/c_897fb9dda246716b/artifacts/file_generation/ttl=63d/output"
IMG_DIR = "ep10/images"
os.makedirs(IMG_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)

FONT_LALEZAR = "/working_dir/c_b47198a59f972a9a/repo_s2/video/public/fonts/Lalezar-Regular.ttf"
FONT_VAZIR_B = "/working_dir/c_b47198a59f972a9a/repo_s2/video/public/fonts/Vazirmatn-Black.ttf"
FONT_VAZIR_S = "/working_dir/c_b47198a59f972a9a/repo_s2/video/public/fonts/Vazirmatn-SemiBold.ttf"

W, H, FPS = 1920, 1080, 30
F_TITLE = ImageFont.truetype(FONT_LALEZAR, 62)
F_SUB   = ImageFont.truetype(FONT_VAZIR_B, 36)
F_BODY  = ImageFont.truetype(FONT_VAZIR_S, 30)
F_SMALL = ImageFont.truetype(FONT_VAZIR_S, 24)

def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3

def ease_io(x):
    x = max(0.0, min(1.0, x))
    return 3*x*x - 2*x*x*x

def rtl(draw, xy, text, font, fill, anchor="mm", sw=0, sf=(0,0,0)):
    draw.text(xy, text, font=font, fill=fill, anchor=anchor, direction="rtl", language="fa",
              stroke_width=sw, stroke_fill=sf)

def draw_grid_bg(draw, accent=(255, 155, 55)):
    for x in range(0, W, 64):
        draw.line([(x, 0), (x, H)], fill=(20, 28, 38), width=1)
    for y in range(0, H, 64):
        draw.line([(0, y), (W, y)], fill=(20, 28, 38), width=1)
    m, c = 36, 44
    draw.rectangle([m, m, W-m, H-m], outline=(48, 66, 88), width=2)
    for (x0, y0, dx, dy) in [(m,m,c,c), (W-m,m,-c,c), (m,H-m,c,-c), (W-m,H-m,-c,-c)]:
        draw.line([(x0, y0), (x0+dx, y0)], fill=accent, width=5)
        draw.line([(x0, y0), (x0, y0+dy)], fill=accent, width=5)

def render_motion(out_path, dur_s, frame_fn):
    n_frames = int(round(dur_s * FPS))
    cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", out_path
    ]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    mid_im = None
    for f in range(n_frames):
        t = f / float(FPS)
        prog = f / float(max(1, n_frames - 1))
        im = frame_fn(t, prog)
        if f == int(n_frames * 0.78):
            mid_im = im.copy()
        p.stdin.write(im.tobytes())
    p.stdin.close()
    p.wait()
    assert p.returncode == 0
    print(f"RENDERED MOTION: {out_path} ({dur_s:.2f}s, {os.path.getsize(out_path)//1024} KB)", flush=True)
    return mid_im

# =========================================================================
# EP10 MOTION 1: Fuel Tank Trap & Smoke Wall (5.16s, 51.54 -> 56.70)
# =========================================================================
def m1_ep10_fuel(t, p):
    im = Image.new("RGB", (W, H), (12, 14, 18))
    d = ImageDraw.Draw(im)
    draw_grid_bg(d, accent=(255, 135, 45))

    d.rounded_rectangle([80, 62, 1840, 158], radius=16, fill=(24, 16, 14), outline=(255, 135, 45), width=3)
    rtl(d, (960, 110), "طرح تله تانکر گازوئیل — تبدیل دید ۲ کیلومتری به صفر!", F_TITLE, (255, 195, 75), anchor="mm", sw=2)

    # Courtyard schematic
    d.rounded_rectangle([80, 192, 1840, 865], radius=20, fill=(16, 20, 26), outline=(75, 90, 108), width=3)
    # Mud-brick walls + open front gate at bottom
    d.rectangle([280, 250, 1640, 800], outline=(165, 120, 85), width=10)
    d.rectangle([840, 785, 1080, 815], fill=(16, 20, 26)) # Open gate
    rtl(d, (960, 832), "درِ باز ایستگاه (ورود وانت اول سرهنگ)", F_BODY, (255, 145, 125), anchor="mm")

    # Diesel Tank on left inside yard
    d.rounded_rectangle([360, 340, 560, 445], radius=28, fill=(115, 70, 45), outline=(235, 165, 85), width=4)
    rtl(d, (460, 392), "تانکر گازوئیل", F_BODY, (255, 240, 215), anchor="mm")

    # Animated black fuel spill flowing from tank -> open gate!
    fp = ease_out(p * 2.1)
    if fp > 0:
        ex = int(560 + 400 * fp)
        ey = int(445 + 240 * fp)
        d.line([(560, 420), (ex, ey)], fill=(38, 42, 48), width=26)
        if fp > 0.4:
            rx = int(175 * min(1.0, (fp - 0.4) * 1.8))
            ry = int(85 * min(1.0, (fp - 0.4) * 1.8))
            d.ellipse([960-rx, 685-ry, 960+rx, 685+ry], fill=(28, 32, 38), outline=(95, 105, 115), width=3)

    # Lead truck entering gate & ignition flame wall!
    tp = ease_io((p - 0.35) * 2.2)
    ty = int(835 - 140 * tp)
    if tp > 0:
        d.rounded_rectangle([920, ty-45, 1000, ty+45], radius=10, fill=(220, 55, 50), outline=(255, 220, 160), width=3)
        rtl(d, (960, ty), "وانت ۱", F_SMALL, (255, 255, 255), anchor="mm")

    if p > 0.60:
        ip = ease_out((p - 0.60) * 3.0)
        fr = int(40 + 230 * ip)
        d.ellipse([960-fr, 660-int(fr*0.65), 960+fr, 660+int(fr*0.65)], fill=(235, 105, 30), outline=(255, 225, 85), width=5)
        rtl(d, (960, 660), "دیوار آتش و دود سیاه!\nدید: ۰ متر", F_SUB, (255, 255, 245), anchor="mm", sw=3)

    # Right side callout: 4 defenders behind back wall
    rtl(d, (1400, 340), "موقعیت ۴ مدافع\nپشت دیوار پشتی", F_BODY, (105, 230, 255), anchor="mm")
    d.rounded_rectangle([80, 895, 1840, 1012], radius=16, fill=(130, 35, 18), outline=(255, 200, 70), width=4)
    rtl(d, (960, 954), "هدف: کور کردن دید سرهنگ و خرید ۱۰ دقیقه زمان برای رسیدن کاروان (~۶۰ نفر) به جاده شمال", F_SUB, (255, 248, 238), anchor="mm", sw=2)
    return im

# =========================================================================
# EP10 MOTION 2: Dry Riverbed Escape Countdown (5.90s, 167.07 -> 172.97)
# =========================================================================
def m2_ep10_escape(t, p):
    im = Image.new("RGB", (W, H), (10, 15, 22))
    d = ImageDraw.Draw(im)
    draw_grid_bg(d, accent=(75, 235, 210))

    d.rounded_rectangle([80, 62, 1840, 158], radius=16, fill=(14, 26, 34), outline=(75, 235, 210), width=3)
    rtl(d, (960, 110), "عملیات خروج هم‌زمان از رودخونه‌ی خشک به جاده اصلی شمال", F_TITLE, (115, 250, 230), anchor="mm", sw=2)

    d.rounded_rectangle([80, 192, 1840, 865], radius=20, fill=(15, 22, 30), outline=(65, 95, 120), width=3)
    # Top Northern Highway
    d.line([(130, 280), (1790, 280)], fill=(125, 140, 155), width=14)
    rtl(d, (960, 235), "جاده اصلی شمال", F_SUB, (255, 225, 95), anchor="mm", sw=2)

    # Winding dry riverbed path from burning station (bottom-right) -> hidden bend -> highway (top-left)
    path = [(1520, 745), (1260, 680), (1020, 560), (760, 440), (480, 290)]
    d.line(path, fill=(55, 120, 130), width=18)

    # Burning station at bottom right + pulsing red infected swarm
    sx, sy = 1520, 745
    pr = int(35 + ((t * 2.5) % 1.0) * 65)
    d.ellipse([sx-pr, sy-pr, sx+pr, sy+pr], outline=(255, 75, 55), width=4)
    d.rounded_rectangle([sx-115, sy-32, sx+115, sy+32], radius=10, fill=(215, 55, 40), outline=(255, 215, 120), width=3)
    rtl(d, (sx, sy), "ایستگاه در آتش + آلوده‌ها", F_SMALL, (255, 255, 255), anchor="mm")

    # Van 1 (Doctor & Families) already reaching highway!
    u1 = ease_out(0.55 + p * 0.45)
    v1x = int(760 - 280 * u1)
    v1y = int(440 - 150 * u1)
    d.rounded_rectangle([v1x-170, v1y-28, v1x+170, v1y+28], radius=10, fill=(65, 225, 170), outline=(255, 255, 255), width=3)
    rtl(d, (v1x, v1y), "کامیونت + وانت ۱ (~۶۰ نفر)", F_SMALL, (10, 22, 18), anchor="mm")

    # Van 2 (Saeed waiting at 500m bend -> picking up 4 defenders & racing north!)
    u2 = ease_io((p - 0.15) * 1.25)
    v2x = int(1060 - 420 * u2)
    v2y = int(580 - 200 * u2)
    d.rounded_rectangle([v2x-195, v2y-28, v2x+195, v2y+28], radius=10, fill=(255, 210, 70), outline=(255, 255, 255), width=3)
    rtl(d, (v2x, v2y), "وانت ۲ (سعید - خالی برای تیم)", F_SMALL, (18, 20, 24), anchor="mm")

    d.rounded_rectangle([80, 895, 1840, 1012], radius=16, fill=(16, 32, 40), outline=(75, 235, 210), width=3)
    rtl(d, (960, 954), "سعید پس از هدایت کاروان با وانت خالی برگشت — همه بدون تلفات به جاده شمال رسیدند!", F_SUB, (235, 255, 250), anchor="mm", sw=2)
    return im

# =========================================================================
# EP10 MOTION 3: Northern Research Lab Radio Beacon (6.00s, 230.34 -> 236.34)
# =========================================================================
def m3_ep10_lab_signal(t, p):
    im = Image.new("RGB", (W, H), (8, 15, 14))
    d = ImageDraw.Draw(im)
    draw_grid_bg(d, accent=(75, 255, 155))

    d.rounded_rectangle([80, 62, 1840, 158], radius=16, fill=(12, 28, 22), outline=(75, 255, 155), width=3)
    blink = (int(t * 4) % 2 == 0)
    d.ellipse([1765, 90, 1805, 130], fill=(80, 255, 150) if blink else (25, 90, 50))
    rtl(d, (960, 110), "دریافت فرکانس زنده — ایستگاه تحقیقاتی کوهستان شمال", F_TITLE, (120, 255, 175), anchor="mm", sw=2)

    d.rounded_rectangle([80, 192, 1840, 865], radius=20, fill=(10, 20, 18), outline=(50, 135, 90), width=3)

    # Radio Tower Icon + Expanding Green Signal Waves at top-center
    tx, ty = 960, 390
    for k in range(4):
        wp = ((t * 1.1 + k * 0.25) % 1.0)
        wr = int(35 + wp * 260)
        col = int(245 * (1.0 - wp))
        d.ellipse([tx-wr, ty-wr, tx+wr, ty+wr], outline=(40, max(35, col), max(25, int(col*0.65))), width=4)
    # Tower triangle
    d.polygon([(tx, ty-55), (tx-35, ty+65), (tx+35, ty+65)], outline=(140, 255, 190), width=5)
    d.ellipse([tx-12, ty-67, tx+12, ty-43], fill=(110, 255, 165))
    rtl(d, (tx, ty+110), "آزمایشگاه تحقیقاتی شمال (فعال — ژنراتور و ارتباط رادیویی)", F_SUB, (145, 255, 195), anchor="mm", sw=2)

    # Animated live audio spectrum bar below
    wx0, wy0, wx1, wy1 = 260, 565, 1660, 715
    d.rounded_rectangle([wx0, wy0, wx1, wy1], radius=14, fill=(8, 14, 12), outline=(45, 120, 75), width=2)
    bars = 54
    bw = (wx1 - wx0 - 40) // bars
    for i in range(bars):
        u = i / float(bars)
        h_bar = int(56 * (0.25 + 0.75 * abs(math.sin(t * 9.0 + i * 0.55))) * math.sin(u * math.pi))
        bx = wx0 + 20 + i * bw
        cy = (wy0 + wy1) // 2
        d.rounded_rectangle([bx, cy - h_bar, bx + bw - 6, cy + h_bar], radius=4, fill=(80, 255, 155))

    # Quote box
    qp = ease_out((p - 0.15) * 3.0)
    if qp > 0:
        rtl(d, (960, 790), "«ایستگاه تحقیقاتی شمال... هر کی این پیام رو می‌شنوه، درِ پناهگاه بازه.»", F_TITLE, (255, 230, 110), anchor="mm", sw=2)

    d.rounded_rectangle([80, 895, 1840, 1012], radius=16, fill=(18, 36, 28), outline=(255, 215, 85), width=4)
    rtl(d, (960, 954), "پایان فصل دوم (روز ۱۲۸) — مسیر بعدی: کوهستان شمال و کشف راز مقاومت!", F_SUB, (255, 248, 225), anchor="mm", sw=2)
    return im

# Render the 3 EP10 Motions
m1_path = os.path.join(OUT_DIR, "EP10-Motion-01-Fuel-Trap.mp4")
m2_path = os.path.join(OUT_DIR, "EP10-Motion-02-Escape-Countdown.mp4")
m3_path = os.path.join(OUT_DIR, "EP10-Motion-03-Northern-Lab-Signal.mp4")

m1_prev = render_motion(m1_path, 5.16, m1_ep10_fuel)
m2_prev = render_motion(m2_path, 5.90, m2_ep10_escape)
m3_prev = render_motion(m3_path, 6.00, m3_ep10_lab_signal)

m1_prev.save("ep10/m1_prev.jpg", quality=90)
m2_prev.save("ep10/m2_prev.jpg", quality=90)
m3_prev.save("ep10/m3_prev.jpg", quality=90)


print("Updated Motion 1 & Motion 2 done!")
