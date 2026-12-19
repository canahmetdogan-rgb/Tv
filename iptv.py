from playwright.sync_api import sync_playwright
import re
import os
import codecs
import shutil

OUTPUT_FILE = "mirtitv.m3u"
GROUP = "🟨◆  ULUSAL a"

# ==================================================
# MIRTI68 ULUSAL OTOMATIK GUNCELLEYICI v6
# TEKRAR YOK - YERINDE GUNCELLE - SIRA KORUNUR
# TEST 3 + TVG-REC 3
# ==================================================

CHANNELS = {
    "SHOW ⭕": {
        "page": "https://www.showtv.com.tr/canli-yayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/show.png",
        "keyword": "show tv",
        "marker": "# MIRTI68_SHOWTV_AUTO"
    },
    "KANAL D ⭕": {
        "page": "https://www.kanald.com.tr/canli-yayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/kanald.png",
        "keyword": "kanal d HD.tr",
        "marker": "# MIRTI68_KANALD_AUTO"
    },
    "STAR ⭕": {
        "page": "https://www.startv.com.tr/canli-yayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/star.png",
        "keyword": "star tv",
        "marker": "# MIRTI68_STARTV_AUTO"
    },
    "NOW ⭕": {
        "page": "https://www.nowtv.com.tr/canli-yayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/nowtv.png",
        "keyword": "fox.tr",
        "marker": "# MIRTI68_NOWTV_AUTO"
    },
    "KANAL 7 ⭕": {
        "page": "https://www.kanal7.com/canli-izle",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/kanal7.png",
        "keyword": "kanal 7.tr",
        "marker": "# MIRTI68_KANAL7_AUTO"
    },
    "TV8 ⭕": {
        "page": "https://www.tv8.com.tr/canli-yayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/tv8.png",
        "keyword": "tv8",
        "marker": "# MIRTI68_TV8_AUTO"
    },
    "360 ⭕": {
        "page": "https://www.tv360.com.tr/canli-yayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/360.png",
        "keyword": "360.tr",
        "marker": "# MIRTI68_360_AUTO"
    },
    "TV 4 ⭕": {
        "page": "https://www.tv4.com.tr/canli-yayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/tv4.png",
        "keyword": "tv4.tr",
        "marker": "# MIRTI68_TV4_AUTO"
    },
    "TV 2 ⭕": {
        "page": "https://www.tv2.com.tr/canli-yayin",
        "logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/tv2.png",
        "keyword": "tv2.tr",
        "marker": "# MIRTI68_TV2_AUTO"
    }
}

def temizle(text):
    return re.sub(r'\s+', ' ', text or '').strip()

def normalize_marker(text):
    return re.sub(r'\s+', '', (text or '').strip().upper())

