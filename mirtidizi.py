# -*- coding: utf-8 -*-
# mirtidizi.py -> mirtidizi.m3u + mirtidizi_bilgi.txt
# Bulunamayan elenmez, ❓ ile gelir, ELLE_BILGI ile doldurulur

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
ONBELLEK = "dizi_onbellek.json"
EN_AZ_BOLUM = 5
LINK_KONTROL = True
PARALEL = 30

# ❓ gelenlere elle bilgi buraya yazilir
ELLE_BILGI = {
    # "DIZI ADI": {
    #     "yer": "yerli", "tur": "drama",
    #     "yil": "1998", "puan": "8.1",
    #     "poster": "", "ozet": "Dizi hakkinda bilgi",
    # },
}

ELLE_TUR = {"ASI": "drama", "KUZEY GÜNEY": "drama",
            "ARKA SOKAKLAR": "aksiyon", "ÇUKUR": "aksiyon"}
ELLE_YER = {}

KARA_LISTE = [
    "HABER", "SPOR", "MAC", "MAÇ", "YARISMA", "YARIŞMA",
    " 【entity-SURVIVOR¦canonical_name=SURVIVOR】", "MASTERCHEF", "PROGRAM", "BELGESEL",
    "FILM", "FİLM", "SINEMA", "SİNEMA", "CANLI YAYIN",
    "ANA HABER", "HAVA DURUMU", "MAGAZIN", "MAGAZİN",
    "MÜGE ANLI", " ESRA EROL", "YEMEK", "TALK SHOW",
]

TUR_SIMGE = {
    "aksiyon": "💥", "drama": "🎭", "komedi": "😂",
    "romantik": "❤️", "aile": "👨‍👩‍👧", "tarihi": "🏰",
    "bilinmeyen": "❓",
}
TUR_SIRA = {k: i for i, k in enumerate(TUR_SIMGE)}
TVMAZE_TUR = {
    "Action": "aksiyon", "Crime": "aksiyon", "Thriller": "aksiyon",
    "War": "aksiyon", "Western": "aksiyon",
    "Drama": "drama", "Mystery": "drama", "Horror": "drama",
    "Science-Fiction": "drama", "Fantasy": "drama", "Supernatural": "drama",
    "Comedy": "komedi", "Romance": "romantik",
    "Family": "aile", "Children": "aile", "History": "tarihi",
}

TR_HARF = "abcçdefgğhıijklmnoöprsştuüvyz"
def tr_sira(s):
    s = s.lower().replace("i̇", "i")
    return [TR_HARF.find(c) if c in TR_HARF else 100 + ord(c) for c in s]

def buyuk(s):
    s = html.unescape(s or "").strip()
    s = re.sub(r"\s+", " ", s)
    return s.replace("i", "İ").replace("ı", "I").upper()

def sade(s):
    s = buyuk(s)
    for x, y in [("Ç","C"),("Ğ","G"),("İ","I"),("Ö","O"),("Ş","S"),("Ü","U")]:
        s = s.replace(x, y)
    return re.sub(r"[^A-Z0-9 ]", " ", s).strip()

def anahtar(ad):
    return re.sub(r"[^A-Z0-9]", "", sade(ad))

def temiz_ad(grup):
    ad = buyuk(grup)
    ad = re.sub(r"^.*?DİZİ[^|]*\|\s*", "", ad)
    ad = ad.replace("🇹🇷", "").replace("🌍", "").replace("❓", "")
    ad = re.sub(r"^[^\wÇĞİÖŞÜ]+", "", ad)
    ad = re.sub(r"\(.*?\)|\[.*?\]", " ", ad)
    ad = re.sub(r"\b(19|20)\d{2}\b", " ", ad)
    ad = re.sub(r"\b(HD|FHD|4K|DUBLAJ|ALTYAZI|SEZON|"
                r"BOLUM|BÖLÜM|FINAL|FİNAL|TUM|TÜM|YERLI|YERLİ|"
                r"YABANCI|DIZI|DİZİ|DIZILERI|DİZİLERİ)\b", " ", ad)
    ad = re.sub(r"\s*[-|/]\s*$", "", ad)
    return re.sub(r"\s+", " ", ad).strip(" -|")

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
    if yer == "yerli":
        return "🇹🇷"
    if yer == "yabanci":
        return "🌍"
    return "❓"

