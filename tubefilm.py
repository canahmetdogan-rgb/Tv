#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# tubefilm.py -> tubefilm.m3u + tubefilm_epg.xml + 68.m3u icine ekler
# streams_film.txt formati (isim sart degil):
#   https://www.youtube.com/watch?v=nVR_7Rg7W2E
#   FILM ADI | https://www.youtube.com/watch?v=xxxx
#   KANAL ADI | https://www.youtube.com/@kanal/videos
#   LISTE ADI | https://www.youtube.com/playlist?list=PLxxxx
import subprocess, re, os, sys
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor

GIRIS = "streams_film.txt"
HEDEF = "68.m3u"
CIKTI = "tubefilm.m3u"
EPG = "tubefilm_epg.xml"
GRUP = "🔳◆ FİLM | YOUTUBE"
MIN_SURE = 1200      # kanal/playlist icinde 20 dk alti videolari alma
MAX_VIDEO = 100      # kaynak basina en fazla film
PARALEL = 5
CLIENTLAR = ["tv", "ios", "android_vr", "web", "mweb"]

def temiz_id(ad):
    ad = ad.lower().replace("ı","i").replace("ş","s").replace("ğ","g") \
                 .replace("ü","u").replace("ö","o").replace("ç","c").replace("i̇","i")
    return re.sub(r'[^a-z0-9]+','',ad) + ".youtube"

def norm(s):
    s = s.upper().replace("İ","I").replace("ı","I").replace("Ş","S") \
               .replace("Ğ","G").replace("Ü","U").replace("Ö","O").replace("Ç","C")
    return re.sub(r'\s+',' ',s)

def buyuk(s):
    return s.replace("i","İ").replace("ı","I").upper()

def yt(args, timeout=120, client="tv,ios,web"):
    cmd = ["yt-dlp","--no-warnings","--cookies","cookies.txt",
           "--remote-components","ejs:github",
           "--extractor-args",f"youtube:player_client={client}"] + args
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.stdout.strip(), r.stderr.strip()
    except Exception as e:
        return "", str(e)

