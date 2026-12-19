import json,urllib.parse,urllib.request,time
out={}
def load(q):
 url='https://overpass-api.de/api/interpreter?'+urllib.parse.urlencode({'data':'[out:json][timeout:35];('+q+');out center;'})
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'FabAtlasAU/1.0 (+https://github.com/Xiaolong-6/fab-atlas-au)'}),timeout=65) as r:
   for item in json.load(r)['elements']:
    t=item['tags']; c=item.get('center',item)
    out[item['type'][0]+str(item['id'])]=[round(c['lat'],6),round(c['lon'],6),t.get('name',''),t.get('ref',''),t.get('addr:street','')]
 except Exception as e:out['error'+str(len(out))]=str(e)
 time.sleep(3)
for bbox,pattern,refs in [
 ('-35.1,138.45,-34.75,138.75','Mawson Lakes Campus|Future Industries|Braggs|Helen Mayo|Flinders University.*Tonsley|Tonsley.*Flinders|University of Adelaide|Physics Building',''),
 ('-28,152.75,-27.35,153.16','Pandanus|Australian Institute for Bio|Hawken|Chemistry Building|Microtechnology|Science and Engineering Centre|Queensland Centre for Advanced|Springfield Campus|Griffith University.*Nathan|Long Pocket|University of Queensland','N74|1022|68|50|75'),
 ('-32.05,115.76,-31.94,115.93','University of Western Australia|Physics|John de Laeter','245|301'),
 ('-35.31,149.08,-35.25,149.15','School of Physics|Heavy Ion|Accelerator|Oliphant|Australian National University|Physics South','160|58A|60'),
 ('-34.07,150.97,-33.72,151.28','Nanoscience|Nanosciences|Newton Building|Hearing Hub|Solar Industrial|UTS Tech|UTS Building 4|UTS Building 7|Australian Nuclear|ANSTO|National Measurement|CSIRO Lindfield|University of New South Wales','J12|G23|A31|CB04|CB07'),
 ('-38,144.90,-37.68,145.27','Melbourne Centre for Nano|Micro Nano|MicroNano|New Horizons|Electron Microscopy|Australian Synchrotron|CSIRO Clayton|La Trobe University|Swinburne University|RMIT Building 14|University of Melbourne|Advanced Manufacturing and Design','82|AMDC'),
 ('-33.0,151.60,-32.80,151.79','Newcastle Institute for Energy|NIER',''),
 ('-34.43,150.85,-34.38,150.92','Intelligent Polymer|Innovative Materials|Innovation Campus','231'),
 ('-12.40,130.84,-12.35,130.90','Pink 7|Charles Darwin University','Pink 7')]:
 q='nwr["name"~"'+pattern+'",i]('+bbox+');'
 if refs:q+='nwr[building][ref~"^('+refs+')$"]('+bbox+');'
 load(q)
load(''.join('nwr["addr:street"="'+s+'"]["addr:housenumber"="'+n+'"]('+b+');' for s,n,b in [('Rosebery Avenue','21','-34,151,-33.8,151.3'),('Dalmore Drive','1','-38,145,-37.8,145.3'),('Acacia Place','2','-38,145,-37.8,145.3'),('Lord Street','32-34','-34,151,-33.8,151.3'),('Technology Court','1','-27.6,152.8,-27.4,153'),('Wellington Road','151','-38,145,-37.8,145.3')]))
open('osm-review.json','w').write(json.dumps(out,ensure_ascii=False,indent=1))
