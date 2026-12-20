# MIRTI68 - TEK AKTARICI - TAM DUZELTILMIS HALI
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
    cevir = {"ı":"i","İ":"i","i":"i","ö":"o","Ö":"o","ü":"u","Ü":"u","ç":"c","Ç":"c","ğ":"g","Ğ":"g","ş":"s","Ş":"s"}
    s = "".join(cevir.get(c,c) for c in s)
    s = s.replace("|"," ").replace("-"," ").replace("_"," ")
    s = re.sub(r"\s+"," ",s).strip()
    return s

SINEMA_WANTED_RAW = ["IMDb Top Rated","YERLI FILM","KEMAL SUNAL","KORKU","WESTERN","YeniEklenenler","2026","2025","2023 2024","2021 2022","2019 2020","2017 2018","2015 2016","2013 2014","2011 2012","2001 2010","ANIMASYON  COCUK","BOLLYWOOD"]
def norm_sinema(s):
    return re.sub(r'[^a-z0-9çğıöşü]+','',(s or "").lower())
SINEMA_WANTED = {norm_sinema(x): x for x in SINEMA_WANTED_RAW}
SINEMA_EXCLUDED = [" adam sandler","clint eastwood","sylvester stallone"," jackie chan","nicolas cage"," steven seagal"," jason statham","seri","dizi","series","sezon","season","episode","bölüm","bolum","s01e","s02e","s03e"]
def sinema_excluded(text):
    t = " " + re.sub(r'[^a-z0-9çğıöşü]+',' ',(text or "").lower()) + " "
    compact = (text or "").lower().replace(" ","")
    for w in SINEMA_EXCLUDED:
        if w in ("s01e","s02e","s03e"):
            if w in compact: return True
        else:
            nw = re.sub(r'[^a-z0-9çğıöşü]+',' ',w.lower()).strip()
            if f" {nw} " in t: return True
    return False
def sinema_fix_url(url):
    url = (url or "").strip().replace("?.mp4","").replace("?ext=.mp4","")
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
            ad = l.rsplit(",",1)[-1].strip()
            if 'tvg-name="' in ad or 'group-title="' in ad or ('"' in ad and 'tvg-' in ad):
                m = re.search(r'tvg-name="([^"]*)"', ad)
                if m: return m.group(1).strip()
                ad = re.sub(r'.*group-title="[^"]*",','',ad).strip()
                ad = ad.split('"')[-1].strip()
            return ad
    return ""
def temiz_isim(ad):
    ad = (ad or "").lower().strip()
    for e in ["⭕ atom","⭕","atom"]:
        if ad.endswith(e): ad = ad[:-len(e)].strip()
    ad = re.split(r'\s*-\s*\d+\.?\s*bölüm', ad)[0]
    ad = re.split(r'\s*-\s*\d+\.?\s*bolum', ad)[0]
    ad = re.split(r'\s*-\s*\d{4}-\d{2}-\d{2}', ad)[0]
    return ad.strip().rstrip("-").strip()
def grup_baslangici(g):
    g = (g or "").strip()
    if not g: return ""
    if "◆" in g: return g[:g.find("◆")+1].strip()
    return g.split()[0] if g.split() else ""
def grup_eslesiyor_mu(a,b):
    if not b: return True
    if not normalize(a): return False
    return normalize(a)==normalize(b)

def oku_m3u(p):
    if p.startswith("http"):
        req = urllib.request.Request(p, headers={"User-Agent":USER_AGENT,"Accept":"*/*","Connection":"close"})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r: metin = r.read().decode("utf-8-sig", errors="ignore")
    else:
        if not os.path.exists(p): raise FileNotFoundError(p)
        with open(p,"rb") as f: metin = f.read().decode("utf-8-sig", errors="ignore")
    newline = "\r\n" if "\r\n" in metin else "\n"
    satirlar = metin.splitlines()
    birlesik = []
    for line in satirlar:
        s = line.strip()
        if not s:
            continue
        if birlesik and birlesik[-1].startswith("#EXTINF:") and not s.startswith("#EXTINF:") and not s.startswith("http") and not s.startswith("#"):
            birlesik[-1] += " " + s
            continue
        birlesik.append(s)
    satirlar = birlesik
    ilk = next((i for i,s in enumerate(satirlar) if s.startswith("#EXTINF:")), len(satirlar))
    baslik, govde = satirlar[:ilk], satirlar[ilk:]
    records, cur = [], []
    for line in govde:
        if line.startswith("#EXTINF:") and cur: records.append(cur); cur=[]
        cur.append(line)
    if cur: records.append(cur)
    return baslik, records, newline, "utf-8"

