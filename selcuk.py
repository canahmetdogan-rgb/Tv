# -*- coding: utf-8 -*-
import re
import sys
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin

import requests
import urllib3
import warnings

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
warnings.filterwarnings("ignore")

HOME_URL = "https://www.selcuksportshdfe44b96fcb.xyz/"
HEDEF_DOSYA = "68.m3u"

GRUP_BEIN = "🟩◆  beIN SPORTS 🖥"
GRUP_DIGER = "🟩◆  S | TABii |TİVİBU SPOR ⚽"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/152.0.0.0 Safari/537.36",
    "Referer": HOME_URL,
}

STREAM_DOMAINS = [
    "https://hammer.94ea5ec4d9701a.click",
    "https://dga1op10s1u3lea.9e694e1c2ce7ac.click",
    "https://dga1op10s1u3leo.77b6de8e471484.click",
]

STREAM_REFERER = "https://main.uxsyplayer6859599e6c.click/"
STREAM_HEADERS = {"User-Agent": HEADERS["User-Agent"], "Referer": STREAM_REFERER}

KANALLAR = {
    "selcukbeinsports1": ("BEIN SPORTS 1 ⭕▶", GRUP_BEIN, "beIN SPORTS 1"),
    "selcukbeinsports2": ("BEIN SPORTS 2 ⭕▶", GRUP_BEIN, "beIN SPORTS 2"),
    "selcukbeinsports3": ("BEIN SPORTS 3 ⭕▶", GRUP_BEIN, "beIN SPORTS 3"),
    "selcukbeinsports4": ("BEIN SPORTS 4 ⭕▶", GRUP_BEIN, "beIN SPORTS 4"),
    "selcukbeinsports5": ("BEIN SPORTS 5 ⭕▶", GRUP_BEIN, "beIN SPORTS 5"),
    "selcukbeinsportsmax1": ("BEIN SPORTS MAX 1 ⭕▶", GRUP_BEIN, "beIN SPORTS MAX 1"),
    "selcukbeinsportsmax2": ("BEIN SPORTS MAX 2 ⭕▶", GRUP_BEIN, "beIN SPORTS MAX 2"),
    "selcukbeinsportshaber": ("BEIN SPORTS HABER ⭕▶", GRUP_BEIN, "beIN SPORTS HABER"),
    "selcukbeinconnect1": ("BEIN CONNECT 1 ⭕▶", GRUP_BEIN, "beIN CONNECT 1"),
    "selcukssport": ("S SPORT 1 ⭕▶", GRUP_DIGER, "S Sport 1"),
    "selcukssport1": ("S SPORT 1 ⭕▶", GRUP_DIGER, "S Sport 1"),
    "selcukssport2": ("S SPORT 2 ⭕▶", GRUP_DIGER, "S Sport 2"),
    "selcukssplus1": ("S SPORT PLUS 1 ⭕▶", GRUP_DIGER, "S Sport Plus 1"),
    "selcukssplus2": ("S SPORT PLUS 2 ⭕▶", GRUP_DIGER, "S Sport Plus 2"),
    "selcukssplus3": ("S SPORT PLUS 3 ⭕▶", GRUP_DIGER, "S Sport Plus 3"),
    "selcukssplus4": ("S SPORT PLUS 4 ⭕▶", GRUP_DIGER, "S Sport Plus 4"),
    "selcukssplus5": ("S SPORT PLUS 5 ⭕▶", GRUP_DIGER, "S Sport Plus 5"),
    "selcukssplus6": ("S SPORT PLUS 6 ⭕▶", GRUP_DIGER, "S Sport Plus 6"),
    "selcukssplus7": ("S SPORT PLUS 7 ⭕▶", GRUP_DIGER, "S Sport Plus 7"),
    "selcukssplus8": ("S SPORT PLUS 8 ⭕▶", GRUP_DIGER, "S Sport Plus 8"),
    "selcukssplus9": ("S SPORT PLUS 9 ⭕▶", GRUP_DIGER, "S Sport Plus 9"),
    "selcukssplus10": ("S SPORT PLUS 10 ⭕▶", GRUP_DIGER, "S Sport Plus 10"),
    "selcuktivibuspor": ("TİVİBU SPOR ⭕▶", GRUP_DIGER, "Tivibu Spor"),
    "selcuktivibuspor1": ("TİVİBU SPOR 1 ⭕▶", GRUP_DIGER, "Tivibu Spor 1"),
    "selcuktivibuspor2": ("TİVİBU SPOR 2 ⭕▶", GRUP_DIGER, "Tivibu Spor 2"),
    "selcuktivibuspor3": ("TİVİBU SPOR 3 ⭕▶", GRUP_DIGER, "Tivibu Spor 3"),
    "selcuktivibuspor4": ("TİVİBU SPOR 4 ⭕▶", GRUP_DIGER, "Tivibu Spor 4"),
    "selcuktabiispor": ("TABII SPOR ⭕▶", GRUP_DIGER, "Tabii Spor"),
    "selcuktabiispor1": ("TABII SPOR 1 ⭕▶", GRUP_DIGER, "Tabii Spor 1"),
    "selcuktabiispor2": ("TABII SPOR 2 ⭕▶", GRUP_DIGER, "Tabii Spor 2"),
    "selcuktabiispor3": ("TABII SPOR 3 ⭕▶", GRUP_DIGER, "Tabii Spor 3"),
    "selcuktabiispor4": ("TABII SPOR 4 ⭕▶", GRUP_DIGER, "Tabii Spor 4"),
    "selcuktabiispor5": ("TABII SPOR 5 ⭕▶", GRUP_DIGER, "Tabii Spor 5"),
    "selcuktabiispor6": ("TABII SPOR 6 ⭕▶", GRUP_DIGER, "Tabii Spor 6"),
    "selcuktabiispor7": ("TABII SPOR 7 ⭕▶", GRUP_DIGER, "Tabii Spor 7"),
}

