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
    "https://tinyurl.com/2ao2rans",
    "https://raw.githubusercontent.com/Lunedor/iptvTR/refs/heads/main/FilmArsiv.m3u", 
     "https://dl.dropbox.com/scl/fi/dj74gt6awxubl4yqoho07/github.m3u?rlkey=m7pzzvk27d94bkfl9a98tluai", 
    "https://raw.githubusercontent.com/Lunedor/iptvTR/refs/heads/main/FilmArsiv.m3u", 
    "https://raw.githubusercontent.com/Zerk1903/zerkfilm/refs/heads/main/Filmler.m3u", 

]

HEDEF = "mirtifilm.m3u"
TEKRAR_DOSYA = "tekrarlar.txt"
CALISMAYAN_DOSYA = "calismayan.txt"
POSTER_CACHE = "poster_cache.json"
LINK_CACHE = "link_cache.json"
YERLI_CACHE = "yerli_cache.json"
TUR_CACHE = "tur_cache.json"

HEADERS = {"User-Agent": "Mozilla/5.0 MIRTI68/1.0"}
LINK_KONTROL = True
POSTER_BUL = True
LINK_TIMEOUT = 10
PARALEL = 20

TURLER = [
    ("ANİMASYON / ÇOCUK", ["animasyon", "cocuk", "cizgi", "aile", "animation", "animated", "family", "kids"]),
    ("AKSİYON", ["aksiyon", "action"]),
    ("KOMEDİ", ["komedi", "comedy"]),
    ("KORKU / GERİLİM", ["korku", "gerilim", "horror", "thriller", "suspense"]),
    ("BİLİM KURGU / FANTASTİK", ["bilim kurgu", "fantastik", "fantazi", "fantezi", "sci fi", "science fiction", "fantasy", "sci-fi"]),
    ("DRAM", ["dram", "drama"]),
    ("ROMANTİK", ["romantik", "romance"]),
    ("MACERA", ["macera", "adventure"]),
    ("SUÇ / POLİSİYE", ["suc", "polisiye", "crime", "mafya", "gangster", "detective"]),
    ("SAVAŞ / TARİH", ["savas", "tarih", "war", "western", "kovboy", "historical", "history", "biographical", "biography"]),
    ("GİZEM", ["gizem", "mystery"]),
    ("BELGESEL", ["belgesel", "documentary"]),
]
TUR_SIRA = {ad: i for i, (ad, _) in enumerate(TURLER)}
TUR_SIRA["DİĞER"] = 99

# Oncelik sirasi: Animasyon > Korku > Bilim Kurgu > Aksiyon...
# Bir film hem Dram hem Aksiyon ise Aksiyon grubuna girsin diye
TUR_ONCELIK = ["ANİMASYON / ÇOCUK", "BELGESEL", "KORKU / GERİLİM", "BİLİM KURGU / FANTASTİK",
               "AKSİYON", "MACERA", "SUÇ / POLİSİYE", "SAVAŞ / TARİH", "GİZEM",
               "KOMEDİ", "ROMANTİK", "DRAM"]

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

def yil_bul(isim, extinf):
    for metin in [isim, extinf]:
        m = re.search(r"\((19\d{2}|20[0-2]\d)\)", metin)
        if m:
            return int(m.group(1))
    return None

def isim_temizle(ham, yil):
    isim = re.sub(r"\s+", " ", html.unescape(ham or "")).strip()
    if yil:
        isim = re.split(rf"\(\s*{yil}\s*\)", isim)[0]
    isim = re.sub(r"⭐.*$", "", isim)
    isim = re.sub(r"[\[\(]?\b(2160p|1440p|1080p|720p|480p|4k|fhd|hd|uhd|bluray|webrip|hdcam)\b[\]\)]?", "", isim, flags=re.I)
    isim = re.sub(r"\(?\b(Türkçe Dublaj|Türkçe Altyazılı|TR DUBLAJ|ALTYAZILI|DUBLAJ)\b.*$", "", isim, flags=re.I)
    return re.sub(r"\s+", " ", isim).strip(" -|(),")

def tur_eslestir(metin):
    """Serbest metinden (Wikidata/iTunes/grup) tur bulur."""
    metin = sadelestir(metin)
    bulunanlar = []
    for tur, kelimeler in TURLER:
        if any(k in metin for k in kelimeler):
            if tur == "ANİMASYON / ÇOCUK" and not any(k in metin for k in ["animasyon", "cocuk", "cizgi", "animation", "animated"]):
                continue  # sadece "aile/family" animasyon yapmasin
            bulunanlar.append(tur)
    if not bulunanlar:
        return None
    for tur in TUR_ONCELIK:
        if tur in bulunanlar:
            return tur
    return bulunanlar[0]

def tur_metni_bul(ham_isim, eski_grup):
    tur = tur_eslestir(eski_grup)
    if tur:
        return tur
    m = re.search(r"\(\d{4}\)\s*\(?([^)]*)", ham_isim)
    if m:
        tur = tur_eslestir(m.group(1).split("--")[0])
        if tur:
            return tur
    return "DİĞER"