def epg_ismi_temizle(ad):
    a = (ad or "").replace("⭕","").replace("3⃣","").replace("4⃣","").strip()
    if " | " in a:
        p = a.split(" | ")
        if any(x in p[0].lower() for x in ["sinewix","film","sinema"]):
            a = " - ".join(p[1:])
    a = re.sub(r"\(.*?\)|\[.*?\]", "", a)
    a = re.sub(r"\b(19|20)\d{2}\b", "", a)
    a = re.sub(r"\b(480p|720p|1080p|2160p|4k|hd|fhd|uhd|web-dl|webrip|bluray|brrip|cam|ts|tr|dub|altyazi|dublaj|turkce)\b", "", a, flags=re.I)
    a = re.sub(r"[-_.]+", " ", a)
    a = re.sub(r"\s+", " ", a).strip()
    return a.title() if a.isupper() or a.islower() else a

def hedefe_uyarla(rec,cfg):
    yeni_rec = list(rec)
    idx = next((i for i,x in enumerate(yeni_rec) if x.startswith("#EXTINF:")), None)
    if idx is None: return yeni_rec
    extinf = yeni_rec[idx]
    m = re.match(r"#EXTINF:(-?\d+)", extinf); sure = m.group(1) if m else "-1"
    ad = extinf.rsplit(",",1)[-1].strip() if "," in extinf else ""
    if 'tvg-name="' in ad:
        mm = re.search(r'tvg-name="([^"]*)"', ad)
        if mm: ad = mm.group(1).strip()
    oz = {}
    for k,v in re.findall(r'([a-zA-Z0-9_\-]+)="([^"]*)"', extinf): oz[k]=v
    eski_tvg_id = oz.get("tvg-id","")
    eski_tvg_name = oz.get("tvg-name","")
    eski_rec = oz.get("tvg-rec","")
    eski_catchup = oz.get("catchup","")
    eski_catchup_days = oz.get("catchup-days","")
    if cfg.get("sinema_modu"):
        _g = grup_bul(rec).strip()
        _clean = SINEMA_WANTED.get(norm_sinema(_g), _g)
        _clean = re.sub(r"\s+"," ",_clean).strip()
        if "FILM" not in _clean.upper(): _clean = f"FILM | {_clean}"
        cfg = dict(cfg); cfg["hedef_grup"] = f"🔲◆ {_clean} ⭕"; cfg["_sinema_tvg_type"]=True
    if cfg.get("grup_onek"):
        _g = grup_bul(rec).strip()
        if _g and not ad.lower().startswith(_g.lower()): ad = f"{_g} - {ad}"
    if cfg.get("hedef_grup"): oz["group-title"]=cfg["hedef_grup"]
    logo = cfg.get("hedef_logo","")
    if logo: oz["tvg-logo"]=logo
    ek = (cfg.get("ek_kod") or "").strip()
    if ek and "=" not in ek and not ad.endswith(ek) and ek not in ad: ad = f"{ad} {ek}"
    is_film = bool(cfg.get("sinema_modu")) or ("FILM" in (cfg.get("hedef_grup") or "").upper()) or ("SİNEMA" in (cfg.get("hedef_grup") or "").upper())
    if is_film:
        t = epg_ismi_temizle(ad)
        if t:
            ad = f"{t} {ek}".strip() if ek not in t else t
            if eski_tvg_name: oz["tvg-name"] = eski_tvg_name
            elif "tvg-name" in oz: del oz["tvg-name"]
            if eski_tvg_id: oz["tvg-id"] = eski_tvg_id
            elif "tvg-id" in oz: del oz["tvg-id"]
            if eski_rec: oz["tvg-rec"] = eski_rec
            elif "tvg-rec" in oz: del oz["tvg-rec"]
            if eski_catchup: oz["catchup"] = eski_catchup
            elif "catchup" in oz: del oz["catchup"]
            if eski_catchup_days: oz["catchup-days"] = eski_catchup_days
            elif "catchup-days" in oz: del oz["catchup-days"]
    else:
        if eski_tvg_name: oz["tvg-name"] = eski_tvg_name
        if eski_tvg_id: oz["tvg-id"] = eski_tvg_id
    if cfg.get("_sinema_tvg_type") and "tvg-type" not in oz: oz["tvg-type"]="movie"
    oz_str = " ".join(f'{k}="{v}"' for k,v in oz.items())
    yeni_rec[idx] = f"#EXTINF:{sure} {oz_str},{ad}"
    if cfg.get("sinema_modu"):
        for i,l in enumerate(yeni_rec):
            if l.strip().startswith(("http://","https://")): yeni_rec[i]=sinema_fix_url(l.strip())
    return yeni_rec

