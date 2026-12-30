# -*- coding: utf-8 -*-
# mirtidizi.py -> mirtidizi.m3u + dizi/a/arka sokaklar.m3u + mirtidizi_bilgi.txt

import re
import html
import json
import os
import shutil
import difflib
import requests
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

KAYNAKLAR = [
    "https://raw.githubusercontent.com/elaksy/AkayTv/refs/heads/main/lists/Diziler.m3u",
    "https://raw.githubusercontent.com/salihakln04/film-dizi-arsiv/refs/heads/main/filmler_full.m3u.txt",
    "https://raw.githubusercontent.com/salihakln04/film-dizi-arsiv/refs/heads/main/filmmodu_tum.m3u.txt",
    "https://raw.githubusercontent.com/salihakln04/film-dizi-arsiv/refs/heads/main/jetfilm_tum.m3u.txt",
    "https://raw.githubusercontent.com/salihakln04/film-dizi-arsiv/refs/heads/main/power-yabanci-dizi-1.m3u",
    "https://raw.githubusercontent.com/salihakln04/film-dizi-arsiv/refs/heads/main/rectvYeni_diziler.m3u",
    "https://raw.githubusercontent.com/ramazansancar/UzunMuhalefet_Legal-IPTV/e1720991093a5952656096663500b58d1d8f9d4c/lists/video/sources/www-kanald-com-tr/arsiv-diziler.m3u",
    "https://raw.githubusercontent.com/ramazansancar/UzunMuhalefet_Legal-IPTV/e1720991093a5952656096663500b58d1d8f9d4c/lists/video/sources/www-showtv-com-tr/arsiv-diziler.m3u",
    "https://raw.githubusercontent.com/ramazansancar/UzunMuhalefet_Legal-IPTV/e1720991093a5952656096663500b58d1d8f9d4c/lists/video/sources/www-startv-com-tr/arsiv.m3u",
    "https://raw.githubusercontent.com/rapsodimmm-web/Diziler/refs/heads/main/kategoriler/dizi.m3u",
    "https://raw.githubusercontent.com/DTH-GLOBAL/bot/refs/heads/main/startv.m3u",
    "https://raw.githubusercontent.com/mooncrown04/m3ubirlestir/refs/heads/main/birlesik_diziler.m3u",
    "https://raw.githubusercontent.com/ahmet21ahmet/Dizifun/refs/heads/main/m3u/Tabii.m3u",
    "https://raw.githubusercontent.com/yavuzelidurmaz-sketch/film/refs/heads/main/atv.m3u",
    "https://raw.githubusercontent.com/yavuzelidurmaz-sketch/film/refs/heads/main/startv.m3u",
    "https://raw.githubusercontent.com/ahmet21ahmet/Dizifun/refs/heads/main/m3u/Gain.m3u",
    "https://raw.githubusercontent.com/yavuzelidurmaz-sketch/hdfilm/refs/heads/main/showtv.m3u",
    "https://raw.githubusercontent.com/ahmet21ahmet/Dizifun/refs/heads/main/m3u/Unutulmaz%20Diziler.m3u",
    "https://raw.githubusercontent.com/karams81/kraws/refs/heads/main/dizi.m3u",
]

JSON_KAYNAKLAR = [
    ("yerli",   "https://raw.githubusercontent.com/canahmetdogan-rgb/Tv/refs/heads/main/yerli.json"),
    ("yabanci", "https://raw.githubusercontent.com/canahmetdogan-rgb/Tv/refs/heads/main/yabanci.json"),
    ("yerli",   "https://raw.githubusercontent.com/braveheart1983/atakseries/20401a471693e72287594bfa58f1cc249cba7b14/tum_diziler.json"),
]

HEDEF = "mirtidizi.m3u"
BILGI = "mirtidizi_bilgi.txt"
LOG = "gruplama_log.txt"
ONBELLEK = "dizi_onbellek.json"
DIZI_KLASOR = "dizi"          # dizi/a/arka sokaklar.m3u
EN_AZ_BOLUM = 5
LINK_KONTROL = True
PARALEL = 30
HEADERS = {"User-Agent": "Mozilla/5.0 MIRTI68/1.0"}

