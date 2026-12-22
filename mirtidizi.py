# -*- coding: utf-8 -*-
# mirtidizi.py -> mirtidizi.m3u + mirtidizi_bilgi.txt + gruplama_log.txt

import re
import html
import json
import os
import difflib
import requests
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

KAYNAKLAR = [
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

HEDEF = "mirtidizi.m3u"
BILGI = "mirtidizi_bilgi.txt"
LOG = "gruplama_log.txt"
ONBELLEK = "dizi_onbellek.json"
EN_AZ_BOLUM = 5
LINK_KONTROL = True
PARALEL = 30
HEADERS = {"User-Agent": "Mozilla/5.0 MIRTI68/1.0"}

ELLE_BILGI = {}
ELLE_TUR = {"ASI": "drama", "KUZEY GÜNEY": "drama",
            "ARKA SOKAKLAR": "aksiyon", "ÇUKUR": "aksiyon"}
ELLE_YER = {}

KARA_LISTE = [
    "HABER", "SPOR", "MAC", "MAÇ", "YARISMA", "YARIŞMA", "SURVIVOR",
    "MASTERCHEF", "PROGRAM", "BELGESEL", "FILM", "FİLM", "SINEMA",
    "SİNEMA", "CANLI YAYIN", "ANA HABER", "HAVA DURUMU", "MAGAZIN",
    "MAGAZİN", "MÜGE ANLI", "ESRA EROL", "YEMEK", "TALK SHOW",
    "FRAGMAN", "TANITIM", "OZET", "ÖZET",
]

# Grupta gecerse atilacak kelimeler: kanal, platform, tur, kalite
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
             "romantik": "❤️", "aile": "👨‍👩‍👧", "tarihi": "🏰",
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
WIKI_TUR = [
    ("aksiyon", ["action", "crime", "thriller", "aksiyon", "polisiye", "macera"]),
    ("komedi", ["comedy", "komedi"]),
    ("romantik", ["romance", "romantik", "ask", "aşk"]),
    ("tarihi", ["historical", "history", "tarihi", "period"]),
    ("aile", ["family", "aile", "children"]),
    ("drama", ["drama", "dram"]),
]

def buyuk(s):
    s = html.unescape(s or "").strip()
    s = re.sub(r"\s+", " ", s)
    return s.replace("i", "İ").replace("ı", "I").upper()

def sade(s):
    s = buyuk(s)
    for x, y in [("Ç","C"),("Ğ","G"),("İ","I"),("Ö","O"),("Ş","S"),("Ü","U")]:
        s = s.replace(x, y)
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9 ]", " ", s)).strip()

def anahtar(ad):
    return re.sub(r"[^A-Z0-9]", "", sade(ad))

def parca_temizle(ad):
    ad = buyuk(ad)
    ad = ad.replace("🇹🇷", " ").replace("🌍", " ").replace("❓", " ")
    ad = re.sub(r"\(.*?\)|\[.*?\]", " ", ad)
    ad = re.sub(r"⭐.*$", " ", ad)
    ad = re.sub(r"\b(19|20)\d{2}\b", " ", ad)
    ad = re.sub(r"[^\wÇĞİÖŞÜ ]", " ", ad)  # emoji/simge at
    # Uzundan kisaya at, SHOW TV once gitsin
    for kelime in sorted(ATILACAK, key=len, reverse=True):
        ad = re.sub(rf"\b{re.escape(kelime)}\b", " ", ad)
    return re.sub(r"\s+", " ", ad).strip(" -|")

def temiz_ad(grup, isim=""):
    """Once grup, grup genelse bolum isminden cikar."""
    # Grubu ayiracina gore bol, en uzun anlamli parcayi al
    # Ornek: "ATV | YERLI DIZI | CUKUR" -> CUKUR
    parcalar = re.split(r"[|/\-–—:>»]+", buyuk(grup or ""))
    adaylar = [parca_temizle(p) for p in parcalar]
    adaylar = [a for a in adaylar if len(a) >= 2 and a not in GENEL_GRUPLAR]
    if adaylar:
        return max(adaylar, key=len)

    # Grup genel: bolum isminden cikar
    # Ornek: "Cukur 1. Bolum", "Arka Sokaklar S01E05", "Kuzey Guney - 12"
    ad = buyuk(isim)
    ad = re.sub(r"[Ss]\d{1,2}\s*[Ee]\d{1,3}.*$", " ", ad)
    ad = re.sub(r"\d{1,3}\s*\.?\s*(BÖLÜM|BOLUM|EPISODE).*$", " ", ad)
    ad = re.sub(r"\s*[-|]\s*\d{1,3}\s*$", " ", ad)
    return parca_temizle(ad)

def bolum_no(isim, sira):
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

onbellek = {}
if os.path.exists(ONBELLEK):
    try:
        onbellek = json.load(open(ONBELLEK, encoding="utf-8"))
    except Exception:
        onbellek = {}

