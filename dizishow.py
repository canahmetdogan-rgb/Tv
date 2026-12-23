#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import re
from urllib.parse import unquote, urljoin
import requests

BASE = "https://www.showtv.com.tr"
HEDEF = "68.m3u"
CIKTI = "dizishow.m3u"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "tr-TR,tr;q=0.9",
    "Referer": BASE + "/",
}

DIZILER = [
    ("SEVDAN BIR ATES", "sevdan-bir-ates"),
    ("KIZILCIK SERBETI", "kizilcik-serbeti"),
    ("MENEKSE", "menekse"),
    ("CEVHER", "cevher"),
]

SESSION = requests.Session()
SESSION.headers.update(HEADERS)


def getir(url: str) -> str:
    try:
        r = SESSION.get(url, timeout=30, allow_redirects=True)
        print(f"    {r.status_code} {len(r.text)} {r.url}")
        if r.status_code != 200:
            return ""
        if "challenge-platform" in r.text or "cf-mitigation" in r.text:
            print("    UYARI: WAF/bot engeli")
            return ""
        return r.text
    except Exception as e:
        print(f"    HATA {url}: {e}")
        return ""


def sitemap_adaylari(slug: str) -> list[str]:
    kok = slug.split("-")[0]
    bulunan: list[str] = []
    for s_url in (
        f"{BASE}/sitemap.xml",
        f"{BASE}/sitemap-series.xml",
        f"{BASE}/diziler",
    ):
        txt = getir(s_url)
        if not txt:
            continue
        locs = re.findall(r"<loc>([^<]+)</loc>|href=[\"']([^\"']+)[\"']", txt, re.I)
        for a, b in locs:
            u = urljoin(BASE, (a or b).strip())
            low = u.lower()
            if slug in low or kok in low:
                if u not in bulunan:
                    bulunan.append(u)
    return bulunan


def bolum_linkleri(slug: str) -> list[tuple[int, str]]:
    adaylar = [
        f"{BASE}/dizi/tum_bolumler/{slug}",
        f"{BASE}/dizi/tum-bolumler/{slug}",
        f"{BASE}/dizi/bolumler/{slug}",
        f"{BASE}/dizi/{slug}/bolumler",
        f"{BASE}/dizi/{slug}",
        f"{BASE}/{slug}",
    ]
    kok = slug.split("-")[0]
    bulunan: dict[tuple[int, str], str] = {}

    for url in adaylar:
        html = getir(url)
        if not html:
            continue
        temiz = unquote(html.replace("\\/", "/").replace("&quot;", '"'))
        aday_linkler = re.findall(
            r"""(?:href|url)["']?\s*[:=]\s*["']([^"']+)["']""", temiz, re.I
        )

        for raw in aday_linkler:
            full = urljoin(BASE, raw)
            low = full.lower()
            if kok not in low:
                continue
            if not any(k in low for k in ("bolum", "fragman", "ozel", "dizi")):
                continue
            sezon_m = re.search(r"sezon[-_](\d+)", low)
            bolum_m = re.search(r"(?:bolum[-_]?(\d+)|(\d+)[-_]?bolum)", low)
            sezon = int(sezon_m.group(1)) if sezon_m else 1
            bolum_raw = (bolum_m.group(1) or bolum_m.group(2)) if bolum_m else None
            if bolum_raw:
                bulunan[(sezon, int(bolum_raw))] = full

        if not bulunan:
            for raw in aday_linkler:
                full = urljoin(BASE, raw)
                low = full.lower()
                if kok in low and ("ilk-bolum" in low or "fragman" in low):
                    bulunan[(1, 1)] = full
                    break

        if bulunan:
            print(f"    Liste tuttu: {url} ({len(bulunan)} link)")
            break

    if not bulunan:
        for u in sitemap_adaylari(slug):
            html = getir(u)
            if not html:
                continue
            temiz = unquote(html.replace("\\/", "/").replace("&quot;", '"'))
            for raw in re.findall(r"""href=["']([^"']+)["']""", temiz, re.I):
                full = urljoin(BASE, raw)
                low = full.lower()
                if kok in low and "bolum" in low:
                    bolum_m = re.search(r"(?:bolum[-_]?(\d+)|(\d+)[-_]?bolum)", low)
                    if bolum_m:
                        no = int(bolum_m.group(1) or bolum_m.group(2))
                        bulunan[(1, no)] = full
            if bulunan:
                print(f"    Sitemap/dizin tuttu: {u} ({len(bulunan)} link)")
                break

    return [(k[1], v) for k, v in sorted(bulunan.items())]