ELLE_TUR = {"ASI": "drama", "KUZEY GÜNEY": "drama",
            "ARKA SOKAKLAR": "aksiyon", "ÇUKUR": "aksiyon"}
ELLE_YER = {}

KARA_LISTE = [
    "HABER", "SPOR", "MAC", "MAÇ", "YARISMA", "YARIŞMA",
    "MASTERCHEF", "PROGRAM", "BELGESEL", "FILM", "FİLM", "SINEMA",
    "SİNEMA", "CANLI YAYIN", "ANA HABER", "HAVA DURUMU", "MAGAZIN",
    "MAGAZİN", "YEMEK", "TALK SHOW",
    "FRAGMAN", "TANITIM", "OZET", "ÖZET",
]

ATILACAK = [
    "ATV", "SHOW TV", "SHOWTV", "STAR TV", "STARTV", "KANAL D", "KANALD",
    "NOW TV", "NOWTV", "FOX TV", "TRT 1", "TRT1", "TRT", "TV8", "TV 8",
    "KANAL 7", "KANAL7", "TABII", "TABİİ", "GAIN", "GAİN", "EXXEN",
    "NETFLIX", "DISNEY", "AMAZON", "BLUTV", "PUHU", "TOD", "BEIN",
    "YERLI", "YERLİ", "YABANCI", "TURK", "TÜRK", "DIZI", "DİZİ",
    "DIZILER", "DİZİLER", "DIZILERI", "DİZİLERİ", "ARSIV", "ARŞİV",
    "UNUTULMAZ", "EFSANE", "KLASIK", "KLASİK", "NOSTALJI", "NOSTALJİ",
    "HD", "FHD", "UHD", "4K", "1080P", "720P", "DUBLAJ", "ALTYAZI",
    "ALTYAZILI", "SEZON", "BOLUM", "BÖLÜM", "FINAL", "FİNAL", "TUM",
    "TÜM", "TR", "AKSIYON", "DRAM", "DRAMA", "KOMEDI", "ROMANTIK",
    "AILE", "TARIHI", "KORE", "HINT", "BREZILYA",
]
GENEL_GRUPLAR = {"", "DIZI", "DİZİ", "YERLI", "YERLİ", "YABANCI",
                 "DIZILER", "DİZİLER", "GENEL", "DIGER", "DİĞER"}

TUR_SIMGE = {"aksiyon": "💥", "drama": "🎭", "komedi": "😂",
             "romantik": "❤", "aile": "👨👩👧", "tarihi": "🏰",
             "bilinmeyen": "❓"}
TUR_SIRA = {k: i for i, k in enumerate(TUR_SIMGE)}

TVMAZE_TUR = {
    "Action": "aksiyon", "Crime": "aksiyon", "Thriller": "aksiyon",
    "War": "aksiyon", "Western": "aksiyon",
    "Drama": "drama", "Mystery": "drama", "Horror": "drama",
    "Science-Fiction": "drama", "Fantasy": "drama", "Supernatural": "drama",
    "Comedy": "komedi", "Romance": "romantik",
    "Family": "aile", "Children": "aile", "History": "tarihi",
}

TR_TUR = [
    ("aksiyon",  ["AKSIYON", "POLISIYE", "SUC", "GERILIM", "MACERA", "SAVAS"]),
    ("komedi",   ["KOMEDI", "SITCOM"]),
    ("romantik", ["ROMANTIK"]),
    ("tarihi",   ["TARIHI", "TARIH", "DONEM"]),
    ("aile",     ["AILE", "COCUK", "GENCLIK"]),
    ("drama",    ["DRAM", "DRAMA", "GIZEM", "KORKU", "FANTASTIK", "BILIM KURGU"]),
]

