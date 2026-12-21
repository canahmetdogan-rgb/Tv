#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import subprocess, re, json, os, sys
from datetime import datetime, timezone

GIRIS="streams.txt"; HEDEF="68.m3u"; CIKTI="dizi_canli.m3u"; EPG="dizi_canli_epg.xml"
GRUPLAR={"DIZI":"🔳◆ DİZİ | YOUTUBE", "RADYO":"⏹️  RADYO | MUZİK 📻"}
ANAHTAR={"DIZI":"DIZI | YOUTUBE", "RADYO":"RADYO | MUZIK"}
CLIENTLAR=["tv","ios","web_safari","android_vr","mweb","web"]

if os.path.exists("cookies.txt"):
    print(f"cookies.txt: {os.path.getsize('cookies.txt')} byte")
else:
    print("UYARI: cookies.txt YOK")

def temiz_id(ad):
    ad=ad.lower().replace("ı","i").replace("ş","s").replace("ğ","g").replace("ü","u").replace("ö","o").replace("ç","c")
    return re.sub(r'[^a-z0-9]+','',ad)+".youtube"

def norm(s):
    s=s.upper().replace("İ","I").replace("ı","I").replace("Ş","S").replace("Ğ","G").replace("Ü","U").replace("Ö","O").replace("Ç","C")
    return re.sub(r'\s+',' ',s)

def grup_tipi(icerik):
    n=norm(icerik)
    for t,a in ANAHTAR.items():
        if a in n:
            return t
    return None

def yt(url, ekstra=[]):
    son_hata=""
    for client in CLIENTLAR:
        cmd=["yt-dlp","-J","--no-warnings","--cookies","cookies.txt",
             "--remote-components","ejs:【entity-github¦canonical_name=github】",
             "--extractor-args",f"youtube:player_client={client}"]+ekstra+[url]
        try:
            r=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
            if r.returncode==0 and r.stdout.strip():
                print(f"  client={client} OK")
                return json.loads(r.stdout)
            son_hata=r.stderr.strip()
            if "Sign in to confirm" not in son_hata and "bot" not in son_hata.lower():
                break
            print(f"  client={client} bot yedi, digeri deneniyor")
        except Exception as e:
            son_hata=str(e)
    print(son_hata[-300:])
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

if not kanallar:
    print("0 kanal bulundu, eski liste korundu, yazilmadi")
    sys.exit(0)

yeni_gruplar={"DIZI":[],"RADYO":[]}
for ad,logo,link,tip in kanallar:
    yeni_gruplar[tip].append(f'#EXTINF:-1 tvg-id="{temiz_id(ad)}" tvg-name="{ad} YouTube" tvg-logo="{logo}" group-title="{GRUPLAR[tip]}",{ad} YouTube ⭕\n{link}\n')

with open(CIKTI,"w",encoding="utf-8") as out:
    out.write("#EXTM3U\n")
    out.writelines(yeni_gruplar["DIZI"])
    out.writelines(yeni_gruplar["RADYO"])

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

# Mevcut kanallari koru, sadece bizim onceki .youtube kanallarimizi at
cikti=[]  # her eleman bir kanal blogu (metin)
son_yer={"DIZI":-1,"RADYO":-1}
for b in bloklar:
    icerik="".join(b)
    if '.youtube"' in icerik:
        continue
    tip=grup_tipi(icerik)
    cikti.append(icerik)
    if tip:
        son_yer[tip]=len(cikti)-1

print(f"Grup bulundu: DIZI={'var' if son_yer['DIZI']>=0 else 'yok'} RADYO={'var' if son_yer['RADYO']>=0 else 'yok'}")

# Sondan basa ekle ki yerler kaymasin
for tip in sorted(("DIZI","RADYO"), key=lambda t: son_yer[t], reverse=True):
    if not yeni_gruplar[tip]:
        continue
    if son_yer[tip]>=0:
        yer=son_yer[tip]+1
        print(f"{GRUPLAR[tip]} grubunun icine, en alta yazildi: {len(yeni_gruplar[tip])} kanal")
    else:
        yer=len(cikti)
        print(f"{GRUPLAR[tip]} grubu yoktu, dosyanin en altina yazildi: {len(yeni_gruplar[tip])} kanal")
    cikti[yer:yer]=yeni_gruplar[tip]

with open(HEDEF,"w",encoding="utf-8") as out:
    out.write(baslik)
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
