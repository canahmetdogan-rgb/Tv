
import os
import re
import time
from playwright.sync_api import sync_playwright

OUTPUT_FILE = "mirtitv.m3u"
INDIVIDUAL_DIR = "atom"

GREEN = "\033[92m"
RESET = "\033[0m"


def get_channel_m3u8_with_browser(channel_id):
    """Tarayıcı üzerinden M3U8 yayın bağlantısını yakalar."""

    base_domain = "https://www.atomsportv520.top"
    target_url = f"{base_domain}/matches?id={channel_id}"
    captured_url = None

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            )
        )

        context.set_extra_http_headers({
            "Referer": "https://url24.link/",
            "Origin": base_domain,
        })

        page = context.new_page()

        def handle_request(request):
            nonlocal captured_url

            url = request.url.lower()

            if ".m3u8" in url or "manifest" in url:
                if captured_url is None:
                    captured_url = request.url

        page.on("request", handle_request)

        try:
            page.goto(target_url, timeout=15000)
            page.wait_for_timeout(4000)

            if not captured_url:
                content = page.content()

                match = re.search(
                    r'(https?://[^\s\'"]+?\.m3u8[^\s\'"]*)',
                    content
                )

                if match:
                    captured_url = match.group(1).replace("\\", "")

        except Exception as hata:
            print(f"Tarayıcı hatası: {hata}")

        finally:
            browser.close()

    return captured_url


def get_all_channels():
    """Kanal ID, isim, EPG, logo ve grup bilgileri."""

    return [
        (
            "bein-sports-1",
            "BEIN SPORTS 1-A",
            "beIN SPORTS 1",
            "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-1-tr.png",
            "🟩◆ BEIN SPORTS 🖥"
        ),
        (
            "bein-sports-2",
            "BEIN SPORTS 2-A",
            "beIN SPORTS 2",
            "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-2-tr.png",
            "🟩◆ BEIN SPORTS 🖥"
        ),
        (
            "bein-sports-3",
            "BEIN SPORTS 3-A",
            "beIN SPORTS 3",
            "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-3-tr.png",
            "🟩◆ BEIN SPORTS 🖥"
        ),
        (
            "bein-sports-4",
            "BEIN SPORTS 4-A",
            "beIN SPORTS 4",
            "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-4-tr.png",
            "🟩◆ BEIN SPORTS 🖥"
        ),
        (
            "bein-sports-5",
            "BEIN SPORTS 5-A",
            "beIN SPORTS 5",
            "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-5-tr.png",
            "🟩◆ BEIN SPORTS 🖥"
        ),
        (
            "bein-sports-max-1",
            "BEIN SPORTS MAX 1-A",
            "beIN SPORTS MAX 1",
            "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-max-1-tr.png",
            "🟩◆ BEIN SPORTS 🖥"
        ),
        (
            "bein-sports-max-2",
            "BEIN SPORTS MAX 2-A",
            "beIN SPORTS MAX 2",
            "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/bein-sports-max-2-tr.png",
            "🟩◆ BEIN SPORTS 🖥"
        ),
        (
            "s-sport",
            "S SPORT-A",
            "S Sport",
            "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/s-sport-tr.png",
            "🟩◆ S | TABİİ | TİVİBU SPOR ⚽"
        ),
        (
            "s-sport-2",
            "S SPORT 2-A",
            "S Sport 2",
            "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/s-sport-2-tr.png",
            "🟩◆ S | TABİİ | TİVİBU SPOR ⚽"
        ),
        (
            "a-spor",
            "A SPOR-A",
            "A Spor",
            "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/a-spor-tr.png",
            "🟩◆ S | TABİİ | TİVİBU SPOR ⚽"
        ),
    ]


def save_individual_m3u8_files(working_channels):
    """Her kanal için ayrı M3U8 dosyası oluşturur."""

    os.makedirs(INDIVIDUAL_DIR, exist_ok=True)

    saved_count = 0

    for ch in working_channels:

        url = ch.get("url", "").strip()

        if not url:
            continue

        safe_id = re.sub(
            r"[^a-zA-Z0-9_-]",
            "_",
            ch["id"].strip()
        )

        file_path = os.path.join(
            INDIVIDUAL_DIR,
            f"{safe_id}.m3u8"
        )

        with open(file_path, "w", encoding="utf-8") as f:

            f.write("#EXTM3U\n")

            f.write(
                f'#EXTINF:-1 tvg-id="{ch["epg"]}" '
                f'tvg-name="{ch["epg"]}" '
                f'tvg-logo="{ch["logo"]}" '
                f'group-title="{ch["group"]}",'
                f'{ch["name"]}\n'
            )

            f.write(f'{url}\n')

        saved_count += 1

    print(
        f"{GREEN}[✓] {INDIVIDUAL_DIR} klasörüne "
        f"{saved_count} kanal dosyası kaydedildi.{RESET}"
    )


