import os, shutil, json, base64, urllib.request, urllib.error
from PIL import Image, ImageDraw, ImageFont

TOOL_DIR = "/working_dir/c_b8b945f2cf97c0b5/user_uploaded_files/ttl=63d/tool_generated"
OUT_DIR = "/working_dir/c_b8b945f2cf97c0b5/artifacts/file_generation/ttl=63d/output"
IMG_DIR = "/working_dir/c_b8b945f2cf97c0b5/ep8_work/images"
os.makedirs(IMG_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)

SHOTS = [
    # 01-08
    ("01", "watermarked_img_15981492713955099768.jpg"),
    ("02", "watermarked_img_13564748474621368217.jpg"),
    ("03", "watermarked_img_2578485081480887586.jpg"),
    ("04", "watermarked_img_10709515001199507612.jpg"),
    ("05", "watermarked_img_11015649778457803255.jpg"),
    ("06", "watermarked_img_6622818925514090331.jpg"),
    ("07", "watermarked_img_11415534336495498604.jpg"),
    ("08", "watermarked_img_10768468279073837563.jpg"),
    # 09-15
    ("09", "watermarked_img_14978683760070613712.jpg"),
    ("10", "watermarked_img_13876312892157827517.jpg"),
    ("11", "watermarked_img_14721853740161137899.jpg"),
    ("12", "watermarked_img_7976493272089728791.jpg"),
    ("13", "watermarked_img_3404506301150859719.jpg"),
    ("14", "watermarked_img_15642701497803243408.jpg"),
    ("15", "watermarked_img_12165657742402188743.jpg"),
    # 16-22 (21 polished!)
    ("16", "watermarked_img_6601823034497844724.jpg"),
    ("17", "watermarked_img_4248404841628244455.jpg"),
    ("18", "watermarked_img_17732905394256866240.jpg"),
    ("19", "watermarked_img_3184116496444995493.jpg"),
    ("20", "watermarked_img_4025017274233523789.jpg"),
    ("21", "watermarked_img_9390071205662016083.jpg"),
    ("22", "watermarked_img_657789179420661857.jpg"),
    # 23-30 (28 polished!)
    ("23", "watermarked_img_694956393696190011.jpg"),
    ("24", "watermarked_img_7635563825651284822.jpg"),
    ("25", "watermarked_img_4316253816611297951.jpg"),
    ("26", "watermarked_img_12620096466660133309.jpg"),
    ("27", "watermarked_img_13708436339525828304.jpg"),
    ("28", "watermarked_img_4486078832725064153.jpg"),
    ("29", "watermarked_img_10570003998878716730.jpg"),
    ("30", "watermarked_img_7455190270724222221.jpg"),
    # 31-38
    ("31", "watermarked_img_1422169592104531891.jpg"),
    ("32", "watermarked_img_11277352365028231971.jpg"),
    ("33", "watermarked_img_17143781461933888647.jpg"),
    ("34", "watermarked_img_4353405384129775491.jpg"),
    ("35", "watermarked_img_18419584486061693829.jpg"),
    ("36", "watermarked_img_12207506700729614116.jpg"),
    ("37", "watermarked_img_14704507681875751145.jpg"),
    ("38", "watermarked_img_3763107621575439474.jpg"),
    # 39-45 (42 polished!)
    ("39", "watermarked_img_5344184618881769120.jpg"),
    ("40", "watermarked_img_6005479842565213125.jpg"),
    ("41", "watermarked_img_3228494301225412623.jpg"),
    ("42", "watermarked_img_9971437998285748768.jpg"),
    ("43", "watermarked_img_3595884628125457100.jpg"),
    ("44", "watermarked_img_9690027543699756043.jpg"),
    ("45", "watermarked_img_1800079921977562818.jpg"),
    # 46-53 (51 polished!)
    ("46", "watermarked_img_6339516072273054354.jpg"),
    ("47", "watermarked_img_13787810267297638078.jpg"),
    ("48", "watermarked_img_17380924691325229968.jpg"),
    ("49", "watermarked_img_16204666806753156838.jpg"),
    ("50", "watermarked_img_13133712603033651897.jpg"),
    ("51", "watermarked_img_17013525105460603559.jpg"),
    ("52", "watermarked_img_3056734435527060109.jpg"),
    ("53", "watermarked_img_6270706087555183186.jpg"),
    # 54-65
    ("54", "watermarked_img_8071496774719489784.jpg"),
    ("55", "watermarked_img_10758124887454921341.jpg"),
    ("56", "watermarked_img_9335748131409916612.jpg"),
    ("57", "watermarked_img_7340460922807690975.jpg"),
    ("58", "watermarked_img_3918532182598125145.jpg"),
    ("59", "watermarked_img_2029665534803909414.jpg"),
    ("60", "watermarked_img_5467579088674171168.jpg"),
    ("61", "watermarked_img_2006020725267142253.jpg"),
    ("62", "watermarked_img_3238444051237259113.jpg"),
    ("63", "watermarked_img_4518081238913206335.jpg"),
    ("64", "watermarked_img_11427361920312670591.jpg"),
    ("65", "watermarked_img_14791683818867595405.jpg"),
]

