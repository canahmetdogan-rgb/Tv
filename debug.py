#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import requests, re
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36",
     "Accept-Language": "tr-TR,tr;q=0.9"}
S = requests.Session(); S.headers.update(H)

def bak(ad, url):
    print(f"\n===== {ad} {url}")
    try:
        r = S.get(url, timeout=30)
    except Exception as e:
        print("HATA", e); return
    print(r.status_code, len(r.text), r.url)
    html = r.text.replace("\\/", "/")
    for kelime in ["m3u8", "mp4", "daion", "dyg", "api/", "videoId", "video_id",
                   "stream", "player", "__NEXT_DATA__", "youtube"]:
        adet = html.lower().count(kelime.lower())
        if adet:
            print(f"  {kelime}: {adet}")
    # ilginc adresler
    adresler = sorted(set(re.findall(r'https?://[^\s"\'<>\\]+', html)))
    for a in adresler:
        if any(k in a for k in ["api", "video", "daion", "dyg", "stream", "m3u8", "mp4", "json"]):
            print("  ADRES:", a[:220])
    # video id benzeri alanlar
    for m in re.finditer(r'"(videoId|video_id|contentId|mediaId|id)"\s*:\s*"?([\w-]{6,40})"?', html):
        print("  ID:", m.group(1), m.group(2))
        break
    # dizi linkleri (show icin)
    linkler = sorted(set(re.findall(r'href="([^"]*(?:dizi|bolum)[^"]*)"', html)))
    for l in linkler[:25]:
        print("  LINK:", l)

bak("STAR BOLUM", "https://www.startv.com.tr/dizi/sevdigim-sensin/bolumler/1-bolum")
bak("SHOW ANA", "https://www.showtv.com.tr/")
bak("SHOW DIZI", "https://www.showtv.com.tr/diziler")
bak("SHOW SITEMAP", "https://www.showtv.com.tr/sitemap.xml")