def aranacak_parcala(raw):
    s = (raw or "").strip()
    if not s: return []
    s_low = s.lower()
    s_low = re.sub(r"\btr\s*:\s*", "", s_low)
    s_low = s_low.replace("kanal 7. tv", "kanal 7, tv")
    s_low = s_low.replace("kanal 7.tv", "kanal 7, tv")
    for ik in ["kanal d","kanal 7","show tv","star tv","beyaz tv","tv 8","tv 8.5","a2 tv","trt 1","bein sports","bein sport","s sport"]:
        if ik in s_low: s_low = s_low.replace(ik, ik.replace(" ","_"))
    if any(x in s_low for x in [",",";","|","\n"]):
        par = re.split(r"[,;|\n]+", s_low)
    else:
        par = [s_low]
    out = []
    for p in par:
        p = normalize(p.strip().replace("_"," "))
        if p:
            p = p.replace("sports","sport")
            p = re.sub(r"^tr[:\s]+","",p).strip()
            if p: out.append(p)
    return out

def kanal_kok(ad_n):
    a = (ad_n or "").strip()
    a = re.sub(r"^tr[:\s\-]+","",a)
    a = re.sub(r"^tr\s+","",a)
    a = a.replace("sports","sport")
    a = re.sub(r"\s*-\s*mahsun.*$","",a)
    a = re.sub(r"\s+mahsun.*$","",a)
    a = re.sub(r"\s*-\s*atom.*$","",a)
    a = re.sub(r"\s+atom.*$","",a)
    a = re.sub(r"\s+(hd|hq|fhd|uhd|4k)\b.*$","",a)
    a = re.sub(r"\s+\[yedek\].*$","",a)
    a = re.sub(r"\s+yedek$","",a)
    return a.strip()

def kaynak_sec(records,cfg):
    liste = aranacak_parcala(cfg.get("aranacak",""))
    kg = (cfg.get("kaynak_grup","") or "").strip()
    kgs = cfg.get("kaynak_gruplar",[]) or []
    if cfg.get("sinema_modu"): kgs_n=[norm_sinema(g) for g in kgs if g.strip()]
    else: kgs_n=[normalize(g) for g in kgs if g.strip()]
    out=[]
    for r in records:
        g=grup_bul(r)
        if kgs_n:
            _n = norm_sinema(g) if cfg.get("sinema_modu") else normalize(g)
            if _n not in kgs_n: continue
        elif kg and not grup_eslesiyor_mu(g,kg): continue
        if cfg.get("sinema_modu") and (sinema_excluded(g) or sinema_excluded(kanal_adi(r))): continue
        if liste:
            kok = kanal_kok(normalize(kanal_adi(r)))
            kok_nospace = kok.replace(" ","")
            ok=False
            for ana in liste:
                ana_nospace = ana.replace(" ","")
                if kok == ana or kok_nospace == ana_nospace:
                    ok=True; break
                if f" {ana} " in f" {kok} ":
                    ok=True; break
            if not ok: continue
        if "bilgilendirme" in kanal_adi(r).lower(): continue
        out.append(hedefe_uyarla(r,cfg))
    return out

# --- RENK KUTUSU MANTIĞI (DÜZELTİLDİ) ---
RENK_SIRASI = ["🟨","🟩","⬛","🔲","🟥","🟪","🟦","🟧","⬜","🟫"]
FILM_RENKLERI = ("🔲","⬛")
# Yazım sırası: sarı en üst, yeşil hemen altı, film en sonda
RENK_YAZIM_SIRASI = ["🟨","🟩","🟦","🟧","🟫","🟥","🟪","⬜","⬛","⏹","🔲","🩷"]
def renk_kodu(grup):
    g = (grup or "").strip()
    if not g: return ""
    for r in RENK_SIRASI:
        if g.startswith(r): return r
    if "◆" in g:
        return g.split("◆")[0].strip()
    return g.split()[0] if g.split() else ""

