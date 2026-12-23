#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, re
from urllib.parse import unquote, urljoin
import requests

BASE = "https://www.startv.com.tr"
HEDEF = "68.m3u"
CIKTI = "dizistar.m3u"
SON_N_BOLUM = int(os.environ.get("SON_N_BOLUM", "0") or "0")
DEBUG_NET = os.environ.get("DEBUG_NET", "0").strip() == "1"

DIZILER = [
    ("TUZLU KAHVE", "tuzlu-kahve"),
    ("SEVDIGIM SENSIN", "sevdigim-sensin"),
]

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
S = requests.Session()
S.headers.update({"User-Agent": UA, "Accept-Language": "tr-TR,tr;q=0.9",
                  "Referer": BASE + "/"})

def cek(url):
    try:
        r = S.get(url, timeout=25)
        return r.text if r.status_code == 200 else ""
    except Exception:
        return ""

def bolumleri_bul(slug):
    linkler = {}
    for sayfa in (f"{BASE}/dizi/{slug}/bolumler",
                  f"{BASE}/dizi/{slug}/tum-bolumler",
                  f"{BASE}/dizi/{slug}"):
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
                linkler[int(m.group(1) or m.group(2))] = urljoin(BASE, h)
        if linkler:
            break
    sirali = sorted(linkler.items())
    return sirali[-SON_N_BOLUM:] if SON_N_BOLUM > 0 else sirali

def m3u8_sec(adaylar):
    temiz = [u.rstrip(".,);") for u in adaylar if u]
    if not temiz:
        return ""
    temiz.sort(key=lambda u: ("st=" not in u, "e=" not in u,
                              "playlist.m3u8" not in u.lower()))
    return temiz[0]

def m3u8_requests_bul(html, sayfa_url):
    kaynaklar = [html]
    for emb in re.findall(r'<iframe[^>]+src=["\']([^"\']+)["\']', html, re.I)[:2]:
        ek = cek(urljoin(sayfa_url, emb))
        if ek:
            kaynaklar.append(ek)
    for ham in kaynaklar:
        text = unquote(ham.replace("\\/", "/").replace("\\u002F", "/"))
        mncdn = re.findall(r'https?://[^\s"\'<>\\]*mncdn\.com/[^\s"\'<>\\]*'
                           r'playlist\.m3u8(?:\?[^\s"\'<>\\]+)?', text, re.I)
        if mncdn:
            return m3u8_sec(mncdn)
        genel = re.findall(r'https?://[^\s"\'<>\\]+\.m3u8(?:\?[^\s"\'<>\\]*)?',
                           text, re.I)
        if genel:
            return m3u8_sec(genel)
    return ""

class Tarayici:
    """Chromium bir kere acilir, tum bolumlerde kullanilir."""
    def __init__(self):
        self.pw = self.browser = self.context = None
        try:
            from playwright.sync_api import sync_playwright
            self.pw = sync_playwright().start()
            self.browser = self.pw.chromium.launch(headless=True)
            self.context = self.browser.new_context(user_agent=UA, locale="tr-TR")
            print("Playwright hazir")
        except Exception as e:
            print(f"Playwright yok, sadece requests: {e}")

    def kapat(self):
        for x in (self.browser, self.pw):
            try:
                x.close() if x is self.browser else x.stop()
            except Exception:
                pass

    def m3u8_bul(self, url):
        if not self.context:
            return ""
        yakalanan = []
        reklam = ("vast", "doubleclick", "googlesyndication", "adserver", "pubads")
        page = self.context.new_page()
        def yakala(u):
            low = u.lower()
            if any(k in low for k in reklam):
                return
            if DEBUG_NET and any(k in low for k in ("m3u8", "mncdn", "player", "api")):
                print(f"      [NET] {u}")
            if ".m3u8" in low and ("mncdn.com" in low or "startv" in low):
                yakalanan.append(u)
        page.on("request", lambda r: yakala(r.url))
        page.on("response", lambda r: yakala(r.url))
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=35000)
            for sel in ("button:has-text('Kabul')", "button:has-text('Tamam')",
                        ".cookie-accept"):
                try:
                    loc = page.locator(sel).first
                    if loc.is_visible(timeout=800):
                        loc.click(force=True); break
                except Exception:
                    pass
            for frame in [page] + list(page.frames):
                for sel in ("button[aria-label*='play' i]",
                            "button[title*='oynat' i]",
                            ".vjs-big-play-button", ".jw-icon-playback", "video"):
                    try:
                        loc = frame.locator(sel).first
                        if loc.is_visible(timeout=1200):
                            loc.click(force=True); break
                    except Exception:
                        pass
            for _ in range(8):
                if any("playlist.m3u8" in u.lower() and "st=" in u.lower()
                       for u in yakalanan):
                    break
                page.wait_for_timeout(2500)
        except Exception as e:
            print(f"    Playwright HATA ({url}): {e}")
        finally:
            page.close()
        return m3u8_sec(yakalanan)

