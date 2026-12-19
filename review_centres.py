# One-time review of OSM building names near public research campuses.
import urllib.parse,urllib.request,json,re,time
from math import hypot
box=[(-34.81,138.62),(-34.92,138.605),(-35.008,138.572),(-27.553,153.051),(-27.50,153.012),(-27.511,152.996),(-27.477,153.029),(-31.98,115.818),(-32.006,115.896),(-35.28,149.118),(-33.917,151.231),(-37.807,144.963),(-37.798,144.96),(-37.906,145.135),(-37.72,145.048),(-38.2,144.298),(-37.822,145.038),(-33.783,151.152),(-19.33,146.759),(-42.904,147.324),(-27.682,152.907),(-34.402,150.898),(-33.946,151.198),(-27.527,152.912),(-37.91,145.14)]
names=re.compile('Industries|Material|^X$|Micro|Fabrication|Nano|Technology|Silicon|N74|Pandanus|Long Pocket|Chemistry|Science|Engineering|Physics|Accelerator|Oliphant|Research School|Garran|Solar|Newton|Photovoltaic|CSIRO|Measurement|RMIT.*14|Tech Lab|TechLab|UTS|Flinders|Manufacturing|Biomed|Packaging|Photon|Quantum|Biointerface|Centre for|Laborator|Research|Electro|Innovation|Advanced|Chemical|^P Block|^Y Block',re.I)
streets={'Dalmore Drive':'1','Acacia Place':'2','Lord Street':'32','Badgerys Creek Road':'215','Meiers Road':'80','Lowe Street':'18','Technology Court':'1','Research Way':'20','Sinnathamby Boulevard':'37','Kessels Road':'170','Captain Cook Drive':'230','Wetherill Street':'74','North Terrace':'','Bradfield Road':'36','Kent Street':'','MAB Eastern Promenade':'4'}
refs='N74 1022 68 160 58A 60 G23 14 245 231 301 Y P 75 N79'.split()
for k in range(0,len(box),4):
 q='[out:json][timeout:35];('
 for y,x in box[k:k+4]:
  q+=f'way[building]({y-.008},{x-.009},{y+.008},{x+.009});'
 q+=');out center;'
 try:
  req=urllib.request.Request('https://overpass.private.coffee/api/interpreter?'+urllib.parse.urlencode({'data':q}),headers={'User-Agent':'FabAtlasAU/1.0 (+https://github.com/Xiaolong-6/fab-atlas-au)'})
  with urllib.request.urlopen(req,timeout=42) as response:
   for item in json.load(response)['elements']:
    t=item['tags']
    if t.get('ref','') in refs or names.search(t.get('name','')) or t.get('addr:street') in streets:
     print('OSMPOINT',json.dumps([item['id'],item['center']['lat'],item['center']['lon'],t.get('name',''),t.get('ref',''),t.get('addr:housenumber',''),t.get('addr:street','')]))
 except Exception as e:print('geodata',e)
 time.sleep(3)