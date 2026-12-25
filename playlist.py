#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# playlist.py -> playlist.yml okur
# Grup: 🔳◆ DİZİ | DİZİADI
# Ayri .m3u + 68.m3u icine yazar

import subprocess, re, json, os, html
import yaml

HEDEF = "68.m3u"
CLIENTLAR = ["android_vr", "ios", "tv", "web_safari", "mweb", "web"]
MIN_SURE = 1200

print(f"cookies.txt: {os.path.getsize('cookies.txt') if os.path.exists('cookies.txt') else 0} byte")

def temizle(metin):
    metin = html.unescape(str(metin or ""))
    return re.sub(r'\s+', ' ', metin.replace('"', "'")).strip()

def bolum_no(baslik):
    b = baslik.lower()
    m = re.search(r'(\d+)\s*\.?\s*b[öo]l[üu]m', b)
    if m:
        return int(m.group(1))
    m = re.search(r'b[öo]l[üu]m\s*(\d+)', b)
    if m:
        return int(m.group(1))
    return None

def yt(url, ekstra=None):
    ekstra = ekstra or []
    for client in CLIENTLAR:
        cmd = ["yt-dlp", "-J", "--no-warnings", "--ignore-errors", "--cookies", "cookies.txt",
               "--js-runtimes", "deno", "--remote-components", "ejs:【entity-github¦canonical_name=github】",
               "--extractor-args", f"youtube:player_client={client}"] + ekstra + [url]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if r.returncode == 0 and r.stdout.strip():
                d = json.loads(r.stdout)
                if "--flat-playlist" in ekstra or d.get("formats") or d.get("entries"):
                    print(f"  client={client} OK")
                    return d
            print(f"  client={client} olmadi")
        except Exception as e:
            print(f"  client={client} hata: {e}")
    return None

def logo_al(vid, d=None):
    if d:
        adaylar = []
        for th in d.get("thumbnails") or []:
            u = th.get("url") or ""
            if u.startswith("http") and "storyboard" not in u and "/sb/" not in u:
                adaylar.append(((th.get("width") or 0), u))
        if adaylar:
            return max(adaylar)[1]
        u = d.get("thumbnail") or ""
        if u.startswith("http") and "storyboard" not in u:
            return u
    return f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"

def link_al(d):
    aday = []
    for f in d.get("formats", []):
        u = f.get("url", "")
        if "googlevideo" not in u:
            continue
        if f.get("acodec") in (None, "none") or f.get("vcodec") in (None, "none"):
            continue
        m3u8 = 1 if str(f.get("protocol", "")).startswith("m3u8") else 0
        aday.append(((m3u8, f.get("height") or 0), u))
    return max(aday)[1] if aday else None

def hedefe_yaz(grup, yeni_satirlar):
    if not os.path.exists(HEDEF):
        print(f"{HEDEF} bulunamadi, sadece ayri dosya yazildi")
        return

    satirlar = open(HEDEF, encoding="utf-8", errors="ignore").read().splitlines()
    cikti = []
    ekleme_yeri = None
    dizi_son = None
    i = 0

    while i < len(satirlar):
        s = satirlar[i]
        if s.startswith("#EXTINF"):
            m = re.search(r'group-title="([^"]*)"', s)
            g = m.group(1) if m else ""
            j = i + 1
            while j < len(satirlar) and not satirlar[j].strip().startswith("http"):
                j += 1
            blok_son = j + 1 if j < len(satirlar) else j

            if g == grup:
                if ekleme_yeri is None:
                    ekleme_yeri = len(cikti)
                i = blok_son
                continue

            cikti.extend(satirlar[i:blok_son])
            if "DİZİ" in g.upper() or "DIZI" in g.upper():
                dizi_son = len(cikti)
            i = blok_son
            continue

        cikti.append(s)
        i += 1

    if ekleme_yeri is not None:
        yer = ekleme_yeri
    elif dizi_son is not None:
        yer = dizi_son
    else:
        yer = len(cikti)

    cikti = cikti[:yer] + yeni_satirlar + cikti[yer:]

    with open(HEDEF, "w", encoding="utf-8", newline="\n") as out:
        out.write("\n".join(cikti) + "\n")

    print(f"Yazildi: {len(yeni_satirlar)//2} bolum -> {HEDEF} icine [{grup}]")

def dizi_isle(dizi, dosya, kaynaklar):
    grup = f"🔳◆ DİZİ | {dizi}"
    print(f"\n=== {grup} -> {dosya} + {HEDEF} ===")

    bolumler = {}
    gorulen = set()

    for url in kaynaklar:
        url = str(url).strip()
        if "/@" in url and "/videos" not in url and "playlist" not in url:
            url = url.rstrip("/") + "/videos"

        print(f"Cekiliyor: {url}")
        d = yt(url, ["--flat-playlist", "--playlist-items", "1:100"])
        if not d:
            continue

        for e in d.get("entries") or []:
            vid = e.get("id")
            baslik = temizle(e.get("title"))
            if not vid or not baslik or vid in gorulen:
                continue
            if (e.get("duration") or 0) < MIN_SURE:
                continue

            b = baslik.lower()
            if any(x in b for x in ["fragman", "trailer", "tanıtım", "tanitim",
                                     "özet", "ozet", "teaser", "episode"]):
                continue

            no = bolum_no(baslik)
            if no is None:
                continue

            gorulen.add(vid)
            if no not in bolumler:
                bolumler[no] = (baslik, vid)

    print(f"{len(bolumler)} bolum bulundu")
    if not bolumler:
        print("Bolum yok, eski dosyalar korundu")
        return

    satirlar = []
    for no in sorted(bolumler):
        baslik, vid = bolumler[no]
        print(f"[S01E{no:02d}] araniyor...")
        dd = yt(f"https://www.youtube.com/watch?v={vid}", ["--no-playlist"])
        if not dd:
            continue

        link = link_al(dd)
        logo = logo_al(vid, dd)
        print(f"  link={'var' if link else 'yok'} logo={logo}")
        if not link:
            continue

        satirlar.append(
            f'#EXTINF:-1 tvg-id="{vid}.youtube" tvg-name="{baslik}" '
            f'tvg-logo="{logo}" group-title="{grup}",S01E{no:02d}'
        )
        satirlar.append(link)

    if not satirlar:
        print("0 bolum, eski dosyalar korundu")
        return

    # 1) Ayri dosya
    with open(dosya, "w", encoding="utf-8", newline="\n") as out:
        out.write("#EXTM3U\n")
        out.write("\n".join(satirlar) + "\n")
    print(f"Yazildi: {len(satirlar)//2} bolum -> {dosya}")

    # 2) 68.m3u icine
    hedefe_yaz(grup, satirlar)

for kayit in yaml.safe_load(open("playlist.yml", encoding="utf-8")) or []:
    dizi = str(kayit.get("dizi", "DİZİ")).strip().upper()
    dosya = str(kayit.get("dosya", "playlist.m3u")).strip()
    kaynaklar = kayit.get("kaynaklar") or []
    if kaynaklar:
        dizi_isle(dizi, dosya, kaynaklar)
