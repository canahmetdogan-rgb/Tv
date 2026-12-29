import json
import os
import re
import subprocess
import tempfile
import time
import unicodedata
from pathlib import Path

HEDEF_DOSYA = "mirti68test.m3u"   # çalışınca "mirti68.m3u" yap
YENILEME_PAYI = 5 * 3600

GRUPLAR = {
    "DIZI": "🎭◆ DİZİ - 7/24 ⭕▶",
    "HABER": "🚞️◆ HABER 📰",
    "RADYO": "🪷◆ RADYO 📻",
}

# isim | youtube linki | grup
HAM_LISTE = """
YEDİ NUMARA | https://www.youtube.com/watch?v=rS5dHYQsSxs | DIZI
EMRET KOMUTANIM | https://www.youtube.com/watch?v=kkRwFqPPCHU | DIZI
SEKSENLER | https://www.youtube.com/watch?v=lf-YARLECuM | DIZI
GÖNÜL DAĞI | https://www.youtube.com/watch?v=ejlY4MbIaL4 | DIZI
AVRUPA YAKASI | https://www.youtube.com/watch?v=NGsjOrzwjZk | DIZI
KURTLAR VADİSİ | https://www.youtube.com/watch?v=pyCY_0CGtQY | DIZI
KURTLAR VADİSİ 2 | https://www.youtube.com/watch?v=UFL5hjoJ4so | DIZI
EŞKIYA DÜNYAYA HÜKÜMDAR OLMAZ | https://www.youtube.com/watch?v=zn6wKvLVh3g | DIZI
MUCİZE DOKTOR | https://www.youtube.com/watch?v=9gzmoHzE4_Y | DIZI
HAYAT BİLGİSİ | https://www.youtube.com/watch?v=fSFV0OHvl3A | DIZI
SAKARYA FIRAT | https://www.youtube.com/watch?v=LrXSGDCnmnQ | DIZI
İKİNCİ BAHAR | https://www.youtube.com/watch?v=U2t9-Zuv-ZU | DIZI
DOKTORLAR | https://www.youtube.com/watch?v=VMlQu4th0Pw | DIZI
TRT NOSTALJİ | https://www.youtube.com/@NostaljiTRT | DIZI
ÇOKLU HABER | https://www.youtube.com/watch?v=QXbvmSYFgxg | HABER
RADYO | https://www.youtube.com/@gecesozlerimuzik/live | RADYO
RADYO 2 | https://www.youtube.com/@evrekasound/live | RADYO
JAZ | https://www.youtube.com/@SunlitCottageJazz/streams | RADYO
RADYO 7 | https://www.youtube.com/@radyoyedi/streams | RADYO
İLAHİ | https://www.youtube.com/@hazanproduksiyon/streams | RADYO
RADYO SAZPHORIA | https://www.youtube.com/@Sazphoria/streams | RADYO
"""

def norm(s):
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))

def slug(s):
    s = norm(s).replace("ı", "i")
    return re.sub(r"[^a-z0-9]+", "", s)

def isim_duzelt(name):
    return re.sub(r"\s*⭕▶\s*$", "", name.strip()).upper() + " ⭕▶"

def grup_anahtar(g):
    return re.sub(r"[^a-z0-9]", "", norm(g))

def kanallari_oku():
    liste = []
    for satir in HAM_LISTE.strip().splitlines():
        p = [x.strip() for x in satir.split("|")]
        if len(p) != 3:
            continue
        liste.append(dict(name=p[0], url=p[1], grup=GRUPLAR.get(p[2], p[2]),
                          tvg_id="youtube." + slug(p[0])))
    return liste

def yt_dlp(cookie, args, url):
    komut = ["yt-dlp", "--no-warnings", "--skip-download",
             "--extractor-args", "youtube:player_client=web_embedded,tv_embedded,android"]
    if cookie and Path(cookie).exists() and Path(cookie).stat().st_size > 0:
        komut += ["--cookies", str(cookie)]
    try:
        p = subprocess.run(komut + args + [url], capture_output=True, text=True, timeout=100)
    except subprocess.TimeoutExpired:
        print("  HATA: timeout")
        return None
    if p.returncode != 0:
        err = p.stderr.lower()
        if "not a bot" in err:
            print("  HATA: bot kontrolü, cookie yenile")
        elif "not currently live" in err:
            print("  HATA: canlı yok")
        elif "no video formats" in err:
            print("  HATA: format yok")
        else:
            print("  HATA:", (p.stderr.strip().splitlines() or ["?"])[-1][:180])
        return None
    return p.stdout

def hls_sec(info):
    aday = [f for f in info.get("formats", [])
            if f.get("protocol") in ("m3u8", "m3u8_native")
            and f.get("vcodec") not in (None, "none")
            and f.get("acodec") not in (None, "none")
            and isinstance(f.get("url"), str)]
    return max(aday, key=lambda f: (f.get("height") or 0, f.get("tbr") or 0))["url"] if aday else None

