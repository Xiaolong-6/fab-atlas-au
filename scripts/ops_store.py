"""Content-addressed operational state bundles; previous snapshots remain recoverable."""
import argparse,gzip,hashlib,io,json,subprocess,tempfile
from pathlib import Path
from scripts import audit_store as store

ROOT=store.ROOT
MANIFEST=ROOT/'data/ops-manifest.json'
FILES=('discovery/ai-state.json','discovery/state.json','maintenance/state.json','maintenance/ai-repair-state.json','automation/health-state.json')
DEFAULTS={'maintenance/ai-repair-state.json':{'schemaVersion':1,'at':None,'proposals':[],'holds':{},'requests':[]},'automation/health-state.json':{'schemaVersion':1,'lanes':{},'lastScheduled':None}}
def encode(values):
    return json.dumps(values,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def metadata(raw):return {'schemaVersion':1,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
def validate(raw,m):
    if not 0<len(raw)<=store.MAX_BYTES or metadata(raw)!={k:m[k] for k in ('schemaVersion','sha256','bytes')}:raise ValueError('Operational archive integrity failure')
    value=json.loads(raw)
    if set(value)!=set(FILES):raise ValueError('Wrong operational state paths')
    for s in value.values():
        if not isinstance(json.loads(s),dict):raise ValueError('Invalid operational state')
    return value
def asset(m):return 'ops-'+m['sha256']+'.json.gz'
def load(m):
    s=m['storage']
    if s['kind']=='git':
        if not store.HEX40.fullmatch(s['commit']):raise ValueError('Invalid bootstrap commit')
        values={}
        for path in FILES:
            if path in DEFAULTS:values[path]=json.dumps(DEFAULTS[path],indent=2)+'\n';continue
            if not store.HEX40.fullmatch(s['blobs'][path]):raise ValueError('Invalid bootstrap blob')
            r=subprocess.run(['git','cat-file','blob',s['blobs'][path]],cwd=ROOT,capture_output=True)
            values[path]=(r.stdout if r.returncode==0 else store.http_read(f"https://raw.githubusercontent.com/{store.REPO}/{s['commit']}/{path}",store.MAX_BYTES)).decode()
        raw=encode(values)
    elif s['kind']=='release' and store.TAG.fullmatch(s['tag']) and s['asset']==asset(m):
        with gzip.GzipFile(fileobj=io.BytesIO(store.fetch_asset(s['tag'],s['asset']))) as f:raw=f.read(m['bytes']+1)
    else:raise ValueError('Invalid operational storage descriptor')
    return validate(raw,m)
def restore(replace=False):
    m=json.loads(MANIFEST.read_text())
    values=load(m)
    for path,s in values.items():
        p=ROOT/path
        if p.exists() and p.read_text()!=s and not replace:raise ValueError('Local operational state differs; preserve it or explicitly restore --replace: '+path)
    for path,s in values.items():store.atomic_write(ROOT/path,s.encode())
    print('Operational state restored:',m['sha256'])
def archive():
    old=json.loads(MANIFEST.read_text());load(old)
    raw=encode({p:(ROOT/p).read_text() for p in FILES});m=metadata(raw);validate(raw,m)
    if old['sha256']==m['sha256'] and old['storage']['kind']=='release':return
    tag='audit-archive-'+__import__('datetime').datetime.now(__import__('datetime').timezone.utc).strftime('%Y')
    name=asset(m);info=store.release_info(tag)
    if info and (info.get('immutable') or len(info['assets'])>=900) and name not in {x['name'] for x in info['assets']}:
        tag+='-'+m['sha256'][:16];info=store.release_info(tag)
    if info and (info.get('draft') or not info.get('prerelease')):raise ValueError('Unrelated release')
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/name;path.write_bytes(gzip.compress(raw,mtime=0))
        if not info:store.gh('release','create',tag,str(path),'--repo',store.REPO,'--prerelease','--latest=false','--title','Fab Atlas operational archive','--notes','Immutable operational state snapshots; retain all assets.')
        elif name not in {x['name'] for x in info['assets']}:store.gh('release','upload',tag,str(path),'--repo',store.REPO)
    m['storage']={'kind':'release','tag':tag,'asset':name};load(m)
    store.atomic_write(MANIFEST,(json.dumps(m,indent=2)+'\n').encode())
    print('Operational state archived:',name)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['restore','archive']);p.add_argument('--replace',action='store_true');a=p.parse_args()
    restore(a.replace) if a.action=='restore' else archive()
