#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import subprocess, re, json
from datetime import datetime, timezone

GIRIS = "streams.txt"
CIKTI = "dizi_canli.m3u"
EPG = "dizi_canli_epg.xml"
GRUP = "🟪◆ DİZİ | CANLI YOUTUBE"

def temiz_id(ad):
    ad = ad.lower().replace("ı","i").replace("ş","s").replace("ğ","g").replace("ü","u").replace("ö","o").replace("ç","c")
    return re.sub(r'[^a-z0-9]+','',ad) + ".youtube"

def bilgi_al(url):
    cmd = ["yt-dlp","-J","--no-playlist","--no-warnings",
           "--match-filter","is_live",
           "--cookies","cookies.txt",
           "--extractor-args","youtube:player_client=tv,ios,web",
           url]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        if r.returncode != 0:
            print(r.stderr[-400:])
            return None, ""
        d = json.loads(r.stdout)

        # Logo: en buyuk thumbnail
        logo = d.get("thumbnail","")
        thumbs = d.get("thumbnails") or []
        if thumbs:
            logo = max(thumbs, key=lambda x: (x.get("width") or 0)).get("url", logo)

        # Link: sesli+goruntulu en iyi m3u8
        adaylar = []
        for f in d.get("formats",[]):
            u = f.get("url","")
            if "googlevideo" in u and f.get("protocol","").startswith("m3u8"):
                if f.get("acodec") not in (None,"none") and f.get("vcodec") not in (None,"none"):
                    adaylar.append((f.get("height") or 0, u))
        if adaylar:
            return max(adaylar)[1], logo

        # Bulamazsa yt-dlp'nin sectigi url
        if d.get("url") and "googlevideo" in d["url"]:
            return d["url"], logo
    except Exception as e:
        print(e)
    return None, ""

kanallar = []
for satir in open(GIRIS, encoding="utf-8"):
    satir = satir.strip()
    if not satir or satir.startswith("#"):
        continue
    p = [x.strip() for x in satir.split("|")]
    ad, url = p[0], p[1]
    print(f"[{ad}] aranıyor...")
    link, logo = bilgi_al(url)
    if link:
        print(f"[{ad}] OK logo={'var' if logo else 'yok'}")
        kanallar.append((ad, logo, link))
    else:
        print(f"[{ad}] canlı bulunamadı")

with open(CIKTI,"w",encoding="utf-8") as out:
    out.write("#EXTM3U\n")
    for ad, logo, link in kanallar:
        out.write(f'#EXTINF:-1 tvg-id="{temiz_id(ad)}" tvg-name="{ad} YouTube" tvg-logo="{logo}" group-title="{GRUP}",{ad} YouTube ⭕\n{link}\n')

bas = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S +0000")
with open(EPG,"w",encoding="utf-8") as e:
    e.write('<?xml version="1.0" encoding="UTF-8"?>\n<tv>\n')
    for ad, logo, link in kanallar:
        tid = temiz_id(ad)
        e.write(f'<channel id="{tid}"><display-name>{ad} YouTube</display-name></channel>\n')
        e.write(f'<programme start="{bas}" stop="20991231235959 +0000" channel="{tid}"><title>{ad} Canlı</title><desc>Yayın YouTube üzerinden gelmektedir, kanalın açılması gecikebilir.</desc></programme>\n')
    e.write("</tv>\n")

print(f"Bitti: {len(kanallar)} dizi -> {CIKTI}")
