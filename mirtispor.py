# -*- coding: utf-8 -*-
# mirtispor.py -> mirtispor.m3u

import re
import html
import requests
from urllib.parse import urljoin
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

HEDEF = "mirtispor.m3u"
EPG_URL = "https://epgshare01.online/epg_ripper_TR1.xml.gz,https://iptv-epg.org/files/epg-tr.xml.gz"
LINK_KONTROL = True
PARALEL = 40

GRUP_BEIN = "🟩◆ beIN SPORTS 🖥"
GRUP_S_TABII_TIVIBU = "🟩◆ S | TABii |TİVİBU SPOR ⚽"
GRUP_SPOR = "🟩◆ SPOR 🏟️"
GRUPLAR = [GRUP_BEIN, GRUP_S_TABII_TIVIBU, GRUP_SPOR]

def buyuk(s):
    s = html.unescape(s or "").strip()
    s = re.sub(r"\s+", " ", s)
    return s.replace("i", "İ").replace("ı", "I").upper()

def sade(s):
    s = buyuk(s)
    for x, y in [("Ç", "C"), ("Ğ", "G"), ("İ", "I"), ("Ö", "O"), ("Ş", "S"), ("Ü", "U")]:
        s = s.replace(x, y)
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9 ]", " ", s)).strip()

def spor_tv_mi(ad):
    """Sadece kanal ADINA bakilir. Grup/kaynak adi spor olsa bile alinmaz."""
    t = sade(ad)
    if not t:
        return False
    # Mac satirlari degil, sadece TV kanali
    if re.search(r"\bVS\b|\bMACI\b|\bKARSILASMA\b|\d{1,2}[:.]\d{2}\b", t):
        return False
    if "RADYO" in t or t.endswith(" FM"):
        return False
    # Tek kural: adinda SPOR / SPORT / BEIN olacak
    return ("SPOR" in t) or ("SPORT" in t) or ("BEIN" in t)

def grup_bul(ad):
    t = sade(ad)
    if "BEIN" in t:
        return GRUP_BEIN
    if re.search(r"\bS SPORT\b|SSPORT|TABII|TIVIBU", t):
        return GRUP_S_TABII_TIVIBU
    return GRUP_SPOR

def epg_id(ad):
    t = sade(ad).replace(" ", "")
    for desen, sablon in [
        (r"BEINSPORTSMAX(\d)", "beIN SPORTS MAX {}"),
        (r"BEINSPORTS?(\d)", "beIN SPORTS {}"),
        (r"BEINCONNECT(\d)", "beIN CONNECT {}"),
        (r"SSPORTPLUS(\d+)", "S Sport Plus {}"),
        (r"SSPORT(\d)", "S Sport {}"),
        (r"SMARTSPOR(\d)", "Smart Spor {}"),
        (r"TIVIBUSPOR(\d)", "Tivibu Spor {}"),
        (r"TABIISPOR(\d+)", "Tabii Spor {}"),
    ]:
        m = re.search(desen, t)
        if m:
            return sablon.format(m.group(1))
    if "BEINSPORTSHABER" in t:
        return "beIN SPORTS HABER"
    if t.startswith("ASPOR"):
        return "A Spor"
    if "TRTSPOR" in t:
        return "TRT Spor"
    if "EUROSPORT1" in t:
        return "Eurosport 1"
    if "EUROSPORT2" in t:
        return "Eurosport 2"
    return buyuk(ad).replace("⭕", "").replace("▶", "").strip()

def ad_temizle(ad):
    ad = buyuk(ad)
    ad = re.sub(r"[⭕▶🟩◆⚽🏟️🖥]", " ", ad)
    ad = re.sub(r"\b(YEDEK|BACKUP|ALT)\s*\d*\b", " ", ad)
    return re.sub(r"\s+", " ", ad).strip(" -|") + " ⭕▶"

def attr(satir, ad):
    m = re.search(ad + r'="([^"]*)"', satir)
    return html.unescape(m.group(1)).strip() if m else ""

