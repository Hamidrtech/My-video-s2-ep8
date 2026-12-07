import os, json, time, base64, urllib.request, urllib.error, subprocess

TOKEN = open(os.path.expanduser("~/.gh_token")).read().strip()
REPO = "Hamidrtech/My-video7-s2"
HEADERS = {
    "Authorization": f"token {TOKEN}",
    "Accept": "application/vnd.github+json",
    "User-Agent": "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)",
}

CHUNKS = {
    "ep8v2-02": (
        "سَرهَنگ تویِ بی‌سیم، اِسمِش رو صِدا زَد: «سَرگُروهبانِ چادُرِ چِهِل‌ودو».\n"
        "می‌رِسید به اُتاقَکِ سَردِ ایستگاهِ کِشاوَرزی. رَحیمی و دو تا بَچّه‌ش کِنارِ بُخاریِ نَفتی جَمع شُدَن.\n"
        "سَرپَرَست با اِضطِراب میاد جِلو و می‌پُرسه چی شُد، وَلی تو مُستَقیم می‌ری سَمتِ دُکتُر که گوشه‌یِ اُتاق نِشَسته و دَستِش مِثلِ هَمیشه رویِ کیفِ بَرِزِنتیِ کُهنه‌ش قُفل شُده.\n"
        "آروم می‌گی: «سَرهَنگ سی نَفَرِ مُسَلَّح رو تویِ این یَخبَندون بَرایِ باغِ اَنار نَیاوُرد، دُکتُر. گُفت یه هَفته دیگه بَرایِ چیزی که تویِ اون کیفه بَرمی‌گَرده.»\n"
    ),
    "ep8v2-06": (
        "سَرپَرَست می‌گه بایَد هَمین اِمروز راه بِیُفتیم سَمتِ شُمال.\n"
        "وَلی داداشِت اِشاره می‌کُنه به بیرونِ پَنجِره؛ بَرف تا زانو اومَده و بِنزینِ وانِت‌ها حَتّی تا نِصفِ راه هَم نِمی‌رِسه.\n"
        "اَز اون طَرَف، بَرایِ دِفاع دَر بَرابَرِ بَرگَشتَنِ سَرهَنگ، کُلِّ گُروه فَقَط چاهار تا تُفَنگِ شِکاری داره و کَم‌تَر اَز بیست تا فِشَنگ.\n"
        "نِگاهِت می‌اُفته به نَقشه‌یِ رویِ میز و آروم می‌گی: «سَرهَنگ دیشَب دو تا وانِتِش رو وَسَطِ شیبِ باغ جا گُذاشت. تویِ اون دو تا ماشین هَم کِلاشینکُف هَست، هَم جَعبه‌یِ فِشَنگ، هَم بِنزین و نَقشه.»\n"
    ),
    "ep8v2-07": (
        "مُعاوِن اَبروهاش رو می‌ندازه تو هَم: «دورِ اون وانِت‌ها پُر اَز آلوده‌ست، مُهَندِس!»\n"
        "لَبخَندِ تَلخی می‌زَنی و می‌گی: «آره، وَلی اَلآن ظُهرِ یَخبَندونه. تویِ این سَرما بَدَنِ آلوده‌ها کِرِخت می‌شه… اَگه بی‌صِدا بِریم، تَنها شانسِمون هَمینه.»\n"
        "ساعَتِ دوِ بَعداَزظُهر. تو، مُعاوِن و نِگَهبانِ ماسک‌دار با مَلافه‌هایِ سِفید، رویِ بَرف خودِتون رو می‌رِسونید بالایِ شیبِ یَخی.\n"
        "پایینِ شیب، دو تا وانِتِ سَرهَنگ کَج تویِ بَرف موندَن و حُدودِ سی چِهِل تا آلوده با ناله‌هایِ خَفه و بَدَن‌هایِ یَخ‌زَده، بی‌هَدَف دورِ بَدَنه‌یِ ماشین‌ها می‌چَرخَن.\n"
    ),
}

def api(url, method="GET", payload=None):
    h = dict(HEADERS)
    data = None
    if payload is not None:
        h["Content-Type"] = "application/json"
        data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read().decode()
        return json.loads(body) if body else {}

for cid, txt in CHUNKS.items():
    with open(f"tts_chunks/{cid}.txt", "w", encoding="utf-8") as f:
        f.write(txt)
    path = f"production/s2-ep1/gemini/chunks/{cid}.txt"
    url = f"https://api.github.com/repos/{REPO}/contents/{path}"
    sha = None
    try:
        sha = api(url).get("sha")
    except urllib.error.HTTPError:
        pass
    body = {
        "message": f"Add/update EP8 v2 fix TTS chunk {cid}",
        "content": base64.b64encode(txt.encode("utf-8")).decode("ascii"),
    }
    if sha:
        body["sha"] = sha
    api(url, method="PUT", payload=body)
    print(f"Uploaded {cid}.txt", flush=True)

chunks_arg = " ".join(CHUNKS.keys())
t_start = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 5))
api(
    f"https://api.github.com/repos/{REPO}/actions/workflows/s2-tts.yml/dispatches",
    method="POST",
    payload={"ref": "main", "inputs": {"chunks": chunks_arg, "mode": "sample"}}
)
print(f"Dispatched s2-tts.yml for {len(CHUNKS)} fix chunks: {chunks_arg}", flush=True)

run_id = None
for _ in range(30):
    time.sleep(5)
    runs = api(f"https://api.github.com/repos/{REPO}/actions/workflows/s2-tts.yml/runs?per_page=5")["workflow_runs"]
    for r in runs:
        if r["created_at"] >= t_start:
            run_id = r["id"]
            break
    if run_id:
        break
print(f"Tracking workflow run {run_id}...", flush=True)

while True:
    r = api(f"https://api.github.com/repos/{REPO}/actions/runs/{run_id}")
    st, conc = r["status"], r["conclusion"]
    print(f"  status={st}, conclusion={conc}", flush=True)
    if st == "completed":
        if conc != "success":
            raise RuntimeError(f"Workflow failed: {conc}")
        break
    time.sleep(10)

rel = api(f"https://api.github.com/repos/{REPO}/releases/tags/s2-ep1-voice-sample")
assets = {a["name"]: a["url"] for a in rel.get("assets", [])}
for cid in CHUNKS.keys():
    aname = f"{cid}.mp3"
    h = dict(HEADERS)
    h["Accept"] = "application/octet-stream"
    req = urllib.request.Request(assets[aname], headers=h)
    data = urllib.request.urlopen(req, timeout=120).read()
    out_p = f"tts_audio/{aname}"
    with open(out_p, "wb") as f:
        f.write(data)
    d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", out_p], text=True).strip())
    print(f"Downloaded {out_p} ({len(data)//1024} KB, dur={d:.2f}s)", flush=True)
