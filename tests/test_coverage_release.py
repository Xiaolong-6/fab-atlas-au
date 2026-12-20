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
        self.assertTrue(set(baseline['failureUrls'])<=primary)
        for r in rows:self.assertTrue(r['affectedIds'] and r['decision'] and r['nextAttempt'])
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
