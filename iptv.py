# -*- coding: utf-8 -*-
from playwright.sync_api import sync_playwright
import re
import os
import codecs
import shutil

OUTPUT_FILE = "68.m3u"
GROUP = "🟨◆  ULUSAL⭕"

CHANNELS = {
    "SHOW ⭕": {"page": "https://www.showtv.com.tr/canli-yayin", "logo": "https://raw.githubusercontent.com/canahmetdogan-rgb/Tv/refs/heads/main/logo/show.png", "keyword": "show tv", "marker": "# MIRTI68_SHOWTV_AUTO"},
    "KANAL D ⭕": {"page": "https://www.kanald.com.tr/canli-yayin", "logo": "https://raw.githubusercontent.com/canahmetdogan-rgb/Tv/refs/heads/main/logo/kanald.png", "keyword": "kanal d HD.tr", "marker": "# MIRTI68_KANALD_AUTO"},
    "STAR ⭕": {"page": "https://www.startv.com.tr/canli-yayin", "logo": "https://raw.githubusercontent.com/canahmetdogan-rgb/Tv/refs/heads/main/logo/star.png", "keyword": "star tv", "marker": "# MIRTI68_STARTV_AUTO"},
    "NOW ⭕": {"page": "https://www.nowtv.com.tr/canli-yayin", "logo": "https://raw.githubusercontent.com/canahmetdogan-rgb/Tv/refs/heads/main/logo/nowtv.png", "keyword": "fox.tr", "marker": "# MIRTI68_NOWTV_AUTO"},
    "KANAL 7 ⭕": {"page": "https://www.kanal7.com/canli-izle", "logo": "https://raw.githubusercontent.com/canahmetdogan-rgb/Tv/refs/heads/main/logo/kanal7.png", "keyword": "kanal 7.tr", "marker": "# MIRTI68_KANAL7_AUTO"},
    "TV8 ⭕": {"page": "https://www.tv8.com.tr/canli-yayin", "logo": "https://raw.githubusercontent.com/canahmetdogan-rgb/Tv/refs/heads/main/logo/tv8.png", "keyword": "tv8", "marker": "# MIRTI68_TV8_AUTO"},
    "360 ⭕": {"page": "https://www.tv360.com.tr/canli-yayin", "logo": "https://raw.githubusercontent.com/canahmetdogan-rgb/Tv/refs/heads/main/logo/360.png", "keyword": "360.tr", "marker": "# MIRTI68_360_AUTO"},
    "TV 4 ⭕": {"page": "https://www.tv4.com.tr/canli-yayin", "logo": "https://raw.githubusercontent.com/canahmetdogan-rgb/Tv/refs/heads/main/logo/tv4.png", "keyword": "tv4.tr", "marker": "# MIRTI68_TV4_AUTO"},
    "TV 2 ⭕": {"page": "https://www.tv2.com.tr/canli-yayin", "logo": "https://raw.githubusercontent.com/canahmetdogan-rgb/Tv/refs/heads/main/logo/tv2.png", "keyword": "tv2.tr", "marker": "# MIRTI68_TV2_AUTO"},
}

def temizle(text):
    return re.sub(r'\s+', ' ', text or '').strip()

def normalize_marker(text):
    return re.sub(r'\s+', '', (text or '').strip().upper())

def normalize_isim(text):
    t = (text or '').upper().translate(str.maketrans("ÇĞİŞÖÜ", "CGISOU"))
    t = re.sub(r'[^A-Z0-9 ]', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'\s+TV$', '', t)
    return t.replace(" ", "")

def extinf_satiri(line):
    return line.lstrip().startswith("#EXTINF:")

def marker_satiri(line):
    return line.strip().startswith("# MIRTI68_")

def url_satiri(line):
    return line.strip().startswith(("http://", "https://"))

def grup_bul(record):
    for line in record:
        if extinf_satiri(line):
            m = re.search(r'group-title="([^"]*)"', line)
            if m:
                return m.group(1)
    return ""

def isim_bul(record):
    for line in record:
        if extinf_satiri(line):
            if "," in line:
                return temizle(line.rsplit(",", 1)[-1])
            m = re.search(r'tvg-name="([^"]*)"', line)
            if m:
                return temizle(m.group(1))
    return ""

def marker_bul(record):
    for line in record:
        if marker_satiri(line):
            return line.strip()
    return None

def kayit_sayisi(records):
    return sum(1 for r in records if any(extinf_satiri(x) for x in r))

def catchup_ekle(extinf, url):
    for attr in ("catchup", "catchup-days", "catchup-source", "timeshift", "tvg-rec"):
        extinf = re.sub(rf'\s+{attr}="[^"]*"', '', extinf)
    baz = url.split("?")[0] if url else ""
    source = f"{baz}?from={{utc}}&to={{lutc}}" if baz else ""
    ek = f' catchup="flussonic" catchup-days="1" catchup-source="{source}" tvg-rec="3"'
    if "," in extinf:
        bas, son = extinf.rsplit(",", 1)
        return bas + ek + "," + son
    return extinf + ek

