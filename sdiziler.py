import os
import re
import shutil
import requests

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

M3U_FILE = "mirtitv.m3u"
YAML_FILE = "sdiziler.yaml"
TIMEOUT = 30
HEADERS = {"User-Agent": "Mozilla/5.0", "Accept": "*/*"}

def normalize_m3u_lines(lines):
    out, buf = [], ""
    for raw in lines:
        s = raw.strip()
        if not s:
            continue
        if s.startswith("#EXTINF"):
            if buf:
                out.append(buf)
            buf = s
            continue
        if buf:
            if re.match(r'^(https?|rtmp|rtsp|ftp)://', s, re.I):
                out.append(buf); buf = ""; out.append(s); continue
            if s.startswith("#"):
                out.append(buf); buf = ""; out.append(s); continue
            buf += " " + s
            continue
        out.append(s)
    if buf:
        out.append(buf)
    return out

def get_group(line):
    m = re.search(r'group-title="([^"]+)"', line)
    return m.group(1).strip() if m else ""

def get_channel_name(line):
    # Son virgülden sonrası, group-title içindeki virgüle takılma
    if '",' in line:
        return line.rsplit('",', 1)[1].strip()
    m = re.search(r',\s*(.*)$', line)
    return m.group(1).strip() if m else ""

def get_source_logo(line):
    m = re.search(r'tvg-logo="([^"]*)"', line)
    if m:
        v = m.group(1).strip()
        if "logo:" in v and "http" in v:
            v = v[v.rfind("http"):].strip()
        return v
    return ""

