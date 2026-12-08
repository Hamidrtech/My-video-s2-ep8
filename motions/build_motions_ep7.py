import os, math, subprocess
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "/working_dir/c_897fb9dda246716b/artifacts/file_generation/ttl=63d/output"
WORK_DIR = "motions_work"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(WORK_DIR, exist_ok=True)

FONT_LALEZAR = "/working_dir/c_b47198a59f972a9a/repo_s2/video/public/fonts/Lalezar-Regular.ttf"
FONT_VAZIR_B = "/working_dir/c_b47198a59f972a9a/repo_s2/video/public/fonts/Vazirmatn-Black.ttf"
FONT_VAZIR_S = "/working_dir/c_b47198a59f972a9a/repo_s2/video/public/fonts/Vazirmatn-SemiBold.ttf"

W, H, FPS = 1920, 1080, 30
F_TITLE = ImageFont.truetype(FONT_LALEZAR, 62)
F_BIG   = ImageFont.truetype(FONT_LALEZAR, 76)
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

def draw_grid_bg(draw, accent=(75, 175, 225)):
    for x in range(0, W, 64):
        draw.line([(x, 0), (x, H)], fill=(20, 28, 38), width=1)
    for y in range(0, H, 64):
        draw.line([(0, y), (W, y)], fill=(20, 28, 38), width=1)
    m, c = 36, 44
    draw.rectangle([m, m, W-m, H-m], outline=(48, 66, 88), width=2)
    for (x0, y0, dx, dy) in [(m,m,c,c), (W-m,m,-c,c), (m,H-m,c,-c), (W-m,H-m,-c,-c)]:
        draw.line([(x0, y0), (x0+dx, y0)], fill=accent, width=5)
        draw.line([(x0, y0), (x0, y0+dy)], fill=accent, width=5)

def render_video(out_path, dur_s, frame_fn):
    n_frames = int(round(dur_s * FPS))
    cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", out_path
    ]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    qa_snaps = {}
    snap_idx = {int(n_frames*0.15), int(n_frames*0.45), int(n_frames*0.75), n_frames-2}
    for f in range(n_frames):
        t = f / float(FPS)
        prog = f / float(max(1, n_frames - 1))
        im = frame_fn(t, prog)
        if f in snap_idx:
            qa_snaps[f] = im.copy()
        p.stdin.write(im.tobytes())
    p.stdin.close()
    p.wait()
    assert p.returncode == 0
    print(f"RENDERED: {out_path} ({dur_s:.2f}s, {n_frames} frames, {os.path.getsize(out_path)//1024} KB)", flush=True)
    return [qa_snaps[k] for k in sorted(qa_snaps.keys())]

