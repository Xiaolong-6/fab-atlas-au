"""One-time read-only release probe: preserve V2.6 baseline, check independent new URLs.
Old failures retain original results and eligibility. Discovery respects prior origin holds.
"""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone,timedelta
from pathlib import Path
from urllib.parse import urlsplit
import json,time
import check
from monitoring import engine
from monitoring.verify import verify
from maintenance.state import blocked_hosts
from maintenance.discovery import Crawler,UA

def load(path):return json.loads(Path(path).read_text())
def save(path,data):Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def stamp():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def main():
    prev=load('audit.json'); baseline=load('research/v2.6.1/baseline.json')
    assert prev['monitor']['at']==baseline['at']
    facilities=load('facilities.json');engine.validate_registry(facilities)
    primary={u for f in facilities for u in f['sources']}
    old={**prev['sources'],**prev['supplementarySources']}
    targets=({c['url'] for c in engine.registry() if c['id'] not in baseline['contractIds']}|primary)-set(old)
    assert targets and set(old)&targets==set()
    now=datetime.now(timezone.utc)
    held=blocked_hosts(prev,now.isoformat(),load('maintenance/state.json'))
    held.update(blocked_hosts(prev,now.isoformat(),{'discoveryHolds':load('discovery/state.json').get('holds',{})}))
    groups=defaultdict(list)
    for u in targets:groups[urlsplit(u).hostname].append(u)
    def read_batch(item):
        host,urls=item; readings={}; hold=held.get(host)
        # Robots are consulted once per new origin, not bypassed or re-requested after denial.
        crawler=Crawler({'maxRequests':8,'maxHostRequests':6,'maxSeconds':90},held)
        rules=None if hold else crawler.rules(host)
        for u in sorted(urls):
            when=stamp()
            if hold or rules is None or not rules.can_fetch(UA,u):
                reason=hold or crawler.blocked.get(host) or 'robots unavailable or disallowed'
                r={'result':'deferred','lastFailure':reason,'holdReason':'prior origin hold or robots restriction; no page request','nextAttempt':(now+timedelta(days=14)).isoformat(timespec='seconds')}
            else:
                r=check.fetch(u)
                if engine.denied(r):hold=r['result']
                time.sleep(1)
            readings[u]={**r,'observedAt':when}
            print('Coverage probe',u,r['result'],flush=True)
        return readings
    with ThreadPoolExecutor(8) as pool:
        fetched={u:r for batch in pool.map(read_batch,groups.items()) for u,r in batch.items()}
    at=stamp();save('release-readings.json',{'at':at,'readings':fetched})
    records=dict(old);events={u:'unchanged' if r['result']=='ok' else 'unconfirmed' for u,r in old.items()}
    for u,r in fetched.items():
        when=r['observedAt'];records[u],events[u]=check.compare({},r,when)
        if r['result']!='deferred':records[u].update(engine.schedule({},r,when))
        else:records[u].update({k:r[k] for k in ('lastFailure','nextAttempt','holdReason')});records[u]['lastAttempt']=None
    monitor=engine.report(facilities,records,prev['monitor'],at,events)
    monitor['releaseProbe']={'retainedAt':baseline['at'],'newEndpoints':sorted(targets),'retainedObservations':len(old),
                            'attempted':sum(r['result']!='deferred' for r in fetched.values())}
    run=dict(at=at,read=sum(records[u]['result']=='ok' for u in primary),total=len(primary),events={u:events[u] for u in sorted(primary)},
             results={u:records[u]['result'] for u in sorted(primary)},support=check.supporting_sources(records),diffs={},monitorSummary=monitor['summary'],releaseProbe=monitor['releaseProbe'])
    output=dict(sources={u:records[u] for u in sorted(primary)},supplementarySources={u:records[u] for u in sorted(set(records)-primary)},monitor=monitor,runs=[run]+prev['runs'][:51])
    verify(output,facilities);save('audit.json',output)
if __name__=='__main__':main()