def normalize_isim(text):
    # SHOW ⭕ / SHOW / Show Tv -> SHOW
    t = (text or '').upper()
    t = re.sub(r'[^A-Z0-9 ]', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    # TV eki varyasyonlarini birlestir: SHOW TV -> SHOW
    t = re.sub(r'\s+TV$', '', t)
    return t

def extinf_satiri(line):
    return line.lstrip().startswith("#EXTINF:")

def marker_satiri(line):
    return line.strip().startswith("# MIRTI68_")

def url_satiri(line):
    return line.strip().startswith(("http://", "https://"))

def grup_ulusal_mi(group_title):
    temiz = re.sub(r'[^A-Za-z0-9]', '', group_title or '').upper()
    return "ULUSAL" in temiz

def grup_bul(record):
    for line in record:
        if extinf_satiri(line):
            match = re.search(r'group-title="([^"]*)"', line)
            if match:
                return match.group(1)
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
    return sum(1 for record in records if any(extinf_satiri(x) for x in record))

# ==================================================
# TEST 3 + TVG-REC 3
# ==================================================
def catchup_ekle(extinf, url):
    extinf = re.sub(r'\s+catchup="[^"]*"', '', extinf)
    extinf = re.sub(r'\s+catchup-days="[^"]*"', '', extinf)
    extinf = re.sub(r'\s+catchup-source="[^"]*"', '', extinf)
    extinf = re.sub(r'\s+timeshift="[^"]*"', '', extinf)
    extinf = re.sub(r'\s+tvg-rec="[^"]*"', '', extinf)
    baz = url.split("?")[0] if url else ""
    catchup_source = f"{baz}?from={{utc}}&to={{lutc}}" if baz else ""
    catchup_attr = f' catchup="flussonic" catchup-days="1" catchup-source="{catchup_source}" tvg-rec="3"'
    if "," in extinf:
        bas, son = extinf.rsplit(",", 1)
        return bas + catchup_attr + "," + son
    return extinf + catchup_attr

# ==================================================
# DOSYA OKUMA
# ==================================================
def dosyayi_oku():
    if not os.path.exists(OUTPUT_FILE):
        raise FileNotFoundError(f"{OUTPUT_FILE} bulunamadi!")
    with open(OUTPUT_FILE, "rb") as f:
        raw = f.read()
    bom = raw.startswith(codecs.BOM_UTF8)
    metin = raw.decode("utf-8-sig")
    newline = "\r\n" if "\r\n" in metin else "\n"
    satirlar = metin.splitlines()
    ilk_kayit = next(
        (i for i, line in enumerate(satirlar) if extinf_satiri(line) or marker_satiri(line)),
        len(satirlar)
    )
    baslik = satirlar[:ilk_kayit]
    govde = satirlar[ilk_kayit:]
    records = []
    current = []
    for line in govde:
        is_marker = marker_satiri(line)
        is_extinf = extinf_satiri(line)
        if is_marker:
            onceki_yayin_var = any(url_satiri(x) for x in current)
            onceki_extinf_var = any(extinf_satiri(x) for x in current)
            if current and onceki_extinf_var and onceki_yayin_var:
                records.append(current)
                current = []
            current.append(line)
            continue
        if is_extinf:
            onceki_extinf_var = any(extinf_satiri(x) for x in current)
            if current and onceki_extinf_var:
                records.append(current)
                current = []
            current.append(line)
            continue
        current.append(line)
    if current:
        records.append(current)
    if not any(x.lstrip().startswith("#EXTM3U") for x in baslik):
        raise ValueError("M3U basligi bulunamadi!")
    return (baslik, records, "utf-8-sig" if bom else "utf-8", newline)

def eski_kayit_bul(records, marker, name):
    hedef_marker = normalize_marker(marker)
    hedef_isim = normalize_isim(name)
    for record in records:
        m = marker_bul(record)
        if m and normalize_marker(m) == hedef_marker:
            return record
    # Marker yoksa isim + ULUSAL grubu ile bul
    # Bu, eski marker'siz kayitlarin tekrar olmasini engeller
    for record in records:
        if not grup_ulusal_mi(grup_bul(record)):
            continue
        if normalize_isim(isim_bul(record)) == hedef_isim:
            return record
    return None

def eski_url_bul(records, marker, name):
    record = eski_kayit_bul(records, marker, name)
    if not record:
        return None
    for line in reversed(record):
        if url_satiri(line):
            return line.strip()
    return None

# ==================================================
# PLAYWRIGHT YAYIN BULMA
# ==================================================
def get_link(page_url, keyword):
    found = []
    keyword_lower = keyword.lower()
    def on_dialog(dialog):
        urls = re.findall(r'https?://[^\s\'"<>]+\.m3u8[^\s\'"<>]*', dialog.message)
        found.extend(urls)
        try:
            dialog.accept()
        except Exception:
            pass
    def on_response(response):
        url = response.url
        if ".m3u8" not in url.lower():
            return
        if keyword_lower in url.lower() or "daioncdn.net" in url.lower() or "ercdn.net" in url.lower():
            if url not in found:
                print(f"  [NETWORK] {url[:120]}...")
                found.append(url)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36"
        )
        page.on("dialog", on_dialog)
        page.on("response", on_response)
        print(f"[*] {keyword} -> {page_url}")
        try:
            page.goto(page_url, timeout=45000, wait_until="domcontentloaded")
            page.wait_for_timeout(7000)
            try:
                content = page.content()
                urls = re.findall(r'https?://[^\s\'"<>]+\.m3u8[^\s\'"<>]*', content)
                for url in urls:
                    if keyword_lower in url.lower() or "daioncdn.net" in url.lower() or "ercdn.net" in url.lower():
                        if url not in found:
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
        if keyword_lower in url.lower() and "daioncdn.net" in url.lower():
            return url
    for url in found:
        if "daioncdn.net" in url.lower() or "ercdn.net" in url.lower():
            return url
    return found[0] if found else None

