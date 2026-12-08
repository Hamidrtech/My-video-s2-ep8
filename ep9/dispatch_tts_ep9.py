import os, json, time, base64, urllib.request, urllib.error, subprocess

TOKEN = open(os.path.expanduser("~/.gh_token")).read().strip()
REPO = "Hamidrtech/My-video7-s2"
HEADERS = {
    "Authorization": f"token {TOKEN}",
    "Accept": "application/vnd.github+json",
    "User-Agent": "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)",
}

CHUNKS = {
    "ep9-01": (
        "نَقشه‌یِ سَرهَنگ با اون دایره‌یِ قِرمِزِ دورِ ایستگاهِ کِشاوَرزی، هَنوز رویِ میزِ چوبی اُفتاده.\n"
        "تویِ اُتاقِ نیمه‌تاریک هیچ‌کَس نَفَس نِمی‌کِشه. پُشتِ دَر، تویِ اَنباریِ عَقَبی، پیرمَردها و خانِواده‌هایِ کوره و ایستگاه زیرِ پَتو جَمع شُدَن؛ "
        "اَز سَرما و مَریضی تَوانِ جَنگیدَن نَدارَن و فَقَط سَعید، هَمون جَوونِ کوره که قَبلاً کُمَکِمون کَرده بود، بیداره و دَمِ دَر کِشیک می‌ده.\n"
        "اَمّا این تو، چِشم‌ها آروم بِینِ هَم می‌چَرخَن: سَرپَرَست، دُکتُر، رَحیمی، نِگَهبانِ ماسک‌دار.\n"
    ),
    "ep9-02": (
        "مُعاوِن دَستِش رو می‌بَره رویِ قُنداقِ تُفَنگ و زیرِ لَب غُر می‌زَنه:\n"
        "«کی غِیر اَز سَرگُروهبانِ سابِقِ خودِش می‌تونه آمار بِده؟»\n"
        "نِگَهبانِ ماسک‌دار حَتّی پِلک نِمی‌زَنه؛ سَرد و آروم جَواب می‌ده:\n"
        "«مَن تَمومِ دیشَب کِنارِ خودِتون رویِ تَپّه بودَم، بی‌سیم هَم دَستِ مَن نَبود. یه کَم بیشتَر فِکر کُن.»\n"
        "تو می‌دونی اَگه اَلآن تویِ این اُتاق دَعوا بِشه، قَبل اَز ساعَتِ چاهارِ صُبح خودِتون هَمدیگه رو می‌کُشید.\n"
        "آروم نَقشه رو تا می‌کُنی و می‌گی: «پَنج ساعَتِ دیگه بَرف بَند میاد. وَقتِ تُهمَت زَدَن نیست؛ بایَد تَله بِذاریم.»\n"
    ),
    "ep9-03": (
        "با صِدایِ بُلَند، طوری که هَمه تویِ اُتاق بِشنَوَن، نَقشه‌یِ جَعلی رو اِعلام می‌کُنی:\n"
        "«ساعَتِ دو و نیمِ نیمه‌شَب، با دو تا وانِت اَز جادّه‌یِ خاکیِ شَرق می‌زَنیم بیرون سَمتِ کوره؛ مَحفَظه‌یِ دُکتُر رو هَم می‌ذاریم تویِ وانِتِ اَوَّل.»\n"
        "هَمه سَر تِکون می‌دَن و می‌رَن سُراغِ جَمع کَردَنِ وَسایِل.\n"
        "اَمّا تویِ راهرو، خِیلی آروم به داداشِت و نِگَهبانِ ماسک‌دار می‌گی نَقشه‌یِ واقِعی چیه:\n"
        "بی‌سیمِ یَدَکیِ غَنیمَتی رو رویِ کانالِ چاهار بِذارَن، صِداش رو کامِل بِبَندَن و فَقَط چِشم اَز چِراغِ سَبزِ دَریافتِ سیگنال بَرنَدارَن.\n"
    ),
    "ep9-04": (
        "ساعَتِ دَوازدَه و نیمِ شَبه. چِراغ‌هایِ اُتاقَک خاموشه و هَمه ظاهِراً خوابیدَن.\n"
        "تویِ سُکوتِ مُطلَق، یِهو چِراغِ سَبزِ بی‌سیمِ تویِ دَستِت شُروع می‌کُنه به چِشمَک زَدَن!\n"
        "یه سیگنالِ خِیلی قَوی و نَزدیک؛ یَعنی فِرِستَنده کَم‌تَر اَز پَنجاه مِتر با تو فاصِله داره!\n"
        "تو و نِگَهبانِ ماسک‌دار بی‌صِدا تویِ بَرف می‌رید پُشتِ اَنباریِ ایستگاه…\n"
        "و کِنارِ تِراکتورِ شِکَسته، سایه‌ای رو می‌بینید که با یه بی‌سیمِ جیبیِ کوچیک، داره زیرِ لَب با کانالِ چاهار حَرف می‌زَنه.\n"
    ),
    "ep9-05": (
        "چِراغ‌قُوّه رو می‌ندازی تویِ صورَتِش. دَستِش یَخ می‌زَنه و بی‌سیم اَز دَستِش می‌اُفته تویِ بَرف.\n"
        "رَحیمی‌یه!\n"
        "با بُهت نِگاهِش می‌کُنی. مُعاوِن که پُشتِ سَرِتون رِسیده، با عَصَبانِیَّت لوله‌یِ تُفَنگ رو میاره بالا:\n"
        "«تَمومِ این مُدَّت داشتی هَمه‌مون رو می‌فُروختی؟!»\n"
        "رَحیمی تویِ بَرف می‌اُفته رویِ زانوهاش و با گِریه و صِدایِ لَرزون می‌گه:\n"
        "«سِه روز پیش وَقتی رَفتَم اَطرافِ جادّه بَرایِ بَچّه‌یِ کوچیکَم دارو پِیدا کُنَم، گَشتِ سَرهَنگ مَنو گِرِفت.»\n"
    ),
    "ep9-06": (
        "«گُفت اَگه آمارِ دُکتُر و جابه‌جاییِ گُروه رو بِفرِستی، به تو و دو تا بَچّه‌ت دَست نِمی‌زَنَم و می‌بَرَمِتون بَخشِ گَرمِ اُردوگاه… گُفت اَگه نَفرِستی، هَمین هَفته بَچّه‌هات تویِ این سَرما می‌میرَن!»\n"
        "سُکوتِ سَنگینی می‌اُفته. هیچ‌کَس نِمی‌تونه به چِشمایِ پِدَری که اَز تَرسِ جونِ بَچّه‌هاش شِکَسته، نِگاه کُنه.\n"
        "تو لوله‌یِ تُفَنگِ مُعاوِن رو آروم می‌دی پایین و می‌گی:\n"
        "«شِلّیک کُنی آلوده‌ها می‌ریزَن اینجا. اَز اون مُهِم‌تَر… اَلآن بی‌سیمِ خائِن دَستِ ماست؛ می‌تونیم بَرایِ اَوَّلین بار سَرهَنگ رو دَقیقاً بِفرِستیم هَمون‌جایی که خودِمون می‌خوایم.»\n"
    ),
    "ep9-07": (
        "ساعَتِ یِک و نیمِ شَب. زیرِ نِگاهِ تو و نِگَهبانِ ماسک‌دار، رَحیمی با دَستِ لَرزون دُکمه‌یِ بی‌سیم رو نِگَه می‌داره و دَقیقاً هَمون جُمله‌ای رو می‌گه که تو رویِ کاغَذ نِوِشتی:\n"
        "«تَأیید شُد… ساعَتِ سِه و نیم با دو تا وانِت اَز جادّه‌یِ خاکیِ شَرق می‌رَن بیرون. مَحفَظه تویِ وانِتِ اَوَّله.»\n"
        "پَنج ثانیّه‌یِ نَفَس‌گیر می‌گُذَره. بَعد بی‌سیم خِش‌خِش می‌کُنه و صِدایِ سَردِ سَرهَنگ رویِ کانالِ چاهار می‌پیچه:\n"
    ),
    "ep9-08r": (
        "آفَرین رَحیمی. سَرِ پیچِ کانالِ شَرق مُنتَظِرِشونَم. دَرِ ایستگاه رو باز بِذار.\n"
    ),
    "ep9-09": (
        "بی‌سیم قَطع می‌شه. لَبخَندِ تَلخی می‌زَنی؛ حالا جایِ کَمینِ سَرهَنگ رو دَقیقاً می‌دونید.\n"
        "دو تا کِلاشینکُف و جَعبه‌یِ فِشَنگِ غَنیمَتی رو سَریع تَقسیم می‌کُنید.\n"
        "نَقشه‌یِ واقِعی؟ تَمامِ غِیرنِظامی‌ها، دُکتُر، مَحفَظه‌یِ نِمونه‌ها، پیرمَردهایِ کوره و بَچّه‌هایِ رَحیمی سَوارِ وانِت‌ها می‌شَن تا نَه اَز شَرق، بَلکه اَز مَسیرِ خُشک‌رودِ شُمال‌غَرب بِزَنَن به جادّه‌یِ اَصلیِ شُمال.\n"
        "سَعید خودِش میاد جِلو و سوییچِ وانِتِ دُوُّم رو می‌گیره تا خانِواده‌ها رو اَز خُشک‌رود خارِج کُنه و راه رو باز نِگَه داره.\n"
    ),
    "ep9-10": (
        "ساعَتِ سِه و پَنجاه و پَنج دَقیقه‌یِ صُبح.\n"
        "دَقیقاً هَمون‌طور که تویِ یادداشتِ سَرهَنگ نِوِشته بود، یِهو بارِشِ بَرف مُتَوَقِّف می‌شه.\n"
        "اَبرهایِ سیاه کِنار می‌رَن و نورِ نُقره‌ای و سَردِ ماه، کُلِّ دَشتِ سِفید رو مِثلِ روز روشَن می‌کُنه. دید اَز بیست مِتر، یِهو می‌رِسه به دو کیلومِتر!\n"
        "اَز پُشتِ دیوارِ ایستگاه، دوربینِ شِکاری رو می‌ذاری رویِ چِشمِت و به اُفُق نِگاه می‌کُنی… و نَفَسِت بَند میاد.\n"
    ),
    "ep9-11": (
        "سَرهَنگ کامِلاً به رَحیمی اِعتِماد نَکَرده بود!\n"
        "تویِ نورِ ماه، نَه چاهار تا، بَلکه شیش تا ماشینِ مُسَلَّحِ سَرهَنگ دو تیکّه شُدَن؛ نِصفِشون جادّه‌یِ شَرق رو بَستَن و نِصفِ دیگه‌شون بی‌صِدا، با چِراغ‌هایِ خاموش، مُستَقیم دارَن میان سَمتِ خودِ ایستگاهِ کِشاوَرزی!\n"
        "گَلَنگَدَنِ کِلاشینکُفِ غَنیمَتی رو می‌کِشی، نِگاهی به داداشِت، مُعاوِن، نِگَهبانِ ماسک‌دار و سَعید می‌ندازی و آروم می‌گی:\n"
        "«این آخَرین شَبِ زِمِستونه… یا تا طُلوعِ آفتاب می‌رِسیم به جادّه‌یِ شُمال، یا هَمین‌جا کارِمون تَمومه.»\n"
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

os.makedirs("ep9/tts_chunks", exist_ok=True)
os.makedirs("ep9/tts_audio", exist_ok=True)

for cid, txt in CHUNKS.items():
    with open(f"ep9/tts_chunks/{cid}.txt", "w", encoding="utf-8") as f:
        f.write(txt)
    path = f"production/s2-ep1/gemini/chunks/{cid}.txt"
    url = f"https://api.github.com/repos/{REPO}/contents/{path}"
    sha = None
    try:
        sha = api(url).get("sha")
    except urllib.error.HTTPError:
        pass
    body = {
        "message": f"Add/update EP9 short TTS chunk {cid}",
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
print(f"Dispatched s2-tts.yml for {len(CHUNKS)} short chunks: {chunks_arg}", flush=True)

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
total_dur = 0.0
for cid in CHUNKS.keys():
    aname = f"{cid}.mp3"
    h = dict(HEADERS)
    h["Accept"] = "application/octet-stream"
    req = urllib.request.Request(assets[aname], headers=h)
    data = urllib.request.urlopen(req, timeout=120).read()
    out_p = f"ep9/tts_audio/{aname}"
    with open(out_p, "wb") as f:
        f.write(data)
    d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", out_p], text=True).strip())
    total_dur += d
    print(f"Downloaded {out_p} ({len(data)//1024} KB, dur={d:.2f}s)", flush=True)

print(f"ALL {len(CHUNKS)} EP9 SHORT CHUNKS READY! Total raw duration: {total_dur:.2f}s ({int(total_dur//60):02d}:{int(total_dur%60):02d})")