onbellek = {}
if os.path.exists(ONBELLEK):
    try:
        onbellek = json.load(open(ONBELLEK, encoding="utf-8"))
    except Exception:
        onbellek = {}

def tvmaze_ara(ad):
    k = anahtar(ad)
    if k in onbellek:
        return onbellek[k]

    denemeler = [ad.title(), sade(ad).title(), ad.lower()]
    en_iyi, en_puan = None, 0

    for q in dict.fromkeys(denemeler):
        try:
            r = requests.get("https://api.tvmaze.com/search/shows",
                             params={"q": q}, timeout=15)
            if r.status_code != 200:
                continue
            for sonuc in r.json()[:5]:
                j = sonuc.get("show") or {}
                isim = j.get("name") or ""
                puan = difflib.SequenceMatcher(
                    None, sade(ad), sade(isim)).ratio()
                if puan > en_puan:
                    en_iyi, en_puan = j, puan
        except Exception:
            pass
        if en_puan >= 0.92:
            break

    if not en_iyi or en_puan < 0.72:
        onbellek[k] = None
        return None

    j = en_iyi
    ulke = ""
    for alan in ("network", "webChannel"):
        kanal = j.get(alan) or {}
        ulke = (kanal.get("country") or {}).get("code", "") or ulke

    tur = "drama"
    for g in j.get("genres") or []:
        if g in TVMAZE_TUR:
            tur = TVMAZE_TUR[g]
            break

    ozet = re.sub(r"<[^>]+>", "", j.get("summary") or "")
    bilgi = {
        "poster": ((j.get("image") or {}).get("original")
                   or (j.get("image") or {}).get("medium") or ""),
        "tur": tur,
        "turler": ", ".join(j.get("genres") or []),
        "yer": "yerli" if ulke == "TR" else "yabanci",
        "ulke": ulke,
        "yil": (j.get("premiered") or "")[:4],
        "puan": (j.get("rating") or {}).get("average") or "",
        "ozet": html.unescape(ozet).strip()[:300],
        "eslesen": j.get("name") or "",
    }
    onbellek[k] = bilgi
    return bilgi

def link_caliyor_mu(url):
    try:
        with requests.get(url, timeout=8, stream=True,
                          headers={"User-Agent": "Mozilla/5.0"}) as r:
            if r.status_code >= 400:
                return url, False
            ilk = next(r.iter_content(512), b"")
            return url, len(ilk) > 0
    except Exception:
        return url, False

# ---------- TOPLA ----------
diziler, gorulen_url = {}, set()

for kaynak in KAYNAKLAR:
    print("Kaynak:", kaynak)
    try:
        metin = requests.get(kaynak, timeout=30).text
    except Exception as e:
        print("  HATA:", e)
        continue
    satirlar = [s.strip() for s in metin.splitlines() if s.strip()]
    sayac = defaultdict(int)
    for i, satir in enumerate(satirlar):
        if not satir.startswith("#EXTINF"):
            continue
        url = ""
        for j in range(i + 1, min(i + 4, len(satirlar))):
            if not satirlar[j].startswith("#"):
                url = satirlar[j]
                break
        if not url or url in gorulen_url:
            continue
        grup = attr(satir, "group-title")
        logo = attr(satir, "tvg-logo")
        isim = satir.rsplit(",", 1)[-1].strip()
        if not grup:
            grup = re.sub(r"\d+\s*\.?\s*(bölüm|bolum).*", "",
                          isim, flags=re.I).strip(" -|")
        ad = temiz_ad(grup)
        if len(ad) < 2:
            continue
        if any(k in ad for k in KARA_LISTE):
            continue
        k = anahtar(ad)
        sayac[k] += 1
        sezon, bolum = bolum_no(isim, sayac[k])
        d = diziler.setdefault(k, {"ad": ad, "bolumler": {}})
        if (sezon, bolum) in d["bolumler"]:
            continue
        gorulen_url.add(url)
        d["bolumler"][(sezon, bolum)] = (logo, url)

print(f"\nToplanan: {len(diziler)}")
diziler = {k: v for k, v in diziler.items()
           if len(v["bolumler"]) >= EN_AZ_BOLUM}
