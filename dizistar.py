#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, re
from urllib.parse import unquote, urljoin
import requests

BASE = "https://www.startv.com.tr"
HEDEF = "68.m3u"
CIKTI = "dizistar.m3u"

# İsteğe bağlı: oynatıcının döndürdüğü JSON/embed endpoint şablonu varsa buraya ekle
# Örn: "https://www.startv.com.tr/api/video?url={url}"
PLAYER_API_TEMPLATE = os.environ.get("STARTV_PLAYER_API", "").strip()

DIZILER = [
    ("TUZLU KAHVE", "tuzlu-kahve"),
    ("SEVDIGIM SENSIN", "sevdigim-sensin"),
]

S = requests.Session()
S.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36",
    "Accept-Language": "tr-TR,tr;q=0.9",
    "Referer": BASE + "/",
})

def cek(url):
    try:
        r = S.get(url, timeout=20, allow_redirects=True)
        return r.text if r.status_code == 200 else ""
    except Exception:
        return ""

def bolumleri_bul(slug):
    html = cek(f"{BASE}/dizi/{slug}/bolumler")
    linkler = {}
    for h in re.findall(r'href=["\']([^"\']*bolum[^"\']*)["\']', html, re.I):
        low = h.lower()
        if "fragman" in low or "ozet" in low:
            continue
        m = re.search(r"(\d+)-bolum", low)
        if m:
            linkler[int(m.group(1))] = urljoin(BASE, h)
    return sorted(linkler.items())

def m3u8_bul(html, sayfa_url=""):
    kaynaklar = [html]
    if PLAYER_API_TEMPLATE and sayfa_url:
        extra = cek(PLAYER_API_TEMPLATE.format(url=sayfa_url))
        if extra:
            kaynaklar.append(extra)

    for ham in kaynaklar:
        text = unquote(ham.replace("\\/", "/").replace("\\u002F", "/"))
        # Önce MNCDN imzalı playlist.m3u8?st=...&e=...
        m = re.search(
            r'https?://[^\s"\'<>\\]*mncdn\.com/[^\s"\'<>\\]*playlist\.m3u8(?:\?[^\s"\'<>\\]+)?',
            text,
            re.I,
        )
        if m:
            return m.group(0).rstrip(".,);")
        m = re.search(r'https?://[^\s"\'<>\\]+\.m3u8(?:\?[^\s"\'<>\\]*)?', text, re.I)
        if m:
            return m.group(0).rstrip(".,);")
    return ""

def logo_bul(html):
    m = re.search(
        r'<meta[^>]+(?:property|name)=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']'
        r'|<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']og:image["\']',
        html,
        re.I,
    )
    return (m.group(1) or m.group(2)) if m else ""

def eski_grubu_sil(metin, gruplar):
    satirlar = metin.splitlines()
    out, i = [], 0
    while i < len(satirlar):
        s = satirlar[i]
        if s.startswith("#EXTINF") and any(g in s for g in gruplar):
            i += 1
            while i < len(satirlar) and not satirlar[i].startswith("#EXTINF"):
                i += 1
            continue
        out.append(s)
        i += 1
    return "\n".join(out).strip() + "\n"

def main():
    kayitlar, gruplar = [], []
    for ad, slug in DIZILER:
        grup = f"🔳◆ DİZİ | {ad} ⭕"
        gruplar.append(grup)
        for no, url in bolumleri_bul(slug):
            html = cek(url)
            stream = m3u8_bul(html, url)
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
        f.write(temiz + "\n" + "\n".join(kayitlar) + "\n")

    print(f"Tamam: {len(kayitlar)} bölüm yazıldı.")

if __name__ == "__main__":
    main()