# ---------- YARDIMCILAR ----------
def buyuk(s):
    s = html.unescape(str(s or "")).strip()
    s = re.sub(r"\s+", " ", s)
    return s.replace("i", "İ").replace("ı", "I").upper()

def sade(s):
    s = buyuk(s)
    for x, y in [("Ç","C"),("Ğ","G"),("İ","I"),("Ö","O"),("Ş","S"),("Ü","U")]:
        s = s.replace(x, y)
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9 ]", " ", s)).strip()

def anahtar(ad):
    return re.sub(r"[^A-Z0-9]", "", sade(ad))

def slug(ad):
    # ARKA SOKAKLAR -> arka sokaklar | ÇUKUR -> çukur
    s = ad.replace("İ", "i").replace("I", "ı").lower()
    s = re.sub(r"[^a-zçğışöü0-9]+", " ", s).strip()
    s = re.sub(r"\s+", " ", s)
    return s or "dizi"

def parca_temizle(ad):
    ad = buyuk(ad)
    ad = ad.replace("🇹🇷", " ").replace("🌍", " ").replace("❓", " ")
    ad = re.sub(r"\(.*?\)|\[.*?\]", " ", ad)
    ad = re.sub(r"⭐.*$", " ", ad)
    ad = re.sub(r"\b(19|20)\d{2}\b", " ", ad)
    ad = re.sub(r"[^\wÇĞİÖŞÜ ]", " ", ad)
    for kelime in sorted(ATILACAK, key=len, reverse=True):
        ad = re.sub(rf"\b{re.escape(kelime)}\b", " ", ad)
    return re.sub(r"\s+", " ", ad).strip(" -|")

def temiz_ad(grup, isim=""):
    parcalar = re.split(r"[|/\-–—:>»]+", buyuk(grup or ""))
    adaylar = [parca_temizle(p) for p in parcalar]
    adaylar = [a for a in adaylar if len(a) >= 2 and a not in GENEL_GRUPLAR]
    if adaylar:
        return max(adaylar, key=len)
    ad = buyuk(isim)
    ad = re.sub(r"[Ss]\d{1,2}\s*[Ee]\d{1,3}.*$", " ", ad)
    ad = re.sub(r"\d{1,3}\s*\.?\s*(BÖLÜM|BOLUM|EPISODE).*$", " ", ad)
    ad = re.sub(r"\s*[-|]\s*\d{1,3}\s*$", " ", ad)
    return parca_temizle(ad)

def bolum_no(isim, sira):
    isim = str(isim or "")
    m = re.search(r"[Ss](\d{1,2})\s*[Ee](\d{1,3})", isim)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.search(r"(\d{1,3})\s*\.?\s*(?:bölüm|bolum|episode)", isim, re.I)
    if m:
        return 1, int(m.group(1))
    m = re.search(r"\b(\d{1,3})\b", isim)
    if m:
        return 1, int(m.group(1))
    return 1, sira

def attr(satir, ad):
    m = re.search(ad + r'="([^"]*)"', satir)
    return html.unescape(m.group(1)).strip() if m else ""

def bayrak_bul(yer):
    return "🇹🇷" if yer == "yerli" else "🌍" if yer == "yabanci" else "❓"

def tr_tur_cevir(turler):
    if isinstance(turler, str):
        turler = re.split(r"[,/|]", turler)
    metin = sade(" ".join(str(t) for t in (turler or [])))
    for tur, kelimeler in TR_TUR:
        if any(k in metin for k in kelimeler):
            return tur
    return "drama"

# ---------- JSON ARSIVI (esnek okuyucu) ----------
def alan(d, *adlar):
    for a in adlar:
        if isinstance(d, dict) and d.get(a) not in (None, "", [], {}):
            return d[a]
    return ""

def dizi_listesi(veri):
    if isinstance(veri, list):
        return veri
    if isinstance(veri, dict):
        for a in ("diziler", "series", "data", "items", "results", "tum_diziler"):
            if isinstance(veri.get(a), list):
                return veri[a]
        degerler = [v for v in veri.values() if isinstance(v, dict)]
        if degerler:
            return [dict(v, isim=v.get("isim") or k)
                    for k, v in veri.items() if isinstance(v, dict)]
    return []

