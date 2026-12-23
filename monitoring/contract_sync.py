"""Identity-checked, reviewable contract migration. No URL is read or credited here."""
import json
from pathlib import Path
from datetime import datetime,timezone
from scripts.audit_store import atomic_write
from monitoring import engine,refresh
from monitoring.verify import verify

def sync(data,facilities,now):
    contracts={c['id']:c for c in engine.registry()}
    retired=engine.retired_contracts()
    assert not contracts.keys() & retired.keys()
    for ident,item in retired.items():
        assert item['contract']['id']==ident and item['reason'] and item['retired']
        assert item['replacements']
        for target in item['replacements']:
            assert contracts[target]['facilityId']==item['contract']['facilityId']
    old=set()
    for facility in data['monitor']['facilities']:
        for row in facility['evidence']:
            ident=row['contractId']
            # No implicit removal, ID reuse, reassignment, or edited anchors.
            c=contracts[ident] if ident in contracts else retired[ident]['contract']
            assert c['facilityId']==facility['facilityId'] and ident not in old
            assert c['url']==row['url'] and c['scope']==row['scope'] and c['anchors']==row['anchorGroups']
            old.add(ident)
    primary={u for f in facilities for u in f['sources']}
    active=primary | refresh.supplementary_urls()
    rec={**data['sources'],**data['supplementarySources']}
    if (old==contracts.keys() and primary==set(data['sources'])
            and active=={u for u,r in rec.items() if not r.get('retired')}):
        return data
    for u in active-rec.keys():
        rec[u]={'result':'not yet checked','lastAttempt':None,'checked':None,
                'holdReason':'new source awaiting first eligible check; no page request'}
    # Retain exact observations (including historical match IDs). Only active
    # contracts can contribute. A new rule on an old URL still needs a read.
    for u,r in list(rec.items()):
        if set(r.get('pendingContracts',[])) & retired.keys():
            rec[u]={**r,'pendingContracts':sorted(set(r['pendingContracts'])-retired.keys())}
    for ident in contracts.keys()-old:
        u=contracts[ident]['url']
        rec[u]={**rec[u],'pendingContracts':sorted(set(rec[u].get('pendingContracts',[]))|{ident})}
    # Rebuild the projection as a local registry migration, not an actual read.
    base={**data,'sources':{u:rec[u] for u in primary},'supplementarySources':{u:rec[u] for u in rec.keys()-primary}}
    return refresh.merge(base,facilities,{},max(now,data['monitor']['at']),registry_migration=True)

def main():
    p=Path('data/audit.json');data=json.loads(p.read_text());f=json.loads(Path('data/facilities.json').read_text())
    out=sync(data,f,datetime.now(timezone.utc).isoformat(timespec='seconds'))
    if out is not data:atomic_write(p,(json.dumps(out,indent=2,ensure_ascii=False)+'\n').encode())
    verify(out,f)
if __name__=='__main__':main()
