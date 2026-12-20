# -*- coding: utf-8 -*-
# tube.py -> noutube1.m3u
# Sadece diziler + show
import re
import requests

REPO = "panorea744/stawerlo"
KLASOR = "noutube1"
HEDEF = "noutube1.m3u"
GRUP = "🔳◆ DİZİ | YOUTUBE"

API = f"https://api.github.com/repos/{REPO}/contents/{KLASOR}"
RAW = f"https://raw.githubusercontent.com/{REPO}/refs/heads/main/{KLASOR}/"

# Dizi olmayanlar - tam dosya adi (kucuk harf, .m3u8 siz)
YASAK = {
    # Haber / TV
    "akit", "ahaber", "cnn", "tv100", "hglobal", "krt", "ekoturk",
    "furkistv", "ulustv", "vavtv", "cghb",
    # Cocuk / cizgi
    "booba", "cartoon", "cartoon-nito", "kukuli", "niloya",
    "rafadan-tayfa", "kral-sakir", "robocar", "ponny",
    "lolo-kids", "transformers", "limon-zeytin",
    # Film / belgesel
    "kemal-sunal-1", "kemal-sunal-2", "gulsah-film", "trfilmler",
    "gdk-belgesel-1", "gdk-belgesel-2", "gdk-belgesel-3",
}

# Isminde bunlar gecerse de alma
YASAK_KELIME = [
    "haber", "belgesel", "cartoon", "kids", "film",
]

def dizi_mi(dosya):
    ad = dosya[:-5].lower() if dosya.lower().endswith(".m3u8") else dosya.lower()
    if ad in YASAK:
        return False
    if any(k in ad for k in YASAK_KELIME):
        return False
    return True

def isim_yap(dosya):
    ad = dosya[:-5] if dosya.lower().endswith(".m3u8") else dosya
    ad = ad.replace("-", " ").replace("_", " ").strip()
    ad = re.sub(r"\s+", " ", ad)
    ad = ad.replace("i", "İ").replace("ı", "I").upper()
    return ad

def main():
    r = requests.get(API, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    data = r.json()

    dosyalar = []
    atlanan = []
    for x in data:
        if x.get("type") != "file":
            continue
        ad = x.get("name", "")
        if not ad.lower().endswith(".m3u8"):
            continue
        if dizi_mi(ad):
            dosyalar.append(ad)
        else:
            atlanan.append(ad)

    dosyalar = sorted(set(dosyalar), key=lambda s: s.lower())

    satirlar = ["#EXTM3U"]
    for dosya in dosyalar:
        isim = isim_yap(dosya)
        tvg = dosya[:-5].lower()
        url = RAW + requests.utils.quote(dosya)
        satirlar.append(f'#EXTINF:-1 tvg-id="{tvg}" group-title="{GRUP}",{isim} ⭕▶')
        satirlar.append(url)

    with open(HEDEF, "w", encoding="utf-8") as f:
        f.write("\n".join(satirlar) + "\n")

    print(f"OK {HEDEF}: {len(dosyalar)} dizi/show")
    print(f"Atlanan: {len(atlanan)} -> {', '.join(sorted(atlanan))}")

if __name__ == "__main__":
    main()
