"""Validate source provenance, identity, scope and non-promotion."""
import json,re
from pathlib import Path
from collections import Counter
from .engine import STATE,ROOT,POLICY,load_registry
from maintenance.discovery import origin,safe_link
from maintenance.state import canonical
from census import registry as census_registry

def verify(state,audit,facilities):
    reg={r['id']:r for r in load_registry()};s=state['summary']
    assert state['version']=='2.6.1' and state['monitorAt']==audit['monitor']['at']
    assert s['registeredSources']==len(reg) and s['registeredBySector']==dict(Counter(r['sector'] for r in reg.values()))
    assert s['registeredByRegion']==dict(Counter(r['region'] for r in reg.values()))
    assert s['checked']==len(state['checks'])<=POLICY['maxSeeds'] and s['readable']==sum(x['result']=='ok' for x in state['checks'])
    assert s['requests']==len(state['requests'])<=POLICY['maxRequests']
    assert all(n<=POLICY['maxHostRequests'] for n in Counter(origin(x['url']) for x in state['requests']).values())
    assert s['checkedBySector']==dict(Counter(x['sector'] for x in state['checks']))
    assert len({c['sourceId'] for c in state['checks']})==len(state['checks'])
    assert set(state['sourceHistory'])<=reg.keys() and s['sourcesEverChecked']==len(state['sourceHistory'])
    assert s['sourcesEverReadable']==sum(bool(r.get('lastSuccess')) for r in state['sourceHistory'].values())
    for c in state['checks']:
        seed=reg[c['sourceId']]
        assert c['url']==seed['url'] and c['sector']==seed['sector'] and c['region']==seed['region'] and c['detailAttempts']<=POLICY['maxCandidatesPerSeed']
    known={canonical(u) for u in set(audit['sources'])|set(audit.get('supplementarySources',{}))}
    ids={f['id'] for f in facilities};groupids={g['id'] for g in census_registry()['groups']}
    decision_list=json.loads((ROOT/'dispositions.json').read_text())
    dispositions={r['leadId']:r for r in decision_list};assert len(dispositions)==len(decision_list)
    assert all(d['decision'] in ('rejected','duplicate','reviewed','accepted into census') and d['reviewedAt'] and d['rationale'] for d in dispositions.values())
    assert all(d.get('groupId') in groupids for d in dispositions.values() if d['decision'] in ('duplicate','accepted into census'))
    leads=state['leads'];assert len(leads)<=POLICY['maxLeads'] and len({x['id'] for x in leads})==len(leads)
    for x in leads:
        seed=reg[x['sourceId']]
        assert re.fullmatch('[a-f0-9]{24}',x['id']) and origin(x['url'])==origin(seed['url'])
        assert safe_link(seed['url'],x['url'],{origin(seed['url'])})==x['url']
        assert x['method'] in ('listing fragment','watch page') or canonical(x['url']) not in known
        assert (x['method'] in ('listing fragment','watch page'))==(x['url']==seed['url'])
        assert len(x['headline'])<=180 and x['disposition']==dispositions.get(x['id'],{}).get('decision','pending')
        assert x['reviewRequired']==(x['disposition']=='pending')
        assert x.get('review')==dispositions.get(x['id'])
        assert all(m['facilityId'] in ids and (m['groupId'] is None or m['groupId'] in groupids) for m in x['possibleDuplicates'])
        if x['method']=='watch page':assert seed['kind']=='watch' and x['status'].startswith('watch source') and not x['signals'] and re.fullmatch('[a-f0-9]{64}',x['digest'])
        if x['status'].startswith('body-supported'):assert {'fabrication','facility','australian context'}<=set(x['signals']) and re.fullmatch('[a-f0-9]{64}',x['digest'])
    assert s['pendingLeads']==sum(x['reviewRequired'] for x in leads)
    assert s['bodySupported']==sum(x['reviewRequired'] and x['status'].startswith('body-supported') for x in leads)
    assert s['possibleDuplicates']==sum(x['reviewRequired'] and bool(x['possibleDuplicates']) for x in leads)
    print('Discovery verified:',s)
if __name__=='__main__':verify(json.loads(STATE.read_text()),json.loads(Path('audit.json').read_text()),json.loads(Path('facilities.json').read_text()))
