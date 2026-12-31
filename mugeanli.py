#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import requests, re, time, os

GRUP = "🚺◆ REALITY |  MÜGE ANLI"
HEDEF = "68.m3u"
CIKTI = "muge.m3u"
SLUG = "muge-anli-ile-tatli-sert"
LOGO = "https://i.tmgrup.com.tr/atv/vod/muge-anli-ile-tatli-sert.jpg"
LIMIT = 199
H = {'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36','Referer':'https://www.atv.com.tr/'}

def fix_fake_url(u):
    if not u: return u
    m = re.search(r'i\.tmgrup\.com\.trvideo/([^/]+)_(\d+)_', u) or re.search(r'//i\.tmgrup\.com\.tr/([^/]+)/(\d+)/', u)
    if m:
        return f"https://atv-vod.ercdn.net/{m.group(1)}/{int(m.group(2)):03d}/{m.group(1)}_{int(m.group(2)):03d}.smil/playlist.m3u8"
    return u

def get_episodes():
    r = requests.get(f"https://www.atv.com.tr/{SLUG}/bolumler", headers=H, timeout=15)
    eps = []
    for slug, no in re.findall(r'<option[^>]*value="/([^/]+)/(\d+)-bolum/izle"', r.text):
        if slug == SLUG:
            eps.append((int(no), f"https://www.atv.com.tr/{slug}/{no}-bolum/izle"))
    if not eps:
        for slug, no in re.findall(r'href="/([^/]+)/(\d+)-bolum/izle"', r.text):
            if slug == SLUG:
                eps.append((int(no), f"https://www.atv.com.tr/{slug}/{no}-bolum/izle"))
    eps = sorted(dict(eps).items())  # no -> url, tekilleştir
    return eps[-LIMIT:]

def extract(url):
    try:
        r = requests.get(url, headers=H, timeout=15)
        for u in re.findall(r'"contentUrl"\s*:\s*"([^"]+)"', r.text):
            u = fix_fake_url(u.replace("\\/", "/"))
            if '.mp4' in u or '.m3u8' in u:
                return u
        for pat in [r'(https?://[^\s"\']+\.m3u8[^\s"\']*)', r'(https?://[^\s"\']+\.mp4[^\s"\']*)']:
            for u in re.findall(pat, r.text, re.I):
                if 'fragman' not in u.lower():
                    return fix_fake_url(u)
    except Exception as e:
        print("hata", e)
    return None

def main():
    print("【entity-MÜGE ANLI¦canonical_name=Müge Anlı】 aranıyor...")
    eps = get_episodes()
    print(f"{len(eps)} bölüm bulundu")
    lines = []
    for no, url in eps:
        v = extract(url)
        if v:
            lines.append(f'#EXTINF:-1 tvg-id="mugeanli" tvg-name="MÜGE ANLI" tvg-logo="{LOGO}" group-title="{GRUP}",MÜGE ANLI - {no}. Bölüm')
            lines.append(v)
            print(f"✓ {no}. Bölüm")
        else:
            print(f"✗ {no}. Bölüm yok")
        time.sleep(0.1)

    if not lines:
        print("Hiç bölüm yok, 68.m3u değişmedi"); return

    with open(CIKTI, "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n" + "\n".join(lines) + "\n")

    eski = []
    if os.path.exists(HEDEF):
        with open(HEDEF, encoding="utf-8", errors="ignore") as f:
            eski = f.read().splitlines()
    # eski 【entity-MÜGE ANLI¦canonical_name=Müge Anlı】 grubunu sil
    temiz, i = [], 0
    while i < len(eski):
        if eski[i].startswith("#EXTINF") and GRUP in eski[i]:
            i += 2; continue
        temiz.append(eski[i]); i += 1
    if not temiz or not temiz[0].startswith("#EXTM3U"):
        temiz.insert(0, "#EXTM3U")
    with open(HEDEF, "w", encoding="utf-8") as f:
        f.write("\n".join(temiz).rstrip() + "\n" + "\n".join(lines) + "\n")
    print(f"Bitti: {len(lines)//2} bölüm -> {CIKTI} + {HEDEF} en altı [{GRUP}]")

if __name__ == "__main__":
    main()
