import copy,json,unittest
from datetime import datetime,timedelta
from pathlib import Path
from unittest.mock import patch
from automation import quota,health
from discovery import ai_search as a,events,funding
from maintenance import ai_repair
from maintenance.discovery import Crawler,Reply
from scripts import ops_store
from monitoring import engine
NOW='2026-12-20T08:00:00+00:00'
def read(p):return json.loads(Path(p).read_text())
class V29(unittest.TestCase):
    def setUp(self):
        self.f=read('data/facilities.json');self.audit=read('data/audit.json')
    def test_same_url_distinct_awards_even_known_url(self):
        q=dict(id='grant-federal',kind='funding',facilityId=None)
        u='https://example.org/awards'
        candidates={}
        for award in ('GA123456','GA234567','GA123456'):
            item=a.candidate(dict(url=u,title='Australian photonics grant awarded',content=f'{award} Australia semiconductor fabrication grant awarded'),q,self.f,{u},NOW)
            self.assertIsNotNone(item)
            a.merge(candidates,item[0])
        self.assertEqual(len(candidates),2)
        self.assertEqual(len({x['sourceId'] for x in candidates.values()}),1)
        a.verify({**a.empty(),'candidates':list(candidates.values())},self.f)
        self.assertEqual(events.reconcile({'leads':[]},{'candidates':list(candidates.values())},[])['summary']['pendingClusters'],2)
    def test_legacy_review_links_preserved(self):
        old=read('discovery/ai-state.json');new=a.migrate(old,self.audit,NOW)
        self.assertEqual(events.reconcile(read('discovery/state.json'),old)['summary'],events.reconcile(read('discovery/state.json'),new)['summary'])
        self.assertEqual(len(new['candidates']),len(old['candidates']))
    def test_expired_index_fallback(self):
        c=next(x for x in engine.registry() if x['facilityId']=='across-microfluidic-chip-fabrication' and x['scope']=='facility')
        body=' '.join(g[0] for g in c['anchors']);blocked=copy.deepcopy(self.audit);blocked['sources'][c['url']]['result']='HTTP 403';x=a.indexed_fallback({'url':c['url'],'content':body},{'facilityId':c['facilityId']},blocked,NOW)
        self.assertIsNotNone(x)
        s=a.migrate({**a.empty(),'indexedFallbacks':[x]},blocked,(datetime.fromisoformat(NOW)+timedelta(days=15)).isoformat())
        self.assertEqual(s['indexedFallbacks'][0]['availability'],'expired');a.verify(s,self.f)
    def test_quota_overlapping_jobs_and_new_day(self):
        old=dict(schemaVersion=1,month='2026-12',monthReserved=54,day='2026-12-20',dayReserved=54,reservations={})
        one,n=quota.allocate(old,NOW,'a',5);self.assertEqual(n,5)
        two,n=quota.allocate(one,NOW,'b',36);self.assertEqual(n,1)
        self.assertEqual(quota.allocate(two,NOW,'b',3)[1],0)
        self.assertEqual(quota.allocate(two,'2026-12-21T00:00:00+00:00','c',36)[1],36)
    def test_mixed_smoke(self):
        q=a.plan(self.f,self.audit,a.empty(),NOW,3,'mixed')
        self.assertEqual({x['kind'] for x in q},{'index fallback','facility','funding'})
    def test_triage_fenced_json_and_provider_failure(self):
        from discovery import free_models as f
        items=[({'id':'one'},'Australian semiconductor fabrication')]
        model='example/safe:free'
        response={'model':model,'usage':{'cost':'0'},'choices':[{'message':{'content':'```json\n'+json.dumps([{'id':'one','label':'facility evidence candidate','quote':'Australian semiconductor fabrication'}])+'\n```'}}]}
        self.assertEqual(f.validate_response(response,model,items),{'one':'facility evidence candidate'})
        response['usage']['cost']=0.01
        with self.assertRaisesRegex(f.Failure,'zero cost not confirmed'):f.validate_response(response,model,items)
    def test_provider_reader_has_deadline(self):
        class Response:
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read1(self,n):return b' '
        class Opener:
            def open(self,*args,**kwargs):return Response()
        with patch.object(a,'build_opener',return_value=Opener()),patch.object(a.time,'monotonic',side_effect=[0,36]):
            with self.assertRaisesRegex(a.ProviderFailure,'response deadline exceeded'):
                a.post(a.TAVILY,'fake',{})
    def test_ops_integrity(self):
        raw=ops_store.encode({p:'{}' for p in ops_store.FILES});m=ops_store.metadata(raw)
        self.assertEqual(set(ops_store.validate(raw,m)),set(ops_store.FILES))
        with self.assertRaises(ValueError):ops_store.validate(raw+b' ',m)
    def test_health_failure_retains_last_success(self):
        s={'lanes':{}};health.result(s,'audit',NOW,'ok')
        health.result(s,'audit','2026-12-21T00:00:00+00:00','failed','exit 1')
        self.assertEqual(s['lanes']['audit']['lastSuccess'],NOW)
        self.assertEqual(s['lanes']['audit']['consecutiveFailures'],1)
    def test_detail_identity_separates_announcements(self):
        u='https://example.org/news'
        self.assertNotEqual(funding.lead_identity(u,'Series A funding','funding detail',version=2),funding.lead_identity(u,'Series B funding','funding detail',version=2))
    def test_ai_repair_requires_body_identity_and_facility_anchors(self):
        fid='across-microfluidic-chip-fabrication'
        c=next(x for x in engine.registry() if x['facilityId']==fid and x['scope']=='facility')
        u='https://example.org/alternative'
        x=dict(id=a.identity(u),url=u,urlKey=u,kind='facility or project lead',searchedFacilityIds=[fid],queryIds=['facility:'+fid])
        body='Australian Centre for Research on Separation Science University of Tasmania '+ ' '.join(g[0] for g in c['anchors'])
        def response(url,limit):
            if url.endswith('robots.txt'):return Reply('ok','User-agent: *\nAllow: /','text/plain',200)
            return Reply('ok','<html><body>'+body*10+'</body></html>','text/html',200)
        crawler=Crawler(ai_repair.POLICY,{},request=response,sleep=lambda _:None)
        state=ai_repair.build(self.f,self.audit,{'candidates':[x]},ai_repair.empty(),NOW,crawler)
        self.assertEqual(len(state['proposals']),1)
        self.assertEqual(state['proposals'][0]['matchedContracts'],[c['id']])
        self.assertTrue(ai_repair.verify(state))
        self.assertEqual(sum(self.audit['monitor']['summary']['failover']['groupScopes'].values()),46)
