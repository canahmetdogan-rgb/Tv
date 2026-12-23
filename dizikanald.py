#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import requests
import re
import time
import html
import os

BASE = "https://www.kanald.com.tr"
HEDEF = "dizikanald.m3u"
ANA = "68.m3u"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
BEKLEME = 0.2

DIZILER = [
    ("Uzak Sehir", "uzak-sehir"),
    ("Guller ve Gunahlar", "guller-ve-gunahlar"),
    ("Haysiyet", "haysiyet"),
    ("Karakuyu", "karakuyu"),
    ("Susuz Yaz", "susuz-yaz"),
    ("Daha 17", "daha-17"),
]

def temiz_url(u):
    u = html.unescape(u).strip().replace("\\/", "/")
    if u.startswith("//"):
        u = "https:" + u
    if u.startswith("/"):
        u = BASE + u
    return u

def get_logo(slug):
    try:
        r = requests.get(f"{BASE}/{slug}", headers={"User-Agent": UA}, timeout=15)
        if r.status_code != 200:
            return ""
        text = html.unescape(r.text)
    except Exception as e:
        print(f"    Logo hatasi: {e}")
        return ""
    for pat in [
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
        r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']twitter:image["\']',
    ]:
        m = re.search(pat, text, re.I)
        if m:
            u = temiz_url(m.group(1))
            if u.endswith((".jpg", ".jpeg", ".png", ".webp")) or "image" in u or "poster" in u:
                print(f"    Logo: {u}")
                return u
    for img in re.findall(r'<img[^>]+src=["\']([^"\']+)["\'][^>]*>', text, re.I):
        u = temiz_url(img)
        if slug in u.lower() and u.endswith((".jpg", ".jpeg", ".png", ".webp")):
            if "icon" not in u.lower() and "avatar" not in u.lower():
                print(f"    Logo: {u}")
                return u
    print("    Logo bulunamadi")
    return ""

def sayfadan_bolum_no(text):
    for pat in [
        r'(\d+)\.\s*B[öo]l[üu]m\s*\(Son B[öo]l[üu]m\)',
        r'<title>[^<]*?(\d+)\.\s*B[öo]l[üu]m',
        r'(\d+)\.\s*B[öo]l[üu]m\s*-\s*Sezon Finali',
        r'property=["\']og:title["\'][^>]+content=["\'][^"\']*?(\d+)\.\s*B[öo]l[üu]m',
    ]:
        m = re.search(pat, text, re.I)
        if m:
            return int(m.group(1))
    return None

def _sayfada_video_var_mi(html_text):
    low = html_text.replace("\\/", "/").lower()
    return (
        "kanaldvod.duhnet.tv" in low
        or "embedurl" in low
        or ".m3u8" in low
        or "bolum_" in low
    )

