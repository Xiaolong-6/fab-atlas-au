"""Regression tests for the V2.5 national census and candidate additions."""
import importlib.util
import json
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
        self.assertEqual(len(new),6)
        for r in new:
            self.assertEqual(d[r['id']],r)
            self.assertEqual(r['stage'],'Existing')
            self.assertTrue(len(r['sources'])>=2)
    def test_shared_and_projects_not_counted(self):
        d={r['facilityId']:r for r in json.loads((RESEARCH/'census-review.json').read_text())}
        for alias,group in [('national-advanced-photonics-facility','cmm-electron-beam-lithography-cleanroom'),('optofab-anu','anff-act'),('silanna-picofab','centre-for-quantum-materials-and-quantum-technologies'),('modular-photonics-glass-chip-manufacturing','optofab-macquarie')]:
            self.assertFalse(d[alias]['countsTowardDocumentedFab'])
            self.assertEqual(d[alias]['countGroup'],group)
        self.assertTrue(d['halocell-perovskite-manufacturing']['countsTowardDocumentedFab'])
        self.assertFalse(d['halocell-perovskite-line-upgrade']['countsTowardDocumentedFab'])
if __name__=='__main__':
    unittest.main()
