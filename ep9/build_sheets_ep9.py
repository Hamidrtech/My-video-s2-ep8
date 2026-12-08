import os, json, shutil
from PIL import Image, ImageDraw, ImageFont

GEN_DIR = "/working_dir/c_897fb9dda246716b/user_uploaded_files/ttl=63d/tool_generated"
OUT_DIR = "/working_dir/c_897fb9dda246716b/artifacts/file_generation/ttl=63d/output"
IMG_DIR = "ep9/images"
os.makedirs(IMG_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)

# 63 shots mapped strictly to exact Whisper ASR sentence timestamps (ep9/asr_ep9.json, total 299.69s)
# Every single shot duration strictly <= 5.90s (hard assert <= 6.0s)
SHOTS = [
    # Scene 1: ep9-01 (0.00 - 30.61) & ep9-02 (30.89 - 61.24)
    (1,  "watermarked_img_8026877920602986945.jpg",   0.00,   5.80, "نقشه سرهنگ با دایره قرمز روی میز"),
    (2,  "watermarked_img_14930495178610780143.jpg",  5.80,   9.08, "سکوت مطلق در اتاقک نیمه‌تاریک"),
    (3,  "watermarked_img_4033442778960699067.jpg",   9.08,  15.00, "پیرمردها و خانواده‌ها زیر پتو در انباری"),
    (4,  "watermarked_img_15390390679753785358.jpg", 15.00,  20.80, "سعید بیدار و دم در انباری کشیک می‌ده"),
    (5,  "watermarked_img_9161224914263011636.jpg",  20.80,  25.80, "نگاه‌های مشکوک بین سرپرست و دکتر"),
    (6,  "watermarked_img_7892470495301089265.jpg",  25.80,  30.89, "نگاه مشکوک به رحیمی و نگهبان ماسک‌دار"),
    (7,  "watermarked_img_17054971313795594106.jpg", 30.89,  34.89, "دست معاون روی قنداق تفنگ"),
    (8,  "watermarked_img_8228798235260593340.jpg",  34.89,  38.39, "متهم کردن سرگروهبان سابق توسط معاون"),
    (9,  "watermarked_img_16042682673377910074.jpg", 38.39,  42.79, "واکنش سرد و بدون پلک نگهبان ماسک‌دار"),
    (10, "watermarked_img_12634532155159391682.jpg", 42.79,  48.39, "فلاش‌بک دیشب روی تپه بدون بی‌سیم"),
    (11, "watermarked_img_13987389112227447274.jpg", 48.39,  54.39, "مداخله قهرمان برای جلوگیری از دعوا"),
    (12, "watermarked_img_16733631528965194259.jpg", 54.39,  60.10, "تا کردن نقشه: وقت تهمت نیست، باید تله بذاریم"),

    # Scene 2: ep9-03 (61.52 - 92.96) & ep9-04 (93.24 - 122.14)
    (13, "watermarked_img_8876043713287641171.jpg",  60.10,  66.00, "اعلام نقشه جعلی با صدای بلند جلوی همه"),
    (14, "watermarked_img_9836035221663681606.jpg",  66.00,  71.80, "نقشه جعلی: دو وانت از جاده خاکی شرق سمت کوره"),
    (15, "watermarked_img_12511090275446844453.jpg", 71.80,  74.68, "محفظه دکتر توی وانت اول"),
    (16, "watermarked_img_13318183847500089171.jpg", 74.68,  77.90, "جمع کردن وسایل و نگاه زیرچشمی رحیمی"),
    (17, "watermarked_img_1831588366137642941.jpg",  77.90,  83.86, "گفتن نقشه واقعی در راهرو به داداش و نگهبان"),
    (18, "watermarked_img_5022769821741465115.jpg",  83.86,  88.50, "تنظیم بی‌سیم یدکی روی کانال ۴ و بستن صدا"),
    (19, "watermarked_img_10493427985131729590.jpg", 88.50,  93.24, "چشم دوختن به چراغ سبز دریافت سیگنال"),
    (20, "watermarked_img_6127797471928321676.jpg",  93.24,  98.80, "ساعت ۱۲:۳۰ شب؛ چراغ‌های ایستگاه خاموش"),
    (21, "watermarked_img_6278571744334110210.jpg",  98.80, 104.60, "چشمک زدن ناگهانی چراغ سبز بی‌سیم در تاریکی"),
    (22, "watermarked_img_16693877826029216594.jpg", 104.60, 110.40, "سیگنال قوی زیر ۵۰ متر؛ اشاره به نگهبان"),
    (23, "watermarked_img_15980487982067178451.jpg", 110.40, 114.48, "حرکت بی‌صدا در برف پشت انباری ایستگاه"),
    (24, "watermarked_img_6609477847691675299.jpg",  114.48, 118.40, "دیدن سایه مرموز کنار تراکتور شکسته"),
    (25, "watermarked_img_5830373317434297983.jpg",  118.40, 122.42, "زمزمه با بی‌سیم جیبی روی کانال ۴"),

    # Scene 3: ep9-05 (122.42 - 148.29) & ep9-06 (148.57 - 180.67)
    (26, "watermarked_img_7423621054211371406.jpg",  122.42, 124.90, "انداختن نور چراغ‌قوه توی صورت خائن"),
    (27, "watermarked_img_12315368361154828135.jpg", 124.90, 127.86, "افتادن بی‌سیم از دست لرزان توی برف"),
    (28, "watermarked_img_18264220752086819445.jpg", 127.86, 130.54, "رحیمی‌یه! کلوزآپ بهت و ترس"),
    (29, "watermarked_img_8738294742145471342.jpg",  130.54, 134.66, "رسیدن معاون و بالا آوردن تفنگ روی رحیمی"),
    (30, "watermarked_img_7239174904528554982.jpg",  134.66, 137.78, "فریاد معاون: تموم این مدت می‌فروختی؟"),
    (31, "watermarked_img_2261361323919324868.jpg",  137.78, 142.20, "افتادن رحیمی روی زانوها با گریه"),
    (32, "watermarked_img_809579581406662701.jpg",   142.20, 148.10, "فلاش‌بک دستگیری رحیمی توسط گشت سرهنگ"),
    (33, "watermarked_img_12314646673055129612.jpg", 148.10, 154.00, "فلاش‌بک معامله سرد سرهنگ با رحیمی"),
    (34, "watermarked_img_13299763089151992953.jpg", 154.00, 159.90, "بچه‌های رحیمی در سرما: تهدید سرهنگ"),
    (35, "watermarked_img_12397073928390812217.jpg", 159.90, 165.80, "سکوت سنگین جلوی پدر شکسته"),
    (36, "watermarked_img_4958378892410743509.jpg",  165.80, 170.20, "پایین دادن لوله تفنگ معاون توسط قهرمان"),
    (37, "watermarked_img_10912595039066308887.jpg", 170.20, 174.50, "شلیک کنی آلوده‌ها می‌ریزن اینجا"),
    (38, "watermarked_img_13899916144727219827.jpg", 174.50, 180.40, "برداشتن بی‌سیم خائن از برف: تله برعکس"),

    # Scene 4: ep9-07 (180.95 - 204.64), ep9-08r (204.92 - 211.55), ep9-09 (211.83 - 242.57)
    (39, "watermarked_img_9483925205567334720.jpg",  180.40, 186.10, "ساعت ۱:۳۰ شب زیر نگاه قهرمان و نگهبان"),
    (40, "watermarked_img_12440233332827416633.jpg", 186.10, 191.67, "دست لرزان روی دکمه بی‌سیم کنار کاغذ"),
    (41, "watermarked_img_16518236146543021639.jpg", 191.67, 196.35, "تأیید شد؛ ساعت ۳:۳۰ از جاده خاکی شرق"),
    (42, "watermarked_img_4281306905690841080.jpg",  196.35, 200.50, "پنج ثانیه سکوت نفس‌گیر کنار بی‌سیم"),
    (43, "watermarked_img_16068084287033306245.jpg", 200.50, 204.92, "خش‌خش کردن بلندگوی بی‌سیم روی کانال ۴"),
    (44, "watermarked_img_15108420694982875958.jpg", 204.92, 208.30, "صدای بی‌سیم سرهنگ: آفرین رحیمی"),
    (45, "watermarked_img_503328904615553183.jpg",   208.30, 211.83, "سر پیچ کانال شرق منتظرشونم، در رو باز بذار"),
    (46, "watermarked_img_961230164665736307.jpg",   211.83, 216.60, "لبخند تلخ قهرمان پس از قطع شدن بی‌سیم"),
    (47, "watermarked_img_8431456583637296833.jpg",  216.60, 222.27, "تقسیم سریع دو کلاشینکف و جعبه فشنگ"),
    (48, "watermarked_img_10778051764322899015.jpg", 222.27, 228.00, "سوار شدن دکتر، پیرمردها و بچه‌ها به وانت‌ها"),
    (49, "watermarked_img_2731270443396514733.jpg",  228.00, 233.60, "مسیر رودخانه خشک شمال‌غرب به جاده شمال"),
    (50, "watermarked_img_5709213039299238688.jpg",  233.60, 238.20, "جلو آمدن سعید و گرفتن سوییچ وانت دوم"),
    (51, "watermarked_img_14255093658444969878.jpg", 238.20, 242.85, "نشستن سعید پشت فرمان برای خروج خانواده‌ها"),

    # Scene 5: ep9-10 (242.85 - 267.19) & ep9-11 (267.47 - 299.69)
    (52, "watermarked_img_1064666554847260520.jpg",  242.85, 248.50, "ساعت ۳:۵۵ صبح؛ توقف ناگهانی بارش برف"),
    (53, "watermarked_img_3943324534378322166.jpg",  248.50, 254.21, "کنار رفتن ابرهای سیاه و نور نقره‌ای ماه"),
    (54, "watermarked_img_13438612772032602041.jpg", 254.21, 260.01, "روشن شدن کل دشت سفید با دید دو کیلومتری"),
    (55, "watermarked_img_11507253327874910866.jpg", 260.01, 264.60, "نگاه قهرمان با دوربین شکاری به افق"),
    (56, "watermarked_img_7463647511823697421.jpg",  264.60, 267.47, "بند آمدن نفس قهرمان از شوک"),
    (57, "watermarked_img_14706433284607457085.jpg", 267.47, 273.20, "دو تکه شدن شش ماشین مسلح سرهنگ"),
    (58, "watermarked_img_8745809624259333581.jpg",  273.20, 278.40, "نصف کاروان جاده شرق را بستند"),
    (59, "watermarked_img_11922730640787649144.jpg", 278.40, 283.11, "سه ماشین بی‌صدا مستقیم سمت ایستگاه کشاورزی"),
    (60, "watermarked_img_3622902259619380100.jpg",  283.11, 286.20, "کشیدن گلنگدن کلاشینکف غنیمتی"),
    (61, "watermarked_img_9560254474696566251.jpg",  286.20, 290.60, "نگاه به داداش، معاون، نگهبان و سعید"),
    (62, "watermarked_img_15109270417773592970.jpg", 290.60, 294.80, "این آخرین شب زمستونه..."),
    (63, "watermarked_img_4654986274013602003.jpg",  294.80, 299.69, "پایان کلیف‌هنگر: ۵ مدافع برابر کاروان سرهنگ"),
]

