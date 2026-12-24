import requests
import re
import time
import json

def get_all_series():
    """Hem güncel hem eski dizileri al"""
    base = "https://www.atv.com.tr"
    series_dict = {}

    for page_name, page_url in [("Güncel Diziler", "/diziler"),
                                ("Eski Diziler", "/eski-diziler")]:
        try:
            print(f"{page_name} sayfası taranıyor...")
            r = requests.get(f"{base}{page_url}", headers={'User-Agent': 'Mozilla/5.0'}, timeout=10)

            pattern = r'<a href="/([^"]+)"[^>]*?class="[^"]*blankpage[^"]*"[^>]*?>.*?<img[^>]*?src="([^"]+)"[^>]*?alt="([^"]+)"'
            matches = re.findall(pattern, r.text, re.DOTALL)

            for slug, logo, name in matches:
                if any(x in slug.lower() for x in ['canli-yayin', 'fragman', 'programlar', 'haber']):
                    continue

                clean_logo = logo.split('?u=')[1] if '?u=' in logo else logo
                group = "ATV-Güncel-Diziler" if page_url == "/diziler" else "【entity-ATV¦canonical_name=atv】-Eski-Diziler"

                if slug not in series_dict:
                    series_dict[slug] = {
                        'name': name.strip(),
                        'slug': slug,
                        'url': f"{base}/{slug}",
                        'logo': clean_logo,
                        'group': group
                    }

            print(f"  {len(matches)} dizi bulundu, {len(series_dict)} benzersiz dizi eklendi")
        except Exception as e:
            print(f"  Hata: {e}")
            continue

    return list(series_dict.values())

def get_episodes(series_slug, series_name, limit=0):
    """Dizinin bölümlerini al - limit varsa son N tanesi"""
    episodes = []

    try:
        bolumler_url = f"https://www.atv.com.tr/{series_slug}/bolumler"
        r = requests.get(bolumler_url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=10)

        dropdown_pattern = r'<option[^>]*value="/([^/]+)/(\d+)-bolum/izle"[^>]*>'
        dropdown_matches = re.findall(dropdown_pattern, r.text)

        if dropdown_matches:
            for slug, ep_num_str in dropdown_matches:
                if slug == series_slug:
                    ep_url = f"https://www.atv.com.tr/{slug}/{ep_num_str}-bolum/izle"
                    episodes.append((ep_url, int(ep_num_str)))

        if not episodes:
            print(f"    ⚠️  Dropdown bulunamadı, bölüm sayısı tahmin ediliyor...")

            max_episodes = {
                'avrupa-yakasi': 300,
                'eskiya-dunyaya-hukmdar-olmaz': 200,

            }

            max_to_check = max_episodes.get(series_slug, 100)
            found_count = 0
            for i in range(1, max_to_check + 1):
                test_url = f"https://www.atv.com.tr/{series_slug}/{i}-bolum/izle"
                try:
                    test_r = requests.head(test_url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=3, allow_redirects=True)
                    if test_r.status_code < 400:
                        episodes.append((test_url, i))
                        found_count += 1
                        if found_count % 20 == 0:
                            print(f"      {found_count} bölüm bulundu...")
                except:
                    pass

                if i % 50 == 0:
                    time.sleep(0.1)

            print(f"    ✅ {found_count} bölüm bulundu")

        if episodes:
            episodes.sort(key=lambda x: x[1])
            if limit:
                episodes = episodes[-limit:]
            return [ep[0] for ep in episodes]

    except Exception as e:
        print(f"    Hata: {e}")

    return []

