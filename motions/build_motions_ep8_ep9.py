import os, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "/working_dir/c_897fb9dda246716b/artifacts/file_generation/ttl=63d/output"
WORK_DIR = "motions_work"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(WORK_DIR, exist_ok=True)

FONT_LALEZAR = "/working_dir/c_b47198a59f972a9a/repo_s2/video/public/fonts/Lalezar-Regular.ttf"
FONT_VAZIR_B = "/working_dir/c_b47198a59f972a9a/repo_s2/video/public/fonts/Vazirmatn-Black.ttf"
FONT_VAZIR_S = "/working_dir/c_b47198a59f972a9a/repo_s2/video/public/fonts/Vazirmatn-SemiBold.ttf"

W, H, FPS = 1920, 1080, 30

F_TITLE = ImageFont.truetype(FONT_LALEZAR, 64)
F_BIG   = ImageFont.truetype(FONT_LALEZAR, 84)
F_SUB   = ImageFont.truetype(FONT_VAZIR_B, 38)
F_BODY  = ImageFont.truetype(FONT_VAZIR_S, 32)
F_SMALL = ImageFont.truetype(FONT_VAZIR_S, 26)

def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3

def ease_io(x):
    x = max(0.0, min(1.0, x))
    return 3*x*x - 2*x*x*x

def rtl(draw, xy, text, font, fill, anchor="mm", sw=0, sf=(0,0,0)):
    draw.text(xy, text, font=font, fill=fill, anchor=anchor, direction="rtl", language="fa",
              stroke_width=sw, stroke_fill=sf)

