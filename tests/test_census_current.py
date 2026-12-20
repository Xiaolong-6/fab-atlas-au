import copy,json,unittest
from pathlib import Path
from census.model import registry,validate,summary,project
from discovery.engine import load_registry,due_sources,signals,score,build
from discovery.verify import verify
from types import SimpleNamespace
class CurrentCensus(unittest.TestCase):
    def setUp(self):
        self.f=json.loads(Path('data/facilities.json').read_text());self.r=registry()
    def test_valid(self):
        s=summary(self.f); self.assertEqual(s['directoryRecords'],s['documentedFabGroups']+s['otherRecords']+s['projectRecords'])
        self.assertEqual(len(project(self.f)),len(self.f))
    def test_new_group_without_archived_edits(self):
        s=summary(self.f);r=copy.deepcopy(self.r); f=copy.deepcopy(self.f)
        g=copy.deepcopy(r['groups'][0]);old=g['representativeId'];g.update(id='example-new-group',representativeId='example-new-fab',memberIds=['example-new-fab'])
        d=copy.deepcopy(r['decisions'][old]);d['groupId']=g['id'];r['decisions']['example-new-fab']=d;r['groups'].append(g)
        row=copy.deepcopy(next(x for x in f if x['id']==old));row['id']='example-new-fab';f.append(row)
        self.assertEqual(summary(f,r)['documentedFabGroups'],s['documentedFabGroups']+1)
        r['groups'][-1]['memberIds'].append(old)
        with self.assertRaises(AssertionError):validate(f,r)
    def test_missing_decision(self):
        self.r['decisions'].pop(self.f[0]['id'])
        with self.assertRaises(AssertionError):validate(self.f,self.r)
    def test_project_not_counted(self):
        rep=self.r['groups'][0]['representativeId'];next(x for x in self.f if x['id']==rep)['stage']='Planned'
        with self.assertRaises(AssertionError):validate(self.f,self.r)
class Discovery(unittest.TestCase):
    def test_sources_and_rotation(self):
        rows=load_registry();now='2026-12-20T00:00:00+00:00'
        self.assertEqual({r['region'] for r in rows},{'National','ACT','NSW','NT','QLD','SA','TAS','VIC','WA'})
        first=list(due_sources(rows,{},now))[:4]
        self.assertEqual(len({r['sector'] for r in first}),4)
        self.assertNotIn(first[0],list(due_sources(rows,{first[0]['id']:{'lastAttempt':now}},now)))
    def test_signal_gate(self):
        self.assertTrue(score('New Australian semiconductor fabrication facility opens','news'))
        self.assertFalse(score('New advanced research centre','news'))
        self.assertFalse(score('Semiconductor packaging assembly plant','news'))
        self.assertTrue(score('Micro Nano Research Facility','directory'))
        self.assertNotIn('fabrication',signals('Micro Nano Research Facility'))
        self.assertNotIn('fabrication',signals('RNA innovation foundry provides RNA synthesis in Australia'))
        self.assertIn('fabrication',signals('RNA microfluidic device fabrication facility in Australia'))
    def test_no_promotion(self):
        facilities=json.loads(Path('data/facilities.json').read_text());audit=json.loads(Path('data/audit.json').read_text())
        before=copy.deepcopy(facilities);seed=next(r for r in load_registry() if r['id']=='arc')
        detail=seed['url']+'/new-fab'
        class Mock:
            exhausted=False;log=[];holds={}
            def get(self,url):
                body='<a href="'+detail+'">New Australian wafer fabrication facility opens</a>' if url==seed['url'] else '<p>New Australian wafer fabrication facility opens in Brisbane</p>'
                return SimpleNamespace(status='ok',kind='text/html',body=body)
        s=build(facilities,audit,{},'2026-12-20T00:00:00+00:00',Mock(),[seed])
        self.assertEqual(s['summary']['bodySupported'],1)
        self.assertTrue(s['leads'][0]['reviewRequired'])
        self.assertEqual(facilities,before)