# =========================================================================
# MOTION 1 (EP7): Force Imbalance Comparison (5.8s)
# =========================================================================
def m1_ep7_forces(t, p):
    im = Image.new("RGB", (W, H), (10, 14, 20))
    d = ImageDraw.Draw(im)
    draw_grid_bg(d, accent=(235, 85, 70))

    d.rounded_rectangle([80, 62, 1840, 158], radius=16, fill=(16, 22, 32), outline=(235, 85, 70), width=3)
    rtl(d, (960, 110), "مقایسه نابرابر نیروها — شب ۱۲۶ (هوای منفی ۱۶ درجه)", F_TITLE, (255, 220, 95), anchor="mm", sw=2)

    # Right box: Colonel's Convoy (Red)
    d.rounded_rectangle([990, 200, 1835, 855], radius=20, fill=(28, 14, 16), outline=(235, 65, 60), width=3)
    rtl(d, (1412, 258), "کاروان مسلح سرهنگ", F_TITLE, (255, 100, 90), anchor="mm", sw=2)

    # Left box: Your Group (Cyan/Gold)
    d.rounded_rectangle([85, 200, 930, 855], radius=20, fill=(14, 24, 34), outline=(75, 205, 235), width=3)
    rtl(d, (507, 258), "جبهه شما (باغ انار و کوره)", F_TITLE, (105, 230, 255), anchor="mm", sw=2)

    rows = [
        ("نیروی جنگی", "۳۰ نفر مسلح", 0.94, "۴ مدافع اصلی", 0.16, 0.10),
        ("سلاح و مهمات", "کلاشینکف + بی‌سیم", 0.96, "۴ تفنگ شکاری (< ۲۰ فشنگ)", 0.14, 0.28),
        ("خودرو و تحرک", "۶ ماشین مسلح", 0.90, "۲ وانت (تخلیه غیرنظامیان)", 0.25, 0.46),
    ]
    for i, (lbl, r_txt, r_val, l_txt, l_val, t_on) in enumerate(rows):
        y = 355 + i * 162
        bp = ease_out((p - t_on) * 3.0)
        # Right (Colonel)
        rtl(d, (1785, y), f"{lbl}: {r_txt}", F_BODY, (255, 225, 220), anchor="rm")
        d.rounded_rectangle([1045, y+38, 1785, y+76], radius=10, fill=(45, 22, 24), outline=(120, 45, 45), width=2)
        rw = int(732 * r_val * bp)
        if rw > 8:
            d.rounded_rectangle([1781 - rw, y+42, 1781, y+72], radius=8, fill=(235, 60, 55))
        # Left (Your group)
        rtl(d, (880, y), f"{lbl}: {l_txt}", F_BODY, (220, 242, 250), anchor="rm")
        d.rounded_rectangle([140, y+38, 880, y+76], radius=10, fill=(20, 36, 48), outline=(55, 110, 140), width=2)
        lw = int(732 * l_val * bp)
        if lw > 8:
            d.rounded_rectangle([876 - lw, y+42, 876, y+72], radius=8, fill=(75, 215, 240))

    # Bottom conclusion banner
    cp = ease_out((p - 0.62) * 3.5)
    if cp > 0:
        d.rounded_rectangle([85, 895, 1835, 1012], radius=16, fill=(135, 32, 24), outline=(255, 210, 75), width=4)
        rtl(d, (960, 954), "فرار کنیم می‌میریم، بجنگیم می‌میریم — تنها راه: گیر انداختن کاروان در تله یخ!", F_SUB, (255, 250, 235), anchor="mm", sw=2)
    return im