def link_caliyor_mu(kayit):
    url, referer, ua = kayit[4], kayit[5], kayit[6]
    headers = {"User-Agent": ua or "Mozilla/5.0"}
    if referer:
        headers["Referer"] = referer
    try:
        with requests.get(url, timeout=8, stream=True, headers=headers) as r:
            if r.status_code >= 400:
                return url, False
            tip = (r.headers.get("Content-Type") or "").lower()
            if "text/html" in tip or "application/json" in tip:
                return url, False
            ilk = next(r.iter_content(8192), b"")
            if not ilk:
                return url, False
            metin = ilk.decode("utf-8", errors="ignore").lstrip()
            if metin.startswith("<") or metin.startswith("{"):
                return url, False
            if "#EXTM3U" in metin:
                # Playlist ise icinde gercek yayin satiri olmali
                satirlar = [s.strip() for s in metin.splitlines()
                            if s.strip() and not s.strip().startswith("#")]
                if not satirlar:
                    # Ilk parca yetmediyse tamini oku
                    kalan = r.content.decode("utf-8", errors="ignore")
                    satirlar = [s.strip() for s in kalan.splitlines()
                                if s.strip() and not s.strip().startswith("#")]
                if not satirlar:
                    return url, False
                # Ilk satir baska playlist ise onu da kontrol et
                hedef = urljoin(url, satirlar[0])
                if ".m3u8" in hedef:
                    try:
                        rr = requests.get(hedef, timeout=8, headers=headers)
                        if rr.status_code >= 400 or "#EXTM3U" not in rr.text:
                            return url, False
                        ic = [s.strip() for s in rr.text.splitlines()
                              if s.strip() and not s.strip().startswith("#")]
                        return url, bool(ic)
                    except Exception:
                        return url, False
                return url, True
            # Dogrudan ts/mp4 yayini
            return url, ("video" in tip or "octet-stream" in tip or "mpegurl" in tip)
    except Exception:
        return url, False

def sira_anahtari(k):
    grup, ad = k[0], k[1]
    m = re.search(r"(\d+)", ad)
    sayi = int(m.group(1)) if m else 999
    return (GRUPLAR.index(grup), re.sub(r"\d+", "", sade(ad)), sayi, ad)

kanallar = []
gorulen_url = set()

for kaynak in KAYNAKLAR:
    print("Kaynak:", kaynak)
    try:
        metin = requests.get(kaynak, timeout=30,
                             headers={"User-Agent": "Mozilla/5.0"}).text
    except Exception as e:
        print("  HATA:", e)
        continue

    satirlar = [s.strip() for s in metin.splitlines() if s.strip()]
    for i, satir in enumerate(satirlar):
        if not satir.startswith("#EXTINF"):
            continue
        url = ""
        referer = ""
        ua = ""
        for j in range(i + 1, min(i + 6, len(satirlar))):
            s = satirlar[j]
            if s.startswith("#EXTVLCOPT:http-referrer="):
                referer = s.split("=", 1)[1].strip()
            elif s.startswith("#EXTVLCOPT:http-user-agent="):
                ua = s.split("=", 1)[1].strip()
            elif not s.startswith("#"):
                url = s
                break
        if not url or url in gorulen_url:
            continue

        ham_ad = satir.rsplit(",", 1)[-1].strip() or attr(satir, "tvg-name")
        if not spor_tv_mi(ham_ad):
            continue

        ad = ad_temizle(ham_ad)
        gorulen_url.add(url)
        kanallar.append((
            grup_bul(ad),
            ad,
            attr(satir, "tvg-logo"),
            epg_id(ad),
            url,
            referer,
            ua,
        ))

print(f"\nToplanan spor TV: {len(kanallar)}")

if LINK_KONTROL:
    print(f"Link kontrol: {len(kanallar)}")
    calisan = set()
    with ThreadPoolExecutor(max_workers=PARALEL) as ex:
        isler = [ex.submit(link_caliyor_mu, k) for k in kanallar]
        for f in as_completed(isler):
            url, ok = f.result()
            if ok:
                calisan.add(url)
    kanallar = [k for k in kanallar if k[4] in calisan]
    print(f"Calisan: {len(kanallar)}")

kanallar.sort(key=sira_anahtari)

with open(HEDEF, "w", encoding="utf-8") as f:
    f.write(f'#EXTM3U x-tvg-url="{EPG_URL}"\n')
    for grup, ad, logo, tid, url, referer, ua in kanallar:
        logo_kismi = f' tvg-logo="{logo}"' if logo else ""
        f.write(f'#EXTINF:-1 tvg-id="{tid}" tvg-name="{tid}"'
                f'{logo_kismi} group-title="{grup}",{ad}\n')
        if referer:
            f.write(f"#EXTVLCOPT:http-referrer={referer}\n")
        if ua:
            f.write(f"#EXTVLCOPT:http-user-agent={ua}\n")
        f.write(url + "\n")

for g in GRUPLAR:
    print(g, sum(1 for k in kanallar if k[0] == g))
print("Yazildi:", HEDEF)
