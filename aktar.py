# MIRTI68 - TEK AKTARICI - TAM DUZELTILMIS HALI
from collections import OrderedDict
import re, os, shutil, urllib.request, urllib.error, socket
HEDEF_DOSYA = "68.m3u"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
TIMEOUT = 30

AKTARIMLAR = [
    {
        "kaynak_url": "https://raw.githubusercontent.com/GitLatte/patr0n/refs/heads/site/lists/power-sinema.m3u",
        "kaynak_gruplar": ["YeniEklenenler","IMDb Top Rated","YERLI FILM","KEMAL SUNAL","KORKU","WESTERN","2026","2025","2023 2024","2021 2022","2019 2020","2017 2018","2015 2016","2013 2014","2011 2012","2001 2010","ANIMASYON  COCUK","BOLLYWOOD"],
        "kaynak_grup": "",
        "aranacak": "",
        "hedef_grup": "",
        "hedef_logo": "",
        "ek_kod": "⭕",
        "grup_onek": False, "sinema_modu": True,
        "kalan_grup": "🔲◆ FILM | SERİ FİLMLER ⭕",
    },
    
    },
    {
        "kaynak_url": "",
        "kaynak_gruplar": [""],
        "aranacak": "",
        "hedef_grup": "🔳◆ DİZİ | GÜNCEL SON BÖLÜM",
        "hedef_logo": "",
        "ek_kod": "ᴴᴰ⭕",
        "grup_onek": True,
    },
    {
        "kaynak_url": "https://raw.githubusercontent.com/kimbumuratyavuz/capcanli/refs/heads/main/film2026.m3u",
        "kaynak_grup": "SineWix - Filmler",
        "aranacak": "",
        "hedef_grup": "🔲◆ FILM | 2026 ⭕",
        "hedef_logo": "",
        "ek_kod": "⭕",
        "grup_onek": True, 
    },
    {
        "kaynak_url": "https://raw.githubusercontent.com/dusikizim/Chery-/refs/heads/main/Atv1.m3u",
        "kaynak_grup": "Sinema / Dizi",
        "aranacak": "",
        "hedef_grup": "⬛◆  SİNEMA  🎬",
        "hedef_logo": "",
        "ek_kod": "⭕",
        "grup_onek": False, "sinema_modu": True,
    },
    {
        "kaynak_url": "http://79.76.38.21/YouTube.php?ID=@deliyurek1989&type=Dizi",
        "kaynak_grup": "",
        "aranacak": "",
        "hedef_grup": "🔳◆ DİZİ | DELİ YÜREK",
        "hedef_logo": "",
        "ek_kod": "⭕",
    },
    {
        "kaynak_url": "http://79.76.38.21/YouTube.php?ID=@%C4%B0kincibahardizi&type=Dizi ",
        "kaynak_grup": "",
        "aranacak": "",
        "hedef_grup": "🔳◆ DİZİ | İKİNCİ BAHAR ",
        "hedef_logo": "",
        "ek_kod": "⭕",
    },
    {
        "kaynak_url": "https://raw.githubusercontent.com/dusikizim/Chery-/refs/heads/main/Waspor.m3u",
        "kaynak_grup": "Watched",
        "aranacak": "BEIN SPORTS ",
        "hedef_grup": "🟩◆  beIN SPORTS 📡",
        "hedef_logo": "",
        "ek_kod": "ᴴᴰ⭕",
        "grup_onek": True,
    },
    {
        "kaynak_url": "https://raw.githubusercontent.com/zezo81795-cell/IO/refs/heads/main/BEIN2027",
        "kaynak_grup": "",
        "aranacak": "",
        "hedef_grup": "🟩◆  beIN SPORTS 🇸🇦⚽",
        "hedef_logo": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSMdgjhAZWgL9hCPlRfE-gpDFyeCeXp9NNrHNVL8Fi5Fw&s=10",
        "ek_kod": "1⭕",
        "grup_onek": True,
    },
    {
        "kaynak_url": "https://raw.githubusercontent.com/raid35/bein/main/tod.m3u",
        "kaynak_grup": "",
        "aranacak": "",
        "hedef_grup": "🟩◆  beIN SPORTS 🇸🇦⚽",
        "hedef_logo": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSMdgjhAZWgL9hCPlRfE-gpDFyeCeXp9NNrHNVL8Fi5Fw&s=10",
        "ek_kod": "2⭕",
        "grup_onek": True,
    },
    {
        "kaynak_url": "https://raw.githubusercontent.com/raid35/bein/refs/heads/main/8k.m3u",
        "kaynak_grup": "",
        "aranacak": "",
        "hedef_grup": "🟩◆  beIN SPORTS 🇸🇦⚽",
        "hedef_logo": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSMdgjhAZWgL9hCPlRfE-gpDFyeCeXp9NNrHNVL8Fi5Fw&s=10",
        "ek_kod": "3⭕",
        "grup_onek": True,
    },
    {
        "kaynak_url": "",
        "kaynak_grup": "",
        "aranacak": " ",
        "hedef_grup": "",
        "hedef_logo": "",
        "ek_kod": "ᴴᴰ⭕",
        "grup_onek": True,
    },
    {
        "kaynak_url": "",
        "kaynak_grup": "",
        "aranacak": "",
        "hedef_grup": "",
        "hedef_logo": "",
        "ek_kod": "⭕",
        "grup_onek": True,
    },
    {
        "kaynak_url": "",
        "kaynak_grup": "",
        "aranacak": "",
        "hedef_grup": "",
        "hedef_logo": "",
        "ek_kod": "3⭕",
        "grup_onek": True,
    },
    {
        "kaynak_url": "https://raw.githubusercontent.com/ipmirti68/-ptv-/refs/heads/main/tum_icerikler.m3u",
        "kaynak_grup": "",
        "aranacak": "BeIN Sports",
        "hedef_grup": "🟩◆  beIN SPORTS 📡",
        "hedef_logo": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRyOjSNmGvHsSqb0bZRlvwpCjP_27zhV32BvpzprXe8Pg&s=10",
        "ek_kod": "t⭕",
    },
    {
        "kaynak_url": "https://raw.githubusercontent.com/mehmetey03/METV/refs/heads/main/mahsun.m3u",
        "kaynak_grup": "",
        "aranacak": "beIN Sports",
        "hedef_grup": "🟩◆  beIN SPORTS 🖥",
        "hedef_logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/bein.png",
        "ek_kod": "3⃣⭕",
    },
    {
        "kaynak_url": "https://raw.githubusercontent.com/kadirsener1/livetv/dc73a3a52d0d5be4ba926d7b40a759fb9d5777a3/tv247tr.m3u",
        "kaynak_grup": "Spor Vavoo",
        "aranacak": "beIN SPORTS",
        "hedef_grup": "🟩◆  beIN SPORTS 📡",
        "hedef_logo": "https://raw.githubusercontent.com/ipmirti68/Logo/refs/heads/main/bein.png",
        "ek_kod": "4⃣⭕",
    },
    {
        "kaynak_url": "https://raw.githubusercontent.com/abdcev/lists/refs/heads/main/ad.m3u",
        "kaynak_grup": "",
        "aranacak": "beIN SPORTS",
        "hedef_grup": "🟩◆  beIN SPORTS 🖥",
        "hedef_logo": "",
        "ek_kod": "4⃣⭕",
    },
    {
        "kaynak_url": "https://raw.githubusercontent.com/abdcev/lists/refs/heads/main/ad.m3u",
        "kaynak_grup": "",
        "aranacak": " trt1, star tv, kanal d, show tv, atv, now, kanal 7, tv 8, 360 tv ",
        "hedef_grup": "🟨◆ ULUSALᵁᴴᴰ⭕",
        "hedef_logo": "",
        "ek_kod": "⭕",
    },
    {
        "kaynak_url": "https://raw.githubusercontent.com/dusikizim/Chery-/refs/heads/main/Atv1.m3u",
        "kaynak_grup": "",
        "aranacak": " trt 1, atv, show tv, kanal d, star, now, kanal 7, tv 8, trt1, 360 tv",
        "hedef_grup": "🟨◆ ULUSALᴴᴰ⭕",
        "hedef_logo": "",
        "ek_kod": "⭕",
    },
    {
        "kaynak_url": "",
        "kaynak_grup": "",
        "aranacak": "",
        "hedef_grup": "",
        "hedef_logo": "",
        "ek_kod": "⭕",
    },
    {
        "kaynak_url": "https://raw.githubusercontent.com/mzabidin80/OTT_Navigator_Indonesia_Korea_China_Movies.m3u/refs/heads/main/OTT_Navigator_V2_Indonesia_Korea_China_Movies_Knowledge.m3u",
        "kaynak_gruplar": ["🇰🇷 Korea | Drama","🇰🇷 Korea | Education","🇰🇷 Korea | Knowledge","🇰🇷 Korea | Movies","🇰🇷 Korea | Music"],
        "aranacak": "",
        "hedef_grup": "🟨◆ YABANCI 🇰🇷⭕",
        "hedef_logo": "https://upload.wikimedia.org/wikipedia/commons/0/09/Flag_of_South_Korea.svg",
        "ek_kod": "⭕",
    },
    {
        "kaynak_url": "https://raw.githubusercontent.com/PRoDi79/Deneme/refs/heads/main/ibb_cams.m3u",
        "kaynak_grup": "",
        "aranacak": "",
        "hedef_grup": "🟥🔹 CANLI KAMERA 📹",
        "hedef_logo": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcR5T3NdF79_dhto_TOONLAq3ntxhwHtsEz7F71X0cRIuZNwVo1YTXMHIcvj&s=10",
        "ek_kod": "⭕",
    },
]
def normalize(s):
    s = (s or "").lower().strip()
    cevir = {"ı":"i","İ":"i","ö":"o","ü":"u","ç":"c","ğ":"g","ş":"s"}
    s = "".join(cevir.get(c, c) for c in s)
    s = s.replace("|", " ").replace("-", " ").replace("_", " ")
    return re.sub(r"\s+", " ", s).strip()

