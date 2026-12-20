import json,unittest,copy
from pathlib import Path
from types import SimpleNamespace
from discovery import funding
from discovery.engine import build,load_registry,signals,score,stamp_key
from discovery.verify import verify
from census import registry,counted_ids
from monitoring import engine

def load(p):return json.loads(Path(p).read_text())
class FundingLedger(unittest.TestCase):
    def test_curated_events_not_double_counted(self):
        rows=load('research/v2.6.4/funding-review.json');r={x['eventId']:x for x in rows}
        self.assertEqual(len(r),len(rows))
        ids=set(registry()['decisions'])
        for x in rows:
            self.assertTrue(x['decision'] and x['officialSources'])
            self.assertTrue(set(x['facilityIds'])<=ids)
            if x['amountAUD'] is not None:self.assertGreater(x['amountAUD'],0)
            for c in x.get('includedContributions',[]):
                self.assertEqual(c['relationship'],'included in total round');self.assertLessEqual(c['amountAUD'],x['amountAUD'])
        round=r['syenta-series-a-2026-04-21']
        self.assertEqual(round['amountAUD'],37000000);self.assertEqual(round['includedContributions'][0]['amountAUD'],10100000)
        sqc=[x for x in rows if x['recipient']=='Silicon Quantum Computing'];self.assertEqual(sorted(x['amountAUD'] for x in sqc),[20000000,40000000])
        self.assertNotIn('diraq-commercial-quantum-laboratory',counted_ids());self.assertNotIn('syenta-semiconductor-cleanroom',counted_ids())
        self.assertIn('sqc-silicon-quantum-chip-manufacturing',counted_ids())
        known={x['id']:x for x in engine.registry()}
        for c in load('research/v2.6.4/added-contracts.json'):
            self.assertEqual(known[c['id']],c);self.assertEqual(c['scope'],'documentary')
    def test_financial_facility_not_physical(self):
        self.assertNotIn('facility',signals('Australian semiconductor manufacturer raises new research funding facility'))
        self.assertFalse(score('Australian semiconductor manufacturer raises a new research funding facility','news'))
        self.assertIn('facility',signals('New funding facility supports expansion of existing Australian semiconductor fabrication cleanroom'))
        self.assertFalse(funding.relevant('Solar farm racking installation and deployment robots'))

class FundingDiscovery(unittest.TestCase):
    def setUp(self):
        self.f=load('data/facilities.json');self.audit=load('data/audit.json');self.seeds={r['id']:r for r in load_registry()}
        self.now='2026-12-20T05:30:00+00:00';self.later='2027-01-05T05:30:00+00:00'
    def mock(self,pages):
        class Mock:
            exhausted=False;log=[];holds={}
            def get(self,url):
                self.log.append({'url':url})
                v=pages.get(url,'<p>No related projects.</p>')
                return SimpleNamespace(status='ok',kind='text/html',body=v) if isinstance(v,str) else v
        return Mock()
    def test_pagination_strict(self):
        u=self.seeds['aea-funded-projects']['url']
        self.assertEqual(funding.page_url(u,'?page=2',True),u+'?page=2')
        for v in ['?page=1&x=2','?page=-1','?page=0001','?page=1000','?page=1#x','?page=1&page=2','https://evil.example/funded-projects?page=1','/other?page=1','?q=photonic']:
            self.assertIsNone(funding.page_url(u,v,True),v)
        self.assertIsNone(funding.page_url(u,'?page=1',False))
    def test_pagination_rotation_and_fragment_dedup(self):
        seed=self.seeds['aea-funded-projects'];u=seed['url'];p1=u+'?page=1';p2=u+'?page=2'
        txt='<p>Australian semiconductor fabrication project, awarded prototype research funding.</p>'
        pages={u:txt+'<a href="?page=1">Next</a><a href="?page=2">3</a>',p1:txt,p2:'<p>New Australian photonic chip manufacturing pilot awarded grant.</p>'}
        state=build(self.f,self.audit,{},self.now,self.mock(pages),[seed])
        self.assertEqual(state['checks'][0]['pageAttempts'],1);self.assertEqual(len(state['leads']),1)
        self.assertEqual(state['summary']['bodySupported'],0)
        state2=build(self.f,self.audit,state,self.later,self.mock(pages),[seed])
        self.assertIn(p2,state2['sourceHistory'][seed['id']]['pageHistory'])
        self.assertEqual(len(state2['leads']),2)
    def test_cross_source_award_identity(self):
        a,b=self.seeds['aea-funded-projects'],self.seeds['crc-projects']
        pages={a['url']:'<p>GA1234567 Australian semiconductor fabrication facility receives grant for scale-up.</p>',b['url']:'<p>GA1234567 New photonics chip production project was awarded funding.</p>'}
        state=build(self.f,self.audit,{},self.now,self.mock(pages),[a,b])
        self.assertEqual(state['summary']['pendingFundingLeads'],1)
        row=state['leads'][0];self.assertEqual(row['fundingIdentity'],'award:GA1234567');self.assertEqual(len(row['sourceRefs']),2)
        self.assertEqual(state['summary']['bodySupported'],0)
        self.assertNotEqual(funding.lead_identity(a['url'],'GA1234568 Semiconductor project','funding listing',a['url']),row['fundingIdentity'])
    def test_opaque_details_rotated(self):
        seed=self.seeds['nrf-investments'];u=seed['url'];links=[u+'/'+x for x in ('aaa','bbb','ccc')]
        pages={u:''.join(f'<a href="{v}">{i}</a>' for i,v in enumerate(links)),links[0]:'<p>Food technology investment.</p>',links[1]:'<p>Robotics deployment.</p>',links[2]:'<p>Australian semiconductor company developing chip packaging technology.</p>'}
        first=build(self.f,self.audit,{},self.now,self.mock(pages),[seed])
        self.assertEqual(len(first['fundingDetailHistory']),2);self.assertFalse(first['leads'])
        second=build(self.f,self.audit,first,self.later,self.mock(pages),[seed])
        self.assertEqual(len(second['leads']),1);self.assertEqual(second['leads'][0]['url'],links[2])
    def test_budget_and_portal(self):
        seed=self.seeds['nrf-investments'];u=seed['url'];link=u+'/new-company'
        p={u:f'<a href="{link}">Semiconductor chip manufacture</a>',link:SimpleNamespace(status='request budget')}
        state=build(self.f,self.audit,{},self.now,self.mock(p),[seed]);self.assertEqual(state['checks'][0]['detailAttempts'],0);self.assertFalse(state['fundingDetailHistory'])
        seed=self.seeds['grantconnect'];u=seed['url'];state=build(self.f,self.audit,{},self.now,self.mock({u:'<p>Public portal JavaScript required.</p>'}),[seed])
        self.assertEqual(state['leads'][0]['method'],'watch page');self.assertEqual(state['summary']['pendingFundingLeads'],0)
    def test_dynamic_leads_pass_full_registry_verify(self):
        seed=self.seeds['aea-funded-projects'];u=seed['url']
        state=build(self.f,self.audit,{},self.now,self.mock({u:'<p>GA1234567 Australian semiconductor project receives grant.</p>'}),[seed])
        # verification normally runs on full source registry; use full registry, offline rebuild.
        state=build(self.f,self.audit,state,self.now,None)
        self.assertTrue(state['leads']);verify(state,self.audit,self.f)
