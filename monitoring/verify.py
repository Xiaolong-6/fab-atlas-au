"""Release gate: validate generated audit and reconcile counts against original records."""
import json
from pathlib import Path
from .engine import registry, validate_registry

def verify(data,facilities):
    validate_registry(facilities)
    primary={u for f in facilities for u in f['sources']}
    assert set(data['sources'])==primary
    monitor=data['monitor']
    run=data['runs'][0]
    assert monitor['at']==run['at']
    assert set(run['results'])==primary
    assert run['read']==sum(v=='ok' for v in run['results'].values())
    assert run['total']==len(primary)
    assert monitor['summary']['primaryRead']==run['read']
    assert monitor['summary']['primaryTotal']==len(primary)
    assert {r['facilityId'] for r in monitor['facilities']}=={f['id'] for f in facilities}
    assert len(monitor['facilities'])==len(facilities)
    assert sum(monitor['summary']['coverage'].values())==len(facilities)
    contracts={c['id']:c for c in registry()}
    readings={**data['sources'],**data['supplementarySources']}
    assert set(data['sources']).isdisjoint(data['supplementarySources'])
    assert monitor['summary']['supplementaryTotal']==len(data['supplementarySources'])
    assert monitor['summary']['supplementaryRead']==sum(r['result']=='ok' for r in data['supplementarySources'].values())
    seen=set()
    for row in monitor['facilities']:
        scopes=set()
        for e in row['evidence']:
            c=contracts[e['contractId']]
            assert c['facilityId']==row['facilityId'] and c['url']==e['url'] and c['scope']==e['scope']
            assert c['id'] not in seen; seen.add(c['id'])
            r=readings[c['url']]
            matched=r['result']=='ok' and c['id'] in r.get('contractMatches',[])
            assert (e['result']=='matched')==matched
            if matched: scopes.add(c['scope'])
        assert row['status']==next((s for s in ('facility','project','documentary') if s in scopes),'unverified')
    assert seen==set(contracts)
    assert monitor['summary']['alerts']==len(monitor['alerts'])
    assert monitor['summary']['deferred']==sum(r['result']=='deferred' for r in readings.values())
    print('Monitoring report verified:',monitor['summary'])

if __name__=='__main__':
    verify(json.loads(Path('audit.json').read_text()),json.loads(Path('facilities.json').read_text()))