def fix_fake_url(video_url):
    """Fake URL'leri gerçek URL'lere çevir"""
    if not video_url:
        return video_url

    if 'i.tmgrup.com.trvideo/' in video_url:
        try:
            filename = video_url.split('/')[-1]
            match = re.match(r'([a-zA-Z0-9-]+)_(\d+)_', filename)
            if match:
                dizi_adı = match.group(1)
                bölüm_no = match.group(2)
                bölüm_no_int = int(bölüm_no)
                real_url = f"https://atv-vod.ercdn.net/{dizi_adı}/{bölüm_no_int:03d}/{dizi_adı}_{bölüm_no_int:03d}.smil/playlist.m3u8"
                print(f"      🔄 Fake URL düzeltildi: {real_url}")
                return real_url
        except Exception as e:
            print(f"      ⚠️  URL düzeltme hatası: {e}")

    fake_patterns = [
        (r'i\.tmgrup\.com\.trvideo/([^/]+)_(\d+)_',
         lambda m: f"https://atv-vod.ercdn.net/{m.group(1)}/{int(m.group(2)):03d}/{m.group(1)}_{int(m.group(2)):03d}.smil/playlist.m3u8"),
        (r'//i\.tmgrup\.com\.tr/([^/]+)/(\d+)/',
         lambda m: f"https://atv-vod.ercdn.net/{m.group(1)}/{int(m.group(2)):03d}/{m.group(1)}_{int(m.group(2)):03d}.smil/playlist.m3u8"),
    ]

    for pattern, replacement_func in fake_patterns:
        match = re.search(pattern, video_url)
        if match:
            try:
                real_url = replacement_func(match)
                print(f"      🔄 Fake URL düzeltildi: {real_url}")
                return real_url
            except:
                pass

    return video_url

def extract_video_url(episode_url):
    """Video URL'sini çıkar - Fake URL'leri düzelt"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'https://www.atv.com.tr/'
        }

        r = requests.get(episode_url, headers=headers, timeout=15)

        pattern = r'"contentUrl"\s*:\s*"([^"]+)"'
        matches = re.findall(pattern, r.text)

        if matches:
            for url in matches:
                url = fix_fake_url(url)
                if any(x in url.lower() for x in ['.mp4', '.m3u8', '//']):
                    return url

        video_patterns = [
            r'(https?://[^\s"\']+\.mp4[^\s"\']*)',
            r'(https?://[^\s"\']+\.m3u8[^\s"\']*)',
            r'src="(https?://[^"]+\.(?:mp4|m3u8)[^"]*)"',
            r'video-src="([^"]+)"'
        ]

        for pattern in video_patterns:
            video_matches = re.findall(pattern, r.text, re.IGNORECASE)
            for url in video_matches:
                if 'fragman' not in url.lower():
                    url = fix_fake_url(url)
                    return url

        if 'atv-vod.ercdn.net' in r.text:
            ercdn_pattern = r'(https?://atv-vod\.ercdn\.net/[^\s"\']+\.(?:mp4|m3u8|smil)[^\s"\']*)'
            ercdn_matches = re.findall(ercdn_pattern, r.text)
            if ercdn_matches:
                return ercdn_matches[0]

        url_pattern = r'(https?://[^\s"\']+/[^\s"\']+\.(?:mp4|m3u8|smil)[^\s"\']*)'
        all_urls = re.findall(url_pattern, r.text)
        for url in all_urls:
            if 'fragman' not in url.lower():
                url = fix_fake_url(url)
                return url

    except Exception as e:
        print(f"      Video URL hatası: {e}")

    return None

def slugify(text):
    """Metni ID olarak kullanılabilecek formata çevirir"""
    text = text.lower()
    text = text.replace('ı', 'i').replace('ğ', 'g').replace('ü', 'u')
    text = text.replace('ş', 's').replace('ö', 'o').replace('ç', 'c')
    text = re.sub(r'[^a-z0-9]', '-', text)
    text = re.sub(r'-+', '-', text)
    return text.strip('-')

def clean_image_url(url):
    """Resim URL'sini temizle"""
    if not url:
        return ""
    if "?" in url:
        url = url.split("?")[0]
    return url.strip()

