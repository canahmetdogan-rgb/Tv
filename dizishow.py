#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import re
from urllib.parse import unquote, urljoin
import requests

BASE = "https://www.showtv.com.tr"
HEDEF = "68.m3u"
CIKTI = "dizishow.m3u"

ESKILERI_KORU = True
ARA_YOKLAMA = True
YENI_BOLUM_YOKLA = True
BOS_LIMIT = 5
MAX_YENI_ADIM = 200

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "tr-TR,tr;q=0.9",
    "Referer": BASE + "/",
}

# (Grup Adi, slug, taban_bolum_sayisi)
DIZILER = [
    ("SEVDAN BIR ATES", "sevdan-bir-ates", 15),
    ("KIZILCIK SERBETI", "kizilcik-serbeti", 131),
    ("MENEKSE", "menekse", 12),
    ("CEVHER", "cevher", 0),
]

S = requests.Session()
S.headers.update(HEADERS)

def getir(url, log=True):
    try:
        r = S.get(url, timeout=25, allow_redirects=True)
        if log:
            print(f"    {r.status_code} {len(r.text)} {r.url}")
        if r.status_code != 200:
            return ""
        low = r.text.lower()
        if "challenge-platform" in low or "cf-mitigation" in low:
            if log:
                print("    UYARI: WAF/bot engeli")
            return ""
        return r.text
    except Exception as e:
        if log:
            print(f"    HATA {url}: {e}")
        return ""

def bolum_aday_urlleri(slug, no):
    if no == 1:
        return [
            f"{BASE}/dizi/{slug}/{slug}-ilk-bolum",
            f"{BASE}/dizi/{slug}/1-bolum",
            f"{BASE}/dizi/{slug}-1-bolum",
            f"{BASE}/{slug}-1-bolum",
        ]
    return [
        f"{BASE}/dizi/{slug}/{no}-bolum",
        f"{BASE}/dizi/{slug}/{slug}-{no}-bolum",
        f"{BASE}/dizi/{slug}-bolum-{no}",
        f"{BASE}/{slug}-{no}-bolum",
    ]

def no_cikart(low):
    if "ilk-bolum" in low:
        return 1
    m = re.search(r"(?:bolum[-_]?(\d+)|(\d+)[-_]?bolum)", low)
    if m:
        return int(m.group(1) or m.group(2))
    return 0

def link_cikart(html, kok, slug, hedef):
    temiz = unquote(html.replace("\\/", "/").replace("\\u002F", "/")
                    .replace("&quot;", '"'))
    adaylar = re.findall(
        r"""(?:href|url|canonical|link)["']?\s*[:=]\s*["']([^"'<>]+)["']""",
        temiz, re.I)
    # hrefsiz gecen yollar da yakalansin
    adaylar += re.findall(r"""["']((?:https?://[^"']*)?/dizi/[^"']*bolum[^"']*)["']""",
                          temiz, re.I)
    for raw in adaylar:
        full = urljoin(BASE, raw.strip())
        low = full.lower()
        if "showtv.com.tr" not in low:
            continue
        if kok not in low and slug not in low:
            continue
        if any(k in low for k in ("fragman", "ozet", "teaser", "galeri", "foto", "haber")):
            continue
        no = no_cikart(low)
        if no > 0:
            hedef.setdefault(no, full)

def sitemap_bolumleri(slug, kok, hedef):
    kuyruk = [f"{BASE}/sitemap.xml", f"{BASE}/sitemap_index.xml",
              f"{BASE}/sitemap-series.xml", f"{BASE}/sitemap-videos.xml"]
    ziyaret = set()
    while kuyruk and len(ziyaret) < 20:
        s_url = kuyruk.pop(0)
        if s_url in ziyaret:
            continue
        ziyaret.add(s_url)
        xml = getir(s_url, log=False)
        if not xml:
            continue
        for loc in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", xml, re.I):
            loc = loc.strip()
            low = loc.lower()
            if low.endswith(".xml"):
                if any(k in low for k in ("video", "dizi", "series", "bolum",
                                          "show", "2026", "2025", "2024")):
                    kuyruk.append(loc)
                continue
            if (kok in low or slug in low) and "fragman" not in low and "ozet" not in low:
                no = no_cikart(low)
                if no > 0:
                    hedef.setdefault(no, loc)

