"""One-time V2.5.3 candidate: new, reviewed contracts only, no denied-source retries.
Preserve actual old observations and source history; checkpoint actual new readings.
Scheduled audits use check.py normally.
"""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone,timedelta
from pathlib import Path
from urllib.parse import urlsplit
import json,time,sys
from monitoring import reader as check
from monitoring import engine
from monitoring.verify import verify
from .state import blocked_hosts

def main(continuation=False):
    file=Path('data/audit.json'); prev=json.loads(file.read_text())
    baseline=json.loads(Path('research/v2.5.3/baseline.json').read_text())
    prior=prev['monitor'].get('releaseProbe') if continuation else None
    assert (prior and prior['retainedAt']==baseline['at']) if continuation else prev['monitor']['at']==baseline['at'], 'Release probe baseline mismatch'
    now=datetime.now(timezone.utc)
    assert now-datetime.fromisoformat(prev['monitor']['at'])<timedelta(hours=24)
    facilities=json.loads(Path('data/facilities.json').read_text());engine.validate_registry(facilities)
    primary={u for f in facilities for u in f['sources']}
    old={**prev['sources'],**prev['supplementarySources']}
    new_contracts=[c for c in engine.registry() if c['id'] not in baseline['contractIds']]
    targets={c['url'] for c in new_contracts} - set(prior['newEndpoints'] if prior else [])
    assert targets, 'No new source contracts to read'
    # New URLs are independent sources, never variants of a denied URL.
    assert all(engine.transient(old[u]) and not engine.denied(old[u]) for u in targets & set(old)), 'Existing URL must have only a transient failure, never a denial'
    held=blocked_hosts(prev,now.isoformat()); groups=defaultdict(list)
    for u in targets:groups[urlsplit(u).hostname].append(u)
    def read_batch(item):
        host,urls=item; readings={}; hold=held.get(host)
        for u in sorted(urls):
            observed=datetime.now(timezone.utc).isoformat(timespec='seconds')
            if hold:
                r={'result':'deferred','lastFailure':hold,'holdReason':'prior host denial; not requested','nextAttempt':(now+timedelta(days=14)).isoformat(timespec='seconds')}
            else:
                r=check.fetch(u)
                if engine.denied(r):hold=r['result']
                time.sleep(1)
            readings[u]={**r,'observedAt':observed}
            print('New contract reading',u,r['result'],flush=True)
        return readings
    with ThreadPoolExecutor(8) as pool:
        fetched={u:r for batch in pool.map(read_batch,groups.items()) for u,r in batch.items()}
    at=datetime.now(timezone.utc).isoformat(timespec='seconds')
    Path('release-readings.json').write_text(json.dumps({'at':at,'readings':fetched},indent=2)+'\n')
    records={u:r for u,r in old.items() if u not in targets}
    events={u:'unchanged' if r['result']=='ok' else 'unconfirmed' for u,r in old.items()}
    for u,r in fetched.items():
        when=r['observedAt']; records[u],events[u]=check.compare(old.get(u,{}),r,when)
        if r['result']!='deferred':records[u].update(engine.schedule(old.get(u,{}),r,when))
        else:records[u].update({k:r[k] for k in ('lastFailure','nextAttempt','holdReason')});records[u]['lastAttempt']=old.get(u,{}).get('lastAttempt')
    monitor=engine.report(facilities,records,prev['monitor'],at,events)
    batch={'at':at,'newEndpoints':sorted(targets),'attempted':sum(r['result']!='deferred' for r in fetched.values())}
    batches=prior.get('batches',[{'at':prev['monitor']['at'],'newEndpoints':prior['newEndpoints'],'attempted':prior['attempted']}]) if prior else []
    monitor['releaseProbe']={'retainedAt':baseline['at'],'newEndpoints':sorted(set(targets)|set(prior['newEndpoints'] if prior else [])),
        'retainedObservations':prior['retainedObservations'] if prior else len(set(old)-targets),
        'attempted':batch['attempted']+(prior['attempted'] if prior else 0),'batches':batches+[batch]}
    run=dict(at=at,read=sum(records[u]['result']=='ok' for u in primary),total=len(primary),events={u:events[u] for u in sorted(primary)},
             results={u:records[u]['result'] for u in sorted(primary)},support=check.supporting_sources(records),diffs={},monitorSummary=monitor['summary'],releaseProbe=monitor['releaseProbe'])
    output=dict(sources={u:records[u] for u in sorted(primary)},supplementarySources={u:records[u] for u in sorted(set(records)-primary)},monitor=monitor,runs=[run]+(prev['runs'][1:52] if continuation else prev['runs'][:51]))
    verify(output,facilities)
    file.write_text(json.dumps(output,indent=2)+'\n')

if __name__=='__main__':main('--continue' in sys.argv)
