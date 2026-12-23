#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import requests, re, os
from urllib.parse import urljoin, unquote

BASE = "https://www.showtv.com.tr"
HEDEF = "68.m3u"
CIKTI = "dizishow.m3u"
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36",
     "Accept-Language": "tr-TR,tr;q=0.9"}

DIZILER = [
    ("SEVDAN BIR ATES", "sevdan-bir-ates"),
    ("KIZILCIK SERBETI", "kizilcik-serbeti"),
    ("MENEKSE", "menekse"),
    ("CEVHER", "cevher"),
]

S = requests.Session(); S.headers.update(H)

def getir(url):
    try:
        r = S.get(url, timeout=30)
        print(f"    {r.status_code} {len(r.text)} {r.url}")
        return r.text if r.status_code == 200 else ""
    except Exception as e:
        print(f"    HATA {url} {e}")
        return ""

def bolum_linkleri(slug):
    adaylar = [
        f"{BASE}/dizi/tum_bolumler/{slug}",
        f"{BASE}/dizi/tum-bolumler/{slug}",
        f"{BASE}/dizi/bolumler/{slug}",
        f"{BASE}/dizi/{slug}/bolumler",
        f"{BASE}/dizi/{slug}",
        f"{BASE}/{slug}",
    ]
    bulunan = {}  # bolum_no -> url
    for url in adaylar:
        html = getir(url)
        if not html:
            continue
        html2 = html.replace("\\/", "/").replace("&quot;", '"')
        # href icinde bolum gecen linkler
        for href in re.findall(r'href="([^"]+)"', html2):
            if slug.split("-")[0] not in href:
                continue
            m = re.search(r"bolum[-_](\d+)", href)
            if m and ("tum_bolumler" in href or "bolum" in href):
                bulunan[int(m.group(1))] = urljoin(BASE, href)
        # ilk bolum / fragman ozel durumu
        if not bulunan:
            for href in re.findall(r'href="([^"]+)"', html2):
                if slug.split("-")[0] in href and ("ilk-bolum" in href or "fragman" in href):
                    bulunan[1] = urljoin(BASE, href)
                    break
        if bulunan:
            print(f"    Liste tuttu: {url}")
            break
    return bulunan

def m3u8_bul(html):
    html2 = unquote(html.replace("\\/", "/").replace("\\u002F", "/"))
    adaylar = re.findall(r'https?://[^\s"\'<>\\]+\.m3u8[^\s"\'<>\\]*', html2)
    adaylar = [a.rstrip(".,)") for a in adaylar]
    if not adaylar:
        return None
    # playlist/master olanlari one al, chunklist en sona
    adaylar.sort(key=lambda x: ("chunklist" in x, "playlist" not in x and "master" not in x))
    return adaylar[0]

def logo_bul(html):
    m = re.search(r'property="og:image"\s+content="([^"]+)"', html)
    return m.group(1) if m else ""

def main():
    tum, gruplar = [], []
    for ad, slug in DIZILER:
        grup = f"🔳◆ DİZİ | {ad} ⭕"
        gruplar.append(grup)
        print(f"\n{ad} - {slug}")
        linkler = bolum_linkleri(slug)
        print(f"    Liste: {sorted(linkler)[:5]} ... {sorted(linkler)[-5:] if linkler else []}")
        if not linkler:
            print(f"    {ad} hic bolum gelmedi, grup yazilmadi")
            continue
        gelen = 0
        for no in sorted(linkler):
            html = getir(linkler[no])
            link = m3u8_bul(html) if html else None
            if not link:
                print(f"    {no}. Bolum m3u8 yok: {linkler[no]}")
                continue
            tum.append(
                f'#EXTINF:-1 tvg-id="{slug}.show" tvg-name="{ad}" '
                f'tvg-logo="{logo_bul(html)}" group-title="{grup}",{ad} - {no}. Bolum\n{link}'
            )
            gelen += 1
        print(f"    {ad}: {gelen}/{len(linkler)} bolum yazildi")

    if not tum:
        print("\nHic bolum yok, dosyalara dokunulmadi")
        # commit adimi patlamasin diye bos dosya birak
        if not os.path.exists(CIKTI):
            open(CIKTI, "w", encoding="utf-8").write("#EXTM3U\n")
        return

    open(CIKTI, "w", encoding="utf-8").write("#EXTM3U\n" + "\n".join(tum) + "\n")

    eski = open(HEDEF, encoding="utf-8", errors="ignore").read() if os.path.exists(HEDEF) else "#EXTM3U\n"
    temiz, atla = [], False
    for s in eski.splitlines():
        if s.startswith("#EXTINF"):
            atla = any(f'group-title="{g}"' in s for g in gruplar)
            if atla:
                continue
        if atla and s.startswith("http"):
            atla = False
            continue
        temiz.append(s)
    while temiz and not temiz[-1].strip():
        temiz.pop()
    if not temiz or not temiz[0].startswith("#EXTM3U"):
        temiz.insert(0, "#EXTM3U")
    open(HEDEF, "w", encoding="utf-8").write("\n".join(temiz) + "\n" + "\n".join(tum) + "\n")
    print(f"\n✅ {CIKTI} + {HEDEF} toplam {len(tum)} bolum")

if __name__ == "__main__":
    main()