def m3u8_bul(html, sayfa_url):
    kaynaklar = [html]
    temiz_ilk = unquote(html.replace("\\/", "/").replace("\\u002F", "/"))
    for extra in re.findall(
            r"""https?://[^"'<>\s\\]*(?:player|embed|video|stream|config|api)[^"'<>\s\\]*""",
            temiz_ilk, re.I)[:3]:
        if extra != sayfa_url and any(k in extra.lower()
                                      for k in ("embed", "player", "config", "json")):
            ek = getir(extra, log=False)
            if ek:
                kaynaklar.append(ek)
    for ham in kaynaklar:
        temiz = unquote(ham.replace("\\/", "/").replace("\\u002F", "/"))
        ciner = re.findall(
            r"""https?://vmcdn\.ciner\.com\.tr/[^\s"'<>\\]+\.m3u8(?:\?[^\s"'<>\\]+)?""",
            temiz)
        if ciner:
            ciner = [u.rstrip(".,);") for u in ciner]
            ciner.sort(key=lambda u: ("st=" not in u, "e=" not in u))
            return ciner[0]
        genel = re.findall(r"""https?://[^\s"'<>\\]+\.m3u8(?:\?[^\s"'<>\\]+)?""", temiz)
        if genel:
            genel = [u.rstrip(".,);") for u in genel]
            genel.sort(key=lambda x: ("chunklist" in x,
                                      "playlist" not in x and "master" not in x))
            return genel[0]
    return None

def yeni_bolumleri_yokla(slug, bulunan, taban):
    if not YENI_BOLUM_YOKLA:
        return
    baslangic = max(max(bulunan.keys(), default=0), taban) + 1
    bos, n = 0, baslangic
    while bos < BOS_LIMIT and n <= baslangic + MAX_YENI_ADIM:
        yakalandi = False
        for test_url in bolum_aday_urlleri(slug, n):
            html = getir(test_url, log=False)
            if html and m3u8_bul(html, test_url):
                bulunan[n] = test_url
                print(f"    + Yeni bölüm yakalandı: {slug} {n}. Bolum")
                yakalandi = True
                break
        bos = 0 if yakalandi else bos + 1
        n += 1

def bolum_linkleri(slug, taban):
    kok = slug.split("-")[0]
    bulunan = {}
    adaylar = [
        f"{BASE}/dizi/tum_bolumler/{slug}",
        f"{BASE}/dizi/tum-bolumler/{slug}",
        f"{BASE}/dizi/bolumler/{slug}",
        f"{BASE}/dizi/{slug}/bolumler",
        f"{BASE}/dizi/{slug}",
        f"{BASE}/{slug}",
    ]
    genis = list(adaylar)
    for u in adaylar[:4]:
        for p in range(2, 12):
            genis.append(f"{u}?page={p}")
            genis.append(f"{u}?sayfa={p}")
    for url in genis:
        html = getir(url, log=(url in adaylar))
        if not html:
            continue
        onceki = len(bulunan)
        link_cikart(html, kok, slug, bulunan)
        if len(bulunan) > onceki:
            print(f"    +{len(bulunan) - onceki} link <- {url}")
    sitemap_bolumleri(slug, kok, bulunan)
    if ARA_YOKLAMA and taban > 0:
        eksikler = [n for n in range(1, taban + 1) if n not in bulunan]
        if eksikler:
            print(f"    Eksik aday yoklaması ({len(eksikler)} bölüm): {eksikler[:8]}...")
        for n in eksikler:
            for test_url in bolum_aday_urlleri(slug, n):
                html = getir(test_url, log=False)
                if html and m3u8_bul(html, test_url):
                    bulunan[n] = test_url
                    break
    yeni_bolumleri_yokla(slug, bulunan, taban)
    return sorted(bulunan.items())

