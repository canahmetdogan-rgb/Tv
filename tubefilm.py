
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ==========================================================
# TUBEFILM.PY - MIRTI68
# YouTube Film Toplayici
# Cikti:
#   tubefilm.m3u
#   tubefilm_epg.xml
#   tubefilm_hata.txt
#   68.m3u
# ==========================================================

import os
import re
import html
import shutil
import subprocess
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed

GIRIS = "streams_film.txt"
HEDEF = "68.m3u"
CIKTI = "tubefilm.m3u"
EPG = "tubefilm_epg.xml"
HATA = "tubefilm_hata.txt"

GRUP = "🔳◆ FİLM | YOUTUBE"

MIN_SURE = 1200
MAX_VIDEO = 100
PARALEL = 3

COOKIES = os.path.abspath("cookies.txt")

# Deno kontrolü
DENO = shutil.which("deno")

# yt-dlp kontrolü
YTDLP = shutil.which("yt-dlp")

if not YTDLP:
    print("HATA: yt-dlp bulunamadi!")
    raise SystemExit(1)


def temiz_id(ad):
    ad = ad.lower()
    ceviri = {
        "ı": "i", "ş": "s", "ğ": "g",
        "ü": "u", "ö": "o", "ç": "c"
    }
    for a, b in ceviri.items():
        ad = ad.replace(a, b)

    return re.sub(r"[^a-z0-9]+", "", ad) + ".youtube"


def norm(s):
    s = s.upper()
    ceviri = {
        "İ": "I", "ı": "I", "Ş": "S",
        "Ğ": "G", "Ü": "U", "Ö": "O",
        "Ç": "C"
    }
    for a, b in ceviri.items():
        s = s.replace(a, b)

    return re.sub(r"\s+", " ", s).strip()


def buyuk(s):
    ceviri = {
        "i": "İ", "ı": "I", "ş": "Ş",
        "ğ": "Ğ", "ü": "Ü", "ö": "Ö",
        "ç": "Ç"
    }
    for a, b in ceviri.items():
        s = s.replace(a, b)

    return s.upper()


def yt(args, timeout=120):
    cmd = [
        YTDLP,
        "--ignore-config",
        "--no-warnings",
        "--no-check-formats",
        "--force-ipv4"
    ]

    if os.path.isfile(COOKIES) and os.path.getsize(COOKIES) > 100:
        cmd += ["--cookies", COOKIES]

    if DENO:
        cmd += [
            "--js-runtimes", "deno",
            "--remote-components", "ejs:github"
        ]

    cmd += args

    try:
        r = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout
        )
        return r.stdout.strip(), r.stderr.strip()

    except subprocess.TimeoutExpired:
        return "", "ZAMAN ASIMI"

    except Exception as e:
        return "", str(e)


def hata_yaz(mesaj):
    with open(HATA, "a", encoding="utf-8") as f:
        f.write(mesaj + "\n")


