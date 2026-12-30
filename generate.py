#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import subprocess, re, os, time, random, sys
from datetime import datetime, timezone

GIRIS = "streams.txt"
HEDEF = "68.m3u"
CIKTI = "dizi_canli.m3u"
EPG = "dizi_canli_epg.xml"
GRUPLAR = {
    "DIZI": "🔳◆ DİZİ | 7/24 YOUTUBE",
    "RADYO": "⏹ RADYO | MUZİK 📻",
    "HABER": "🟦◆ HABER 📰",
}
ANAHTAR = {"DIZI": "DIZI |", "RADYO": "RADYO | MUZIK", "HABER": "HABER"}
RATE_LIMIT = False

ORTAK = [
    "--no-warnings",
    "--cookies", "cookies.txt",
    "--sleep-requests", "2",
    "--retries", "1",
    "--extractor-retries", "1",
    "--extractor-args", "youtube:player_client=tv,ios,android_vr,web_safari",
]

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

def ban_kontrol(stderr):
    global RATE_LIMIT
    if "rate-limited" in stderr or "isn't available, try again later" in stderr:
        if not RATE_LIMIT:
            print("  !! RATE-LIMIT! Kalanlar atlanacak, eski dosyalar KORUNACAK")
        RATE_LIMIT = True
        return True
    return False

def bekle():
    time.sleep(random.uniform(4, 8))

def link_logo_al(url):
    if RATE_LIMIT:
        return None, ""
    bekle()
    cmd = ["yt-dlp","-g","-f","best[protocol^=m3u8]/best",
           "--print","%(thumbnail)s",
           "--no-playlist",
           "--match-filter","is_live",
           ] + ORTAK + [url]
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
        if not link and not ban_kontrol(r.stderr):
            print(r.stderr[-400:])
    except Exception as e:
        print(e)
    return link, logo

def canlilari(url):
    if RATE_LIMIT:
        return []
    bekle()
    base = url.rstrip("/").replace("/live","").replace("/streams","")
    cmd = ["yt-dlp","--flat-playlist",
           "--print","%(id)s|%(is_live)s|%(live_status)s",
           ] + ORTAK + [base + "/streams"]
    liste = []
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        for s in r.stdout.strip().splitlines():
            p = s.strip().split("|")
            if len(p) >= 3 and (p[1] == "True" or p[2] == "is_live"):
                liste.append(f"https://www.youtube.com/watch?v={p[0]}")
        if not liste and not ban_kontrol(r.stderr):
            print(r.stderr[-400:])
    except Exception as e:
        print(e)
    print(f"  {len(liste)} canli bulundu, hepsi alinacak")
    if RATE_LIMIT:
        return []
    return liste if liste else [base + "/live"]

kanallar = []
for satir in open(GIRIS, encoding="utf-8"):
    if RATE_LIMIT:
        print("Rate-limit yuzunden kalan satirlar atlandi")
        break
    satir = satir.strip()
    if not satir or satir.startswith("#"): continue
    p = [x.strip() for x in satir.split("|")]
    ad, url = p[0], p[1]
    tip = p[2].upper() if len(p) > 2 and p[2].upper() in GRUPLAR else "DIZI"
    print(f"[{ad}] ({tip}) aranıyor...")

    urller = canlilari(url) if "/@" in url else [url]

    for i, u in enumerate(urller, 1):
        if RATE_LIMIT:
            break
        isim = ad if len(urller) == 1 else f"{ad} {i}"
        link, logo = link_logo_al(u)
        if link:
            print(f"[{isim}] OK logo={'var' if logo else 'yok'}")
            kanallar.append((isim, logo, link, tip))
        else:
            print(f"[{isim}] canlı bulunamadı")

# --- KRITIK: ban yediysek veya 0 kanalsa HICBIR SEY YAZMA ---
if RATE_LIMIT or not kanallar:
    print(f"!! Yazilmadi: rate_limit={RATE_LIMIT} kanal={len(kanallar)}")
    print("!! Eski dizi_canli.m3u + 68.m3u + EPG aynen korundu")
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
