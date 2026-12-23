"""Canonical group registry: records describe facilities, groups count physical operations."""
from pathlib import Path
import json,re
from collections import Counter
ROOT=Path(__file__).resolve().parent
FAB={'Semiconductor/general fab','Specialised device fab'}
OTHER={'Materials/related','Packaging/assembly','Process service','Project','Shared/possible duplicate','Test/characterisation','Unresolved'}

def registry():return json.loads((ROOT/'registry.json').read_text())
def counted_ids(data=None):return {g['representativeId'] for g in (data or registry())['groups']}

def validate(facilities,data=None):
    data=registry() if data is None else data
    assert data['schemaVersion']==1 and data['censusRevision'] and data['reviewedAt']
    records={f['id']:f for f in facilities}; decisions=data['decisions']; groups={g['id']:g for g in data['groups']}
    assert len(records)==len(facilities) and set(decisions)==set(records)
    assert len(groups)==len(data['groups'])
    seen=set()
    for gid,g in groups.items():
        assert re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',gid)
        rep=g['representativeId']; members=g['memberIds']
        assert rep in members and len(members)==len(set(members)) and not seen.intersection(members)
        seen.update(members)
        assert set(members)<=records.keys() and g['classification'] in FAB
        assert decisions[rep]['classification']==g['classification']
        for member in members:
            assert decisions[member]['groupId']==gid and records[member]['stage']=='Existing'
            assert member==rep or decisions[member]['classification']=='Shared/possible duplicate'
    for rid,d in decisions.items():
        c=d['classification']; gid=d['groupId']
        assert c in FAB|OTHER and d['rationale'] and d['reviewed'] and d['basis'] and d['evidenceUrls']
        assert all(u.startswith('https://') for u in d['evidenceUrls'])
        assert len(d['evidenceUrls'])==len(set(d['evidenceUrls']))
        assert (c=='Project')==(records[rid]['stage']!='Existing')
        if c in FAB:
            assert d.get('operationStatus') and d.get('operationNote')
            assert gid in groups and groups[gid]['representativeId']==rid
        elif c=='Shared/possible duplicate':
            assert gid in groups and rid in groups[gid]['memberIds'] and groups[gid]['representativeId']!=rid
        else:assert gid is None and rid not in seen
    return data

def project(facilities,data=None):
    data=validate(facilities,data)
    reps=counted_ids(data); groups={g['id']:g for g in data['groups']}
    return [dict(facilityId=f['id'],name=f['name'],city=f['city'],stage=f['stage'],classification=(d:=data['decisions'][f['id']])['classification'],
                 countGroup=d['groupId'],representativeId=groups[d['groupId']]['representativeId'] if d['groupId'] else None,
                 countsTowardDocumentedFab=f['id'] in reps,rationale=d['rationale'],evidenceUrls=d['evidenceUrls'],reviewed=d['reviewed'],basis=d['basis'],
                 operationStatus=d.get('operationStatus'),operationNote=d.get('operationNote'))
            for f in facilities]

def summary(facilities,data=None):
    data=validate(facilities,data); reps=counted_ids(data); rows=project(facilities,data)
    counts=Counter(r['classification'] for r in rows);total=len(rows); projects=counts['Project']
    return dict(directoryRecords=total,documentedFabGroups=len(reps),otherRecords=total-len(reps)-projects,projectRecords=projects,
        existingRecords=total-projects,classes=dict(sorted(counts.items())),byCity=dict(sorted(Counter(f['city'] for f in facilities if f['id'] in reps).items())),
        byOperatorType=dict(sorted(Counter(f['type'] for f in facilities if f['id'] in reps).items())))
