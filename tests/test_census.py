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
        import hashlib
        frozen=json.loads(Path('research/v2.6.0/baseline.json').read_text())
        for path,digest in frozen['archiveHashes'].items():
            self.assertEqual(hashlib.sha256(Path(path).read_bytes()).hexdigest(),digest,path)
    def test_new_records(self):
        new=json.loads((RESEARCH/'new-records.json').read_text())
        frozen=json.loads(Path('research/v2.6.0/baseline.json').read_text())
        baseline={r['facilityId'] for r in json.loads(Path('research/v2.4/facility-review.json').read_text())}
        self.assertEqual({r['facilityId'] for r in new},set(frozen['recordIds'])-baseline)
        self.assertEqual(len(new),len({r['facilityId'] for r in new}))
    def test_documentation_links(self):
        for name in ('README.md','docs/CENSUS.md','docs/CHANGELOG.md',
                     'docs/DATA.md','docs/MAINTENANCE.md','research/README.md',
                     'research/v2.5/README.md','research/v2.5/batches/02-follow-up.md',
                     'research/v2.5/industry-government-coverage.md','research/v2.5/batches/03-industry-government.md'):
            path=Path(name)
            for url in re.findall(r'\]\(([^ )]+)\)',path.read_text()):
                if url.startswith(('https://','http://','#')):
                    continue
                target=url.split('#',1)[0]
                resolved=(path.parent/target).resolve()
                # Frozen historical dossiers reference the original checkout paths.
                migrated={str(Path(f).resolve()):Path('data')/f for f in ('facilities.json','audit.json','brands.json','marks.json','independent.json')}
                migrated.update({str(Path(f).resolve()):Path('src')/f for f in ('locations.js','data.js','app.js','index.html','atlas.css')})
                self.assertTrue(not target or resolved.exists() or (name.startswith('research/') and resolved.as_posix() in migrated and migrated[resolved.as_posix()].exists()), f'{name}: {url}')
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
    def test_batch03_identity_ledger(self):
        rows={r['facilityId']:r for r in json.loads((RESEARCH/'census-review.json').read_text())}
        cases=json.loads((RESEARCH/'duplicate-review.json').read_text())
        self.assertTrue(cases)
        covered=set()
        for case in cases:
            self.assertTrue(set(case['records']) <= rows.keys())
            self.assertTrue(set(case['countGroups']) <= set(case['records']))
            self.assertTrue(case['evidence'] and all(u.startswith('https://') for u in case['evidence']))
            self.assertTrue(all(rows[i]['countsTowardDocumentedFab'] for i in case['countGroups']))
            covered.update(case['records'])
        self.assertTrue(all(i in covered for i,r in rows.items() if r['classification']=='Shared/possible duplicate'))
        for i in ('neo-bionica-microfabrication','innofocus-nano-manufacturing-plant','laser-physics-photonics-devices-labs'):
            self.assertTrue(rows[i]['countsTowardDocumentedFab'])
            self.assertEqual(rows[i]['classification'],'Specialised device fab')
if __name__=='__main__':
    unittest.main()
