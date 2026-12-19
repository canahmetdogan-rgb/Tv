
import re
import sys
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import requests
import urllib3
import warnings

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
warnings.filterwarnings("ignore")

HOME_URL = "https://kralbozguncu.xyz/"
M3U_FILE = "68.m3u"
STREAM_REFERER = HOME_URL
EPG_URL = "https://raw.githubusercontent.com/ipmirti68/epg/main/epg.xml"

GRUP_BEIN = "🟩◆ beIN SPORTS 🖥"
GRUP_S = "🟩◆ S SPORT | TABii | TİVİBU SPOR ⚽"
GRUP_SPOR = "🟩◆ SPOR 🏟️"

ESKI_GRUP = "KralBozguncu"
HEDEF_GRUPLAR = [GRUP_BEIN, GRUP_S, GRUP_SPOR, ESKI_GRUP]

FALLBACK_BASE_URLS = [
    "https://andro.evrenesoglu257.click/checklist/",
    "https://andro.lordy253.click/checklist/",
    "https://andro.lordy255.click/checklist/",
    "https://andro.lordy247.click/checklist/",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/152.0.0.0 Safari/537.36",
    "Referer": HOME_URL,
}

TRT = timezone(timedelta(hours=3))

PRETTY_NAMES = {
    "trt 1": "TRT 1",
    "trt spor": "TRT Spor",
    "trt spor yıldız": "TRT Spor Yıldız",
    "atv": "ATV",
    "ht spor": "HT Spor",
    "tjk tv": "TJK TV",
    "nba tv": "NBA TV",
    "tv8": "TV8",
    "tv8,5": "TV8.5",
    "idman tv": "IDMAN TV",
    "s sport": "S Sport",
    "s sport 2": "S Sport 2",
    "s sport plus": "S Sport Plus",
    "smart spor 1": "Smart Spor 1",
    "smart spor 2": "Smart Spor 2",
    "euro sport 1": "Euro Sport 1",
    "euro sport 2": "Euro Sport 2",
    "cbc sport": "CBC Sport",
    "gs tv": "GS TV",
    "fb tv": "FB TV",
    "sports tv": "Sports TV",
    "exxen tv": "Exxen",
    "tabi spor": "Tabii Spor",
    "tabii spor": "Tabii Spor",
}

EPG_IDS = {
    "trt 1": "trt1",
    "atv": "atv",
    "tv8": "tv8",
    "tv8 5": "tv85",
    "trt spor": "trtspor",
    "trt spor yıldız": "trtsporyildiz",
    "a spor": "aspor",
    "ht spor": "htspor",
    "tjk tv": "tjktv",
    "s sport": "ssport",
    "s sport 2": "ssport2",
    "s sport plus": "ssportplus",
    "smart spor 1": "smartspor1",
    "smart spor 2": "smartspor2",
    "euro sport 1": "eurosport1",
    "euro sport 2": "eurosport2",
    "nba tv": "nbatv",
    "cbc sport": "cbcsport",
    "idman tv": "idmantv",
    "gs tv": "gstv",
    "fb tv": "fbtv",
    "sports tv": "sportstv",
    "tabii spor": "tabiispor",
    "tivibu spor": "tivibuspor",
    "tivibu spor 1": "tivibuspor1",
    "tivibu spor 2": "tivibuspor2",
    "tivibu spor 3": "tivibuspor3",
    "tivibu spor 4": "tivibuspor4",
    "bein sports 1": "beinsports1",
    "bein sports 2": "beinsports2",
    "bein sports 3": "beinsports3",
    "bein sports 4": "beinsports4",
    "bein sports 5": "beinsports5",
    "bein sports max 1": "beinsportsmax1",
    "bein sports max 2": "beinsportsmax2",
}

def pretty(name):
    return PRETTY_NAMES.get(name.strip().lower(), name.strip())


def norm(name):
    name = name.lower()
    name = name.replace("⭕", "").replace("▶", "")
    name = name.replace("ı", "i")
    name = name.replace("İ", "i")
    return re.sub(r"[^a-z0-9çğöşü]+", " ", name).strip()


def grup_bul(title):
    n = norm(title)
    compact = n.replace(" ", "")

    if "bein" in compact:
        return GRUP_BEIN

    if (
        n.startswith("s sport")
        or "tabii" in n
        or "tabi spor" in n
        or "tivibu" in n
    ):
        return GRUP_S

    return GRUP_SPOR


def epg_id(title):
    return EPG_IDS.get(norm(title), "")


def fetch_home():
    r = requests.get(HOME_URL, headers=HEADERS, timeout=25)
    r.raise_for_status()
    return r.text


