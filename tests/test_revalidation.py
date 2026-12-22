import copy,json,unittest
from datetime import datetime,timedelta
from pathlib import Path
from unittest.mock import patch
from collections import Counter
from census import registry,counted_ids
from discovery import revalidation as r,ai_search as ai
from discovery.engine import build
from maintenance.discovery import Crawler,Reply,origin

NOW='2026-12-20T08:00:00+00:00'
LATER=(datetime.fromisoformat(NOW)+timedelta(days=8)).isoformat()
def read(p):return json.loads(Path(p).read_text())
def body(anchors):return ' '.join(x[0] for x in anchors)+' manufacturing facility microfabrication production'
class RevalidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facilities=read('data/facilities.json');cls.audit=read('data/audit.json');cls.targets=r.catalog()
    def test_targets_and_count_scope(self):
        reps=counted_ids();c=registry()
        self.assertEqual(len(reps),46);self.assertEqual(len(self.facilities),96)
        other={f['id'] for f in self.facilities if f['id'] not in reps and c['decisions'][f['id']]['classification']!='Project'}
        self.assertEqual({t['facilityId'] for t in self.targets.values() if t['facilityId']},other)
        self.assertEqual(len([t for t in self.targets.values() if t['priority']==0]),10)
        self.assertEqual(c['decisions']['finisar-australia-wavelength-management']['classification'],'Packaging/assembly')
        self.assertNotIn('trajan-ringwood',c['decisions'])
        self.assertEqual(len(self.targets),55)
        self.assertEqual(sum(bool(t.get('releaseReview')) for t in self.targets.values()),13)
        self.assertEqual(self.targets['ecu-esri']['relatedWatchIds'],['ecu-satellite-cleanroom'])
        self.assertEqual(self.targets['diraq-commercial-quantum-laboratory']['relatedFacilityIds'],['anff-nsw-unsw'])
    def test_release_reviews_all_cases_and_historical_aliases(self):
        class Fake:
            exhausted=False;log=[];holds={}
            def get(self,u):return Reply('robots unavailable or disallowed')
        out=r.direct(r.empty(),self.targets,NOW,Fake(),True)
        self.assertEqual({x['targetId'] for x in out['lastRun']['checks']},{t['id'] for t in self.targets.values() if t.get('releaseReview')})
        r.verify(out,self.targets,'direct')
        t=self.targets['ecu-esri'];state=r.empty()
        self.assertTrue(r.index_observation(state,t,{'url':'https://example.org/methods','title':'ECU Electron Science Research Institute','content':'New nanofabrication equipment relocation and sputtering'},NOW))
        self.assertTrue(r.index_observation(state,t,{'url':'https://example.org/lifecycle','title':'ECU Spectroscopy and Surface Science Research Facility','content':'Cleanroom repurposed after equipment relocation'},NOW))
        self.assertFalse(r.index_observation(state,t,{'url':'https://example.org/other','title':'ESRI geographic software','content':'Unrelated manufacturing'},NOW))
        self.assertEqual(r.pending_targets(None,state,self.targets),['ecu-esri'])
    def test_direct_403_switch_and_no_duplicate_checks(self):
        t=self.targets['biomedical-materials-translational-facility'];calls=[]
        def fetch(url,limit):
            calls.append(url)
            if url.endswith('robots.txt'):return Reply('ok','User-agent: *\nAllow: /','text/plain',200)
            if origin(url)==origin(t['sources'][0]['url']):return Reply('HTTP 403',http=403)
            source=next(s for s in t['sources'] if s['url']==url)
            return Reply('ok','<html><body>'+body(source['anchors'])*50+'</body></html>','text/html',200)
        c=Crawler(r.POLICY,{},request=fetch,sleep=lambda _:None)
        state=r.direct(r.empty(),{t['id']:t},NOW,c)
        row=state['lastRun']['checks'][0]
        self.assertEqual(row['checks'][0]['result'],'HTTP 403')
        self.assertEqual(origin(row['activeSource']),'research.csiro.au')
        self.assertIn(origin(t['sources'][0]['url']),state['holds'])
        self.assertEqual(calls.count(t['sources'][0]['url']),1)
        self.assertEqual(state['changes'],{})
        r.verify(state,self.targets,'direct')
    def test_no_context_only_failover(self):
        t=copy.deepcopy(self.targets['trajan-ringwood']);t['sources']=[t['sources'][0],t['sources'][2]]
        class Fake:
            exhausted=False;log=[];holds={}
            def get(self,u):
                if u==t['sources'][0]['url']:return Reply('HTTP 403',http=403)
                return Reply('ok',body(t['sources'][1]['anchors']),'text/plain',200)
        out=r.direct(r.empty(),{t['id']:t},NOW,Fake())
        self.assertIsNone(out['targets'][t['id']]['activeSource'])
        self.assertEqual(out['lastRun']['checks'][0]['checks'][1]['result'],'context anchor matched')
    def test_unchanged_and_replayed_content_and_cross_channel_dedup(self):
        t=self.targets['trajan-ringwood'];u=t['sources'][0]['url'];s=r.empty()
        a='Trajan Ringwood microchannel fabrication facility';b=a+' commissioned new device production'
        self.assertTrue(r.record(s,t,u,a,NOW,'direct'))
        r.record(s,t,u,a,LATER,'direct');self.assertEqual(len(s['changes']),0)
        r.record(s,t,u,b,LATER,'direct');r.record(s,t,u,b,LATER,'direct')
        r.record(s,t,u,a,LATER,'direct');self.assertEqual(len(s['changes']),1)
        i=r.empty();r.record(i,t,'https://example.org/new',b,NOW,'index')
        self.assertEqual(r.pending_targets(s,i,self.targets),[t['id']])
        r.verify(s,self.targets,'direct');r.verify(i,self.targets,'index')
    def test_index_rechecks_known_url_without_candidate_or_count(self):
        t=self.targets['trajan-ringwood'];s=r.empty()
        u=t['sources'][0]['url']
        self.assertTrue(r.index_observation(s,t,{'url':u,'title':'Trajan Ringwood','content':'microchannel device manufacture'},NOW))
        self.assertFalse(s['changes'])
        self.assertFalse(r.index_observation(s,t,{'url':'https://example.org/foreign','title':'Trajan Penang','content':'microchannel manufacture'},NOW))
        self.assertTrue(r.index_observation(s,t,{'url':'https://example.org/new','title':'Trajan Ringwood','content':'microchannel manufacture'},NOW))
        self.assertEqual(len(s['changes']),1)
        self.assertTrue(r.index_observation(s,t,{'url':'https://www.example.org/new?utm_source=x','title':'Trajan Ringwood','content':'microchannel manufacture'},NOW))
        self.assertEqual(len(s['changes']),1)
        r.verify(s,self.targets,'index')
    def test_history_preserved_on_offline_reconcile(self):
        old=read('discovery/state.json');old['reviewWatch']=r.empty()
        new=build(self.facilities,self.audit,old,NOW)
        self.assertEqual(new['reviewWatch'],old['reviewWatch'])
    def test_fair_rotation_and_budget(self):
        state=r.empty()
        class Fake:
            exhausted=False;holds={};log=[]
            def get(self,u):return Reply('robots unavailable or disallowed')
        seen=set()
        for d in range(0,30,3):
            now=(datetime.fromisoformat(NOW)+timedelta(days=d)).isoformat()
            r.direct(state,self.targets,now,Fake())
            self.assertLessEqual(len(state['lastRun']['checks']),8)
            seen.update(t['targetId'] for t in state['lastRun']['checks'])
        self.assertEqual(seen,set(self.targets))
        self.assertEqual(len(state['changes']),0)
    def test_index_query_lane_within_existing_quota(self):
        t=self.targets['trajan-ringwood']
        q=dict(id='review:'+t['id'],kind='revalidation',facilityId=None,watchId=t['id'],query=t['query'])
        with patch.object(ai,'plan',return_value=[q]):
            state=ai.run(self.facilities,self.audit,ai.empty(),NOW,'fake',transport=lambda *_:{'results':[{'url':'https://example.org/new','title':'Trajan Ringwood','content':'microchannel device manufacture'}]})
        self.assertEqual(state['budget']['dayAttempts'],1)
        self.assertEqual(state['candidates'],[])
        self.assertEqual(r.pending_targets(None,state['reviewWatch'],self.targets),[t['id']])
        self.assertEqual(state['lastRun']['attempts'][0]['reviewMatches'],1)
        ai.verify(state,self.facilities)
