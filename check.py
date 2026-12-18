"""Weekly source audit. Persist fingerprints and terms, never external page HTML."""
import concurrent.futures, datetime, hashlib, json, os, re, time
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urlsplit

terms = ['ICP-RIE','DRIE','RIE','ALD','LPCVD','PECVD','MOCVD','EBL','SEM','TEM',
         'AFM','FIB','FTIR','DLTS','Raman','photolithography','photoluminescence',
         'probe station','four point probe','ellipsometer','sputtering','etching',
         'lithography','evaporation','profilometer','epitaxy','deposition','microscope',
         'reflectometer','spectrometer','nanoimprint','dicing','induction','training',
         'industry','fee for service','external users','booking','maintenance']
patterns = {s:re.compile(r'\b'+s.replace(' ',r'[\s-]+')+r's?\b',re.I) for s in terms}

class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = []
        self.parts = []
    def handle_starttag(self, tag, attrs):
        if tag in ('script','style','nav','footer','header','svg','noscript','template'):
            self.skip.append(tag)
    def handle_endtag(self, tag):
        if tag in self.skip:
            self.skip = self.skip[:self.skip.index(tag)]
    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)

def parse(html):
    parser = Text()
    parser.feed(html)
    body = ' '.join(' '.join(parser.parts).lower().split())
    if len(body)<120 or re.search('verify you are human|just a moment[.]{3}|checking your browser|access denied|enable javascript and cookies',body[:500]):
        return {'result':'unreadable'}
    if re.search('page not found|404 not found|page could not be found',body[:240]):
        return {'result':'possible 404'}
    return dict(result='ok', digest=hashlib.sha256(body.encode()).hexdigest(),
                terms=sorted(k for k,v in patterns.items() if v.search(body)))

def fetch(url):
    try:
        req = Request(url,headers={'User-Agent':'FabAtlasAU/1.0 (+https://github.com/Xiaolong-6/fab-atlas-au)'})
        with urlopen(req, timeout=14) as res:
            if res.headers.get_content_type() not in ('text/html','application/xhtml+xml'):
                return {'result':'unsupported format'}
            raw=res.read(5000001)
            if len(raw)>5000000:
                return {'result':'oversize'}
            return {**parse(raw.decode(res.headers.get_content_charset() or 'utf8','replace')), 'http':res.status}
    except HTTPError as err:
        return {'result':'HTTP '+str(err.code),'http':err.code}
    except Exception as err:
        return {'result':type(err).__name__}

def audit(group):
    output={}
    for url in group:
        if output:
            time.sleep(1)
        result=fetch(url)
        if result['result']!='ok' and result.get('http') not in (401,403,404,410,429):
            time.sleep(2)
            result=fetch(url)
        output[url]=result
    return output

def compare(old,new,stamp):
    record={**old,'checked':stamp,'result':new['result'],'http':new.get('http')}
    if new['result']!='ok':
        return record,'missing' if new.get('http') in (404,410) else 'unconfirmed'
    changed=old.get('digest')!=new['digest']
    status='baseline' if not old.get('digest') else 'changed' if changed else 'restored' if old.get('result')!='ok' else 'unchanged'
    if status=='changed':
        record.update(added=sorted(set(new['terms'])-set(old['terms'])),
                      removed=sorted(set(old['terms'])-set(new['terms'])),changed=stamp)
    return {**record,**new,'read':stamp},status

def main():
    facilities=json.loads(Path('facilities.json').read_text())
    groups={}
    for row in facilities:
        for url in row['sources']:
            parsed=urlsplit(url)
            assert parsed.scheme=='https' and parsed.hostname
            groups.setdefault(parsed.hostname,set()).add(url)
    path=Path('audit.json')
    prev=json.loads(path.read_text())
    stamp=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
    results={}
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        for batch in pool.map(audit,[sorted(group) for group in groups.values()]):
            results.update(batch)
    records,events={},{}
    for url,new in sorted(results.items()):
        records[url],status=compare(prev['sources'].get(url,{}),new,stamp)
        events[url]=status
        print(status,new['result'],url,flush=True)
    total=len(results)
    read=sum(r['result']=='ok' for r in results.values())
    if not read:
        raise RuntimeError('No readable sources. Keeping previous audit.')
    report={'at':stamp,'read':read,'total':total,'events':events}
    report['results']={k:v['result'] for k,v in results.items()}
    report['diffs']={k:{field:records[k][field] for field in ('added','removed')} for k in events if events[k]=='changed'}
    path.write_text(json.dumps({'sources':records,'runs':[report]+prev['runs'][:51]},indent=2)+'\n')
    if 'GITHUB_STEP_SUMMARY' in os.environ:
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as out:
            print(f'### {read}/{total} sources readable\n\nSource | Check | Result\n---|---|---',file=out)
            for url,status in events.items():
                print(url,status,results[url]['result'],sep=' | ',file=out)
if __name__=='__main__':
    main()
