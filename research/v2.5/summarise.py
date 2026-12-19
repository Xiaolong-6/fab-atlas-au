"""Validate the census and derive reproducible totals without counting projects or shared records."""
import json
from pathlib import Path
from collections import Counter, defaultdict
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def read(path):return json.loads(path.read_text())
def census():
    records=read(ROOT/'facilities.json')
    reviews=read(HERE/'census-review.json')
    ids={r['id']:r for r in records}
    decisions={r['facilityId']:r for r in reviews}
    assert len(ids)==len(records)==len(reviews)==len(decisions) and set(ids)==set(decisions)
    counted={}
    for id,r in decisions.items():
        d=ids[id]
        assert r['name']==d['name'] and r['stage']==d['stage']
        assert r['city']==d['city'] and r['rationale'] and r['evidenceUrls']
        assert all(u.startswith('https://') for u in r['evidenceUrls'])
        if r['countsTowardDocumentedFab']:
            assert r['classification'] in ('Semiconductor/general fab','Specialised device fab')
            assert d['stage']=='Existing' and r['countGroup']==id and id not in counted
            counted[id]=r
        elif r['classification']=='Project':
            assert d['stage']!='Existing'
        else:
            assert d['stage']=='Existing'
    for r in reviews:
        if r['classification']=='Shared/possible duplicate':
            assert r['countGroup'] in counted and r['countGroup']!=r['facilityId']
        elif not r['countsTowardDocumentedFab']:
            assert r['countGroup'] is None
    by_city=Counter(r['city'] for r in counted.values())
    classes=Counter(r['classification'] for r in reviews)
    stats=dict(baselineCommit='c5950840d6e3ad7e5d1a6b63d76538b1dae0820d',baselineDirectoryRecords=78,newExistingFacilityRecords=len(read(HERE/'new-records.json')),candidateDirectoryRecords=len(records),classes=dict(sorted(classes.items())),documentedFabGroups=len(counted),byCity=dict(sorted(by_city.items())),state='Preliminary documentary review; no claim of exhaustive coverage or physical cleanroom count')
    return stats
if __name__=='__main__':
    s=census()
    (HERE/'summary.json').write_text(json.dumps(s,indent=2)+'\n')
    print(json.dumps(s,indent=2))
