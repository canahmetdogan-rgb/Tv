#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import subprocess, re, os
from datetime import datetime, timezone
from urllib.parse import urlparse, parse_qs
from xml.sax.saxutils import escape

GIRIS="streams_egitim.txt"; CIKTI="egitim.m3u"; HEDEF="68.m3u"; EPG="egitim_epg.xml"
CLIENTS=["tv","web_safari","android_vr"]

def temiz_id(ad):
    ad=ad.lower().translate(str.maketrans("ışğüöçİ","isguoci"))
    return re.sub(r'[^a-z0-9]+','',ad)[:60]+".youtube"
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import subprocess, re, os
from datetime import datetime, timezone
from urllib.parse import urlparse, parse_qs
from xml.sax.saxutils import escape

GIRIS = "streams_egitim.txt"
CIKTI = "egitim.m3u"
HEDEF = "68.m3u"
EPG = "egitim_epg.xml"
GRUP = "📚◆ EĞİTİM | MATEMATİK ⭕"
CLIENTS = ["tv", "web_safari", "android_vr"]

def temiz_id(ad):
    ad = ad.lower().replace("ı","i").replace("ş","s").replace("ğ","g").replace("ü","u").replace("ö","o").replace("ç","c").replace("i̇","i")
    return re.sub(r'[^a-z0-9]+','',ad)[:60] + ".youtube"

def link_logo_al(url):
    for client in CLIENTS:
        cmd = ["yt-dlp","-g",
               "-f","18/22/best[height<=720][vcodec!=none][acodec!=none]/best",
               "--print","%(thumbnail)s",
               "--no-playlist",
               "--cookies","cookies.txt",
               "--remote-components","ejs:【entity-github¦canonical_name=github】",
               "--extractor-args",f"youtube:player_client={client}",
               url]
        link, logo = None, ""
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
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
gorulen = {}
for satir in open(GIRIS, encoding="utf-8"):
    satir = satir.strip()
    if not satir or satir.startswith("#"):
        continue
    p = [x.strip() for x in satir.split("|", 1)]
    ad, url = p[0], p[1]
    print(f"[{ad}] aranıyor...")
    hata = 0
    for i, (u, baslik) in enumerate(playlist_videolari(url), 1):
        isim = f"{ad} {i:02d} - {baslik}"[:90].replace('"',"'")
        link, logo = link_logo_al(u)
        if link:
            hata = 0
            print(f"[{isim}] OK")
            tid = temiz_id(isim)
            if tid in gorulen:
                gorulen[tid] += 1
                tid = tid.replace(".youtube", f"{gorulen[tid]}.youtube")
            else:
                gorulen[tid] = 1
            kanallar.append((isim, logo, link, tid))
        else:
            hata += 1
            print(f"[{isim}] bulunamadı")
            if hata >= 3:
                print("3 ust uste 403, bu playlist durduruldu")
                break

if not kanallar:
    print("Hic video yok, egitim.m3u ve 68.m3u korunuyor")
    raise SystemExit(0)

satirlar = []
for ad, logo, link, tid in kanallar:
    satirlar.append(f'#EXTINF:-1 tvg-id="{tid}" tvg-name="{ad} YouTube" tvg-logo="{logo}" group-title="{GRUP}",{ad} YouTube ⭕\n{link}\n')

with open(CIKTI, "w", encoding="utf-8") as out:
    out.write("#EXTM3U\n")
    out.writelines(satirlar)

eski = []
if os.path.exists(HEDEF):
    atla = False
    for s in open(HEDEF, encoding="utf-8", errors="ignore"):
        if s.startswith("#EXTINF"):
            atla = ("EĞİTİM |" in s)
            if atla:
                continue
        elif atla:
            atla = False
            continue
        if s.strip() and not s.startswith("#EXTM3U"):
            eski.append(s if s.endswith("\n") else s + "\n")

with open(HEDEF, "w", encoding="utf-8") as out:
    out.write("#EXTM3U\n")
    out.writelines(eski)
    out.writelines(satirlar)

bas = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S +0000")
with open(EPG, "w", encoding="utf-8") as e:
    e.write('<?xml version="1.0" encoding="UTF-8"?>\n<tv>\n')
    for ad, logo, link, tid in kanallar:
        e.write(f'<channel id="{tid}"><display-name>{escape(ad)} YouTube</display-name></channel>\n')
        e.write(f'<programme start="{bas}" stop="20991231235959 +0000" channel="{tid}"><title>{escape(ad)}</title><desc>Yayın YouTube üzerinden gelmektedir, kanalın açılması gecikebilir.</desc></programme>\n')
    e.write("</tv>\n")