JSON_BILGI = {}
JSON_BOLUMLER = []

for yer, url in JSON_KAYNAKLAR:
    try:
        veri = requests.get(url, headers=HEADERS, timeout=30).json()
        liste = dizi_listesi(veri)
        print("JSON:", url.rsplit("/", 1)[-1], len(liste), "dizi")
        for d in liste:
            if not isinstance(d, dict):
                continue
            isim = alan(d, "isim", "name", "title", "baslik", "dizi_adi", "dizi")
            if not isim:
                continue
            turler = alan(d, "turler", "tur", "genres", "genre", "kategori", "kategoriler")
            if isinstance(turler, str):
                turler = [t.strip() for t in re.split(r"[,/|]", turler) if t.strip()]
            yil = str(alan(d, "ilk_yayin_yili", "yil", "year", "yayin_yili",
                           "baslangic_yili", "premiered") or "")[:4]
            ulke = str(alan(d, "ulke", "country") or "")
            gercek_yer = yer
            if ulke and sade(ulke) not in ("TR", "TURKIYE", "TURKEY"):
                gercek_yer = "yabanci"
            poster = alan(d, "poster", "poster_url", "resim", "afis", "image",
                          "img", "logo", "kapak", "thumbnail")
            if isinstance(poster, dict):
                poster = poster.get("original") or poster.get("medium") or ""
            bilgi = {
                "poster": str(poster or ""),
                "tur": tr_tur_cevir(turler),
                "turler": ", ".join(str(t) for t in (turler or [])),
                "yer": gercek_yer,
                "ulke": ulke or ("TR" if gercek_yer == "yerli" else ""),
                "yil": yil if yil.isdigit() else "",
                "puan": alan(d, "puan", "rating", "imdb", "imdb_puani") or "",
                "ozet": str(alan(d, "ozet", "aciklama", "summary", "description",
                                 "konu") or "")[:300],
                "eslesen": isim,
                "kaynak": "json-" + url.rsplit("/", 1)[-1].replace(".json", ""),
            }
            for ad in (isim, alan(d, "orijinal_adi", "original_name", "orjinal_adi")):
                if not ad:
                    continue
                k = anahtar(ad)
                eski = JSON_BILGI.get(k)
                yeni_puan = (bool(bilgi["poster"]) + bool(bilgi["ozet"])
                             + bool(bilgi["puan"]), bilgi["yil"] or "0")
                eski_puan = ((bool(eski["poster"]) + bool(eski["ozet"])
                              + bool(eski["puan"]), eski["yil"] or "0")
                             if eski else (-1, "0"))
                if yeni_puan >= eski_puan:
                    JSON_BILGI[k] = bilgi

            bolumler = alan(d, "bolumler", "episodes", "bolum_listesi", "links")
            if isinstance(bolumler, list):
                for sira, b in enumerate(bolumler, 1):
                    if isinstance(b, str):
                        b_url, b_isim = b, ""
                    elif isinstance(b, dict):
                        b_url = alan(b, "url", "link", "video_url", "m3u8",
                                     "stream", "kaynak", "file")
                        b_isim = alan(b, "isim", "name", "title", "baslik",
                                      "bolum_adi")
                        sezon = alan(b, "sezon", "season")
                        bolum = alan(b, "bolum", "episode", "bolum_no", "no")
                        if sezon and bolum:
                            b_isim = f"S{int(sezon):02d}E{int(bolum):02d}"
                    else:
                        continue
                    if isinstance(b_url, str) and b_url.startswith("http"):
                        s_, b_ = bolum_no(b_isim, sira)
                        JSON_BOLUMLER.append(
                            (buyuk(isim), s_, b_, bilgi["poster"], b_url))
    except Exception as e:
        print("JSON HATA:", url, e)
