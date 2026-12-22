"""Collect small site icons for the directory. All icon links are fixed to known public origins."""
import argparse, base64, json, concurrent.futures,io,re
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urljoin,urlsplit
from html.parser import HTMLParser
from PIL import Image
Image.MAX_IMAGE_PIXELS=8000000
NO_MARK = {'QSi', 'CSIRO'}  # Maintain the unverified QSi fallback and supplied official CSIRO asset.
# Official press-kit image, not a generic favicon. Preserve the cached mark if it is unavailable.
REVIEWED_MARK_URLS = {
    'Micro-X': 'https://cdn.prod.website-files.com/6668118baa010ac66aad28df/66d7fc7d9cdfbda25991cced_webclip.png',
    'AdNav': 'https://www.advancednavigation.com/wp-content/uploads/2024/09/cropped-Advanced-Navigation-Icon-1-1.png',
}

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.icons=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='link' and a.get('href') and (a.get('rel') or '').lower() in ('icon','apple-touch-icon','shortcut icon','apple-touch-icon-precomposed'):
            size=re.search(r'\d+',a.get('sizes') or '')
            self.icons.append((int(size.group()) if size else 96 if 'apple' in a['rel'] else 24,a['href']))

def read(url):
    with urlopen(Request(url,headers={'User-Agent':'FabAtlasAU/1.0 (+https://github.com/Xiaolong-6/fab-atlas-au)'}),timeout=7) as r:
        return r.read(2000000)

def fetch(item):
    key,host=item
    if key in NO_MARK:
        print(key,'initials',flush=True)
        return key,None
    if key in REVIEWED_MARK_URLS:
        urls=[REVIEWED_MARK_URLS[key]]
    else:
        home='https://'+host+'/'
        links=Links()
        try:
            links.feed(read(home).decode('utf8','ignore'))
        except Exception:
            pass
        urls=[]
        for _,href in sorted(links.icons,reverse=True):
            url=urljoin(home,href)
            dest=urlsplit(url)
            if dest.scheme=='https' and dest.hostname in (host,host.removeprefix('www.'), 'www.'+host.removeprefix('www.')) and not dest.path.endswith('.svg'):
                urls.append(url)
        urls=list(dict.fromkeys(urls))[:3]
        urls+=['https://www.google.com/s2/favicons?domain='+host+'&sz=128',home+'favicon.ico','https://icons.duckduckgo.com/ip3/'+host+'.ico']
    best=None
    for url in dict.fromkeys(urls):
        try:
            img=Image.open(io.BytesIO(read(url)))
            if img.width<16 or img.width<img.height/2 or img.width>img.height*2:continue
            img=img.convert('RGBA')
            if not img.getbbox():continue
            if best and best['width']>=img.width:continue
            img.thumbnail((96,96),Image.Resampling.LANCZOS)
            data=io.BytesIO()
            img.save(data,format='PNG',optimize=True)
            best={'site':host,'source':url,'width':img.width,'png':base64.b64encode(data.getvalue()).decode()}
            if img.width>=48:break
        except Exception:
            pass
    print(key,best['width'] if best else 'initials',flush=True)
    return key,best

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--only',nargs='+',help='Collect a subset; preserve all other reviewed marks')
    args=parser.parse_args()
    brands=json.loads(Path('data/brands.json').read_text())
    if args.only:
        if set(args.only)-brands.keys(): parser.error('Unknown configured brand')
        brands={k:brands[k] for k in args.only}
    path=Path('data/marks.json')
    old=json.loads(path.read_text()) if path.exists() else {}
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        result=dict(pool.map(fetch,brands.items()))
    # Preserve known assets when an origin is temporarily unavailable.
    old.update({k:v for k,v in result.items() if v})
    path.write_text(json.dumps(old,indent=1)+'\n')

