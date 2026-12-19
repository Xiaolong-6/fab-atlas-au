#!/usr/bin/env python3
"""Regenerate release registers offline, keeping the V2.3 Git contents immutable."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
BASE = '40cdcf6095fe16161a5443bf99471860ce0072ef'
BLOBS = {'facilities.json':'ff60c03309f5590ba8cf187d8df047d694f0b4f2',
         'locations.js':'e53f3589cdd288b86a6e1ca7a816bd233e05b4a3',
         'audit.json':'7f67078de1788b485f9aa756947eac5ebfe96b9d'}


def read(name):
    return json.loads((OUT/name).read_text(encoding='utf-8'))


def write(name, obj):
    (OUT/name).write_text(json.dumps(obj, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def stats(rows, places, audit):
    existing = [r for r in rows if r['stage']=='Existing']
    projects = [r for r in rows if r['stage']!='Existing']
    covered = sum(bool(r.get('specs')) for r in existing)
    links = {u for r in rows for u in r['sources']}
    return dict(records=len(rows), existingFacilities=len(existing), projects=len(projects),
        projectStages=dict(sorted(Counter(r['stage'] for r in projects).items())),
        cities=len({r['city'] for r in rows}),
        anffInstitutionalHubs=len({(h['node'],h['host']) for r in rows for h in r.get('hubs',[])}),
        equipmentInventoryEntries=sum(len(r[k]) for r in existing for k in ('equipment','optical','electrical')),
        technicalSpecificationEntries=sum(len(r.get('specs',[])) for r in existing),
        existingFacilitiesWithSpecifications=covered, existingFacilitiesWithoutSpecifications=len(existing)-covered,
        existingFacilitySpecificationCoveragePercent=round(100*covered/len(existing),1),
        mappedRecords=len(places),unmappedRecords=len(rows)-len(places),
        mapPrecision=dict(sorted(Counter(p['kind'] for p in places.values()).items())),
        uniqueOfficialSourceUrls=len(links),sourceUrlsInAudit=len(links & audit['sources'].keys()),
        sourceUrlsNotInAudit=len(links - audit['sources'].keys()))


def locations(text):
    return json.loads(text.split('export const places=',1)[1].strip().rstrip(';'))


def baseline():
    data = {n:git('cat-file','blob',blob).decode() for n,blob in BLOBS.items()}
    rows = json.loads(data['facilities.json'])
    audit = json.loads(data['audit.json'])
    return dict(schemaVersion=2, baselineCommit=BASE, blobs=BLOBS,
                counts=stats(rows,locations(data['locations.js']),audit),
                lastSourceRun=audit['runs'][0]['at'],
                originalGaps=sorted(r['id'] for r in rows if r['stage']=='Existing' and not r.get('specs')))


def index(evidence):
    indexed={e['facilityId']:e for e in evidence}
    if len(indexed)!=len(evidence):
        raise ValueError('Duplicate evidence IDs')
    return indexed


def main():
    if not (OUT/'baseline.json').exists():
        write('baseline.json',baseline())
    frozen=read('baseline.json')
    assert frozen['baselineCommit']==BASE and frozen['blobs']==BLOBS
    if '--verify-baseline' in sys.argv:
        assert git('rev-parse','v2.3-baseline^{}').decode().strip()==BASE
        for name,blob in BLOBS.items():
            assert git('rev-parse',BASE+':'+name).decode().strip()==blob
        assert baseline()==frozen
    rows=read('../../facilities.json')
    audit=read('../../audit.json')
    places=locations((ROOT/'locations.js').read_text(encoding='utf-8'))
    counts=stats(rows,places,audit)
    facts=index(read('facility-evidence.json'))
    projects=index(read('project-review.json')['projects'])
    assert set(facts)=={r['id'] for r in rows if r['stage']=='Existing'}
    assert set(projects)=={r['id'] for r in rows if r['stage']!='Existing'}
    assert len({r['id'] for r in rows})==len(rows)
    review=[]
    hubs=defaultdict(list)
    refs=defaultdict(set)
    specs=defaultdict(list)
    for r in rows:
        key=r['id']
        is_project=key in projects
        e=(projects if is_project else facts)[key]
        ids=[]
        for h in r.get('hubs',[]):
            pair=(h['node'],h['host'])
            hubs[pair].append(key)
            ids.append(':'.join(pair))
        if is_project:
            assert e['stage']==r['stage']
        else:
            assert e['specIds']==[s['id'] for s in r.get('specs',[])]
        assert {e['sourceUrl'],*e.get('additionalUrls',[])} <= set(r['sources'])
        for url in r['sources']:
            refs[url].add(key)
        for t in r.get('specs',[]):
            for url in [t['url']]+t.get('additionalUrls',[]):
                assert url in r['sources']
                specs[url].append(t['id'])
        review.append(dict(facilityId=key,name=r['name'],city=r['city'],currentStage=r['stage'],
            recordType='Project' if is_project else 'Existing',reviewStatus=e['status'],reviewed=e['reviewed'],
            specificationCount=len(r.get('specs',[])),hubIds=ids,sourceCount=len(r['sources']),
            inventoryEntryCount=sum(len(r[k]) for k in ('equipment','optical','electrical'))))
    hub_review=[]
    for (node,host),ids in sorted(hubs.items()):
        status='Verified' if all(facts[i]['status']=='Verified' for i in ids) else 'Partial'
        hub_review.append(dict(node=node,institutionalHub=host,facilityIds=sorted(ids),status=status,
            reviewed=max(facts[i]['reviewed'] for i in ids),evidenceIds=sorted(ids)))
    last=audit['runs'][0]
    manual=read('../../independent.json')
    readings=manual['results'] if manual['auditAt']==last['at'] else {}
    sources=[]
    for u,ids in sorted(refs.items()):
        item=audit['sources'].get(u)
        sources.append(dict(url=u,facilityIds=sorted(ids),specIds=specs[u],
            auditCoverage='Monitored' if item else 'Awaiting snapshot',
            result=item['result'] if item else None,checked=item.get('checked') if item else None,
            independentReading=readings.get(u)))
    gaps=[e['facilityId'] for e in review if e['recordType']=='Existing' and not e['specificationCount']]
    missing=[s['url'] for s in sources if s['auditCoverage']=='Awaiting snapshot']
    assert len(missing)==counts['sourceUrlsNotInAudit']
    write('current-status.json',dict(counts=counts,latestRecordedRun={k:last[k] for k in ('at','read','total')},
        independentReadings=Counter(readings.values()),facilityStatus=Counter(e['status'] for e in facts.values()),
        hubStatus=Counter(h['status'] for h in hub_review),projectStatus=Counter(e['status'] for e in projects.values())))
    write('facility-review.json',review)
    write('hub-review.json',hub_review)
    write('source-register.json',sources)
    write('unresolved.json',dict(noCitedSpecification=gaps,
        followUp=[e['facilityId'] for e in [*facts.values(),*projects.values()] if e['status']!='Verified'],
        failedAtLastCheck=[s['url'] for s in sources if s['result'] not in (None,'ok')],
        awaitingSnapshot=missing))
    write('change-summary.json',dict(baselineCommit=BASE,recordsResearched=len(review),
        originalGapsReviewed=len(set(frozen['originalGaps']) & facts.keys()),
        newlyCovered=sorted(set(frozen['originalGaps'])-set(gaps)),
        deltas={k:round(v-frozen['counts'][k],1) for k,v in counts.items() if isinstance(v,(int,float))}))


if __name__=='__main__':
    main()