def tur_cevir(metin):
    metin = sade(metin).lower()
    for tur, kelimeler in WIKI_TUR:
        if any(k in metin for k in kelimeler):
            return tur
    return "drama"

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
                puan = difflib.SequenceMatcher(None, sade(ad), sade(j.get("name") or "")).ratio()
                # Turk dizisi ise kucuk bonus, yabanci ayni isimliyi gecsin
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
    for alan in ("network", "webChannel"):
        ulke = ((j.get(alan) or {}).get("country") or {}).get("code", "") or ulke
    tur = next((TVMAZE_TUR[g] for g in j.get("genres") or [] if g in TVMAZE_TUR), "drama")
    ozet = re.sub(r"<[^>]+>", "", j.get("summary") or "")
    return {
        "poster": ((j.get("image") or {}).get("original") or (j.get("image") or {}).get("medium") or ""),
        "tur": tur, "turler": ", ".join(j.get("genres") or []),
        "yer": "yerli" if ulke == "TR" else "yabanci", "ulke": ulke,
        "yil": (j.get("premiered") or "")[:4],
        "puan": (j.get("rating") or {}).get("average") or "",
        "ozet": html.unescape(ozet).strip()[:300],
        "eslesen": j.get("name") or "", "kaynak": "tvmaze",
    }

def wikidata_ara(ad):
    """wbsearchentities + SPARQL: ulke, tur, yil, poster."""
    try:
        r = requests.get("https://www.wikidata.org/w/api.php", headers=HEADERS, timeout=15,
                         params={"action": "wbsearchentities", "search": ad.title(),
                                 "language": "tr", "type": "item", "limit": 5, "format": "json"})
        adaylar = r.json().get("search", [])
    except Exception:
        return None
    for aday in adaylar:
        if difflib.SequenceMatcher(None, sade(ad), sade(aday.get("label", ""))).ratio() < 0.8:
            continue
        qid = aday["id"]
        sorgu = f"""
        SELECT ?ulkeLabel ?turLabel ?yil ?poster WHERE {{
          OPTIONAL {{ wd:{qid} wdt:P495 ?ulke }}
          OPTIONAL {{ wd:{qid} wdt:P136 ?tur }}
          OPTIONAL {{ wd:{qid} wdt:P580|wdt:P571 ?yil }}
          OPTIONAL {{ wd:{qid} wdt:P18 ?poster }}
          SERVICE 【entity-wikibase¦canonical_name=Wikipedia】:label {{ bd:serviceParam 【entity-wikibase¦canonical_name=Wikipedia】:language "tr,en" }}
        }} LIMIT 20
        """
        try:
            r = requests.post("https://query.wikidata.org/sparql", headers=HEADERS, timeout=30,
                              data={"query": sorgu, "format": "json"})
            satirlar = r.json()["results"]["bindings"]
        except Exception:
            continue
        if not satirlar:
            continue
        ulkeler = {s["ulkeLabel"]["value"] for s in satirlar if "ulkeLabel" in s}
        turler = ", ".join(sorted({s["turLabel"]["value"] for s in satirlar if "turLabel" in s}))
        yillar = [s["yil"]["value"][:4] for s in satirlar if "yil" in s]
        poster = next((s["poster"]["value"] for s in satirlar if "poster" in s), "")
        # Dizi oldugunu tur/aciklamadan anla, filmse atla
        aciklama = sade(aday.get("description", ""))
        if "FILM" in aciklama and "DIZI" not in aciklama and "TELEVIZYON" not in aciklama:
            continue
        yerli = any(u in ("Türkiye", "Turkey") for u in ulkeler)
        return {
            "poster": poster, "tur": tur_cevir(turler), "turler": turler or "drama",
            "yer": "yerli" if yerli else "yabanci" if ulkeler else "bilinmeyen",
            "ulke": "TR" if yerli else "", "yil": min(yillar) if yillar else "",
            "puan": "", "ozet": aday.get("description", ""),
            "eslesen": aday.get("label", ""), "kaynak": "wikidata",
        }
    return None

def wikipedia_ara(ad):
    """TR 【entity-Wikipedia¦canonical_name=Wikipedia】 ozeti: poster + yil + yerli varsayimi."""
    try:
        r = requests.get("https://tr.wikipedia.org/w/api.php", headers=HEADERS, timeout=15,
                         params={"action": "query", "list": "search",
                                 "srsearch": f"{ad.title()} dizi", "format": "json", "srlimit": 3})
        sonuclar = r.json()["query"]["search"]
    except Exception:
        return None
    for s in sonuclar:
        baslik = re.sub(r"\(.*?\)", "", s["title"]).strip()
        if difflib.SequenceMatcher(None, sade(ad), sade(baslik)).ratio() < 0.8:
            continue
        try:
            r = requests.get(f"https://tr.wikipedia.org/api/rest_v1/page/summary/{requests.utils.quote(s['title'])}",
                             headers=HEADERS, timeout=15)
            j = r.json()
        except Exception:
            continue
        ozet = j.get("extract", "")
        if "dizi" not in ozet.lower() and "televizyon" not in ozet.lower():
            continue
        m = re.search(r"\b(19|20)\d{2}\b", ozet)
        return {
            "poster": (j.get("thumbnail") or {}).get("source", ""),
            "tur": tur_cevir(ozet), "turler": tur_cevir(ozet),
            "yer": "yerli", "ulke": "TR", "yil": m.group(0) if m else "",
            "puan": "", "ozet": ozet[:300],
            "eslesen": baslik, "kaynak": "wikipedia",
        }
    return None