SINEMA_WANTED_RAW = ["【entity-IMDb¦canonical_name=IMDb】 Top Rated","YERLI FILM","KEMAL SUNAL","KORKU","WESTERN","YeniEklenenler","2026","2025","2023 2024","2021 2022","2019 2020","2017 2018","2015 2016","2013 2014","2011 2012","2001 2010","ANIMASYON  COCUK","BOLLYWOOD"]
def norm_sinema(s):
    return re.sub(r'[^a-z0-9çğıöşü]+', '', (s or "").lower())
SINEMA_WANTED = {norm_sinema(x): x for x in SINEMA_WANTED_RAW}
SINEMA_EXCLUDED = [" adam sandler","clint eastwood","sylvester stallone"," jackie chan","nicolas cage"," steven seagal"," jason statham","seri","dizi","series","sezon","season","episode","bölüm","bolum","s01e","s02e","s03e"]
def sinema_excluded(text):
    t = " " + re.sub(r'[^a-z0-9çğıöşü]+', ' ', (text or "").lower()) + " "
    compact = (text or "").lower().replace(" ", "")
    for w in SINEMA_EXCLUDED:
        if w in ("s01e", "s02e", "s03e"):
            if w in compact: return True
        else:
            nw = re.sub(r'[^a-z0-9çğıöşü]+', ' ', w.lower()).strip()
            if f" {nw} " in t: return True
    return False
