import json,unittest
from pathlib import Path
from census.model import registry
from monitoring import engine
P=Path('research/v2.6.1')
def read(path):return json.loads(Path(path).read_text())
class CoverageReleaseTest(unittest.TestCase):
    def test_retained_failed_primary_ledger(self):
        baseline=read(P/'baseline.json'); rows=read(P/'failed-primary-review.json')
        self.assertEqual(len(rows),58)
        self.assertEqual({r['url']:r['baselineResult'] for r in rows},baseline['failureUrls'])
        primary={u for f in read('data/facilities.json') for u in f['sources']}
        # These two original citations were verified as broken redirects on 22 Dec
        # 2026. Preserve their machine readings instead of requiring dead links
        # to remain active. Any further retirement requires a documented review.
        retired={
            'https://breakthroughvictoria.com/stories/investment-update-quantum-brilliance-opens-worlds-first-quantum-diamond-foundry/',
            'https://djsir.vic.gov.au/news-and-articles/victorias-quantum-computing-shining-bright-like-a-diamond',
        }
        self.assertEqual(set(baseline['failureUrls'])-primary,retired)
        checked={r['url']:r for name in ('agent_checked-2026-12-22.json','agent_checked-followup-2026-12-22.json')
                 for r in read(Path('research/v3.0.1')/name)['records']}
        audit=read('data/audit.json')
        for url in retired:
            self.assertEqual(checked[url]['recordId'],'quantum-diamond-foundry')
            self.assertEqual(checked[url]['status'],'agent_checked')
            self.assertEqual(checked[url]['result'],'打不开')
            self.assertIn(url,audit['supplementarySources'])
            self.assertIsNotNone(audit['supplementarySources'][url].get('checked'))
        for r in rows:self.assertTrue(r['affectedIds'] and r['decision'] and r['nextAttempt'])
    def test_agent_checked_ledgers(self):
        fields={'recordId','url','accessDate','status','claimToVerify','result','pageLocation','finding','recommendedChange'}
        ids={r['id'] for r in read('data/facilities.json')}
        allowed={'支持','部分支持','不支持','打不开'}
        for name,count in (('agent_checked-2026-12-22.json',29),('agent_checked-followup-2026-12-22.json',9)):
            data=read(Path('research/v3.0.1')/name)
            self.assertFalse(data['automaticMonitoringChanged'])
            self.assertEqual(len(data['records']),count)
            for row in data['records']:
                self.assertTrue(fields<=row.keys())
                self.assertTrue(all(row[f] for f in fields))
                self.assertEqual(row['status'],'agent_checked')
                self.assertEqual(row['accessDate'],'2026-12-22')
                self.assertIn(row['recordId'],ids)
                self.assertIn(row['result'],allowed)
                self.assertTrue(row.get('method') or row.get('browserAccess'))
    def test_new_independent_group(self):
        data=registry(); new='monash-advanced-functional-printer-facility'
        group=next(g for g in data['groups'] if g['id']==new)
        self.assertEqual(group['memberIds'],[new])
        self.assertEqual(group['classification'],'Specialised device fab')
        self.assertNotEqual(data['decisions']['renewable-energy-laboratory']['groupId'],new)
        self.assertTrue(any(c['facilityId']==new and c['scope']=='facility' for c in engine.registry()))
    def test_provenance_registry(self):
        contracts={c['id']:c for c in engine.registry()}
        for c in read(P/'added-contracts.json'):
            self.assertEqual(contracts[c['id']],{k:v for k,v in c.items() if k!='rationale'})
            self.assertTrue(c['rationale'])
if __name__=='__main__':unittest.main()
