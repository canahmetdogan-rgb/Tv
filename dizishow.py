#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import re
from urllib.parse import unquote, urljoin
import requests

BASE = "https://www.showtv.com.tr"
HEDEF = "68.m3u"
CIKTI = "dizishow.m3u"
ESKILERI_KORU = True  # Yeni taramada düşen bölüm olursa eskisini kaybetmemek için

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


def link_cikart(html: str, kok: str, slug: str, hedef_dict: dict[tuple[int, int], str]) -> None:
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
        if not any(k in low for k in ("bolum", "blm", "izle", "video", "dizi")):
            continue

        sezon_m = re.search(r"(?:sezon|season)[-_/]?(\d+)", low)
        bolum_m = re.search(
            r"(?:bolum|blm)[-_/]?(\d+)|(\d+)[-_](?:bolum|blm)|/(\d+)-bolum",
            low,
        )
        if not bolum_m:
            continue
        sezon = int(sezon_m.group(1)) if sezon_m else 1
        no = int(next(g for g in bolum_m.groups() if g is not None))
        key = (sezon, no)
        if key not in hedef_dict:
            hedef_dict[key] = full


def sitemap_bolumleri(slug: str, kok: str, hedef_dict: dict[tuple[int, int], str]) -> None:
    sitemap_adaylari = [
        f"{BASE}/sitemap.xml",
        f"{BASE}/sitemap_index.xml",
        f"{BASE}/sitemap-series.xml",
        f"{BASE}/sitemap-videos.xml",
    ]
    ziyaret = set()
    kuyruk = list(sitemap_adaylari)

    while kuyruk and len(ziyaret) < 15:
        s_url = kuyruk.pop(0)
        if s_url in ziyaret:
            continue
        ziyaret.add(s_url)
        xml = getir(s_url)
        if not xml:
            continue
        locs = [u.strip() for u in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", xml, re.I)]
        for loc in locs:
            low = loc.lower()
            if low.endswith(".xml"):
                if any(k in low for k in ("video", "dizi", "series", "bolum", "show", "2026", "2025")):
                    kuyruk.append(loc)
                continue
            if kok in low or slug in low:
                if any(k in low for k in ("bolum", "blm", "izle", "video")):
                    if "fragman" not in low and "ozet" not in low:
                        bolum_m = re.search(r"(?:bolum|blm)[-_/]?(\d+)|(\d+)[-_](?:bolum|blm)", low)
                        no = int(next(g for g in bolum_m.groups() if g is not None)) if bolum_m else 0
                        if no > 0 and (1, no) not in hedef_dict:
                            hedef_dict[(1, no)] = loc


def bolum_linkleri(slug: str) -> list[tuple[int, int, str]]:
    kok = slug.split("-")[0]
    bulunan: dict[tuple[int, int], str] = {}

    adaylar = [
        f"{BASE}/dizi/tum_bolumler/{slug}",
        f"{BASE}/dizi/tum-bolumler/{slug}",
        f"{BASE}/dizi/bolumler/{slug}",
        f"{BASE}/dizi/{slug}/bolumler",
        f"{BASE}/dizi/{slug}",
        f"{BASE}/{slug}",
    ]

    # Sayfalı listeler için ilk birkaç sayfa
    genis_adaylar = list(adaylar)
    for base_u in adaylar[:4]:
        for p in (2, 3, 4, 5):
            genis_adaylar.append(f"{base_u}?page={p}")
            genis_adaylar.append(f"{base_u}?sayfa={p}")

    for url in genis_adaylar:
        html = getir(url)
        if not html:
            continue
        onceki = len(bulunan)
        link_cikart(html, kok, slug, bulunan)
        if len(bulunan) > onceki:
            print(f"    +{len(bulunan) - onceki} link <- {url}")

    if len(bulunan) < 5:
        sitemap_bolumleri(slug, kok, bulunan)

    return [(s, n, u) for (s, n), u in sorted(bulunan.items())]


def m3u8_bul(html: str, sayfa_url: str) -> str | None:
    kaynaklar = [html]

    # Sayfa içindeki olası embed/iframe veya player JSON endpoint'leri
    temiz_ilk = unquote(html.replace("\\/", "/").replace("\\u002F", "/"))
    for extra_url in re.findall(
        r"""https?://[^"'<>\s\\]*(?:player|embed|video|stream|config|api)[^"'<>\s\\]*""",
        temiz_ilk,
        re.I,
    )[:3]:
        if extra_url != sayfa_url and any(ext in extra_url.lower() for ext in ("embed", "player", "config", "json")):
            ek = getir(extra_url)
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

        adaylar = re.findall(r"""https?://[^\s"'<>\\]+\.m3u8(?:\?[^\s"'<>\\]+)?""", temiz)
        if adaylar:
            adaylar = [u.rstrip(".,);") for u in adaylar]
            adaylar.sort(key=lambda x: ("chunklist" in x, "playlist" not in x and "master" not in x))
            return adaylar[0]

    return None


def logo_bul(html: str) -> str:
    m = re.search(
        r"""<meta[^>]+(?:property|name)=["']og:image["'][^>]+content=["']([^"']+)["']"""
        r"""|<meta[^>]+content=["']([^"']+)["'][^>]+(?:property|name)=["']og:image["']""",
        html,
        re.I,
    )
    return (m.group(1) or m.group(2)) if m else ""


def onceki_kayitlari_oku(dosya: str) -> dict[str, tuple[str, str]]:
    """Döndürür: {extinf_satiri: (extinf, url)}"""
    if not os.path.exists(dosya):
        return {}
    satirlar = open(dosya, encoding="utf-8", errors="ignore").read().splitlines()
    kayitlar = {}
    for i in range(len(satirlar) - 1):
        if satirlar[i].startswith("#EXTINF") and satirlar[i + 1].startswith("http"):
            m = re.search(r",(.+)$", satirlar[i])
            anahtar = m.group(1).strip() if m else satirlar[i]
            kayitlar[anahtar] = (satirlar[i], satirlar[i + 1].strip())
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
        cikti.append(s)
        i += 1

    while cikti and not cikti[-1].strip():
        cikti.pop()
    if not cikti or not cikti[0].startswith("#EXTM3U"):
        cikti.insert(0, "#EXTM3U")
    return cikti


def main() -> None:
    onceki = onceki_kayitlari_oku(CIKTI) if ESKILERI_KORU else {}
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
        for sezon, no, link_url in linkler:
            baslik = f"{ad} - {no}. Bolum" if sezon == 1 else f"{ad} - S{sezon}E{no}"
            html = getir(link_url)
            stream = m3u8_bul(html, link_url) if html else None

            if stream:
                logo = logo_bul(html)
                extinf = (
                    f'#EXTINF:-1 tvg-id="{slug}.show" tvg-name="{ad}" '
                    f'tvg-logo="{logo}" group-title="{grup}",{baslik}'
                )
                tum.append(f"{extinf}\n{stream}")
                gelen += 1
            elif ESKILERI_KORU and baslik in onceki:
                old_ext, old_url = onceki[baslik]
                tum.append(f"{old_ext}\n{old_url}")
                print(f"    {baslik}: yeni m3u8 yok, önceki kayıt korundu")
            else:
                print(f"    {baslik}: m3u8 yok ({link_url})")

        print(f"    {ad}: {gelen}/{len(linkler)} yeni bölüm yazıldı")

    if not tum:
        print("\nHiç bölüm çıkmadı, dosyalara dokunulmadı.")
        return

    with open(CIKTI, "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n" + "\n".join(tum) + "\n")

    eski = open(HEDEF, encoding="utf-8", errors="ignore").read() if os.path.exists(HEDEF) else "#EXTM3U\n"
    temiz = eski_gruplari_temizle(eski, gruplar)
    with open(HEDEF, "w", encoding="utf-8") as f:
        f.write("\n".join(temiz) + "\n" + "\n".join(tum) + "\n")

    print(f"\n✅ {CIKTI} + {HEDEF}: toplam {len(tum)} kayıt")


if __name__ == "__main__":
    main()