def logo_bul(html):
    m = re.search(r'property=["\']og:image["\'][^>]+content=["\']([^"\']+)'
                  r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
                  html, re.I)
    return (m.group(1) or m.group(2)) if m else ""

def onceki_kayitlar(dosya):
    if not os.path.exists(dosya):
        return {}
    s = open(dosya, encoding="utf-8", errors="ignore").read().splitlines()
    kayit = {}
    for i in range(len(s) - 1):
        if s[i].startswith("#EXTINF") and s[i + 1].startswith("http"):
            m = re.search(r",(.+)$", s[i])
            kayit[m.group(1).strip() if m else s[i]] = (s[i], s[i + 1].strip())
    return kayit

def eski_grubu_sil(metin, gruplar):
    satirlar, out, i = metin.splitlines(), [], 0
    while i < len(satirlar):
        s = satirlar[i]
        if s.startswith("#EXTINF") and any(g in s for g in gruplar):
            i += 1
            while i < len(satirlar) and not satirlar[i].startswith("#EXTINF"):
                i += 1
            continue
        out.append(s); i += 1
    while out and not out[-1].strip():
        out.pop()
    if not out or not out[0].startswith("#EXTM3U"):
        out.insert(0, "#EXTM3U")
    return "\n".join(out) + "\n"

def main():
    onceki = onceki_kayitlar(CIKTI)
    kayitlar, gruplar = [], set()
    tarayici = Tarayici()
    try:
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
                    stream = tarayici.m3u8_bul(url)
                if stream:
                    kayitlar.append(
                        f'#EXTINF:-1 tvg-id="{slug}.star" tvg-name="{ad}" '
                        f'tvg-logo="{logo_bul(html)}" group-title="{grup}",{baslik}\n{stream}')
                    print(f"    + {baslik}")
                elif baslik in onceki:
                    e, u = onceki[baslik]
                    kayitlar.append(f"{e}\n{u}")
                    print(f"    ~ {baslik} (eski kayıt korundu)")
                else:
                    print(f"    - {baslik} (m3u8 yok)")
    finally:
        tarayici.kapat()

    if not kayitlar:
        print("Hiç m3u8 bulunamadı, dosya güncellenmedi.")
        return
    open(CIKTI, "w", encoding="utf-8").write("#EXTM3U\n" + "\n".join(kayitlar) + "\n")
    eski = open(HEDEF, encoding="utf-8", errors="ignore").read() \
        if os.path.exists(HEDEF) else "#EXTM3U\n"
    open(HEDEF, "w", encoding="utf-8").write(
        eski_grubu_sil(eski, gruplar) + "\n".join(kayitlar) + "\n")
    print(f"\nTamam: {len(kayitlar)} bölüm yazıldı.")

if __name__ == "__main__":
    main()