def draw_grid_bg(draw, accent=(45, 75, 105)):
    # Subtle tactical blueprint grid + corner brackets
    for x in range(0, W, 64):
        draw.line([(x, 0), (x, H)], fill=(20, 30, 42), width=1)
    for y in range(0, H, 64):
        draw.line([(0, y), (W, y)], fill=(20, 30, 42), width=1)
    # Outer tactical frame
    m = 36
    draw.rectangle([m, m, W-m, H-m], outline=(48, 68, 92), width=2)
    c = 44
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
# MOTION 1 (EP8): Virus Resistance & Cold Canister (6.0s)
# =========================================================================
def m1_ep8_virus(t, p):
    im = Image.new("RGB", (W, H), (10, 15, 22))
    d = ImageDraw.Draw(im)
    draw_grid_bg(d, accent=(75, 210, 235))

    # Top header bar
    a_hd = ease_out(p * 4.0)
    d.rounded_rectangle([80, 72, 1840, 178], radius=16, fill=(16, 26, 38), outline=(75, 210, 235), width=3)
    rtl(d, (960, 125), "پرونده محرمانه شب ۴۲ — چادر قرنطینه چیتگر", F_TITLE, (95, 225, 250), anchor="mm", sw=2)

    # Left panel: Animated Cold Storage Canister + 3 Glowing Vials
    d.rounded_rectangle([90, 220, 760, 960], radius=22, fill=(14, 22, 32), outline=(65, 110, 145), width=3)
    rtl(d, (425, 275), "محفظه سرد نمونه‌های مقاوم", F_SUB, (255, 215, 90), anchor="mm")

    # 3 animated sample tubes filling up sequentially
    for i in range(3):
        cx = 230 + i * 195
        d.rounded_rectangle([cx-45, 360, cx+45, 740], radius=36, fill=(22, 34, 48), outline=(145, 195, 220), width=4)
        fill_p = ease_out((p - 0.12 - i*0.14) * 3.5)
        if fill_p > 0:
            y_top = int(730 - 310 * fill_p)
            d.rounded_rectangle([cx-36, y_top, cx+36, 730], radius=26, fill=(38, 195, 225))
            # Glowing pulse inside vial
            pulse = int(35 * (0.5 + 0.5 * math.sin(t * 5.0 + i)))
            d.ellipse([cx-24, y_top+20, cx+24, y_top+68], fill=(120+pulse, 240, 255))
        rtl(d, (cx, 795), f"نمونه {i+1}", F_BODY, (220, 235, 245), anchor="mm")
    rtl(d, (425, 890), "دمای نگهداری: زیر صفر — مهروموم شده", F_SMALL, (130, 220, 245), anchor="mm")

    # Right panel: Animated Biometric Resistance Graph + Key Stats
    d.rounded_rectangle([810, 220, 1830, 960], radius=22, fill=(14, 22, 32), outline=(65, 110, 145), width=3)
    rtl(d, (1780, 275), "واکنش بدن پس از گزیدگی در دو بازمانده:", F_SUB, (240, 245, 250), anchor="rm")

    # Animated ECG / viral load suppression graph
    gx0, gy0, gx1, gy1 = 870, 340, 1770, 620
    d.rectangle([gx0, gy0, gx1, gy1], fill=(9, 15, 22), outline=(45, 75, 100), width=2)
    # Red curve (normal infected -> spikes high)
    pts_r = []
    pts_c = []
    steps = int(120 * ease_out(p * 1.45))
    for k in range(max(2, steps)):
        u = k / 119.0
        x = gx0 + int(u * (gx1 - gx0))
        yr = gy1 - 30 - int((210 * (1 - math.exp(-3.5*u))) + 8*math.sin(u*28))
        yc = gy1 - 35 - int((95 * math.exp(-((u-0.25)/0.14)**2)) + 14 + 5*math.sin(u*35 + t*4))
        pts_r.append((x, yr))
        pts_c.append((x, yc))
    if len(pts_r) >= 2:
        d.line(pts_r, fill=(235, 65, 65), width=5)
        d.line(pts_c, fill=(65, 230, 245), width=6)
        d.ellipse([pts_c[-1][0]-9, pts_c[-1][1]-9, pts_c[-1][0]+9, pts_c[-1][1]+9], fill=(160, 255, 255))

    rtl(d, (1750, 375), "روند آلوده عادی (سقوط کامل)", F_SMALL, (245, 95, 95), anchor="rm")
    rtl(d, (1750, 580), "دو فرد مقاوم شب ۴۲ (سرکوب ویروس)", F_SMALL, (85, 235, 250), anchor="rm")

    # 3 Animated status badges
    cards = [
        ("تعداد افراد مقاوم: ۲ نفر", (255, 215, 85), 0.30),
        ("تب و علائم تغییر: صفر — کاملاً پایدار", (90, 240, 165), 0.48),
        ("هدف سرهنگ: کنترل کل اردوگاه‌ها با این نمونه‌ها", (255, 95, 85), 0.65),
    ]
    for idx, (txt, col, t_on) in enumerate(cards):
        cp = ease_out((p - t_on) * 4.0)
        if cp > 0.02:
            y = 665 + idx * 92
            slide = int((1.0 - cp) * 90)
            d.rounded_rectangle([870 + slide, y, 1770 + slide, y + 72], radius=14, fill=(20, 32, 46), outline=col, width=3)
            rtl(d, (1740 + slide, y + 36), txt, F_BODY, col, anchor="rm")
    return im