def anahtar_uret(isim, yil):
    s = sadelestir(isim)
    s = re.sub(r"\b(tr|turkce|dublaj|altyazi|altyazili|hd|fhd|uhd|1080p|720p|480p|4k|yerli|yabanci)\b", " ", s)
    return f"{re.sub(r' +', ' ', s).strip()}|{yil or ''}"

def grup_bul(yerli, tur):
    if tur == "ANİMASYON / ÇOCUK":
        return "🟨◆ FİLM - ANİMASYON / ÇOCUK"
    if yerli:
        return f"🟦◆ FİLM - 🇹🇷 - {tur}"
    return f"🟪◆ FİLM - 🌍 - {tur}"

def grup_sira(grup):
    if "ANİMASYON" in grup:
        return (2, 0)
    blok = 0 if "🇹🇷" in grup else 1
    tur = grup.rsplit(" - ", 1)[-1]
    return (blok, TUR_SIRA.get(tur, 99))

def attr_al(extinf, ad):
    m = re.search(rf'{ad}="([^"]*)"', extinf, re.I)
    return m.group(1).strip() if m else ""

def link_calisiyor_mu(url):
    try:
        with requests.get(url, headers={**HEADERS, "Range": "bytes=0-1023"},
                          timeout=LINK_TIMEOUT, stream=True, allow_redirects=True) as r:
            return r.status_code in (200, 206, 403)
    except Exception:
        return False

poster_cache = cache_oku(POSTER_CACHE)
link_cache = cache_oku(LINK_CACHE)
yerli_cache = cache_oku(YERLI_CACHE)
tur_cache = cache_oku(TUR_CACHE)  # tt -> tur veya isim|yil -> tur

def itunes_sor(isim, yil):
    """Poster + tur ayni istekte. (poster, tur) doner."""
    poster, tur = "", None
    try:
        sorgu = quote_plus(isim)
        url = f"https://itunes.apple.com/search?term={sorgu}&media=movie&limit=5&country=TR"
        r = requests.get(url, headers=HEADERS, timeout=15)
        sonuclar = r.json().get("results", [])
        secilen = None
        for s in sonuclar:
            if yil and s.get("releaseDate", "")[:4] == str(yil):
                secilen = s
                break
        if secilen is None and sonuclar:
            secilen = sonuclar[0]
        if secilen:
            poster = secilen.get("artworkUrl100", "").replace("100x100", "600x600")
            tur = tur_eslestir(secilen.get("primaryGenreName", ""))
    except Exception:
        pass
    return poster, tur

def wikidata_toplu_sor(tt_listesi):
    """Tek sorguda hem yerli (P495/P364) hem tur (P136) ceker."""
    sorulacak = [tt for tt in tt_listesi if tt not in yerli_cache or tt not in tur_cache]
    print(f"Wikidata: {len(sorulacak)} yeni, {len(tt_listesi)-len(sorulacak)} cacheden")
    for i in range(0, len(sorulacak), 150):
        grup = sorulacak[i:i+150]
        values = " ".join(f'"{tt}"' for tt in grup)
        sorgu = f"""
        SELECT ?imdb ?yerli (GROUP_CONCAT(DISTINCT ?genreLabel; separator=", ") AS ?turler) WHERE {{
          VALUES ?imdb {{ {values} }}
          ?item wdt:P345 ?imdb .
          BIND(EXISTS {{ ?item wdt:P495 wd:Q43 }} || EXISTS {{ ?item wdt:P364 wd:Q256 }} AS ?yerli)
          OPTIONAL {{ ?item wdt:P136 ?genre . ?genre rdfs:label ?genreLabel . FILTER(LANG(?genreLabel) = "en") }}
        }} GROUP BY ?imdb ?yerli
        """
        try:
            r = requests.post("https://query.wikidata.org/sparql",
                              data={"query": sorgu, "format": "json"},
                              headers=HEADERS, timeout=60)
            r.raise_for_status()
            bulunan = {}
            for b in r.json()["results"]["bindings"]:
                tt = b["imdb"]["value"]
                bulunan[tt] = (b["yerli"]["value"] in ("true", "1"),
                               tur_eslestir(b.get("turler", {}).get("value", "")))
            for tt in grup:
                yerli, tur = bulunan.get(tt, (None, None))
                yerli_cache[tt] = yerli
                tur_cache[tt] = tur
        except Exception as e:
            print(f"  Wikidata hata: {e}")
            for tt in grup:
                yerli_cache.setdefault(tt, None)
                tur_cache.setdefault(tt, None)
        cache_yaz(YERLI_CACHE, yerli_cache)
        cache_yaz(TUR_CACHE, tur_cache)
        print(f"  {min(i+150, len(sorulacak))}/{len(sorulacak)}")

# 1) TOPLA
filmler, gorulen_anahtar, gorulen_url, tekrarlar = [], set(), set(), []

