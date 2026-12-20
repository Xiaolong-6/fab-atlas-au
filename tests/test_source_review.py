"""Regression tests for the V2.5.1 source repair; original failures must remain auditable."""
from pathlib import Path
from collections import Counter
import json
import base64
import unittest

R=Path('research/v2.5.1')
def read(p): return json.loads(Path(p).read_text())

class SourceRepairTest(unittest.TestCase):
    def test_exact_frozen_failure_population(self):
        base=read(R/'baseline.json')
        reviews=read(R/'source-review.json')
        expected={u:v for u,v in base['results'].items() if v!='ok'}
        self.assertEqual(len(expected),55)
        self.assertEqual(len(reviews),55)
        self.assertEqual([r['id'] for r in reviews],list(range(1,56)))
        self.assertEqual({r['originalUrl']:r['baselineResult'] for r in reviews},expected)
        self.assertEqual(sum(v=='ok' for v in base['results'].values()),164)
        self.assertEqual(len(base['results']),219)
        for r in reviews:
            self.assertTrue(r['affectedFacilityIds'] and r['evidence'] and r['decision'])
            self.assertEqual(r['retrieved'],'2026-12-19')
            for a in r['alternatives']:
                self.assertTrue(a['url'].startswith('https://') and a['scope'] and a['mode'])
    def test_migrations_are_exact_and_active(self):
        reviews=read(R/'source-review.json')
        migrations=read(R/'source-migrations.json')
        self.assertEqual(migrations,{r['originalUrl']:r['activeReplacementUrls'] for r in reviews if r['activeReplacementUrls']})
        self.assertEqual(len(migrations),9)
        active=set(read('research/v2.6.0/baseline.json')['primarySourceUrls'])
        self.assertFalse(set(migrations)&active)
        for old,new in migrations.items():
            self.assertTrue(set(new)<=active,(old,new))
    def test_count_and_group_invariance(self):
        base=read('research/v2.5/census-review.json')
        impact=read(R/'facility-review.json')
        rows={r['facilityId']:r for r in base}
        self.assertEqual(len(impact),41)
        for x in impact:
            r=rows[x['facilityId']]
            self.assertEqual(x['classificationAfter'],r['classification'])
            self.assertEqual(x['counted'],r['countsTowardDocumentedFab'])
            self.assertEqual(x['countGroup'],r['countGroup'])
        for k,v in read(R/'census-overlay.json').items():
            self.assertIn(k,rows)
            self.assertLessEqual(set(v),{'rationale','addEvidence'})
        self.assertEqual(sum(r['countsTowardDocumentedFab'] for r in base),44)
        self.assertEqual(len(rows),89)
    def test_summary_is_reproducible(self):
        r=read(R/'source-review.json')
        s=read(R/'summary.json')
        self.assertEqual(s['reviewedSources'],len(r))
        self.assertEqual(s['originalRetrieval'],dict(Counter(x['originalRetrieval'] for x in r)))
        self.assertEqual(s['decisions'],dict(Counter(x['decision'] for x in r)))
        self.assertEqual(s['replacementOriginalUrls'],sum(bool(x['activeReplacementUrls']) for x in r))
        self.assertEqual(s['baselineAffectedFacilityRecords'],len({i for x in r for i in x['affectedFacilityIds']}))
        active=set(read('research/v2.6.0/baseline.json')['primarySourceUrls'])
        base=set(read(R/'baseline.json')['results'])
        self.assertEqual(s['activeSourceUrls'],len(active))
        self.assertEqual(s['newSourceUrls'],len(active-base))
        self.assertEqual(s['retainedOriginalSourceUrls'],len(active&base))
    def test_brand_registry_covers_all_records(self):
        brands=read('data/brands.json')
        for r in read('data/facilities.json'):
            self.assertIn(r['brand'],brands,r['id'])
        self.assertEqual(next(r['brand'] for r in read('data/facilities.json') if r['id']=='halocell-perovskite-manufacturing'),'HC')
        self.assertEqual(next(r['brand'] for r in read('data/facilities.json') if r['id']=='monash-applied-microfluidics-bioengineering-lab'),'MU')
        marks=read('data/marks.json')
        for k in ('FIN','NMI','WearOptimo','MP','Hendon','Neo-Bionica','Innofocus','HC','MU','AdNav'):
            self.assertTrue(base64.b64decode(marks[k]['png']).startswith(b'\x89PNG\r\n\x1a\n'))
            self.assertGreaterEqual(marks[k]['width'],16)
        self.assertEqual(next(r['brand'] for r in read('data/facilities.json') if r['id']=='advanced-navigation-photonic-chip-project'),'AdNav')
        self.assertEqual(marks['AdNav']['site'],brands['AdNav'])
        self.assertTrue(marks['AdNav']['source'].startswith('https://www.advancednavigation.com/'))
if __name__=='__main__':
    unittest.main()