for num, fn in SHOTS:
    src = os.path.join(TOOL_DIR, fn)
    dst = os.path.join(IMG_DIR, f"{num}.jpg")
    assert os.path.exists(src), f"Missing {src}"
    shutil.copy2(src, dst)
print(f"Copied all {len(SHOTS)} EP8 images to {IMG_DIR}")

# Build 3 numbered contact sheets (4 columns)
def make_sheet(items, out_path, title):
    cols = 4
    rows = (len(items) + cols - 1) // cols
    tw, th = 480, 270
    pad = 14
    hdr = 54
    W = cols * tw + (cols + 1) * pad
    H = hdr + rows * th + (rows + 1) * pad
    canvas = Image.new("RGB", (W, H), (18, 22, 28))
    draw = ImageDraw.Draw(canvas)
    try:
        font_hdr = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
        font_num = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
    except Exception:
        font_hdr = ImageFont.load_default()
        font_num = ImageFont.load_default()
    draw.text((pad, 12), title, fill=(245, 210, 90), font=font_hdr)
    for idx, (num, _) in enumerate(items):
        r, c = divmod(idx, cols)
        x = pad + c * (tw + pad)
        y = hdr + pad + r * (th + pad)
        im = Image.open(os.path.join(IMG_DIR, f"{num}.jpg")).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        canvas.paste(im, (x, y))
        draw.rectangle([x + 6, y + 6, x + 64, y + 40], fill=(15, 18, 24), outline=(245, 210, 90), width=2)
        draw.text((x + 14, y + 9), f"#{num}", fill=(255, 230, 100), font=font_num)
    canvas.save(out_path, "JPEG", quality=88)
    print(f"Saved {out_path} ({os.path.getsize(out_path)//1024} KB)")

sheets = [
    (SHOTS[0:22],  os.path.join(OUT_DIR, "EP8-Sheet-1-of-3.jpg"), "EP8 Contact Sheet 1/3 (#01 - #22)"),
    (SHOTS[22:44], os.path.join(OUT_DIR, "EP8-Sheet-2-of-3.jpg"), "EP8 Contact Sheet 2/3 (#23 - #44)"),
    (SHOTS[44:65], os.path.join(OUT_DIR, "EP8-Sheet-3-of-3.jpg"), "EP8 Contact Sheet 3/3 (#45 - #65)"),
]
for items, path, title in sheets:
    make_sheet(items, path, title)

# Push sheets + v2 audio script/ASR to dedicated repo Hamidrtech/My-video-s2-ep8
TOKEN = open(os.path.expanduser("~/.gh_token")).read().strip()
HEADERS = {
    "Authorization": f"token {TOKEN}",
    "Accept": "application/vnd.github+json",
    "User-Agent": "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)",
}
def api(url, method="GET", payload=None):
    h = dict(HEADERS)
    data = None
    if payload is not None:
        h["Content-Type"] = "application/json"
        data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    with urllib.request.urlopen(req, timeout=120) as r:
        body = r.read().decode()
        return json.loads(body) if body else {}

def put_file(path, raw_bytes, msg):
    url = f"https://api.github.com/repos/Hamidrtech/My-video-s2-ep8/contents/{path}"
    sha = None
    try:
        sha = api(url).get("sha")
    except urllib.error.HTTPError:
        pass
    body = {"message": msg, "content": base64.b64encode(raw_bytes).decode("ascii")}
    if sha:
        body["sha"] = sha
    api(url, method="PUT", payload=body)
    print(f"  Pushed {path} ({len(raw_bytes)//1024} KB)")

for _, spath, _ in sheets:
    put_file(f"sheets/{os.path.basename(spath)}", open(spath, "rb").read(), f"Add {os.path.basename(spath)}")
put_file("ep8/asr_ep8_v2.json", open("/working_dir/c_b8b945f2cf97c0b5/ep8_work/asr_ep8_v2.json", "rb").read(), "Add EP8 v2 Whisper ASR timestamps")
put_file("ep8/build_audio_ep8_v2.py", open("/working_dir/c_b8b945f2cf97c0b5/ep8_work/build_audio_ep8_v2.py", "rb").read(), "Add EP8 v2 audio mix script")
put_file("ep8/build_sheets_ep8.py", open("/working_dir/c_b8b945f2cf97c0b5/ep8_work/build_sheets_ep8.py", "rb").read(), "Add EP8 sheets builder script")
print("ALL 3 SHEETS BUILT AND PUSHED TO Hamidrtech/My-video-s2-ep8!")
