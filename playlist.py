#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# playlist.py -> playlist.yml okur, her diziyi ayri .m3u yapar
# Grup: 🔳◆ DİZİ | DİZİADI

import subprocess, re, os, html
import yaml

COOKIES = ["--cookies", "cookies.txt"] if os.path.exists("cookies.txt") else []
CLIENT = ["--extractor-args", "youtube:player_client=tv,ios,web"]

print("cookies.txt var" if COOKIES else "cookies.txt YOK")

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
    cmd = ["yt-dlp", "-g",
           "-f", "best[protocol^=m3u8]/best[ext=mp4][acodec!=none][vcodec!=none]/best",
           "--print", "%(thumbnail)s",
           "--no-playlist", "--no-warnings",
           ] + COOKIES + CLIENT + [url]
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
        if not link:
            print(r.stderr[-400:])
    except Exception as e:
        print(e)
    return link, logo

def bolumleri_listele(url):
    if "/@" in url and "/videos" not in url and "playlist" not in url:
        url = url.rstrip("/") + "/videos"

    cmd = ["yt-dlp", "--flat-playlist", "--no-warnings",
           "--print", "%(id)s|%(title)s",
           ] + COOKIES + CLIENT + [url]

    liste = []
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        for s in r.stdout.strip().splitlines():
            if "|" not in s:
                continue
            vid, baslik = s.split("|", 1)
            vid = vid.strip()
            baslik = temizle(baslik)
            if not vid or not baslik:
                continue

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

        print(f"[S01E{no:02d}] OK logo={'var' if logo else 'yok'}")
        satirlar.append(
            f'#EXTINF:-1 tvg-id="{vid}.youtube" tvg-name="{baslik}" '
            f'tvg-logo="{logo}" group-title="{grup}",S01E{no:02d}\n{link}\n'
        )
        basarili += 1

    if basarili == 0:
        print("Hic link alinamadi, eski dosya korundu")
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