def video_dene(cookie, url, canli_sart):
    raw = yt_dlp(cookie, ["--no-playlist", "--dump-single-json"], url)
    if not raw:
        return None
    try:
        info = json.loads(raw)
    except ValueError:
        return None
    canli = info.get("live_status") == "is_live" or info.get("is_live") is True
    if canli_sart and not canli:
        print("  Canlı değil:", info.get("live_status"), "-", info.get("title"))
        return None
    print("  Bulundu:", info.get("title"), "| canlı:", canli)
    return hls_sec(info)

def stream_bul(cookie, kanal):
    url = kanal["url"].rstrip("/")
    # 1) Direkt video linki: canlı şartı yok, verdiğin video neyse o
    if "watch?v=" in url or "youtu.be/" in url:
        return video_dene(cookie, url, canli_sart=False)
    # 2) @kanal/live
    if url.endswith("/live"):
        s = video_dene(cookie, url, canli_sart=True)
        if s:
            return s
        url = url[:-5]
    # 3) @kanal veya @kanal/streams : canlıları tara
    kok = url.replace("/streams", "")
    raw = yt_dlp(cookie, ["--flat-playlist", "--playlist-end", "15",
                          "--dump-single-json"], kok + "/streams")
    if raw:
        try:
            entries = json.loads(raw).get("entries") or []
        except ValueError:
            entries = []
        for e in entries:
            if e.get("live_status") in ("was_live", "not_live", "is_upcoming", "post_live"):
                continue
            vid = e.get("id") or ""
            if re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
                s = video_dene(cookie, "https://www.youtube.com/watch?v=" + vid, True)
                if s:
                    return s
    # 4) Son çare /live
    return video_dene(cookie, kok + "/live", canli_sart=True)

def expire(url):
    m = re.search(r"(?:/expire/|[?&]expire=)(\d{10})", url or "")
    return int(m.group(1)) if m else 0

def kanal_bul(satirlar, kanal):
    # Önce tvg-id ile, sonra isimle bul (aynı isimliler karışmasın)
    for i, s in enumerate(satirlar):
        if s.startswith("#EXTINF:") and f'tvg-id="{kanal["tvg_id"]}"' in s:
            return i
    hedef = norm(isim_duzelt(kanal["name"]))
    for i, s in enumerate(satirlar):
        if s.startswith("#EXTINF:") and norm(s.rsplit(",", 1)[-1].strip()) == hedef:
            return i
    return None

def url_satiri(satirlar, bas):
    for i in range(bas + 1, len(satirlar)):
        if satirlar[i].startswith("#EXTINF:"):
            break
        if satirlar[i] and not satirlar[i].startswith("#"):
            return i
    return None

def grup_sonu(satirlar, grup):
    anahtar, son = grup_anahtar(grup), None
    for i, s in enumerate(satirlar):
        if s.startswith("#EXTINF:"):
            m = re.search(r'group-title="([^"]*)"', s)
            if m and grup_anahtar(m.group(1)) == anahtar:
                u = url_satiri(satirlar, i)
                if u is not None:
                    son = u + 1
    return son

def main():
    yol = Path(HEDEF_DOSYA)
    if not yol.exists():
        yol.write_text("#EXTM3U\n", encoding="utf-8")
    ham = yol.read_bytes()
    nl = "\r\n" if b"\r\n" in ham else "\n"
    satirlar = ham.decode("utf-8", errors="replace").splitlines()

    with tempfile.TemporaryDirectory() as d:
        cookie = Path(d) / "cookies.txt"
        if os.environ.get("YOUTUBE_COOKIES"):
            cookie.write_text(os.environ["YOUTUBE_COOKIES"], encoding="utf-8")

        for kanal in kanallari_oku():
            print("---", isim_duzelt(kanal["name"]))
            idx = kanal_bul(satirlar, kanal)
            if idx is not None:
                u = url_satiri(satirlar, idx)
                if u is not None and expire(satirlar[u]) > time.time() + YENILEME_PAYI:
                    print("  Link taze, atlandı")
                    continue
            stream = stream_bul(cookie, kanal)
            if not stream:
                print("  Bulunamadı, eski link korundu")
                continue
            if idx is not None:
                u = url_satiri(satirlar, idx)
                if u is None:
                    satirlar.insert(idx + 1, stream)
                else:
                    satirlar[u] = stream
                print("  Yerinde güncellendi")
            else:
                yeni = [f'#EXTINF:-1 tvg-id="{kanal["tvg_id"]}" tvg-logo="" '
                        f'group-title="{kanal["grup"]}",{isim_duzelt(kanal["name"])}', stream]
                yer = grup_sonu(satirlar, kanal["grup"])
                if yer is None:
                    satirlar.extend(yeni)
                    print("  Grup yok, sona eklendi")
                else:
                    satirlar[yer:yer] = yeni
                    print("  Grubun sonuna eklendi")

    bitis = nl if ham.endswith(b"\n") else ""
    gecici = yol.with_name(yol.name + ".tmp")
    gecici.write_bytes((nl.join(satirlar) + bitis).encode("utf-8"))
    gecici.replace(yol)
    print("Bitti:", HEDEF_DOSYA)

if __name__ == "__main__":
    main()
