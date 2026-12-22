#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import subprocess, re, json, os, sys
from datetime import datetime, timezone

GIRIS="streams.txt"; HEDEF="68.m3u"; CIKTI="dizi_canli.m3u"; EPG="dizi_canli_epg.xml"
GRUPLAR={"DIZI":"🔳◆ DİZİ | YOUTUBE", "RADYO":"⏹️ RADYO | MUZİK 📻", "HABER":"🟦◆ HABER 📰"}
ANAHTAR={"HABER":"HABER", "DIZI":"DIZI | YOUTUBE", "RADYO":"RADYO | MUZIK"}
CLIENTLAR=["android_vr","ios","tv","web_safari","mweb","web","tv_embedded"]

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
    m=re.search(r'group-title="([^"]*)"', icerik)
    if not m: return None
    n=norm(m.group(1))
    for t,a in ANAHTAR.items():
        if a in n: return t
    return None

def yt(url, ekstra=[]):
    son_hata=""
    for client in CLIENTLAR:
        cmd=["yt-dlp","-J","--no-warnings","--ignore-errors","--cookies","cookies.txt",
             "--js-runtimes","deno",
             "--remote-components","ejs:【entity-github¦canonical_name=github】",
             "--extractor-args",f"youtube:player_client={client}"]+ekstra+[url]
        try:
            r=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
            if r.returncode==0 and r.stdout.strip():
                d=json.loads(r.stdout)
                if "--flat-playlist" in ekstra or d.get("formats") or d.get("entries"):
                    print(f"  client={client} OK"); return d
                print(f"  client={client} format bos"); continue
            son_hata=(r.stderr or "").strip()
            print(f"  client={client} olmadi: {son_hata[-100:]}")
            continue
        except Exception as e:
            son_hata=str(e); print(f"  client={client} hata: {e}")
    print(son_hata[-300:]); return None

def link_logo(d):
    logo=d.get("thumbnail","")
    th=d.get("thumbnails") or []
    if th: logo=max(th,key=lambda x:(x.get("width") or 0)).get("url",logo)
    aday=[]
    for f in d.get("formats",[]):
        u=f.get("url","")
        if "googlevideo" not in u: continue
        if f.get("acodec") in (None,"none") or f.get("vcodec") in (None,"none"): continue
        m3u8=1 if str(f.get("protocol","")).startswith("m3u8") else 0
        puan=(m3u8, 1 if str(f.get("format_id")) in ("22","18") else 0, f.get("height") or 0)
        aday.append((puan,u))
        print(f"    format={f.get('format_id')} {f.get('height')}p {f.get('protocol')} ses={f.get('acodec')} goruntu={f.get('vcodec')}")
    if aday: return max(aday)[1],logo
    if d.get("url") and "googlevideo" in d["url"]: return d["url"],logo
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
        if not canlilar: canlilar=[base+"/live"]
        for i,u in enumerate(canlilar,1):
            dd=yt(u,["--no-playlist"])
            if dd:
                link,logo=link_logo(dd)
                print(f"[{ad}] baslik={dd.get('title')} canli={dd.get('is_live')} link={'var' if link else 'yok'}")
                if link: sonuc.append((ad if len(canlilar)==1 else f"{ad} {i}",logo,link,tip))
        return sonuc
    d=yt(url,["--no-playlist"])
    if d:
        link,logo=link_logo(d)
        print(f"[{ad}] baslik={d.get('title')} canli={d.get('is_live')} link={'var' if link else 'yok'}")
        if link: sonuc.append((ad,logo,link,tip))
    return sonuc

kanallar=[]
for satir in open(GIRIS,encoding="utf-8"):
    satir=satir.strip()
    if not satir or satir.startswith("#"): continue
    p=[x.strip() for x in satir.split("|")]
    ad,url=p[0],p[1]
    tip=p[2].upper() if len(p)>2 and p[2].upper() in GRUPLAR else "DIZI"
    print(f"[{ad}] ({tip}) araniyor...")
    gelen=kanal_al(ad,url,tip)
    print(f"[{ad}] {'OK '+str(len(gelen)) if gelen else 'OLMADI'}")
    kanallar+=gelen

if not kanallar:
    print("0 kanal bulundu, eski liste korundu, yazilmadi"); sys.exit(0)

yeni_gruplar={t:[] for t in GRUPLAR}
for ad,logo,link,tip in kanallar:
    yeni_gruplar[tip].append(
        f'#EXTINF:-1 tvg-id="{temiz_id(ad)}" tvg-name="{ad} YouTube" tvg-logo="{logo}" group-title="{GRUPLAR[tip]}",{ad} YouTube ⭕\n'
        f'#EXTVLCOPT:http-user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36\n'
        f'#EXTVLCOPT:http-referrer=https://www.youtube.com/\n'
        f'{link}\n'
    )

with open(CIKTI,"w",encoding="utf-8") as out:
    out.write("#EXTM3U\n")
    for tip in ("HABER","DIZI","RADYO"): out.writelines(yeni_gruplar[tip])

baslik="#EXTM3U\n"; bloklar=[]
if os.path.exists(HEDEF):
    blok=[]
    for satir in open(HEDEF,encoding="utf-8",errors="ignore"):
        if satir.startswith("#EXTM3U"):
            baslik=satir if satir.endswith("\n") else satir+"\n"; continue
        if satir.startswith("#EXTINF") and blok:
            bloklar.append(blok); blok=[satir]
        else: blok.append(satir)
    if blok: bloklar.append(blok)

cikti=[]; son_yer={t:-1 for t in GRUPLAR}
for b in bloklar:
    icerik="".join(b)
    if '.youtube"' in icerik: continue
    tip=grup_tipi(icerik); cikti.append(icerik)
    if tip: son_yer[tip]=len(cikti)-1

print("Grup bulundu: " + " ".join(f"{t}={'var' if son_yer[t]>=0 else 'yok'}" for t in GRUPLAR))
for tip in sorted(GRUPLAR, key=lambda t: son_yer[t], reverse=True):
    if not yeni_gruplar[tip]: continue
    yer=son_yer[tip]+1 if son_yer[tip]>=0 else len(cikti)
    print(f"{GRUPLAR[tip]} grubuna yazildi: {len(yeni_gruplar[tip])} kanal")
    cikti[yer:yer]=yeni_gruplar[tip]

with open(HEDEF,"w",encoding="utf-8") as out:
    out.write(baslik); out.writelines(cikti)

bas=datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S +0000")
with open(EPG,"w",encoding="utf-8") as e:
    e.write('<?xml version="1.0" encoding="UTF-8"?>\n<tv>\n')
    for ad,logo,link,tip in kanallar:
        tid=temiz_id(ad)
        e.write(f'<channel id="{tid}"><display-name>{ad} YouTube</display-name></channel>\n')
        e.write(f'<programme start="{bas}" stop="20991231235959 +0000" channel="{tid}"><title>{ad} Canli</title><desc>Yayin YouTube uzerinden gelmektedir, kanalin acilmasi gecikebilir.</desc></programme>\n')
    e.write("</tv>\n")
print(f"Bitti: {len(kanallar)} kanal -> {HEDEF}")
