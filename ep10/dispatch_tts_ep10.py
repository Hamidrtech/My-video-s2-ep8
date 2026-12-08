import os, json, time, base64, urllib.request, urllib.error, subprocess

TOKEN = open(os.path.expanduser("~/.gh_token")).read().strip()
REPO = "Hamidrtech/My-video7-s2"
HEADERS = {
    "Authorization": f"token {TOKEN}",
    "Accept": "application/vnd.github+json",
    "User-Agent": "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)",
}

CHUNKS = {
    "ep10-01": (
        "ساعَتِ چاهارِ صُبحِ روزِ صَد و بیست و هَشتُمه. نورِ ماهِ کامِل، حَیاطِ ایستگاهِ کِشاوَرزی رو مِثلِ روز روشَن کَرده.\n"
        "سِه تا وانِتِ مُسَلَّحِ سَرهَنگ، با چِراغ‌هایِ خاموش و موتورهایِ کَم‌صِدا، کَم‌تَر اَز سیصَد مِتر تا دَرِ بازِ ایستگاه فاصِله دارَن.\n"
        "پُشتِ دیوارِ آجُری، فَقَط چاهار نَفَرید: تو و نِگَهبانِ ماسک‌دار با دو تا کِلاشینکُفِ غَنیمَتی، مُعاوِن با تُفَنگِ شِکاری، و داداشِت که خَشاب‌ها رو آماده کَرده.\n"
    ),
    "ep10-02": (
        "سَعید و بَقیّه تازه دَه دَقیقه‌ست که اَز رودخونه‌یِ خُشکِ شُمال‌غَرب راه اُفتادَن؛ بَرایِ اینکه به جادّه‌یِ اَصلی بِرِسَن، حَدّاَقَل به دَه دَقیقه زَمان نِیاز دارَن.\n"
        "جَنگِ روبه‌رو تویِ این دَشتِ روشَن یَعنی مَرگِ حَتمی؛ اَمّا تو وَسَطِ حَیاط، چِشمِت می‌اُفته به تانکِرِ گازوئیلِ قَدیمیِ ایستگاه.\n"
        "آروم به داداشِت و نِگَهبانِ ماسک‌دار اِشاره می‌کُنی. بی‌صِدا می‌خَزی سَمتِ تانکِرِ فِلِزّی و شیرِ زَنگ‌زَده‌ش رو تا تَه باز می‌کُنی.\n"
    ),
    "ep10-03": (
        "گازوئیلِ سیاه و تیره، آروم رویِ بَرف‌هایِ جِلویِ دَرِ وُرودیِ ایستگاه پَخش می‌شه.\n"
        "دو دَقیقه بَعد، وانِتِ اَوَّلِ سَرهَنگ بی‌صِدا اَز دَرِ باز وارِدِ حَیاط می‌شه؛ فِکر می‌کُنَن رَحیمی راه رو بَراشون باز گُذاشته و هَمه تویِ اُتاقَک خوابَن.\n"
        "چَرخ‌هایِ جِلوییِ وانِت دَقیقاً می‌ره وَسَطِ بِرکه‌یِ گازوئیل… و هَمون لَحظه، نِگَهبانِ ماسک‌دار فیتیله‌یِ آتیش‌گِرِفته رو پَرت می‌کُنه وَسَطِ حَیاط!\n"
    ),
    "ep10-04": (
        "با یِک غُرِّشِ مَهیب، دیوارِ بُلَندی اَز شُعلِه‌یِ نارِنجی و دودِ سیاهِ غَلیظ می‌پیچه تویِ هَوا!\n"
        "دیدِ دو کیلومِتریِ نورِ ماه، تو سِه ثانیّه دوباره می‌شه صِفر!\n"
        "سَربازهایِ سَرهَنگ وَسَطِ دودِ سیاه و آتیش هول می‌کُنَن و کورکورانه رَگبار می‌بَندَن سَمتِ اُتاقَکِ خالی.\n"
        "اَز ماشینِ دُوُّم، خودِ سَرهَنگ با پالتویِ نِظامیِ تیره پیاده می‌شه؛ یه نِگاه به اُتاقَکِ خالی و شُعلِه‌ها می‌ندازه و با خَشم می‌فَهمه باز هَم فَریب خورده!\n"
    ),
    "ep10-05": (
        "دَقیقاً هَمون لَحظه، صِدایِ اِنفِجار و رَگبار تویِ دَشتِ ساکِت می‌پیچه…\n"
        "و اَز حاشیه‌یِ تاریکِ زَمین‌هایِ اَطراف، دَه‌ها سایه‌یِ یَخ‌زَده به سَمتِ گَرمایِ آتیش و سَروصِدا به حَرَکَت دَرمیان: آلوده‌ها دارَن می‌ریزَن تویِ ایستگاه!\n"
        "تو، داداشِت و مُعاوِن اَز دیوارِ پُشتی می‌پَّرید بیرون سَمتِ رودخونه‌یِ خُشک؛ اَمّا پایِ داداشِت رویِ یَخ سُر می‌خوره و زَمین می‌اُفته.\n"
    ),
    "ep10-06": (
        "تویِ دود، سَرهَنگ مُستَقیم لوله‌یِ تُفَنگِش رو می‌گیره سَمتِ داداشِت…\n"
        "وَلی نِگَهبانِ ماسک‌دار بی‌مُعَطَّلی می‌پَّره جِلو، یِک رَگبارِ دَقیق می‌بَنده به شیشه‌یِ ماشینِ سَرهَنگ و مَجبورِش می‌کُنه پَناه بِگیره!\n"
        "یه گُلوله به شونه‌یِ نِگَهبانِ ماسک‌دار می‌خوره و می‌اُفته تویِ بَرف؛ اَمّا تو و مُعاوِن سَریع زیرِ بَغَلِش رو می‌گیرید و قَبل اَز اینکه دود کِنار بِره، تویِ شیارِ رودخونه‌یِ خُشک ناپَدید می‌شید.\n"
    ),
    "ep10-07": (
        "پانصَد مِتر جِلوتَر، تویِ پیچِ پِنهانِ رودخونه‌یِ خُشک، یِک موتورِ کَم‌صِدا دَرجا کار می‌کُنه.\n"
        "سَعید سَرِ قولِش مونده! با وانِتِ دُوُّم پُشتِ دیواره‌یِ خاکی مُنتَظِرِتون مونده تا راه رو باز نِگَه داره، دَر حالی که وانِتِ اَوَّل با دُکتُر و خانِواده‌ها چَند دَقیقه جِلوتَر رِسیده به جادّه‌یِ اَصلی.\n"
        "نِگَهبانِ ماسک‌دارِ زَخمی رو می‌ذارید عَقَبِ وانِت، خودِتون می‌پَّرید بالا و سَعید گاز رو تا تَه می‌چَسبونه!\n"
    ),
    "ep10-08": (
        "پُشتِ سَرِتون، دودِ سیاهِ ایستگاهِ کِشاوَرزی تویِ آسِمان می‌پیچه و سِیلِ آلوده‌ها دورِ ماشین‌هایِ سَرهَنگ حَلقه می‌زَنَن.\n"
        "چَرخ‌هایِ وانِت بِلاخَره می‌رِسه به آسفالتِ جادّه‌یِ اَصلیِ شُمال؛ جایی که وانِتِ اَوَّل مُنتَظِرِتون ایستاده.\n"
        "دُکتُر سَریع باندِ تَمیز رو می‌بَنده رویِ شونه‌یِ نِگَهبانِ ماسک‌دار؛ مُعاوِن بَرایِ اَوَّلین بار بِدونِ هیچ شَکّی دَست می‌ذاره رویِ شونه‌یِ سالِمِش و سَر تِکون می‌ده.\n"
    ),
    "ep10-09": (
        "گوشه‌یِ وانِت، رَحیمی ساکِت کِنارِ دو تا بَچّه‌ش نِشَسته که بِلاخَره تویِ پَتو خوابِشون بُرده.\n"
        "اُفُقِ شَرق آروم نارِنجی می‌شه؛ اَوَّلین پَرتوهایِ آفتابِ صُبح می‌تابه رویِ دَشتِ سِفید.\n"
        "تو مَحفَظه‌یِ فِلِزّیِ نِمونه‌ها رو می‌ذاری کِنارِ دَفتَرچه‌یِ مُختَصاتِ آزمایشگاهِ شُمال…\n"
        "و هَمون لَحظه، بی‌سیمِ تویِ داشبورد رویِ فِرِکانسِ جَدیدی خِش‌خِش می‌کُنه و یِک صِدایِ آرام و واضِحِ اِنسانی، کُدِ آزمایشگاه رو تِکرار می‌کُنه:\n"
    ),
    "ep10-10r": (
        "ایستگاهِ تَحقیقاتیِ شُمال… هَر کی این پَیام رو می‌شنَوه، دَرِ پَناهگاه بازه.\n"
    ),
    "ep10-11": (
        "روزِ صَد و بیست و هَشتُم با طُلوعِ آفتاب شُروع می‌شه…\n"
        "اَز چَنگِ سَرهَنگ و این دَشتِ یَخ‌زَده زِنده بیرون اومَدیم، اَمّا زِمِستون هَنوز تَموم نَشُده.\n"
        "تویِ کوهِستانِ شُمال، جَوابی مُنتَظِرِمونه که یا هَمه‌چیز رو بَرمی‌گَردونه، یا سَخت‌تَرین فَصلِ بَقا رو شُروع می‌کُنه.\n"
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
        "message": f"Add/update EP10 short TTS chunk {cid}",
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
    out_p = f"ep10/tts_audio/{aname}"
    with open(out_p, "wb") as f:
        f.write(data)
    d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", out_p], text=True).strip())
    total_dur += d
    print(f"Downloaded {out_p} ({len(data)//1024} KB, dur={d:.2f}s)", flush=True)

print(f"ALL {len(CHUNKS)} EP10 SHORT CHUNKS READY! Total raw duration: {total_dur:.2f}s ({int(total_dur//60):02d}:{int(total_dur%60):02d})")
