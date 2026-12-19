"""One-time candidate refinement of a same-day real-network run.

Never re-attempt failed/blocked URLs; only collect newly registered public URLs
and successful URLs whose evidence rules changed. Keep real per-URL timestamps.
Not part of scheduled monitoring.
"""
from collections import defaultdict
import datetime
import json
import sys
from urllib.parse import urlsplit
from pathlib import Path
from check import collect, compare, SUPPORT, RELATED, supporting_sources
from . import engine
from .verify import verify

def grouped(contracts):
    out=defaultdict(list)
    for c in contracts: out[c['url']].append(c)
    return {u:sorted(cs,key=lambda c:c['id']) for u,cs in out.items()}

def main(baseline_contract_path):
    p=Path('audit.json')
    data=json.loads(p.read_text())
    previous=data['runs'][0]
    now=datetime.datetime.now(datetime.timezone.utc)
    stamp=now.isoformat(timespec='seconds')
    assert now-datetime.datetime.fromisoformat(previous['at'])<datetime.timedelta(hours=24), 'Candidate baseline older than 24h'
    old=grouped(json.loads(Path(baseline_contract_path).read_text())['contracts'])
    current=grouped(engine.registry())
    facilities=json.loads(Path('facilities.json').read_text())
    engine.validate_registry(facilities)
    primary={u for f in facilities for u in f['sources']}
    urls=primary|set(current)|{v[0] for v in {**SUPPORT,**RELATED}.values()}
    original={**data['sources'],**data.get('supplementarySources',{})}
    # Reuse actual successful observations only for identical evidence rules.
    targets={u for u in urls if u not in original or (old.get(u,[])!=current.get(u,[]) and original[u]['result']=='ok')}
    limited={urlsplit(u).hostname:r for u,r in original.items() if r.get('http')==429}
    blocked={u for u in targets if urlsplit(u).hostname in limited}
    print('Targeted candidate rechecks:',len(targets-blocked),'host-limited:',len(blocked),flush=True)
    fetched=collect(targets-blocked)
    for u in blocked:
        fetched[u]={'result':'host rate limited','http':429,'retryAfter':limited[urlsplit(u).hostname].get('retryAfter')}
    records={u:original[u] for u in urls-targets}
    events={u:previous['events'].get(u,'unchanged' if original[u]['result']=='ok' else 'unconfirmed') for u in urls-targets}
    for a in data['monitor']['alerts']:
        if a.get('url') in events and a['type']=='source changed':
            events[a['url']]='changed'
        elif a.get('url') in events and a['type']=='source missing':
            events[a['url']]='missing'
    for u in sorted(targets):
        new=fetched[u]
        records[u],events[u]=compare(original.get(u,{}),new,stamp)
        records[u].update(engine.schedule(original.get(u,{}),new,stamp))
        if events[u]=='unchanged' and previous['events'].get(u)=='changed':
            events[u]='changed'
            for k in ('added','removed'):
                records[u][k]=original[u].get(k,[])
    monitor=engine.report(facilities,records,{},stamp,events)
    monitor['refinement']={'initialAt':previous['at'],'refinedAt':stamp,'rechecked':sorted(targets-blocked),'hostLimited':sorted(blocked),
        'retainedObservations':len(urls-targets)}
    run=dict(at=stamp,read=sum(records[u]['result']=='ok' for u in primary),total=len(primary),
             events={u:events[u] for u in sorted(primary)},results={u:records[u]['result'] for u in sorted(primary)},
             support=supporting_sources(records),diffs={u:{k:records[u][k] for k in ('added','removed')} for u in primary if events[u]=='changed'},
             monitorSummary=monitor['summary'],refinement=monitor['refinement'])
    output=dict(sources={u:records[u] for u in sorted(primary)},supplementarySources={u:records[u] for u in sorted(urls-primary)},
                monitor=monitor,runs=[run]+data['runs'][1:52])
    verify(output,facilities)
    p.write_text(json.dumps(output,indent=2)+'\n')

if __name__=='__main__':
    assert len(sys.argv)==2
    main(sys.argv[1])
