import requests
import re
import time
import html

BASE = "https://www.kanald.com.tr"
HEDEF = "dizikanald.m3u"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
BEKLEME = 0.2

DIZILER = [
    ("Uzak Sehir", "uzak-sehir"),
    ("Guller ve Gunahlar", "guller-ve-gunahlar"),
    ("Haysiyet", "haysiyet"),
    ("Karakuyu", "karakuyu"),
    ("Susuz Yaz", "susuz-yaz"),
    ("Daha 17", "daha-17"),
]

def temiz_url(u):
    u = html.unescape(u).strip()
    if u.startswith("//"):
        u = "https:" + u
    if u.startswith("/"):
        u = BASE + u
    return u

def get_logo(slug):
    try:
        r = requests.get(f"{BASE}/{slug}", headers={"User-Agent": UA}, timeout=15)
        if r.status_code != 200:
            return ""
        text = html.unescape(r.text)
    except Exception as e:
        print(f"    Logo hatasi: {e}")
        return ""
    for pat in [
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
        r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']twitter:image["\']',
    ]:
        m = re.search(pat, text, re.I)
        if m:
            u = temiz_url(m.group(1))
            if u.endswith((".jpg", ".jpeg", ".png", ".webp")) or "image" in u or "poster" in u:
                print(f"    Logo: {u}")
                return u
    for img in re.findall(r'<img[^>]+src=["\']([^"\']+)["\'][^>]*>', text, re.I):
        u = temiz_url(img)
        if slug in u.lower() and u.endswith((".jpg", ".jpeg", ".png", ".webp")):
            if "icon" not in u.lower() and "avatar" not in u.lower():
                print(f"    Logo: {u}")
                return u
    for img in re.findall(r'<img[^>]+src=["\']([^"\']+)["\'][^>]*>', text, re.I):
        u = temiz_url(img)
        if u.endswith((".jpg", ".jpeg", ".png", ".webp")) and "logo" not in u.lower():
            print(f"    Logo: {u}")
            return u
    print("    Logo bulunamadi")
    return ""

def sayfadan_bolum_no(text):
    m = re.search(r'(\d+)\.\s*B[öo]l[üu]m\s*\(Son B[öo]l[üu]m\)', text, re.I)
    if m:
        return int(m.group(1))
    m = re.search(r'<title>[^<]*?(\d+)\.\s*B[öo]l[üu]m', text, re.I)
    if m:
        return int(m.group(1))
    m = re.search(r'(\d+)\.\s*B[öo]l[üu]m\s*-\s*Sezon Finali', text, re.I)
    if m:
        return int(m.group(1))
    return None

def _sayfada_video_var_mi(html_text):
    low = html_text.replace("\\/", "/").lower()
    return (
        "kanaldvod.duhnet.tv" in low
        or "embedurl" in low
        or ".m3u8" in low
        or "bolum_" in low
    )

