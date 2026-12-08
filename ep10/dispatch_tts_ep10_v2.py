import os, json, time, base64, urllib.request, urllib.error

TOKEN = open(os.path.expanduser("~/.gh_token")).read().strip()
REPO = "Hamidrtech/My-video7-s2"
HEADERS = {
    "Authorization": f"token {TOKEN}",
    "Accept": "application/vnd.github+json",
    "User-Agent": "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)",
}

CHUNKS = {
    "ep10v2-02": (
        "کاروانِ غِیرنِظامی‌ها — با کامیونِتِ سَرپوشیده‌یِ ایستگاه و وانِتِ اَوَّل — تازه دَه دَقیقه‌ست که اَز رودخونه‌یِ خُشکِ شُمال‌غَرب راه اُفتادَن؛ بَرایِ اینکه حُدودِ شَصت نَفَر اَز خانِواده‌هایِ کوره و ایستگاه به جادّه‌یِ اَصلی بِرِسَن، حَدّاَقَل به دَه دَقیقه زَمان نِیاز دارَن.\n"
        "جَنگِ روبه‌رو تویِ این دَشتِ روشَن یَعنی مَرگِ حَتمی؛ اَمّا تو وَسَطِ حَیاط، چِشمِت می‌اُفته به تانکِرِ گازوئیلِ قَدیمیِ ایستگاه.\n"
        "آروم به داداشِت و نِگَهبانِ ماسک‌دار اِشاره می‌کُنی. بی‌صِدا می‌خَزی سَمتِ تانکِرِ فِلِزّی و شیرِ زَنگ‌زَده‌ش رو تا تَه باز می‌کُنی.\n"
    ),
    "ep10v2-07": (
        "پانصَد مِتر جِلوتَر، تویِ پیچِ پِنهانِ رودخونه‌یِ خُشک، یِک موتورِ کَم‌صِدا دَرجا کار می‌کُنه.\n"
        "سَعید سَرِ قولِش مونده! بَعد اَز اینکه کامیونِتِ سَرپوشیده و وانِتِ اَوَّل رو با دُکتُر و هَمه‌یِ خانِواده‌ها تا سَرِ جادّه‌یِ اَصلی هِدایَت کَرد، با وانِتِ دُوُّمِ خالی بَرگَشته و پُشتِ دیواره‌یِ خاکی مُنتَظِرِتون مونده.\n"
        "نِگَهبانِ ماسک‌دارِ زَخمی رو می‌ذارید عَقَبِ وانِت، خودِتون می‌پَّرید بالا و سَعید گاز رو تا تَه می‌چَسبونه!\n"
    ),
    "ep10v2-08": (
        "پُشتِ سَرِتون، دودِ سیاهِ ایستگاهِ کِشاوَرزی تویِ آسِمان می‌پیچه و سِیلِ آلوده‌ها دورِ ماشین‌هایِ سَرهَنگ حَلقه می‌زَنَن.\n"
        "چَرخ‌هایِ وانِت بِلاخَره می‌رِسه به آسفالتِ جادّه‌یِ اَصلیِ شُمال؛ جایی که کامیونِتِ سَرپوشیده و وانِتِ اَوَّل با بَقیّه‌یِ گُروه مُنتَظِرِتون ایستادَن.\n"
        "دُکتُر سَریع باندِ تَمیز رو می‌بَنده رویِ شونه‌یِ نِگَهبانِ ماسک‌دار؛ مُعاوِن بَرایِ اَوَّلین بار بِدونِ هیچ شَکّی دَست می‌ذاره رویِ شونه‌یِ سالِمِش و سَر تِکون می‌ده.\n"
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

os.makedirs("ep10/tts_chunks", exist_ok=True)
os.makedirs("ep10/tts_audio", exist_ok=True)

for cid, txt in CHUNKS.items():
    with open(f"ep10/tts_chunks/{cid}.txt", "w", encoding="utf-8") as f:
        f.write(txt)
    path = f"production/s2-ep1/gemini/chunks/{cid}.txt"
    url = f"https://api.github.com/repos/{REPO}/contents/{path}"
    sha = None
    try:
        sha = api(url).get("sha")
    except urllib.error.HTTPError:
        pass
    body = {
        "message": f"Add/update EP10 v2 TTS chunk {cid}",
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
    payload={"ref": "main", "inputs": {"chunks": chunks_arg, "mode": "sample"}},
)
print(f"Dispatched s2-tts.yml for: {chunks_arg}", flush=True)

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
if not run_id:
    raise RuntimeError("Could not find dispatched workflow run!")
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
for cid in CHUNKS:
    fname = f"{cid}.mp3"
    if fname not in assets:
        raise RuntimeError(f"Missing asset {fname} in release!")
    req = urllib.request.Request(
        assets[fname],
        headers={
            "Authorization": f"token {TOKEN}",
            "Accept": "application/octet-stream",
            "User-Agent": HEADERS["User-Agent"],
        },
    )
    out_p = f"ep10/tts_audio/{fname}"
    with urllib.request.urlopen(req, timeout=120) as resp, open(out_p, "wb") as f:
        f.write(resp.read())
    print(f"Downloaded {out_p} ({os.path.getsize(out_p)} bytes)", flush=True)
print("ALL_DONE_EP10_V2_TTS")
