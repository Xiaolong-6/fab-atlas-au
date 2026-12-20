"""Reconcile reviewed registry with prior bot readings, without performing or inventing reads."""
import json
from pathlib import Path
from datetime import datetime,timezone
import check
from monitoring import engine
from monitoring.verify import verify

def load(p):return json.loads(Path(p).read_text())
def main():
    facilities=load('facilities.json')
    old=load('audit.json'); records={**old['sources'],**old['supplementarySources']}
    primary={u for f in facilities for u in f['sources']}
    old_ids={e['contractId'] for r in old['monitor']['facilities'] for e in r['evidence']}
    added=[c for c in engine.registry() if c['id'] not in old_ids]
    new_urls=(primary|{c['url'] for c in engine.registry()})-records.keys()
    if not added and not new_urls:return
    retained=len(records)
    at=max(old['monitor']['at'],datetime.now(timezone.utc).isoformat(timespec='seconds'))
    for u in new_urls:records[u]={'result':'not yet checked','lastAttempt':None,'checked':None,'holdReason':'new source awaiting first eligible check; no page request'}
    for c in added:
        if c['url'] not in new_urls:
            records[c['url']].setdefault('pendingContracts',[]).append(c['id'])
    events={u:'not yet checked' if r['result']=='not yet checked' else 'unchanged' if r['result']=='ok' else 'deferred' if r['result']=='deferred' else 'unconfirmed' for u,r in records.items()}
    monitor=engine.report(facilities,records,old['monitor'],at,events)
    monitor['releaseProbe']=dict(mode='registry reconciliation',retainedAt=old['monitor']['at'],newEndpoints=sorted(new_urls),retainedObservations=retained,attempted=0)
    run=dict(at=at,read=monitor['summary']['primaryRead'],total=len(primary),events={u:events[u] for u in sorted(primary)},results={u:records[u]['result'] for u in sorted(primary)},support=check.supporting_sources(records),diffs={},monitorSummary=monitor['summary'],releaseProbe=monitor['releaseProbe'])
    out=dict(sources={u:records[u] for u in sorted(primary)},supplementarySources={u:records[u] for u in sorted(records.keys()-primary)},monitor=monitor,runs=[run]+old['runs'][:51])
    verify(out,facilities)
    Path('audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
