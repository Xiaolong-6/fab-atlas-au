"""Append-only reviewed contract migration. No URL is read or credited here."""
import json
from pathlib import Path
from datetime import datetime,timezone
from scripts.audit_store import atomic_write
from monitoring import engine,refresh
from monitoring.verify import verify

def sync(data,facilities,now):
    contracts={c['id']:c for c in engine.registry()}
    old={e['contractId']:e for r in data['monitor']['facilities'] for e in r['evidence']}
    # Retain exact old contracts. Retirement or modification requires explicit migration.
    for ident,row in old.items():
        c=contracts[ident]
        assert c['url']==row['url'] and c['scope']==row['scope'] and c['anchors']==row['anchorGroups']
    added=[c for k,c in contracts.items() if k not in old]
    primary={u for f in facilities for u in f['sources']}
    if not added and primary==set(data['sources']):return data
    rec={**data['sources'],**data['supplementarySources']}
    for u in primary:
        if u not in rec:rec[u]={'result':'not yet checked','lastAttempt':None,'checked':None,'holdReason':'new source awaiting first eligible check; no page request'}
    for c in added:
        u=c['url']
        if u not in rec:rec[u]={'result':'not yet checked','lastAttempt':None,'checked':None,'holdReason':'new source awaiting first eligible check; no page request'}
        else:
            rec[u]=dict(rec[u])
            rec[u]['pendingContracts']=sorted(set(rec[u].get('pendingContracts',[]))|{c['id']})
    # Rebuild the projection as a local registry migration, not an actual read.
    base={**data,'sources':{u:rec[u] for u in primary},'supplementarySources':{u:rec[u] for u in rec.keys()-primary}}
    out=refresh.merge(base,facilities,{},max(now,data['monitor']['at']),registry_migration=True)
    # Distinguish a local projection update from a real reading. All previous
    # snapshot runs remain untouched (bounded recent history, archive retained).
    out['monitor']['recovery']['mode']='registry migration (no page requests)'
    out['runs'][0]['recovery']['mode']='registry migration (no page requests)'
    return out

def main():
    p=Path('data/audit.json');data=json.loads(p.read_text());f=json.loads(Path('data/facilities.json').read_text())
    out=sync(data,f,datetime.now(timezone.utc).isoformat(timespec='seconds'))
    if out is not data:atomic_write(p,(json.dumps(out,indent=2,ensure_ascii=False)+'\n').encode())
    verify(out,f)
if __name__=='__main__':main()