def dosyayi_oku():
    if not os.path.exists(OUTPUT_FILE):
        raise FileNotFoundError(f"{OUTPUT_FILE} bulunamadi!")
    raw = open(OUTPUT_FILE, "rb").read()
    bom = raw.startswith(codecs.BOM_UTF8)
    metin = raw.decode("utf-8-sig")
    newline = "\r\n" if "\r\n" in metin else "\n"
    satirlar = metin.splitlines()
    ilk = next((i for i, l in enumerate(satirlar) if extinf_satiri(l) or marker_satiri(l)), len(satirlar))
    baslik, govde = satirlar[:ilk], satirlar[ilk:]
    records, current = [], []
    for line in govde:
        if marker_satiri(line):
            if current and any(extinf_satiri(x) for x in current) and any(url_satiri(x) for x in current):
                records.append(current); current = []
            current.append(line); continue
        if extinf_satiri(line):
            if current and any(extinf_satiri(x) for x in current):
                records.append(current); current = []
            current.append(line); continue
        current.append(line)
    if current:
        records.append(current)
    if not any(x.lstrip().startswith("#EXTM3U") for x in baslik):
        raise ValueError("M3U basligi bulunamadi!")
    return baslik, records, "utf-8-sig" if bom else "utf-8", newline

def eski_kayit_index(records, marker, name):
    hedef_marker = normalize_marker(marker)
    for i, record in enumerate(records):
        m = marker_bul(record)
        if m and normalize_marker(m) == hedef_marker:
            return i
    hedef_isim = normalize_isim(name)
    for i, record in enumerate(records):
        if grup_bul(record) == GROUP and normalize_isim(isim_bul(record)) == hedef_isim:
            return i
    return None

def eski_url_bul(records, marker, name):
    i = eski_kayit_index(records, marker, name)
    if i is None:
        return None
    for line in reversed(records[i]):
        if url_satiri(line):
            return line.strip()
    return None

def get_link(page_url, keyword):
    found = []
    kw = keyword.lower()
    def on_dialog(dialog):
        found.extend(re.findall(r'https?://[^\s\'"<>]+\.m3u8[^\s\'"<>]*', dialog.message))
        try: dialog.accept()
        except Exception: pass
    def on_response(response):
        url = response.url
        if ".m3u8" in url.lower() and (kw in url.lower() or "daioncdn.net" in url.lower() or "ercdn.net" in url.lower()):
            if url not in found:
                print(f"  [NETWORK] {url[:120]}...")
                found.append(url)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36")
        page.on("dialog", on_dialog)
        page.on("response", on_response)
        print(f"[*] {keyword} -> {page_url}")
        try:
            page.goto(page_url, timeout=45000, wait_until="domcontentloaded")
            page.wait_for_timeout(7000)
            try:
                for url in re.findall(r'https?://[^\s\'"<>]+\.m3u8[^\s\'"<>]*', page.content()):
                    if (kw in url.lower() or "daioncdn.net" in url.lower() or "ercdn.net" in url.lower()) and url not in found:
                        found.append(url)
            except Exception:
                pass
            for selector in ["button", ".play-button", ".vjs-big-play-button", "[class*=play]", ".atv-player", ".ciner-player"]:
                try:
                    page.click(selector, timeout=1200)
                    page.wait_for_timeout(1500)
                except Exception:
                    pass
            page.wait_for_timeout(8000)
        except Exception as e:
            print(f"  [!] Hata: {e}")
        finally:
            browser.close()
    for url in found:
        if kw in url.lower() and "daioncdn.net" in url.lower():
            return url
    for url in found:
        if "daioncdn.net" in url.lower() or "ercdn.net" in url.lower():
            return url
    return found[0] if found else None

def extinf_hazirla(name, info, eski_extinf, url):
    logo = info["logo"]
    if eski_extinf:
        extinf = eski_extinf.strip()
        if 'tvg-logo="' in extinf:
            extinf = re.sub(r'tvg-logo="[^"]*"', f'tvg-logo="{logo}"', extinf)
        else:
            extinf = extinf.replace("#EXTINF:-1", f'#EXTINF:-1 tvg-logo="{logo}"', 1)
        if 'group-title="' in extinf:
            extinf = re.sub(r'group-title="[^"]*"', f'group-title="{GROUP}"', extinf)
        else:
            extinf = extinf.replace("#EXTINF:-1", f'#EXTINF:-1 group-title="{GROUP}"', 1)
        if "," in extinf:
            extinf = extinf.rsplit(",", 1)[0] + "," + temizle(name)
        return catchup_ekle(extinf, url)
    extinf = f'#EXTINF:-1 tvg-name="{temizle(name)}" tvg-logo="{logo}" group-title="{GROUP}",{temizle(name)}'
    return catchup_ekle(extinf, url)

