import re
import os
import json
import html
import requests
import concurrent.futures
from collections import defaultdict
from urllib.parse import quote_plus

KAYNAKLAR = [
    "https://raw.githubusercontent.com/GitLatte/patr0n/refs/heads/site/lists/power-sinema.m3u",
    "https://raw.githubusercontent.com/patr0nq/flmS/refs/heads/main/filmmodu_tum.m3u",
    "https://raw.githubusercontent.com/kimbumuratyavuz/capcanli/refs/heads/main/film2026.m3u",
    "https://raw.githubusercontent.com/sahind01/vidmoy/refs/heads/main/filmler/films.m3u",
    "https://www.dropbox.com/scl/fi/ounaj1vnv16nqgptlurdw/power-sinema.m3u?rlkey=ifwigrpulks49qkw7fxb9wql1&st=fijvl34e&dl=1",
]

HEDEF = "film.m3u"
TEKRAR_DOSYA = "tekrarlar.txt"
CALISMAYAN_DOSYA = "calismayan.txt"
POSTER_CACHE = "poster_cache.json"
LINK_CACHE = "link_cache.json"

HEADERS = {"User-Agent": "Mozilla/5.0"}
LINK_KONTROL = True
POSTER_BUL = True
LINK_TIMEOUT = 10
PARALEL = 20

ZORLA_YERLI = []
ZORLA_YABANCI = []

TURLER = [
    ("ANİMASYON / ÇOCUK", ["animasyon", "cocuk", "cizgi"]),
    ("AKSİYON", ["aksiyon", "action"]),
    ("KOMEDİ", ["komedi", "comedy"]),
    ("KORKU / GERİLİM", ["korku", "gerilim", "horror", "thriller"]),
    ("BİLİM KURGU / FANTASTİK", ["bilim kurgu", "fantastik", "sci fi", "fantasy"]),
    ("DRAM", ["dram", "drama"]),
    ("ROMANTİK", ["romantik", "romance", "ask"]),
    ("MACERA", ["macera", "adventure"]),
    ("SUÇ / POLİSİYE", ["suc", "polisiye", "crime", "mafya"]),
    ("SAVAŞ / TARİH", ["savas", "tarih", "war", "western", "kovboy"]),
    ("GİZEM", ["gizem", "mystery"]),
    ("BELGESEL", ["belgesel", "documentary"]),
]
TUR_SIRA = {ad: i for i, (ad, _) in enumerate(TURLER)}
TUR_SIRA["DİĞER"] = 99