def sinema_fix_url(url):
    url = (url or "").strip().replace("?.mp4", "").replace("?ext=.mp4", "")
    if "vixolity.com/vs/" in url and url.endswith(".mp4"): url = url[:-4]
    return url

def grup_bul(rec):
    for l in rec:
        if l.startswith("#EXTINF:"):
            m = re.search(r'group-title="([^"]*)"', l)
            return m.group(1) if m else ""
    return ""
def kanal_adi(rec):
    for l in rec:
        if l.startswith("#EXTINF:"):
            ad = l.rsplit(",", 1)[-1].strip()
            if 'tvg-name="' in ad or 'group-title="' in ad:
                m = re.search(r'tvg-name="([^"]*)"', ad)
                if m: return m.group(1).strip()
            return ad
    return ""
def url_bul(rec):
    for l in rec:
        if l.strip().startswith(("http://", "https://")):
            return l.strip()
    return ""
def temiz_isim(ad):
    ad = (ad or "").lower().strip()
    for e in ["⭕ atom", "⭕", "atom"]:
        if ad.endswith(e): ad = ad[:-len(e)].strip()
    ad = re.split(r'\s*-\s*\d+\.?\s*bölüm', ad)[0]
    ad = re.split(r'\s*-\s*\d+\.?\s*bolum', ad)[0]
    ad = re.split(r'\s*-\s*\d{4}-\d{2}-\d{2}', ad)[0]
    return ad.strip().rstrip("-").strip()
def kayit_anahtari(rec, hedef_grup):
    g = (hedef_grup or "").upper()
    if "SERİ" in g or "SERI" in g:
        return url_bul(rec) or temiz_isim(kanal_adi(rec))
    return temiz_isim(kanal_adi(rec))
def grup_eslesiyor_mu(a, b):
    if not b: return True
    if not normalize(a): return False
    return normalize(a) == normalize(b)

