import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

HEDEF_DOSYA = "mirti68test.m3u"  # çalışınca "mirti68.m3u" yap
YENILEME_PAYI = 5 * 3600  # linkin 5 saatten fazla ömrü varsa çekme

# isim | kaynak | grup
KANALLAR = [
    ("YEDİ NUMARA", "rS5dHYQsSxs", "DIZI"),
    ("EMRET KOMUTANIM", "kkRwFqPPCHU", "DIZI"),
    ("SEKSENLER", "lf-YARLECuM", "DIZI"),
    ("GÖNÜL DAĞI", "ejlY4MbIaL4", "DIZI"),
    ("AVRUPA YAKASI", "NGsjOrzwjZk", "DIZI"),
    ("KURTLAR VADİSİ", "pyCY_0CGtQY", "DIZI"),
    ("KURTLAR VADİSİ 2", "UFL5hjoJ4so", "DIZI"),
    ("EŞKIYA DÜNYAYA HÜKÜMDAR OLMAZ", "zn6wKvLVh3g", "DIZI"),
    ("MUCİZE DOKTOR", "9gzmoHzE4_Y", "DIZI"),
    ("HAYAT BİLGİSİ", "fSFV0OHvl3A", "DIZI"),
    ("SAKARYA FIRAT", "LrXSGDCnmnQ", "DIZI"),
    ("İKİNCİ BAHAR", "U2t9-Zuv-ZU", "DIZI"),
    ("DOKTORLAR", "VMlQu4th0Pw", "DIZI"),
    ("TRT NOSTALJİ", "https://www.youtube.com/@NostaljiTRT", "DIZI"),
    ("ÇOKLU HABER", "QXbvmSYFgxg", "HABER"),
    ("RADYO", "https://www.youtube.com/@gecesozlerimuzik/live", "RADYO"),
    ("RADYO 2", "https://www.youtube.com/@evrekasound/live", "RADYO"),
    ("JAZ", "https://www.youtube.com/@SunlitCottageJazz/streams", "RADYO"),
    ("RADYO 7", "https://www.youtube.com/@radyoyedi/streams", "RADYO"),
    ("İLAHİ", "https://www.youtube.com/@hazanproduksiyon/streams", "RADYO"),
    ("RADYO 3", "https://www.youtube.com/@Sazphoria/streams", "RADYO"),
]

def kaynak_url(kaynak):
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", kaynak):
        return f"https://www.youtube.com/watch?v={kaynak}"
    return kaynak

def ytdlp(cookie, args, url):
    # Client zorlama yok: web_embedded/android cookie kullanmaz,
    # varsayilan web client + cookie + Deno calisir
    cmd = ["yt-dlp", "--no-warnings", "--skip-download",
           "--js-runtimes", "deno",
           "--remote-components", "ejs:github"]
    if cookie:
        cmd += ["--cookies", str(cookie)]
    try:
        p = subprocess.run(cmd + args + [url],
                           capture_output=True, text=True, timeout=100)
        if p.returncode == 0 and p.stdout.strip():
            return p.stdout
        hata = p.stderr.strip().splitlines()[-1][:200] if p.stderr.strip() else p.returncode
        print("  HATA:", hata, flush=True)
    except Exception as e:
        print("  HATA:", type(e).__name__, flush=True)
    return None

def hls_bul(info):
    adaylar = [f for f in info.get("formats", [])
               if f.get("protocol") in ("m3u8", "m3u8_native")
               and f.get("vcodec") not in (None, "none")
               and f.get("acodec") not in (None, "none")
               and f.get("url")]
    if not adaylar:
        return None
    return max(adaylar, key=lambda f: (f.get("height") or 0, f.get("tbr") or 0))["url"]

def tek_video(cookie, url):
    raw = ytdlp(cookie, ["--no-playlist", "--dump-single-json"], url)
    if not raw:
        return None, None
    try:
        info = json.loads(raw)
    except ValueError:
        return None, None
    if info.get("live_status") != "is_live" and info.get("is_live") is not True:
        print(f"  canli degil: {info.get('live_status')}", flush=True)
        return None, info.get("id")
    return hls_bul(info), info.get("id")

