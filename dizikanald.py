#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import html
import os
import re
import time
from urllib.parse import urljoin
import requests

BASE = "https://www.kanald.com.tr"
HEDEF = "dizikanald.m3u"
ANA = "68.m3u"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
BEKLEME = 0.2

DIZILER = [
    ("Uzak Sehir", "uzak-sehir"),
    ("Guller ve Gunahlar", "guller-ve-gunahlar"),
    ("Haysiyet", "haysiyet"),
    ("Karakuyu", "karakuyu"),
    ("Susuz Yaz", "susuz-yaz"),
    ("Daha 17", "daha-17"),
]

S = requests.Session()
S.headers.update({"User-Agent": UA, "Accept-Language": "tr-TR,tr;q=0.9", "Referer": f"{BASE}/"})


def cek(url: str) -> str:
    try:
        r = S.get(url, timeout=20, allow_redirects=True)
        return r.text if r.status_code == 200 else ""
    except Exception as e:
        print(f"    Hata ({url}): {e}")
        return ""


def temiz_url(u: str) -> str:
    u = html.unescape(u).strip().replace("\\/", "/").replace("\\u002F", "/")
    if u.startswith("//"):
        return "https:" + u
    if u.startswith("/"):
        return BASE + u
    return u


def get_logo(slug: str) -> str:
    text = html.unescape(cek(f"{BASE}/{slug}"))
    if not text:
        return ""
    for pat in [
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
        r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
    ]:
        m = re.search(pat, text, re.I)
        if m:
            return temiz_url(m.group(1))
    return ""


def sayfadan_bolum_no(text: str):
    for pat in [
        r'(\d+)\.\s*B[öo]l[üu]m',
        r'property=["\']og:title["\'][^>]+content=["\'][^"\']*?(\d+)\.\s*B[öo]l[üu]m',
    ]:
        m = re.search(pat, text, re.I)
        if m:
            return int(m.group(1))
    return None


def get_real_m3u8(bolum_url: str):
    if "fragman" in bolum_url.lower():
        return None
    text = html.unescape(cek(bolum_url)).replace("\\/", "/").replace("\\u002F", "/")
    if not text:
        return None

    m = re.search(r'https?://[^\s"\'<>\\]*duhnet\.tv/[^\s"\'<>\\]+\.m3u8(?:\?[^\s"\'<>\\]*)?', text, re.I)
    if m:
        return m.group(0).rstrip(".,);")

    m2 = re.search(r'<link[^>]+itemprop=["\']embedURL["\'][^>]+href=["\']([^"\']+)["\']', text, re.I)
    if m2:
        embed_html = html.unescape(cek(temiz_url(m2.group(1)))).replace("\\/", "/")
        m3 = re.search(r'https?://[^\s"\'<>\\]+\.m3u8(?:\?[^\s"\'<>\\]*)?', embed_html, re.I)
        if m3:
            return m3.group(0).rstrip(".,);")

    m4 = re.search(r'https?://[^\s"\'<>\\]+\.m3u8(?:\?[^\s"\'<>\\]*)?', text, re.I)
    if m4 and "fragman" not in m4.group(0).lower():
        return m4.group(0).rstrip(".,);")
    return None


def aday_url(slug: str, n: int) -> list[str]:
    if n == 1:
        return [
            f"{BASE}/{slug}/bolumler/{slug}-ilk-bolum",
            f"{BASE}/{slug}/bolumler/{slug}-1-bolum",
            f"{BASE}/{slug}-ilk-bolum",
            f"{BASE}/{slug}-1-bolum",
        ]
    return [
        f"{BASE}/{slug}/bolumler/{slug}-{n}-bolum",
        f"{BASE}/{slug}-{n}-bolum",
    ]


def bolum_gecerli_mi(slug: str, n: int, url: str) -> bool:
    try:
        r = S.get(url, timeout=15, allow_redirects=True)
        if r.status_code != 200:
            return False
        low = r.text.replace("\\/", "/").lower()
        if "duhnet.tv" in low or ".m3u8" in low or "embedurl" in low:
            return True
        return sayfadan_bolum_no(html.unescape(r.text)) == n
    except Exception:
        return False