print("JSON arsiv:", len(JSON_BILGI), "isim | JSON bolum:", len(JSON_BOLUMLER))

def json_ara(ad):
    k = anahtar(ad)
    if k in JSON_BILGI:
        return JSON_BILGI[k]
    puanlar = sorted(
        ((difflib.SequenceMatcher(None, k, jk).ratio(), jk) for jk in JSON_BILGI),
        reverse=True)
    if puanlar and puanlar[0][0] >= 0.92 and \
            (len(puanlar) < 2 or puanlar[0][0] - puanlar[1][0] >= 0.03):
        return JSON_BILGI[puanlar[0][1]]
    return None

# ---------- TVMAZE ----------
onbellek = {}
if os.path.exists(ONBELLEK):
    try:
        onbellek = json.load(open(ONBELLEK, encoding="utf-8"))
    except Exception:
        onbellek = {}

def tvmaze_ara(ad):
    en_iyi, en_puan = None, 0
    for q in dict.fromkeys([ad.title(), sade(ad).title()]):
        try:
            r = requests.get("https://api.tvmaze.com/search/shows",
                             params={"q": q}, headers=HEADERS, timeout=15)
            if r.status_code != 200:
                continue
            for sonuc in r.json()[:5]:
                j = sonuc.get("show") or {}
                puan = difflib.SequenceMatcher(
                    None, sade(ad), sade(j.get("name") or "")).ratio()
                kanal = j.get("network") or j.get("webChannel") or {}
                if (kanal.get("country") or {}).get("code") == "TR":
                    puan += 0.05
                if puan > en_puan:
                    en_iyi, en_puan = j, puan
        except Exception:
            pass
        if en_puan >= 0.97:
            break
    if not en_iyi or en_puan < 0.72:
        return None
    j = en_iyi
    ulke = ""
    for alan_ in ("network", "webChannel"):
        ulke = ((j.get(alan_) or {}).get("country") or {}).get("code", "") or ulke
    tur = next((TVMAZE_TUR[g] for g in j.get("genres") or []
                if g in TVMAZE_TUR), "drama")
    ozet = re.sub(r"<[^>]+>", "", j.get("summary") or "")
    return {
        "poster": ((j.get("image") or {}).get("original")
                   or (j.get("image") or {}).get("medium") or ""),
        "tur": tur, "turler": ", ".join(j.get("genres") or []),
        "yer": "yerli" if ulke == "TR" else "yabanci", "ulke": ulke,
        "yil": (j.get("premiered") or "")[:4],
        "puan": (j.get("rating") or {}).get("average") or "",
        "ozet": html.unescape(ozet).strip()[:300],
        "eslesen": j.get("name") or "", "kaynak": "tvmaze",
    }

def bilgi_bul(ad):
    bilgi = json_ara(ad)
    if bilgi:
        return bilgi
    k = anahtar(ad)
    if k in onbellek and onbellek[k]:
        return onbellek[k]
    bilgi = tvmaze_ara(ad)
    onbellek[k] = bilgi
    return bilgi

def link_caliyor_mu(url):
    try:
        with requests.get(url, timeout=8, stream=True, headers=HEADERS) as r:
            if r.status_code >= 400:
                return url, False
            return url, len(next(r.iter_content(512), b"")) > 0
    except Exception:
        return url, False

# ---------- TOPLA ----------
diziler, gorulen_url, log_satirlari = {}, set(), []

