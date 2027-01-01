import json, os, re, time
from playwright.sync_api import sync_playwright

EPG="https://raw.githubusercontent.com/ipmirti68/epg/refs/heads/main/epg.xml"
# grup isimleri aynen seninkiler
G_ULUSAL="🟨◆  ULUSAL"; G_SPOR="🟩◆ SPOR 🏟"; G_BEIN="🟩◆  beIN SPORTS 🖥"
G_SSPOR="🟩◆  S | TABii |TİVİBU SPOR ⚽"; G_HABER="🟦◆ HABER 📰"; G_YEREL="🟧◆  YEREL 🏘"
G_AVRUPA="🟫◆  AVRUPA 🇪🇺"; G_BELGESEL="🟫◆  BELGESEL 🏔"; G_COCUK="🟥◆ ÇOCUK 🧒"; G_DINI="⬜◆ DİNİ 🤲"

# ad: (gosterim, tvg-id, logo-slug, grup)
MAP={
 "atv":("ATV","atv","atv",G_ULUSAL),"atv2":("ATV 2","atv","atv",G_ULUSAL),
 "now":("NOW TV","nowtv","now-tv",G_ULUSAL),"now2":("NOW TV 2","nowtv","now-tv",G_ULUSAL),
 "cnn":("CNN TÜRK","cnnturk","cnn-turk",G_HABER),"szc":("SÖZCÜ TV","sozcutv","sozcu-tv",G_HABER),
 "akit":("AKİT TV","akittv","akit-tv",G_HABER),
 "discovery":("DISCOVERY CHANNEL","discoverychannel","discovery-channel",G_BELGESEL),
 "id":("ID","id","investigation-discovery",G_BELGESEL),
 "natgeo":("NATIONAL GEOGRAPHIC","natgeo","national-geographic",G_BELGESEL),
 "natgeowild":("NAT GEO WILD","natgeowild","nat-geo-wild",G_BELGESEL),
 "lovenature":("LOVE NATURE","lovenature","love-nature",G_BELGESEL),
 "bbcearth":("BBC EARTH","bbcearth","bbc-earth",G_BELGESEL),
 "viasathistory":("VIASAT HISTORY","viasathistory","viasat-history",G_BELGESEL),
 "specialboxbelgesel":("SPECIALBOX BELGESEL","specialboxbelgesel","specialbox-belgesel",G_BELGESEL),
 "tarihtv":("TARİH TV","tarihtv","tarih-tv",G_BELGESEL),
 "yabantv":("YABAN TV","yabantv","yaban-tv",G_BELGESEL),
 "koytv":("KÖY TV","koytv","koy-tv",G_YEREL),
 "davinci":("DA VINCI","davinci","da-vinci",G_COCUK),
 "anigo":("ANİGO","anigo","anigo",G_COCUK),
 "smartcocuk":("SMART ÇOCUK","smartcocuk","smart-cocuk",G_COCUK),
 "redboxani1":("REDBOX ANİ 1","redboxani1","redbox-ani",G_COCUK),
 "eurosport1":("EUROSPORT 1","eurosport1","eurosport-1",G_SPOR),
 "eurosport2":("EUROSPORT 2","eurosport2","eurosport-2",G_SPOR),
}
def bilgi(ad):
    k=ad.lower()
    if k in MAP: return MAP[k]
    if k.startswith("bein"): return (k.upper(),"beinsports1","bein-sports-1",G_BEIN)
    if k.startswith("ssport"): return (k.upper(),"ssport1" if k.startswith("ssport1") else "ssport2","s-sport-1" if k.startswith("ssport1") else "s-sport-2",G_SSPOR)
    if any(x in k for x in ["diyanet","semerkand","lalegul","rehber"]): return (k.upper(),k,k,G_DINI)
    if "belgesel" in k: return (k.upper(),k,k,G_BELGESEL)
    if "cocuk" in k: return (k.upper(),k,k,G_COCUK)
    return (k.upper(),k,k,G_ULUSAL)

def m3u_olustur(kanallar, dosya="aktif.m3u"):
    sira=[G_ULUSAL,G_BEIN,G_SSPOR,G_SPOR,G_HABER,G_YEREL,G_AVRUPA,G_BELGESEL,G_COCUK,G_DINI]
    rows=[]
    for ad,linkler in kanallar.items():
        if not linkler: continue
        isim,tvg,logo,grup=bilgi(ad)
        rows.append((sira.index(grup) if grup in sira else 99,isim,grup,tvg,logo,linkler[0]))
    rows.sort()
    with open(dosya,"w",encoding="utf-8") as f:
        f.write(f'#EXTM3U url-tvg="{EPG}" x-tvg-url="{EPG}"\n')
        for _,isim,grup,tvg,logo,url in rows:
            f.write(f'#EXTINF:-1 tvg-id="{tvg}" tvg-name="{isim}" tvg-logo="https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/{logo}-tr.png" group-title="{grup}",{isim}\n{url}\n')
    print(f"[✓] {dosya} olustu: {len(rows)} kanal -> {os.path.abspath(dosya)}")

