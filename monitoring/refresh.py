"""Bounded midweek recovery of pending or failed sources; no changes to directory identity.

Keep last actual observations for unrequested URLs. First-page requests are robots-aware,
respect per-source and origin holds; no alternate IP, challenge handling or fresh denial retry.
"""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlsplit
import json
import time

from monitoring import reader as check
from maintenance.discovery import Crawler, UA, origin
from maintenance.state import blocked_hosts
from monitoring import engine, failover
from monitoring.verify import verify

MAX_ENDPOINTS = 32
MAX_PER_HOST = 4
MAX_HOST_SECONDS = 105

def supplementary_urls():
    return engine.citation_urls() | {c['url'] for c in engine.registry()} | {v[0] for v in (check.SUPPORT | check.RELATED).values()}

def stamp():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')

def load(path):
    return json.loads(Path(path).read_text())

def plan(data, now):
    records = {**data['sources'], **data.get('supplementarySources', {})}
    primary = set(data['sources'])
    from census import counted_ids
    counted = counted_ids()
    rows = {r['facilityId']:r for r in data['monitor']['facilities']}
    # Re-evaluate the eight-day freshness against *now*, not the last report date.
    # Prioritise named Fab gaps, then due active fallbacks and their alternatives.
    priority = {}
    for c in engine.registry():
        row=rows.get(c['facilityId'])
        if not row or c['url'] not in records: continue
        if row['facilityId'] in counted and c['scope']=='facility':
            route=row.get('failover',{})
            active=route.get('active')
            threatened = not active or active['scope']!='facility' or datetime.fromisoformat(active['expiresAt'])<=datetime.fromisoformat(now)+timedelta(days=3)
            if threatened or route.get('route','').endswith('fallback'):
                priority[c['url']]=min(priority.get(c['url'],3),0 if threatened else 1)
        elif row['status']=='unverified':
            priority[c['url']]=min(priority.get(c['url'],3),2)
    # Normal weekly audit alone rechecks explicit denials after the longer backoff.
    active=primary | supplementary_urls()
    candidates = [u for u,r in records.items() if u in active and engine.due(r, now)
                  and (r['result']!='ok' or r.get('pendingContracts') or u in priority)
                  and not engine.denied(r)
                  and not (r.get('lastAttempt') and r.get('lastFailure') in
                           ('HTTP 401','HTTP 403','HTTP 429','HTTP 451','access check'))]
    candidates.sort(key=lambda u: (
        priority.get(u,3), not engine.pending_first_read(records[u]),
        u not in primary, records[u].get('lastAttempt') or '',
        records[u].get('nextAttempt') or '', u))
    selected = defaultdict(list)
    for u in candidates:
        host = origin(u)
        if not host or len(selected[host]) >= MAX_PER_HOST: continue
        selected[host].append(u)
        if sum(map(len,selected.values())) >= MAX_ENDPOINTS: break
    return dict(selected)

def read_host(host, urls, blocked, clock=time.monotonic):
    crawler = Crawler({'maxRequests':MAX_PER_HOST+1,'maxHostRequests':MAX_PER_HOST+1,
                       'maxSeconds':MAX_HOST_SECONDS}, blocked)
    start = clock()
    hold = blocked.get(host)
    rules = None if hold else crawler.rules(host)
    out={}
    for url in urls:
        if clock()-start >= MAX_HOST_SECONDS: break
        if hold or rules is None or not rules.can_fetch(UA,url):
            reason=hold or crawler.blocked.get(host) or 'robots unavailable or disallowed'
            out[url]={'held':reason,'at':stamp()}
            continue
        # Redirects must remain within this origin and be allowed by the same robots policy.
        result=check.fetch(url, redirect_allowed=lambda target: origin(target)==host and rules.can_fetch(UA,target))
        final=result.get('finalUrl')
        if result['result']=='ok' and final and urlsplit(final).path.rstrip('/')!=urlsplit(url).path.rstrip('/') and not result.get('contractMatches'):
            # A migrated page must actually contain the intended evidence; a generic landing page is not a replacement.
            result={'result':'redirect content unconfirmed','http':result.get('http'),'finalUrl':final}
        out[url]={'reading':result,'at':stamp()}
        if engine.denied(result): hold=result['result']
        time.sleep(1)
    return out

