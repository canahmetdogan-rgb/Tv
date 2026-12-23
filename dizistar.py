#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, re
from urllib.parse import unquote, urljoin
import requests

BASE = "https://www.startv.com.tr"
HEDEF = "68.m3u"
CIKTI = "dizistar.m3u"

DIZILER = [
    ("TUZLU KAHVE", "tuzlu-kahve"),
    ("SEVDIGIM SENSIN", "sevdigim-sensin"),
]

S = requests.Session()
S.headers.update({
    "User-Agent": "Mozilla/5.0",
    "Accept-Language": "tr-TR,tr;q=0.9",
})

def cek(url):
    try:
        r = S.get(url, timeout=20)
        return r.text if r.status_code == 200 else ""
    except Exception:
        return ""

def bolumleri_bul(slug):
    html = cek(f"{BASE}/dizi/{slug}/bolumler")
    linkler = {}
    for h in re.findall(r'href="([^"]+bolum[^"]*)"', html):
        if "fragman" in h or "ozet" in h:
            continue
        m = re.search(r"(\d+)-bolum", h)
        if m:
            linkler[int(m.group(1))] = urljoin(BASE, h)
    return sorted(linkler.items())

def m3u8_bul(html):
    text = unquote(html.replace("\\/", "/"))
    m = re.search(r'https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*', text)
    return m.group(0) if m else ""

def logo_bul(html):
    m = re.search(r'og:image["\'][^>]+content=["\']([^"\']+)', html)
    return m.group(1) if m else ""

def eski_grubu_sil(metin, gruplar):
    satirlar = metin.splitlines()
    out, atla = [], False
    for s in satirlar:
        if s.startswith("#EXTINF"):
            atla = any(g in s for g in gruplar)
            if atla:
                continue
        if atla and not s.startswith("#"):
            atla = False
            continue
        out.append(s)
    return "\n".join(out).strip() + "\n"

def main():
    kayitlar, gruplar = [], []
    for ad, slug in DIZILER:
        grup = f"🔳◆ DİZİ | {ad} ⭕"
        gruplar.append(grup)
        for no, url in bolumleri_bul(slug):
            html = cek(url)
            stream = m3u8_bul(html)
            if not stream:
                continue
            logo = logo_bul(html)
            kayitlar.append(
                f'#EXTINF:-1 tvg-id="{slug}.star" tvg-name="{ad}" '
                f'tvg-logo="{logo}" group-title="{grup}",{ad} - {no}. Bolum\n{stream}'
            )

    if not kayitlar:
        print("Hiç m3u8 bulunamadı, dosya güncellenmedi.")
        return

    with open(CIKTI, "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n" + "\n".join(kayitlar) + "\n")

    eski = open(HEDEF, encoding="utf-8", errors="ignore").read() if os.path.exists(HEDEF) else "#EXTM3U\n"
    temiz = eski_grubu_sil(eski, gruplar)
    with open(HEDEF, "w", encoding="utf-8") as f:
        f.write(temiz + "\n".join(kayitlar) + "\n")

    print(f"Tamam: {len(kayitlar)} bölüm yazıldı.")

if __name__ == "__main__":
    main()
