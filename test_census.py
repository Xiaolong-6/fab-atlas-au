"""Regression tests for the V2.5 national census and candidate additions."""
import importlib.util
import json
import re
from pathlib import Path
import unittest
RESEARCH=Path('research/v2.5')
spec=importlib.util.spec_from_file_location('fab_census', RESEARCH/'summarise.py')
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
class CensusTest(unittest.TestCase):
    def test_summary_is_reproducible(self):
        self.assertEqual(mod.census(),json.loads((RESEARCH/'summary.json').read_text()))
    def test_new_records(self):
        d={r['id']:r for r in json.loads(Path('facilities.json').read_text())}
        new=json.loads((RESEARCH/'new-records.json').read_text())
        baseline={r['facilityId'] for r in json.loads(Path('research/v2.4/facility-review.json').read_text())}
        self.assertEqual({r['facilityId'] for r in new},set(d)-baseline)
        self.assertEqual(len(new),len({r['facilityId'] for r in new}))
        for item in new:
            r=d[item['facilityId']]
            self.assertEqual(r['stage'],'Existing')
            self.assertTrue(len(r['sources'])>=2)
    def test_documentation_links(self):
        for name in ('README.md','docs/CENSUS.md','docs/CHANGELOG.md',
                     'docs/DATA.md','docs/MAINTENANCE.md','research/README.md',
                     'research/v2.5/README.md','research/v2.5/batches/02-follow-up.md'):
            path=Path(name)
            for url in re.findall(r'\]\(([^ )]+)\)',path.read_text()):
                if url.startswith(('https://','http://','#')):
                    continue
                target=url.split('#',1)[0]
                self.assertTrue(not target or (path.parent/target).exists(), f'{name}: {url}')
    def test_batch02_counting_decisions(self):
        d={r['facilityId']:r for r in json.loads((RESEARCH/'census-review.json').read_text())}
        for id in ('csiro-lindfield-superconducting-microfabrication','la-trobe-atom-scale-laboratory','central-analytical-research-facility'):
            self.assertTrue(d[id]['countsTowardDocumentedFab'])
        self.assertFalse(d['centre-for-materials-and-surface-science']['countsTowardDocumentedFab'])
        self.assertFalse(d['discovery-to-device-d2d']['countsTowardDocumentedFab'])
        self.assertTrue(all('qut-organic' not in id for id in d))
    def test_shared_and_projects_not_counted(self):
        d={r['facilityId']:r for r in json.loads((RESEARCH/'census-review.json').read_text())}
        for alias,group in [('national-advanced-photonics-facility','cmm-electron-beam-lithography-cleanroom'),('optofab-anu','anff-act'),('silanna-picofab','centre-for-quantum-materials-and-quantum-technologies'),('modular-photonics-glass-chip-manufacturing','optofab-macquarie')]:
            self.assertFalse(d[alias]['countsTowardDocumentedFab'])
            self.assertEqual(d[alias]['countGroup'],group)
        self.assertTrue(d['halocell-perovskite-manufacturing']['countsTowardDocumentedFab'])
        self.assertFalse(d['halocell-perovskite-line-upgrade']['countsTowardDocumentedFab'])
if __name__=='__main__':
    unittest.main()
