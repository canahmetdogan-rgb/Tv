import os
import re
import requests
import concurrent.futures
from datetime import datetime

M3U_FILE = "mirtitv.m3u"
GRUP = "🟩◆ GOLLER ⭕"

# Sade bu sezon
SEZON_ID = 3974
SEZON_ADI = "2026/2027"
HAFTALAR = range(1, 39)

HEADERS = {"User-Agent": "Mozilla/5.0"}

def tarih_al(event):
    for k in ["matchDate", "eventDate", "date", "startDate", "matchDateTime", "dateTime"]:
        v = event.get(k)
        if v:
            return str(v)
    return ""

def tarih_parse(s):
    if not s:
        return datetime.min
    s = s.strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d.%m.%Y %H:%M", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(s[:len(fmt)+2].strip(), fmt)
        except:
            pass
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).replace(tzinfo=None)
    except:
        return datetime.min

def tarih_yaz(s):
    d = tarih_parse(s)
    if d == datetime.min:
        return ""
    return d.strftime("%d.%m.%Y")

def hafta_cek(hafta):
    url = f"https://beinsports.com.tr/api/highlights/events?sp=1&o=18&s={SEZON_ID}&r={hafta}&st=0"
    try:
        r = requests.get(url, timeout=15, headers=HEADERS)
        r.raise_for_status()
        events = r.json().get("Data", {}).get("events", [])
        sonuc = []
        for e in events:
            video = e.get("highlightVideoUrl")
            if not video:
                continue
            home = e.get("homeTeam", {}).get("name", "Ev Sahibi")
            hs = e.get("homeTeam", {}).get("matchScore", "-")
            away = e.get("awayTeam", {}).get("name", "Deplasman")
            as_ = e.get("awayTeam", {}).get("matchScore", "-")
            logo = e.get("highlightThumbnail", "") or ""
            mid = e.get("matchId", "") or ""
            tarih = tarih_al(e)
            tarih_str = tarih_yaz(tarih)

            title = f"{home} {hs}-{as_} {away}"
            if tarih_str:
                title = f"{tarih_str} | {title}"
            title = f"{title} | {hafta}. Hafta"

            line1 = f'#EXTINF:-1 tvg-id="{mid}" tvg-logo="{logo}" group-title="{GRUP}",{title}'
            sonuc.append((tarih_parse(tarih), hafta, line1, video))
        return sonuc
    except Exception as ex:
        print(f"Hata hafta {hafta}: {ex}")
        return []

def main():
    if not os.path.exists(M3U_FILE):
        print(f"HATA: {M3U_FILE} yok")
        return

    with open(M3U_FILE, "r", encoding="utf-8", errors="ignore") as f:
        icerik = f.read()

    if len(icerik) < 100:
        print("HATA: M3U cok kucuk, dokunulmadi")
        return

    maclar = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        for liste in ex.map(hafta_cek, HAFTALAR):
            maclar.extend(liste)

    if not maclar:
        print("HATA: Gol bulunamadi, dosyaya dokunulmadi")
        return

    # En yeni en ustte, tarih yoksa hafta buyuk olan ustte
    maclar.sort(key=lambda x: (x[0], x[1]), reverse=True)

    # Tekrar URL sil
    gorulen = set()
    temiz = []
    for m in maclar:
        if m[3] in gorulen:
            continue
        gorulen.add(m[3])
        temiz.append(m)

    yeni_blok = []
    for _, _, line1, video in temiz:
        yeni_blok.append(line1)
        yeni_blok.append(video)
    yeni_blok_text = "\n".join(yeni_blok) + "\n"

    satirlar = icerik.splitlines()

    # Eski GOLLER grubunu sil, yerini hatirla
    yeni_satirlar = []
    eski_yer = None
    i = 0
    while i < len(satirlar):
        satir = satirlar[i]
        if satir.startswith("#EXTINF") and f'group-title="{GRUP}"' in satir:
            if eski_yer is None:
                eski_yer = len(yeni_satirlar)
            i += 1
            # URL satirini da atla
            while i < len(satirlar) and not satirlar[i].startswith("#EXTINF"):
                i += 1
                break
            continue
        yeni_satirlar.append(satir)
        i += 1

    if eski_yer is not None:
        ekleme_yeri = eski_yer
    else:
        # 【entity-beIN SPORTS¦canonical_name=beIN SPORTS】 grubunun sonuna ekle, yoksa dosya sonuna
        ekleme_yeri = len(yeni_satirlar)
        son_bein = -1
        for idx, s in enumerate(yeni_satirlar):
            if s.startswith("#EXTINF") and "【entity-beIN SPORTS¦canonical_name=beIN SPORTS】" in s:
                son_bein = idx
        if son_bein != -1:
            # o kanalin URL satirindan sonra
            ekleme_yeri = son_bein + 2
            if ekleme_yeri > len(yeni_satirlar):
                ekleme_yeri = len(yeni_satirlar)

    yeni_satirlar[ekleme_yeri:ekleme_yeri] = yeni_blok

    with open(M3U_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(yeni_satirlar).rstrip() + "\n")

    print(f"OK: {len(temiz)} mac {GRUP} grubuna yazildi - {SEZON_ADI}")

if __name__ == "__main__":
    main()
