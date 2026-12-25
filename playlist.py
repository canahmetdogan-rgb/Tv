# -*- coding: utf-8 -*-
# playlist.py -> kaynak.yml okur
# Grup: 🔳◆ DİZİ | DİZİADI
# Direk googlevideo linki alır, proxy yok

import re
import html
import yaml
import yt_dlp

def temizle(metin):
    metin = html.unescape(str(metin or ""))
    return re.sub(r"\s+", " ", metin.replace('"', "'")).strip()

def bolum_no(baslik):
    b = baslik.lower()
    m = re.search(r"(\d+)\s*\.?\s*b[öo]l[üu]m", b)
    if m:
        return int(m.group(1))
    m = re.search(r"b[öo]l[üu]m\s*(\d+)", b)
    if m:
        return int(m.group(1))
    return None

def googlevideo_al(vid):
    secenekler = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "ignoreerrors": True,
        "format": "best[protocol^=m3u8]/best[ext=mp4][acodec!=none][vcodec!=none]/best[acodec!=none][vcodec!=none]/best",
        "extractor_args": {
            "youtube": {"player_client": ["android", "web_embedded", "tv_embedded", "web"]}
        },
    }
    with yt_dlp.YoutubeDL(secenekler) as ydl:
        bilgi = ydl.extract_info(f"https://www.youtube.com/watch?v={vid}", download=False)

    if not bilgi:
        return None
    if bilgi.get("url") and "googlevideo.com" in bilgi["url"]:
        return bilgi["url"]

    for f in sorted(bilgi.get("formats") or [], key=lambda x: -(x.get("height") or 0)):
        link = f.get("url") or ""
        if "googlevideo.com" in link and f.get("acodec") != "none" and f.get("vcodec") != "none":
            return link
    return bilgi.get("url")

def dizi_isle(dizi, dosya, kaynaklar):
    grup = f"🔳◆ DİZİ | {dizi}"
    print(f"\n=== {grup} -> {dosya} ===")

    bolumler = {}
    digerler = {}

    secenekler = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": "in_playlist",
        "skip_download": True,
        "ignoreerrors": True,
    }

    for url in kaynaklar:
        url = str(url).strip()
        if "/@" in url and "/videos" not in url and "playlist" not in url:
            url = url.rstrip("/") + "/videos"

        print(f"Çekiliyor: {url}")
        try:
            with yt_dlp.YoutubeDL(secenekler) as ydl:
                bilgi = ydl.extract_info(url, download=False)
        except Exception as e:
            print(f"HATA: {e}")
            continue

        if not bilgi:
            continue

        for v in bilgi.get("entries") or [bilgi]:
            if not v:
                continue
            vid = v.get("id")
            baslik = temizle(v.get("title"))
            if not vid or not baslik:
                continue

            b = baslik.lower()
            if any(x in b for x in ["fragman", "tanıtım", "tanitim", "özet", "ozet", "teaser"]):
                continue

            no = bolum_no(baslik)
            if no is not None:
                if no not in bolumler:
                    bolumler[no] = (baslik, vid)
            elif vid not in digerler:
                digerler[vid] = baslik

    if not bolumler and not digerler:
        print("Video bulunamadı, dosya yazılmadı.")
        return

    with open(dosya, "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n")

        for no in sorted(bolumler):
            baslik, vid = bolumler[no]
            print(f"S01E{no:02d} alınıyor...")
            try:
                link = googlevideo_al(vid)
            except Exception as e:
                print(f"  HATA: {e}")
                continue
            if not link:
                continue
            logo = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
            f.write(f'#EXTINF:-1 tvg-id="youtube.{vid}" tvg-name="{baslik}" tvg-logo="{logo}" group-title="{grup}",S01E{no:02d}\n')
            f.write(f"{link}\n")
            f.flush()

        for vid, baslik in digerler.items():
            print(f"{baslik} alınıyor...")
            try:
                link = googlevideo_al(vid)
            except Exception:
                continue
            if not link:
                continue
            logo = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
            f.write(f'#EXTINF:-1 tvg-id="youtube.{vid}" tvg-name="{baslik}" tvg-logo="{logo}" group-title="{grup}",{baslik}\n')
            f.write(f"{link}\n")
            f.flush()

    print(f"Bitti: {dosya} - {len(bolumler)} bölüm, {len(digerler)} diğer")

def main():
    with open("playlist.yml", encoding="utf-8") as f:
        liste = yaml.safe_load(f) or []

    for kayit in liste:
        dizi = str(kayit.get("dizi", "DİZİ")).strip().upper()
        dosya = str(kayit.get("dosya", "playlist.m3u")).strip()
        kaynaklar = kayit.get("kaynaklar") or []
        if kaynaklar:
            dizi_isle(dizi, dosya, kaynaklar)

if __name__ == "__main__":
    main()