def cache_oku(dosya):
    if os.path.exists(dosya):
        try:
            with open(dosya, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def cache_yaz(dosya, veri):
    with open(dosya, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=1)

def sadelestir(s):
    s = (s or "").lower()
    s = s.translate(str.maketrans("çğışöüâîû", "cgisouaiu"))
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()

def temizle_isim(isim):
    isim = re.sub(r"\s+", " ", html.unescape(isim or "")).strip()
    # Sondaki kalite/dublaj yazılarını temizle, yıl kalsın
    isim = re.sub(r"[\[\(]?\b(1080p|720p|480p|4k|fhd|hd|uhd|bluray|webrip|hdcam)\b[\]\)]?", "", isim, flags=re.I)
    isim = re.sub(r"\b(TR DUBLAJ|TÜRKÇE DUBLAJ|ALTYAZILI|DUBLAJ)\b", "", isim, flags=re.I)
    return re.sub(r"\s+", " ", isim).strip(" -|")

def yil_bul(isim, extinf):
    for metin in [isim, extinf]:
        m = re.search(r"\((19\d{2}|20[0-2]\d)\)", metin)
        if m:
            return int(m.group(1))
    for metin in [isim, extinf]:
        yillar = re.findall(r"\b(19\d{2}|20[0-2]\d)\b", metin)
        if yillar:
            return int(yillar[-1])
    return None

def isim_yilsiz(isim):
    s = re.sub(r"\(\s*(19\d{2}|20[0-2]\d)\s*\)", "", isim)
    s = re.sub(r"\b(19\d{2}|20[0-2]\d)\b\s*$", "", s)
    return re.sub(r"\s+", " ", s).strip(" -|")

def anahtar_uret(isim, yil):
    s = sadelestir(isim_yilsiz(isim))
    s = re.sub(r"\b(tr|turkce|dublaj|altyazi|altyazili|hd|fhd|uhd|1080p|720p|480p|4k|bluray|web|webrip|hdcam|cam|yerli|yabanci)\b", " ", s)
    return f"{re.sub(r' +', ' ', s).strip()}|{yil or ''}"

def yerli_mi(isim, eski_grup, extinf):
    sade_isim = sadelestir(isim)
    if any(sadelestir(k) in sade_isim for k in ZORLA_YERLI):
        return True
    if any(sadelestir(k) in sade_isim for k in ZORLA_YABANCI):
        return False
    metin = sadelestir(f"{eski_grup} {isim} {extinf}")
    if any(k in metin for k in ["yabanci", "dublaj", "altyazi", "altyazili"]):
        return False
    if any(k in metin for k in ["yerli", "turk filmi", "turk sinemasi", "turkce film"]):
        return True
    return False

def tur_bul(eski_grup):
    metin = sadelestir(eski_grup)
    for tur, kelimeler in TURLER:
        if any(k in metin for k in kelimeler):
            return tur
    return "DİĞER"

def grup_bul(yerli, tur):
    if tur == "ANİMASYON / ÇOCUK":
        return "🟨◆ FİLM - ANİMASYON / ÇOCUK"
    if yerli:
        return f"🟦◆ FİLM - YERLİ - {tur}"
    return f"🟪◆ FİLM - YABANCI - {tur}"

def grup_sira(grup):
    if "ANİMASYON" in grup:
        return (2, 0)
    blok = 0 if "YERLİ" in grup else 1
    tur = grup.rsplit(" - ", 1)[-1]
    return (blok, TUR_SIRA.get(tur, 99))

def attr_al(extinf, ad):
    m = re.search(rf'{ad}="([^"]*)"', extinf, re.I)
    return m.group(1).strip() if m else ""

def link_calisiyor_mu(url):
    try:
        # HEAD bazı sunucularda 403 verir, o yüzden küçük GET yapıyoruz
        with requests.get(url, headers={**HEADERS, "Range": "bytes=0-1023"},
                          timeout=LINK_TIMEOUT, stream=True, allow_redirects=True) as r:
            if r.status_code in (200, 206):
                return True
            # 403 bazen referer ister, filmi silmeyelim
            if r.status_code == 403:
                return True
            return False
    except Exception:
        return False

poster_cache = cache_oku(POSTER_CACHE)
link_cache = cache_oku(LINK_CACHE)

def poster_bul(isim, yil):
    anahtar = anahtar_uret(isim, yil)
    if anahtar in poster_cache:
        return poster_cache[anahtar]
    poster = ""
    try:
        sorgu = quote_plus(isim_yilsiz(isim))
        url = f"https://itunes.apple.com/search?term={sorgu}&media=movie&limit=5&country=TR"
        r = requests.get(url, headers=HEADERS, timeout=15)
        sonuclar = r.json().get("results", [])
        secilen = None
        for s in sonuclar:
            tarih = s.get("releaseDate", "")[:4]
            if yil and tarih == str(yil):
                secilen = s
                break
        if secilen is None and sonuclar:
            secilen = sonuclar[0]
        if secilen:
            poster = secilen.get("artworkUrl100", "").replace("100x100", "600x600")
    except Exception:
        poster = ""
    poster_cache[anahtar] = poster
    return poster

# ============================================================
# 1) TOPLA + TEKRAR AT
# ============================================================
filmler = []
gorulen_anahtar = set()
gorulen_url = set()
tekrarlar = []

for kaynak in KAYNAKLAR:
    print(f"Kaynak: {kaynak}")
    try:
        r = requests.get(kaynak, headers=HEADERS, timeout=60)
        r.raise_for_status()
        satirlar = r.text.splitlines()
    except Exception as e:
        print(f"  HATA: {e}")
        continue

    extinf = None
    sayac = 0
    for satir in satirlar:
        satir = satir.strip()
        if not satir:
            continue
        if satir.startswith("#EXTINF"):
            extinf = satir
        elif extinf and not satir.startswith("#"):
            url = satir
            ham_isim = extinf.rsplit(",", 1)[-1]
            if not ham_isim.strip():
                ham_isim = attr_al(extinf, "tvg-name")
            isim = temizle_isim(ham_isim)
            logo = attr_al(extinf, "tvg-logo")
            eski_grup = attr_al(extinf, "group-title")

            yil = yil_bul(isim, extinf)
            anahtar = anahtar_uret(isim, yil)
            if not anahtar.split("|")[0]:
                extinf = None
                continue
            if anahtar in gorulen_anahtar or url in gorulen_url:
                tekrarlar.append(f"{isim} ({yil or '?'}) -> {kaynak}")
                extinf = None
                continue

            gorulen_anahtar.add(anahtar)
            gorulen_url.add(url)

            yerli = yerli_mi(isim, eski_grup, extinf)
            tur = tur_bul(eski_grup)

            # İsim her zaman: Ad (Yıl)
            sade_ad = isim_yilsiz(isim)
            gosterim = f"{sade_ad} ({yil})" if yil else sade_ad

            filmler.append({
                "isim": gosterim,
                "sade_isim": sade_ad.lower(),
                "yil": yil or 0,
                "grup": grup_bul(yerli, tur),
                "logo": logo,
                "url": url,
            })
            sayac += 1
            extinf = None
    print(f"  Eklenen: {sayac}")

print(f"\nToplam tekil film: {len(filmler)}")

# ============================================================
# 2) ÇALIŞMAYAN LİNKLERİ AT
# ============================================================
calismayanlar = []
if LINK_KONTROL:
    kontrol_edilecek = [f for f in filmler if f["url"] not in link_cache]
    print(f"Link kontrolü: {len(kontrol_edilecek)} yeni, {len(filmler)-len(kontrol_edilecek)} cacheden")

    def kontrol(film):
        return film["url"], link_calisiyor_mu(film["url"])

    with concurrent.futures.ThreadPoolExecutor(max_workers=PARALEL) as ex:
        for i, (url, sonuc) in enumerate(ex.map(kontrol, kontrol_edilecek), 1):
            link_cache[url] = sonuc
            if i % 200 == 0:
                print(f"  {i}/{len(kontrol_edilecek)}")
                cache_yaz(LINK_CACHE, link_cache)
    cache_yaz(LINK_CACHE, link_cache)

    calisanlar = []
    for film in filmler:
        if link_cache.get(film["url"], True):
            calisanlar.append(film)
        else:
            calismayanlar.append(f'{film["isim"]} -> {film["url"]}')
    filmler = calisanlar
    print(f"Çalışan: {len(filmler)} / Çalışmayan atılan: {len(calismayanlar)}")

# ============================================================
# 3) LOGO YOKSA POSTER EKLE
# ============================================================
if POSTER_BUL:
    logosuz = [f for f in filmler if not f["logo"]]
    print(f"Posteri aranacak: {len(logosuz)}")

    def poster_isle(film):
        film["logo"] = poster_bul(film["isim"], film["yil"] or None)
        return film

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        list(ex.map(poster_isle, logosuz))
    cache_yaz(POSTER_CACHE, poster_cache)

# ============================================================
# 4) SIRALA: Grup, grup içinde yıl yeni -> eski, sonra A-Z
# ============================================================
filmler.sort(key=lambda x: (grup_sira(x["grup"]), -x["yil"], x["sade_isim"]))

with open(HEDEF, "w", encoding="utf-8") as f:
    f.write("#EXTM3U\n")
    for film in filmler:
        logo = f' tvg-logo="{film["logo"]}"' if film["logo"] else ""
        f.write(f'#EXTINF:-1{logo} group-title="{film["grup"]}",{film["isim"]}\n')
        f.write(f'{film["url"]}\n')

with open(TEKRAR_DOSYA, "w", encoding="utf-8") as f:
    f.write("\n".join(tekrarlar))
with open(CALISMAYAN_DOSYA, "w", encoding="utf-8") as f:
    f.write("\n".join(calismayanlar))

ozet = defaultdict(int)
for film in filmler:
    ozet[film["grup"]] += 1

print("\n=== ÖZET ===")
for grup in sorted(ozet, key=grup_sira):
    print(f"{grup}: {ozet[grup]}")
print(f"TOPLAM FİLM: {len(filmler)}")
print(f"TEKRAR ATILAN: {len(tekrarlar)}")
print(f"ÇALIŞMAYAN ATILAN: {len(calismayanlar)}")
