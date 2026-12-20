"""Generate the frozen release ledger against the deployed V2.6.5 baseline."""
import json
from pathlib import Path
from urllib.parse import urlsplit
from monitoring.failover import site
ROOT=Path(__file__).parent
def read(path):return json.loads(Path(path).read_text())
def write(path,x):Path(path).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')

def main():
    old=read('audit.json')
    registry=read('monitoring/contracts.json')
    facilities={r['id']:r for r in read('facilities.json')}
    rows={r['facilityId']:r for r in old['monitor']['facilities']}
    additions=read(ROOT/'added-contracts.json')
    notes=read(ROOT/'target-review.json')
    candidates={}
    for c in additions:candidates.setdefault(c['facilityId'],[]).append(c['id'])
    items=[]
    for category, readings in [('primary',old['sources']),('supplementary',old['supplementarySources'])]:
        for url,r in sorted(readings.items()):
            if r.get('http')!=403 and r['result']!='HTTP 403':continue
            affected=sorted({c['facilityId'] for c in registry['contracts'] if c['url']==url}|{f for f,v in facilities.items() if url in v['sources']})
            reviews=[]
            for fid in affected:
                row=rows[fid]
                alternates=[dict(contractId=e['contractId'],url=e['url'],scope=e['scope'],lastRead=e['lastRead'])
                            for e in row['evidence'] if e['recentMatch'] and site(e['url'])!=site(url)]
                scopes={e['scope'] for e in alternates}
                reviews.append(dict(facilityId=fid,previousScope=row['recentStatus'],distinctDomainMatches=alternates,
                    reviewedNewContracts=candidates.get(fid,[]),
                    disposition='facility fallback already matched' if 'facility' in scopes else 'project evidence already matched' if 'project' in scopes else 'documentary fallback only' if 'documentary' in scopes else 'no distinct-domain recent match',
                    nextAction=notes.get(fid,'Retain failed URL and scheduled retry; alternative only covers its own matched contract, not every unavailable claim.')))
            items.append(dict(url=url,category=category,result=r['result'],http=r.get('http'),lastAttempt=r.get('lastAttempt'),nextAttempt=r.get('nextAttempt'),records=reviews))
    assert len(items)==49 and len({r['url'] for r in items})==49
    write(ROOT/'403-review.json',dict(baselineAt=old['monitor']['at'],baselineSha='cdf1d88046a5b0f60fd68b7f905e8c28afcef8e4',primary403=42,supplementary403=7,items=items))
    ids={c['id'] for c in registry['contracts']}
    assert not ids.intersection(c['id'] for c in additions)
    registry['contracts']+=additions
    write('monitoring/contracts.json',registry)
if __name__=='__main__':main()
