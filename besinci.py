#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import subprocess, re, sys

KANAL = "https://www.youtube.com/@BeşinciBoyut-w7c/playlists"
CIKTI = "besinci.m3u"
PROXY = "https://iptv68-production.up.railway.app/?id="
GRUP_ONEK = "🔳◆ DİZİ | "

def temiz_ad(baslik):
    ad = baslik or ""
    ad = re.sub(r'@\S+', '', ad)
    ad = re.sub(r'(?i)beşinci boyut|besinci boyut', '', ad)
    ad = re.split(r'\s*[|]\s*', ad)[0]
    ad = re.sub(r'\s+', ' ', ad).strip(" -|")
    return ad.upper() if len(ad) >= 2 else (baslik or "DIZI").upper()

def yt(args, timeout=180):
    r = subprocess.run(["yt-dlp","--flat-playlist","--no-warnings"] + args,
                       capture_output=True, text=True, timeout=timeout)
    if r.stderr.strip():
        print(r.stderr[-300:])
    return [s for s in r.stdout.strip().splitlines() if s.strip()]

# 1) Kanaldaki playlistleri al
print("Playlistler aliniyor...")
satirlar = yt(["--print", "%(id)s\t%(title)s", KANAL])

playlistler = []
for s in satirlar:
    p = s.split("\t")
    if len(p) >= 2 and p[0].startswith(("PL", "UU", "OL")):
        playlistler.append((p[0], temiz_ad(p[1])))

print(f"{len(playlistler)} playlist bulundu:")
for pid, ad in playlistler:
    print(f"  {ad} ({pid})")

if not playlistler:
    print("!! Playlist bulunamadi, dosya yazilmadi")
    sys.exit(0)

# 2) Her playlistin bolumlerini al
bloklar = []
gorulen = set()
toplam = 0

for pid, dizi_adi in playlistler:
    print(f"[{dizi_adi}] bolumler aliniyor...")
    bolumler = yt(["--print", "%(id)s\t%(title)s",
                   f"https://www.youtube.com/playlist?list={pid}"])
    sayi = 0
    for s in bolumler:
        p = s.split("\t")
        if len(p) < 2 or not re.fullmatch(r'[A-Za-z0-9_-]{11}', p[0]):
            continue
        vid, baslik = p[0], p[1].strip()
        if vid in gorulen:
            continue
        gorulen.add(vid)
        logo = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
        bloklar.append(
            f'#EXTINF:-1 tvg-logo="{logo}" group-title="{GRUP_ONEK}{dizi_adi}",{baslik}\n'
            f'{PROXY}{vid}\n'
        )
        sayi += 1
    print(f"[{dizi_adi}] {sayi} bolum")
    toplam += sayi

if not bloklar:
    print("!! Bolum bulunamadi, dosya yazilmadi")
    sys.exit(0)

with open(CIKTI, "w", encoding="utf-8") as out:
    out.write("#EXTM3U\n")
    out.writelines(bloklar)

print(f"Bitti: {len(playlistler)} dizi, {toplam} bolum -> {CIKTI}")
