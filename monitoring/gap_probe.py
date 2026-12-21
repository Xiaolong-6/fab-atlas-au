"""Release-only reviewed alternative check. No bypass or synthetic observation."""
import json
from pathlib import Path
from datetime import datetime,timezone
from maintenance.state import blocked_hosts
from maintenance.discovery import origin
from monitoring import engine,refresh,contract_sync
from monitoring.verify import verify
from census import counted_ids
from discovery.revalidation import inherited_holds
from scripts.audit_store import atomic_write

def main():
    p=Path('data/audit.json');f=json.loads(Path('data/facilities.json').read_text())
    now=datetime.now(timezone.utc).isoformat(timespec='seconds')
    base=contract_sync.sync(json.loads(p.read_text()),f,now)
    rows={r['facilityId']:r for r in base['monitor']['facilities']}
    gaps={i for i in counted_ids() if rows[i]['failover']['scope']!='facility'}
    readings={**base['sources'],**base['supplementarySources']}
    # First check a newly added strict facility contract against a previously
    # successful endpoint; never retry a denied source or override host hold.
    targets={}
    for c in engine.registry():
        r=readings[c['url']]
        if c['facilityId'] in gaps and c['scope']=='facility' and (
            (c['id'] in r.get('pendingContracts',[]) and r['result']=='ok' and not r.get('lastFailure')) or
            (r['result']=='not yet checked' and engine.due(r,now))):
            targets.setdefault(origin(c['url']),[]).append(c['url'])
    held=blocked_hosts(base,now,json.loads(Path('maintenance/state.json').read_text()))
    direct=json.loads(Path('discovery/state.json').read_text())
    repair=json.loads(Path('maintenance/ai-repair-state.json').read_text())
    for host,h in {**inherited_holds(direct),**repair.get('holds',{})}.items():
        if datetime.fromisoformat(h['until'])>datetime.fromisoformat(now):held.setdefault(host,h['reason'])
    observations={}
    for host,urls in sorted(targets.items()):
        if host and host not in held:
            observations.update(refresh.read_host(host,sorted(set(urls))[:refresh.MAX_PER_HOST],held))
    out=refresh.merge(base,f,observations,datetime.now(timezone.utc).isoformat(timespec='seconds')) if observations else base
    verify(out,f)
    atomic_write(p,(json.dumps(out,indent=2,ensure_ascii=False)+'\n').encode())
    print(json.dumps({'gapsBefore':sorted(gaps),'gapChecks':{u: x.get('reading',{}).get('result',x.get('held')) for u,x in observations.items()},
                      'facilityGroupsAfter':out['monitor']['summary']['failover']['groupScopes'].get('facility',0),
                      'gapsAfter':[r['facilityId'] for r in out['monitor']['facilities'] if r['facilityId'] in counted_ids() and r['failover']['scope']!='facility']},ensure_ascii=False),flush=True)
if __name__=='__main__':main()
