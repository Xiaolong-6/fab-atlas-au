# One-time review of OSM building names near public research campuses.
import osmium as o,json,re
from math import hypot
box=[(-34.81,138.62),(-34.92,138.605),(-35.008,138.572),(-27.553,153.051),(-27.50,153.012),(-27.511,152.996),(-27.477,153.029),(-31.98,115.818),(-32.006,115.896),(-35.28,149.118),(-33.917,151.231),(-37.807,144.963),(-37.798,144.96),(-37.906,145.135),(-37.72,145.048),(-38.2,144.298),(-37.822,145.038),(-33.783,151.152),(-19.33,146.759),(-42.904,147.324),(-27.682,152.907),(-34.402,150.898),(-33.946,151.198),(-27.527,152.912),(-37.91,145.14)]
names=re.compile('Industries|Material|^X$|Micro|Fabrication|Nano|Technology|Silicon|N74|Pandanus|Long Pocket|Chemistry|Science|Engineering|Physics|Accelerator|Oliphant|Research School|Garran|Solar|Newton|Photovoltaic|CSIRO|Measurement|RMIT.*14|Tech Lab|TechLab|UTS|Flinders|Manufacturing|Biomed|Packaging|Photon|Quantum|Biointerface|Centre for|Laborator|Research|Electro|Innovation|Advanced|Chemical|^P Block|^Y Block',re.I)
streets={'Asquith Street':'74','Byrnes Road':'286','Dalmore Drive':'1','Acacia Place':'2','Lord Street':'32','Badgerys Creek Road':'215','Meiers Road':'80','Lowe Street':'18','Technology Court':'1','Research Way':'20','Sinnathamby Boulevard':'37','Kessels Road':'170','Captain Cook Drive':'230','Wetherill Street':'74','North Terrace':'','Bradfield Road':'36','Kent Street':'','MAB Eastern Promenade':'4'}
refs='N74 1022 68 160 58A 60 G23 14 245 231 301 Y P 75 N79'.split()
for w in o.FileProcessor('au.osm.pbf').with_locations('sparse_mem_array').with_filter(o.filter.EntityFilter(o.osm.WAY)).with_filter(o.filter.KeyFilter('building','addr:street')):
 t=w.tags
 name=t.get('name','')
 ref=t.get('ref','')
 street=t.get('addr:street','')
 num=t.get('addr:housenumber','')
 addr=street in streets and num.split('-')[0]==streets[street] and num
 if not (addr or name or ref or num):continue
 points=[(n.lat,n.lon) for n in w.nodes if n.location.valid()]
 if not points:continue
 lat,lon=[round((max(x)+min(x))/2,6) for x in zip(*points)]
 if addr or any(abs(lat-y)<dy and abs(lon-x)<dx for y,x,dy,dx in [(-34.81,138.62,.003,.004),(-27.51,152.996,.006,.007),(-35.284,149.113,.002,.003),(-37.808,144.964,.002,.002),(-34.402,150.898,.003,.003),(-37.797,144.963,.002,.002),(-35.008,138.572,.002,.002),(-37.91,145.13,.006,.01)]) or (re.search('Pandanus|David Caro|Micro Nano|MicroNano|AIIM|Halocell|BluGlass|Sundrive|Norseld|QSi Fab|Silanna|Silex|58A',name,re.I) and not 'Pandanus ' in name):
  print('OSMPOINT',json.dumps([w.id,lat,lon,name,ref,num,street]))

for n in o.FileProcessor('au.osm.pbf').with_filter(o.filter.EntityFilter(o.osm.NODE)).with_filter(o.filter.KeyFilter('addr:street','name')):
 t=n.tags
 name=t.get('name','')
 num=t.get('addr:housenumber','')
 street=t.get('addr:street','')
 if (num and num==streets.get(street)) or re.search('Norseld|Halocell|Silanna|BluGlass|Sundrive|Micro Nano Research|Quantum Diamond|Silex Systems|Pandanus Building',name,re.I):
  print('OSMPOINT',json.dumps(['n'+str(n.id),round(n.location.lat,6),round(n.location.lon,6),name,'',num,street]))