def bilgi_bul(ad):
    k = anahtar(ad)
    if k in onbellek:
        return onbellek[k]
    bilgi = tvmaze_ara(ad) or wikidata_ara(ad) or wikipedia_ara(ad)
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
        if any(k in sade(ad) or k in sade(grup) for k in KARA_LISTE):
            # Kara kelime grupta ama ad temizse diziyi atma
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

print(f"\nToplanan: {len(diziler)}")

# Benzer isimleri birlestir: CUKUR / CUKURDIZISI gibi
anahtarlar = list(diziler.keys())
for i, k1 in enumerate(anahtarlar):
    if k1 not in diziler:
        continue
    for k2 in anahtarlar[i + 1:]:
        if k2 not in diziler:
            continue
        if difflib.SequenceMatcher(None, k1, k2).ratio() >= 0.92:
            buyuk_k, kucuk_k = (k1, k2) if len(diziler[k1]["bolumler"]) >= len(diziler[k2]["bolumler"]) else (k2, k1)
            for sb, lu in diziler[kucuk_k]["bolumler"].items():
                diziler[buyuk_k]["bolumler"].setdefault(sb, lu)
            diziler[buyuk_k]["ham_gruplar"] |= diziler[kucuk_k]["ham_gruplar"]
            log_satirlari.append(f"BIRLESTI '{diziler[kucuk_k]['ad']}' -> '{diziler[buyuk_k]['ad']}'")
            del diziler[kucuk_k]

diziler = {k: v for k, v in diziler.items() if len(v["bolumler"]) >= EN_AZ_BOLUM}
print(f"5+ bolum: {len(diziler)}")

for v in diziler.values():
    log_satirlari.append(f"'{v['ad']}' ({len(v['bolumler'])} bolum) <- {sorted(v['ham_gruplar'])[:3]}")

# ---------- BILGI (paralel) ----------
adlar = [v["ad"] for v in diziler.values()]
bilgiler = {}
with ThreadPoolExecutor(max_workers=10) as ex:
    isler = {ex.submit(bilgi_bul, ad): ad for ad in adlar}
    for f in as_completed(isler):
        bilgiler[isler[f]] = f.result()

json.dump(onbellek, open(ONBELLEK, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

hazir, soru_isareti = [], []
for v in diziler.values():
    ad = v["ad"]
    bolumler = sorted(v["bolumler"].items())
    logo = next((lu[0] for _, lu in bolumler if lu[0]), "")

    if ad in ELLE_BILGI:
        e = ELLE_BILGI[ad]
        bilgi = {"poster": e.get("poster", ""), "tur": e.get("tur", "drama"),
                 "turler": e.get("tur", "drama"), "yer": e.get("yer", "yerli"),
                 "ulke": "TR" if e.get("yer") == "yerli" else "",
                 "yil": e.get("yil", ""), "puan": e.get("puan", ""),
                 "ozet": e.get("ozet", ""), "eslesen": ad, "kaynak": "elle"}
    else:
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
    puan = float(bilgi["puan"]) if bilgi["puan"] else 0
    # Siralama: yerli once, tur, yenilik, puan
    hazir.append(((yer_sira, TUR_SIRA[bilgi["tur"]], -yil, -puan),
                  ad, bilgi, logo, bolumler))

print(f"Dizi: {len(hazir)} | ❓ {len(soru_isareti)}")
for ad in soru_isareti:
    print("  ❓", ad)

# ---------- LINK KONTROL ----------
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

with open(HEDEF, "w", encoding="utf-8") as f, \
     open(BILGI, "w", encoding="utf-8") as bf:
    f.write("#EXTM3U\n")
    for _, ad, bilgi, logo, bolumler in hazir:
        bayrak = bayrak_bul(bilgi["yer"])
        ek = f' ({bilgi["yil"]})' if bilgi["yil"] else ""
        ek += f' ⭐{bilgi["puan"]}' if bilgi["puan"] else ""
        grup = f'🔳◆ DİZİ {bayrak} | {TUR_SIMGE[bilgi["tur"]]} {ad}{ek}'
        bf.write(f'{bayrak} {ad}{ek} | {bilgi["turler"]} | {len(bolumler)} bolum '
                 f'| {bilgi.get("kaynak","")}\n{bilgi["ozet"]}\n\n')
        for (sezon, bolum), (b_logo, url) in bolumler:
            kullanilan = b_logo or logo
            logo_kismi = f' tvg-logo="{kullanilan}"' if kullanilan else ""
            f.write(f'#EXTINF:-1{logo_kismi} group-title="{grup}",S{sezon:02d}E{bolum:02d}\n')
            f.write(url + "\n")

with open(LOG, "w", encoding="utf-8") as f:
    f.write("\n".join(log_satirlari))

print("Yazildi:", HEDEF, "|", BILGI, "|", LOG, "| Dizi:", len(hazir))