# =========================================================================
# MOTION 2 (EP7): 40m Ice Slope Trap & 10-Second Road Lock (6.0s)
# =========================================================================
def m2_ep7_ice_trap(t, p):
    im = Image.new("RGB", (W, H), (10, 16, 24))
    d = ImageDraw.Draw(im)
    draw_grid_bg(d, accent=(95, 220, 255))

    d.rounded_rectangle([80, 62, 1840, 158], radius=16, fill=(14, 26, 38), outline=(95, 220, 255), width=3)
    rtl(d, (960, 110), "طراحی تله یخ روی شیب ۴۰ متری — دمای منفی ۱۶ درجه", F_TITLE, (130, 235, 255), anchor="mm", sw=2)

    # Main tactical diagram box
    d.rounded_rectangle([80, 192, 1840, 860], radius=20, fill=(15, 22, 32), outline=(65, 105, 140), width=3)

    # Top wall ("دیوار باغ انار") & Bottom wall ("دیواره سنگی دره")
    d.rectangle([140, 290, 1780, 335], fill=(115, 78, 58), outline=(175, 130, 100), width=3)
    rtl(d, (960, 252), "دیوار آجری باغ انار", F_BODY, (225, 195, 165), anchor="mm")
    d.rectangle([140, 675, 1780, 725], fill=(72, 78, 86), outline=(120, 130, 140), width=3)
    rtl(d, (960, 765), "دیواره سنگی کنار جاده (بدون راه فرار)", F_BODY, (185, 195, 205), anchor="mm")

    # Narrow 40m road surface
    d.rectangle([140, 335, 1780, 675], fill=(32, 38, 46))

    # Phase 1 (0.0 -> 0.42): 200L Water freezes into mirror ice sheet across middle 40m slope
    ice_p = ease_out(p * 2.8)
    ix0, ix1 = 560, 560 + int(760 * ice_p)
    if ix1 > ix0 + 10:
        d.rectangle([ix0, 342, ix1, 668], fill=(105, 210, 245), outline=(210, 248, 255), width=3)
        # Ice sheen diagonal stripes
        for sx in range(ix0 + 30, ix1 - 20, 95):
            d.line([(sx, 360), (sx - 45, 650)], fill=(185, 242, 255), width=4)
    if p > 0.18:
        rtl(d, (940, 395), "۲۰۰ لیتر آب چاه -> یخ آینه‌ای در ۱۰ دقیقه + لایه نازک برف", F_BODY, (12, 28, 42), anchor="mm")

    # Phase 2 (0.38 -> 1.0): Convoy enters from right -> Truck #1 skids & hits stone wall -> Truck #2 slams in -> 4 trucks trapped!
    cp = ease_io((p - 0.36) * 1.75)
    # Truck 1 (skids diagonally into bottom stone wall)
    t1x = int(1680 - 760 * cp)
    t1y = int(495 + 110 * max(0.0, (cp - 0.45) / 0.55))
    d.rounded_rectangle([t1x-62, t1y-32, t1x+62, t1y+32], radius=10, fill=(235, 55, 50), outline=(255, 225, 180), width=3)
    rtl(d, (t1x, t1y), "وانت ۱", F_SMALL, (255, 255, 255), anchor="mm")

    # Truck 2 (slams into side of Truck 1)
    t2x = int(1840 - 760 * cp)
    t2y = int(495 - 50 * max(0.0, (cp - 0.55) / 0.45))
    if t2x < 1760:
        d.rounded_rectangle([t2x-62, t2y-32, t2x+62, t2y+32], radius=10, fill=(215, 48, 45), outline=(255, 210, 160), width=3)
        rtl(d, (t2x, t2y), "وانت ۲", F_SMALL, (255, 255, 255), anchor="mm")

    # 4 Rear trucks stuck behind
    for k in range(3):
        rx = int(t2x + 155 + k * 145)
        if rx < 1740:
            d.rounded_rectangle([rx-55, 470, rx+55, 526], radius=8, fill=(165, 45, 45), outline=(230, 160, 150), width=2)
            rtl(d, (rx, 498), f"ماشین {k+3}", F_SMALL, (245, 230, 230), anchor="mm")

    # Crash spark flash when cp > 0.78
    if cp > 0.78:
        pulse = (t * 5.0) % 1.0
        pr = int(25 + pulse * 55)
        d.ellipse([t1x+30-pr, t1y-20-pr, t1x+30+pr, t1y-20+pr], outline=(255, 210, 65), width=5)
        rtl(d, (960, 820), "قفل کامل جاده در ۱۰ ثانیه — ۴ ماشین عقبی راه دور زدن ندارند!", F_SUB, (255, 215, 80), anchor="mm", sw=2)

    # Bottom status bar
    d.rounded_rectangle([80, 895, 1840, 1012], radius=16, fill=(18, 30, 44), outline=(95, 220, 255), width=3)
    rtl(d, (960, 954), "نتیجه: توقف کامل کاروان ۶ ماشینی سرهنگ بدون شلیک حتی یک گلوله!", F_SUB, (235, 248, 255), anchor="mm", sw=2)
    return im