def oku_m3u(p):
    if p.startswith("http"):
        req = urllib.request.Request(p, headers={"User-Agent": USER_AGENT, "Accept": "*/*", "Connection": "close"})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            metin = r.read().decode("utf-8-sig", errors="ignore")
    else:
        if not os.path.exists(p): raise FileNotFoundError(p)
        with open(p, "rb") as f:
            metin = f.read().decode("utf-8-sig", errors="ignore")
    newline = "\r\n" if "\r\n" in metin else "\n"
    birlesik = []
    for line in metin.splitlines():
        s = line.strip()
        if not s:
            continue
        if birlesik and birlesik[-1].startswith("#EXTINF:") and not s.startswith("#") and not s.startswith("http"):
            birlesik[-1] += " " + s
            continue
        birlesik.append(s)
    ilk = next((i for i, s in enumerate(birlesik) if s.startswith("#EXTINF:")), len(birlesik))
    baslik, govde = birlesik[:ilk], birlesik[ilk:]
    records, cur = [], []
    for line in govde:
        if line.startswith("#EXTINF:") and cur:
            records.append(cur); cur = []
        cur.append(line)
    if cur: records.append(cur)
    return baslik, records, newline

def epg_ismi_temizle(ad):
    a = (ad or "").replace("⭕", "").replace("3⃣", "").replace("4⃣", "").strip()
    if " | " in a:
        p = a.split(" | ")
        if any(x in p[0].lower() for x in ["sinewix", "film", "sinema"]):
            a = " - ".join(p[1:])
    a = re.sub(r"\(.*?\)|\[.*?\]", "", a)
    a = re.sub(r"\b(19|20)\d{2}\b", "", a)
    a = re.sub(r"\b(480p|720p|1080p|2160p|4k|hd|fhd|uhd|web-dl|webrip|bluray|brrip|cam|ts|tr|dub|altyazi|dublaj|turkce)\b", "", a, flags=re.I)
    a = re.sub(r"[-_.]+", " ", a)
    a = re.sub(r"\s+", " ", a).strip()
    return a.title() if a.isupper() or a.islower() else a

def hedefe_uyarla(rec, cfg):
    yeni_rec = list(rec)
    idx = next((i for i, x in enumerate(yeni_rec) if x.startswith("#EXTINF:")), None)
    if idx is None: return yeni_rec
    extinf = yeni_rec[idx]
    m = re.match(r"#EXTINF:(-?\d+)", extinf); sure = m.group(1) if m else "-1"
    ad = extinf.rsplit(",", 1)[-1].strip() if "," in extinf else ""
    if 'tvg-name="' in ad:
        mm = re.search(r'tvg-name="([^"]*)"', ad)
        if mm: ad = mm.group(1).strip()
    oz = dict(re.findall(r'([a-zA-Z0-9_\-]+)="([^"]*)"', extinf))
    eski = {k: oz.get(k, "") for k in ("tvg-id", "tvg-name", "tvg-rec", "catchup", "catchup-days")}
    cfg = dict(cfg)
    if cfg.get("_zorla_grup"):
        cfg["hedef_grup"] = cfg["_zorla_grup"]
        cfg["_sinema_tvg_type"] = True
    elif cfg.get("sinema_modu"):
        _g = grup_bul(rec).strip()
        _clean = SINEMA_WANTED.get(norm_sinema(_g), _g)
        _clean = re.sub(r"\s+", " ", _clean).strip()
        if "FILM" not in _clean.upper(): _clean = f"FILM | {_clean}"
        cfg["hedef_grup"] = f"🔲◆ {_clean} ⭕"
        cfg["_sinema_tvg_type"] = True
    if cfg.get("grup_onek"):
        _g = grup_bul(rec).strip()
        if _g and not ad.lower().startswith(_g.lower()):
            ad = f"{_g} - {ad}"
    if cfg.get("hedef_grup"):
        oz["group-title"] = cfg["hedef_grup"]
    if cfg.get("hedef_logo"):
        oz["tvg-logo"] = cfg["hedef_logo"]
    ek = (cfg.get("ek_kod") or "").strip()
    if ek and "=" not in ek and not ad.endswith(ek) and ek not in ad:
        ad = f"{ad} {ek}"
    hedef = (cfg.get("hedef_grup") or "").upper()
    is_film = bool(cfg.get("sinema_modu")) or "FILM" in hedef or "SİNEMA" in hedef
    if is_film and "SERİ" not in hedef:
        t = epg_ismi_temizle(ad)
        if t:
            ad = f"{t} {ek}".strip() if ek and ek not in t else t
            for k, v in eski.items():
                if v: oz[k] = v
                elif k in oz: del oz[k]
    else:
        if eski["tvg-name"]: oz["tvg-name"] = eski["tvg-name"]
        if eski["tvg-id"]: oz["tvg-id"] = eski["tvg-id"]
    if cfg.get("_sinema_tvg_type") and "tvg-type" not in oz:
        oz["tvg-type"] = "movie"
    oz_str = " ".join(f'{k}="{v}"' for k, v in oz.items())
    yeni_rec[idx] = f"#EXTINF:{sure} {oz_str},{ad}"
    if cfg.get("sinema_modu"):
        for i, l in enumerate(yeni_rec):
            if l.strip().startswith(("http://", "https://")):
                yeni_rec[i] = sinema_fix_url(l.strip())
    return yeni_rec

