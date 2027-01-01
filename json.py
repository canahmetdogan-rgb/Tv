import json, urllib.request, re
URL="https://raw.githubusercontent.com/kadirsener1/aktif/refs/heads/main/channels.json"
EPG="https://raw.githubusercontent.com/ipmirti68/epg/refs/heads/main/epg.xml"
# key: (isim, tvg-id, logo-slug, grup)
MAP={
 "atv":("ATV","atv","atv","ULUSAL"),"atv2":("ATV 2","atv","atv","ULUSAL"),
 "now":("NOW TV","nowtv","now-tv","ULUSAL"),"now2":("NOW TV 2","nowtv","now-tv","ULUSAL"),
 "cnn":("CNN TÜRK","cnnturk","cnn-turk","HABER"),"szc":("SÖZCÜ TV","sozcutv","sozcu-tv","HABER"),
 "akit":("AKİT TV","akittv","akit-tv","HABER"),
 "discovery":("DISCOVERY CHANNEL","discoverychannel","discovery-channel","BELGESEL"),
 "id":("ID","id","investigation-discovery","BELGESEL"),
 "natgeo":("NATIONAL GEOGRAPHIC","natgeo","national-geographic","BELGESEL"),
 "natgeowild":("NAT GEO WILD","natgeowild","nat-geo-wild","BELGESEL"),
 "lovenature":("LOVE NATURE","lovenature","love-nature","BELGESEL"),
 "bbcearth":("BBC EARTH","bbcearth","bbc-earth","BELGESEL"),
 "viasathistory":("VIASAT HISTORY","viasathistory","viasat-history","BELGESEL"),
 "tarihtv":("TARİH TV","tarihtv","tarih-tv","BELGESEL"),
 "yabantv":("YABAN TV","yabantv","yaban-tv","BELGESEL"),
 "koytv":("KÖY TV","koytv","koy-tv","ULUSAL"),
 "davinci":("DA VINCI","davinci","da-vinci","ÇOCUK"),
 "anigo":("ANİGO","anigo","anigo","ÇOCUK"),
 "smartcocuk":("SMART ÇOCUK","smartcocuk","smart-cocuk","ÇOCUK"),
 "eurosport1":("EUROSPORT 1","eurosport1","eurosport-1","SPOR"),
 "eurosport2":("EUROSPORT 2","eurosport2","eurosport-2","SPOR"),
}
def info(k):
    k=k.lower()
    if k in MAP: return MAP[k]
    if k.startswith("bein"): return ("BEIN SPORTS 1 "+k.upper(),"beinsports1","bein-sports-1","SPOR")
    if k.startswith("ssport1"): return ("S SPORT 1 "+k[7:].upper(),"ssport1","s-sport-1","SPOR")
    if k.startswith("ssport2"): return ("S SPORT 2","ssport2","s-sport-2","SPOR")
    if "belgesel" in k: return (k.upper(),k,k,"BELGESEL")
    if "cocuk" in k or "ani" in k: return (k.upper(),k,k,"ÇOCUK")
    return (k.upper(),k,k,"CANLI")

data=json.loads(urllib.request.urlopen(URL,timeout=30).read())
rows=[]
for key,urls in data.items():
    if not urls: continue
    name,tvg,logo,grup=info(key)
    rows.append((grup,name,tvg,logo,urls[0]))
rows.sort()  # önce gruba, sonra isme göre
with open("aktif.m3u","w",encoding="utf-8") as f:
    f.write(f'#EXTM3U url-tvg="{EPG}" x-tvg-url="{EPG}"\n')
    for grup,name,tvg,logo,url in rows:
        f.write(f'#EXTINF:-1 tvg-id="{tvg}" tvg-name="{name}" tvg-logo="https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/turkey/{logo}-tr.png" group-title="CANLI | {grup}",{name}\n{url}\n')
print(f"Bitti: {len(rows)} kanal -> aktif.m3u")