# =========================================================================
# MOTION 2 (EP8): Colonel's Map Red Circle Alert (6.0s)
# =========================================================================
def m2_ep8_map_alert(t, p):
    im = Image.new("RGB", (W, H), (12, 14, 18))
    d = ImageDraw.Draw(im)
    draw_grid_bg(d, accent=(235, 70, 60))

    # Stylized tactical roads on dark parchment-slate map
    d.rounded_rectangle([85, 80, 1835, 860], radius=20, fill=(22, 26, 30), outline=(90, 82, 68), width=3)
    # Contour curves
    for r in range(140, 720, 110):
        d.arc([220-r//2, 220-r//3, 1680+r//2, 800+r//3], 10, 175, fill=(38, 43, 48), width=2)
    # Roads
    d.line([(200, 680), (620, 520), (1220, 440), (1700, 260)], fill=(125, 115, 95), width=8)
    d.line([(620, 520), (680, 250)], fill=(95, 88, 76), width=5)

    # Location 1: Bagh-e Anar (crossed out)
    bx, by = 540, 550
    d.ellipse([bx-22, by-22, bx+22, by+22], fill=(80, 90, 100), outline=(150, 160, 170), width=3)
    rtl(d, (bx, by+55), "باغ انار (هدف قبلی)", F_BODY, (145, 155, 165), anchor="mm")
    if p > 0.22:
        xp = ease_out((p - 0.22) * 5.0)
        sz = int(34 * xp)
        d.line([(bx-sz, by-sz), (bx+sz, by+sz)], fill=(200, 70, 70), width=7)
        d.line([(bx+sz, by-sz), (bx-sz, by+sz)], fill=(200, 70, 70), width=7)

    # Location 2: Agricultural Station (TARGET — animated 360° red marker circle!)
    sx, sy = 1240, 435
    d.rectangle([sx-30, sy-22, sx+30, sy+22], fill=(235, 185, 65), outline=(255, 240, 180), width=3)
    rtl(d, (sx, sy-195), "ایستگاه کشاورزی", F_TITLE, (255, 225, 95), anchor="mm", sw=3)

    # Animated red marker circle drawing around station
    cp = ease_out((p - 0.30) * 2.5)
    if cp > 0:
        ang = int(360 * cp)
        d.arc([sx-155, sy-155, sx+155, sy+155], -90, -90 + ang, fill=(235, 42, 42), width=14)
        d.arc([sx-142, sy-142, sx+142, sy+142], -90, -90 + int(ang*0.92), fill=(255, 85, 75), width=5)

    # Expanding red warning pulse after circle finishes
    if p > 0.55:
        rp = ((t * 1.4) % 1.0)
        rad = int(155 + rp * 140)
        col_v = int(220 * (1.0 - rp))
        d.ellipse([sx-rad, sy-rad, sx+rad, sy+rad], outline=(col_v, 40, 40), width=4)

    # Bottom red alert banner with countdown
    bp = ease_out((p - 0.45) * 3.5)
    if bp > 0:
        d.rounded_rectangle([85, 890, 1835, 1020], radius=16, fill=(140, 22, 22), outline=(255, 195, 75), width=4)
        blink = (int(t * 4) % 2 == 0)
        d.ellipse([1760, 933, 1804, 977], fill=(255, 220, 60) if blink else (180, 40, 40))
        rtl(d, (1730, 955), "یادداشت سرهنگ: برف ساعت ۴ صبح قطع میشه — حمله قبل از طلوع (۶ ساعت مانده)", F_SUB, (255, 250, 240), anchor="rm", sw=2)
    return im

# =========================================================================
# MOTION 3 (EP9): Midnight Radio Signal Radar (< 50m) (5.8s)
# =========================================================================
def m3_ep9_radar(t, p):
    im = Image.new("RGB", (W, H), (8, 14, 12))
    d = ImageDraw.Draw(im)
    draw_grid_bg(d, accent=(55, 235, 125))

    # Top bar
    d.rounded_rectangle([80, 66, 1840, 166], radius=16, fill=(12, 26, 20), outline=(55, 235, 125), width=3)
    blink = (int(t * 5) % 2 == 0)
    d.ellipse([1770, 96, 1810, 136], fill=(60, 255, 130) if blink else (20, 90, 45))
    rtl(d, (960, 116), "سیگنال زنده روی کانال ۴ — ساعت ۱۲:۳۰ نیمه‌شب", F_TITLE, (110, 255, 155), anchor="mm", sw=2)

    # Left: Animated Green Radar Scope centered on station
    cx, cy = 620, 580
    for r in [95, 190, 285, 370]:
        d.ellipse([cx-r, cy-r, cx+r, cy+r], outline=(32, 95, 58), width=2)
    d.line([(cx-380, cy), (cx+380, cy)], fill=(28, 80, 48), width=2)
    d.line([(cx, cy-380), (cx, cy+380)], fill=(28, 80, 48), width=2)

    # Rotating radar sweep line
    ang = (t * 2.4) % (2 * math.pi)
    for k in range(18):
        a2 = ang - k * 0.035
        col_g = max(20, int(230 - k * 12))
        d.line([(cx, cy), (cx + int(370*math.cos(a2)), cy + int(370*math.sin(a2)))], fill=(20, col_g, 80), width=3)

    # Center dot (Protagonist in room)
    d.ellipse([cx-12, cy-12, cx+12, cy+12], fill=(255, 230, 95))
    rtl(d, (cx, cy+36), "اتاقک ایستگاه", F_SMALL, (255, 230, 95), anchor="mm")

    # Blinking close transmitter target (< 50m behind storage shed)
    tx, ty = cx + 125, cy - 105
    if p > 0.18:
        pulse = (t * 2.2) % 1.0
        pr = int(16 + pulse * 68)
        d.ellipse([tx-pr, ty-pr, tx+pr, ty+pr], outline=(65, 255, 135), width=4)
        d.ellipse([tx-13, ty-13, tx+13, ty+13], fill=(255, 75, 65), outline=(255, 240, 240), width=3)
        d.line([(cx, cy), (tx, ty)], fill=(255, 95, 80), width=3)
        rtl(d, (tx+15, ty-42), "فرستنده ناشناس!", F_BODY, (255, 105, 90), anchor="mm", sw=2)

    # Right panel: Live Signal Strength Bars & Distance Readout
    d.rounded_rectangle([1070, 220, 1835, 950], radius=22, fill=(12, 22, 18), outline=(45, 135, 80), width=3)
    rtl(d, (1790, 280), "تحلیل سیگنال دریافتی:", F_SUB, (130, 255, 170), anchor="rm")

    # Live animated audio/RF waveform
    wx0, wy0, wx1, wy1 = 1120, 340, 1785, 510
    d.rectangle([wx0, wy0, wx1, wy1], fill=(8, 14, 11), outline=(40, 100, 62), width=2)
    wpts = []
    for k in range(90):
        u = k / 89.0
        x = wx0 + int(u * (wx1 - wx0))
        amp = 58 * (0.4 + 0.6*abs(math.sin(t*7 + u*12))) * math.sin(u * math.pi)
        y = (wy0 + wy1)//2 + int(amp * math.sin(u*48 + t*18))
        wpts.append((x, y))
    d.line(wpts, fill=(75, 255, 145), width=4)

    # Distance counter dropping from 200m -> 42m
    dist_val = int(200 - 158 * ease_out((p - 0.15) * 2.2))
    d.rounded_rectangle([1120, 555, 1785, 715], radius=16, fill=(18, 34, 24), outline=(255, 210, 75), width=3)
    rtl(d, (1452, 600), "فاصله تقریبی فرستنده:", F_BODY, (220, 235, 225), anchor="mm")
    rtl(d, (1452, 665), f"کمتر از ۵۰ متر  (~{dist_val} متر)", F_TITLE, (255, 220, 75), anchor="mm", sw=2)

    if p > 0.50:
        d.rounded_rectangle([1120, 755, 1785, 900], radius=16, fill=(95, 22, 22), outline=(255, 95, 85), width=3)
        rtl(d, (1452, 828), "منبع سیگنال: پشت انباری — کنار تراکتور شکسته", F_BODY, (255, 240, 235), anchor="mm")
    return im

# =========================================================================
# MOTION 4 (EP9): Deception Route vs Real Dry Riverbed Route (5.6s)
# =========================================================================
def m4_ep9_routes(t, p):
    im = Image.new("RGB", (W, H), (10, 15, 22))
    d = ImageDraw.Draw(im)
    draw_grid_bg(d, accent=(245, 195, 65))

    d.rounded_rectangle([80, 62, 1840, 156], radius=16, fill=(16, 24, 34), outline=(245, 195, 65), width=3)
    rtl(d, (960, 109), "نقشه فریب سرهنگ در برابر مسیر واقعی فرار", F_TITLE, (255, 215, 80), anchor="mm", sw=2)

    # Map canvas
    d.rounded_rectangle([80, 190, 1840, 880], radius=20, fill=(18, 25, 34), outline=(65, 90, 115), width=3)

    # Top highway ("جاده اصلی شمال")
    d.line([(130, 275), (1790, 275)], fill=(120, 135, 150), width=14)
    for x in range(160, 1760, 70):
        d.line([(x, 275), (x+35, 275)], fill=(235, 235, 220), width=3)
    rtl(d, (960, 232), "جاده اصلی شمال (مسیر نجات)", F_SUB, (130, 240, 255), anchor="mm", sw=2)

    # Station at bottom center
    sx, sy = 960, 745
    d.rounded_rectangle([sx-95, sy-34, sx+95, sy+34], radius=12, fill=(245, 195, 65), outline=(255, 255, 255), width=3)
    rtl(d, (sx, sy), "ایستگاه کشاورزی", F_BODY, (15, 20, 28), anchor="mm")

    # Route 1 (FAKE - Eastward Red Dashed Arrow -> Colonel Ambush!)
    east_pts = [(sx+95, sy), (1240, 725), (1460, 650), (1620, 520)]
    ep = ease_out(p * 2.4)
    if ep > 0:
        for i in range(len(east_pts)-1):
            seg_p = max(0.0, min(1.0, ep * (len(east_pts)-1) - i))
            if seg_p > 0:
                x0, y0 = east_pts[i]
                x1 = int(x0 + (east_pts[i+1][0] - x0) * seg_p)
                y1 = int(y0 + (east_pts[i+1][1] - y0) * seg_p)
                d.line([(x0, y0), (x1, y1)], fill=(235, 65, 60), width=10)
        if ep > 0.85:
            ex, ey = east_pts[-1]
            d.ellipse([ex-28, ey-28, ex+28, ey+28], fill=(220, 40, 40), outline=(255, 210, 180), width=4)
            rtl(d, (1540, 455), "کمین سرهنگ (پیچ کانال شرق)", F_BODY, (255, 110, 100), anchor="mm", sw=2)
            rtl(d, (1430, 770), "مسیر فریب (بی‌سیم رحیمی)", F_BODY, (245, 115, 105), anchor="mm")

    # Route 2 (REAL - Northwest Dry Riverbed Cyan/Gold Arrow -> Northern Highway!)
    nw_pts = [(sx-95, sy), (740, 690), (590, 565), (470, 430), (380, 290)]
    rp = ease_out((p - 0.36) * 2.2)
    if rp > 0:
        for i in range(len(nw_pts)-1):
            seg_p = max(0.0, min(1.0, rp * (len(nw_pts)-1) - i))
            if seg_p > 0:
                x0, y0 = nw_pts[i]
                x1 = int(x0 + (nw_pts[i+1][0] - x0) * seg_p)
                y1 = int(y0 + (nw_pts[i+1][1] - y0) * seg_p)
                d.line([(x0, y0), (x1, y1)], fill=(65, 235, 215), width=12)
        if rp > 0.75:
            rtl(d, (460, 620), "مسیر واقعی فرار: رودخونه‌ی خشک شمال‌غرب", F_SUB, (105, 250, 235), anchor="mm", sw=2)

    # Bottom legend bar
    d.rounded_rectangle([80, 910, 1840, 1015], radius=14, fill=(16, 26, 36), outline=(75, 225, 210), width=3)
    rtl(d, (1790, 962), "سعید با وانت دوم، خانواده‌ها، دکتر و محفظه را از رودخونه‌ی خشک شمال‌غرب به جاده شمال می‌رساند.", F_BODY, (235, 248, 250), anchor="rm")
    return im

# =========================================================================
# MOTION 5 (EP9): 3:55 AM Visibility Jump + 6 Armed Trucks Split (5.83s)
# =========================================================================
def m5_ep9_six_trucks(t, p):
    im = Image.new("RGB", (W, H), (8, 12, 20))
    d = ImageDraw.Draw(im)
    draw_grid_bg(d, accent=(255, 85, 75))

    # Top bar: Clock & Visibility Jump
    d.rounded_rectangle([80, 62, 1840, 162], radius=16, fill=(14, 22, 34), outline=(180, 210, 245), width=3)
    vis = int(20 + 1980 * ease_out(p * 2.8))
    vis_txt = f"{vis} متر" if vis < 1000 else f"{vis/1000.0:.1f} کیلومتر"
    rtl(d, (960, 112), f"ساعت ۰۳:۵۵ صبح — توقف برف و ماه کامل  |  میدان دید: {vis_txt}", F_TITLE, (220, 238, 255), anchor="mm", sw=2)

    # Tactical battlefield radar plain
    d.rounded_rectangle([80, 192, 1840, 880], radius=20, fill=(12, 18, 28), outline=(70, 95, 125), width=3)

    # Station at top-center
    sx, sy = 960, 360
    # Expanding visibility circle
    vr = int(50 + 230 * ease_out(p * 2.5))
    d.ellipse([sx-vr, sy-vr, sx+vr, sy+vr], outline=(140, 185, 230), width=3)
    d.rounded_rectangle([sx-110, sy-34, sx+110, sy+34], radius=12, fill=(245, 195, 65), outline=(255, 255, 255), width=3)
    rtl(d, (sx, sy), "ایستگاه کشاورزی", F_BODY, (15, 20, 28), anchor="mm")

    # East Road label
    d.line([(1250, 480), (1780, 480)], fill=(95, 105, 115), width=8)
    rtl(d, (1630, 435), "جاده خاکی شرق", F_BODY, (190, 205, 220), anchor="mm")

    # 6 Red Armed Trucks splitting 3 East + 3 Straight North toward station!
    sp = ease_io((p - 0.12) * 1.25)
    # 3 trucks going East to block road
    for i in range(3):
        u = max(0.0, min(1.0, sp - i * 0.08))
        tx = int(960 + 480 * u + i * 75 * u)
        ty = int(820 - 340 * u)
        d.line([(960, 820), (tx, ty)], fill=(180, 55, 55), width=4)
        d.rounded_rectangle([tx-22, ty-14, tx+22, ty+14], radius=6, fill=(235, 55, 55), outline=(255, 210, 200), width=3)
    if sp > 0.55:
        rtl(d, (1540, 625), "۳ ماشین: بستن جاده شرق", F_SUB, (255, 125, 115), anchor="mm", sw=2)

    # 3 trucks creeping straight NORTH toward station (headlights OFF!)
    for i in range(3):
        u = max(0.0, min(1.0, sp - i * 0.08))
        tx = int(960 + (i - 1) * 95 * u)
        ty = int(820 - 385 * u)
        d.line([(960, 820), (tx, ty)], fill=(255, 70, 60), width=5)
        d.rounded_rectangle([tx-24, ty-16, tx+24, ty+16], radius=6, fill=(255, 45, 45), outline=(255, 240, 120), width=3)
    if sp > 0.55:
        pulse = (t * 3.0) % 1.0
        pr = int(45 + pulse * 85)
        d.ellipse([sx-pr, sy-pr, sx+pr, sy+pr], outline=(255, 65, 60), width=4)
        rtl(d, (460, 580), "۳ ماشین با چراغ خاموش:\nحمله مستقیم به خود ایستگاه!", F_SUB, (255, 95, 85), anchor="mm", sw=2)

    # Bottom climax alert banner
    d.rounded_rectangle([80, 908, 1840, 1018], radius=16, fill=(135, 20, 20), outline=(255, 205, 70), width=4)
    rtl(d, (1790, 963), "سرهنگ به رحیمی اعتماد نکرد — ۶ ماشین مسلح از دو جهت وارد عمل شدند!", F_SUB, (255, 248, 240), anchor="rm", sw=2)
    return im

MOTIONS = [
    ("EP8-Motion-01-Virus-Resistance.mp4", 6.00, m1_ep8_virus),
    ("EP8-Motion-02-Colonel-Map-Alert.mp4", 6.00, m2_ep8_map_alert),
    ("EP9-Motion-01-Signal-Radar.mp4",     5.80, m3_ep9_radar),
    ("EP9-Motion-02-Deception-Routes.mp4", 5.60, m4_ep9_routes),
    ("EP9-Motion-03-Six-Trucks-Split.mp4", 5.83, m5_ep9_six_trucks),
]

all_snaps = []
for fname, dur, fn in MOTIONS:
    snaps = render_video(os.path.join(OUT_DIR, fname), dur, fn)
    all_snaps.append((fname, snaps))

# Build a 5x4 QA preview contact sheet showing 4 frames of each of the 5 motions
TW, TH, PAD = 420, 236, 10
canvas = Image.new("RGB", (4*TW + 5*PAD, 5*TH + 6*PAD), (14, 16, 20))
draw = ImageDraw.Draw(canvas)
for r, (fname, snaps) in enumerate(all_snaps):
    for c, im in enumerate(snaps[:4]):
        x = PAD + c*(TW + PAD)
        y = PAD + r*(TH + PAD)
        canvas.paste(im.resize((TW, TH), Image.LANCZOS), (x, y))
        draw.rectangle([x+4, y+4, x+240, y+30], fill=(0,0,0))
        draw.text((x+10, y+8), f"{fname[:13]} F{c+1}", fill=(255,220,70))
qa_p = f"{WORK_DIR}/motions_qa_sheet.jpg"
canvas.save(qa_p, quality=88)
print(f"ALL 5 MOTIONS RENDERED! Saved QA Sheet: {qa_p}")