def aranacak_parcala(raw):
    s = (raw or "").strip()
    if not s: return []
    s_low = re.sub(r"\btr\s*:\s*", "", s.lower())
    s_low = s_low.replace("kanal 7. tv", "kanal 7, tv").replace("kanal 7.tv", "kanal 7, tv")
    for ik in ["kanal d","kanal 7","show tv","star tv","beyaz tv","tv 8","tv 8.5","a2 tv","trt 1","bein sports","bein sport","s sport"]:
        if ik in s_low: s_low = s_low.replace(ik, ik.replace(" ", "_"))
    par = re.split(r"[,;|\n]+", s_low) if any(x in s_low for x in [",", ";", "|", "\n"]) else [s_low]
    out = []
    for p in par:
        p = normalize(p.strip().replace("_", " ")).replace("sports", "sport")
        p = re.sub(r"^tr[:\s]+", "", p).strip()
        if p: out.append(p)
    return out

def kanal_kok(ad_n):
    a = re.sub(r"^tr[:\s\-]+", "", (ad_n or "").strip())
    a = re.sub(r"^tr\s+", "", a).replace("sports", "sport")
    a = re.sub(r"\s*-\s*mahsun.*$|\s+mahsun.*$|\s*-\s*atom.*$|\s+atom.*$", "", a)
    a = re.sub(r"\s+(hd|hq|fhd|uhd|4k)\b.*$", "", a)
    a = re.sub(r"\s+\[yedek\].*$|\s+yedek$", "", a)
    return a.strip()

def kaynak_sec(records, cfg):
    liste = aranacak_parcala(cfg.get("aranacak", ""))
    kg = (cfg.get("kaynak_grup", "") or "").strip()
    kgs = cfg.get("kaynak_gruplar", []) or []
    kgs_n = [norm_sinema(g) if cfg.get("sinema_modu") else normalize(g) for g in kgs if g.strip()]
    kalan_grup = cfg.get("kalan_grup", "")
    out = []
    for r in records:
        g, ad = grup_bul(r), kanal_adi(r)
        if "bilgilendirme" in ad.lower() or not url_bul(r):
            continue
        if cfg.get("sinema_modu") and kalan_grup:
            if norm_sinema(g) not in kgs_n or sinema_excluded(g) or sinema_excluded(ad):
                cfg2 = dict(cfg); cfg2["_zorla_grup"] = kalan_grup
                out.append(hedefe_uyarla(r, cfg2))
                continue
        elif kgs_n:
            _n = norm_sinema(g) if cfg.get("sinema_modu") else normalize(g)
            if _n not in kgs_n: continue
        elif kg and not grup_eslesiyor_mu(g, kg):
            continue
        if cfg.get("sinema_modu") and (sinema_excluded(g) or sinema_excluded(ad)):
            continue
        if liste:
            kok = kanal_kok(normalize(ad))
            if not any(kok == a or kok.replace(" ", "") == a.replace(" ", "")
                       or f" {a} " in f" {kok} " for a in liste):
                continue
        out.append(hedefe_uyarla(r, cfg))
    return out
RENK_SIRASI = ["🟨","🟩","⬛","🔲","🟥","🟪","🟦","🟧","⬜","🟫"]
FILM_RENKLERI = ("🔲", "⬛")
RENK_YAZIM_SIRASI = ["🟨","🟩","🟦","🟧","🟫","🟥","🟪","⬜","⬛","⏹","🔲","🩷"]
def renk_kodu(grup):
    g = (grup or "").strip()
    if not g: return ""
    for r in RENK_SIRASI:
        if g.startswith(r): return r
    if "◆" in g: return g.split("◆")[0].strip()
    return g.split()[0] if g.split() else ""
