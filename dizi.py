# -*- coding: utf-8 -*-
# MIRTI68 - YERLİ DİZİLER: Her diziye ayrı grup, tüm bulunan bölümler
# Kaynak: YerliDiziler WordPress REST API
# Çalıştırma: python dizi.py

import re
import sys
import time
import html
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE = "https://yerlidiziler.com.tr"
API = BASE + "/wp-json/wp/v2"
OUTPUT = "YerliDiziler.m3u"
PER_PAGE = 100
MAX_PAGES = 500
TIMEOUT = 30
DELAY = 0.15
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36 MIRTI68")

session = requests.Session()
session.headers.update({"User-Agent": UA, "Accept": "application/json,text/html,*/*"})

GENERIC_CATEGORIES = {
    "dizi", "diziler", "yerli dizi", "yerli diziler", "yerli", "yabanci",
    "yabancı", "film", "filmler", "uncategorized", "genel", "anasayfa"
}
MEDIA_RE = re.compile(r"\.(?:m3u8|mp4)(?:$|[?#])", re.I)


def request(url, json_data=False):
    r = session.get(url, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json() if json_data else r.text


def clean(value):
    value = html.unescape(str(value or ""))
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def slug_key(value):
    value = clean(value).casefold()
    value = value.replace("ı", "i").replace("ş", "s").replace("ğ", "g")
    value = value.replace("ü", "u").replace("ö", "o").replace("ç", "c")
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def get_categories():
    """CS3 eklentisinin kullandığı WordPress kategori uç noktasını okur."""
    result = {}
    for page in range(1, MAX_PAGES + 1):
        url = f"{API}/categories?per_page={PER_PAGE}&page={page}&_fields=id,count,link,name,slug"
        try:
            rows = request(url, json_data=True)
        except requests.HTTPError as exc:
            if exc.response is not None and exc.response.status_code == 400:
                break
            print("[UYARI] Kategori sayfası okunamadı:", exc)
            break
        except Exception as exc:
            print("[UYARI] Kategori API hatası:", exc)
            break
        if not rows:
            break
        for row in rows:
            name = clean(row.get("name"))
            if name:
                result[int(row["id"])] = name
    return result


def get_all_posts():
    """Tüm yazıları sayfa sayfa alır; WordPress'in toplam sayfa sınırını takip eder."""
    for page in range(1, MAX_PAGES + 1):
        url = (f"{API}/posts?per_page={PER_PAGE}&page={page}"
               "&_fields=id,link,title,categories,date")
        try:
            rows = request(url, json_data=True)
        except requests.HTTPError as exc:
            if exc.response is not None and exc.response.status_code == 400:
                break
            print("[UYARI] Yazı sayfası okunamadı:", exc)
            break
        except Exception as exc:
            print("[UYARI] Yazı API hatası:", exc)
            break
        if not rows:
            break
        for row in rows:
            yield row
        time.sleep(DELAY)


def series_for(post, category_names):
    """Yazının kategori adlarından dizi adını seçer; genel kategorileri eler."""
    names = []
    for cat_id in post.get("categories", []):
        name = category_names.get(int(cat_id), "")
        if name and slug_key(name) not in GENERIC_CATEGORIES:
            names.append(name)
    if names:
        # En belirgin kategori adı; aynı yazı birden fazla kategoriye bağlıysa ilkini kullan.
        return names[0]
    return "YERLİ DİZİLER"


def extract_media_from_text(text, base_url):
    """Metin/JS içindeki açık medya URL'lerini bulur."""
    found = []
    text = html.unescape(text or "").replace("\\/", "/")
    for raw in re.findall(r'''https?://[^\s"'<>\\]+''', text, re.I):
        raw = raw.rstrip(")],;}")
        if MEDIA_RE.search(raw):
            found.append(raw)
    for raw in re.findall(r'''(?:file|src|hlsManifestUrl|ondemandHls)\s*[:=]\s*["']([^"']+)["']''', text, re.I):
        raw = urljoin(base_url, html.unescape(raw.replace("\\/", "/")))
        if MEDIA_RE.search(raw):
            found.append(raw)
    return found


def page_streams(page_url):
    """Medya URL'siyle birlikte oynatıcıda kullanılacak gerçek referer sayfasını döndürür."""
    try:
        page_html = request(page_url)
    except Exception as exc:
        print("[ATLANDI] Sayfa açılamadı:", page_url, exc)
        return []

    soup = BeautifulSoup(page_html, "html.parser")
    found = []

    def add(media_url, referer):
        media_url = html.unescape(media_url.strip())
        if MEDIA_RE.search(media_url):
            found.append((media_url, referer))

    for tag in soup.find_all(["video", "source"]):
        src = tag.get("src") or tag.get("data-src")
        if src:
            add(urljoin(page_url, src), page_url)

    for media in extract_media_from_text(page_html, page_url):
        add(media, page_url)

    # Iframe içinden çıkan yayınlarda referer olarak iframe/embed adresini kullan.
    for frame in soup.find_all("iframe"):
        src = frame.get("src") or frame.get("data-src")
        if not src:
            continue
        embed_url = urljoin(page_url, html.unescape(src.strip()))
        try:
            embed_html = request(embed_url)
            for media in extract_media_from_text(embed_html, embed_url):
                add(media, embed_url)
            embed_soup = BeautifulSoup(embed_html, "html.parser")
            for tag in embed_soup.find_all(["video", "source"]):
                media = tag.get("src") or tag.get("data-src")
                if media:
                    add(urljoin(embed_url, html.unescape(media.strip())), embed_url)
        except Exception:
            continue

    # Aynı medya + referer ikilisini bir kez tut.
    return list(dict.fromkeys(found))


def episode_name(post):
    title = clean((post.get("title") or {}).get("rendered", ""))
    return title or "İsimsiz Bölüm"


def main():
    print("=" * 48)
    print("MIRTI68 - YERLİ DİZİLER / DİZİ BAZLI M3U")
    print("=" * 48)

    categories = get_categories()
    print("[BİLGİ] Kategori sayısı:", len(categories))

    posts_by_id = {}
    for post in get_all_posts():
        if post.get("id") and post.get("link"):
            posts_by_id[int(post["id"])] = post

    print("[BİLGİ] Bulunan yazı/bölüm sayısı:", len(posts_by_id))

    groups = {}
    seen_pages = set()
    for post in posts_by_id.values():
        page = post.get("link", "")
        if not page or page in seen_pages:
            continue
        seen_pages.add(page)
        series = series_for(post, categories)
        title = episode_name(post)
        streams = page_streams(page)
        if streams:
            group_key = series.strip()
            groups.setdefault(group_key, [])
            for index, (stream, referer) in enumerate(streams, 1):
                name = title if len(streams) == 1 else f"{title} - Kaynak {index}"
                groups[group_key].append((name, stream, referer))
        print(f"[TARAMA] {series} | {title} | {len(streams)} doğrudan yayın")
        time.sleep(DELAY)

    total = 0
    with open(OUTPUT, "w", encoding="utf-8", newline="\n") as file:
        file.write("#EXTM3U\n")
        for series in sorted(groups, key=str.casefold):
            # Aynı dizi grubunda aynı bölüm/yayın tekrar etmesin.
            unique = []
            seen = set()
            for name, url, referer in groups[series]:
                key = (slug_key(name), url, referer)
                if key not in seen:
                    seen.add(key)
                    unique.append((name, url, referer))
            group_title = f"🟪◆ {series.upper()} 📺⭕"
            for name, url, referer in unique:
                safe_name = name.replace("\r", " ").replace("\n", " ").replace(",", " -")
                safe_referer = referer.replace("\r", "").replace("\n", "")
                file.write(f'#EXTINF:-1 tvg-name="{safe_name}" group-title="{group_title}",{safe_name}\n')
                # Televizo/VLC uyumlu kanal bazlı HTTP başlıkları.
                file.write(f"#EXTVLCOPT:http-user-agent={UA}\n")
                file.write(f"#EXTVLCOPT:http-referrer={safe_referer}\n")
                file.write(url + "\n")
                total += 1

    print("\n[OK] M3U oluşturuldu:", OUTPUT)
    print("[SONUÇ] Dizi grubu:", len(groups), "| Doğrudan medya kaydı:", total)
    if not total:
        print("[UYARI] Doğrudan M3U8/MP4 bulunamadı. Harici oynatıcı/şifreli token çözücü gerekebilir.")
    print("[NOT] Bu çıktı, sitede API ile listelenen yazılardan ve sayfalarda doğrudan bulunabilen medya adreslerinden oluşur.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[İPTAL] İşlem durduruldu.")
        sys.exit(130)
