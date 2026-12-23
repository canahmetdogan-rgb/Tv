#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import requests, re, time, html, os
BASE="https://www.atv.com.tr"; HEDEF="diziatv.m3u"; ANA="68.m3u"; KANAL="atv"
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"; BEKLEME=0.2
S=requests.Session(); S.headers.update({"User-Agent":UA,"Referer":BASE+"/"})
DIZILER=[
    ("Alti Ustu Istanbul","alti-ustu-istanbul"),
    ("Gunesin Dogdugu Yer","gunesin-dogdugu-yer"),
    ("Hamal","hamal"),
    ("Adana Ayazi","adana-ayazi"),
]

def get(u):
    try:
        r=S.get(u,timeout=15); return r if r.status_code==200 else None
    except Exception: return None
def temiz(u):
    u=html.unescape(u).strip().replace("\\/","/").split("?")[0].split("#")[0]
    return "https:"+u if u.startswith("//") else BASE+u if u.startswith("/") else u
def sayfalar(slug):
    return [f"{BASE}/{slug}",f"{BASE}/{slug}/bolumler",f"{BASE}/dizi/{slug}",
            f"{BASE}/dizi/{slug}/bolumler",f"{BASE}/{slug}/fragmanlar",f"{BASE}/{slug}/videolar"]
def logo(slug):
    for u in sayfalar(slug):
        r=get(u)
        if r:
            m=re.search(r'property=["\']og:image["\'][^>]+content=["\']([^"\']+)',html.unescape(r.text),re.I)
            if m: return temiz(m.group(1))
    return ""
def video_bul(t,fragman=False):
    for pat in [r'https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*',r'https?://[^\s"\'<>]+\.mp4[^\s"\'<>]*']:
        for m in re.finditer(pat,t):
            u=m.group(0)
            if fragman: return u
            if not any(k in u.lower() for k in ("fragman","teaser","intro","tanitim")): return u
    return None
def m3u8(url,fragman=False):
    r=get(url)
    if not r: return None
    t=html.unescape(r.text).replace("\\/","/")
    v=video_bul(t,fragman)
    if v: return v
    # embedURL + iframe icine de bak
    for pat in [r'itemprop=["\']embedURL["\'][^>]+href=["\']([^"\']+)',
                r'<iframe[^>]+src=["\']([^"\']+)']:
        for m in re.finditer(pat,t,re.I):
            r2=get(temiz(m.group(1)))
            if r2:
                v=video_bul(html.unescape(r2.text).replace("\\/","/"),fragman)
                if v: return v
    return None
def aday(slug,n):
    if n==1:
        return [f"{BASE}/{slug}/bolumler/1-bolum",f"{BASE}/{slug}/bolumler/ilk-bolum",
                f"{BASE}/{slug}/bolumler/{slug}-1-bolum",f"{BASE}/{slug}/bolumler/{slug}-ilk-bolum",
                f"{BASE}/{slug}-ilk-bolum",f"{BASE}/{slug}-1-bolum",
                f"{BASE}/dizi/{slug}/bolumler/1-bolum",f"{BASE}/dizi/{slug}/bolumler/ilk-bolum"]
    return [f"{BASE}/{slug}/bolumler/{n}-bolum",f"{BASE}/{slug}/bolumler/{slug}-{n}-bolum",
            f"{BASE}/{slug}-{n}-bolum",f"{BASE}/dizi/{slug}/bolumler/{n}-bolum",
            f"{BASE}/dizi/{slug}/bolumler/{slug}-{n}-bolum"]
def linkleri_ayikla(t,slug,bolum,fragman):
    # href + JSON icindeki tum slug'li yollar
    yollar=set(re.findall(r'href=["\']([^"\']+)["\']',t,re.I))
    yollar|=set(re.findall(r'["\']((?:https?://[^"\']*)?/[^"\']*'+re.escape(slug)+r'[^"\']*)["\']',t))
    yeni=0
    for href in yollar:
        if slug not in href: continue
        low=href.lower()
        if "fragman" in low or "tanitim" in low:
            if temiz(href) not in fragman: fragman.append(temiz(href))
            continue
        if any(k in low for k in ("sahne","ozet","on-izleme","galeri","haber")): continue
        if "ilk-bolum" in low:
            if 1 not in bolum: bolum[1]=temiz(href); yeni+=1
            continue
        m=re.search(r'(?:^|[-/])(\d+)-bolum',href)
        if m and int(m.group(1)) not in bolum:
            bolum[int(m.group(1))]=temiz(href); yeni+=1
    return yeni