def fetch_live_base_urls():
    try:
        r = requests.get(
            HOME_URL + "event.html?id=androstreamlivess1",
            headers=HEADERS,
            timeout=20
        )

        if r.status_code == 200:
            m = re.search(
                r"baseurls\s*=\s*\[([\s\S]*?)\]",
                r.text
            )

            if m:
                urls = [
                    u if u.endswith("/") else u + "/"
                    for u in re.findall(r'"(https?://[^"]+)"', m.group(1))
                ]

                if urls:
                    print(f"✅ Canlı base: {len(urls)} adet")
                    return urls

    except Exception as e:
        print(f"⚠️ Base okunamadı: {e}")

    return list(FALLBACK_BASE_URLS)


def fetch_script_blobs(html):
    parts = [html]

    srcs = list(dict.fromkeys(
        re.findall(
            r'<script[^>]+src=["\']([^"\']+)',
            html,
            re.I
        )
    ))

    for src in srcs:
        if src.startswith("/cdn-cgi") or re.search(
            r"cloudflare|google|autogram",
            src,
            re.I
        ):
            continue

        url = (
            src if src.startswith("http")
            else HOME_URL.rstrip("/") + "/" + src.lstrip("/")
        )

        if not url.startswith("https://kralbozguncu.xyz"):
            continue

        try:
            r = requests.get(url, headers=HEADERS, timeout=20)

            if r.status_code == 200:
                r.encoding = "utf-8"
                parts.append(r.text)

        except Exception as e:
            print(f"⚠️ JS okunamadı {src}: {e}")

    return "\n".join(parts)


def extract_array(text, name):
    m = re.search(
        rf"{re.escape(name)}\s*=\s*\[",
        text
    )

    if not m:
        return ""

    i = text.find("[", m.start())
    depth = 0
    quote = None
    escape = False

    for j in range(i, len(text)):
        ch = text[j]

        if escape:
            escape = False
            continue

        if ch == "\\":
            escape = True
            continue

        if quote:
            if ch == quote:
                quote = None
            continue

        if ch in ('"', "'", "`"):
            quote = ch
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1

            if depth == 0:
                return text[i:j + 1]

    return ""


def parse_channels(text):
    blob = extract_array(text, "channels")

    return [
        (t.strip(), u)
        for t, u in re.findall(
            r'title:\s*"([^"]+)",\s*url:\s*"([^"]+)"',
            blob
        )
    ]


def parse_matches(text):
    blob = extract_array(text, "karsilasmalar")
    out = []

    for m in re.finditer(r"\{(.*?)\}", blob, re.S):
        block = m.group(1)

        def field(k):
            mm = re.search(
                rf'"{re.escape(k)}"\s*:\s*"([^"]*)"',
                block
            )
            return mm.group(1) if mm else ""

        title = field("title")
        url = field("url")
        tarih = field("tarih")
        saat = field("time")

        live = re.search(
            r'"live"\s*:\s*true',
            block
        ) is not None

        if not title or not url:
            continue

        started = False

        try:
            start = datetime.strptime(
                f"{tarih} {saat}",
                "%Y-%m-%d %H:%M"
            ).replace(tzinfo=TRT)

            started = (
                start - timedelta(minutes=15)
                <= datetime.now(TRT)
                <= start + timedelta(hours=4)
            )

        except Exception:
            pass

        if live or started:
            out.append((title.strip(), url))

    return out


def stream_path(url):
    if "id=" not in url:
        return None

    cid = url.split("id=", 1)[1].split("&")[0].strip()

    if cid.startswith(("androstreamlive", "facebooklive")):
        return cid + ".m3u8"

    return None


def check_url(url):
    try:
        r = requests.get(
            url,
            headers=HEADERS,
            timeout=15,
            stream=True
        )

        if r.status_code != 200:
            return False

        chunk = next(r.iter_content(256), b"")

        return chunk.decode(
            "utf-8",
            "replace"
        ).lstrip().startswith("#EXTM3U")

    except Exception:
        return False


def verify(bases, path):
    for base in bases:
        url = base + path

        if check_url(url):
            return url

    return None


def attr(line, name):
    m = re.search(
        rf'{re.escape(name)}="([^"]*)"',
        line
    )

    return m.group(1) if m else ""