def update_m3u(working_channels):
    """Mevcut kanalları yerinde günceller, eksikleri grubuna ekler."""

    print(f"\nM3U dosyası taranıyor: {OUTPUT_FILE}")

    if (
        not os.path.exists(OUTPUT_FILE)
        or os.path.getsize(OUTPUT_FILE) < 5000
    ):
        print("❌ M3U dosyası bulunamadı veya dosya çok küçük. Güncelleme yapılmadı.")
        return

    new_channels_dict = {
        ch["name"].strip().upper(): ch
        for ch in working_channels
    }

    with open(
        OUTPUT_FILE,
        "r",
        encoding="utf-8-sig",
        errors="ignore"
    ) as f:
        lines = f.readlines()

    updated_lines = []
    updated_count = 0
    processed_channels = set()

    i = 0

    while i < len(lines):

        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("#EXTINF") and "," in stripped:

            channel_name = stripped.rsplit(",", 1)[1].strip().upper()

            if (
                channel_name in new_channels_dict
                and channel_name not in processed_channels
            ):

                ch = new_channels_dict[channel_name]

                if f'group-title="{ch["group"]}"' in line:

                    processed_channels.add(channel_name)

                    updated_lines.append(
                        f'#EXTINF:-1 tvg-id="{ch["epg"]}" '
                        f'tvg-name="{ch["epg"]}" '
                        f'tvg-logo="{ch["logo"]}" '
                        f'group-title="{ch["group"]}",'
                        f'{ch["name"]}\n'
                    )

                    i += 1

                    while (
                        i < len(lines)
                        and lines[i].strip().startswith("#EXTVLCOPT")
                    ):
                        i += 1

                    if (
                        i < len(lines)
                        and lines[i].strip().startswith("http")
                    ):
                        i += 1

                    updated_lines.append(ch["url"] + "\n")

                    updated_count += 1
                    continue

        updated_lines.append(line)
        i += 1

    added_new_count = 0

    for ch in working_channels:

        channel_key = ch["name"].strip().upper()

        if channel_key in processed_channels:
            continue

        blok = [
            f'#EXTINF:-1 tvg-id="{ch["epg"]}" '
            f'tvg-name="{ch["epg"]}" '
            f'tvg-logo="{ch["logo"]}" '
            f'group-title="{ch["group"]}",'
            f'{ch["name"]}\n',

            ch["url"] + "\n"
        ]

        son = -1

        for idx, line in enumerate(updated_lines):

            if (
                line.strip().startswith("#EXTINF")
                and f'group-title="{ch["group"]}"' in line
            ):

                j = idx + 1

                while (
                    j < len(updated_lines)
                    and updated_lines[j].strip().startswith("#EXTVLCOPT")
                ):
                    j += 1

                if (
                    j < len(updated_lines)
                    and updated_lines[j].strip().startswith("http")
                ):
                    j += 1

                son = j

        if son == -1:
            updated_lines.extend(blok)
        else:
            updated_lines[son:son] = blok

        added_new_count += 1

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.writelines(updated_lines)

    print(
        f"{GREEN}[✓] M3U güncellendi!\n"
        f"Yenilenen kanal: {updated_count}\n"
        f"Eklenen kanal: {added_new_count}{RESET}"
    )


def main():

    print(f"{GREEN}MIRTI68 - ATOM SPOR TV GÜNCELLEYİCİ{RESET}")
    print("=" * 60)

    channels = get_all_channels()
    working_channels = []

    print(f"\nToplam {len(channels)} kanal taranıyor...\n")

    for i, (cid, name, epg, logo, group) in enumerate(channels):

        print(
            f"{i + 1:02d}. {name}...",
            end=" ",
            flush=True
        )

        url = get_channel_m3u8_with_browser(cid)

        if url:

            print(f"{GREEN}✓ Yayın bağlantısı bulundu{RESET}")

            working_channels.append({
                "id": cid,
                "name": name,
                "epg": epg,
                "logo": logo,
                "group": group,
                "url": url
            })

        else:
            print("✗ Yayın bağlantısı bulunamadı")

        time.sleep(0.3)

    if not working_channels:

        print(
            "\n❌ Hiçbir kanalın yayın bağlantısı bulunamadı. "
            "M3U dosyasına dokunulmadı."
        )

        return

    save_individual_m3u8_files(working_channels)
    update_m3u(working_channels)


if __name__ == "__main__":
    main()