def norm_tr(text):
    t = (text or "").upper()
    t = t.replace("İ","I").replace("Ş","S").replace("Ğ","G")
    t = t.replace("Ü","U").replace("Ö","O").replace("Ç","C")
    t = re.sub(r'[^A-Z0-9]+', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()

def parse_season_episode(name):
    m = re.search(r'(\d+)\s*\.\s*Sezon\s*-\s*(\d+)\s*\.\s*Bölüm', name, re.I)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.search(r'S(\d+)\s*E(\d+)', name, re.I)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.search(r'(\d+)\s*\.\s*Bölüm', name, re.I)
    if m:
        return 1, int(m.group(1))
    return None, None

def load_yaml_manual():
    series, cur = [], {}
    with open(YAML_FILE, encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if line.startswith("- name:"):
                if cur.get("url"):
                    series.append(cur)
                cur = {"name": line.split(":",1)[1].strip().strip('"').strip("'")}
            elif line.startswith(("group:","logo:","url:","aranacak:","ara:","temizle:")):
                k, v = line.split(":",1)
                k = k.strip(); v = v.strip().strip('"').strip("'")
                if k == "ara":
                    k = "aranacak"
                if k == "logo" and "http" in v:
                    v = v[v.rfind("http"):]
                cur[k] = v
    if cur.get("url"):
        series.append(cur)
    return series

def load_yaml():
    if HAS_YAML:
        try:
            with open(YAML_FILE, encoding="utf-8") as f:
                data = yaml.safe_load(f)
            if isinstance(data, dict) and data.get("series"):
                for s in data["series"]:
                    if isinstance(s, dict) and s.get("ara") and not s.get("aranacak"):
                        s["aranacak"] = s["ara"]
                return data["series"]
        except Exception as e:
            print(f"[UYARI] YAML parse hatasi: {e}, manuel okunuyor")
    return load_yaml_manual()

def fetch_m3u(url):
    r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    r.raise_for_status()
    r.encoding = r.apparent_encoding or "utf-8"
    return normalize_m3u_lines(r.text.splitlines())

def clean_old_groups(lines, series_list):
    lines = normalize_m3u_lines(lines)
    out, skip = [], False
    target_groups = set(str(s.get("group","")).strip() for s in series_list)
    temizle_list = []
    for s in series_list:
        t = str(s.get("temizle","") or "").strip()
        for p in t.split(","):
            if p.strip():
                temizle_list.append(norm_tr(p))
    sezon_deseni = re.compile(r'^\d+\s*\.?\s*SEZON', re.I)
    for line in lines:
        if line.startswith("#EXTINF"):
            g, ch = get_group(line), get_channel_name(line)
            n_ch, n_g = norm_tr(ch), norm_tr(g)
            should_skip = g in target_groups
            if not should_skip:
                for t in temizle_list:
                    if t and (t in n_g or t in n_ch):
                        should_skip = True; break
            if not should_skip and sezon_deseni.match(g.strip()):
                should_skip = True
            # NOT: aranacak ile silme KALDIRILDI
            # Yoksa HIRSIZ POLIS aranacak diye baska gruptaki
            # dogru kayitlari da siliyordu
            skip = should_skip
            if not skip:
                out.append(line)
        else:
            if not skip:
                out.append(line)
    return out

def insert_into_group(lines, group, records):
    last_idx = -1
    for idx, line in enumerate(lines):
        if line.startswith("#EXTINF") and get_group(line) == group:
            last_idx = idx
    if last_idx == -1:
        lines.extend(records); return lines
    j = last_idx + 1
    insert_at = last_idx + 1
    while j < len(lines) and not lines[j].startswith("#EXTINF"):
        if lines[j].strip() and not lines[j].startswith("#"):
            insert_at = j + 1; break
        j += 1
    lines[insert_at:insert_at] = records
    return lines

def make_records(src_lines, name, group, logo="", aranacak=""):
    src_lines = normalize_m3u_lines(src_lines)
    yaml_logo = (logo or "").strip()
    if "logo:" in yaml_logo and "http" in yaml_logo:
        yaml_logo = yaml_logo[yaml_logo.rfind("http"):].strip()
    aranacak_list = [norm_tr(x) for x in (aranacak or "").split(",") if x.strip()]
    records, count, skipped, i = [], 0, 0, 0
    while i < len(src_lines):
        line = src_lines[i].strip()
        if not line.startswith("#EXTINF"):
            i += 1; continue
        raw_name = get_channel_name(line)
        if aranacak_list:
            hay = norm_tr(raw_name) + " " + norm_tr(get_group(line))
            if not any(a in hay for a in aranacak_list):
                skipped += 1
                i += 1
                while i < len(src_lines) and not src_lines[i].strip().startswith("#EXTINF"):
                    i += 1
                continue
        sezon, bolum = parse_season_episode(raw_name)
        if sezon is not None:
            new_name = f"{name} S{sezon:02d} E{bolum:02d}"
        elif raw_name:
            # Isim zaten dizi adiyla basliyorsa tekrar etme
            new_name = raw_name if norm_tr(raw_name).startswith(norm_tr(name)) else f"{name} - {raw_name}"
        else:
            i += 1; continue
        final_logo = yaml_logo if yaml_logo else get_source_logo(line)
        new_inf = f'#EXTINF:-1 tvg-name="{new_name}" tvg-logo="{final_logo}" group-title="{group}",{new_name}'
        url, j = "", i + 1
        while j < len(src_lines):
            nxt = src_lines[j].strip()
            if nxt.startswith("#EXTINF"):
                break
            if nxt and not nxt.startswith("#") and re.match(r'^(https?|rtmp|rtsp|ftp)://', nxt, re.I):
                url = nxt; break
            j += 1
        if url:
            records += [new_inf, url]; count += 1
        i = j if j > i else i + 1
    return records, count, skipped

def main():
    print("MIRTI68 - DIZILER")
    if not os.path.exists(YAML_FILE) or not os.path.exists(M3U_FILE):
        print("[HATA] sdiziler.yaml veya mirtitv.m3u yok!"); return
    series_list = [s for s in load_yaml() if isinstance(s,dict) and s.get("name") and s.get("group") and s.get("url")]
    print(f"[BILGI] {len(series_list)} dizi")
    with open(M3U_FILE, encoding="utf-8-sig") as f:
        lines = [l.rstrip("\r\n") for l in f]
    shutil.copy2(M3U_FILE, M3U_FILE + ".bak")
    lines = clean_old_groups(lines, series_list)
    if not lines or not lines[0].strip().startswith("#EXTM3U"):
        lines.insert(0, "#EXTM3U")
    basarili = hatali = toplam = 0
    for sira, s in enumerate(series_list, 1):
        name, group, url = str(s["name"]).strip(), str(s["group"]).strip(), str(s["url"]).strip()
        logo = str(s.get("logo","") or "").strip()
        aranacak = str(s.get("aranacak","") or s.get("ara","") or "").strip()
        # OTOMATIK KORUMA: toplu arsiv dosyasiysa filtre zorunlu
        if not aranacak and any(k in url.lower() for k in ["arsiv", "diziler.m3u", "arsiv-diziler"]):
            aranacak = name
            print(f"  [KORUMA] aranacak bos, otomatik: {aranacak}")
        print(f"\n[{sira}/{len(series_list)}] {name} | aranacak: [{aranacak}]")
        try:
            src = fetch_m3u(url)
            records, count, skipped = make_records(src, name, group, logo, aranacak)
        except Exception as e:
            print(f"  [ATLANDI] {e}"); hatali += 1; continue
        if not records:
            print(f"  [ATLANDI] Bolum yok, atlanan: {skipped}"); hatali += 1; continue
        lines = insert_into_group(lines, group, records)
        toplam += count; basarili += 1
        print(f"  [OK] {count} bolum, {skipped} atlandi")
    with open(M3U_FILE, "w", encoding="utf-8", newline="") as f:
        f.write("\n".join(lines) + "\n")
    print(f"\nBasarili: {basarili} | Atlanan: {hatali} | Toplam: {toplam}")

if __name__ == "__main__":
    main()
