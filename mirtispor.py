# -*- coding: utf-8 -*-
# mirtispor.py -> mirtispor.m3u

import re
import html
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

KAYNAKLAR = [
    "https://raw.githubusercontent.com/GeceKod/listeler/refs/heads/main/kanallar7.m3u8",
    "https://raw.githubusercontent.com/smtv62/atomspor/refs/heads/main/atom.m3u",
    "https://raw.githubusercontent.com/umitm0d/-mittube/refs/heads/main/Umittube/umittube.m3u",
    "https://raw.githubusercontent.com/burhantasci72-png/tumsiteler/refs/heads/main/Canli_Spor_Hepsi.m3u",
    "https://raw.githubusercontent.com/kadirsener1/atom/refs/heads/main/playlist.m3u",
    "https://raw.githubusercontent.com/yasarfalkan/m3u-dosyam/refs/heads/main/YMBK.m3u8",
    "https://raw.githubusercontent.com/kadirsener1/livetv/cbb795920a991c5d694b5ba9740336e30d29604b/tv247tr.m3u",
    "https://raw.githubusercontent.com/smtv62/trgols/refs/heads/main/taraftarium_canli.m3u",
    "https://raw.githubusercontent.com/mehmetey03/METV/refs/heads/main/atom_mac.m3u",
    "https://raw.githubusercontent.com/Kral-Turk/Kral-Turk-TV/refs/heads/main/VavooTV.m3u_plus",
    "https://raw.githubusercontent.com/abdcev/lists/refs/heads/main/ad.m3u",
    "https://raw.githubusercontent.com/ftm2941/listeler/refs/heads/main/kanallar_arda.m3u8",
    "https://raw.githubusercontent.com/eakcabag/canli-tv/refs/heads/main/spor.m3u",
    "https://raw.githubusercontent.com/eakcabag/canli-tv/refs/heads/main/bolumler/super-li-g.m3u",
    "https://raw.githubusercontent.com/mehmetey03/METV/refs/heads/main/taraftarium24_kanallar.m3u8",
    "https://raw.githubusercontent.com/mehmetey03/METV/refs/heads/main/zeus.m3u",
    "https://raw.githubusercontent.com/dusikizim/Chery-/refs/heads/main/Denespor.m3u",
    "https://raw.githubusercontent.com/dusikizim/Chery-/refs/heads/main/Waspor.m3u",
    "https://raw.githubusercontent.com/dusikizim/Chery-/refs/heads/main/deatma.m3u",
    "https://raw.githubusercontent.com/Efo1313/streams/refs/heads/main/DeaTHlesS-Androtv.m3u",
    "https://raw.githubusercontent.com/mehmetey03/METV/refs/heads/main/karsilasmalar.m3u",
    "https://raw.githubusercontent.com/mehmetey03/METV/refs/heads/main/mono.m3u",
    "https://raw.githubusercontent.com/mehmetey03/METV/refs/heads/main/karsilasmalar2.m3u",
    "https://raw.githubusercontent.com/kadirsener1/avva1-tulixtv/refs/heads/main/channels5.m3u",
    "https://raw.githubusercontent.com/panorea744/stawerlo/refs/heads/main/DeaTHLesS-Botiptv.m3u",
    "https://raw.githubusercontent.com/ftm2941/listeler/refs/heads/main/kanallar2.m3u8",
    "https://tr-tv.merihfiliz.workers.dev/tr-tv.m3u",
    "https://dearbulut.github.io/iptv/playlists/best.m3u",
    "https://dearbulut.github.io/iptv/playlists/online.m3u",
    "https://dearbulut.github.io/iptv/playlists/index.m3u",
    "https://xbyte.lxi.be/vavoTV.php?ID=Turkey.m3u",
    "https://raw.githubusercontent.com/can12zaza/cantv/9d1510b8e3fb841ded6ed894db5d73cef0dc1c59/data/kanal_kaynaklari.m3u",
]

# Bu kaynaklarin tamami spor/mac sayilir, isimde SPOR aranmaz
TAMAMI_SPOR = [
    "super-li-g", "taraftarium", "karsilasmalar", "atom_mac",
    "denespor", "waspor", "deatma", "canli_spor", "atomspor",
    "/spor.m3u",
]

HEDEF = "mirtispor.m3u"
EPG_URL = "https://epgshare01.online/epg_ripper_TR1.xml.gz,https://iptv-epg.org/files/epg-tr.xml.gz"
LINK_KONTROL = True
PARALEL = 40

GRUPLAR = [
    "🟩◆ beIN SPORTS 🖥",
    "🟩◆ S SPORT ⚽",
    "🟩◆ SMART SPOR ⚽",
    "🟩◆ TIVIBU SPOR ⚽",
    "🟩◆  TABII SPOR ⚽",
    "🟩◆ DIGER SPOR ⚽",
]

SPOR_KELIME = [
    "BEIN", "S SPORT", "SSPORT", "SMART SPOR", "TIVIBU SPOR",
    "TABII SPOR", "A SPOR", "TRT SPOR", "SPOR", "SPORT",
    "EUROSPORT", " NBA", " F1", " MOTOGP", "GS TV",
    "FB TV", "BJK TV", "FUTBOL", "MAC",
]

