#DIZI":"🔳◆ DİZİ | YOUTUBE", "RADYO":"⏹️ RADYO | MUZİK 📻", "HABER":"🟦◆ HABER 📰"}

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import subprocess, re, json, os, sys, time
from datetime import datetime, timezone

GIRIS="streams.txt"
HEDEF="68.m3u"
CIKTI="dizi_canli.m3u"
EPG="dizi_canli_epg.xml"
GRUPLAR={"DIZI":"🔳◆ DİZİ | YOUTUBE", "RADYO":"⏹️ RADYO | MUZİK 📻", "HABER":"🟦◆ HABER 📰"}
ANAHTAR={"HABER":"HABER", "DIZI":"DIZI | YOUTUBE", "RADYO":"RADYO | MUZIK"}
# (client, cookie kullan mi) - DVR'siz verenler once, cookiesiz
CLIENTLAR=[("tv",False),("android_vr",False),("ios",False),("web_safari",True),("tv",True)]
UA="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"

print(f"cookies.txt: {os.path.getsize('cookies.txt') if os.path.exists('cookies.txt') else 0} byte")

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

def m3u8_durumu(d):
    """(dvr_siz_var, dvr_li_var)"""
    dvrsiz=dvrli=False
    for f in d.get("formats",[]):
        u=f.get("url","")
        if "googlevideo" not in u: continue
        if f.get("acodec") in (None,"none") or f.get("vcodec") in (None,"none"): continue
        if str(f.get("format_id")) in ("22","18"): continue
        if not str(f.get("protocol","")).startswith("m3u8"): continue
        if (f.get("height") or 0)>720: continue
        if "playlist_type/DVR" in u: dvrli=True
        else: dvrsiz=True
    return dvrsiz,dvrli

def yt(url, ekstra=[]):
    yedek=None
    for client,cookie in CLIENTLAR:
        cmd=["yt-dlp","-J","--no-warnings","--ignore-errors",
             "--js-runtimes","deno","--remote-components","ejs:github",
             "--sleep-requests","1",
             "--extractor-args",f"youtube:player_client={client}"]
        if cookie and os.path.exists("cookies.txt"):
            cmd+=["--cookies","cookies.txt"]
        cmd+=ekstra+[url]
        try:
            r=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
            if r.returncode==0 and r.stdout.strip():
                d=json.loads(r.stdout)
                if "--flat-playlist" in ekstra:
                    if d.get("entries"):
                        print(f"  client={client} OK"); return d
                elif d.get("formats"):
                    dvrsiz,dvrli=m3u8_durumu(d)
                    if dvrsiz:
                        print(f"  client={client} OK (DVR'siz)"); return d
                    if dvrli:
                        print(f"  client={client} sadece DVR'li verdi, digerine geciliyor")
                        yedek=yedek or d
                    else:
                        print(f"  client={client} m3u8 yok, geciliyor")
            else:
                hata=(r.stderr or "")
                if "rate-limited" in hata:
                    print(f"  client={client} RATE LIMIT, 20sn bekleniyor"); time.sleep(20)
                else:
                    print(f"  client={client} olmadi: {hata.strip()[-100:]}")
        except Exception as e:
            print(f"  client={client} hata: {e}")
        time.sleep(3)
    if yedek:
        print("  DVR'siz bulunamadi, DVR'li yedek kullaniliyor (Televizo'da acilmayabilir)")
    return yedek

def link_logo(d):
    logo=d.get("thumbnail","")
    th=d.get("thumbnails") or []
    if th: logo=max(th,key=lambda x:(x.get("width") or 0)).get("url",logo)
    aday=[]
    for f in d.get("formats",[]):
        u=f.get("url","")
        if "googlevideo" not in u: continue
        if f.get("acodec") in (None,"none") or f.get("vcodec") in (None,"none"): continue
        if str(f.get("format_id")) in ("22","18"): continue
        if not str(f.get("protocol","")).startswith("m3u8"): continue
        h=f.get("height") or 0
        if h>720: continue
        # once DVR'siz, sonra 720 > 480 > 360
        puan=(0 if "playlist_type/DVR" in u else 1, 1 if h==720 else 0, h, f.get("tbr") or 0)
        aday.append((puan,u,f.get("format_id"),h))
    if aday:
        en=max(aday)
        print(f"  secilen format={en[2]} {en[3]}p m3u8 {'DVR' if 'playlist_type/DVR' in en[1] else 'DVRSIZ'}")
        return en[1],logo
    print("  m3u8 format bulunamadi!")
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
        for i,u in enumerate(canlilar[:3],1):
            dd=yt(u,["--no-playlist"])
            if dd:
                link,logo=link_logo(dd)
                print(f"[{ad}] baslik={dd.get('title')} canli={dd.get('is_live')} link={'var' if link else 'yok'}")
                if link: sonuc.append((ad if len(canlilar)==1 else f"{ad} {i}",logo,link,tip))
            time.sleep(3)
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
    time.sleep(3)

if not kanallar:
    print("0 kanal bulundu, eski liste korundu, yazilmadi"); sys.exit(0)

# tvg-id tekillestir: ayni isim tekrar ederse kurtlarvadisi2.youtube olur
gorulen={}; kanallar_id=[]
for ad,logo,link,tip in kanallar:
    tid=temiz_id(ad)
    if tid in gorulen:
        gorulen[tid]+=1
        tid=tid.replace(".youtube",f"{gorulen[tid]}.youtube")
    else:
        gorulen[tid]=1
    kanallar_id.append((ad,logo,link,tip,tid))

yeni_gruplar={t:[] for t in GRUPLAR}
for ad,logo,link,tip,tid in kanallar_id:
    yeni_gruplar[tip].append(
        f'#EXTINF:-1 tvg-id="{tid}" tvg-name="{ad} YouTube" tvg-logo="{logo}" group-title="{GRUPLAR[tip]}",{ad} YouTube ⭕\n'
        f'#EXTVLCOPT:http-user-agent={UA}\n'
        f'#EXTVLCOPT:http-referrer=https://www.youtube.com/\n{link}\n')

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
    for ad,logo,link,tip,tid in kanallar_id:
        e.write(f'<channel id="{tid}"><display-name>{ad} YouTube</display-name></channel>\n')
        e.write(f'<programme start="{bas}" stop="20991231235959 +0000" channel="{tid}"><title>{ad} Canli</title><desc>Yayin YouTube uzerinden gelmektedir, kanalin acilmasi gecikebilir.</desc></programme>\n')
    e.write("</tv>\n")
print(f"Bitti: {len(kanallar)} kanal -> {HEDEF}")