def _blok_bitis(records, renkler):
    if isinstance(renkler, str): renkler = (renkler,)
    bas = None
    for i, r in enumerate(records):
        rk = renk_kodu(grup_bul(r))
        if bas is None:
            if rk in renkler:
                bas = i
        else:
            if rk not in renkler:
                return i - 1
    return bas if bas is None else len(records) - 1

def renk_kutu_bitis(records, hedef_grup):
    rk = renk_kodu(hedef_grup)
    if not rk: return None
    if rk in FILM_RENKLERI:
        return film_blok_bitis(records)
    return _blok_bitis(records, rk)

def film_blok_bitis(records):
    return _blok_bitis(records, FILM_RENKLERI)

def listeyi_topla(records):
    grup_sira = {}
    grup_renk = {}
    for i, r in enumerate(records):
        g = grup_bul(r)
        if g not in grup_sira:
            grup_sira[g] = i
            grup_renk[g] = renk_kodu(g)
    def grup_anahtar(g):
        rk = grup_renk.get(g, "")
        try:
            sira = RENK_YAZIM_SIRASI.index(rk)
        except ValueError:
            sira = 99
        return (sira, grup_sira.get(g, 0))
    sirali_gruplar = sorted(grup_sira.keys(), key=grup_anahtar)
    sira_index = {g: i for i, g in enumerate(sirali_gruplar)}
    return sorted(records, key=lambda r: sira_index.get(grup_bul(r), 999))

def grubu_birlestir(hedef_records, secilen, hedef_grup):
    gelen={}
    for r in secilen:
        isim=temiz_isim(kanal_adi(r))
        if isim: gelen[isim]=r
    yeni=[]; gor=set(); son=None
    grup_var = False
    ilk_idx = next((i for i, r in enumerate(hedef_records) if grup_bul(r)==hedef_grup), None)
    if ilk_idx is not None:
        j = ilk_idx
        while j < len(hedef_records) and grup_bul(hedef_records[j])==hedef_grup:
            j += 1
        son = j
        son = None
    for r in hedef_records:
        if grup_bul(r)!=hedef_grup:
            yeni.append(r); continue
        grup_var = True
        isim=temiz_isim(kanal_adi(r))
        if isim in gelen: yeni.append(gelen[isim]); gor.add(isim); print(f"    [REVİZE] {kanal_adi(r)}")
        else: yeni.append(r); print(f"    [KORUNDU] {kanal_adi(r)}")
        if son is None:
            pass
    if grup_var:
        ilk = next((i for i, r in enumerate(yeni) if grup_bul(r)==hedef_grup), None)
        if ilk is not None:
            j = ilk
            while j < len(yeni) and grup_bul(yeni[j])==hedef_grup:
                j += 1
            son = j
    ek=[]
    for isim,rec in gelen.items():
        if isim not in gor: ek.append(rec); print(f"    [EKLENDİ] {kanal_adi(rec)}")
    if not ek:
        return yeni
    if son is not None:
        yeni[son:son]=ek
        return yeni
    rk = renk_kodu(hedef_grup)
    if rk in FILM_RENKLERI:
        bitis = film_blok_bitis(yeni)
        if bitis is not None:
            yeni[bitis+1:bitis+1]=ek
            print(f"    [YENİ GRUP] {hedef_grup} -> FİLM/SİNEMA bloğunun sonuna")
            return yeni
        yeni.extend(ek)
        print(f"    [YENİ GRUP] {hedef_grup} -> en sona (film bloğu yok)")
        return yeni
    bitis = renk_kutu_bitis(yeni, hedef_grup)
    if bitis is not None:
        yeni[bitis+1:bitis+1]=ek
        print(f"    [YENİ GRUP] {hedef_grup} -> {rk} kutusunun altına")
        return yeni
    yeni.extend(ek)
    print(f"    [YENİ GRUP] {hedef_grup} -> en sona (aynı renk kutu yok)")
    return yeni

def tam_grup_bitis(hedef_records, hedef_grup):
    idx=[i for i,r in enumerate(hedef_records) if grup_bul(r)==hedef_grup]
    return max(idx) if idx else None

