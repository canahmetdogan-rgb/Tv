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

HEDEF = "mirtifilm.m3u"
TEKRAR_DOSYA = "tekrarlar.txt"
CALISMAYAN_DOSYA = "calismayan.txt"
POSTER_CACHE = "poster_cache.json"
LINK_CACHE = "link_cache.json"
YERLI_CACHE = "yerli_cache.json"

HEADERS = {"User-Agent": "Mozilla/5.0 MIRTI68/1.0"}
LINK_KONTROL = True
POSTER_BUL = True
LINK_TIMEOUT = 10
PARALEL = 20

TURLER = [
    ("ANİMASYON / ÇOCUK", ["animasyon", "cocuk", "cizgi", "aile"]),
    ("AKSİYON", ["aksiyon", "action"]),
    ("KOMEDİ", ["komedi", "comedy"]),
    ("KORKU / GERİLİM", ["korku", "gerilim", "horror", "thriller"]),
    ("BİLİM KURGU / FANTASTİK", ["bilim kurgu", "fantastik", "fantazi", "fantezi", "sci fi", "fantasy"]),
    ("DRAM", ["dram", "drama"]),
    ("ROMANTİK", ["romantik", "romance"]),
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

def yil_bul(isim, extinf):
    for metin in [isim, extinf]:
        m = re.search(r"\((19\d{2}|20[0-2]\d)\)", metin)
        if m:
            return int(m.group(1))
    return None

def isim_temizle(ham, yil):
    isim = re.sub(r"\s+", " ", html.unescape(ham or "")).strip()
    # Yildan sonrasini at: (2026)(Komedi-Aile--oyuncular) / ⭐ puan
    if yil:
        isim = re.split(rf"\(\s*{yil}\s*\)", isim)[0]
    isim = re.sub(r"⭐.*$", "", isim)
    isim = re.sub(r"[\[\(]?\b(2160p|1440p|1080p|720p|480p|4k|fhd|hd|uhd|bluray|webrip|hdcam)\b[\]\)]?", "", isim, flags=re.I)
    isim = re.sub(r"\(?\b(Türkçe Dublaj|Türkçe Altyazılı|TR DUBLAJ|ALTYAZILI|DUBLAJ)\b.*$", "", isim, flags=re.I)
    return re.sub(r"\s+", " ", isim).strip(" -|(),")

def tur_metni_bul(ham_isim, eski_grup):
    # Once eski grup, yoksa ismin yil sonrasi tur kismi
    metin = sadelestir(eski_grup)
    for tur, kelimeler in TURLER:
        if any(k in metin for k in kelimeler):
            # ANIMASYON grubunda aile kelimesi tek basina animasyon yapmasin
            if tur == "ANİMASYON / ÇOCUK" and "animasyon" not in metin and "cocuk" not in metin:
                continue
            return tur
    m = re.search(r"\(\d{4}\)\s*\(?([^)]*)", ham_isim)
    if m:
        metin = sadelestir(m.group(1).split("--")[0])
        for tur, kelimeler in TURLER:
            if tur == "ANİMASYON / ÇOCUK":
                if "animasyon" in metin:
                    return tur
                continue
            if any(k in metin for k in kelimeler):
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

def poster_bul(isim, yil):
    anahtar = anahtar_uret(isim, yil)
    if anahtar in poster_cache:
        return poster_cache[anahtar]
    poster = ""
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
    except Exception:
        poster = ""
    poster_cache[anahtar] = poster
    return poster

def yerli_wikidata_sor(tt_listesi):
    """tt kodlarini toplu sorar, yerli_cache gunceller."""
    sorulacak = [tt for tt in tt_listesi if tt not in yerli_cache]
    print(f"Yerli kontrolu: {len(sorulacak)} yeni, {len(tt_listesi)-len(sorulacak)} cacheden")
    for i in range(0, len(sorulacak), 150):
        grup = sorulacak[i:i+150]
        values = " ".join(f'"{tt}"' for tt in grup)
        sorgu = f"""
        SELECT ?imdb ?yerli WHERE {{
          VALUES ?imdb {{ {values} }}
          ?item wdt:P345 ?imdb .
          BIND(EXISTS {{ ?item wdt:P495 wd:Q43 }} || EXISTS {{ ?item wdt:P364 wd:Q256 }} AS ?yerli)
        }}
        """
        try:
            r = requests.post(
                "https://query.wikidata.org/sparql",
                data={"query": sorgu, "format": "json"},
                headers=HEADERS, timeout=60,
            )
            r.raise_for_status()
            bulunan = {}
            for b in r.json()["results"]["bindings"]:
                tt = b["imdb"]["value"]
                bulunan[tt] = b["yerli"]["value"] in ("true", "1")
            for tt in grup:
                # Wikidata'da yoksa None birak, yedek kurala dus
                yerli_cache[tt] = bulunan.get(tt)
        except Exception as e:
            print(f"  Wikidata hata: {e}")
            for tt in grup:
                yerli_cache.setdefault(tt, None)
        cache_yaz(YERLI_CACHE, yerli_cache)
        print(f"  {min(i+150, len(sorulacak))}/{len(sorulacak)}")

# 1) TOPLA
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
            ham_isim = extinf.rsplit(",", 1)[-1].strip()
            if not ham_isim:
                ham_isim = attr_al(extinf, "tvg-name")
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

            tt = None
            m = re.search(r"(tt\d{6,})", url)
            if m:
                tt = m.group(1)

            # Yedek kural: sadece eski gruba bak, tvg-country'ye BAKMA
            grup_sade = sadelestir(eski_grup)
            ham_sade = sadelestir(ham_isim)
            if "yerli" in grup_sade or "turk filmi" in grup_sade:
                yedek_yerli = True
            elif "dublaj" in ham_sade or "altyazili" in ham_sade:
                yedek_yerli = False
            else:
                yedek_yerli = False

            filmler.append({
                "isim": f"{isim} ({yil})" if yil else isim,
                "sade_ad": isim,
                "sade_isim": isim.lower(),
                "yil": yil or 0,
                "tur": tur_metni_bul(ham_isim, eski_grup),
                "logo": logo,
                "url": url,
                "tt": tt,
                "yedek_yerli": yedek_yerli,
            })
            sayac += 1
            extinf = None
    print(f"  Eklenen: {sayac}")

print(f"\nToplam tekil film: {len(filmler)}")

# 2) YERLI / YABANCI
tt_listesi = sorted({f["tt"] for f in filmler if f["tt"]})
yerli_wikidata_sor(tt_listesi)

for film in filmler:
    sonuc = yerli_cache.get(film["tt"]) if film["tt"] else None
    yerli = sonuc if sonuc is not None else film["yedek_yerli"]
    film["grup"] = grup_bul(yerli, film["tur"])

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

# 4) POSTER
if POSTER_BUL:
    logosuz = [f for f in filmler if not f["logo"]]
    print(f"Posteri aranacak: {len(logosuz)}")
    def poster_isle(film):
        film["logo"] = poster_bul(film["sade_ad"], film["yil"] or None)
        return film
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        list(ex.map(poster_isle, logosuz))
    cache_yaz(POSTER_CACHE, poster_cache)

# 5) SIRALA VE YAZ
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
