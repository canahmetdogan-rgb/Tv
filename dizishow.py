#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import requests, re, time, html, os
BASE="https://www.showtv.com.tr"; HEDEF="dizishow.m3u"; ANA="68.m3u"; KANAL="show"
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"; BEKLEME=0.2
S=requests.Session(); S.headers.update({"User-Agent":UA,"Referer":BASE+"/"})
DIZILER=[
    ("Sevdan Bir Ates","sevdan-bir-ates"),
    ("Kizilcik Serbeti","kizilcik-serbeti"),
    ("Menekse","menekse"),
    ("Cevher","cevher"),
]

def get(u):
    try:
        r=S.get(u,timeout=15); return r if r.status_code==200 else None
    except Exception: return None
def temiz(u):
    u=html.unescape(u).strip().replace("\\/","/")
    return "https:"+u if u.startswith("//") else BASE+u if u.startswith("/") else u
def logo(slug):
    for u in [f"{BASE}/dizi/{slug}",f"{BASE}/{slug}",f"{BASE}/dizi/tanitim/{slug}"]:
        r=get(u)
        if r:
            m=re.search(r'property=["\']og:image["\'][^>]+content=["\']([^"\']+)',html.unescape(r.text),re.I)
            if m: return temiz(m.group(1))
    return ""
def m3u8(url):
    r=get(url)
    if not r: return None
    t=html.unescape(r.text).replace("\\/","/")
    for pat in [r'https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*',r'https?://[^\s"\'<>]+\.mp4[^\s"\'<>]*']:
        for m in re.finditer(pat,t):
            u=m.group(0)
            if not any(k in u.lower() for k in ("fragman","teaser","intro","on-izleme")): return u
    m=re.search(r'itemprop=["\']embedURL["\'][^>]+href=["\']([^"\']+)',t,re.I)
    if m:
        r2=get(temiz(m.group(1)))
        if r2:
            m2=re.search(r'https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*',html.unescape(r2.text).replace("\\/","/"))
            if m2: return m2.group(0)
    return None
def aday(slug,n):
    if n==1:
        return [f"{BASE}/dizi/{slug}/bolumler/1-bolum",f"{BASE}/dizi/{slug}/bolumler/ilk-bolum",
                f"{BASE}/{slug}/bolumler/1-bolum",f"{BASE}/{slug}/bolumler/ilk-bolum",
                f"{BASE}/{slug}/bolumler/{slug}-ilk-bolum",f"{BASE}/{slug}-ilk-bolum",
                f"{BASE}/{slug}-1-bolum",f"{BASE}/dizi/{slug}/bolumler/{slug}-1-bolum"]
    return [f"{BASE}/dizi/{slug}/bolumler/{n}-bolum",f"{BASE}/dizi/{slug}/bolumler/{slug}-{n}-bolum",
            f"{BASE}/{slug}/bolumler/{n}-bolum",f"{BASE}/{slug}/bolumler/{slug}-{n}-bolum",
            f"{BASE}/{slug}-{n}-bolum",f"{BASE}/dizi/{slug}-{n}-bolum"]
def bolumler(slug):
    found={}
    for u in [f"{BASE}/dizi/{slug}",f"{BASE}/dizi/{slug}/bolumler",f"{BASE}/{slug}",f"{BASE}/{slug}/bolumler"]:
        r=get(u)
        if not r: continue
        t=html.unescape(r.text).replace("\\/","/")
        for href in re.findall(r'href=["\']([^"\']+)["\']',t,re.I):
            if slug not in href: continue
            if any(k in href.lower() for k in ("fragman","sahne","ozet","on-izleme")): continue
            if "ilk-bolum" in href.lower():
                found.setdefault(1,temiz(href)); continue
            m=re.search(r'(?:^|[-/])(\d+)-bolum',href)
            if m: found.setdefault(int(m.group(1)),temiz(href))
        time.sleep(BEKLEME)
    print(f"    Liste: {sorted(found)[:5]} ... {sorted(found)[-5:] if found else []}")
    ust=max(found.keys(),default=0)
    bos=0; n=1
    while n<=250 and bos<3:
        if n in found: bos=0; n+=1; continue
        for u in aday(slug,n):
            if m3u8(u):
                found[n]=u; print(f"    Bulundu: {n} -> {u}"); bos=0; break
        else:
            if n>ust: bos+=1
            else: print(f"    {n}. Bolum bulunamadi")
        n+=1; time.sleep(BEKLEME)
    return sorted(found.items())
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
    for g,s in gruplar.items(): cikti.extend(s); print(f"{g}: {len(s)//2} bolum")
    open(ANA,"w",encoding="utf-8").write("\n".join(cikti)+"\n")
def main():
    gruplar={}
    for isim,slug in DIZILER:
        isim_u=isim.upper(); grup=f"🔳◆ DİZİ | {isim_u} ⭕"; print(f"\n{isim_u} - {slug}")
        lg=logo(slug); satir=[]
        for no,url in bolumler(slug):
            v=m3u8(url)
            if v:
                satir.append(f'#EXTINF:-1 tvg-id="{slug}.{KANAL}" tvg-name="{isim_u} {no}. Bolum" tvg-logo="{lg}" group-title="{grup}",{isim_u} - {no}. Bolum')
                satir.append(v); print(f"    Bolum {no} OK")
            else:
                print(f"    Bolum {no} video yok -> {url}")
            time.sleep(BEKLEME)
        if satir: gruplar[grup]=satir
        else: print(f"    {isim_u} hic bolum gelmedi, grup yazilmadi")
    with open(HEDEF,"w",encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for s in gruplar.values(): f.write("\n".join(s)+"\n")
    if gruplar: ana_ekle(gruplar)
    print(f"✅ {HEDEF} + {ANA}")
if __name__=="__main__": main()