def sari_bitis(hedef_records):
    return _blok_bitis(hedef_records, "🟨")

def main():
    if not os.path.exists(HEDEF_DOSYA):
        print(f"[HATA] {HEDEF_DOSYA} bulunamadı!"); return
    print("\n====================================\n MIRTI68 - TEK AKTARICI BAŞLADI\n HATALI URL ATLANACAK\n====================================")
    try: baslik, hedef_records, newline, enc = oku_m3u(HEDEF_DOSYA)
    except Exception as e: print(f"[HATA] Hedef dosya okunamadı: {e}"); return
    hedef_records = listeyi_topla(hedef_records)
    basarili = hatali = eklenen_toplam = 0
    hatali_list = []
    def hata_ekle(cfg, sebep):
        hatali_list.append({"hedef_grup": cfg.get("hedef_grup", "?"), "kaynak_grup": cfg.get("kaynak_grup", ""), "url": cfg.get("kaynak_url", "").split("?")[0], "sebep": str(sebep)})
    for sira, cfg in enumerate(AKTARIMLAR, 1):
        url = (cfg.get("kaynak_url") or "").strip()
        print(f"\n[{sira}/{len(AKTARIMLAR)}] KAYNAK:\n{url.split('?')[0] if url else '(BOŞ)'} \nHEDEF GRUP: {cfg.get('hedef_grup')}")
        if cfg.get("kaynak_grup"): print(f"ARANAN KAYNAK GRUP: {cfg['kaynak_grup']}")
        if not url:
            print(" [ATLANDI] Boş kaynak_url")
            hatali += 1
            hata_ekle(cfg, "Boş kaynak_url")
            continue
        try:
            _, kaynak_records, _, _ = oku_m3u(url)
        except Exception as e:
            print(f" [ATLANDI] Kaynak okunamadı: {e}")
            hatali += 1
            hata_ekle(cfg, e)
            continue
        if not kaynak_records:
            print(" [ATLANDI] Boş kaynak")
            hatali += 1
            hata_ekle(cfg, "Kaynakta M3U kaydı bulunamadı")
            continue
        try:
            secilen = kaynak_sec(kaynak_records, cfg)
        except Exception as e:
            print(f" [ATLANDI] Filtre hatası: {e}")
            hatali += 1
            hata_ekle(cfg, e)
            continue
        if not secilen:
            print(" [ATLANDI] Eşleşen kayıt yok")
            hatali += 1
            hata_ekle(cfg, "Eşleşen kayıt yok")
            continue
        if cfg.get("sinema_modu"):
            gruplu = {}
            for r in secilen:
                g = grup_bul(r)
                gruplu.setdefault(g, []).append(r)
            for g, liste in gruplu.items():
                hedef_records = grubu_birlestir(hedef_records, liste, g)
                eklenen_toplam += len(liste)
        else:
            hedef_grup = cfg.get("hedef_grup", "")
            if not hedef_grup:
                print(" [ATLANDI] hedef_grup boş")
                hatali += 1
                hata_ekle(cfg, "hedef_grup boş")
                continue
            hedef_records = grubu_birlestir(hedef_records, secilen, hedef_grup)
            eklenen_toplam += len(secilen)
        basarili += 1
        print(f" [OK] {len(secilen)} kayıt işlendi")
    hedef_records = listeyi_topla(hedef_records)
    try:
        if os.path.exists(HEDEF_DOSYA):
            shutil.copyfile(HEDEF_DOSYA, HEDEF_DOSYA + ".bak")
        with open(HEDEF_DOSYA, "w", encoding="utf-8", newline="") as f:
            for h in baslik:
                f.write(h + newline)
            for rec in hedef_records:
                for l in rec:
                    f.write(l + newline)
        print(f"\n====================================\nBİTTİ | Başarılı kaynak: {basarili} | Hatalı: {hatali} | İşlenen: {eklenen_toplam}\nDosya: {HEDEF_DOSYA} (yedek: {HEDEF_DOSYA}.bak)\n====================================")
        if hatali_list:
            print("\nHATALI LİSTE:")
            for h in hatali_list:
                print(f" - {h['hedef_grup']} | {h['url']} | {h['sebep']}")
    except Exception as e:
        print(f"[HATA] Dosya yazılamadı: {e}")

if __name__ == "__main__":
    main()
