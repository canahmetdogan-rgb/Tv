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
BOS_LIMIT = 5          # Yeni bölüm yoklamada üst üste boş sayfa sınırı
MAX_YENI_ADIM = 200    # Mevcut en yüksek bölümün üzerine en fazla kaç adım yoklasın

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "tr-TR,tr;q=0.9",
    "Referer": BASE + "/",
}

# (Grup Adı, slug, taban_bolum_sayisi) -> 0: sınır yok; >0: en az bu sayıya kadar yoklar, üstünü de otomatik ekler
DIZILER = [
    ("SEVDAN BIR ATES", "sevdan-bir-ates", 15),
    ("KIZILCIK SERBETI", "kizilcik-serbeti", 131),
    ("MENEKSE", "menekse", 12),
    ("CEVHER", "cevher", 0),
]

S = requests.Session()
S.headers.update(HEADERS)


def getir(url: str, log: bool = True) -> str:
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


def bolum_aday_urlleri(slug: str, no: int) -> list[str]:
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


def link_cikart(html: str, kok: str, slug: str, hedef_dict: dict[int, str]) -> None:
    temiz = unquote(html.replace("\\/", "/").replace("\\u002F", "/").replace("&quot;", '"'))
    adaylar = re.findall(
        r"""(?:href|url|canonical|link)["']?\s*[:=]\s*["']([^"'<>]+)["']""",
        temiz,
        re.I,
    )
    for raw in adaylar:
        full = urljoin(BASE, raw.strip())
        low = full.lower()
        if "showtv.com.tr" not in low:
            continue
        if kok not in low and slug not in low:
            continue
        if any(k in low for k in ("fragman", "ozet", "teaser", "galeri", "foto", "haber")):
            continue
        if "ilk-bolum" in low:
            hedef_dict.setdefault(1, full)
            continue
        m = re.search(r"(?:bolum[-_]?(\d+)|(\d+)[-_]?bolum|/(\d+)-bolum(?:/|$|\?))", low)
        if not m:
            continue
        no = int(next(g for g in m.groups() if g is not None))
        if no > 0:
            hedef_dict.setdefault(no, full)


def sitemap_bolumleri(slug: str, kok: str, hedef_dict: dict[int, str]) -> None:
    kuyruk = [
        f"{BASE}/sitemap.xml",
        f"{BASE}/sitemap_index.xml",
        f"{BASE}/sitemap-series.xml",
        f"{BASE}/sitemap-videos.xml",
    ]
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
                if any(k in low for k in ("video", "dizi", "series", "bolum", "show", "2026", "2025", "2024")):
                    kuyruk.append(loc)
                continue
            if (kok in low or slug in low) and "fragman" not in low and "ozet" not in low:
                link_cikart(loc, kok, slug, hedef_dict)


def m3u8_bul(html: str, sayfa_url: str) -> str | None:
    kaynaklar = [html]
    temiz_ilk = unquote(html.replace("\\/", "/").replace("\\u002F", "/"))

    for extra_url in re.findall(
        r"""https?://[^"'<>\s\\]*(?:player|embed|video|stream|config|api)[^"'<>\s\\]*""",
        temiz_ilk,
        re.I,
    )[:3]:
        if extra_url != sayfa_url and any(k in extra_url.lower() for k in ("embed", "player", "config", "json")):
            ek = getir(extra_url, log=False)
            if ek:
                kaynaklar.append(ek)

    for ham in kaynaklar:
        temiz = unquote(ham.replace("\\/", "/").replace("\\u002F", "/"))
        ciner = re.findall(
            r"""https?://vmcdn\.ciner\.com\.tr/[^\s"'<>\\]+\.m3u8(?:\?[^\s"'<>\\]+)?""",
            temiz,
        )
        if ciner:
            ciner = [u.rstrip(".,);") for u in ciner]
            ciner.sort(key=lambda u: ("st=" not in u, "e=" not in u))
            return ciner[0]

        genel = re.findall(r"""https?://[^\s"'<>\\]+\.m3u8(?:\?[^\s"'<>\\]+)?""", temiz)
        if genel:
            genel = [u.rstrip(".,);") for u in genel]
            genel.sort(key=lambda x: ("chunklist" in x, "playlist" not in x and "master" not in x))
            return genel[0]
    return None


def yeni_bolumleri_yokla(slug: str, bulunan: dict[int, str], taban_sinir: int) -> None:
    if not YENI_BOLUM_YOKLA:
        return
    mevcut_max = max(bulunan.keys(), default=0)
    baslangic = max(mevcut_max, taban_sinir) + 1
    bos = 0
    n = baslangic

    while bos < BOS_LIMIT and n <= baslangic + MAX_YENI_ADIM:
        yakalandi = False
        for test_url in bolum_aday_urlleri(slug, n):
            html = getir(test_url, log=False)
            if html and m3u8_bul(html, test_url):
                bulunan[n] = test_url
                print(f"    + Yeni bölüm yakalandı: {slug} {n}. Bolum")
                yakalandi = True
                break
        if yakalandi:
            bos = 0
        else:
            bos += 1
        n += 1


def bolum_linkleri(slug: str, taban_sinir: int) -> list[tuple[int, str]]:
    kok = slug.split("-")[0]
    bulunan: dict[int, str] = {}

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

    if ARA_YOKLAMA and taban_sinir > 0:
        eksikler = [n for n in range(1, taban_sinir + 1) if n not in bulunan]
        if eksikler:
            print(f"    Eksik aday yoklaması ({len(eksikler)} bölüm): {eksikler[:8]}...")
        for n in eksikler:
            for test_url in bolum_aday_urlleri(slug, n):
                if getir(test_url, log=False):
                    bulunan[n] = test_url
                    break

    yeni_bolumleri_yokla(slug, bulunan, taban_sinir)
    return sorted(bulunan.items())


def logo_bul(html: str) -> str:
    m = re.search(
        r"""<meta[^>]+(?:property|name)=["']og:image["'][^>]+content=["']([^"']+)["']"""
        r"""|<meta[^>]+content=["']([^"']+)["'][^>]+(?:property|name)=["']og:image["']""",
        html,
        re.I,
    )
    return (m.group(1) or m.group(2)) if m else ""


def onceki_kayitlari_oku(*dosyalar: str) -> dict[tuple[str, int], tuple[str, str]]:
    """Döndürür: {(grup, bolum_no): (extinf, url)}"""
    kayitlar: dict[tuple[str, int], tuple[str, str]] = {}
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
                    key = (gm.group(1).strip(), int(bm.group(1)))
                    kayitlar.setdefault(key, (ext, url))
    return kayitlar


def eski_gruplari_temizle(icerik: str, gruplar: set[str]) -> list[str]:
    satirlar = icerik.splitlines()
    cikti, i = [], 0
    while i < len(satirlar):
        s = satirlar[i]
        if s.startswith("#EXTINF") and any(f'group-title="{g}"' in s for g in gruplar):
            i += 1
            while i < len(satirlar) and not satirlar[i].startswith("#EXTINF"):
                i += 1
            continue
        cikti.append(
