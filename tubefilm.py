#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# tubefilm.py -> tubefilm.m3u + tubefilm_epg.xml + 68.m3u
import subprocess, re, os, sys, json, time, random, html
from datetime import datetime, timezone
from xml.sax.saxutils import escape

GIRIS = "streams_film.txt"
HEDEF = "68.m3u"
CIKTI = "tubefilm.m3u"
EPG = "tubefilm_epg.xml"
GRUP = "🔲◆ FİLM | YOUTUBE"
MIN_SURE = 1200
MAX_VIDEO = 100
CLIENTLAR = ["android_vr", "ios", "tv", "web_safari", "mweb", "web"]
RATE_LIMIT = False

print(f"cookies.txt: {os.path.getsize('cookies.txt') if os.path.exists('cookies.txt') else 0} byte")

def norm(s):
    s = str(s or "").upper().replace("İ","I").replace("Ş","S").replace("Ğ","G").replace("Ü","U").replace("Ö","O").replace("Ç","C")
    return re.sub(r'\s+', ' ', s).strip()

def buyuk(s):
    return str(s).replace("i","İ").replace("ı","I").upper()

def yt_json(url, ekstra=None):
    global RATE_LIMIT
    ekstra = ekstra or []
    for client in CLIENTLAR:
        if RATE_LIMIT:
            return None
        cmd = ["yt-dlp","-J","--no-warnings","--ignore-errors","--cookies","cookies.txt",
               "--js-runtimes","deno","--remote-components","ejs:github",
               "--sleep-requests","2",
               "--extractor-args",f"youtube:player_client={client}"] + ekstra + [url]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if "rate-limited" in r.stderr or "try again later" in r.stderr:
                print("  RATE-LIMIT, durduruldu. Eski linkler korunacak.")
                RATE_LIMIT = True
                return None
            if r.returncode == 0 and r.stdout.strip():
                d = json.loads(r.stdout)
                if "--flat-playlist" in ekstra or d.get("formats") or d.get("entries"):
                    print(f"  client={client} OK")
                    return d
            print(f"  client={client} olmadi")
        except Exception as e:
            print(f"  client={client} hata: {e}")
        time.sleep(3)
    return None

def link_logo(d):
    logo = d.get("thumbnail","")
    th = d.get("thumbnails") or []
    if th:
        logo = max(th, key=lambda x: x.get("width") or 0).get("url", logo)
    aday = []
    for f in d.get("formats",[]):
        u = f.get("url","")
        if "googlevideo" not in u: continue
        if f.get("acodec") in (None,"none") or f.get("vcodec") in (None,"none"): continue
        aday.append(((1 if str(f.get("protocol","")).startswith("m3u8") else 0, f.get("height") or 0), u))
    return (max(aday)[1] if aday else ""), logo

def baslik_temizle(baslik, yedek):
    b = re.split(r"\|| - | – ", baslik or "")[0].strip()
    b = re.sub(r"\(.*?\)|\[.*?\]", " ", b)
    b = re.sub(r"\b(4K|HD|RESTORASYON|RESTORE|FULL|TEK PARCA|TEK PARÇA|TURK FILMI|TÜRK FİLMİ|YESILCAM|YEŞİLÇAM)\b"," ",b,flags=re.I)
    b = re.sub(r"\s+"," ",b).strip(" -|")
    return buyuk(b) if len(b) >= 2 else yedek

def eski_linkler():
    eski = {}
    if not os.path.exists(CIKTI):
        return eski
    satirlar = open(CIKTI, encoding="utf-8", errors="ignore").read().splitlines()
    for i,s in enumerate(satirlar):
        if s.startswith("#EXTINF") and i+1 < len(satirlar):
            ad = s.rsplit(",",1)[-1].replace("YouTube","").replace("⭕","").strip()
            logo = re.search(r'tvg-logo="([^"]*)"', s)
            eski[norm(ad)] = (ad, logo.group(1) if logo else "", satirlar[i+1].strip())
    return eski

ESKI = eski_linkler()
filmler = []