def canli_bul(cookie, kaynak):
    url = kaynak_url(kaynak)

    # 1) Direkt video / /live dene
    if "/watch?" in url or url.endswith("/live"):
        stream, vid = tek_video(cookie, url)
        if stream:
            return stream, vid
        if "/watch?" in url:
            return None, vid

    # 2) Kanal sayfasi / streams: canlilari tara
    base = re.sub(r"/(live|streams)/?$", "", url)
    for sayfa in (base + "/live", base + "/streams"):
        if sayfa == url:
            continue
        if sayfa.endswith("/live"):
            stream, vid = tek_video(cookie, sayfa)
            if stream:
                return stream, vid
            continue
        raw = ytdlp(cookie, ["--flat-playlist", "--playlist-end", "15",
                             "--dump-single-json"], sayfa)
        if not raw:
            continue
        try:
            entries = json.loads(raw).get("entries") or []
        except ValueError:
            continue
        print(f"  streams: {len(entries)} yayin bulundu", flush=True)
        for e in entries:
            if e.get("live_status") in ("was_live", "not_live", "is_upcoming", "post_live"):
                continue
            vid = e.get("id") or ""
            if not re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
                continue
            stream, _ = tek_video(cookie, f"https://www.youtube.com/watch?v={vid}")
            if stream:
                return stream, vid
    return None, None

def expire(url):
    m = re.search(r"(?:/expire/|[?&]expire=)(\d{10})", url or "")
    return int(m.group(1)) if m else 0

def main():
    path = Path(HEDEF_DOSYA)
    if path.exists():
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    else:
        lines = ["#EXTM3U"]
    if not lines or not lines[0].startswith("#EXTM3U"):
        lines.insert(0, "#EXTM3U")

    cookies = os.environ.get("YT_COOKIES") or os.environ.get("YOUTUBE_COOKIES") or ""
    print(f"COOKIE: {len(cookies)} karakter, "
          f"youtube satiri: {cookies.count('youtube.com')}, "
          f"SID var: {'SID' in cookies}", flush=True)

    with tempfile.TemporaryDirectory() as td:
        cookie = None
        if cookies.strip():
            cookie = Path(td) / "cookies.txt"
            cookie.write_text(cookies, encoding="utf-8")

        for isim, kaynak, grup in KANALLAR:
            tam_isim = isim.upper() + " ⭕▶"
            print(f"--- {tam_isim} [{grup}] ---", flush=True)

            # Mevcut kaydi bul: isim + grup
            idx = None
            for i, line in enumerate(lines):
                if line.startswith("#EXTINF") and f'group-title="{grup}"' in line \
                        and line.rsplit(",", 1)[-1].strip() == tam_isim:
                    idx = i
                    break

            # Link hala tazeyse dokunma
            if idx is not None:
                taze = False
                for j in range(idx + 1, len(lines)):
                    if lines[j].startswith("#EXTINF"):
                        break
                    if lines[j].strip() and not lines[j].startswith("#"):
                        taze = expire(lines[j]) > time.time() + YENILEME_PAYI
                        break
                if taze:
                    print("  link hala taze, atlandi", flush=True)
                    continue

            stream, vid = canli_bul(cookie, kaynak)
            if not stream:
                print("  BULUNAMADI, eski link korundu", flush=True)
                continue

            logo = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg" if vid else ""
            tvg_id = "youtube." + re.sub(
                r"[^a-z0-9]+", "",
                isim.lower().translate(str.maketrans("çğışöü", "cgisou")))
            extinf = (f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-logo="{logo}" '
                      f'group-title="{grup}",{tam_isim}')

            if idx is not None:
                # Yerinde guncelle, logo bossa doldur
                if 'tvg-logo=""' in lines[idx] and logo:
                    lines[idx] = lines[idx].replace('tvg-logo=""', f'tvg-logo="{logo}"')
                for j in range(idx + 1, len(lines)):
                    if lines[j].startswith("#EXTINF"):
                        lines.insert(j, stream)
                        break
                    if lines[j].strip() and not lines[j].startswith("#"):
                        lines[j] = stream
                        break
                print("  guncellendi", flush=True)
            else:
                # Grubun sonuna ekle, grup yoksa dosyanin sonuna
                son = None
                for i, line in enumerate(lines):
                    if line.startswith("#EXTINF") and f'group-title="{grup}"' in line:
                        son = i
                if son is None:
                    lines += [extinf, stream]
                else:
                    j = son + 1
                    while j < len(lines) and not lines[j].startswith("#EXTINF"):
                        j += 1
                    lines[j:j] = [extinf, stream]
                print("  eklendi", flush=True)

            # Her kanaldan sonra kaydet
            tmp = path.with_suffix(".tmp")
            tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
            tmp.replace(path)

    print("BITTI:", HEDEF_DOSYA)

if __name__ == "__main__":
    main()
