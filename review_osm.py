import json,urllib.parse,urllib.request,time
out={}
def load(q):
 url='https://overpass-api.de/api/interpreter?'+urllib.parse.urlencode({'data':'[out:json][timeout:15];('+q+');out center;'})
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'FabAtlasAU/1.0 (+https://github.com/Xiaolong-6/fab-atlas-au)'}),timeout=24) as r:
   for item in json.load(r)['elements']:
    t=item['tags']; c=item.get('center',item)
    out[item['type'][0]+str(item['id'])]=[round(c['lat'],6),round(c['lon'],6),t.get('name',''),t.get('ref',''),t.get('addr:street','')]
 except Exception as e:out['error'+str(len(out))]=str(e)
 time.sleep(3)
for bbox,pat in [
('-27.562,153.04,-27.542,153.063','Micro|Fabrication|Nano|N74|Technology'),
('-27.522,152.982,-27.488,153.025','Pandanus|Long Pocket|Chemistry|Bioengineering|Hawken'),
('-27.482,153.02,-27.47,153.035','Science|Engineering'),
('-35.29,149.10,-35.267,149.13','Physics|Accelerator|Oliphant|Ion|Research School|Garran'),
('-33.925,151.225,-33.91,151.241','Solar|Newton|Photovoltaic'),
('-33.79,151.14,-33.77,151.163','CSIRO|Measurement'),
('-37.815,144.955,-37.8,144.97','RMIT.*14|Micro.*Nano'),
('-33.956,151.18,-33.933,151.218','Tech Lab|TechLab|UTS'),
('-34.815,138.609,-34.803,138.625','Industries|Material|^X$'),
('-35.015,138.56,-35.00,138.58','Flinders University|Flinders at'),
('-33.94,150.7,-33.89,150.76','Manufacturing|AMRF')]:
 load('way[building][name~"'+pat+'",i]('+bbox+');way[building][ref~"^(N74|1022|68|160|58A|60|G23|14)$"]('+bbox+');')
open('osm-review.json','w').write(json.dumps(out,ensure_ascii=False,indent=1))