def videolari_listele(url):
    """Tek video ise kendisi, kanal/playlist ise icindeki filmler.
       Donen: [(video_url, baslik, logo)]"""
    if "watch?v=" in url and "list=" not in url:
        vid = re.search(r"watch\?v=([\w-]+)", url).group(1)
        return [(url, "", f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg")]
    if "/@" in url and not any(k in url for k in ("/videos","/streams","/playlists")):
        url = url.rstrip("/") + "/videos"
    out, err = yt(["--flat-playlist",
                   "--print","%(id)s|%(title)s|%(duration)s|%(thumbnail)s",
                   "--playlist-end",str(MAX_VIDEO), url], timeout=180)
    liste = []
    for s in out.splitlines():
        p = s.split("|")
        if len(p) < 3 or not p[0]:
            continue
        try:
            sure = int(float(p[2]))
        except Exception:
            sure = 0
        if sure and sure < MIN_SURE:
            continue
        logo = p[3] if len(p) > 3 and p[3].startswith("http") else \
            f"https://i.ytimg.com/vi/{p[0]}/hqdefault.jpg"
        liste.append((f"https://www.youtube.com/watch?v={p[0]}", p[1].strip(), logo))
    if not liste:
        print(err[-400:])
    return liste

def link_al(girdi):
    url, baslik, logo = girdi
    son_hata = ""
    for client in CLIENTLAR:
        out, err = yt(["-g","-f","best[protocol^=m3u8]/best",
                       "--print","%(title)s","--print","%(thumbnail)s",
                       "--no-playlist", url], timeout=90, client=client)
        link = ""
        for s in out.splitlines():
            s = s.strip()
            if "googlevideo" in s:
                link = link or s
            elif s.startswith("http"):
                logo = logo or s
            elif s and not baslik:
                baslik = s
        if link:
            print(f"  client={client} OK")
            return baslik, logo, link
        son_hata = next((x for x in err.splitlines() if "ERROR" in x), err[:200])
        print(f"  client={client} olmadi")
    print(f"  link yok: {baslik or url} | {son_hata}")
    return baslik, logo, ""

def baslik_temizle(baslik, yedek):
    # "Film Adi | 4K Restorasyon | Kanal" -> "FILM ADI"
    b = re.split(r"\|| - | – ", baslik or "")[0].strip()
    b = re.sub(r"\(.*?\)|\[.*?\]", " ", b)
    b = re.sub(r"\b(4K|HD|RESTORASYON|RESTORE|FULL|TEK PARCA|TEK PARÇA|"
               r"TURK FILMI|TÜRK FİLMİ|YESILCAM|YEŞİLÇAM)\b", " ", b, flags=re.I)
    b = re.sub(r"\s+", " ", b).strip(" -|")
    return buyuk(b) if len(b) >= 2 else yedek

# ---------- cookies kontrol ----------
if os.path.exists("cookies.txt"):
    print(f"cookies.txt: {os.path.getsize('cookies.txt')} byte")
else:
    print("UYARI: cookies.txt yok")

# ---------- TOPLA ----------
filmler = []   # (ad, logo, link)
for satir in open(GIRIS, encoding="utf-8"):
    satir = satir.strip()
    if not satir or satir.startswith("#"):
        continue
    if "|" in satir:
        p = [x.strip() for x in satir.split("|")]
        ad, url = p[0], p[1]
    else:
        ad, url = "", satir          # sadece link, ad videodan gelecek
    print(f"[{ad or url}] aranıyor...")
    videolar = videolari_listele(url)
    print(f"  {len(videolar)} film bulundu")
    with ThreadPoolExecutor(max_workers=PARALEL) as ex:
        for baslik, logo, link in ex.map(link_al, videolar):
            if link:
                isim = baslik_temizle(baslik, ad or "FILM") \
                    if (len(videolar) > 1 or not ad) else ad
                filmler.append((isim, logo, link))
                print(f"  OK {isim}")

if not filmler:
    print("Hic film alinamadi, dosyalar degistirilmedi. cookies kontrol et.")
    sys.exit(1)

# Ayni film iki kez gelirse tek kalsin, ada gore sirala
gorulen, tek = set(), []
for ad, logo, link in filmler:
    if norm(ad) in gorulen:
        continue
    gorulen.add(norm(ad))
    tek.append((ad, logo, link))
filmler = sorted(tek, key=lambda x: norm(x[0]))

# tvg-id benzersiz + kayitlari kur
sayac, kayitlar, idler = {}, [], []
for ad, logo, link in filmler:
    tid = temiz_id(ad)
    sayac[tid] = sayac.get(tid, 0) + 1
    if sayac[tid] > 1:
        tid = tid.replace(".youtube", f"{sayac[tid]}.youtube")
    idler.append(tid)
    kayitlar.append(
        f'#EXTINF:-1 tvg-id="{tid}" tvg-name="{ad} YouTube" tvg-logo="{logo}" '
        f'group-title="{GRUP}",{ad} YouTube ⭕\n{link}\n')

with open(CIKTI, "w", encoding="utf-8") as out:
    out.write("#EXTM3U\n")
    out.writelines(kayitlar)

# ---------- 68.m3u: eski FILM youtube satirlarini sil, benzer grubun sonuna ekle ----------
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

cikti, yer = [], -1
for b in bloklar:
    icerik = "".join(b)
    m = re.search(r'group-title="([^"]*)"', icerik)
    film_grubu = "FILM" in norm(m.group(1)) if m else False
    if film_grubu and '.youtube"' in icerik:
        yer = len(cikti)          # eski satir silinir, yeri hatirlanir
        continue
    cikti.append(icerik)
    if film_grubu:
        yer = len(cikti)

nokta = yer if yer >= 0 else len(cikti)
print(f"{GRUP}: {len(kayitlar)} film, "
      f"{'benzer grubun sonuna' if yer >= 0 else 'en alta'} yazildi")
cikti[nokta:nokta] = kayitlar

with open(HEDEF, "w", encoding="utf-8") as out:
    out.write(baslik)
    out.writelines(cikti)

# ---------- EPG ----------
bas = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S +0000")
with open(EPG, "w", encoding="utf-8") as e:
    e.write('<?xml version="1.0" encoding="UTF-8"?>\n<tv>\n')
    for (ad, logo, link), tid in zip(filmler, idler):
        e.write(f'<channel id="{tid}"><display-name>{ad} YouTube</display-name></channel>\n')
        e.write(f'<programme start="{bas}" stop="20991231235959 +0000" channel="{tid}">'
                f'<title>{ad}</title>'
                f'<desc>Film YouTube üzerinden gelmektedir, açılış gecikebilir.</desc>'
                f'</programme>\n')
    e.write("</tv>\n")

print(f"Bitti: {len(kayitlar)} film -> {CIKTI} + {HEDEF}")