def linkleri_topla(slug):
    bolum, fragman = {}, []
    for u in sayfalar(slug):
        r=get(u)
        if r: linkleri_ayikla(html.unescape(r.text).replace("\\/","/"),slug,bolum,fragman)
        time.sleep(BEKLEME)
    # SAYFALAMA: liste sadece son bolumleri gosteriyor, eskiler sonraki sayfada
    for sayfa in range(2,11):
        yeni=0
        for kalip in ("{b}/{s}/bolumler?sayfa={p}","{b}/{s}/bolumler?page={p}",
                      "{b}/{s}/bolumler?p={p}","{b}/dizi/{s}/bolumler?sayfa={p}"):
            r=get(kalip.format(b=BASE,s=slug,p=sayfa))
            if r:
                yeni+=linkleri_ayikla(html.unescape(r.text).replace("\\/","/"),slug,bolum,fragman)
            time.sleep(BEKLEME)
        print(f"    Sayfa {sayfa}: +{yeni} bolum (toplam {len(bolum)})")
        if yeni==0: break
    return bolum, fragman
def bolumler(slug):
    found, fragmanlar = linkleri_topla(slug)
    print(f"    Liste: {sorted(found)} fragman={len(fragmanlar)}")
    ust=max(found.keys(),default=0)
    bos=0; n=1
    while n<=100 and bos<3:
        if n in found: bos=0; n+=1; continue
        for u in aday(slug,n):
            if m3u8(u):
                found[n]=u; print(f"    Bulundu: {n} -> {u}"); bos=0; break
        else:
            if n>ust: bos+=1
            else: print(f"    {n}. Bolum bulunamadi")
        n+=1; time.sleep(BEKLEME)
    return sorted(found.items()), fragmanlar
def ana_ekle(gruplar):
    eski=open(ANA,encoding="utf-8",errors="ignore").read().splitlines() if os.path.exists(ANA) else ["#EXTM3U"]
    if not eski or not eski[0].startswith("#EXTM3U"): eski=["#EXTM3U"]+eski
    cikti=[eski[0]]; i=1
    while i<len(eski):
        if eski[i].startswith("#EXTINF"):
            m=re.search(r'group-title="([^"]*)"',eski[i])
            if m and m.group(1) in gruplar:
                i+=1
                while i<len(eski) and not eski[i].startswith("#EXTINF"): i+=1
                continue
        cikti.append(eski[i]); i+=1
    for g,s in gruplar.items(): cikti.extend(s); print(f"{g}: {len(s)//2} kayit")
    open(ANA,"w",encoding="utf-8").write("\n".join(cikti)+"\n")
def main():
    gruplar={}
    for isim,slug in DIZILER:
        isim_u=isim.upper(); grup=f"🔳◆ DİZİ | {isim_u} ⭕"; print(f"\n{isim_u} - {slug}")
        lg=logo(slug); satir=[]
        eps, fragmanlar = bolumler(slug)
        for no,url in eps:
            v=m3u8(url)
            if v:
                satir.append(f'#EXTINF:-1 tvg-id="{slug}.{KANAL}" tvg-name="{isim_u} {no}. Bolum" tvg-logo="{lg}" group-title="{grup}",{isim_u} - {no}. Bolum')
                satir.append(v); print(f"    Bolum {no} OK")
            else:
                print(f"    Bolum {no} video yok -> {url}")
            time.sleep(BEKLEME)
        if not satir and fragmanlar:
            i=0
            for url in fragmanlar:
                if i>=3: break
                v=m3u8(url,fragman=True)
                if v:
                    i+=1
                    satir.append(f'#EXTINF:-1 tvg-id="{slug}.{KANAL}" tvg-name="{isim_u} Fragman {i}" tvg-logo="{lg}" group-title="{grup}",{isim_u} - Fragman {i}')
                    satir.append(v); print(f"    Fragman {i} OK -> {url}")
                time.sleep(BEKLEME)
        if satir: gruplar[grup]=satir
        else: print(f"    {isim_u} bolum de fragman da gelmedi")
    with open(HEDEF,"w",encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for s in gruplar.values(): f.write("\n".join(s)+"\n")
    if gruplar: ana_ekle(gruplar)
    print(f"✅ {HEDEF} + {ANA}")
if __name__=="__main__": main()