# =========================================================================
# MOTION 3 (EP7): Temperature Inversion Sound Wave -> 100+ Infected Swarm (6.0s)
# =========================================================================
def m3_ep7_inversion(t, p):
    im = Image.new("RGB", (W, H), (10, 12, 18))
    d = ImageDraw.Draw(im)
    draw_grid_bg(d, accent=(255, 165, 55))

    d.rounded_rectangle([80, 62, 1840, 158], radius=16, fill=(22, 18, 16), outline=(255, 165, 55), width=3)
    rtl(d, (960, 110), "قانون وارونگی دما در سرمای خشک — انتقال صدا تا ۳ کیلومتر", F_TITLE, (255, 200, 75), anchor="mm", sw=2)

    # Diagram canvas
    d.rounded_rectangle([80, 192, 1840, 860], radius=20, fill=(14, 18, 26), outline=(75, 90, 115), width=3)

    # Upper warm air inversion ceiling (bends sound waves back down!)
    d.rectangle([95, 210, 1825, 345], fill=(38, 24, 24))
    d.line([(95, 345), (1825, 345)], fill=(235, 115, 75), width=4)
    rtl(d, (960, 278), "لایه هوای گرم‌تر بالا (سقف بازتاب امواج صوتی)", F_BODY, (255, 165, 130), anchor="mm")

    # Cold dense lower air layer
    rtl(d, (960, 405), "لایه هوای سرد و متراکم پایین (منفی ۱۶ درجه)", F_SMALL, (130, 205, 245), anchor="mm")

    # Ground line
    gy = 755
    d.line([(120, gy), (1800, gy)], fill=(135, 155, 175), width=5)

    # Right side: Colonel's Convoy & Iron Drums (Sound Source)
    sx, sy = 1580, 710
    d.rounded_rectangle([sx-130, sy-42, sx+130, sy+42], radius=12, fill=(220, 55, 50), outline=(255, 220, 160), width=3)
    rtl(d, (sx, sy), "کاروان سرهنگ\n(رگبار کلاشینکف)", F_SMALL, (255, 255, 255), anchor="mm")

    # Left side: Textile Factory (3 km away — 100+ Infected)
    fx, fy = 330, 710
    d.rounded_rectangle([fx-140, fy-42, fx+140, fy+42], radius=12, fill=(45, 58, 72), outline=(145, 220, 195), width=3)
    rtl(d, (fx, fy), "سوله کارخانه نساجی\n(فاصله ۳ کیلومتر)", F_SMALL, (220, 245, 240), anchor="mm")

    # Animated arched sound waves bouncing off inversion ceiling from Convoy -> Textile Factory!
    wp = ease_out(p * 1.9)
    for k in range(3):
        u_max = max(0.0, min(1.0, wp - k * 0.10))
        if u_max > 0.02:
            pts = []
            steps = int(60 * u_max)
            for s in range(max(2, steps)):
                u = s / 59.0
                x = int(sx - (sx - fx) * u)
                # Parabolic bounce off inversion ceiling
                y = int(sy - 30 - 335 * math.sin(u * math.pi) + k * 28)
                pts.append((x, y))
            d.line(pts, fill=(255, 195, 65) if k == 0 else (235, 130, 55), width=6 if k == 0 else 3)
    if wp > 0.45:
        rtl(d, (960, 500), "۲۰ ثانیه شلیک پیاپی + صدای بشکه‌های آهنی -> ۳ کیلومتر برد صدا", F_BODY, (255, 220, 100), anchor="mm", sw=2)

    # Phase 2 (p > 0.50): 100+ Infected Swarm surging from Textile Factory -> Convoy!
    sp = ease_io((p - 0.48) * 1.9)
    if sp > 0:
        for i in range(18):
            row_off = (i % 3) * 26 - 26
            lag = (i // 3) * 0.06
            u = max(0.0, min(1.0, sp - lag))
            if u > 0:
                ix = int(fx + 145 + (sx - fx - 290) * u)
                iy = int(685 + row_off + 8 * math.sin(t * 10 + i))
                d.ellipse([ix-9, iy-9, ix+9, iy+9], fill=(90, 255, 175), outline=(220, 255, 240), width=2)
        if sp > 0.35:
            rtl(d, (960, 625), "هجوم بیش از ۱۰۰ آلوده به سمت نور چراغ‌های کاروان!", F_SUB, (105, 255, 185), anchor="mm", sw=2)

    # Bottom banner
    d.rounded_rectangle([80, 895, 1840, 1012], radius=16, fill=(135, 24, 24), outline=(255, 195, 75), width=4)
    rtl(d, (960, 954), "سرهنگ در دام قانون سکوت افتاد: ۲ وانت رها شد و کاروان دنده‌عقب فرار کرد!", F_SUB, (255, 248, 238), anchor="mm", sw=2)
    return im

MOTIONS = [
    ("EP7-Motion-01-Force-Comparison.mp4",      5.80, m1_ep7_forces),
    ("EP7-Motion-02-Ice-Slope-Trap.mp4",        6.00, m2_ep7_ice_trap),
    ("EP7-Motion-03-Temperature-Inversion.mp4", 6.00, m3_ep7_inversion),
]

all_snaps = []
for fname, dur, fn in MOTIONS:
    snaps = render_video(os.path.join(OUT_DIR, fname), dur, fn)
    all_snaps.append((fname, snaps))

TW, TH, PAD = 420, 236, 10
canvas = Image.new("RGB", (4*TW + 5*PAD, 3*TH + 4*PAD), (14, 16, 20))
draw = ImageDraw.Draw(canvas)
for r, (fname, snaps) in enumerate(all_snaps):
    for c, im in enumerate(snaps[:4]):
        x = PAD + c*(TW + PAD)
        y = PAD + r*(TH + PAD)
        canvas.paste(im.resize((TW, TH), Image.LANCZOS), (x, y))
qa_p = f"{WORK_DIR}/motions_ep7_qa_sheet.jpg"
canvas.save(qa_p, quality=88)
print(f"ALL 3 EP7 MOTIONS RENDERED! Saved QA Sheet: {qa_p}")
