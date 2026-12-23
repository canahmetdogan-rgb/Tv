#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import re
from urllib.parse import unquote, urljoin
import requests

BASE = "https://www.startv.com.tr"
HEDEF = "68.m3u"
CIKTI = "dizistar.m3u"

# Ortam değişkenleri:
# SON_N_BOLUM=2        -> Her dizide yalnızca son N bölümü tarar (CI hızlandırma)
# KULLAN_PLAYWRIGHT=1  -> requests bulamazsa Playwright ile Play tıklayıp mncdn m3u8 yakalar
# DEBUG_NET=1          -> Playwright yakaladığı ağ isteklerini/yanıtlarını yazdırır
# STARTV_PLAYER_API    -> İsteğe bağlı JSON/embed endpoint şablonu (örn. "...?url={url}")
SON_N_BOLUM = int(os.environ.get("SON_N_BOLUM", "0") or "0")
KULLAN_PLAYWRIGHT = os.environ.get("KULLAN_PLAYWRIGHT", "1").strip() == "1"
DEBUG_NET = os.environ.get("DEBUG_NET", "0").strip() == "1"
PLAYER_API_TEMPLATE = os.environ.get("STARTV_PLAYER_API", "").strip()

DIZILER = [
    ("TUZLU KAHVE", "tuzlu-kahve"),
    ("SEVDIGIM SENSIN", "sevdigim-sensin"),
]

S = requests.Session()
S.headers.update({
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "tr-TR,tr;q=0.9",
    "Referer": BASE + "/",
})


def cek(url: str) -> str:
    try:
        r = S.get(url, timeout=25, allow_redirects=True)
        return r.text if r.status_code == 200 else ""
    except Exception:
        return ""


def bolumleri_bul(slug: str) -> list[tuple[int, str]]:
    adaylar = [
        f"{BASE}/dizi/{slug}/bolumler",
        f"{BASE}/dizi/{slug}/tum-bolumler",
        f"{BASE}/dizi/{slug}",
    ]
    linkler: dict[int, str] = {}

    for sayfa in adaylar:
        html = cek(sayfa)
        if not html:
            continue
        text = unquote(html.replace("\\/", "/").replace("\\u002F", "/"))
        for h in re.findall(r'href=["\']([^"\']*bolum[^"\']*)["\']', text, re.I):
            low = h.lower()
            if any(k in low for k in ("fragman", "ozet", "galeri")):
                continue
            m = re.search(r"(\d+)[-_]bolum|bolum[-_](\d+)", low)
            if m:
                no = int(m.group(1) or m.group(2))
                linkler[no] = urljoin(BASE, h)
        if linkler:
            break

    sirali = sorted(linkler.items())
    if SON_N_BOLUM > 0 and len(sirali) > SON_N_BOLUM:
        sirali = sirali[-SON_N_BOLUM:]
    return sirali


def m3u8_sec(adaylar: list[str]) -> str:
    temiz = [u.rstrip(".,);") for u in adaylar if u]
    if not temiz:
        return ""
    temiz.sort(key=lambda u: ("st=" not in u, "e=" not in u, "playlist.m3u8" not in u.lower()))
    return temiz[0]


def m3u8_requests_bul(html: str, sayfa_url: str) -> str:
    kaynaklar = [html]

    for emb in re.findall(r'<iframe[^>]+src=["\']([^"\']+)["\']', html, re.I)[:2]:
        ek = cek(urljoin(sayfa_url, emb))
        if ek:
            kaynaklar.append(ek)

    if PLAYER_API_TEMPLATE:
        ek = cek(PLAYER_API_TEMPLATE.format(url=sayfa_url))
        if ek:
            kaynaklar.append(ek)

    for ham in kaynaklar:
        text = unquote(ham.replace("\\/", "/").replace("\\u002F", "/"))
        mncdn = re.findall(
            r'https?://[^\s"\'<>\\]*mncdn\.com/[^\s"\'<>\\]*playlist\.m3u8(?:\?[^\s"\'<>\\]+)?',
            text,
            re.I,
        )
        if mncdn:
            return m3u8_sec(mncdn)
        genel = re.findall(r'https?://[^\s"\'<>\\]+\.m3u8(?:\?[^\s"\'<>\\]*)?', text, re.I)
        if genel:
            return m3u8_sec(genel)
    return ""


