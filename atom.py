import os
import re
import time
from playwright.sync_api import sync_playwright

OUTPUT_FILE = "mirtitv.m3u"
INDIVIDUAL_DIR = "atom"

GREEN = "\033[92m"
RESET = "\033[0m"

GRUP_BEIN = "🟩◆  beIN SPORTS 🖥"
GRUP_SPOR = "🟩◆  S | TABii |TİVİBU SPOR ⚽"

# id, isim, tvg-id (EPG), logo, grup
KANALLAR = [
    ("bein-sports-1", "BEIN SPORTS 1-A", "beIN SPORTS 1", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-1-tr.png", GRUP_BEIN),
    ("bein-sports-2", "BEIN SPORTS 2-A", "beIN SPORTS 2", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-2-tr.png", GRUP_BEIN),
    ("bein-sports-3", "BEIN SPORTS 3-A", "beIN SPORTS 3", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-3-tr.png", GRUP_BEIN),
    ("bein-sports-4", "BEIN SPORTS 4-A", "beIN SPORTS 4", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-4-tr.png", GRUP_BEIN),
    ("bein-sports-5", "BEIN SPORTS 5-A", "beIN SPORTS 5", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-5-tr.png", GRUP_BEIN),
    ("bein-sports-max-1", "BEIN SPORTS MAX 1-A", "beIN SPORTS MAX 1", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-max-1-tr.png", GRUP_BEIN),
    ("bein-sports-max-2", "BEIN SPORTS MAX 2-A", "beIN SPORTS MAX 2", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-max-2-tr.png", GRUP_BEIN),
    ("s-sport", "【entity-S SPORT¦canonical_name=S Sport】-A", "【entity-S Sport¦canonical_name=S Sport】", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/s-sport-tr.png", GRUP_SPOR),
    ("s-sport-2", "【entity-S SPORT¦canonical_name=S Sport】 2-A", "【entity-S Sport¦canonical_name=S Sport】 2", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/s-sport-2-tr.png", GRUP_SPOR),
    ("a-spor", "【entity-A SPOR¦canonical_name=A Spor】-A", "【entity-A Spor¦canonical_name=A Spor】", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/a-spor-tr.png", GRUP_SPOR),
]

def get_channel_m3u8_with_browser(channel_id):
    base_domain = "https://www.atomsportv520.top"
    target_url = f"{base_domain}/matches?id={channel_id}"
    captured_url = None
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )
        context.set_extra_http_headers({"Referer": "https://url24.link/", "Origin": base_domain})
        page = context.new_page()

        def handle_request(request):
            nonlocal captured_url
            if ".m3u8" in request.url or "manifest" in request.url:
                if not captured_url:
                    captured_url = request.url

        page.on("request", handle_request)
        try:
            page.goto(target_url, timeout=15000)
            page.wait_for_timeout(4000)
            if not captured_url:
                m = re.search(r'(https?://[^\s\'"]+?\.m3u8[^\s\'"]*)', page.content())
                if m:
                    captured_url = m.group(1).replace("\\", "")
        except Exception:
            pass
        finally:
            browser.close()
        return captured_url

def extinf(ch):
    return (
        f'#EXTINF:-1 tvg-id="{ch["epg"]}" tvg-name="{ch["epg"]}" '
        f'tvg-logo="{ch["logo"]}" group-title="{ch["group"]}",{ch["name"]}\n'
    )

def save_individual(working):
    os.makedirs(INDIVIDUAL_DIR, exist_ok=True)
    for ch in working:
        safe = re.sub(r"[^a-zA-Z0-9_-]", "_", ch["id"])
        with open(os.path.join(INDIVIDUAL_DIR, f"{safe}.m3u8"), "w", encoding="utf-8") as f:
            f.write("#EXTM3U\n" + extinf(ch) + ch["url"] + "\n")

def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower().replace("ı", "i"))

def update_m3u(working):
    if not os.path.exists(OUTPUT_FILE) or os.path.getsize(OUTPUT_FILE) < 5000:
        print(f"❌ {OUTPUT_FILE} yok / çok küçük. Dosyaya dokunulmadı.")
        return

    yeni = {}
    for ch in working:
        yeni[norm(ch["name"])] = ch
        yeni[norm(ch["epg"])] = ch
        yeni[norm(ch["epg"] + "-A")] = ch

    with open(OUTPUT_FILE, encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()

    out, islenen, guncel, i = [], set(), 0, 0
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("#EXTINF") and "," in line:
            ad = line.rsplit(",", 1)[1].strip()
            ch = yeni.get(norm(ad))
            # sadece kendi grubundaysa aynı yerde güncelle, başka gruptaki aynı isimli kanala dokunma
            if ch and ch["id"] not in islenen and f'group-title="{ch["group"]}"' in line:
                islenen.add(ch["id"])
                out.append(extinf(ch))
                i += 1
                while i < len(lines) and lines[i].strip().startswith("#EXTVLCOPT"):
                    i += 1
                if i < len(lines) and lines[i].strip().startswith("http"):
                    i += 1
                out.append(ch["url"] + "\n")
                guncel += 1
                continue
        out.append(line)
        i += 1

    eklenen = 0
    for ch in [c for c in working if c["id"] not in islenen]:
        blok = [extinf(ch), ch["url"] + "\n"]
        son = -1
        for idx, l in enumerate(out):
            if l.strip().startswith("#EXTINF") and f'group-title="{ch["group"]}"' in l:
                j = idx + 1
                while j < len(out) and not out[j].strip().startswith("#EXTINF"):
                    j += 1
                son = j
        if son == -1:
            out.extend(blok)
        else:
            out[son:son] = blok
        eklenen += 1

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.writelines(out)
    print(f"{GREEN}[✓] {OUTPUT_FILE}: {guncel} aynı yerde güncellendi, {eklenen} grubuna eklendi.{RESET}")

def main():
    print(f"{GREEN}Atom -> {OUTPUT_FILE}{RESET}\n" + "=" * 60)
    working = []
    for i, (cid, name, epg, logo, group) in enumerate(KANALLAR):
        print(f"{i+1:2d}. {name}...", end=" ", flush=True)
        url = get_channel_m3u8_with_browser(cid)
        if url:
            print(f"{GREEN}✓{RESET}")
            working.append({"id": cid, "name": name, "epg": epg, "logo": logo, "group": group, "url": url})
        else:
            print("✗")
        time.sleep(0.3)
    if not working:
        print("❌ Hiçbiri yakalanamadı, dosyaya dokunulmadı.")
        return
    save_individual(working)
    update_m3u(working)

if __name__ == "__main__":
    main()