def logo_bul(html):
    m = re.search(
        r"""<meta[^>]+(?:property|name)=["']og:image["'][^>]+content=["']([^"']+)["']"""
        r"""|<meta[^>]+content=["']([^"']+)["'][^>]+(?:property|name)=["']og:image["']""",
        html, re.I)
    return (m.group(1) or m.group(2)) if m else ""

def onceki_kayitlar(*dosyalar):
    kayitlar = {}
    for dosya in dosyalar:
        if not os.path.exists(dosya):
            continue
        satirlar = open(dosya, encoding="utf-8", errors="ignore").read().splitlines()
        for i in range(len(satirlar) - 1):
            ext, url = satirlar[i], satirlar[i + 1].strip()
            if ext.startswith("#EXTINF") and url.startswith("http"):
                gm = re.search(r'group-title="([^"]*)"', ext)
                bm = re.search(r",\s*.*?-\s*(\d+)\.\s*Bolum", ext, re.I)
                if gm and bm:
                    kayitlar.setdefault((gm.group(1).strip(), int(bm.group(1))),
                                        (ext, url))
    return kayitlar

def eski_gruplari_temizle(icerik, gruplar):
    satirlar = icerik.splitlines()
    cikti, i = [], 0
    while i < len(satirlar):
        s = satirlar[i]
        if s.startswith("#EXTINF") and any(f'group-title="{g}"' in s for g in gruplar):
            i += 1
            while i < len(satirlar) and not satirlar[i].startswith("#EXTINF"):
                i += 1
            continue
        cikti.append(s)
        i += 1
    while cikti and not cikti[-1].strip():
        cikti.pop()
    if not cikti or not cikti[0].startswith("#EXTM3U"):
        cikti.insert(0, "#EXTM3U")
    return cikti

def main():
    onceki = onceki_kayitlar(CIKTI, HEDEF) if ESKILERI_KORU else {}
    kayitlar, gruplar = [], set()
    for ad, slug, taban in DIZILER:
        grup = f"🔳◆ DİZİ | {ad} ⭕"
        gruplar.add(grup)
        print(f"\n{ad} - {slug}")
        bolumler = bolum_linkleri(slug, taban)
        print(f"    Liste: {[n for n, _ in bolumler]}")
        logo = ""
        for no, url in bolumler:
            html = getir(url, log=False)
            stream = m3u8_bul(html, url) if html else None
            if stream:
                logo = logo or logo_bul(html)
                kayitlar.append(
                    f'#EXTINF:-1 tvg-id="{slug}.show" tvg-name="{ad} {no}. Bolum" '
                    f'tvg-logo="{logo}" group-title="{grup}",{ad} - {no}. Bolum\n{stream}')
                print(f"    + {ad} - {no}. Bolum")
            elif (grup, no) in onceki:
                e, u = onceki[(grup, no)]
                kayitlar.append(f"{e}\n{u}")
                print(f"    ~ {ad} - {no}. Bolum (eski kayıt korundu)")
            else:
                print(f"    - {ad} - {no}. Bolum (m3u8 yok) {url}")
    if not kayitlar:
        print("Hiç m3u8 bulunamadı, dosya güncellenmedi.")
        return
    open(CIKTI, "w", encoding="utf-8").write("#EXTM3U\n" + "\n".join(kayitlar) + "\n")
    eski = open(HEDEF, encoding="utf-8", errors="ignore").read() \
        if os.path.exists(HEDEF) else "#EXTM3U\n"
    temiz = eski_gruplari_temizle(eski, gruplar)
    open(HEDEF, "w", encoding="utf-8").write(
        "\n".join(temiz) + "\n" + "\n".join(kayitlar) + "\n")
    print(f"\n✅ {CIKTI} + {HEDEF} | {len(kayitlar)} bölüm")

if __name__ == "__main__":
    main()
