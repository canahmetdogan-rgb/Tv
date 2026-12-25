#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# playlist.py -> playlist.yml okur, her diziyi ayri .m3u yapar
# Grup: 🔳◆ DİZİ | DİZİADI

import subprocess, re, os, html
import yaml

COOKIES = ["--cookies", "cookies.txt"] if os.path.exists("cookies.txt") else []

# Sirasiyla denenecek istemciler, cookies web'de calisir
ISTEMCILER = [
    "web",
    "mweb",
    "web_safari",
    "tv,ios,web",
    "android_vr",
]

print("cookies.txt var" if COOKIES else "cookies.txt YOK")
if COOKIES:
    print(f"cookies boyutu: {os.path.getsize('cookies.txt')} byte")

def temizle(metin):
    metin = html.unescape(str(metin or ""))
    return re.sub(r'\s+', ' ', metin.replace('"', "'")).strip()

def bolum_no(baslik):
    b = baslik.lower()
    m = re.search(r'(\d+)\s*\.?\s*b[öo]l[üu]m', b)
    if m:
        return int(m.group(1))
    m = re.search(r'b[öo]l[üu]m\s*(\d+)', b)
    if m:
        return int(m.group(1))
    return None

def link_logo_al(url):
    for istemci in ISTEMCILER:
        cmd = ["yt-dlp", "-g",
               "-f", "best[protocol^=m3u8]/best[ext=mp4][acodec!=none][vcodec!=none]/best",
               "--print", "%(thumbnail)s",
               "--no-playlist", "--no-warnings",
               "--extractor-args", f"youtube:player_client={istemci}",
               ] + COOKIES + [url]
        link = None
        logo = ""
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
            for s in r.stdout.strip().splitlines():
                s = s.strip()
                if not s.startswith("http"):
                    continue
                if "googlevideo" in s:
                    link = link or s
                elif not logo:
                    logo = s
            if link:
                print(f"  istemci={istemci} OK")
                return link, logo
            else:
                print(f"  istemci={istemci} olmadi")
        except Exception as e:
            print(f"  istemci={istemci} hata: {e}")

    return None, ""

def bolumleri_listele(url):
    if "/@" in url and "/videos" not in url and "playlist" not in url:
        url = url.rstrip("/") + "/videos"

    cmd = ["yt-dlp", "--flat-playlist", "--no-warnings",
           "--print", "%(id)s|%(duration)s|%(title)s",
           "--extractor-args", "youtube:player_client=tv,ios,web",
           ] + COOKIES + [url]

    liste = []
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        for s in r.stdout.strip().splitlines():
            p = s.split("|", 2)
            if len(p) < 3:
                continue
            vid, sure, baslik = p[0].strip(), p[1].strip(), temizle(p[2])
            if not vid or not baslik:
                continue

            # 20 dakikadan kisa ise klip/ozet, alma
            try:
                if float(sure) < 1200:
                    continue
            except Exception:
                pass

            b = baslik.lower()
            if any(x in b for x in ["fragman", "trailer", "tanıtım", "tanitim",
                                     "özet", "ozet", "teaser", "episode"]):
                continue

            no = bolum_no(baslik)
            if no is None:
                continue

            liste.append((no, baslik, vid))

        if not liste:
            print(r.stderr[-400:])
    except Exception as e:
        print(e)

    print(f"  {len(liste)} bolum bulundu")
    return liste

def dizi_isle(dizi, dosya, kaynaklar):
    grup = f"🔳◆ DİZİ | {dizi}"
    print(f"\n=== {grup} -> {dosya} ===")

    bolumler = {}
    for url in kaynaklar:
        url = str(url).strip()
        print(f"Cekiliyor: {url}")
        for no, baslik, vid in bolumleri_listele(url):
            if no not in bolumler:
                bolumler[no] = (baslik, vid)

    if not bolumler:
        print("Bolum bulunamadi, dosya yazilmadi")
        return

    satirlar = ["#EXTM3U\n"]
    basarili = 0

    for no in sorted(bolumler):
        baslik, vid = bolumler[no]
        print(f"[S01E{no:02d}] aranıyor...")
        link, logo = link_logo_al(f"https://www.youtube.com/watch?v={vid}")

        if not link:
            print(f"[S01E{no:02d}] link alinamadi")
            continue

        if not logo:
            logo = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"

        print(f"[S01E{no:02d}] OK")
        satirlar.append(
            f'#EXTINF:-1 tvg-id="{vid}.youtube" tvg-name="{baslik}" '
            f'tvg-logo="{logo}" group-title="{grup}",S01E{no:02d}\n{link}\n'
        )
        basarili += 1

    if basarili == 0:
        print("Hic link alinamadi, eski dosya korundu")
        print("Cookies eski olabilir, yenisini secret'a yapistir")
        return

    with open(dosya, "w", encoding="utf-8") as out:
        out.writelines(satirlar)

    print(f"Bitti: {basarili}/{len(bolumler)} bolum -> {dosya}")

for kayit in yaml.safe_load(open("playlist.yml", encoding="utf-8")) or []:
    dizi = str(kayit.get("dizi", "DİZİ")).strip().upper()
    dosya = str(kayit.get("dosya", "playlist.m3u")).strip()
    kaynaklar = kayit.get("kaynaklar") or []
    if kaynaklar:
        dizi_isle(dizi, dosya, kaynaklar)