for kaynak in KAYNAKLAR:
    print(f"Kaynak: {kaynak}")
    try:
        r = requests.get(kaynak, headers=HEADERS, timeout=60)
        r.raise_for_status()
        satirlar = r.text.splitlines()
    except Exception as e:
        print(f"  HATA: {e}")
        continue
    extinf, sayac = None, 0
    for satir in satirlar:
        satir = satir.strip()
        if not satir:
            continue
        if satir.startswith("#EXTINF"):
            extinf = satir
        elif extinf and not satir.startswith("#"):
            url = satir
            ham_isim = extinf.rsplit(",", 1)[-1].strip() or attr_al(extinf, "tvg-name")
            logo = attr_al(extinf, "tvg-logo")
            eski_grup = attr_al(extinf, "group-title")
            yil = yil_bul(ham_isim, extinf)
            isim = isim_temizle(ham_isim, yil)
            if not isim:
                extinf = None
                continue
            anahtar = anahtar_uret(isim, yil)
            if anahtar in gorulen_anahtar or url in gorulen_url:
                tekrarlar.append(f"{isim} ({yil or '?'}) -> {kaynak}")
                extinf = None
                continue
            gorulen_anahtar.add(anahtar)
            gorulen_url.add(url)
            m = re.search(r"(tt\d{6,})", url)
            tt = m.group(1) if m else None
            grup_sade, ham_sade = sadelestir(eski_grup), sadelestir(ham_isim)
            yedek_yerli = ("yerli" in grup_sade or "turk filmi" in grup_sade)
            filmler.append({
                "isim": f"{isim} ({yil})" if yil else isim,
                "sade_ad": isim, "sade_isim": isim.lower(), "yil": yil or 0,
                "tur": tur_metni_bul(ham_isim, eski_grup),
                "logo": logo, "url": url, "tt": tt,
                "anahtar": anahtar, "yedek_yerli": yedek_yerli,
            })
            sayac += 1
            extinf = None
    print(f"  Eklenen: {sayac}")

print(f"\nToplam tekil film: {len(filmler)}")
print(f"Ilk tur dagilimi DİĞER: {sum(1 for f in filmler if f['tur']=='DİĞER')}")

# 2) WIKIDATA: YERLI + TUR
tt_listesi = sorted({f["tt"] for f in filmler if f["tt"]})
wikidata_toplu_sor(tt_listesi)

for film in filmler:
    if film["tt"] and tur_cache.get(film["tt"]):
        film["tur"] = tur_cache[film["tt"]]
    elif tur_cache.get(film["anahtar"]):
        film["tur"] = tur_cache[film["anahtar"]]

print(f"Wikidata sonrasi DİĞER: {sum(1 for f in filmler if f['tur']=='DİĞER')}")

# 3) CALISMAYAN LINKLER
calismayanlar = []
if LINK_KONTROL:
    kontrol_edilecek = [f for f in filmler if f["url"] not in link_cache]
    print(f"Link kontrolu: {len(kontrol_edilecek)} yeni")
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
    print(f"Calisan: {len(filmler)} / Calismayan: {len(calismayanlar)}")

# 4) POSTER + KALAN DİĞERLER ICIN ITUNES TURU
sorgulanacak = [f for f in filmler if (POSTER_BUL and not f["logo"] and f["anahtar"] not in poster_cache)
                or (f["tur"] == "DİĞER" and f["anahtar"] not in tur_cache)]
print(f"iTunes sorgulanacak (poster/tur): {len(sorgulanacak)}")

def itunes_isle(film):
    poster, tur = itunes_sor(film["sade_ad"], film["yil"] or None)
    return film, poster, tur

with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
    for film, poster, tur in ex.map(itunes_isle, sorgulanacak):
        if not film["logo"]:
            film["logo"] = poster
        poster_cache.setdefault(film["anahtar"], film["logo"])
        if film["tur"] == "DİĞER" and tur:
            film["tur"] = tur
        tur_cache[film["anahtar"]] = tur  # None ise bir daha sorma

for film in filmler:
    if not film["logo"]:
        film["logo"] = poster_cache.get(film["anahtar"], "")

cache_yaz(POSTER_CACHE, poster_cache)
cache_yaz(TUR_CACHE, tur_cache)
print(f"iTunes sonrasi DİĞER: {sum(1 for f in filmler if f['tur']=='DİĞER')}")

# 5) GRUP + SIRALA + YAZ
for film in filmler:
    sonuc = yerli_cache.get(film["tt"]) if film["tt"] else None
    yerli = sonuc if sonuc is not None else film["yedek_yerli"]
    film["grup"] = grup_bul(yerli, film["tur"])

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
print("\n=== OZET ===")
for grup in sorted(ozet, key=grup_sira):
    print(f"{grup}: {ozet[grup]}")
print(f"TOPLAM: {len(filmler)} TEKRAR: {len(tekrarlar)} CALISMAYAN: {len(calismayanlar)}")
