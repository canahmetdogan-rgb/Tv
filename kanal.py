#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import subprocess, re, json, os, sys
from datetime import datetime, timezone
from xml.sax.saxutils import escape

GIRIS = "kanallar.txt"
CIKTI = "oyun_canli.m3u"
HEDEF = "68.m3u"
EPG = "oyun_canli_epg.xml"
GRUP = "⏹️ MÜZİK | ANKARA HAVALARI"
CLIENTLAR = ["android_vr", "ios", "tv", "web_safari", "mweb", "web"]
MIN_SURE = 240   # 4 dk
LIMIT = 20       # kanal basina en yeni 20 video

print(f"cookies.txt: {os.path.getsize('cookies.txt') if os.path.exists('cookies.txt') else 0} byte")

def temiz_id(ad):
    ad = ad.lower().replace("ı", "i").replace("ş", "s").replace("ğ", "g").replace("ü", "u").replace("ö", "o").replace("ç", "c")
    return re.sub(r'[^a-z0-9]+', '', ad)[:40] + ".youtube"

def yt(url, ekstra=None):
    ekstra = ekstra or []
    for client in CLIENTLAR:
        cmd = ["yt-dlp", "-J", "--no-warnings", "--ignore-errors", "--cookies", "cookies.txt",
               "--js-runtimes", "deno", "--remote-components", "ejs:github",
               "--extractor-args", f"youtube:player_client={client}"] + ekstra + [url]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if r.returncode == 0 and r.stdout.strip():
                d = json.loads(r.stdout)
                if "--flat-playlist" in ekstra or d.get("formats") or d.get("entries"):
                    print(f"  client={client} OK")
                    return d
            print(f"  client={client} olmadi")
        except Exception as e:
            print(f"  client={client} hata: {e}")
    return None

def link_logo(d):
    logo = d.get("thumbnail", "")
    th = d.get("thumbnails") or []
    if th:
        logo = max(th, key=lambda x: (x.get("width") or 0)).get("url", logo)
    aday = []
    for f in d.get("formats", []):
        u = f.get("url", "")
        if "googlevideo" not in u:
            continue
        if f.get("acodec") in (None, "none") or f.get("vcodec") in (None, "none"):
            continue
        m3u8 = 1 if str(f.get("protocol", "")).startswith("m3u8") else 0
        aday.append(((m3u8, f.get("height") or 0), u))
    return (max(aday)[1] if aday else None), logo

kanallar = []
gorulen = set()

for satir in open(GIRIS, encoding="utf-8"):
    satir = satir.strip()
    if not satir or satir.startswith("#"):
        continue
    p = [x.strip() for x in satir.split("|")]
    if len(p) < 2:
        continue
    ad, url = p[0], p[1]
    print(f"[{ad}] araniyor...")
    d = yt(url, ["--flat-playlist", "--playlist-items", "1:50"])
    videolar = []
    if d:
        for e in d.get("entries") or []:
            if (e.get("duration") or 0) > MIN_SURE and e.get("id") not in gorulen:
                videolar.append(e)
                gorulen.add(e.get("id"))
    print(f"[{ad}] {len(videolar)} video 4dk ustu")
    for e in videolar[:LIMIT]:
        u = e.get("url") or f"https://www.youtube.com/watch?v={e.get('id')}"
        dd = yt(u, ["--no-playlist"])
        if not dd:
            continue
        link, logo = link_logo(dd)
        baslik = re.sub(r'\s+', ' ', dd.get("title") or ad).strip()[:70].replace('"', "'")
        print(f"  {baslik} sure={dd.get('duration')} link={'var' if link else 'yok'}")
        if link:
            kanallar.append((baslik, logo, link))

if not kanallar:
    print("0 video, eski listeler korundu")
    sys.exit(0)

# Yeni grup satirlari
yeni_satirlar = []
for ad, logo, link in kanallar:
    yeni_satirlar.append(f'#EXTINF:-1 tvg-id="{temiz_id(ad)}" tvg-name="{ad} YouTube" tvg-logo="{logo}" group-title="{GRUP}",{ad} YouTube ⭕')
    yeni_satirlar.append(link)

# 1) oyun_canli.m3u ayri yaz
with open(CIKTI, "w", encoding="utf-8", newline="\n") as out:
    out.write("#EXTM3U\n")
    out.write("\n".join(yeni_satirlar) + "\n")
print(f"Yazildi: {len(kanallar)} video -> {CIKTI}")

# 2) 68.m3u icine yaz
if not os.path.exists(HEDEF):
    print(f"{HEDEF} bulunamadi, sadece {CIKTI} yazildi")
else:
    satirlar = open(HEDEF, encoding="utf-8", errors="ignore").read().splitlines()
    cikti = []
    ekleme_yeri = None
    radyo_muzik_son = None
    i = 0

    while i < len(satirlar):
        s = satirlar[i]
        if s.startswith("#EXTINF"):
            m = re.search(r'group-title="([^"]*)"', s)
            grup = m.group(1) if m else ""
            j = i + 1
            while j < len(satirlar) and not satirlar[j].strip().startswith("http"):
                j += 1
            blok_son = j + 1 if j < len(satirlar) else j

            if grup == GRUP:
                if ekleme_yeri is None:
                    ekleme_yeri = len(cikti)
                i = blok_son
                continue

            cikti.extend(satirlar[i:blok_son])
            if "RADYO" in grup.upper() or "MÜZİK" in grup.upper() or "MUZIK" in grup.upper():
                radyo_muzik_son = len(cikti)
            i = blok_son
            continue

        cikti.append(s)
        i += 1

    if ekleme_yeri is not None:
        yer = ekleme_yeri
    elif radyo_muzik_son is not None:
        yer = radyo_muzik_son
    else:
        yer = len(cikti)

    cikti = cikti[:yer] + yeni_satirlar + cikti[yer:]

    with open(HEDEF, "w", encoding="utf-8", newline="\n") as out:
        out.write("\n".join(cikti) + "\n")
    print(f"Yazildi: {len(kanallar)} video -> {HEDEF} icine [{GRUP}]")

bas = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S +0000")
with open(EPG, "w", encoding="utf-8") as e:
    e.write('<?xml version="1.0" encoding="UTF-8"?>\n<tv>\n')
    for ad, logo, link in kanallar:
        tid = temiz_id(ad)
        e.write(f'<channel id="{tid}"><display-name>{escape(ad)} YouTube</display-name></channel>\n')
        e.write(f'<programme start="{bas}" stop="20991231235959 +0000" channel="{tid}"><title>{escape(ad)}</title><desc>Yayin YouTube uzerinden gelmektedir, kanalin acilmasi gecikebilir.</desc></programme>\n')
    e.write("</tv>\n")

print(f"Bitti: {len(kanallar)} video -> {CIKTI} + {HEDEF}")
