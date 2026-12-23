import json,unittest,copy
from pathlib import Path
from types import SimpleNamespace
from census import registry,summary,counted_ids
from discovery.engine import build,load_registry
from monitoring import engine
from monitoring import reader as check

def load(p):return json.loads(Path(p).read_text())
class RoadmapScope(unittest.TestCase):
    def setUp(self):
        self.f=load('data/facilities.json');self.audit=load('data/audit.json');self.r=registry()
    def test_no_scope_inflation(self):
        expected={'advanced-navigation-photonic-chip-project':'Project','altum-rf-sydney-lab':'Test/characterisation','macquarie-analog-devices-laboratory':'Test/characterisation','uts-quantum-materials-nanophotonics':'Shared/possible duplicate','rmit-combs-photonic-integration-labs':'Test/characterisation'}
        for i,c in expected.items():
            self.assertEqual(self.r['decisions'][i]['classification'],c)
            self.assertNotIn(i,counted_ids())
        self.assertEqual(self.r['decisions']['uts-quantum-materials-nanophotonics']['groupId'],'anff-nsw-uts')
        self.assertEqual(self.r['decisions']['sydney-nano-foundry']['groupId'],'sydney-nano-foundry')
        self.assertFalse(any('future-qubit-foundry'==f['id'] for f in self.f))
        n=next(f for f in self.f if f['id']=='uts-quantum-materials-nanophotonics')
        self.assertFalse(any('seki' in e.lower() or 'helios' in e.lower() for e in n['equipment']))
    def test_contract_ledger(self):
        known={c['id']:c for c in engine.registry()}
        known.update({k:v['contract'] for k,v in engine.retired_contracts().items()})
        for c in load('research/v2.6.3/added-contracts.json'):self.assertEqual(known[c['id']],c)
        for d in load('research/v2.6.3/roadmap-review.json'):
            self.assertTrue(d['officialSources'] and d['rationale'])
    def test_pending_contract_does_not_inherit_match(self):
        old={'result':'ok','digest':'a'*64,'terms':[],'contractMatches':['old'],'pendingContracts':['new']}
        good=dict(result='ok',http=200,digest='b'*64,terms=[],contractMatches=['new'])
        row,_=check.compare(old,good,'2026-12-20T05:30:00+00:00')
        self.assertNotIn('pendingContracts',row);self.assertEqual(row['contractMatches'],['new'])
        deferred,_=check.compare(old,{'result':'deferred'},'2026-12-20T05:30:00+00:00')
        self.assertEqual(deferred['pendingContracts'],['new'])

class DiscoveryRegression(unittest.TestCase):
    def setUp(self):
        self.f=load('data/facilities.json');self.audit=load('data/audit.json');self.seed=next(r for r in load_registry() if r['id']=='arc')
        self.a='2026-12-20T05:30:00+00:00';self.b='2026-12-28T05:30:00+00:00'
    def mock(self,pages):
        class Mock:
            exhausted=False;log=[];holds={}
            def get(self,url):
                self.log.append({'url':url})
                v=pages[url]
                return SimpleNamespace(status='ok',kind='text/html',body=v) if isinstance(v,str) else v
        return Mock()
    def test_unseen_links_not_starved_by_recent_links(self):
        u=self.seed['url'];title='New Australian wafer fabrication facility opens'
        details={u+'/'+x:title for x in ('a','b','c')}
        pages={u:''.join(f'<a href="{k}">{v}</a>' for k,v in details.items()),**details}
        first=build(self.f,self.audit,{},self.a,self.mock(pages),[self.seed])
        self.assertEqual(len(first['leads']),2)
        second=build(self.f,self.audit,first,self.b,self.mock(pages),[self.seed])
        self.assertEqual(len(second['leads']),3)
        self.assertEqual(second['checks'][0]['detailAttempts'],1)
    def test_budget_not_a_read(self):
        u=self.seed['url'];link=u+'/new';pages={u:f'<a href="{link}">New Australian wafer fabrication facility opens</a>',link:SimpleNamespace(status='request budget')}
        state=build(self.f,self.audit,{},self.a,self.mock(pages),[self.seed])
        self.assertEqual(state['checks'][0]['detailAttempts'],0);self.assertFalse(state['leads'])
    def test_directory_without_permalink_and_footer_noise(self):
        seed={**self.seed,'kind':'directory'}; u=seed['url']
        html='<p>Australian wafer fabrication facility in Brisbane, site access reviewed.</p><footer><p>Australian wafer fabrication facility fake footer.</p></footer>'
        state=build(self.f,self.audit,{},self.a,self.mock({u:html}),[seed])
        self.assertEqual(len(state['leads']),1);self.assertEqual(state['leads'][0]['method'],'listing fragment');self.assertEqual(state['summary']['bodySupported'],0)
    def test_watch_changes_never_promoted(self):
        seed=next(r for r in load_registry() if r['id']=='s3b-roadmap-watch');u=seed['url']
        html='<p>Australian wafer fabrication facility policy recommendation.</p>'
        first=build(self.f,self.audit,{},self.a,self.mock({u:html}),[seed])
        self.assertEqual(len(first['leads']),1);self.assertEqual(first['leads'][0]['method'],'watch page')
        later='2027-01-05T05:30:00+00:00'
        same=build(self.f,self.audit,first,later,self.mock({u:html}),[seed])
        self.assertEqual(same['summary']['newOrRefreshed'],0)
        changed=build(self.f,self.audit,same,'2027-01-21T05:30:00+00:00',self.mock({u:html+'<p>New funding proposal.</p>'}),[seed])
        self.assertEqual(len(changed['leads']),2);self.assertEqual(changed['summary']['bodySupported'],0)
        self.assertTrue(all(x['reviewRequired'] for x in changed['leads']))