def m3u8_bul(html: str) -> str | None:
    temiz = unquote(html.replace("\\/", "/").replace("\\u002F", "/"))

    # 1) Ciner imzalı (.m3u8?e=...&st=...) öncelikli
    ciner = re.findall(
        r"""https?://vmcdn\.ciner\.com\.tr/[^\s"'<>\\]+\.m3u8(?:\?[^\s"'<>\\]+)?""",
        temiz,
    )
    if ciner:
        ciner = [u.rstrip(".,);") for u in ciner]
        ciner.sort(key=lambda u: ("st=" not in u, "e=" not in u))
        return ciner[0]

    # 2) Genel .m3u8 fallback
    adaylar = re.findall(r"""https?://[^\s"'<>\\]+\.m3u8(?:\?[^\s"'<>\\]+)?""", temiz)
    adaylar = [a.rstrip(".,);") for a in adaylar]
    if not adaylar:
        return None
    adaylar.sort(key=lambda x: ("chunklist" in x, "playlist" not in x and "master" not in x))
    return adaylar[0]


def logo_bul(html: str) -> str:
    m = re.search(
        r"""<meta[^>]+(?:property|name)=["']og:image["'][^>]+content=["']([^"']+)["']"""
        r"""|<meta[^>]+content=["']([^"']+)["'][^>]+(?:property|name)=["']og:image["']""",
        html,
        re.I,
    )
    return (m.group(1) or m.group(2)) if m else ""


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
        cikti.append(s)
        i += 1

    while cikti and not cikti[-1].strip():
        cikti.pop()
    if not cikti or not cikti[0].startswith("#EXTM3U"):
        cikti.insert(0, "#EXTM3U")
    return cikti


def main() -> None:
    tum = []
    gruplar = set()

    for ad, slug in DIZILER:
        grup = f"🔳◆ DİZİ | {ad} ⭕"
        gruplar.add(grup)
        print(f"\n{ad} - {slug}")

        linkler = bolum_linkleri(slug)
        if not linkler:
            print(f"    {ad}: bölüm linki bulunamadı")
            continue

        gelen = 0
        for no, link_url in linkler:
            html = getir(link_url)
            stream = m3u8_bul(html) if html else None
            if not stream:
                print(f"    {no}. Bölüm m3u8 yok: {link_url}")
                continue
            logo = logo_bul(html)
            tum.append(
                f'#EXTINF:-1 tvg-id="{slug}.show" tvg-name="{ad}" '
                f'tvg-logo="{logo}" group-title="{grup}",{ad} - {no}. Bolum\n{stream}'
            )
            gelen += 1
        print(f"    {ad}: {gelen}/{len(linkler)} bölüm yazıldı")

    if not tum:
        print("\nHiç bölüm çıkmadı, dosyalara dokunulmadı.")
        if not os.path.exists(CIKTI):
            with open(CIKTI, "w", encoding="utf-8") as f:
                f.write("#EXTM3U\n")
        return

    with open(CIKTI, "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n" + "\n".join(tum) + "\n")

    eski = open(HEDEF, encoding="utf-8", errors="ignore").read() if os.path.exists(HEDEF) else "#EXTM3U\n"
    temiz = eski_gruplari_temizle(eski, gruplar)
    with open(HEDEF, "w", encoding="utf-8") as f:
        f.write("\n".join(temiz) + "\n" + "\n".join(tum) + "\n")

    print(f"\n✅ {CIKTI} + {HEDEF}: toplam {len(tum)} bölüm")


if __name__ == "__main__":
    main()