def create_m3u_file(data, processed_count, total_count):
    """M3U dosyasını oluştur"""
    lines = ["#EXTM3U"]

    for dizi_id, dizi in data.items():
        poster = dizi.get("resim", "")
        grup = dizi_id.replace("-", " ").upper()

        for bolum in dizi.get("bolumler", []):
            ad = bolum.get("ad", "")
            link = bolum.get("link", "")
            if not link:
                continue
            lines.append(f'#EXTINF:-1 tvg-logo="{poster}" group-title="{grup}",{grup} - {ad}')
            lines.append(link)

    with open("atv2.m3u", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    toplam = sum(len(v['bolumler']) for v in data.values())
    print(f"\n✅ atv.m3u oluşturuldu! {processed_count}/{total_count} dizi, toplam {toplam} bölüm")

def main():
    print("ATV TÜM DİZİLER M3U OLUŞTURUCU")
    print("=" * 60)

    all_series = get_all_series()

    # Müge Anlı - program olduğu için diziler sayfasında yok, elle ekliyoruz
    all_series.append({
        'name': 'Müge Anlı ile Tatlı Sert',
        'slug': 'muge-anli-ile-tatli-sert',
        'url': 'https://www.atv.com.tr/muge-anli-ile-tatli-sert',
        'logo': 'https://i.tmgrup.com.tr/atv/vod/muge-anli-ile-tatli-sert.jpg',
        'group': 'ATV-Programlar'
    })

    print(f"\nTOPLAM {len(all_series)} DİZİ BULUNDU")
    print("-" * 40)

    diziler_data = {}
    successful_series = 0

    for idx, series in enumerate(all_series, 1):
        group_icon = "🆕" if series['group'] == "ATV-Güncel-Diziler" else "📼"
        print(f"\n[{idx}/{len(all_series)}] {group_icon} {series['name']} ({series['group']})")

        # Müge Anlı için son 30, diğerleri için hepsi
        if series['slug'] == 'muge-anli-ile-tatli-sert':
            episodes = get_episodes(series['slug'], series['name'], limit=30)
        else:
            episodes = get_episodes(series['slug'], series['name'], limit=0)

        if not episodes:
            print(f"  ⚠️  Bölüm bulunamadı")
            continue

        print(f"  📺 {len(episodes)} bölüm bulundu")
        successful_series += 1

        bolum_list = []
        added_count = 0

        for ep_url in episodes:
            ep_num = "?"
            match = re.search(r'/(\d+)-bolum', ep_url)
            if match:
                ep_num = match.group(1)

            video_url = extract_video_url(ep_url)

            if video_url:
                if 'i.tmgrup.com.trvideo/' in video_url:
                    print(f"    ⚠️  Bölüm {ep_num}: Fake URL tespit edildi, düzeltiliyor...")
                    video_url = fix_fake_url(video_url)

                bolum_list.append({
                    "ad": f"{ep_num}. Bölüm",
                    "link": video_url
                })
                added_count += 1

                url_type = "Fake" if 'i.tmgrup.com.tr' in video_url else ('MP4' if '.mp4' in video_url else 'M3U8')
                print(f"    ✓ Bölüm {ep_num} ({url_type})")
            else:
                print(f"    ✗ Bölüm {ep_num} (video bulunamadı)")

            time.sleep(0.1)

        if added_count > 0:
            dizi_id = slugify(series['name'])
            poster_url = clean_image_url(series['logo'])
            if not poster_url:
                poster_url = f"https://via.placeholder.com/300x450/15161a/ffffff?text={series['name'].replace(' ', '+')}"

            diziler_data[dizi_id] = {
                "resim": poster_url,
                "bolumler": bolum_list
            }

            print(f"  ✅ {added_count} bölüm M3U'ya eklendi")

    if diziler_data:
        create_m3u_file(diziler_data, successful_series, len(all_series))
    else:
        print("\n❌ Hiç video bulunamadı!")

if __name__ == "__main__":
    main()
