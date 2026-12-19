"""Validate the census and derive reproducible totals without counting projects or shared records."""
import json
from pathlib import Path
from collections import Counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASELINE = ROOT / 'research/v2.4/facility-review.json'
BASELINE_COMMIT = 'c5950840d6e3ad7e5d1a6b63d76538b1dae0820d'
FAB_CLASSES = {'Semiconductor/general fab', 'Specialised device fab'}
NONFAB_CLASSES = {'Materials/related', 'Packaging/assembly', 'Process service',
                  'Project', 'Shared/possible duplicate', 'Test/characterisation', 'Unresolved'}

def read(path):
    return json.loads(path.read_text())

def census():
    records = read(ROOT / 'facilities.json')
    reviews = read(HERE / 'census-review.json')
    additions = read(HERE / 'new-records.json')
    baseline_ids = {r['facilityId'] for r in read(BASELINE)}
    ids = {r['id']: r for r in records}
    decisions = {r['facilityId']: r for r in reviews}
    added_ids = {r['facilityId'] for r in additions}
    assert len(ids) == len(records) == len(reviews) == len(decisions)
    assert set(ids) == set(decisions)
    assert len(added_ids) == len(additions)
    assert baseline_ids <= ids.keys()
    assert added_ids == ids.keys() - baseline_ids
    assert all(r['batch'] and ids[r['facilityId']]['stage'] == 'Existing' for r in additions)
    counted = {}
    for id, r in decisions.items():
        d = ids[id]
        assert r['name'] == d['name'] and r['stage'] == d['stage']
        assert r['city'] == d['city'] and r['rationale'] and r['evidenceUrls']
        assert r['classification'] in FAB_CLASSES | NONFAB_CLASSES
        assert all(u.startswith('https://') for u in r['evidenceUrls'])
        if r['countsTowardDocumentedFab']:
            assert r['classification'] in FAB_CLASSES
            assert d['stage'] == 'Existing' and r['countGroup'] == id and id not in counted
            counted[id] = r
        elif r['classification'] == 'Project':
            assert d['stage'] != 'Existing'
        else:
            assert d['stage'] == 'Existing'
            assert r['classification'] in NONFAB_CLASSES
    for r in reviews:
        if r['classification'] == 'Shared/possible duplicate':
            assert r['countGroup'] in counted and r['countGroup'] != r['facilityId']
        elif not r['countsTowardDocumentedFab']:
            assert r['countGroup'] is None
    by_city = Counter(r['city'] for r in counted.values())
    host_types = Counter(ids[i]['type'] for i in counted)
    classes = Counter(r['classification'] for r in reviews)
    stages = Counter(r['stage'] for r in records)
    return dict(baselineCommit=BASELINE_COMMIT,
                baselineDirectoryRecords=len(baseline_ids),
                newExistingFacilityRecords=len(added_ids),
                candidateDirectoryRecords=len(records),
                existingRecords=stages['Existing'],
                projectRecords=len(records) - stages['Existing'],
                classes=dict(sorted(classes.items())),
                documentedFabGroups=len(counted),
                byCity=dict(sorted(by_city.items())),
                byOperatorType=dict(sorted(host_types.items())),
                state='Preliminary documentary review; no claim of exhaustive coverage or physical cleanroom count')

if __name__ == '__main__':
    s = census()
    (HERE / 'summary.json').write_text(json.dumps(s, indent=2) + '\n')
    print(json.dumps(s, indent=2))