def get_real_m3u8(bolum_url):
    try:
        r = requests.get(bolum_url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
        if r.status_code != 200:
            return None
        text = html.unescape(r.text).replace("\\/", "/")
        if "fragman" in bolum_url.lower():
            return None
        m = re.search(r'https?://kanaldvod\.duhnet\.tv/[^\s"\'<>]+\.m3u8', text)
        if m:
            return m.group(0)
        m2 = re.search(r'<link[^>]+itemprop=["\']embedURL["\'][^>]+href=["\']([^"\']+)["\']', text, re.I)
        if m2:
            embed = temiz_url(m2.group(1))
            r2 = requests.get(embed, headers={"User-Agent": UA, "Referer": BASE}, timeout=15)
            text2 = html.unescape(r2.text).replace("\\/", "/")
            m3 = re.search(r'https?://[^\s"\'<>]+\.m3u8', text2)
            if m3:
                return m3.group(0)
        m4 = re.search(r'https?://[^\s"\'<>]+\.m3u8', text)
        if m4 and "fragman" not in m4.group(0).lower():
            return m4.group(0)
        return None
    except Exception as e:
        print(f"      Video hatasi: {e}")
        return None

def aday_url(slug, n):
    if n == 1:
        return [
            f"{BASE}/{slug}/bolumler/{slug}-ilk-bolum",
            f"{BASE}/{slug}-ilk-bolum",
            f"{BASE}/{slug}/bolumler/{slug}-1-bolum",
            f"{BASE}/{slug}-1-bolum",
        ]
    return [
        f"{BASE}/{slug}/bolumler/{slug}-{n}-bolum",
        f"{BASE}/{slug}-{n}-bolum",
    ]

def bolum_gecerli_mi(slug, n, url):
    """Susuz Yaz 2-3 duzeltmesi: video isareti yoksa bile m3u8 cekiliyorsa kabul et"""
    try:
        r = requests.get(url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
        if r.status_code != 200:
            return False
        # Baska bolume yonlendirdiyse kabul etme
        son_url = r.url.lower()
        if n > 1 and f"-{n}-bolum" not in son_url and "son-bolum" not in son_url:
            # yonlendirme yoksa son_url zaten aday url olur, buraya dusmez
            if son_url.rstrip("/") != url.lower().rstrip("/"):
                return False
        text = html.unescape(r.text)
        if _sayfada_video_var_mi(text):
            return True
        if sayfadan_bolum_no(text) == n:
            return True
        if get_real_m3u8(url):
            return True
        return False
    except Exception:
        return False

def get_episodes(slug):
    found = {}

    # 1. ILK BOLUM
    for ilk_url in aday_url(slug, 1):
        if bolum_gecerli_mi(slug, 1, ilk_url):
            found[1] = ilk_url
            print(f"    Ilk bolum bulundu: {ilk_url}")
            break

    # 2. SON BOLUM
    son_no = None
    for son_url in [f"{BASE}/{slug}/bolumler/{slug}-son-bolum", f"{BASE}/{slug}-son-bolum"]:
        try:
            r = requests.get(son_url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
            if r.status_code == 200:
                no = sayfadan_bolum_no(html.unescape(r.text))
                if no and no > 1:
                    son_no = no
                    found[no] = son_url
                    print(f"    Son bolum bulundu: {no}. Bolum -> {son_url}")
                    break
        except Exception as e:
            print(f"    Son bolum hatasi: {e}")

    # 3. LISTE
    urls = [f"{BASE}/{slug}", f"{BASE}/{slug}/bolumler"]
    for sezon in range(1, 6):
        urls.append(f"{BASE}/{slug}/bolumler?activeSeasonNumber={sezon}&seasonCount=5")
        urls.append(f"{BASE}/{slug}/bolumler?activeSeasonNumber={sezon}")
    for p in range(2, 8):
        urls.append(f"{BASE}/{slug}/bolumler?page={p}")

    pat = re.compile(
        rf'(?:https?://www\.kanald\.com\.tr)?/(?:{re.escape(slug)}/bolumler/)?{re.escape(slug)}-(?:(\d+)-bolum([a-z0-9\-]*)|(ilk)-bolum|son-bolum)',
        re.I,
    )
    for url in urls:
        try:
            r = requests.get(url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
            if r.status_code != 200:
                continue
            text = html.unescape(r.text).replace("\\/", "/")
            for m in pat.finditer(text):
                full_match = m.group(0)
                num, sonek, ilk = m.group(1), m.group(2) or "", m.group(3)
                prefix = f"{BASE}/{slug}/bolumler/" if "/bolumler/" in full_match else f"{BASE}/"
                if ilk:
                    found.setdefault(1, f"{prefix}{slug}-ilk-bolum")
                elif num:
                    n = int(num)
                    if 1 <= n <= 500 and not any(k in sonek.lower() for k in ("fragman", "sahne", "ozet", "foto")):
                        tam = f"{prefix}{slug}-{n}-bolum{sonek}"
                        if n not in found or (found[n].endswith(f"-{n}-bolum") and sonek):
                            found[n] = tam
            time.sleep(BEKLEME)
        except Exception as e:
            print(f"    Liste hatasi {url}: {e}")

    # 4. EKSIKLERI DOLDUR (1..son arasi bosluk birakma)
    ust = max([son_no or 0] + list(found.keys()) + [1])
    for n in range(1, ust + 1):
        if n in found:
            continue
        for test_url in aday_url(slug, n):
            if bolum_gecerli_mi(slug, n, test_url):
                found[n] = test_url
                print(f"    Eksik dolduruldu: {n}. Bolum -> {test_url}")
                break
        else:
            print(f"    {n}. Bolum hicbir adayda bulunamadi")
        time.sleep(BEKLEME)

    # 5. USTTEN DEVAM YOKLA
    bos = 0
    n = ust + 1
    while bos < 3 and n <= 150:
        bulundu = False
        for test_url in aday_url(slug, n):
            if bolum_gecerli_mi(slug, n, test_url):
                found[n] = test_url
                print(f"    Direkt bulundu: {test_url}")
                bulundu = True
                break
        bos = 0 if bulundu else bos + 1
        n += 1
        time.sleep(BEKLEME)

    if found:
        eps = sorted(found.items())
        eksik = sorted(set(range(1, eps[-1][0] + 1)) - set(found.keys()))
        print(f"    {len(eps)} gercek bolum: {eps[0][0]} ... {eps[-1][0]} eksik={eksik}")
        return eps
    print("    Gercek bolum bulunamadi")
    return []

def ana_listeye_ekle(yeni_gruplar):
    eski = []
    if os.path.exists(ANA):
        with open(ANA, encoding="utf-8", errors="ignore") as f:
            eski = f.read().splitlines()
    if not eski or not eski[0].startswith("#EXTM3U"):
        eski = ["#EXTM3U"] + [s for s in eski if s.strip()]

    cikti = [eski[0]]
    i = 1
    while i < len(eski):
        satir = eski[i]
        if satir.startswith("#EXTINF"):
            m = re.search(r'group-title="([^"]*)"', satir)
            if m and m.group(1) in yeni_gruplar:
                i += 1
                while i < len(eski) and not eski[i].startswith("#EXTINF"):
                    i += 1
                continue
        cikti.append(satir)
        i += 1

    for grup, satirlar in yeni_gruplar.items():
        cikti.extend(satirlar)
        print(f"{grup}: {len(satirlar)//2} bolum {ANA} icine yazildi")

    with open(ANA, "w", encoding="utf-8") as f:
        f.write("\n".join(cikti) + "\n")

def main():
    print("KANAL D - LOGOLU - 68.m3u AYRI GRUP")
    yeni_gruplar = {}
    toplam = 0
    for idx, (isim, slug) in enumerate(DIZILER, 1):
        isim_u = html.unescape(isim).strip().upper()
        grup = f"🔳◆ DİZİ | {isim_u} ⭕"
        print(f"\n[{idx}/{len(DIZILER)}] {isim_u} - {slug}")
        logo = get_logo(slug)
        satirlar = []
        for ep_num, ep_url in get_episodes(slug):
            video = get_real_m3u8(ep_url)
            if video:
                satirlar.append(f'#EXTINF:-1 tvg-id="{slug}.kanald" tvg-name="{isim_u} {ep_num}. Bolum" tvg-logo="{logo}" group-title="{grup}",{isim_u} - {ep_num}. Bolum')
                satirlar.append(video)
                print(f"    Bolum {ep_num} OK")
            else:
                print(f"    Bolum {ep_num} video yok -> {ep_url}")
            time.sleep(BEKLEME)
        if satirlar:
            yeni_gruplar[grup] = satirlar
            toplam += len(satirlar) // 2

    with open(HEDEF, "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for satirlar in yeni_gruplar.values():
            f.write("\n".join(satirlar) + "\n")

    ana_listeye_ekle(yeni_gruplar)
    print(f"\n✅ {HEDEF} + {ANA} guncellendi! {len(yeni_gruplar)}/{len(DIZILER)} dizi, toplam {toplam} bolum")

if __name__ == "__main__":
    main()