for kaynak in KAYNAKLAR:
    print("Kaynak:", kaynak)
    try:
        metin = requests.get(kaynak, headers=HEADERS, timeout=30).text
    except Exception as e:
        print("  HATA:", e)
        continue
    satirlar = [s.strip() for s in metin.splitlines() if s.strip()]
    sayac = defaultdict(int)
    for i, satir in enumerate(satirlar):
        if not satir.startswith("#EXTINF"):
            continue
        url = next((satirlar[j] for j in range(i + 1, min(i + 4, len(satirlar)))
                    if not satirlar[j].startswith("#")), "")
        if not url or url in gorulen_url:
            continue
        grup = attr(satir, "group-title")
        logo = attr(satir, "tvg-logo")
        isim = satir.rsplit(",", 1)[-1].strip()
        ad = temiz_ad(grup, isim)
        if len(ad) < 2:
            log_satirlari.append(f"ATLANDI (adsiz) grup='{grup}' isim='{isim}'")
            continue
        if any(k in sade(ad) for k in KARA_LISTE):
            continue
        k = anahtar(ad)
        sayac[k] += 1
        sezon, bolum = bolum_no(isim, sayac[k])
        d = diziler.setdefault(k, {"ad": ad, "bolumler": {}, "ham_gruplar": set()})
        d["ham_gruplar"].add(grup)
        if (sezon, bolum) in d["bolumler"]:
            continue
        gorulen_url.add(url)
        d["bolumler"][(sezon, bolum)] = (logo, url)

for ad, sezon, bolum, logo, url in JSON_BOLUMLER:
    if url in gorulen_url or any(k in sade(ad) for k in KARA_LISTE):
        continue
    k = anahtar(ad)
    d = diziler.setdefault(k, {"ad": ad, "bolumler": {}, "ham_gruplar": set()})
    d["ham_gruplar"].add("JSON")
    if (sezon, bolum) in d["bolumler"]:
        continue
    gorulen_url.add(url)
    d["bolumler"][(sezon, bolum)] = (logo, url)

print(f"\nToplanan: {len(diziler)}")

diziler = {k: v for k, v in diziler.items() if len(v["bolumler"]) >= 3}
print(f"3+ bolum: {len(diziler)}")

anahtarlar = sorted(diziler.keys())
for i, k1 in enumerate(anahtarlar):
    if k1 not in diziler:
        continue
    for k2 in anahtarlar[i + 1:i + 40]:
        if k2 not in diziler:
            continue
        if abs(len(k1) - len(k2)) > 2:
            continue
        if difflib.SequenceMatcher(None, k1, k2).ratio() >= 0.92:
            buyuk_k, kucuk_k = (k1, k2) if len(diziler["bolumler"]) >= \
                len(diziler["bolumler"]) else (k2, k1)
            for sb, lu in diziler[kucuk_k]["bolumler"].items():
                diziler[buyuk_k]["bolumler"].setdefault(sb, lu)
            diziler[buyuk_k]["ham_gruplar"] |= diziler[kucuk_k]["ham_gruplar"]
            log_satirlari.append(
                f"BIRLESTI '{diziler[kucuk_k]['ad']}' -> '{diziler[buyuk_k]['ad']}'")
            del diziler[kucuk_k]
            if buyuk_k != k1:
                break

diziler = {k: v for k, v in diziler.items()
           if len(v["bolumler"]) >= EN_AZ_BOLUM}
print(f"{EN_AZ_BOLUM}+ bolum: {len(diziler)}")

for v in diziler.values():
    log_satirlari.append(
        f"'{v['ad']}' ({len(v['bolumler'])} bolum) <- {sorted(v['ham_gruplar'])[:3]}")

bilgiler = {}
with ThreadPoolExecutor(max_workers=10) as ex:
    isler = {ex.submit(bilgi_bul, v["ad"]): v["ad"] for v in diziler.values()}
    for f in as_completed(isler):
        bilgiler[isler[f]] = f.result()