# ==================================================
# EXTINF GUNCELLE - TEST 3 + TVG-REC 3
# ==================================================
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
            bas, _ = extinf.rsplit(",", 1)
            extinf = bas + "," + temizle(name)
        return catchup_ekle(extinf, url)
    display_name = temizle(name)
    extinf = f'#EXTINF:-1 tvg-name="{display_name}" tvg-logo="{logo}" group-title="{GROUP}",{display_name}'
    return catchup_ekle(extinf, url)

def yeni_kayit_olustur(name, info, url, eski_record=None):
    eski_extinf = None
    extra_options = []
    if eski_record:
        for line in eski_record:
            if extinf_satiri(line):
                eski_extinf = line
            elif line.startswith(("#EXTVLCOPT:", "#KODIPROP:")):
                extra_options.append(line)
    extinf = extinf_hazirla(name, info, eski_extinf, url)
    record = [info["marker"], extinf]
    record.extend(extra_options)
    record.append(url)
    return record

# ==================================================
# ANA GUNCELLEME - TEKRAR YOK, YERINDE GUNCELLE
# ==================================================
def main():
    print("=" * 55)
    print(" MIRTI68 ULUSAL v6 - TEKRAR YOK, YERINDE GUNCELLE")
    print(" TEST 3 + TVG-REC 3")
    print("=" * 55)
    baslik, records, encoding, newline = dosyayi_oku()
    eski_toplam = kayit_sayisi(records)
    print(f"[BILGI] Mevcut kayit: {eski_toplam}")
    print(f"[BILGI] Hedef grup: {GROUP}")

    results = {}
    for name, info in CHANNELS.items():
        print("\n" + "-" * 45)
        print(f"KANAL: {name}")
        url = get_link(info["page"], info["keyword"]) if not info.get("direct") else info["direct"]
        if not url:
            url = eski_url_bul(records, info["marker"], name)
            if url:
                print("[ESKI YAYIN KORUNDU - YERINDE GUNCELLENECEK]")
            else:
                print("[YAYIN BULUNAMADI] Eklenmeyecek, mevcutlara dokunulmayacak")
                continue
        else:
            print(f"[YAYIN BULUNDU] {url[:100]}")
        results[name] = url

    if not results:
        print("\nHICBIR YAYIN BULUNAMADI. DOSYAYA DOKUNULMADI.")
        return

    # 1. HER KANAL ICIN ESKI KONUMU BUL
    # Ayni kanal hem marker'li hem marker'siz varsa ikisini de sil
    son_records = list(records)
    silinen = 0
    degisen = 0
    eklenecek_yeni = []  # Listede hic olmayanlar icin

    for name, info in CHANNELS.items():
        if name not in results:
            continue
        url = results[name]
        hedef_marker = normalize_marker(info["marker"])
        hedef_isim = normalize_isim(name)

        # Bu kanala ait tum eski kayitlarin indexleri
        eski_indexler = []
        for idx, record in enumerate(son_records):
            m = marker_bul(record)
            if m and normalize_marker(m) == hedef_marker:
                eski_indexler.append(idx)
                continue
            if grup_ulusal_mi(grup_bul(record)) and normalize_isim(isim_bul(record)) == hedef_isim:
                eski_indexler.append(idx)

        eski_record = son_records[eski_indexler[0]] if eski_indexler else None
        yeni_record = yeni_kayit_olustur(name, info, url, eski_record)

        if eski_indexler:
            # Ilk eski konumuna yeni kaydi koy, diger tekrarlari sil
            # Tersten sil ki indexler kaymasin
            ilk = eski_indexler[0]
            for idx in reversed(eski_indexler[1:]):
                del son_records[idx]
                silinen += 1
            son_records[ilk] = yeni_record
            degisen += 1
            print(f"[YERINDE GUNCELLENDI] {name} -> sira {ilk} korundu")
        else:
            eklenecek_yeni.append(yeni_record)
            print(f"[YENI EKLENECEK] {name}")

    # 2. HIC OLMAYANLARI ULUSAL GRUBUNUN SONUNA EKLE (en uste degil)
    if eklenecek_yeni:
        ulusal_son = None
        for i, record in enumerate(son_records):
            if grup_ulusal_mi(grup_bul(record)):
                ulusal_son = i
        if ulusal_son is None:
            print("\n[UYARI] ULUSAL grubu bulunamadi. DOSYAYA DOKUNULMADI.")
            return
        # ULUSAL grubunun son kaydindan sonraya ekle
        son_records = son_records[:ulusal_son + 1] + eklenecek_yeni + son_records[ulusal_son + 1:]

    # GUVENLIK KONTROLU
    yeni_toplam = kayit_sayisi(son_records)
    beklenen = eski_toplam - silinen + len(eklenecek_yeni)
    # degisenler sayiyi degistirmez, sadece yerinde degisir
    print("\n[GUVENLIK KONTROLU - TEKRAR YOK]")
    print(f"Eski toplam          : {eski_toplam}")
    print(f"Silinen tekrar       : {silinen}")
    print(f"Yerinde guncellenen  : {degisen}")
    print(f"Yeni eklenen         : {len(eklenecek_yeni)}")
    print(f"Beklenen toplam      : {beklenen}")
    print(f"Hazirlanan toplam    : {yeni_toplam}")

    if yeni_toplam != beklenen:
        print("\n[GUVENLIK HATASI] Sayi tutmadi. DOSYAYA DOKUNULMADI.")
        return

    backup_file = OUTPUT_FILE + ".bak"
    try:
        shutil.copy2(OUTPUT_FILE, backup_file)
        print(f"\n[YEDEK ALINDI] {backup_file}")
    except Exception as e:
        print(f"\n[YEDEK HATASI] {e}. DOSYAYA DOKUNULMADI.")
        return

    temp_file = OUTPUT_FILE + ".tmp"
    try:
        sonuc = list(baslik)
        for record in son_records:
            sonuc.extend(record)
        yeni_metin = newline.join(sonuc) + newline
        with open(temp_file, "w", encoding=encoding, newline="") as f:
            f.write(yeni_metin)
        with open(temp_file, "r", encoding="utf-8-sig") as f:
            kontrol = f.read()
        gercek_sayi = sum(1 for line in kontrol.splitlines() if extinf_satiri(line))
        if gercek_sayi != yeni_toplam:
            raise ValueError(f"Kanal sayisi uyusmuyor! Hazirlanan: {yeni_toplam}, Dosyadaki: {gercek_sayi}")
        if not kontrol.startswith("#EXTM3U"):
            raise ValueError("M3U basligi kontrolu basarisiz.")
        os.replace(temp_file, OUTPUT_FILE)
    except Exception as e:
        if os.path.exists(temp_file):
            os.remove(temp_file)
        print(f"\n[DOSYA YAZMA HATASI] {e}. Orijinal dosya korunuyor.")
        return

    print("\n" + "=" * 55)
    print("          GUNCELLEME TAMAMLANDI - TEKRAR YOK")
    print("=" * 55)
    print(f"Onceki toplam kanal    : {eski_toplam}")
    print(f"Yeni toplam kanal      : {gercek_sayi}")
    print(f"Temizlenen tekrar     : {silinen}")
    print(f"Yerinde guncellenen   : {degisen}")
    print(f"Yeni eklenen          : {len(eklenecek_yeni)}")
    print(f"GRUP: {GROUP} - SIRA KORUNDU")
    print(f"DOSYA : {OUTPUT_FILE} / YEDEK : {backup_file}")
    print("=" * 55)

if __name__ == "__main__":
    main()
