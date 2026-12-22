import copy
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from monitoring import failover, engine
from monitoring.refresh import plan, routes_changed
from census import counted_ids

NOW='2026-12-20T08:00:00+00:00'
P='https://www.example.edu.au/lab'
S='https://cms.example.edu.au/lab'
B='https://partner.org/lab'
D='https://archive.org/paper'

def evidence(url, scope='facility', read='2026-12-19T08:00:00+00:00'):
    return dict(contractId=url,url=url,scope=scope,recentMatch=True,lastRead=read,nextAttempt=NOW,result='matched')
def reading(e):
    return dict(result='ok',http=200,contractMatches=[e['contractId']],lastFailure=None)
def choose(es,rs):return failover.choose([P],es,rs,NOW)

class FailoverTest(TestCase):
    def setUp(self):
        self.es=[evidence(P),evidence(S),evidence(B),evidence(D,'documentary')]
        self.rs={e['url']:reading(e) for e in self.es}
    def test_primary_then_distinct_domain_then_recovery(self):
        self.assertEqual(choose(self.es,self.rs)['route'],'primary')
        self.rs[P].update(result='HTTP 403',http=403,lastFailure='HTTP 403')
        selected=choose(self.es,self.rs)
        self.assertEqual(selected['route'],'distinct-domain fallback')
        self.assertEqual(selected['active']['url'],B)
        self.assertEqual(selected['blockedPrimary'],[P])
        self.assertEqual(selected['otherFreshSites'],['example.edu.au'])
        self.rs[P]=reading(self.es[0])
        self.assertEqual(choose(self.es,self.rs)['active']['url'],P)
    def test_same_domain_is_not_independent(self):
        self.rs[P].update(result='HTTP 403',http=403)
        self.rs[B].update(result='anchor mismatch')
        self.assertEqual(choose(self.es,self.rs)['route'],'same-domain fallback')
        self.assertEqual(failover.site(P),failover.site(S))
    def test_stale_pending_failed_cannot_inherit(self):
        self.es[0]['lastRead']='2026-12-11T08:00:00+00:00'
        self.rs[S]['pendingContracts']=[S]
        self.rs[B].update(result='deferred',lastFailure='HTTP 403')
        r=choose(self.es,self.rs)
        self.assertEqual(r['scope'],'documentary')
        self.assertEqual(r['active']['url'],D)
        self.rs[D]['contractMatches']=[]
        self.assertIsNone(choose(self.es,self.rs)['active'])
    def test_fresh_deferred_and_expiry(self):
        self.rs[P]['result']='deferred'
        self.assertEqual(choose(self.es,self.rs)['active']['url'],P)
        self.assertEqual(choose(self.es,self.rs)['active']['expiresAt'],'2026-12-27T08:00:00+00:00')
    def test_facility_fallback_beats_primary_documentary(self):
        self.es[0]['scope']='documentary'
        self.assertEqual(choose(self.es,self.rs)['scope'],'facility')
        self.assertEqual(choose(self.es,self.rs)['active']['url'],B)
    def test_duplicate_group_not_counted(self):
        row=dict(facilityId='rep',failover=choose(self.es,self.rs))
        alias=dict(facilityId='alias',failover=choose(self.es,self.rs))
        result=failover.summary([row,alias],{'rep'})
        self.assertEqual(result['groupScopes'],{'facility':1})
    def test_due_verified_fallback_prioritised_but_not_held(self):
        fid=next(iter(counted_ids()))
        contract=dict(id='backup',facilityId=fid,url=B,scope='facility')
        rows=[dict(facilityId=fid,status='facility',failover=dict(route='distinct-domain fallback',active=dict(scope='facility',expiresAt='2026-12-21T08:00:00+00:00')))]
        d=dict(sources={P:dict(result='HTTP 403',http=403)},supplementarySources={B:dict(result='ok',nextAttempt=NOW)},monitor=dict(facilities=rows))
        with patch('monitoring.engine.registry',return_value=[contract]):
            self.assertEqual(plan(d,NOW),{'partner.org':[B]})
            d['supplementarySources'][B]['nextAttempt']='2026-12-22T08:00:00+00:00'
            self.assertEqual(plan(d,NOW),{})
    def test_equal_aggregate_route_switch_persists(self):
        before=dict(facilities=[dict(facilityId='rep',failover=choose(self.es,self.rs))])
        self.rs[P].update(result='HTTP 403',http=403)
        after=dict(facilities=[dict(facilityId='rep',failover=choose(self.es,self.rs))])
        self.assertTrue(routes_changed(before,after))
        self.assertFalse(routes_changed(before,before))
    def test_baseline_review_covers_all_denials_and_preserves_groups(self):
        ledger=json.loads(Path('research/v2.6.6/403-review.json').read_text())
        self.assertEqual(len({r['url'] for r in ledger['items']}),49)
        self.assertEqual(sum(r['category']=='primary' for r in ledger['items']),42)
        self.assertTrue(all(r['records'] for r in ledger['items']))
        a=json.loads(Path('data/audit.json').read_text())
        self.assertEqual(set(a['sources']),{u for f in json.loads(Path('data/facilities.json').read_text()) for u in f['sources']})
        self.assertEqual(len(counted_ids()),45)
        for e in ledger['items']:
            self.assertIn(e['url'],{**a['sources'],**a['supplementarySources']})
        self.assertEqual(sum(a['monitor']['summary']['failover']['groupScopes'].values()),45)