for satir in open(GIRIS, encoding="utf-8"):
    satir = satir.strip()
    if not satir or satir.startswith("#"):
        continue
    if "|" in satir:
        p = [x.strip() for x in satir.split("|")]
        ad, url = p[0], p[1]
    else:
        ad, url = "", satir

    print(f"[{ad or url}] aranıyor...")
    videolar = []
    if "watch?v=" in url and "list=" not in url:
        vid = re.search(r"watch\?v=([\w-]+)", url).group(1)
        videolar = [(vid, ad, f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg")]
    else:
        if "/@" in url and not any(k in url for k in ("/videos","/streams","/playlists")):
            url = url.rstrip("/") + "/videos"
        d = yt_json(url, ["--flat-playlist","--playlist-end",str(MAX_VIDEO)])
        for e in (d or {}).get("entries") or []:
            if not e.get("id"): continue
            if (e.get("duration") or 0) and e["duration"] < MIN_SURE: continue
            videolar.append((e["id"], e.get("title",""), f"https://i.ytimg.com/vi/{e['id']}/hqdefault.jpg"))

    print(f"  {len(videolar)} film bulundu")

    for vid, baslik, logo in videolar:   # PARALEL YOK, tek tek
        isim = baslik_temizle(baslik, ad or "FILM") if (len(videolar)>1 or not ad) else ad
        if RATE_LIMIT:
            if norm(isim) in ESKI:
                filmler.append(ESKI[norm(isim)] + (vid,))
                print(f"  ESKI KORUNDU {isim}")
            continue

        dd = yt_json(f"https://www.youtube.com/watch?v={vid}", ["--no-playlist"])
        if not dd:
            if norm(isim) in ESKI:
                filmler.append(ESKI[norm(isim)] + (vid,))
                print(f"  ESKI KORUNDU {isim}")
            continue

        link, yeni_logo = link_logo(dd)
        if not baslik:
            isim = baslik_temizle(dd.get("title",""), ad or "FILM")
        if link:
            filmler.append((isim, yeni_logo or logo, link, vid))
            print(f"  OK {isim}")
        elif norm(isim) in ESKI:
            filmler.append(ESKI[norm(isim)] + (vid,))

        time.sleep(random.uniform(5,9))  # rate-limit yememek icin sart

if not filmler:
    print("Hic film alinamadi, dosyalar degistirilmedi.")
    sys.exit(0)  # workflow kirmizi olmasin, eski liste kalsin

gorulen, tek = set(), []
for f in filmler:
    if norm(f[0]) in gorulen: continue
    gorulen.add(norm(f[0])); tek.append(f)
filmler = sorted(tek, key=lambda x: norm(x[0]))

kayitlar, idler = [], []
for ad, logo, link, vid in filmler:
    tid = f"{vid}.youtube"
    idler.append(tid)
    kayitlar.append(f'#EXTINF:-1 tvg-id="{tid}" tvg-name="{ad} YouTube" tvg-logo="{logo}" group-title="{GRUP}",{ad} YouTube ⭕\n{link}\n')

open(CIKTI,"w",encoding="utf-8").write("#EXTM3U\n"+"".join(kayitlar))

# 68.m3u icinde eski grubu sil, ayni yere yaz
if os.path.exists(HEDEF):
    satirlar = open(HEDEF,encoding="utf-8",errors="ignore").read().splitlines()
    cikti, yer, i = [], None, 0
    while i < len(satirlar):
        s = satirlar[i]
        if s.startswith("#EXTINF"):
            m = re.search(r'group-title="([^"]*)"',s)
            j = i+1
            while j < len(satirlar) and not satirlar[j].strip().startswith("http"): j+=1
            if m and m.group(1) == GRUP:
                if yer is None: yer = len(cikti)
                i = j+1; continue
            cikti.extend(satirlar[i:j+1]); i = j+1; continue
        cikti.append(s); i+=1
    yer = len(cikti) if yer is None else yer
    yeni = [x.rstrip("\n") for k in kayitlar for x in k.splitlines()]
    cikti = cikti[:yer] + yeni + cikti[yer:]
    open(HEDEF,"w",encoding="utf-8").write("\n".join(cikti)+"\n")

bas = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S +0000")
with open(EPG,"w",encoding="utf-8") as e:
    e.write('<?xml version="1.0" encoding="UTF-8"?>\n<tv>\n')
    for (ad,logo,link,vid),tid in zip(filmler,idler):
        e.write(f'<channel id="{tid}"><display-name>{escape(ad)} YouTube</display-name></channel>\n')
        e.write(f'<programme start="{bas}" stop="20991231235959 +0000" channel="{tid}"><title>{escape(ad)}</title><desc>Film YouTube üzerinden gelmektedir, açılış gecikebilir.</desc></programme>\n')
    e.write("</tv>\n")

print(f"Bitti: {len(kayitlar)} film -> {CIKTI} + {HEDEF}")