def yeni_kayit_olustur(name, info, url, eski_record=None):
    eski_extinf, extra = None, []
    if eski_record:
        for line in eski_record:
            if extinf_satiri(line):
                eski_extinf = line
            elif line.startswith(("#EXTVLCOPT:", "#KODIPROP:")):
                extra.append(line)
    return [info["marker"], extinf_hazirla(name, info, eski_extinf, url)] + extra + [url]

def ekleme_yeri(records):
    # 1) Grup varsa grubun sonu
    son = None
    for i, record in enumerate(records):
        if grup_bul(record) == GROUP:
            son = i
    if son is not None:
        return son + 1, "grup var, sonuna eklendi"
    # 2) Grup yoksa ULUSAL gruplarinin hemen arkasi (sari blok bozulmaz)
    son = None
    for i, record in enumerate(records):
        if "ULUSAL" in grup_bul(record).upper():
            son = i
    if son is not None:
        return son + 1, "grup yoktu, ULUSAL bloktan sonra kuruldu"
    # 3) Hic ULUSAL yoksa listenin basi
    return 0, "grup yoktu, listenin basina kuruldu"

def main():
    print("=" * 55)
    print(" MIRTI68 ULUSAL v8 - GRUP YOKSA KUR, VARSA GUNCELLE")
    print("=" * 55)
    baslik, records, encoding, newline = dosyayi_oku()
    eski_toplam = kayit_sayisi(records)
    print(f"[BILGI] Mevcut kayit: {eski_toplam} | Hedef grup: {GROUP}")

    results = {}
    for name, info in CHANNELS.items():
        print("\n" + "-" * 45)
        print(f"KANAL: {name}")
        url = get_link(info["page"], info["keyword"])
        if not url:
            url = eski_url_bul(records, info["marker"], name)
            print("[ESKI YAYIN KORUNDU]" if url else "[YAYIN YOK] Dokunulmuyor")
            if not url:
                continue
        else:
            print(f"[YAYIN BULUNDU] {url[:100]}")
        results[name] = url

    if not results:
        print("\nHICBIR YAYIN YOK. DOSYAYA DOKUNULMADI.")
        return

    son_records = list(records)
    degisen = 0
    eklenecek = []

    for name, info in CHANNELS.items():
        if name not in results:
            continue
        idx = eski_kayit_index(son_records, info["marker"], name)
        if idx is not None:
            son_records[idx] = yeni_kayit_olustur(name, info, results[name], son_records[idx])
            degisen += 1
            print(f"[YERINDE GUNCELLENDI] {name} -> sira {idx} korundu")
        else:
            eklenecek.append(yeni_kayit_olustur(name, info, results[name]))
            print(f"[YENI EKLENECEK] {name}")

    if eklenecek:
        yer, aciklama = ekleme_yeri(son_records)
        print(f"[GRUP] {GROUP}: {aciklama}")
        son_records = son_records[:yer] + eklenecek + son_records[yer:]

    yeni_toplam = kayit_sayisi(son_records)
    beklenen = eski_toplam + len(eklenecek)
    print(f"\nEski: {eski_toplam} | Guncellenen: {degisen} | Yeni: {len(eklenecek)} | Silinen: 0")
    print(f"Beklenen: {beklenen} | Hazirlanan: {yeni_toplam}")
    if yeni_toplam != beklenen:
        print("[GUVENLIK HATASI] Sayi tutmadi. DOSYAYA DOKUNULMADI.")
        return

    shutil.copy2(OUTPUT_FILE, OUTPUT_FILE + ".bak")
    temp_file = OUTPUT_FILE + ".tmp"
    try:
        sonuc = list(baslik)
        for record in son_records:
            sonuc.extend(record)
        with open(temp_file, "w", encoding=encoding, newline="") as f:
            f.write(newline.join(sonuc) + newline)
        kontrol = open(temp_file, encoding="utf-8-sig").read()
        gercek = sum(1 for l in kontrol.splitlines() if extinf_satiri(l))
        if gercek != yeni_toplam or not kontrol.startswith("#EXTM3U"):
            raise ValueError(f"Kontrol basarisiz: {gercek} != {yeni_toplam}")
        os.replace(temp_file, OUTPUT_FILE)
    except Exception as e:
        if os.path.exists(temp_file):
            os.remove(temp_file)
        print(f"[YAZMA HATASI] {e}. Orijinal korunuyor.")
        return

    print("=" * 55)
    print(f"Onceki: {eski_toplam} | Yeni: {gercek} | Silinen: 0")
    print(f"GRUP: {GROUP} - SIRA KORUNDU, YEDEKLER DURUYOR")
    print("=" * 55)

if __name__ == "__main__":
    main()