def sitemap_ekle(slug: str, found: dict[int, str]) -> None:
    xml = cek(f"{BASE}/sitemap.xml")
    if not xml:
        return
    sitemaps = [u.strip() for u in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", xml, re.I) if "video" in u.lower() or "dizi" in u.lower() or "bolum" in u.lower()]
    for sm in sitemaps[:6]:
        sub = cek(sm)
        for loc in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", sub, re.I):
            low = loc.lower()
            if slug in low and "bolum" in low and "fragman" not in low:
                m = re.search(r"(\d+)-bolum", low)
                if m:
                    found.setdefault(int(m.group(1)), loc.strip())


def get_episodes(slug: str) -> list[tuple[int, str]]:
    found: dict[int, str] = {}

    for ilk_url in aday_url(slug, 1):
        if bolum_gecerli_mi(slug, 1, ilk_url):
            found[1] = ilk_url
            break

    son_no = None
    for son_url in [f"{BASE}/{slug}/bolumler/{slug}-son-bolum", f"{BASE}/{slug}-son-bolum"]:
        txt = cek(son_url)
        if txt:
            no = sayfadan_bolum_no(html.unescape(txt))
            if no and no > 1:
                son_no = no
                found[no] = son_url
                break

    liste_urls = [f"{BASE}/{slug}", f"{BASE}/{slug}/bolumler"]
    for sezon in range(1, 7):
        liste_urls.append(f"{BASE}/{slug}/bolumler?activeSeasonNumber={sezon}&seasonCount=6")
    for p in range(2, 16):
        liste_urls.append(f"{BASE}/{slug}/bolumler?page={p}")

    pat = re.compile(
        rf'(?:https?://www\.kanald\.com\.tr)?/(?:{re.escape(slug)}/bolumler/)?{re.escape(slug)}-(?:(\d+)-bolum([a-z0-9\-]*)|(ilk)-bolum)',
        re.I,
    )
    for url in liste_urls:
        txt = cek(url)
        if not txt:
            continue
        text = html.unescape(txt).replace("\\/", "/")
        for m in pat.finditer(text):
            full_match, num, sonek, ilk = m.group(0), m.group(1), m.group(2) or "", m.group(3)
            prefix = f"{BASE}/{slug}/bolumler/" if "/bolumler/" in full_match else f"{BASE}/"
            if ilk:
                found.setdefault(1, f"{prefix}{slug}-ilk-bolum")
            elif num:
                n = int(num)
                if 1 <= n <= 500 and not any(k in sonek.lower() for k in ("fragman", "sahne", "ozet", "foto")):
                    found.setdefault(n, urljoin(BASE, f"{prefix}{slug}-{n}-bolum{sonek}"))
        time.sleep(BEKLEME)

    if len(found) < 3:
        sitemap_ekle(slug, found)

    ust = max([son_no or 0] + list(found.keys()) + [1])
    for n in range(1, ust + 1):
        if n in found:
            continue
        for test_url in aday_url(slug, n):
            if bolum_gecerli_mi(slug, n, test_url):
                found[n] = test_url
                break
        time.sleep(BEKLEME)

    eps = sorted(found.items())
    if eps:
        print(f"    {len(eps)} bolum bulundu: {eps[0][0]} ... {eps[-1][0]}")
    return eps


def onceki_kayitlari_oku(dosya: str) -> dict[str, list[str]]:
    if not os.path.exists(dosya):
        return {}
    satirlar = open(dosya, encoding="utf-8", errors="ignore").read().splitlines()
    gruplar: dict[str, list[str]] = {}
    i = 0
    while i < len(satirlar) - 1:
        if satirlar[i].startswith("#EXTINF") and satirlar[i + 1].startswith("http"):
            m = re.search(r'group-title="([^"]*)"', satirlar[i])
            g = m.group(1) if m else ""
            gruplar.setdefault(g, []).extend([satirlar[i], satirlar[i + 1]])
            i += 2
        else:
            i += 1
    return gruplar


def ana_listeye_ekle(yeni_gruplar: dict[str, list[str]]) -> None:
    eski = open(ANA, encoding="utf-8", errors="ignore").read().splitlines() if os.path.exists(ANA) else ["#EXTM3U"]
    if not eski or not eski[0].startswith("#EXTM3U"):
        eski = ["#EXTM3U"] + [s for s in eski if s.strip()]

    cikti = [eski[0]]
    i = 1
    while i < len(eski):
        satir = eski[i]
        if satir.startswith("#EXTINF"):
            m = re.search(r'group-title="([^"]*)"', satir)
            if m and m.group(1) in yeni_gruplar:
                i += 1
                while i < len(eski) and not eski[i].startswith("#EXTINF"):
                    i += 1
                continue
        cikti.append(satir)
        i += 1

    for satirlar in yeni_gruplar.values():
        cikti.extend(satirlar)

    with open(ANA, "w", encoding="utf-8") as f:
        f.write("\n".join(cikti) + "\n")


def main() -> None:
    onceki = onceki_kayitlari_oku(HEDEF)
    yeni_gruplar: dict[str, list[str]] = {}
    toplam = 0

    for idx, (isim, slug) in enumerate(DIZILER, 1):
        isim_u = html.unescape(isim).strip().upper()
        grup = f"🔳◆ DİZİ | {isim_u} ⭕"
        print(f"\n[{idx}/{len(DIZILER)}] {isim_u} - {slug}")
        logo = get_logo(slug)
        satirlar: list[str] = []

        for ep_num, ep_url in get_episodes(slug):
            video = get_real_m3u8(ep_url)
            if video:
                satirlar.append(
                    f'#EXTINF:-1 tvg-id="{slug}.kanald" tvg-name="{isim_u} {ep_num}. Bolum" '
                    f'tvg-logo="{logo}" group-title="{grup}",{isim_u} - {ep_num}. Bolum'
                )
                satirlar.append(video)
            time.sleep(BEKLEME)

        if satirlar:
            yeni_gruplar[grup] = satirlar
            toplam += len(satirlar) // 2
        elif grup in onceki:
            yeni_gruplar[grup] = onceki[grup]
            print(f"    Yeni bolum cikmadi, {HEDEF} icindeki onceki {grup} kaydi korundu")

    if not yeni_gruplar:
        print("Hic kayit yok, dosyalar guncellenmedi.")
        return

    with open(HEDEF, "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for satirlar in yeni_gruplar.values():
            f.write("\n".join(satirlar) + "\n")

    ana_listeye_ekle(yeni_gruplar)
    print(f"\n✅ {HEDEF} + {ANA} guncellendi! {len(yeni_gruplar)} grup, toplam {toplam} yeni bolum")


if __name__ == "__main__":
    main()
