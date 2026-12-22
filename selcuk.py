# -*- coding: utf-8 -*-
import re
import sys
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin, urlparse

import requests
import urllib3
import warnings

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
warnings.filterwarnings("ignore")

HOME_URL = "https://www.selcuksportshdfe44b96fcb.xyz/"
HEDEF_DOSYA = "68.m3u"
LOGO_URL = "https://raw.githubusercontent.com/canahmetdogan-rgb/Tv/refs/heads/main/logo/selcukbein.png"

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
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9]+", " ", s)).strip()

def grup_anahtar(s):
    return re.sub(r"\s+", " ", (s or "").strip()).upper()

def selcuk_url_mi(url):
    """URL baslangici selcuk domaini mi? Domain degisse de yakalar."""
    url = (url or "").strip()
    if any(url.startswith(d) for d in STREAM_DOMAINS):
        return True
    p = urlparse(url)
    # ...click/live/selcuk... kalibi
    return p.netloc.endswith(".click") and "/live/selcuk" in p.path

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
    if r.status_code != 200 or not r.text.lstrip().startswith("#EXTM3U"):
        return None
    base, text = playlist_url, r.text.lstrip()
    for _ in range(3):
        variant, segment = None, False
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            url = urljoin(base, line)
            if ".m3u8" in url:
                variant = url
            else:
                segment = True
            break
        if segment:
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

def blok_url(blok):
    for s in blok["govde"]:
        if s.strip().startswith(("http://", "https://")):
            return s.strip()
    return ""

def guncelle_veya_ekle(entries):
    if not os.path.exists(HEDEF_DOSYA):
        print(f"❌ {HEDEF_DOSYA} yok"); sys.exit(1)
    satirlar = open(HEDEF_DOSYA, encoding="utf-8", errors="ignore").read().splitlines()
    if len(satirlar) < 50:
        print("❌ Liste kucuk, dokunulmadi"); sys.exit(1)

    header, bloklar, i = [], [], 0
    while i < len(satirlar) and not satirlar[i].lstrip().startswith("#EXTINF"):
        header.append(satirlar[i]); i += 1
    bekleyen = []
    while i < len(satirlar):
        satir = satirlar[i]; i += 1
        if not satir.lstrip().startswith("#EXTINF"):
            bekleyen.append(satir); continue
        blok = {"on": bekleyen, "extinf": satir, "govde": []}
        bekleyen = []
        while i < len(satirlar) and not satirlar[i].lstrip().startswith("#EXTINF"):
            if satirlar[i].strip().startswith("# MIRTI68_") and blok["govde"]:
                break
            blok["govde"].append(satirlar[i]); i += 1
        blok["ad"] = satir.rsplit(",", 1)[-1].strip()
        blok["grup"] = attr_al(satir, "group-title")
        blok["logo"] = attr_al(satir, "tvg-logo")
        bloklar.append(blok)
    kuyruk = bekleyen
    eski_sayi = len(bloklar)

    mevcut_grup = {}
    for b in bloklar:
        mevcut_grup.setdefault(grup_anahtar(b["grup"]), b["grup"])

    guncellenen = eklenen = 0
    for ad, grup, tvg_id, url in entries:
        gk = grup_anahtar(grup)
        gercek_grup = mevcut_grup.get(gk, grup)
        ayni_ad = [b for b in bloklar
                   if grup_anahtar(b["grup"]) == gk
                   and sadelestir(b["ad"]) == sadelestir(ad)]

        # URL baslangici selcuk olan kayit varsa SADECE onu guncelle
        kendi = next((b for b in ayni_ad if selcuk_url_mi(blok_url(b))), None)

        if kendi:
            if blok_url(kendi) == url and kendi["logo"] == LOGO_URL:
                print(f"  = {ad} URL ve logo ayni, dokunulmadi")
                continue
            kendi["extinf"] = f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-name="{tvg_id}" tvg-logo="{LOGO_URL}" group-title="{gercek_grup}",{ad}'
            kendi["govde"] = [f"#EXTVLCOPT:http-referrer={STREAM_REFERER}", url]
            kendi["logo"] = LOGO_URL
            print(f"  ~ {ad} URL/logo guncellendi (selcuk kaydi)")
            guncellenen += 1
            continue

        # Selcuk kaydi yok: ayni ad baska kaynaktansa ona dokunma, yeni ekle
        if ayni_ad:
            print(f"  + {ad} baska kaynakta var ({blok_url(ayni_ad[0])[:45]}...), yedek olarak eklendi")
        yeni = {
            "on": [],
            "extinf": f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-name="{tvg_id}" tvg-logo="{LOGO_URL}" group-title="{gercek_grup}",{ad}',
            "govde": [f"#EXTVLCOPT:http-referrer={STREAM_REFERER}", url],
            "ad": ad, "grup": gercek_grup, "logo": LOGO_URL,
        }
        son = max((idx for idx, b in enumerate(bloklar)
                   if grup_anahtar(b["grup"]) == gk), default=-1)
        if son >= 0:
            bloklar.insert(son + 1, yeni)
        else:
            bloklar.append(yeni)
            mevcut_grup[gk] = gercek_grup
        eklenen += 1

    print(f"Kanal {eski_sayi} -> {len(bloklar)} | Guncellenen: {guncellenen} | Eklenen: {eklenen}")
    if not guncellenen and not eklenen:
        print("✅ Degisiklik yok, DOSYA YAZILMADI")
        return
    if len(bloklar) != eski_sayi + eklenen:
        print("❌ Sayi tutmadi, DOSYAYA DOKUNULMADI"); sys.exit(1)

    with open(HEDEF_DOSYA, "w", encoding="utf-8") as f:
        for s in header:
            f.write(s + "\n")
        for b in bloklar:
            for s in b["on"]:
                f.write(s + "\n")
            f.write(b["extinf"] + "\n")
            for s in b["govde"]:
                f.write(s + "\n")
        for s in kuyruk:
            f.write(s + "\n")
    print("✅ Liste yazildi")

def main():
    print("--- SLCK: URL baslangicina gore guncelle/ekle ---")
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
    guncelle_veya_ekle(entries)

if __name__ == "__main__":
    main()