def main():

    if not os.path.exists(M3U_FILE):
        print(f"❌ {M3U_FILE} yok, dokunulmadı")
        sys.exit(1)

    with open(
        M3U_FILE,
        encoding="utf-8",
        errors="ignore"
    ) as f:
        lines = f.read().splitlines()

    if len(lines) < 10:
        print("❌ M3U çok küçük, dokunulmadı")
        sys.exit(1)

    print("--- 🏟 KralBozguncu taranıyor ---")

    html = fetch_script_blobs(fetch_home())

    channels = parse_channels(html)
    matches = parse_matches(html)

    print(f"✅ {len(channels)} kanal, {len(matches)} maç")

    tasks = []
    seen = set()

    for title, url in channels + matches:
        path = stream_path(url)

        if not path or path in seen:
            continue

        seen.add(path)
        tasks.append((pretty(title), path))

    if not tasks:
        print("❌ HİÇ YAYIN YOK - dokunulmadı")
        sys.exit(1)

    bases = fetch_live_base_urls()

    ok = [
        b for b in bases
        if check_url(b + tasks[0][1])
    ]

    if ok:
        bases = ok + [b for b in bases if b not in ok]
        print(f"✅ Aktif base: {bases[0]}")

    with ThreadPoolExecutor(max_workers=8) as pool:
        urls = list(
            pool.map(
                lambda t: verify(bases, t[1]),
                tasks
            )
        )

    bulunan = {}
    sira = []

    for (title, path), url in zip(tasks, urls):

        if url:
            key = norm(title)

            bulunan[key] = (title, url)
            sira.append(key)

            print(f"✅ {title} -> {grup_bul(title)}")

        else:
            print(f"❌ {title}")

    if not bulunan:
        print("❌ HİÇ ÇALIŞAN YOK - dokunulmadı")
        sys.exit(1)

    if (
        lines
        and lines[0].startswith("#EXTM3U")
        and "x-tvg-url" not in lines[0]
        and "url-tvg" not in lines[0]
    ):
        lines[0] = (
            lines[0].rstrip()
            + f' x-tvg-url="{EPG_URL}"'
        )

    # Mevcut kanalları yerinde güncelle.
    guncellenen = set()

    i = 0

    while i < len(lines):

        line = lines[i]

        if (
            line.startswith("#EXTINF")
            and attr(line, "group-title") in HEDEF_GRUPLAR
        ):

            title = line.rsplit(",", 1)[-1].strip()
            key = norm(title)

            if key in bulunan and key not in guncellenen:

                yeni_title, yeni_url = bulunan[key]

                tid = attr(line, "tvg-id") or epg_id(yeni_title)
                logo = attr(line, "tvg-logo")

                lines[i] = (
                    f'#EXTINF:-1 tvg-id="{tid}" '
                    f'tvg-logo="{logo}" '
                    f'group-title="{grup_bul(yeni_title)}",'
                    f'{title}'
                )

                j = i + 1
                opt = False

                while j < len(lines) and lines[j].startswith("#"):

                    if lines[j].startswith(
                        "#EXTVLCOPT:http-referrer"
                    ):
                        lines[j] = (
                            f"#EXTVLCOPT:http-referrer={STREAM_REFERER}"
                        )
                        opt = True

                    j += 1

                if not opt:
                    lines.insert(
                        i + 1,
                        f"#EXTVLCOPT:http-referrer={STREAM_REFERER}"
                    )
                    j += 1

                if j < len(lines) and not lines[j].startswith("#EXTINF"):
                    lines[j] = yeni_url
                else:
                    lines.insert(j, yeni_url)

                guncellenen.add(key)

        i += 1

    # Yeni kanalları kendi gruplarının sonuna ekle.
    # Hiçbir mevcut kanal silinmez.

    eklenen = 0

    for key in sira:

        if key in guncellenen:
            continue

        title, url = bulunan[key]
        grup = grup_bul(title)

        blok = [
            f'#EXTINF:-1 tvg-id="{epg_id(title)}" tvg-logo="" group-title="{grup}",{title}',
            f"#EXTVLCOPT:http-referrer={STREAM_REFERER}",
            url,
        ]

        grup_son = -1

        for idx, s in enumerate(lines):

            if (
                s.startswith("#EXTINF")
                and attr(s, "group-title") == grup
            ):

                j = idx + 1

                while j < len(lines) and not lines[j].startswith("#EXTINF"):
                    grup_son = j
                    j += 1

                if grup_son < idx:
                    grup_son = idx

        yer = (
            grup_son + 1
            if grup_son != -1
            else len(lines)
        )

        lines[yer:yer] = blok
        eklenen += 1

    with open(
        M3U_FILE,
        "w",
        encoding="utf-8"
    ) as f:
        f.write("\n".join(lines).rstrip() + "\n")

    print(
        f"\n✅ {len(guncellenen)} güncellendi, "
        f"{eklenen} yeni eklendi -> {M3U_FILE}"
    )


if __name__ == "__main__":
    main()