print(f"Bitti: {len(kanallar)} video -> {CIKTI} + {HEDEF} en alti + {EPG}")
def link_logo_al(url):
    for client in CLIENTS:
        cmd=["yt-dlp","-g","-f","18/22/best[height<=720][vcodec!=none][acodec!=none]/best",
             "--print","%(thumbnail)s","--no-playlist","--cookies","cookies.txt",
             "--remote-components","ejs:github",
             "--extractor-args",f"youtube:player_client={client}",url]
        try:
            r=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
            link=logo=""
            for s in r.stdout.strip().splitlines():
                s=s.strip()
                if "googlevideo" in s: link=link or s
                elif s.startswith("http") and not logo: logo=s
            if link:
                print(f"  client={client} oldu"); return link,logo
            print(f"  client={client} olmadi: {r.stderr.strip()[-200:]}")
        except Exception as e: print(f"  client={client} hata: {e}")
    return None,""

def playlist_videolari(url):
    liste_id=parse_qs(urlparse(url).query).get("list",[None])[0]
    if liste_id and len(liste_id)<20: print(f"  UYARI playlist ID eksik olabilir: {liste_id}")
    hedef=f"https://www.youtube.com/playlist?list={liste_id}" if liste_id else url
    cmd=["yt-dlp","--flat-playlist","--no-warnings","--print","%(id)s|%(title)s",
         "--cookies","cookies.txt","--extractor-args","youtube:player_client=tv,ios,web",hedef]
    liste=[]
    try:
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
        for s in r.stdout.strip().splitlines():
            if "|" in s:
                vid,baslik=s.strip().split("|",1)
                if vid and vid!="NA": liste.append((f"https://www.youtube.com/watch?v={vid}",baslik.strip()))
        if not liste: print(r.stderr[-600:])
    except Exception as e: print(e)
    liste.reverse(); print(f"  playlistte {len(liste)} video bulundu"); return liste

kanallar=[]; gorulen={}
for satir in open(GIRIS,encoding="utf-8"):
    satir=satir.strip()
    if not satir or satir.startswith("#") or "|" not in satir: continue
    ad,url=[x.strip() for x in satir.split("|",1)]
    grup=f"📚◆ EĞİTİM | {ad} ⭕"
    print(f"[{ad}] aranıyor...")
    ust_uste_hata=0
    for i,(u,baslik) in enumerate(playlist_videolari(url),1):
        isim=f"{i:02d} - {baslik}"[:90].replace('"',"'")
        link,logo=link_logo_al(u)
        if not link:
            print(f"[{isim}] bulunamadı"); ust_uste_hata+=1
            if ust_uste_hata>=3:
                print("3 ust uste 403, bu playlist durduruldu"); break
            continue
        ust_uste_hata=0; print(f"[{isim}] OK")
        tid=temiz_id(isim)
        if tid in gorulen:
            gorulen[tid]+=1; tid=tid.replace(".youtube",f"{gorulen[tid]}.youtube")
        else: gorulen[tid]=1
        kanallar.append((isim,logo,link,grup,tid))

if not kanallar:
    print("Hic video yok, egitim.m3u ve 68.m3u korunuyor"); raise SystemExit(0)

satirlar=[]
for ad,logo,link,grup,tid in kanallar:
    satirlar.append(f'#EXTINF:-1 tvg-id="{tid}" tvg-name="{ad} YouTube" tvg-logo="{logo}" group-title="{grup}",{ad} YouTube ⭕\n{link}\n')

with open(CIKTI,"w",encoding="utf-8") as out:
    out.write("#EXTM3U\n"); out.writelines(satirlar)

# 68.m3u: eski egitim gruplarini sil, en alta ekle
eski=[]
if os.path.exists(HEDEF):
    icerik=open(HEDEF,encoding="utf-8",errors="ignore").read().splitlines(True)
    atla=False
    for s in icerik:
        if s.startswith("#EXTINF"):
            atla=('EĞİTİM |' in s)
            if atla: continue
        elif atla:
            atla=False; continue
        if s.strip() and not s.startswith("#EXTM3U"): eski.append(s if s.endswith("\n") else s+"\n")
with open(HEDEF,"w",encoding="utf-8") as out:
    out.write("#EXTM3U\n"); out.writelines(eski); out.writelines(satirlar)

bas=datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S +0000")
with open(EPG,"w",encoding="utf-8") as e:
    e.write('<?xml version="1.0" encoding="UTF-8"?>\n<tv>\n')
    for ad,logo,link,grup,tid in kanallar:
        e.write(f'<channel id="{tid}"><display-name>{escape(ad)} YouTube</display-name></channel>\n')
        e.write(f'<programme start="{bas}" stop="20991231235959 +0000" channel="{tid}"><title>{escape(ad)}</title><desc>Yayın YouTube üzerinden gelmektedir, kanalın açılması gecikebilir.</desc></programme>\n')
    e.write("</tv>\n")
print(f"Bitti: {len(kanallar)} video -> {CIKTI} + {HEDEF} en alti + {EPG}")
