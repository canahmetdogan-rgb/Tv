#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import subprocess, re, os
from datetime import datetime, timezone
from urllib.parse import urlparse, parse_qs

GIRIS = "streams_egitim.txt"
CIKTI = "egitim.m3u"
EPG = "egitim_epg.xml"
HEDEF = "68.m3u"
GRUP = "📚◆ EĞİTİM | 5. MATEMATİK ⭕"
CLIENTS = ["android_vr", "ios", "tv", "web", "mweb"]

def temiz_id(ad):
    ad = ad.lower().replace("ı","i").replace("ş","s").replace("ğ","g").replace("ü","u").replace("ö","o").replace("ç","c")
    return re.sub(r'[^a-z0-9]+','',ad)[:60] + ".youtube"

def norm(s):
    s = s.upper().replace("İ","I").replace("ı","I").replace("Ş","S").replace("Ğ","G").replace("Ü","U").replace("Ö","O").replace("Ç","C")
    return re.sub(r'\s+',' ',s)

def link_logo_al(url):
    for client in CLIENTS:
        cmd = ["yt-dlp","-g",
               "-f","18/22/best[height<=720][vcodec!=none][acodec!=none]/best",
               "--print","%(thumbnail)s",
               "--no-playlist",
               "--cookies","cookies.txt",
               "--remote-components","ejs:github",
               "--extractor-args",f"youtube:player_client={client}",
               url]
        link, logo = None, ""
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
                print(f"  client={client} oldu")
                return link, logo
            print(f"  client={client} olmadi: {r.stderr.strip()[-300:]}")
        except Exception as e:
            print(f"  client={client} hata: {e}")
    return None, ""

def playlist_videolari(url):
    liste_id = parse_qs(urlparse(url).query).get("list", [None])[0]
    hedef = f"https://www.youtube.com/playlist?list={liste_id}" if liste_id else url
    cmd = ["yt-dlp","--flat-playlist","--no-warnings",
           "--print","%(id)s|%(title)s",
           "--cookies","cookies.txt",
           "--extractor-args","youtube:player_client=tv,ios,web",
           hedef]
    liste = []
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        for s in r.stdout.strip().splitlines():
            if "|" not in s:
                continue
            vid, baslik = s.strip().split("|", 1)
            if vid and vid != "NA":
                liste.append((f"https://www.youtube.com/watch?v={vid}", baslik.strip()))
        if not liste:
            print(r.stderr[-600:])
    except Exception as e:
        print(e)
    liste.reverse()
    print(f"  playlistte {len(liste)} video bulundu")
    return liste

kanallar = []
for satir in open(GIRIS, encoding="utf-8"):
    satir = satir.strip()
    if not satir or satir.startswith("#"):
        continue
    p = [x.strip() for x in satir.split("|")]
    ad, url = p[0], p[1]
    print(f"[{ad}] aranıyor...")
    for i, (u, baslik) in enumerate(playlist_videolari(url), 1):
        isim = f"{i:02d} - {baslik}"[:90]
        link, logo = link_logo_al(u)
        if link:
            print(f"[{isim}] OK")
            kanallar.append((isim, logo, link))
        else:
            print(f"[{isim}] bulunamadı")

gorulen = {}
satirlar = []
for ad, logo, link in kanallar:
    tid = temiz_id(ad)
    if tid in gorulen:
        gorulen[tid] += 1
        tid = tid.replace(".youtube", f"{gorulen[tid]}.youtube")
    else:
        gorulen[tid] = 1
    satirlar.append(f'#EXTINF:-1 tvg-id="{tid}" tvg-name="{ad} YouTube" tvg-logo="{logo}" group-title="{GRUP}",{ad} YouTube ⭕\n{link}\n')

with open(CIKTI, "w", encoding="utf-8") as out:
    out.write("#EXTM3U\n")
    out.writelines(satirlar)

bas = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S +0000")
with open(EPG, "w", encoding="utf-8") as e:
    e.write('<?xml version="1.0" encoding="UTF-8"?>\n<tv>\n')
    for ad, logo, link in kanallar:
        tid = temiz_id(ad)
        e.write(f'<channel id="{tid}"><display-name>{ad} YouTube</display-name></channel>\n')
        e.write(f'<programme start="{bas}" stop="20991231235959 +0000" channel="{tid}"><title>{ad}</title><desc>Yayın YouTube üzerinden gelmektedir, kanalın açılması gecikebilir.</desc></programme>\n')
    e.write("</tv>\n")

# 68.m3u en alta ekle, eski egitim grubunu sil
if satirlar and os.path.exists(HEDEF):
    baslik = "#EXTM3U\n"
    bloklar, blok = [], []
    for satir in open(HEDEF, encoding="utf-8", errors="ignore"):
        if satir.startswith("#EXTM3U"):
            baslik = satir if satir.endswith("\n") else satir + "\n"
            continue
        if satir.startswith("#EXTINF") and blok:
            bloklar.append(blok); blok = [satir]
        else:
            blok.append(satir)
    if blok:
        bloklar.append(blok)
    kalan = []
    for b in bloklar:
        icerik = "".join(b)
        if "EGITIM" in norm(icerik) and "5. MAT" in norm(icerik):
            continue
        kalan.append(icerik)
    with open(HEDEF, "w", encoding="utf-8") as out:
        out.write(baslik)
        out.writelines(kalan)
        out.writelines(satirlar)
    print(f"{HEDEF} en alta eklendi: {len(satirlar)} video")
else:
    print(f"Video yok, {HEDEF} dosyasina dokunulmadi")

print(f"Bitti: {len(kanallar)} video -> {CIKTI} + {EPG}")