def buyuk(s):
    s = html.unescape(s or "").strip()
    s = re.sub(r"\s+", " ", s)
    return s.replace("i", "İ").replace("ı", "I").upper()

def sade(s):
    s = buyuk(s)
    for x, y in [("Ç","C"),("Ğ","G"),("İ","I"),("Ö","O"),("Ş","S"),("Ü","U")]:
        s = s.replace(x, y)
    return re.sub(r"[^A-Z0-9 ]", " ", s)

def grup_bul(ad, eski_grup):
    t = sade(ad + " " + eski_grup)
    if "BEIN" in t:
        return GRUPLAR[0]
    if re.search(r"\bS SPORT\b|SSPORT", t):
        return GRUPLAR[1]
    if "SMART" in t:
        return GRUPLAR[2]
    if "TIVIBU" in t:
        return GRUPLAR[3]
    if "TABII" in t:
        return GRUPLAR[4]
    return GRUPLAR[5]

def spor_mu(ad, eski_grup, kaynak):
    if any(k in kaynak.lower() for k in TAMAMI_SPOR):
        return True
    t = sade(ad + " " + eski_grup)
    return any(sade(k) in t for k in SPOR_KELIME)

def epg_id(ad, eski_id):
    if eski_id:
        return eski_id
    t = sade(ad).replace(" ", "")
    for desen, on in [
        (r"BEIN(?:SPORTS?)?(\d)", "beinsports"),
        (r"SSPORT(\d)", "ssport"),
        (r"SMARTSPOR(\d)", "smartspor"),
        (r"TIVIBUSPOR(\d)", "tivibuspor"),
        (r"TABIISPOR(\d)", "tabiispor"),
    ]:
        m = re.search(desen, t)
        if m:
            return f"{on}{m.group(1)}"
    if "ASPOR" in t:
        return "aspor"
    if "TRTSPOR" in t:
        return "trtspor"
    return t.lower()

def attr(satir, ad):
    m = re.search(ad + r'="([^"]*)"', satir)
    return html.unescape(m.group(1)).strip() if m else ""

def link_caliyor_mu(url):
    try:
        with requests.get(url, timeout=8, stream=True,
                          headers={"User-Agent": "Mozilla/5.0"}) as r:
            if r.status_code >= 400:
                return url, False
            ilk = next(r.iter_content(1024), b"")
            return url, len(ilk) > 0
    except Exception:
        return url, False

def sira_anahtari(k):
    grup, ad, logo, tid, url = k
    m = re.search(r"(\d+)", ad)
    sayi = int(m.group(1)) if m else 999
    return (GRUPLAR.index(grup), re.sub(r"\d+", "", ad), sayi, ad)

kanallar = []
gorulen_url = set()

for kaynak in KAYNAKLAR:
    print("Kaynak:", kaynak)
    try:
        metin = requests.get(kaynak, timeout=30).text
    except Exception as e:
        print("  HATA:", e)
        continue

    satirlar = [s.strip() for s in metin.splitlines() if s.strip()]
    for i, satir in enumerate(satirlar):
        if not satir.startswith("#EXTINF"):
            continue
        url = ""
        for j in range(i + 1, min(i + 5, len(satirlar))):
            if not satirlar[j].startswith("#"):
                url = satirlar[j]
                break
        if not url or url in gorulen_url:
            continue

        ad = buyuk(satir.rsplit(",", 1)[-1])
        eski_grup = attr(satir, "group-title")
        if not ad or not spor_mu(ad, eski_grup, kaynak):
            continue

        gorulen_url.add(url)
        kanallar.append((
            grup_bul(ad, eski_grup),
            ad,
            attr(satir, "tvg-logo"),
            epg_id(ad, attr(satir, "tvg-id")),
            url,
        ))

print(f"\nToplanan spor kanali: {len(kanallar)}")

if LINK_KONTROL:
    tum_url = [k[4] for k in kanallar]
    print(f"Link kontrol: {len(tum_url)}")
    calisan = set()
    with ThreadPoolExecutor(max_workers=PARALEL) as ex:
        isler = [ex.submit(link_caliyor_mu, u) for u in tum_url]
        for f in as_completed(isler):
            url, ok = f.result()
            if ok:
                calisan.add(url)
    kanallar = [k for k in kanallar if k[4] in calisan]
    print(f"Calisan: {len(kanallar)}")

kanallar.sort(key=sira_anahtari)

with open(HEDEF, "w", encoding="utf-8") as f:
    f.write(f'#EXTM3U x-tvg-url="{EPG_URL}"\n')
    for grup, ad, logo, tid, url in kanallar:
        logo_kismi = f' tvg-logo="{logo}"' if logo else ""
        f.write(f'#EXTINF:-1 tvg-id="{tid}" tvg-name="{ad}"'
                f'{logo_kismi} group-title="{grup}",{ad}\n')
        f.write(url + "\n")

for g in GRUPLAR:
    print(g, sum(1 for k in kanallar if k[0] == g))
print("Yazildi:", HEDEF)