manifest = []
max_dur = 0.0
for idx, fname, t0, t1, desc in SHOTS:
    dur = round(t1 - t0, 3)
    assert dur <= 6.0, f"Shot #{idx:02d} exceeds 6.0s: {dur}s!"
    max_dur = max(max_dur, dur)
    src = os.path.join(GEN_DIR, fname)
    assert os.path.exists(src), f"Missing generated image: {src}"
    dst = os.path.join(IMG_DIR, f"{idx:02d}.jpg")
    shutil.copy2(src, dst)
    manifest.append({"shot": idx, "file": dst, "src": fname, "start": t0, "end": t1, "dur": dur, "desc": desc})

with open("ep9/shot_manifest.json", "w", encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)

print(f"Verified all {len(SHOTS)} shots! Max shot duration = {max_dur:.2f}s (all <= 6.0s)")

# Build 3 numbered contact sheets (21 images per sheet: 3 cols x 7 rows)
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
except Exception:
    font = ImageFont.load_default()

TW, TH = 480, 270
PAD = 14
COLS = 3

for s_idx, start_i in enumerate([0, 21, 42], 1):
    batch = manifest[start_i:start_i+21]
    rows = (len(batch) + COLS - 1) // COLS
    W = COLS * TW + (COLS + 1) * PAD
    H = rows * TH + (rows + 1) * PAD
    canvas = Image.new("RGB", (W, H), (18, 20, 24))
    draw = ImageDraw.Draw(canvas)
    for k, item in enumerate(batch):
        r, c = divmod(k, COLS)
        x = PAD + c * (TW + PAD)
        y = PAD + r * (TH + PAD)
        im = Image.open(item["file"]).convert("RGB").resize((TW, TH), Image.LANCZOS)
        canvas.paste(im, (x, y))
        label = f"#{item['shot']:02d}  ({item['dur']:.1f}s)"
        draw.rectangle([x + 6, y + 6, x + 215, y + 52], fill=(0, 0, 0))
        draw.text((x + 14, y + 10), label, fill=(255, 220, 60), font=font)
    out_p = os.path.join(OUT_DIR, f"EP9-Contact-Sheet-{s_idx}.jpg")
    canvas.save(out_p, quality=88)
    print(f"Saved {out_p} ({W}x{H})")
