import copy,json,os
from pathlib import Path
from unittest import TestCase
from discovery import ai_search as a, events, funding, quality, free_models
from monitoring import contract_sync
from automation import health

NOW='2026-12-20T08:00:00+00:00'
TITLE='Australian photonics foundry raises $12 million in Series A funding'
URL='https://example.au/news/photonics-series-a'
class V30(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facilities=a.read('data/facilities.json')
        cls.audit=a.read('data/audit.json')
    def item(self,title=TITLE,url=URL,body='Australian photonics foundry raises $12 million in Series A funding for wafer fabrication.'):
        return a.candidate(dict(url=url,title=title,content=body),dict(id='capital',facilityId=None,kind='funding'),self.facilities,set(),NOW)[0]
    def test_same_news_changed_excerpt(self):
        x=self.item();y=self.item(body='Australian photonics foundry raises $12 million in Series A funding to expand wafer fabrication in Sydney.')
        self.assertNotEqual(x['snippetSha256'],y['snippetSha256']);self.assertEqual(x['id'],y['id'])
        rows={};a.merge(rows,x);a.merge(rows,y)
        self.assertEqual(len(rows),1);self.assertEqual(len(rows[y['id']]['snippetDigests']),2)
        self.assertNotEqual(x['id'],self.item(title=TITLE.replace('Series A','Series B'))['id'])
    def test_generic_list_not_merged(self):
        x=self.item(title='Australian photonics funding opportunities and grant recipients',url='https://example.au/portfolio')
        y=self.item(title='Australian photonics funding opportunities and grant recipients',url='https://example.au/portfolio',body='Australian photonics foundry raises $13 million in Series B funding for wafer fabrication.')
        self.assertNotEqual(x['id'],y['id'])
        self.assertIsNone(quality.event_headline(TITLE,'https://example.au/news'))
    def test_cross_channel_clusters_only_unreviewed(self):
        x=self.item()
        direct=dict(id='direct-one',method='funding detail',reviewRequired=True,headline=TITLE,url=URL+'?utm_source=x',lastSeen=NOW)
        out=events.reconcile({'leads':[direct]}, {'candidates':[x]},events=[])
        self.assertEqual(out['summary']['pendingClusters'],1)
        self.assertEqual(out['summary']['pendingSourceObservations'],2)
        self.assertEqual(out['summary']['reviewedEvents'],0)
    def test_explicit_contract_amendment_id(self):
        self.assertEqual(funding.award_id('CN1234567-A1'),funding.award_id('CN1234567'))
        self.assertIsNone(funding.award_id('CN1234567 CN1234568'))
    def test_model_cannot_switch_evidence_lane(self):
        item=(dict(id='id',kind='funding lead'),'Australian photonics fabrication facility')
        model='example/safe:free'
        response=dict(model=model,usage=dict(cost=0),choices=[dict(message=dict(content=json.dumps([dict(id='id',label='facility evidence candidate',quote='photonics fabrication')])) )])
        self.assertEqual(free_models.validate_response(response,model,[item]),{})
    def test_physical_change_required(self):
        self.assertFalse(quality.physical_change('The Australian semiconductor fabrication facility offers access and services.'))
        self.assertTrue(quality.physical_change('An Australian university commissioned a microfabrication facility with photolithography.'))
    def test_finance_reserved(self):
        chosen=a.plan(self.facilities,self.audit,a.empty(),NOW)
        self.assertGreaterEqual(sum(q['facilityId'] is not None and q['kind']=='funding' for q in chosen),8)
    def test_no_fabricated_read_on_contract_migration(self):
        from scripts.setup import PINNED
        path=os.environ.get('FAB_PINNED_AUDIT') or (PINNED if PINNED.exists() else None)
        if not path:self.skipTest('requires pinned archive before registry hydration')
        base=a.read(path);old=copy.deepcopy(base)
        out=contract_sync.sync(base,self.facilities,NOW)
        self.assertEqual(base,old)
        if out is base:
            # After the first release the archive already carries the contract.
            self.assertEqual(out['runs'],old['runs'])
        else:
            self.assertEqual(out['runs'][1:],old['runs'][:51])
            self.assertEqual(out['runs'][0]['recovery']['attempted'],[])
            self.assertEqual(out['runs'][0]['recovery']['mode'],'registry migration (no page requests)')
        self.assertEqual(out['monitor']['summary']['documentedFabGroups'],46)
        readings={**out['sources'],**out['supplementarySources']}
        for u,r in {**old['sources'],**old['supplementarySources']}.items():
            self.assertEqual(readings[u].get('checked'),r.get('checked'))
            self.assertEqual(readings[u].get('result'),r.get('result'))
    def test_held_or_degraded_does_not_refresh_success(self):
        s={'lanes':{}}
        health.result(s,'index',NOW,'ok')
        health.result(s,'index','2026-12-21T08:00:00+00:00','degraded')
        health.result(s,'index','2026-12-22T08:00:00+00:00','held (quota or freshness)')
        self.assertEqual(s['lanes']['index']['lastSuccess'],NOW)
        self.assertEqual(s['lanes']['index']['consecutiveFailures'],1)
        self.assertEqual(s['lanes']['index']['firstObserved'],NOW)
