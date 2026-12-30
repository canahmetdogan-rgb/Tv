#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import requests, re

BASE = "https://raw.githubusercontent.com/panorea744/stawerlo/refs/heads/main/noutube1/"
API = "https://api.github.com/repos/panorea744/stawerlo/contents/noutube1"
CIKTI = "noutube.m3u"
GRUP = "🔳◆ YOUTUBE | 7/24 ⭕"

def tr_upper(s):
    return s.replace("i", "İ").replace("ı", "I").upper()

# Dosya listesini GitHub'dan otomatik al
r = requests.get(API, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
dosyalar = sorted([x["name"] for x in r.json() if x["name"].endswith(".m3u8")], key=lambda x: x.lower())
print(f"{len(dosyalar)} dosya bulundu")

satirlar = ["#EXTM3U"]
for dosya in dosyalar:
    url = BASE + dosya
    slug = dosya[:-5].lower()
    isim = tr_upper(dosya[:-5].replace("-", " ").replace("_", " "))
    logo = ""
    try:
        icerik = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"}).text
        m = re.search(r"/id/([A-Za-z0-9_-]{11})[./]", icerik)
        if m:
            logo = f"https://i.ytimg.com/vi/{m.group(1)}/hqdefault.jpg"
    except Exception as e:
        print(dosya, "HATA", e)
    print(isim, "->", logo or "LOGO YOK")
    satirlar.append(f'#EXTINF:-1 tvg-id="youtube-{slug}" tvg-name="{isim}" tvg-logo="{logo}" group-title="{GRUP}",{isim} | YOUTUBE')
    satirlar.append(url)

with open(CIKTI, "w", encoding="utf-8") as f:
    f.write("\n".join(satirlar) + "\n")
print(f"Bitti: {len(dosyalar)} kanal -> {CIKTI}")
