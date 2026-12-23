"""Release gate: validate generated audit and reconcile counts against original records."""
import json
from pathlib import Path
from .engine import registry, validate_registry, denied
from . import failover
from datetime import datetime, timedelta

def verify(data,facilities):
    validate_registry(facilities)
    primary={u for f in facilities for u in f['sources']}
    assert set(data['sources'])==primary
    monitor=data['monitor']
    run=data['runs'][0]
    assert monitor['at']==run['at']
    assert set(run['results'])==primary
    assert all(v==data['sources'][u]['result'] for u,v in run['results'].items())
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
    if 'recovery' in monitor:
        rec=monitor['recovery']
        assert run['recovery']==rec
        assert rec['mode'] in ('targeted recovery','registry migration (no page requests)')
        if rec['mode']!='targeted recovery':assert not rec['attempted'] and not rec['held']
        assert rec['primaryAfter']==run['read']
        assert rec['retained']+len(rec['attempted'])==len(readings)
        attempted={a['url']:a for a in rec['attempted']}
        held={h['url']:h for h in rec['held']}
        assert len(attempted)==len(rec['attempted']) and len(held)==len(rec['held'])
        assert not set(attempted)&set(held)
        assert set(attempted)|set(held)<=set(readings)
        assert len(attempted)+len(held)<=32
        assert 0<=rec['primaryBefore']<=len(primary)
        for u,a in attempted.items():
            assert readings[u]['result']==a['result'] and readings[u]['lastAttempt']==a['at']
            assert a['primary']==(u in primary)
            assert datetime.fromisoformat(a['at'])<=datetime.fromisoformat(monitor['at'])
        for u,h in held.items():
            assert readings[u]['nextAttempt']==h['nextAttempt']
            assert readings[u]['holdReason'].endswith('no page request')
            assert readings[u].get('lastAttempt')!=h['at']
        assert rec['primaryAfter']==rec['primaryBefore']+sum(
            (a['result']=='ok')-(a['previous']=='ok') for a in attempted.values() if a['primary'])
    facilities_by_id={f['id']:f for f in facilities}
    seen=set()
    for row in monitor['facilities']:
        scopes=set()
        primary_urls=set(facilities_by_id[row['facilityId']]['sources'])
        assert row['primaryTotal']==len(primary_urls)
        assert row['primaryRead']==sum(readings[u]['result']=='ok' for u in primary_urls)
        assert row['alternativeMatches']==sum(e['url'] not in primary_urls and e['result']=='matched' for e in row['evidence'])
        for e in row['evidence']:
            c=contracts[e['contractId']]
            assert c['facilityId']==row['facilityId'] and c['url']==e['url'] and c['scope']==e['scope']
            assert e['anchorGroups']==c['anchors']
            assert c['id'] not in seen; seen.add(c['id'])
            r=readings[c['url']]
            assert e['lastRead']==r.get('read')
            assert e['nextAttempt']==r.get('nextAttempt')
            matched=r['result']=='ok' and c['id'] in r.get('contractMatches',[]) and c['id'] not in r.get('pendingContracts',[])
            assert (e['result']=='matched')==matched
            if c['id'] in r.get('pendingContracts',[]):assert e['result']=='not yet checked'
            if matched: scopes.add(c['scope'])
            recent = not denied(r) and not r.get('lastFailure') and (matched or (r['result']=='deferred' and c['id'] in r.get('contractMatches',[]) and c['id'] not in r.get('pendingContracts',[]))) and r.get('read') and datetime.fromisoformat(monitor['at'])-timedelta(days=8)<=datetime.fromisoformat(r['read'])<=datetime.fromisoformat(monitor['at'])
            assert e['recentMatch']==bool(recent)
        if 'failover' in monitor['summary']:
            assert row['failover']==failover.choose(primary_urls,row['evidence'],readings,monitor['at'])
            assert row['recentStatus']==row['failover']['scope']
        assert row['status']==next((s for s in ('facility','project','documentary') if s in scopes),'unverified')
    assert seen==set(contracts)
    assert monitor['summary']['recordsWithReadablePrimary']==sum(r['primaryRead']>0 for r in monitor['facilities'])
    assert monitor['summary']['recordsWithNoReadablePrimaryAndMatchedAlternative']==sum(r['primaryRead']==0 and r['alternativeMatches']>0 for r in monitor['facilities'])
    from collections import Counter
    from census import validate,counted_ids
    validate(facilities)
    counted=counted_ids()
    assert monitor['summary']['coverage']==dict(Counter(r['status'] for r in monitor['facilities']))
    assert monitor['summary']['documentedFabGroups']==len(counted)
    if 'failover' in monitor['summary']:
        assert monitor['summary']['failover']==failover.summary(monitor['facilities'],counted)
        assert sum(monitor['summary']['failover']['groupScopes'].values())==len(counted)
        assert monitor['summary']['http403']=={k:sum(r['result']=='HTTP 403' or r.get('http')==403 for r in data[key].values()) for k,key in [('primary','sources'),('supplementary','supplementarySources')]}
    assert monitor['summary']['fabGroupCoverage']==dict(Counter(r['status'] for r in monitor['facilities'] if r['facilityId'] in counted))
    assert monitor['summary']['recentCoverage']==dict(Counter(r['recentStatus'] for r in monitor['facilities']))
    assert monitor['summary']['hostBudgetSkipped']==sum(r['result']=='host time budget' for r in readings.values())
    assert monitor['summary']['hostRateLimited']==sum(r['result']=='host rate limited' for r in readings.values())
    assert monitor['summary']['pendingReview']==len(monitor['reviewQueue'])
    assert len({a['id'] for a in monitor['reviewQueue']})==len(monitor['reviewQueue'])
    assert monitor['summary']['alerts']==len(monitor['alerts'])
    assert monitor['summary']['deferred']==sum(r['result']=='deferred' for r in readings.values())
    print('Monitoring report verified:',monitor['summary'])

if __name__=='__main__':
    verify(json.loads(Path('data/audit.json').read_text()),json.loads(Path('data/facilities.json').read_text()))
