#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import subprocess, re, json, os
from datetime import datetime, timezone

GIRIS="streams.txt"; HEDEF="68.m3u"; CIKTI="dizi_canli.m3u"; EPG="dizi_canli_epg.xml"
GRUPLAR={"DIZI":"🔳◆ DİZİ | YOUTUBE", "RADYO":"⏹ RADYO | YOUTUBE 📻"}

def temiz_id(ad):
    ad=ad.lower().replace("ı","i").replace("ş","s").replace("ğ","g").replace("ü","u").replace("ö","o").replace("ç","c")
    return re.sub(r'[^a-z0-9]+','',ad)+".youtube"

def yt(url, ekstra=[]):
    cmd=["yt-dlp","-J","--no-warnings","--cookies","cookies.txt",
         "--extractor-args","youtube:player_client=tv,ios,web"]+ekstra+[url]
    try:
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
        if r.returncode==0 and r.stdout.strip():
            return json.loads(r.stdout)
        print(r.stderr[-300:])
    except Exception as e:
        print(e)
    return None

def link_logo(d):
    logo=d.get("thumbnail","")
    th=d.get("thumbnails") or []
    if th:
        logo=max(th,key=lambda x:(x.get("width") or 0)).get("url",logo)
    aday=[]
    for f in d.get("formats",[]):
        u=f.get("url","")
        if "googlevideo" not in u: continue
        ses=f.get("acodec") not in (None,"none")
        goruntu=f.get("vcodec") not in (None,"none")
        m3u8=1 if str(f.get("protocol","")).startswith("m3u8") else 0
        if ses:
            aday.append(((m3u8,1 if (ses and goruntu) else 0,f.get("height") or 0),u))
    if aday:
        return max(aday)[1],logo
    if d.get("url") and "googlevideo" in d["url"]:
        return d["url"],logo
    return None,logo

def kanal_al(ad,url,tip):
    sonuc=[]
    if "/@" in url and "watch?v=" not in url:
        base=url.rstrip("/").replace("/live","").replace("/streams","")
        d=yt(base+"/streams",["--flat-playlist","--playlist-items","1:20"])
        canlilar=[]
        if d:
            for e in d.get("entries") or []:
                if e.get("is_live") or e.get("live_status")=="is_live":
                    canlilar.append(e.get("url") or f"https://www.youtube.com/watch?v={e.get('id')}")
        print(f"[{ad}] {len(canlilar)} canli bulundu")
        if not canlilar:
            canlilar=[base+"/live"]
        for i,u in enumerate(canlilar,1):
            dd=yt(u,["--no-playlist"])
            if dd:
                link,logo=link_logo(dd)
                print(f"[{ad}] baslik={dd.get('title')} canli={dd.get('is_live')} link={'var' if link else 'yok'}")
                if link:
                    sonuc.append((ad if len(canlilar)==1 else f"{ad} {i}",logo,link,tip))
        return sonuc
    d=yt(url,["--no-playlist"])
    if d:
        link,logo=link_logo(d)
        print(f"[{ad}] baslik={d.get('title')} canli={d.get('is_live')} link={'var' if link else 'yok'}")
        if link:
            sonuc.append((ad,logo,link,tip))
    return sonuc

kanallar=[]
for satir in open(GIRIS,encoding="utf-8"):
    satir=satir.strip()
    if not satir or satir.startswith("#"): continue
    p=[x.strip() for x in satir.split("|")]
    ad,url=p[0],p[1]
    tip="RADYO" if len(p)>2 and p[2].upper()=="RADYO" else "DIZI"
    print(f"[{ad}] ({tip}) araniyor...")
    gelen=kanal_al(ad,url,tip)
    print(f"[{ad}] {'OK '+str(len(gelen)) if gelen else 'OLMADI'}")
    kanallar+=gelen

# Gruplara ayir
yeni_gruplar={"DIZI":[],"RADYO":[]}
for ad,logo,link,tip in kanallar:
    yeni_gruplar[tip].append(f'#EXTINF:-1 tvg-id="{temiz_id(ad)}" tvg-name="{ad} YouTube" tvg-logo="{logo}" group-title="{GRUPLAR[tip]}",{ad} YouTube ⭕\n{link}\n')

with open(CIKTI,"w",encoding="utf-8") as out:
    out.write("#EXTM3U\n")
    out.writelines(yeni_gruplar["DIZI"])
    out.writelines(yeni_gruplar["RADYO"])

# 68.m3u: grubun oldugu yere yaz, yerini degistirme
baslik="#EXTM3U\n"
bloklar=[]
if os.path.exists(HEDEF):
    blok=[]
    for satir in open(HEDEF,encoding="utf-8",errors="ignore"):
        if satir.startswith("#EXTM3U"):
            baslik=satir if satir.endswith("\n") else satir+"\n"; continue
        if satir.startswith("#EXTINF") and blok:
            bloklar.append(blok); blok=[satir]
        else:
            blok.append(satir)
    if blok: bloklar.append(blok)

cikti=[]
yerlestirildi={"DIZI":False,"RADYO":False}
for b in bloklar:
    icerik="".join(b)
    tip=None
    for t,g in GRUPLAR.items():
        if g in icerik:
            tip=t; break
    if tip:
        # Eski grubun ilk yerine yenilerini koy, eskileri at
        if not yerlestirildi[tip]:
            cikti.extend(yeni_gruplar[tip])
            yerlestirildi[tip]=True
            print(f"{GRUPLAR[tip]} grubunun yerine yazildi: {len(yeni_gruplar[tip])} kanal")
        continue
    cikti.extend(b)

# Grup dosyada hic yoksa en uste koy
eksikler=[]
for tip in ("DIZI","RADYO"):
    if not yerlestirildi[tip] and yeni_gruplar[tip]:
        print(f"{GRUPLAR[tip]} grubu yoktu, en uste acildi")
        eksikler.extend(yeni_gruplar[tip])

with open(HEDEF,"w",encoding="utf-8") as out:
    out.write(baslik)
    out.writelines(eksikler)
    out.writelines(cikti)

bas=datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S +0000")
with open(EPG,"w",encoding="utf-8") as e:
    e.write('<?xml version="1.0" encoding="UTF-8"?>\n<tv>\n')
    for ad,logo,link,tip in kanallar:
        tid=temiz_id(ad)
        e.write(f'<channel id="{tid}"><display-name>{ad} YouTube</display-name></channel>\n')
        e.write(f'<programme start="{bas}" stop="20991231235959 +0000" channel="{tid}"><title>{ad} Canli</title><desc>Yayin YouTube uzerinden gelmektedir, kanalin acilmasi gecikebilir.</desc></programme>\n')
    e.write("</tv>\n")

print(f"Bitti: {len(kanallar)} kanal -> {HEDEF}")