def dosya_adi_temizle(ad):
    return re.sub(r'[\\/:*?"<>|]+',"_",ad).strip("._ ") or "yayin"
def json_yukle(yol="channels.json"):
    if os.path.exists(yol):
        try:
            v=json.load(open(yol,encoding="utf-8"))
            return v if isinstance(v,dict) else {}
        except Exception: pass
    return {}
def json_kaydet(v,yol="channels.json"):
    json.dump(v,open(yol,"w",encoding="utf-8"),ensure_ascii=False,indent=4)

def yayin_yakala_ve_kaydet(hedefler,cikti_klasoru="vavoo",maks=15):
    os.makedirs(cikti_klasoru,exist_ok=True)
    tum=json_yukle()
    print(f"[*] Mevcut channels.json: {len(tum)} kanal")
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=["--no-sandbox","--disable-dev-shm-usage","--disable-gpu"])
        ctx=browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0 Safari/537.36",viewport={"width":1280,"height":720})
        ctx.route("**/*",lambda r: r.abort() if r.request.resource_type in {"image","media","font","stylesheet"} else r.continue_())
        for idx,kayit in enumerate(hedefler,1):
            ad=kayit["ad"]; bulunan=[]; gorulen=set()
            page=ctx.new_page(); page.set_default_timeout(15000)
            def dinle(resp,ad=ad,bulunan=bulunan,gorulen=gorulen):
                u=resp.url
                if any(x in u for x in [".m3u8",".mpd","chunklist"]) and not u.endswith(".ts") and u not in gorulen:
                    gorulen.add(u); bulunan.append(u); print(f"[+] ({ad}) {u}")
            page.on("response",dinle); bas=time.time()
            try:
                print(f"[*] ({idx}/{len(hedefler)}) {ad}")
                page.goto(kayit["url"],timeout=20000,wait_until="domcontentloaded")
                while time.time()-bas<maks:
                    if bulunan: page.wait_for_timeout(800); break
                    page.wait_for_timeout(250)
            except Exception as e: print(f"[!] {ad}: {e}")
            finally: page.close()
            if bulunan:
                temiz=dosya_adi_temizle(ad); tum[temiz]=bulunan; json_kaydet(tum)
                for no,link in enumerate(bulunan,1):
                    ek="" if len(bulunan)==1 else f"_{no}"
                    open(os.path.join(cikti_klasoru,f"{temiz}{ek}.m3u8"),"w").write(f"#EXTM3U\n#EXT-X-VERSION:3\n#EXT-X-STREAM-INF:BANDWIDTH=8000000\n{link}\n")
                print(f"[✓] {temiz} guncellendi")
            else:
                print(f"[-] {ad} bulunamadi, eski kayit korundu")
        browser.close()
    m3u_olustur(tum)   # <-- YENI: channels.json'dan gruplu aktif.m3u
    print(f"\n[✓] Bitti. {len(tum)} kanal channels.json + aktif.m3u")

if __name__=="__main__":
    ADLAR="beingurme beiniz atv atv2 now now2 cnn szc akit discovery id natgeo natgeowild lovenature bbcearth viasathistory specialboxbelgesel tarihtv yabantv koytv ssport1 ssport1y0 ssport1y1 ssport1y2 ssport1y3 ssport1y4 ssport1y5 ssport1y6 ssport2 eurosport1 eurosport2 anigo beinsport1sd bein1feed720p bein1sd360p beinsports1 beinsports1720p beinsports1720pfeed beinsports1liveduringeventsonly beinsports1plus beinsports150fps beinsports1feed beinsports1h265 beinsports1hdturkey beinsports720pfeed beinsports8kfeed beinsportsfeedozelfeedyayin beinsports4kfeedkutu beinsports4kfeeduydu davinci smartcocuk redboxani1".split()
    HEDEFLER=[{"ad":a,"url":f"https://vavoo1.magnitude.workers.dev/play/{a}"} for a in ADLAR]
    yayin_yakala_ve_kaydet(HEDEFLER)
