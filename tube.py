# -*- coding: utf-8 -*-
# tube.py -> direk 68.m3u icine aktarir
# Grup: 🔳◆ DİZİ | YOUTUBE  (dizi + show)
# Calismayan kanallari almaz
import re
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

HEDEF = "68.m3u"
GRUP = "🔳◆ DİZİ | YOUTUBE"

API = "https://api.github.com/repos/panorea744/stawerlo/contents/noutube1"
RAW = "https://raw.githubusercontent.com/panorea744/stawerlo/refs/heads/main/noutube1/"

YASAK = {
    "akit", "ahaber", "cnn", "tv100", "hglobal", "krt", "ekoturk",
    "furkistv", "ulustv", "vavtv", "cghb",
    "booba", "cartoon", "cartoon-nito", "kukuli", "niloya",
    "rafadan-tayfa", "kral-sakir", "robocar", "ponny",
    "lolo-kids", "transformers", "limon-zeytin",
    "kemal-sunal-1", "kemal-sunal-2", "gulsah-film", "trfilmler",
    "gdk-belgesel-1", "gdk-belgesel-2", "gdk-belgesel-3",
}
YASAK_KELIME = ["haber", "belgesel", "cartoon", "kids", "film"]

HEADERS = {"User-Agent": "Mozilla/5.0"}

def dizi_mi(dosya):
    ad = dosya[:-5].lower() if dosya.lower().endswith(".m3u8") else dosya.lower()
    return ad not in YASAK and not any(k in ad for k in YASAK_KELIME)

def isim_yap(dosya):
    ad = dosya[:-5] if dosya.lower().endswith(".m3u8") else dosya
    ad = re.sub(r"\s+", " ", ad.replace("-", " ").replace("_", " ")).strip()
    return ad.replace("i", "İ").replace("ı", "I").upper()

def grup_al(satir):
    m = re.search(r'group-title="([^"]*)"', satir)
    return m.group(1) if m else ""

def calisiyor_mu(url):
    try:
        # 1) Dosyanin kendisi aciliyor mu, icinde yayin var mi
        r = requests.get(url, timeout=15, headers=HEADERS)
        if r.status_code != 200:
            return False
        ic_url = None
        for satir in r.text.splitlines():
            satir = satir.strip()
            if satir.startswith("http"):
                ic_url = satir
                break
        if not ic_url:
            return False

        # 2) Icindeki asil yayin cevap veriyor mu
        # HEAD bazi sunucularda 403 veriyor, o yuzden kucuk GET
        with requests.get(ic_url, timeout=15, headers=HEADERS, stream=True) as s:
            if s.status_code >= 400:
                return False
            for parca in s.iter_content(chunk_size=1024):
                if parca:
                    return True
            return False
    except Exception:
        return False

def main():
    r = requests.get(API, timeout=30, headers=HEADERS)
    r.raise_for_status()
    dosyalar = sorted(
        {x["name"] for x in r.json()
         if x.get("type") == "file"
         and x.get("name", "").lower().endswith(".m3u8")
         and dizi_mi(x["name"])},
        key=lambda s: s.lower(),
    )
    gelen = []
    for dosya in dosyalar:
        gelen.append((
            isim_yap(dosya) + " ⭕▶",
            dosya[:-5].lower(),
            RAW + requests.utils.quote(dosya),
        ))

    with open(HEDEF, encoding="utf-8", errors="ignore") as f:
        satirlar = f.read().splitlines()

    mevcut_url = {s.strip() for s in satirlar if s.strip().startswith("http")}
    mevcut_isim = set()
    for s in satirlar:
        if s.startswith("#EXTINF") and grup_al(s) == GRUP:
            mevcut_isim.add(s.rsplit(",", 1)[-1].strip().upper())

    adaylar = []
    for isim, tvg, url in gelen:
        if url in mevcut_url or isim.upper() in mevcut_isim:
            continue
        adaylar.append((isim, tvg, url))

    if not adaylar:
        print(f"tube: yeni yok, gelen={len(gelen)}")
        return

    # Sadece adaylari kontrol et, paralel
    calisan = {}
    with ThreadPoolExecutor(max_workers=10) as ex:
        isler = {ex.submit(calisiyor_mu, url): (isim, tvg, url)
                 for isim, tvg, url in adaylar}
        for is_ in as_completed(isler):
            isim, tvg, url = isler[is_]
            try:
                ok = is_.result()
            except Exception:
                ok = False
            print(f"{'OK ' if ok else 'YOK'} {isim}")
            if ok:
                calisan[url] = (isim, tvg, url)

    # Sirasi bozulmasin diye aday sirasinda ekle
    yeniler = []
    for isim, tvg, url in adaylar:
        if url not in calisan:
            continue
        yeniler.append(f'#EXTINF:-1 tvg-id="{tvg}" group-title="{GRUP}",{isim}')
        yeniler.append(url)

    if not yeniler:
        print(f"tube: calisan yeni yok, aday={len(adaylar)}")
        return

    grup_son = None
    i = 0
    while i < len(satirlar):
        if satirlar[i].startswith("#EXTINF") and grup_al(satirlar[i]) == GRUP:
            j = i + 1
            while j < len(satirlar) and not satirlar[j].startswith("#EXTINF"):
                j += 1
            grup_son = j
            i = j
        else:
            i += 1

    if grup_son is not None:
        satirlar[grup_son:grup_son] = yeniler
        yer = "grubun sonuna"
    else:
        ekle = len(satirlar)
        for i, s in enumerate(satirlar):
            if s.startswith("#EXTINF") and ("FİLM" in grup_al(s).upper() or "FILM" in grup_al(s).upper()):
                ekle = i
                break
        satirlar[ekle:ekle] = yeniler
        yer = "yeni grup olarak"

    with open(HEDEF, "w", encoding="utf-8") as f:
        f.write("\n".join(satirlar) + "\n")

    print(f"tube: {len(yeniler)//2} calisan eklendi ({yer}), "
          f"calismayan={len(adaylar) - len(yeniler)//2}, gelen={len(gelen)}")

if __name__ == "__main__":
    main()
