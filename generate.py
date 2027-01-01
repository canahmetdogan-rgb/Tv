#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import subprocess, re, os, sys, json, urllib.request
from datetime import datetime, timezone

GIRIS = "streams.txt"
HEDEF = "68.m3u"
CIKTI = "dizi_canli.m3u"
EPG = "dizi_canli_epg.xml"
PROXY = "https://iptv68-production.up.railway.app/?id="

GRUPLAR = {
    "DIZI": "🔳◆ DİZİ | 7/24 YOUTUBE",
    "RADYO": "⏹️ RADYO | MUZİK 📻",
    "HABER": "🟦◆ HABER 📰",
}
ANAHTAR = {"DIZI": "DIZI |", "RADYO": "RADYO | MUZIK", "HABER": "HABER"}

def temiz_id(ad):
    ad = ad.lower().replace("ı","i").replace("ş","s").replace("ğ","g").replace("ü","u").replace("ö","o").replace("ç","c")
    return re.sub(r'[^a-z0-9]+','',ad) + ".youtube"

def norm(s):
    s = s.upper().replace("İ","I").replace("ı","I").replace("Ş","S").replace("Ğ","G").replace("Ü","U").replace("Ö","O").replace("Ç","C")
    return re.sub(r'\s+',' ',s)

def grup_tipi(icerik):
    m = re.search(r'group-title="([^"]*)"', icerik)
    if not m:
        return None
    n = norm(m.group(1))
    for t in ("RADYO", "HABER", "DIZI"):
        if t == "DIZI":
            if ANAHTAR[t] in n and "YOUTUBE" in n:
                return t
        elif ANAHTAR[t] in n:
            return t
    return None

def video_id_al(url):
    m = re.search(r'(?:v=|youtu\.be/|/live/|/shorts/)([A-Za-z0-9_-]{11})', url)
    return m.group(1) if m else None

def dizi_adi(baslik, yedek):
    """'Cicek Taksi - Tum Bolumler Canli Yayin @Kanal' -> 'CICEK TAKSI'"""
    if not baslik or baslik == "NA":
        return yedek
    ad = baslik
    ad = re.sub(r'@\S+', '', ad)
    ad = re.split(r'\s*[-|–—]\s*', ad)[0]
    ad = re.sub(r'(?i)\b(tüm bölümler|tum bolumler|canlı yayın|canli yayin|7/24|canlı|canli)\b', '', ad)
    ad = re.sub(r'\s+', ' ', ad).strip(" -|")
    if len(ad) < 2:
        return yedek
    return ad.upper()

def baslik_al(vid):
    try:
        u = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={vid}&format=json"
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read().decode("utf-8")).get("title", "")
    except Exception as e:
        print(f"  baslik alinamadi {vid}: {e}")
        return ""

def canli_idleri(url, yedek_ad):
    """@kanal adresinden [(id, dizi_adi), ...] doner"""
    base = url.rstrip("/").replace("/live","").replace("/streams","")
    cmd = ["yt-dlp","--flat-playlist","--no-warnings",
           "--print","%(id)s\t%(is_live)s\t%(live_status)s\t%(title)s",
           base + "/streams"]
    liste = []
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        for s in r.stdout.strip().splitlines():
            p = s.strip().split("\t")
            if len(p) >= 3 and (p[1] == "True" or p[2] == "is_live"):
                baslik = p[3] if len(p) > 3 else ""
                liste.append((p[0], dizi_adi(baslik, yedek_ad)))
        if not liste:
            print(r.stderr[-300:])
    except Exception as e:
        print(e)

    if liste:
        print(f"  {len(liste)} canli bulundu: " + ", ".join(a for _, a in liste))
        return liste

    try:
        r = subprocess.run(
            ["yt-dlp","--no-warnings","--no-playlist",
             "--print","%(id)s\t%(title)s", base + "/live"],
            capture_output=True, text=True, timeout=90)
        satir = r.stdout.strip().splitlines()
        if satir:
            p = satir[0].strip().split("\t")
            if re.fullmatch(r'[A-Za-z0-9_-]{11}', p[0]):
                baslik = p[1] if len(p) > 1 else ""
                print("  /live bulundu: " + dizi_adi(baslik, yedek_ad))
                return [(p[0], dizi_adi(baslik, yedek_ad))]
        print(r.stderr[-300:])
    except Exception as e:
        print(e)
    return []

