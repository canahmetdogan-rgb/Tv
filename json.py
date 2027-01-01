import json, urllib.request
URL="https://raw.githubusercontent.com/kadirsener1/aktif/refs/heads/main/channels.json"
EPG="https://raw.githubusercontent.com/ipmirti68/epg/refs/heads/main/epg.xml"
G_ULUSAL="🟨◆  ULUSAL"; G_SPOR="🟩◆ SPOR 🏟"; G_BEIN="🟩◆  beIN SPORTS 🖥"
G_SSPOR="🟩◆  S | TABii |TİVİBU SPOR ⚽"; G_HABER="🟦◆ HABER 📰"; G_YEREL="🟧◆  YEREL 🏘"
G_BELGESEL="🟫◆  BELGESEL 🏔"; G_COCUK="🟥◆ ÇOCUK 🧒"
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
 "tarihtv":("TARİH TV","tarihtv","tarih-tv",G_BELGESEL),"yabantv":("YABAN TV","yabantv","yaban-tv",G_BELGESEL),
 "koytv":("KÖY TV","koytv","koy-tv",G_YEREL),
 "davinci":("DA VINCI","davinci","da-vinci",G_COCUK),"anigo":("ANİGO","anigo","anigo",G_COCUK),
 "smartcocuk":("SMART ÇOCUK","smartcocuk","smart-cocuk",G_COCUK),
 "redboxani1":("REDBOX ANİ 1","redboxani1","redbox-ani",G_COCUK),
 "eurosport1":("EUROSPORT 1","eurosport1","eurosport-1",G_SPOR),
 "eurosport2":("EUROSPORT 2","eurosport2","eurosport-2",G_SPOR),
}
def bilgi(k):
    k=k.lower()
    if k in MAP: return MAP[k]
    if k.startswith("bein"): return (k.upper(),"beinsports1","bein-sports-1",G_BEIN)
    if k.startswith("ssport"): return (k.upper(),"ssport1" if k.startswith("ssport1") else "ssport2","s-sport-1" if k.startswith("ssport1") else "s-sport-2",G_SSPOR)
    return (k.upper(),k,k,G_ULUSAL)

data=json.loads(urllib.request.urlopen(URL,timeout=30).read())
rows=[]
for ad,linkler in data.items():
    if not linkler: continue
    isim,tvg,logo,grup=bilgi(ad)
    rows.append((grup,isim,tvg,logo,linkler[0]))
rows.sort()
with open("kadir.m3u","w",encoding="utf-8") as f:
    f.write(f'#EXTM3U url-tvg="{EPG}" x-tvg-url="{EPG}"\n')
    for grup,isim,tvg,logo,url in rows:
        f.write(f'#EXTINF:-1 tvg-id="{tvg}" tvg-name="{isim}" tvg-logo="https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/{logo}-tr.png" group-title="{grup}",{isim}\n{url}\n')
print(f"Bitti: {len(rows)} kanal -> mirti.m3u")