def sadelestir(s):
    s = (s or "").upper().translate(str.maketrans("ÇĞİŞÖÜ", "CGISOU"))
    s = s.replace("⭕", " ").replace("▶", " ")
    s = re.sub(r"[^A-Z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()

def grup_anahtar(s):
    # SADECE bosluk farkini yok say. Emoji KORUNUR:
    # "🟩◆  beIN SPORTS 🖥" != "🟩◆  beIN SPORTS 📡"
    return re.sub(r"\s+", " ", (s or "").strip()).upper()

def fetch_home():
    r = requests.get(HOME_URL, headers=HEADERS, timeout=25)
    r.raise_for_status()
    r.encoding = r.apparent_encoding or "utf-8"
    return r.text

def parse_channel_ids(html):
    out, seen = [], set()
    for cid in re.findall(r"index\.php\?id=([A-Za-z0-9_\-]+)", html):
        cid = cid.lower()
        if cid in KANALLAR and cid not in seen:
            seen.add(cid); out.append(cid)
    sira = {k: i for i, k in enumerate(KANALLAR)}
    return sorted(out, key=lambda x: sira[x])

def probe_media(playlist_url):
    r = requests.get(playlist_url, headers=STREAM_HEADERS, timeout=12)
    if r.status_code != 200:
        return None
    text = r.text.lstrip()
    if not text.startswith("#EXTM3U"):
        return None
    base = playlist_url
    for _ in range(3):
        variant, has_segment = None, False
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            url = urljoin(base, line)
            if url.endswith(".m3u8") or ".m3u8?" in url:
                variant = url
            else:
                has_segment = True
            break
        if has_segment:
            return playlist_url
        if not variant:
            return None
        rr = requests.get(variant, headers=STREAM_HEADERS, timeout=12)
        if rr.status_code != 200:
            return None
        text, base = rr.text.lstrip(), variant
    return None

def resolve(cid):
    for domain in STREAM_DOMAINS:
        for attempt in range(2):
            try:
                url = probe_media(f"{domain}/live/{cid}/playlist.m3u8")
            except Exception:
                url = None
            if url:
                return cid, url
            if attempt == 0:
                time.sleep(1.5)
    return cid, None

def attr_al(extinf, ad):
    m = re.search(rf'{ad}="([^"]*)"', extinf, re.I)
    return m.group(1).strip() if m else ""

def yerinde_guncelle(entries):
    if not os.path.exists(HEDEF_DOSYA):
        print(f"❌ {HEDEF_DOSYA} yok"); sys.exit(1)

    satirlar = open(HEDEF_DOSYA, encoding="utf-8", errors="ignore").read().splitlines()
    if len(satirlar) < 50:
        print("❌ Liste kucuk, dokunulmadi"); sys.exit(1)

    # Bloklar: marker satirlari sonraki bloga ait, hicbir satir atilmaz
    header, bloklar, i = [], [], 0
    while i < len(satirlar) and not satirlar[i].lstrip().startswith("#EXTINF"):
        header.append(satirlar[i]); i += 1

    bekleyen = []  # EXTINF oncesi marker/yorum satirlari
    while i < len(satirlar):
        satir = satirlar[i]; i += 1
        if satir.lstrip().startswith("#EXTINF"):
            blok = {"on": bekleyen, "extinf": satir, "ara": [], "url": "", "sonra": []}
            bekleyen = []
            while i < len(satirlar) and not satirlar[i].lstrip().startswith("#EXTINF"):
                s = satirlar[i].strip()
                if s.startswith("# MIRTI68_") and blok["url"]:
                    break  # sonraki blogun markeri
                i += 1
                if not s:
                    continue
                if not blok["url"] and s.startswith("#"):
                    blok["ara"].append(s)
                elif not blok["url"]:
                    blok["url"] = s
                else:
                    blok["sonra"].append(s)  # ikinci URL / EXTVLCOPT korunur
            blok["ad"] = blok["extinf"].rsplit(",", 1)[-1].strip()
            blok["grup"] = attr_al(blok["extinf"], "group-title")
            blok["logo"] = attr_al(blok["extinf"], "tvg-logo")
            bloklar.append(blok)
        else:
            bekleyen.append(satir)
    kuyruk = bekleyen

    eski_sayi = len(bloklar)
    mevcut_grup = {}
    for b in bloklar:
        mevcut_grup.setdefault(grup_anahtar(b["grup"]), b["grup"])

    guncellenen = eklenen = 0
    for ad, grup, tvg_id, url in entries:
        gk = grup_anahtar(grup)
        gercek_grup = mevcut_grup.get(gk, grup)
        bulundu = next((b for b in bloklar
                        if grup_anahtar(b["grup"]) == gk
                        and sadelestir(b["ad"]) == sadelestir(ad)), None)
        if bulundu:
            logo = f' tvg-logo="{bulundu["logo"]}"' if bulundu["logo"] else ""
            bulundu["extinf"] = f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-name="{tvg_id}"{logo} group-title="{gercek_grup}",{ad}'
            bulundu["ara"] = [f"#EXTVLCOPT:http-referrer={STREAM_REFERER}"]
            bulundu["url"] = url
            bulundu["ad"], bulundu["grup"] = ad, gercek_grup
            guncellenen += 1
        else:
            yeni = {"on": [], "ara": [f"#EXTVLCOPT:http-referrer={STREAM_REFERER}"],
                    "url": url, "sonra": [], "ad": ad, "grup": gercek_grup, "logo": "",
                    "extinf": f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-name="{tvg_id}" group-title="{gercek_grup}",{ad}'}
            son = max((idx for idx, b in enumerate(bloklar) if grup_anahtar(b["grup"]) == gk), default=-1)
            if son >= 0:
                bloklar.insert(son + 1, yeni)
                print(f"  + {ad} -> {gercek_grup}")
            else:
                bloklar.append(yeni)
                mevcut_grup[gk] = gercek_grup
                print(f"  ! {ad} -> grup yok, sona: {gercek_grup}")
            eklenen += 1

    if len(bloklar) < eski_sayi:
        print(f"❌ Kanal azaldi {eski_sayi} -> {len(bloklar)}, DOSYAYA DOKUNULMADI")
        sys.exit(1)

    with open(HEDEF_DOSYA, "w", encoding="utf-8") as f:
        for s in header:
            f.write(s + "\n")
        for b in bloklar:
            for s in b["on"]:
                f.write(s + "\n")
            f.write(b["extinf"] + "\n")
            for s in b["ara"]:
                f.write(s + "\n")
            if b["url"]:
                f.write(b["url"] + "\n")
            for s in b["sonra"]:
                f.write(s + "\n")
        for s in kuyruk:
            f.write(s + "\n")

    print(f"✅ Kanal {eski_sayi} -> {len(bloklar)} | Guncellenen: {guncellenen} | Eklenen: {eklenen} | Silinen: 0")

def main():
    print("--- SLCK taraniyor ---")
    try:
        html = fetch_home()
    except Exception as e:
        print(f"❌ Ana sayfa yok: {e}"); sys.exit(1)

    ids = parse_channel_ids(html)
    print(f"✅ {len(ids)} kanal bulundu")
    if not ids:
        sys.exit(1)

    sonuclar = {}
    with ThreadPoolExecutor(max_workers=6) as pool:
        for fut in as_completed({pool.submit(resolve, c): c for c in ids}):
            cid, url = fut.result()
            sonuclar[cid] = url
            print(f"  {'✅' if url else '❌'} {KANALLAR[cid][0]}")

    entries, gorulen = [], set()
    for cid in ids:
        if not sonuclar.get(cid):
            continue
        ad, grup, tvg_id = KANALLAR[cid]
        anahtar = (grup_anahtar(grup), sadelestir(ad))
        if anahtar in gorulen:
            continue
        gorulen.add(anahtar)
        entries.append((ad, grup, tvg_id, sonuclar[cid]))

    if not entries:
        print("❌ CALISAN YAYIN YOK"); sys.exit(1)

    yerinde_guncelle(entries)
    print(f"✅ BITTI {len(entries)} yayin -> {HEDEF_DOSYA}")

if __name__ == "__main__":
    main()