def m3u8_playwright_bul(url: str) -> str:
    if not KULLAN_PLAYWRIGHT:
        return ""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        print(f"    Playwright yüklü değil: {e}")
        return ""

    yakalanan: list[str] = []
    reklam_desen = ("vast", "doubleclick", "googlesyndication", "adserver", "pubads")

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
                ),
                locale="tr-TR",
            )
            page = context.new_page()

            def on_request(req):
                u = req.url
                low = u.lower()
                if any(k in low for k in reklam_desen):
                    return
                if DEBUG_NET and any(k in low for k in ("m3u8", "mncdn", "player", "video", "stream", "api")):
                    print(f"      [REQ] {req.method} {u}")
                if ".m3u8" in low and ("mncdn.com" in low or "startv" in low):
                    yakalanan.append(u)

            def on_response(res):
                u = res.url
                low = u.lower()
                if DEBUG_NET and any(k in low for k in ("m3u8", "mncdn", "player", "video", "stream", "api")):
                    print(f"      [RES] {res.status} {u}")
                if ".m3u8" in low and ("mncdn.com" in low or "startv" in low):
                    yakalanan.append(u)

            page.on("request", on_request)
            page.on("response", on_response)
            page.goto(url, wait_until="domcontentloaded", timeout=35000)

            # Çerez/reklam kapatma denemesi
            for sel in [
                "button:has-text('Kabul')",
                "button:has-text('Tamam')",
                "button[aria-label*='close' i]",
                ".cookie-accept",
            ]:
                try:
                    loc = page.locator(sel).first
                    if loc.is_visible(timeout=800):
                        loc.click(force=True)
                        break
                except Exception:
                    pass

            # Ana sayfa ve iframe'lerde olası Play butonlarına tıkla
            hedefler = [page] + list(page.frames)
            for frame in hedefler:
                for sel in [
                    "button[aria-label*='play' i]",
                    "button[title*='oynat' i]",
                    ".vjs-big-play-button",
                    ".jw-icon-playback",
                    "video",
                ]:
                    try:
                        loc = frame.locator(sel).first
                        if loc.is_visible(timeout=1500):
                            loc.click(force=True)
                            break
                    except Exception:
                        pass

            # Pre-roll/reklam sonrası manifest isteğinin düşmesi için bekle
            for _ in range(8):
                if any("playlist.m3u8" in u.lower() and "st=" in u.lower() for u in yakalanan):
                    break
                page.wait_for_timeout(2500)

            browser.close()
    except Exception as e:
        print(f"    Playwright HATA ({url}): {e}")
        return ""

    return m3u8_sec(yakalanan)


def logo_bul(html: str) -> str:
    m = re.search(
        r'<meta[^>]+(?:property|name)=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']'
        r'|<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']og:image["\']',
        html,
        re.I,
    )
    return (m.group(1) or m.group(2)) if m else ""


def onceki_kayitlari_oku(dosya: str) -> dict[str, tuple[str, str]]:
    if not os.path.exists(dosya):
        return {}
    satirlar = open(dosya, encoding="utf-8", errors="ignore").read().splitlines()
    kayitlar = {}
    for i in range(len(satirlar) - 1):
        if satirlar[i].startswith("#EXTINF") and satirlar[i + 1].startswith("http"):
            m = re.search(r",(.+)$", satirlar[i])
            anahtar = m.group(1).strip() if m else satirlar[i]
            kayitlar[anahtar] = (satirlar[i], satirlar[i + 1].strip())
    return kayitlar


def eski_grubu_sil(metin: str, gruplar: set[str]) -> str:
    satirlar = metin.splitlines()
    out, i = [], 0
    while i < len(satirlar):
        s = satirlar[i]
        if s.startswith("#EXTINF") and any(g in s for g in gruplar):
            i += 1
            while i < len(satirlar) and not satirlar[i].startswith("#EXTINF"):
                i += 1
            continue
        out.append(s)
        i += 1
    while out and not out[-1].strip():
        out.pop()
    if not out or not out[0].startswith("#EXTM3U"):
        out.insert(0, "#EXTM3U")
    return "\n".join(out) + "\n"


def main() -> None:
    onceki = onceki_kayitlari_oku(CIKTI)
    kayitlar: list[str] = []
    gruplar: set[str] = set()

    for ad, slug in DIZILER:
        grup = f"🔳◆ DİZİ | {ad} ⭕"
        gruplar.add(grup)
        bolumler = bolumleri_bul(slug)
        print(f"\n{ad} ({slug}): {len(bolumler)} bölüm bulundu")

        for no, url in bolumler:
            baslik = f"{ad} - {no}. Bolum"
            html = cek(url)
            stream = m3u8_requests_bul(html, url) if html else ""
            if not stream:
                stream = m3u8_playwright_bul(url)

            if stream:
                logo = logo_bul(html)
                kayitlar.append(
                    f'#EXTINF:-1 tvg-id="{slug}.star" tvg-name="{ad}" '
                    f'tvg-logo="{logo}" group-title="{grup}",{baslik}\n{stream}'
                )
                print(f"    + {baslik}")
            elif baslik in onceki:
                old_ext, old_url = onceki[baslik]
                kayitlar.append(f"{old_ext}\n{old_url}")
                print(f"    ~ {baslik} (eski kayıt korundu)")
            else:
                print(f"    - {baslik} (m3u8 yok)")

    if not kayitlar:
        print("Hiç m3u8 bulunamadı, dosya güncellenmedi.")
        return

    with open(CIKTI, "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n" + "\n".join(kayitlar) + "\n")

    eski = open(HEDEF, encoding="utf-8", errors="ignore").read() if os.path.exists(HEDEF) else "#EXTM3U\n"
    temiz = eski_grubu_sil(eski, gruplar)
    with open(HEDEF, "w", encoding="utf-8") as f:
        f.write(temiz + "\n".join(kayitlar) + "\n")

    print(f"\nTamam: {len(kayitlar)} bölüm yazıldı.")


if __name__ == "__main__":
    main()