kanallar = []
for satir in open(GIRIS, encoding="utf-8"):
    satir = satir.strip()
    if not satir or satir.startswith("#"):
        continue
    p = [x.strip() for x in satir.split("|")]
    ad, url = p[0], p[1]
    tip = p[2].upper() if len(p) > 2 and p[2].upper() in GRUPLAR else "DIZI"
    print(f"[{ad}] ({tip}) aranıyor...")

    vid = video_id_al(url)
    if vid:
        kayitlar = [(vid, dizi_adi(baslik_al(vid), ad))]
    else:
        kayitlar = canli_idleri(url, ad)

    if not kayitlar:
        print(f"[{ad}] canlı bulunamadı, atlandı")
        continue

    for v, isim in kayitlar:
        link = PROXY + v
        logo = f"https://i.ytimg.com/vi/{v}/hqdefault_live.jpg"
        print(f"[{isim}] OK id={v}")
        kanallar.append((isim, logo, link, tip))

if not kanallar:
    print("!! 0 kanal, hicbir sey yazilmadi, eski dosyalar korundu")
    sys.exit(0)

gorulen = {}
kanallar_id = []
for ad, logo, link, tip in kanallar:
    tid = temiz_id(ad)
    if tid in gorulen:
        gorulen[tid] += 1
        tid = tid.replace(".youtube", f"{gorulen[tid]}.youtube")
    else:
        gorulen[tid] = 1
    kanallar_id.append((ad, logo, link, tip, tid))

yeni_gruplar = {t: [] for t in GRUPLAR}
for ad, logo, link, tip, tid in kanallar_id:
    yeni_gruplar[tip].append(
        f'#EXTINF:-1 tvg-id="{tid}" tvg-name="{ad} YouTube" tvg-logo="{logo}" group-title="{GRUPLAR[tip]}",{ad} YouTube ⭕\n{link}\n')

with open(CIKTI,"w",encoding="utf-8") as out:
    out.write("#EXTM3U\n")
    for tip in ("DIZI","HABER","RADYO"):
        out.writelines(yeni_gruplar[tip])

baslik = "#EXTM3U\n"
bloklar = []
if os.path.exists(HEDEF):
    blok = []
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

cikti = []
yer = {t: -1 for t in GRUPLAR}
for b in bloklar:
    icerik = "".join(b)
    tip = grup_tipi(icerik)
    if '.youtube"' in icerik:
        if tip:
            yer[tip] = len(cikti)
        continue
    cikti.append(icerik)
    if tip:
        yer[tip] = len(cikti)

print("Benzer grup bulundu: " + " ".join(f"{t}={'var' if yer[t] >= 0 else 'yok'}" for t in GRUPLAR))

for tip in sorted(GRUPLAR, key=lambda t: yer[t], reverse=True):
    if not yeni_gruplar[tip]:
        continue
    nokta = yer[tip] if yer[tip] >= 0 else len(cikti)
    print(f"{GRUPLAR[tip]} benzerinden sonra yazildi: {len(yeni_gruplar[tip])} kanal")
    cikti[nokta:nokta] = yeni_gruplar[tip]

with open(HEDEF,"w",encoding="utf-8") as out:
    out.write(baslik)
    out.writelines(cikti)

bas = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S +0000")
with open(EPG,"w",encoding="utf-8") as e:
    e.write('<?xml version="1.0" encoding="UTF-8"?>\n<tv>\n')
    for ad, logo, link, tip, tid in kanallar_id:
        e.write(f'<channel id="{tid}"><display-name>{ad} YouTube</display-name></channel>\n')
        e.write(f'<programme start="{bas}" stop="20991231235959 +0000" channel="{tid}"><title>{ad} Canlı</title><desc>Yayın YouTube üzerinden gelmektedir, kanalın açılması gecikebilir.</desc></programme>\n')
    e.write("</tv>\n")

print(f"Bitti: {len(kanallar_id)} kanal -> {CIKTI} + {HEDEF}")