def videolari_listele(url):

    # Tek video
    m = re.search(r"(?:watch\?v=|youtu\.be/)([\w-]{11})", url)

    if m and "list=" not in url:
        vid = m.group(1)

        out, err = yt([
            "--skip-download",
            "--no-playlist",
            "--dump-single-json",
            url
        ], timeout=90)

        import json

        try:
            bilgi = json.loads(out)
            sure = int(bilgi.get("duration") or 0)

            if sure and sure < MIN_SURE:
                return []

            baslik = bilgi.get("title", "")
            logo = bilgi.get("thumbnail") or (
                f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
            )

            return [(url, baslik, logo)]

        except Exception:
            hata_yaz(f"VIDEO BILGISI ALINAMADI: {url} | {err[-300:]}")
            return [(url, "", f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg")]

    # Kanal
    if "/@" in url and not any(
        x in url for x in ("/videos", "/streams", "/playlists")
    ):
        url = url.rstrip("/") + "/videos"

    out, err = yt([
        "--flat-playlist",
        "--dump-json",
        "--playlist-end", str(MAX_VIDEO),
        url
    ], timeout=240)

    import json

    liste = []

    for satir in out.splitlines():
        try:
            bilgi = json.loads(satir)

            vid = bilgi.get("id", "")
            if not vid:
                continue

            sure = int(bilgi.get("duration") or 0)

            if sure and sure < MIN_SURE:
                continue

            baslik = bilgi.get("title", "")
            logo = bilgi.get("thumbnail") or (
                f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
            )

            liste.append((
                f"https://www.youtube.com/watch?v={vid}",
                baslik,
                logo
            ))

        except Exception:
            continue

    if not liste:
        hata_yaz(f"LISTE BOS: {url} | {err[-300:]}")

    return liste


def link_al(girdi):

    url, baslik, logo = girdi

    out, err = yt([
        "--no-playlist",
        "-g",
        "-f", "best[protocol^=m3u8]/best",
        url
    ], timeout=120)

    linkler = [
        x.strip()
        for x in out.splitlines()
        if x.strip().startswith("http")
    ]

    # Ses/video formatlari bazen birden fazla URL dondurebilir.
    link = ""

    if linkler:
        link = linkler[0]

    if not link:
        hata_yaz(
            f"LINK YOK: {url} | {err[-500:]}"
        )
        return baslik, logo, ""

    if not baslik:
        b, e = yt([
            "--no-playlist",
            "--print", "%(title)s",
            url
        ], timeout=60)

        if b:
            baslik = b.splitlines()[0].strip()

    return baslik, logo, link


def baslik_temizle(baslik, yedek):

    b = re.split(r"\|| - | – ", baslik or "")[0].strip()

    b = re.sub(r"\(.*?\)|\[.*?\]", " ", b)

    b = re.sub(
        r"\b(4K|HD|RESTORASYON|RESTORE|FULL|TEK PARCA|"
        r"TEK PARÇA|TURK FILMI|TÜRK FİLMİ|YESILCAM|YEŞİLÇAM)\b",
        " ",
        b,
        flags=re.I
    )

    b = re.sub(r"\s+", " ", b).strip(" -|")

    return buyuk(b) if len(b) >= 2 else yedek


def m3u_ekle(ad, logo, link, tid):

    ad = html.escape(ad, quote=False)
    logo = html.escape(logo, quote=True)
    link = link.strip()

    return (
        f'#EXTINF:-1 tvg-id="{tid}" '
        f'tvg-name="{ad} YouTube" '
        f'tvg-logo="{logo}" '
        f'group-title="{GRUP}",{ad} YouTube ⭕\n'
        f'{link}\n'
    )


# ==========================================================
# FILMLERI TOPLA
# ==========================================================

print("=" * 55)
print("MIRTI68 YOUTUBE FILM TOPLAYICI")
print("=" * 55)

print("yt-dlp:", YTDLP)
print("Deno:", DENO or "Bulunamadi")

if os.path.exists(COOKIES):
    print("Cookies:", os.path.getsize(COOKIES), "byte")
else:
    print("UYARI: cookies.txt bulunamadi!")

if not os.path.isfile(GIRIS):
    print("HATA: streams_film.txt bulunamadi!")
    raise SystemExit(1)

if os.path.exists(HATA):
    os.remove(HATA)

filmler = []

with open(GIRIS, encoding="utf-8") as f:
    kaynaklar = [
        x.strip()
        for x in f
        if x.strip() and not x.strip().startswith("#")
    ]

for satir in kaynaklar:

    if "|" in satir:
        p = satir.split("|", 1)
        ad, url = p[0].strip(), p[1].strip()
    else:
        ad, url = "", satir.strip()

    print(f"\n[{url}] araniyor...")

    videolar = videolari_listele(url)

    print(f"  {len(videolar)} film bulundu")

    with ThreadPoolExecutor(max_workers=PARALEL) as ex:

        futures = [
            ex.submit(link_al, video)
            for video in videolar
        ]

        for future in as_completed(futures):

            try:
                baslik, logo, link = future.result()

                if not link:
                    continue

                isim = (
                    baslik_temizle(baslik, ad or "FILM")
                    if len(videolar) > 1 or not ad
                    else buyuk(ad)
                )

                filmler.append((isim, logo, link))

                print("  OK:", isim)

            except Exception as e:
                hata_yaz(f"ISLEM HATASI: {e}")


# ==========================================================
# TEKRARLARI TEMIZLE
# ==========================================================

gorulen = set()
tek = []

for ad, logo, link in filmler:

    anahtar = norm(ad)

    if anahtar in gorulen:
        continue

    gorulen.add(anahtar)
    tek.append((ad, logo, link))

filmler = sorted(tek, key=lambda x: norm(x[0]))


# ==========================================================
# M3U OLUSTUR
# ==========================================================

sayac = {}
kayitlar = []
idler = []

for ad, logo, link in filmler:

    tid = temiz_id(ad)

    sayac[tid] = sayac.get(tid, 0) + 1

    if sayac[tid] > 1:
        tid = tid.replace(
            ".youtube",
            f"{sayac[tid]}.youtube"
        )

    idler.append(tid)

    kayitlar.append(
        m3u_ekle(ad, logo, link, tid)
    )

with open(CIKTI, "w", encoding="utf-8") as f:
    f.write("#EXTM3U\n")
    f.writelines(kayitlar)


# ==========================================================
# 68.M3U ICINE EKLE
# ==========================================================

baslik = "#EXTM3U\n"
bloklar = []

if os.path.exists(HEDEF):

    blok = []

    with open(HEDEF, encoding="utf-8", errors="ignore") as f:

        for satir in f:

            if satir.startswith("#EXTM3U"):
                baslik = satir
                continue

            if satir.startswith("#EXTINF") and blok:
                bloklar.append("".join(blok))
                blok = [satir]
            else:
                blok.append(satir)

    if blok:
        bloklar.append("".join(blok))


cikti = []
yer = -1

for icerik in bloklar:

    m = re.search(
        r'group-title="([^"]*)"',
        icerik
    )

    film_grubu = (
        "FILM" in norm(m.group(1))
        if m else False
    )

    if film_grubu and '.youtube"' in icerik:
        yer = len(cikti)
        continue

    cikti.append(icerik)

    if film_grubu:
        yer = len(cikti)


nokta = yer if yer >= 0 else len(cikti)

cikti[nokta:nokta] = kayitlar

with open(HEDEF, "w", encoding="utf-8") as f:
    f.write(baslik)
    f.writelines(cikti)


# ==========================================================
# EPG
# ==========================================================

bas = datetime.now(timezone.utc).strftime(
    "%Y%m%d%H%M%S +0000"
)

with open(EPG, "w", encoding="utf-8") as e:

    e.write('<?xml version="1.0" encoding="UTF-8"?>\n')
    e.write("<tv>\n")

    for (ad, logo, link), tid in zip(filmler, idler):

        e.write(
            f'<channel id="{tid}">'
            f'<display-name>{html.escape(ad)} YouTube</display-name>'
            f'</channel>\n'
        )

        e.write(
            f'<programme start="{bas}" '
            f'stop="20991231235959 +0000" '
            f'channel="{tid}">'
            f'<title>{html.escape(ad)}</title>'
            f'<desc>YouTube film yayini.</desc>'
            f'</programme>\n'
        )

    e.write("</tv>\n")


# ==========================================================
# SONUC
# ==========================================================

print("\n" + "=" * 55)
print("ISLEM TAMAMLANDI")
print("=" * 55)

print("Bulunan film:", len(filmler))
print("M3U:", CIKTI)
print("EPG:", EPG)
print("Ana liste:", HEDEF)

if os.path.exists(HATA):
    print("Hata kaydi:", HATA)

if not filmler:
    print("UYARI: Hic film bulunamadi.")
    print("Cookies ve YouTube erisimini kontrol edin.")