def _blok_bitis(records, renkler):
    bas = None
    for i, r in enumerate(records):
        rk = renk_kodu(grup_bul(r))
        if bas is None:
            if rk in renkler: bas = i
        elif rk not in renkler:
            return i - 1
    return bas if bas is None else len(records) - 1
def renk_kutu_bitis(records, hedef_grup):
    rk = renk_kodu(hedef_grup)
    if not rk: return None
    return _blok_bitis(records, FILM_RENKLERI if rk in FILM_RENKLERI else (rk,))

def listeyi_topla(records):
    grup_sira, grup_renk = {}, {}
    for i, r in enumerate(records):
        g = grup_bul(r)
        if g not in grup_sira:
            grup_sira[g] = i
            grup_renk[g] = renk_kodu(g)
    def anahtar(g):
        rk = grup_renk.get(g, "")
        sira = RENK_YAZIM_SIRASI.index(rk) if rk in RENK_YAZIM_SIRASI else 99
        return (sira, grup_sira.get(g, 0))
    sirali = sorted(grup_sira.keys(), key=anahtar)
    idx = {g: i for i, g in enumerate(sirali)}
    return sorted(records, key=lambda r: idx.get(grup_bul(r), 999))

def grubu_birlestir(hedef_records, secilen, hedef_grup):
    gelen = OrderedDict()
    for r in secilen:
        k = kayit_anahtari(r, hedef_grup)
        if k: gelen[k] = r
    yeni, gor, son_idx = [], set(), None
    for r in hedef_records:
        if grup_bul(r) != hedef_grup:
            yeni.append(r); continue
        k = kayit_anahtari(r, hedef_grup)
        if k in gelen:
            yeni.append(gelen[k]); gor.add(k)
        else:
            yeni.append(r)
        son_idx = len(yeni) - 1
    eklenecek = [r for k, r in gelen.items() if k not in gor]
    if eklenecek:
        if son_idx is not None:
            yeni = yeni[:son_idx + 1] + eklenecek + yeni[son_idx + 1:]
        else:
            bitis = renk_kutu_bitis(yeni, hedef_grup)
            if bitis is None:
                yeni.extend(eklenecek)
            else:
                yeni = yeni[:bitis + 1] + eklenecek + yeni[bitis + 1:]
    print(f"    {hedef_grup}: gelen={len(gelen)} revize={len(gor)} yeni={len(eklenecek)}")
    return yeni

def main():
    print("=" * 55)
    print(" MIRTI68 AKTARICI - SERI FILMLER DAHIL")
    print("=" * 55)
    baslik, records, newline = oku_m3u(HEDEF_DOSYA)
    eski_sayi = len(records)
    print(f"[BILGI] Baslangic: {eski_sayi} kanal")
    for no, cfg in enumerate(AKTARIMLAR, 1):
        url = (cfg.get("kaynak_url") or "").strip()
        if not url:
            continue
        print(f"\n[{no}] {url[:80]}")
        try:
            _, kaynak_records, _ = oku_m3u(url)
        except Exception as e:
            print(f"  [HATA] kaynak okunamadi: {e}")
            continue
        secilen = kaynak_sec(kaynak_records, cfg)
        print(f"  Kaynak: {len(kaynak_records)} | Secilen: {len(secilen)}")
        if not secilen:
            continue
        gruplar = OrderedDict()
        for r in secilen:
            gruplar.setdefault(grup_bul(r), []).append(r)
        for hedef_grup, liste in gruplar.items():
            if hedef_grup:
                records = grubu_birlestir(records, liste, hedef_grup)
    records = listeyi_topla(records)
    print(f"\n[BILGI] Bitis: {eski_sayi} -> {len(records)} kanal")
    if len(records) < eski_sayi:
        print("❌ Kanal azaldi, DOSYAYA DOKUNULMADI")
        return
    shutil.copy2(HEDEF_DOSYA, HEDEF_DOSYA + ".bak")
    with open(HEDEF_DOSYA, "w", encoding="utf-8", newline="") as f:
        for s in baslik:
            f.write(s + newline)
        for rec in records:
            for s in rec:
                f.write(s + newline)
    print(f"✅ {HEDEF_DOSYA} yazildi")

if __name__ == "__main__":
    main()