print(f"5+ bolum: {len(diziler)}")

# ---------- BILGI ----------
hazir, soru_isareti = [], []

for v in diziler.values():
    ad = v["ad"]
    bolumler = sorted(v["bolumler"].items())
    logo = next((lu[0] for _, lu in bolumler if lu[0]), "")

    if ad in ELLE_BILGI:
        e = ELLE_BILGI[ad]
        bilgi = {
            "poster": e.get("poster", ""),
            "tur": e.get("tur", "drama"),
            "turler": e.get("tur", "drama"),
            "yer": e.get("yer", "yerli"),
            "ulke": "TR" if e.get("yer") == "yerli" else "",
            "yil": e.get("yil", ""),
            "puan": e.get("puan", ""),
            "ozet": e.get("ozet", ""),
            "eslesen": ad,
        }
    else:
        bilgi = tvmaze_ara(ad)
        if not bilgi:
            soru_isareti.append(ad)
            bilgi = {
                "poster": "", "tur": "bilinmeyen",
                "turler": "bilinmeyen", "yer": "bilinmeyen",
                "ulke": "", "yil": "", "puan": "",
                "ozet": "", "eslesen": ad,
            }
        else:
            bilgi = dict(
                bilgi,
                tur=ELLE_TUR.get(ad, bilgi["tur"]),
                yer=ELLE_YER.get(ad, bilgi["yer"]),
            )

    logo = logo or bilgi["poster"]
    yer_sira = (0 if bilgi["yer"] == "yerli"
                else 1 if bilgi["yer"] == "yabanci" else 2)
    hazir.append((yer_sira, TUR_SIRA[bilgi["tur"]], tr_sira(ad),
                  ad, bilgi, logo, bolumler))

json.dump(onbellek, open(ONBELLEK, "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)

print(f"Dizi: {len(hazir)} | ❓ Soru isareti: {len(soru_isareti)}")
for ad in soru_isareti:
    print("  ❓", ad)

# ---------- LINK KONTROL ----------
if LINK_KONTROL:
    tum_url = [lu[1] for *_, bolumler in hazir for _, lu in bolumler]
    print(f"Link kontrol: {len(tum_url)}")
    calisan = set()
    with ThreadPoolExecutor(max_workers=PARALEL) as ex:
        isler = [ex.submit(link_caliyor_mu, u) for u in tum_url]
        for f in as_completed(isler):
            url, ok = f.result()
            if ok:
                calisan.add(url)
    yeni = []
    for yer_sira, tur_sira, ad_sira, ad, bilgi, logo, bolumler in hazir:
        bolumler = [(sb, lu) for sb, lu in bolumler if lu[1] in calisan]
        if len(bolumler) >= EN_AZ_BOLUM:
            yeni.append((yer_sira, tur_sira, ad_sira,
                         ad, bilgi, logo, bolumler))
    hazir = yeni
    print(f"Calisan dizi: {len(hazir)}")

hazir.sort(key=lambda x: (x[0], x[1], x[2]))

with open(HEDEF, "w", encoding="utf-8") as f, \
     open(BILGI, "w", encoding="utf-8") as bf:
    f.write("#EXTM3U\n")
    for _, _, _, ad, bilgi, logo, bolumler in hazir:
        bayrak = bayrak_bul(bilgi["yer"])
        ek = ""
        if bilgi["yil"]:
            ek += f' ({bilgi["yil"]})'
        if bilgi["puan"]:
            ek += f' ⭐{bilgi["puan"]}'
        grup = f'🔳◆ DİZİ {bayrak} | {TUR_SIMGE[bilgi["tur"]]} {ad}{ek}'
        bf.write(f'{bayrak} {ad}{ek} | {bilgi["turler"]} | '
                 f'{len(bolumler)} bolum\n{bilgi["ozet"]}\n\n')
        for (sezon, bolum), (b_logo, url) in bolumler:
            kullanilan = b_logo or logo
            logo_kismi = f' tvg-logo="{kullanilan}"' if kullanilan else ""
            f.write(f'#EXTINF:-1{logo_kismi} '
                    f'group-title="{grup}",S{sezon:02d}E{bolum:02d}\n')
            f.write(url + "\n")

print("Yazildi:", HEDEF, "|", BILGI, "| Dizi:", len(hazir))