json.dump(onbellek, open(ONBELLEK, "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)

hazir, soru_isareti = [], []
for v in diziler.values():
    ad = v["ad"]
    bolumler = sorted(v["bolumler"].items())
    logo = next((lu[0] for _, lu in bolumler if lu[0]), "")
    bilgi = bilgiler.get(ad)
    if not bilgi:
        soru_isareti.append(ad)
        bilgi = {"poster": "", "tur": "bilinmeyen", "turler": "bilinmeyen",
                 "yer": "bilinmeyen", "ulke": "", "yil": "", "puan": "",
                 "ozet": "", "eslesen": ad, "kaynak": "-"}
    else:
        bilgi = dict(bilgi, tur=ELLE_TUR.get(ad, bilgi["tur"]),
                     yer=ELLE_YER.get(ad, bilgi["yer"]))
    logo = logo or bilgi["poster"]
    yer_sira = 0 if bilgi["yer"] == "yerli" else 1 if bilgi["yer"] == "yabanci" else 2
    yil = int(bilgi["yil"]) if str(bilgi["yil"]).isdigit() else 0
    try:
        puan = float(bilgi["puan"])
    except (TypeError, ValueError):
        puan = 0
    hazir.append(((yer_sira, TUR_SIRA[bilgi["tur"]], -yil, -puan),
                  ad, bilgi, logo, bolumler))

print(f"Dizi: {len(hazir)} | ❓ {len(soru_isareti)}")
for ad in soru_isareti:
    print("  ❓", ad)

if LINK_KONTROL:
    tum_url = [lu[1] for *_, bolumler in hazir for _, lu in bolumler]
    print(f"Link kontrol: {len(tum_url)}")
    calisan = set()
    with ThreadPoolExecutor(max_workers=PARALEL) as ex:
        for f in as_completed([ex.submit(link_caliyor_mu, u) for u in tum_url]):
            url, ok = f.result()
            if ok:
                calisan.add(url)
    hazir = [(s, ad, bilgi, logo,
              [(sb, lu) for sb, lu in bolumler if lu[1] in calisan])
             for s, ad, bilgi, logo, bolumler in hazir]
    hazir = [h for h in hazir if len(h[4]) >= EN_AZ_BOLUM]
    print(f"Calisan dizi: {len(hazir)}")

hazir.sort(key=lambda x: x[0])

# ---------- YAZ: toplu + dizi/a/arka sokaklar.m3u ----------
if os.path.isdir(DIZI_KLASOR):
    shutil.rmtree(DIZI_KLASOR)

dosya_sayisi = 0
with open(HEDEF, "w", encoding="utf-8") as f, \
     open(BILGI, "w", encoding="utf-8") as bf:
    f.write("#EXTM3U\n")
    for _, ad, bilgi, logo, bolumler in hazir:
        bayrak = bayrak_bul(bilgi["yer"])
        ek = f' ({bilgi["yil"]})' if bilgi["yil"] else ""
        ek += f' ⭐{bilgi["puan"]}' if bilgi["puan"] else ""
        grup = f'🔳◆ DİZİ {bayrak} | {TUR_SIMGE[bilgi["tur"]]} {ad}{ek}'

        dosya_adi = slug(ad)
        klasor = os.path.join(DIZI_KLASOR, dosya_adi[0])
        os.makedirs(klasor, exist_ok=True)
        tek_yol = os.path.join(klasor, dosya_adi + ".m3u")

        bf.write(f'{bayrak} {ad}{ek} | {bilgi["turler"]} | {len(bolumler)} bolum '
                 f'| {bilgi.get("kaynak", "")} | {tek_yol}\n{bilgi["ozet"]}\n\n')

        satirlar = []
        for (sezon, bolum), (b_logo, url) in bolumler:
            kullanilan = b_logo or logo
            logo_kismi = f' tvg-logo="{kullanilan}"' if kullanilan else ""
            satirlar.append(
                f'#EXTINF:-1{logo_kismi} group-title="{grup}",'
                f'S{sezon:02d}E{bolum:02d}\n{url}\n')

        f.writelines(satirlar)
        with open(tek_yol, "w", encoding="utf-8") as tf:
            tf.write("#EXTM3U\n")
            tf.writelines(satirlar)
        dosya_sayisi += 1

with open(LOG, "w", encoding="utf-8") as f:
    f.write("\n".join(log_satirlari))

print("Yazildi:", HEDEF, "|", DIZI_KLASOR + "/", dosya_sayisi, "dosya |",
      BILGI, "|", LOG, "| Dizi:", len(hazir))
