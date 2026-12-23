#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import re
from urllib.parse import unquote, urljoin
import requests

BASE = "https://www.startv.com.tr"
HEDEF = "68.m3u"
CIKTI = "dizistar.m3u"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "tr-TR,tr;q=0.9",
    "Referer": BASE + "/",
}

DIZILER = [
    ("TUZLU KAHVE", "tuzlu-kahve"),
    ("SEVDIGIM SENSIN", "sevdigim-sensin"),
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


def bolum_linkleri(slug: str) -> list[tuple[int, str]]:
    adaylar = [
        f"{BASE}/dizi/{slug}/bolumler",
        f"{BASE}/dizi/{slug}/tum-bolumler",
        f"{BASE}/dizi/{slug}",
        f"{BASE}/dizi/bolumler/{slug}",
        f"{BASE}/dizi/tum-bolumler/{slug}",
    ]
    kok = slug.split("-")[0]
    bulunan: dict[tuple[int, str], str] = {}

    for url in adaylar:
        html = getir(url)
        if not html:
            continue
        html2 = unquote(html.replace("\\/", "/").replace("&quot;", '"'))
        hrefs = re.findall(r"""(?:href|url)["']?\s*[:=]\s*["']([^"']+)["']""", html2, re.I)
        ilgili = [h for h in hrefs if kok in h.lower() or "bolum" in h.lower()]
        print(f"    ilgili link: {len(ilgili)} ornek: {ilgili[:3]}")

        for raw in ilgili:
            low = raw.lower()
            if "fragman" in low or "ozet" in low:
                continue
            if kok not in low and "/bolum" not in low:
                continue
            sezon_m = re.search(r"sezon[-_](\d+)", low)
            bolum_m = re.search(r"(\d+)[-_]bolum|bolum[-_](\d+)", low)
            if not bolum_m:
                continue
            sezon = int(sezon_m.group(1)) if sezon_m else 1
            no = int(bolum_m.group(1) or bolum_m.group(2))
            bulunan[(sezon, no)] = urljoin(BASE, raw)

        if bulunan:
            print(f"    Liste tuttu: {url} ({len(bulunan)} link)")
            break

    return [(k[1], v) for k, v in sorted(bulunan.items())]


def m3u8_bul(html: str) -> str | None:
    html2 = unquote(html.replace("\\/", "/").replace("\\u002F", "/"))
    adaylar = re.findall(r"""https?://[^\s"'<>\\]+\.m3u8[^\s"'<>\\]*""", html2)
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
    tum, gruplar = [], set()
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
            link = m3u8_bul(html) if html else None
            if not link:
                print(f"    {no}. Bölüm m3u8 yok: {link_url}")
                continue
            tum.append(
                f'#EXTINF:-1 tvg-id="{slug}.star" tvg-name="{ad}" '
                f'tvg-logo="{logo_bul(html)}" group-title="{grup}",{ad} - {no}. Bolum\n{link}'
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