def merge(data, facilities, observations, now, *, registry_migration=False):
    records={**data['sources'],**data.get('supplementarySources',{})}
    primary=set(data['sources'])
    events={u:'not yet checked' if r['result']=='not yet checked' else 'retained' for u,r in records.items()}
    active=primary | supplementary_urls()
    for u,r in records.items():
        if u not in active:
            records[u]={**r,'retired':True}
            events[u]='retired'
        elif r.get('retired'):
            records[u]={k:v for k,v in r.items() if k!='retired'}
    attempts=[]; held=[]
    for url,item in observations.items():
        old=records[url]; when=item['at']
        if 'held' in item:
            # No page request means no new observation or failure count.
            reason=item['held']
            delay=14 if reason in ('HTTP 401','HTTP 403','HTTP 429','HTTP 451','access check') else 7
            date=(datetime.fromisoformat(when)+timedelta(days=delay)).isoformat(timespec='seconds')
            records[url]={**old,'holdReason':reason+'; no page request','nextAttempt':max(date,old.get('nextAttempt') or date)}
            held.append({'url':url,'reason':reason,'at':when,'nextAttempt':records[url]['nextAttempt']})
            continue
        new=item['reading']
        record,event=check.compare(old,new,when)
        record.update(engine.schedule(old,new,when))
        record.pop('holdReason',None)
        records[url]=record;events[url]=event
        attempts.append({'url':url,'at':when,'result':new['result'],'previous':old['result'],'primary':url in primary})
    monitor=engine.report(facilities,records,data['monitor'],now,events)
    recovery=dict(mode='registry migration (no page requests)' if registry_migration else 'targeted recovery',previousSnapshot=data['monitor']['at'],
                  attempted=attempts,held=held,retained=len(records)-len(attempts),primaryBefore=sum(data['sources'][u]['result']=='ok' for u in primary) if registry_migration else data['runs'][0]['read'],
                  primaryAfter=monitor['summary']['primaryRead'])
    monitor['recovery']=recovery
    run=dict(at=now,read=monitor['summary']['primaryRead'],total=len(primary),
             events={u:events[u] for u in sorted(primary)},results={u:records[u]['result'] for u in sorted(primary)},
             support=check.supporting_sources(records),
             diffs={u:{k:records[u][k] for k in ('added','removed')} for u in primary if events[u]=='changed'},
             monitorSummary=monitor['summary'],recovery=recovery)
    output=dict(sources={u:records[u] for u in sorted(primary)},
                supplementarySources={u:records[u] for u in sorted(set(records)-primary)},
                monitor=monitor,runs=[run]+data['runs'][:51])
    verify(output,facilities)
    return output

def routes_changed(before,after):
    # A switch between two equally ranked URLs must persist even if group totals
    # did not change; also cover non-representative records.
    def routes(m):
        return {r['facilityId']:r.get('failover') for r in m['facilities']}
    return routes(before)!=routes(after)

def main():
    path=Path('data/audit.json'); data=load(path); now=stamp()
    facilities=load('data/facilities.json')
    selected=plan(data,now)
    if not selected:
        output=merge(data,facilities,{},now)
        if routes_changed(data['monitor'],output['monitor']):
            tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(output,indent=2,ensure_ascii=False)+'\n');tmp.replace(path)
        print('No eligible recovery endpoints; freshness recalculated without page requests.')
        return
    blocked=blocked_hosts(data,now,load('maintenance/state.json'))
    discovery=load('discovery/state.json')
    blocked.update(blocked_hosts(data,now,{'discoveryHolds':discovery.get('holds',{})}))
    observations={}
    with ThreadPoolExecutor(max_workers=8) as pool:
        for batch in pool.map(lambda x:read_host(*x,blocked), selected.items()):
            observations.update(batch)
    if not observations: return
    output=merge(data,facilities,observations,stamp())
    recovery=output['monitor']['recovery']
    for x in recovery['attempted']:print('Recovery reading',x['url'],x['result'],flush=True)
    for x in recovery['held']:print('Recovery held',x['url'],x['reason'],flush=True)
    print('Primary read:',recovery['primaryBefore'],'->',recovery['primaryAfter'],
          'requested',len(recovery['attempted']),'held',len(recovery['held']),flush=True)
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(output,indent=2,ensure_ascii=False)+'\n');tmp.replace(path)

if __name__=='__main__':main()
