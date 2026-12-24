# MIRTI68 - YerliDiziler CS3 kaynagini M3U'ya aktarma araci
# Kaynak: https://yerlidiziler.com.tr/ (WordPress REST API)
# Kullanim: python YerliDiziler_M3U.py
import re, html, json, sys
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

BASE = 'https://yerlidiziler.com.tr'
OUT = 'YerliDiziler.m3u'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
S = requests.Session(); S.headers.update({'User-Agent': UA})

def get(url):
    r = S.get(url, timeout=25); r.raise_for_status(); return r

def clean(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', ' ', str(s)))).strip()

def posts():
    # CS3 kodundaki kaynakla uyumlu WordPress yazilari
    for page in range(1, 31):
        url = f'{BASE}/wp-json/wp/v2/posts?per_page=100&page={page}&_fields=id,link,title,categories,yoast_head_json'
        try: data = get(url).json()
        except requests.HTTPError as e:
            if getattr(e.response, 'status_code', 0) == 400: break
            print('[UYARI] API sayfasi okunamadi:', e); break
        except Exception as e:
            print('[UYARI] API hatasi:', e); break
        if not data: break
        for p in data: yield p

def page_streams(page_url):
    """Sayfadaki dogrudan HLS/MP4 adreslerini ve embed iframe kaynaklarini toplar."""
    try: soup = BeautifulSoup(get(page_url).text, 'html.parser')
    except Exception as e:
        print('[ATLANDI]', page_url, e); return []
    found = []
    # Sayfa icindeki dogrudan medya adresleri
    for tag in soup.find_all(['video', 'source']):
        src = tag.get('src') or tag.get('data-src')
        if src:
            u = urljoin(page_url, src)
            if re.search(r'\.(m3u8|mp4)(?:$|\?)', u, re.I): found.append(u)
    # iframe: Televizo'nun dogrudan oynatabilecegi m3u8/mp4 linklerini aramak icin
    # iframe sayfalarini da tarar; iframe URL'sini medya linkiymis gibi listeye koymaz.
    for fr in soup.find_all('iframe'):
        src = fr.get('src') or fr.get('data-src')
        if not src: continue
        u = urljoin(page_url, html.unescape(src.strip()))
        try:
            body = get(u).text
            for m in re.findall(r'''(?:file|src|hlsManifestUrl|ondemandHls)\s*[:=]\s*["']([^"']+)["']''', body, re.I):
                m = html.unescape(m.replace('\\/', '/'))
                m = urljoin(u, m)
                if re.search(r'\.(m3u8|mp4)(?:$|\?)', m, re.I): found.append(m)
            for m in re.findall(r'https?[^"\'\s<>]+?\.(?:m3u8|mp4)(?:\?[^"\'\s<>]*)?', body, re.I):
                found.append(html.unescape(m.replace('\\/', '/')))
        except Exception:
            continue
    # Tekrarlari korumadan sirala
    return list(dict.fromkeys(found))

def main():
    entries=[]; seen=set(); count=0
    print('MIRTI68 - YERLIDIZILER M3U AKTARIMI')
    for p in posts():
        title = clean((p.get('title') or {}).get('rendered',''))
        page = p.get('link','')
        if not title or not page or page in seen: continue
        seen.add(page); count += 1
        streams = page_streams(page)
        for i, stream in enumerate(streams, 1):
            name = title if len(streams)==1 else f'{title} - Kaynak {i}'
            entries.append((name, stream))
        print(f'[{count}] {title}: {len(streams)} dogrudan medya')
    with open(OUT,'w',encoding='utf-8') as f:
        f.write('#EXTM3U\n')
        for name, url in entries:
            f.write(f'#EXTINF:-1 group-title="🟪◆ YERLİ DİZİLER 📺⭕",{name}\n{url}\n')
    print('\nTamamlandi:', OUT)
    print('Taranan bolum/yazi:', count, '| Dogrudan medya:', len(entries))
    if not entries:
        print('Dog rudan m3u8/mp4 bulunamadi. Site oynaticilari JavaScript/token veya harici extractor gerektiriyor olabilir.')

if __name__ == '__main__':
    try: main()
    except KeyboardInterrupt: sys.exit(130)

