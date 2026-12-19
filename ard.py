import os
import re

TARGET_URL = "https://selcuksports180.top"
OUTPUT_FILE = "mirtitv.m3u"
BASE_DOMAIN = "https://css.d6e3ess6e065r5.help/"

GRUP_BEIN = "🟩◆  beIN SPORTS 🖥"
GRUP_SPOR = "🟩◆  S | TABii |TİVİBU SPOR ⚽"

# isim, kod, tvg-id (EPG), logo
channels = [
    ("BEIN SPORTS 1-S", "beyin1", "beIN SPORTS 1", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-1-tr.png"),
    ("BEIN SPORTS 2-S", "b2", "beIN SPORTS 2", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-2-tr.png"),
    ("BEIN SPORTS 3-S", "b3", "beIN SPORTS 3", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-3-tr.png"),
    ("BEIN SPORTS 4-S", "b4", "beIN SPORTS 4", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-4-tr.png"),
    ("BEIN SPORTS 5-S", "b5", "beIN SPORTS 5", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-5-tr.png"),
    ("BEIN SPORTS MAX 1-S", "bm1", "beIN SPORTS MAX 1", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-max-1-tr.png"),
    ("BEIN SPORTS MAX 2-S", "bm2", "beIN SPORTS MAX 2", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-max-2-tr.png"),
    ("S SPORT-S", "ss", "S Sport", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/s-sport-tr.png"),
    ("S SPORT 2-S", "ss2", "S Sport 2", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/s-sport-2-tr.png"),
    ("TRT SPOR-S", "trtspor", "TRT Spor", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/trt-spor-tr.png"),
    ("TRT 1-S", "trt1", "trt1", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/trt-1-tr.png"),
    ("A SPOR-S", "aspor", "A Spor", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/a-spor-tr.png"),
]

def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower().replace("ı", "i"))

def blok(ch):
    name, code, epg, logo = ch
    group = GRUP_BEIN if name.startswith("BEIN") else GRUP_SPOR
    url = f"{BASE_DOMAIN}/{code}/tracks-v1a1/mono.m3u8"
    return [
        f'#EXTINF:-1 tvg-id="{epg}" tvg-name="{epg}" tvg-logo="{logo}" group-title="{group}",{name}\n',
        f"#EXTVLCOPT:http-referrer={TARGET_URL}/\n",
        "#EXTVLCOPT:http-user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36\n",
        url + "\n",
    ], group

def generate_playlist():
    if not os.path.exists(OUTPUT_FILE) or os.path.getsize(OUTPUT_FILE) < 5000:
        print(f"❌ {OUTPUT_FILE} yok / çok küçük, dokunulmadı.")
        return

    with open(OUTPUT_FILE, encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()

    yeni = {norm(c[0]): c for c in channels}
    out, islenen, guncel, i = [], set(), 0, 0

    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("#EXTINF") and "," in line:
            ad = line.rsplit(",", 1)[1].strip()
            ch = yeni.get(norm(ad))
            if ch and ch[0] not in islenen:
                b, group = blok(ch)
                # sadece kendi grubundaysa aynı yerde güncelle
                if f'group-title="{group}"' in line:
                    islenen.add(ch[0])
                    out.extend(b)
                    i += 1
                    while i < len(lines) and lines[i].strip().startswith("#EXTVLCOPT"):
                        i += 1
                    if i < len(lines) and lines[i].strip().startswith("http"):
                        i += 1
                    guncel += 1
                    print(f"[~] Güncellendi: {ch[0]} | EPG: {ch[2]}")
                    continue
        out.append(line)
        i += 1

    eklenen = 0
    for ch in channels:
        if ch[0] in islenen:
            continue
        b, group = blok(ch)
        son = -1
        for idx, l in enumerate(out):
            if l.strip().startswith("#EXTINF") and f'group-title="{group}"' in l:
                j = idx + 1
                while j < len(out) and not out[j].strip().startswith("#EXTINF"):
                    j += 1
                son = j
        if son == -1:
            out.extend(b)
        else:
            out[son:son] = b
        eklenen += 1
        print(f"[+] Eklendi: {ch[0]} | Grup: {group} | EPG: {ch[2]}")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.writelines(out)

    print("--------------------------------")
    print(f"[✓] {guncel} güncellendi, {eklenen} eklendi -> {OUTPUT_FILE}")

if __name__ == "__main__":
    generate_playlist()