def get_episodes(slug):
    found = {}  # num -> url

    # 1. ILK BOLUM (once /bolumler/, olmazsa kok URL)
    ilk_adaylar = [
        f"{BASE}/{slug}/bolumler/{slug}-ilk-bolum",
        f"{BASE}/{slug}-ilk-bolum",
        f"{BASE}/{slug}-1-bolum",
    ]
    for ilk_url in ilk_adaylar:
        try:
            r = requests.get(ilk_url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
            if r.status_code == 200 and _sayfada_video_var_mi(r.text):
                found[1] = ilk_url
                print(f"    Ilk bolum bulundu: {ilk_url}")
                break
        except Exception as e:
            print(f"    Ilk bolum hatasi ({ilk_url}): {e}")

    # 2. SON BOLUM
    son_adaylar = [
        f"{BASE}/{slug}/bolumler/{slug}-son-bolum",
        f"{BASE}/{slug}-son-bolum",
    ]
    for son_url in son_adaylar:
        try:
            r = requests.get(son_url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
            if r.status_code == 200:
                text = html.unescape(r.text)
                no = sayfadan_bolum_no(text)
                if no and no > 1:
                    found[no] = son_url
                    print(f"    Son bolum bulundu: {no}. Bolum -> {son_url}")
                    break
        except Exception as e:
            print(f"    Son bolum hatasi: {e}")

    # 3. LISTE - SEZON SEZON (hem /bolumler/ hem kok URL kalibi)
    urls = [f"{BASE}/{slug}", f"{BASE}/{slug}/bolumler"]
    for sezon in range(1, 6):
        urls.append(f"{BASE}/{slug}/bolumler?activeSeasonNumber={sezon}&seasonCount=5")
        urls.append(f"{BASE}/{slug}/bolumler?activeSeasonNumber={sezon}")
    for p in range(2, 6):
        urls.append(f"{BASE}/{slug}/bolumler?page={p}")

    pat = re.compile(
        rf'(?:https?://www\.kanald\.com\.tr)?/(?:{re.escape(slug)}/bolumler/)?{re.escape(slug)}-(?:(\d+)-bolum([a-z0-9\-]*)|(ilk)-bolum|son-bolum)',
        re.I,
    )
    for url in urls:
        try:
            r = requests.get(url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
            if r.status_code != 200:
                continue
            text = html.unescape(r.text)
            for m in pat.finditer(text):
                full_match = m.group(0)
                num, sonek, ilk = m.group(1), m.group(2) or "", m.group(3)
                prefix = f"{BASE}/{slug}/bolumler/" if "/bolumler/" in full_match else f"{BASE}/"
                if ilk:
                    found.setdefault(1, f"{prefix}{slug}-ilk-bolum")
                elif num:
                    n = int(num)
                    if 1 <= n <= 500:
                        low = sonek.lower()
                        if any(k in low for k in ("fragman", "sahne", "ozet", "foto")):
                            continue
                        tam = f"{prefix}{slug}-{n}-bolum{sonek}"
                        if n not in found or (found[n].endswith(f"-{n}-bolum") and sonek):
                            found[n] = tam
            time.sleep(BEKLEME)
        except Exception as e:
            print(f"    Liste hatasi {url}: {e}")

    # 4. DIREKT YOKLAMA (hem /bolumler/ hem kok URL)
    bos = 0
    for n in range(2, 101):
        if n in found:
            bos = 0
            continue
        adaylar = [
            f"{BASE}/{slug}/bolumler/{slug}-{n}-bolum",
            f"{BASE}/{slug}-{n}-bolum",
        ]
        bulundu = False
        for test_url in adaylar:
            try:
                r = requests.get(test_url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
                txt = html.unescape(r.text)
                if r.status_code == 200 and _sayfada_video_var_mi(txt):
                    found[n] = test_url
                    print(f"    Direkt bulundu: {test_url}")
                    bos = 0
                    bulundu = True
                    break
            except Exception:
                pass
        if not bulundu:
            bos += 1
        if bos >= 5:
            break
        time.sleep(BEKLEME)

    if found:
        eps = sorted(found.items())
        print(f"    {len(eps)} gercek bolum: {eps[0][0]} ... {eps[-1][0]}")
        tum = set(range(eps[0][0], eps[-1][0] + 1))
        eksik = sorted(tum - set(found.keys()))
        if eksik:
            print(f"    EKSIK NUMARALAR: {eksik}")
        return [u for _, u in eps]
    print("    Gercek bolum bulunamadi")
    return []

def get_real_m3u8(bolum_url):
    try:
        r = requests.get(bolum_url, headers={"User-Agent": UA, "Referer": f"{BASE}/"}, timeout=15)
        if r.status_code != 200:
            return None
        text = html.unescape(r.text).replace("\\/", "/")
        if "fragman" in bolum_url.lower():
            return None

        m = re.search(r'https?://kanaldvod\.duhnet\.tv/[^\s"\'<>]+\.m3u8', text)
        if m:
            return m.group(0)

        m2 = re.search(r'<link[^>]+itemprop=["\']embedURL["\'][^>]+href=["\']([^"\']+)["\']', text, re.I)
        if m2:
            embed = m2.group(1)
            if embed.startswith("//"):
                embed = "https:" + embed
            r2 = requests.get(embed, headers={"User-Agent": UA, "Referer": BASE}, timeout=15)
            text2 = html.unescape(r2.text).replace("\\/", "/")
            m3 = re.search(r'https?://[^\s"\'<>]+\.m3u8', text2)
            if m3:
                return m3.group(0)

        m4 = re.search(r'https?://[^\s"\'<>]+\.m3u8', text)
        if m4 and "fragman" not in m4.group(0).lower():
            return m4.group(0)
        return None
    except Exception as e:
        print(f"      Video hatasi: {e}")
        return None

def main():
    print("KANAL D - LOGOLU - HEPSI ILK BOLUMDEN BASLAR")
    diziler_data = {}
    for idx, (isim, slug) in enumerate(DIZILER, 1):
        isim_u = html.unescape(isim).strip().upper()
        print(f"\n[{idx}/{len(DIZILER)}] {isim_u} - {slug}")
        logo = get_logo(slug)
        ep_urls = get_episodes(slug)
        if not ep_urls:
            continue
        bolum_list = []
        for ep_url in ep_urls:
            m = re.search(r'-(\d+)-bolum', ep_url)
            if m:
                ep_num = m.group(1)
            elif "-ilk-bolum" in ep_url:
                ep_num = "1"
            elif "-son-bolum" in ep_url:
                ep_num = "?"
                try:
                    rr = requests.get(ep_url, headers={"User-Agent": UA}, timeout=15)
                    nn = sayfadan_bolum_no(html.unescape(rr.text))
                    if nn:
                        ep_num = str(nn)
                except Exception:
                    pass
            else:
                ep_num = "?"
            video = get_real_m3u8(ep_url)
            if video:
                bolum_list.append({
                    "ad": f"{ep_num}. Bolum",
                    "link": video,
                    "num": int(ep_num) if ep_num.isdigit() else 999,
                })
                print(f"    Bolum {ep_num} OK")
            else:
                print(f"    Bolum {ep_num} video yok -> {ep_url}")
            time.sleep(BEKLEME)
        bolum_list = sorted(bolum_list, key=lambda x: x["num"])
        if bolum_list:
            diziler_data[slug] = {"isim": isim_u, "logo": logo, "bolumler": bolum_list}

    lines = ["#EXTM3U"]
    for slug, dizi in diziler_data.items():
        grup = dizi["isim"]
        logo = dizi.get("logo", "")
        for b in dizi["bolumler"]:
            lines.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{grup}",{grup} - {b["ad"]}')
            lines.append(b["link"])

    with open(HEDEF, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    toplam = sum(len(v["bolumler"]) for v in diziler_data.values())
    print(f"\n✅ {HEDEF} olusturuldu! {len(diziler_data)}/{len(DIZILER)} dizi, toplam {toplam} bolum")

if __name__ == "__main__":
    main()
