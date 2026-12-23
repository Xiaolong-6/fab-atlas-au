"""Pure monitoring policy and report construction. URL accessibility != facility evidence."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from functools import lru_cache
import json
import hashlib
from pathlib import Path
import re
from urllib.parse import urlsplit, urldefrag
from . import failover

ROOT = Path(__file__).resolve().parent

@lru_cache(maxsize=1)
def registry():
    return json.loads((ROOT / 'contracts.json').read_text())['contracts']

@lru_cache(maxsize=1)
def by_url():
    grouped = defaultdict(list)
    for c in registry():
        grouped[c['url']].append(c)
    return grouped

def normalise(s):
    return ' '.join(re.findall(r'[a-z0-9]+', s.casefold()))

def matches(text, groups):
    body = ' ' + normalise(text) + ' '
    return all(any(' ' + normalise(p) + ' ' in body for p in group) for group in groups)

def observe(url, body):
    """Match every contract independently, even when the URL is shared."""
    return [c['id'] for c in by_url().get(url, []) if matches(body,c['anchors'])]

def denied(r):
    return r.get('http') in (401,403,429,451) or r.get('result') in ('access check','HTTP 401','HTTP 403','HTTP 429','HTTP 451')

def transient(r):
    return not denied(r) and (r.get('http') in (408,500,502,503,504) or r.get('result') in (
        'ERR_HTTP2_PROTOCOL_ERROR','TimeoutError','browser TimeoutError','ERR_TIMED_OUT',
        'URLError','ConnectionError','ConnectionResetError','RemoteDisconnected','render timeout',
        'ERR_CONNECTION_RESET','ERR_CONNECTION_CLOSED','ERR_EMPTY_RESPONSE'))

def retry_after(value, now):
    if not value:
        return None
    try:
        try:
            return now + timedelta(seconds=max(0,int(value)))
        except ValueError:
            parsed=parsedate_to_datetime(value)
            return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except (ValueError,TypeError,OverflowError):
        return None

def due(old, stamp):
    """Never re-request before explicitly scheduled next check."""
    return not old.get('nextAttempt') or datetime.fromisoformat(old['nextAttempt']) <= datetime.fromisoformat(stamp)

def pending_first_read(r):
    """Include older snapshots that replaced an unattempted source with a deferral."""
    return (r.get('result') in ('not yet checked','deferred')
            and not any(r.get(k) for k in ('lastAttempt','read','lastFailure')))

def schedule(old, new, stamp):
    if new['result']=='deferred':
        return {k:old[k] for k in ('nextAttempt','failuresConsecutive','lastAttempt','lastFailure') if k in old}
    now=datetime.fromisoformat(stamp)
    skipped=new['result'] in ('host rate limited','host time budget')
    failures=0 if new['result']=='ok' else old.get('failuresConsecutive',0)+(0 if skipped else 1)
    days=(14 if new['result']=='host rate limited' else 1) if skipped else 6 if not failures else min(56, 14*2**min(failures-1,2)) if denied(new) else min(28,7*2**min(failures-1,2))
    next_attempt=now+timedelta(days=days)
    if new.get('http')==429:
        retry=retry_after(new.get('retryAfter'),now)
        if retry:
            next_attempt=max(next_attempt,retry)
    return dict(lastAttempt=old.get('lastAttempt') if skipped else stamp,nextAttempt=next_attempt.isoformat(timespec='seconds'),
                failuresConsecutive=failures,lastFailure=old.get('lastFailure') if skipped else new['result'] if failures else None)

def collection_healthy(primary, due_urls, results, prior):
    """Reject systemic reader failure; a few failed due checks are still recorded."""
    known={u for u in primary & due_urls if prior.get(u,{}).get('result')=='ok'}
    recovered=sum(results[u]['result']=='ok' for u in known)
    if len(known)>=20 and recovered/len(known)<0.5:
        return False
    if len(due_urls)>=20 and not any(r['result']=='ok' for r in results.values()):
        return False
    return True

def citation_urls():
    # Keep decision citations under observation without giving them a match
    # or borrowing another record's contract for a shared URL.
    from census import registry as census_registry
    return {u for d in census_registry()['decisions'].values() for u in d['evidenceUrls']}

def retired_contracts():
    return json.loads((ROOT / 'retired-contracts.json').read_text())

def validate_registry(facilities):
    ids={r['id'] for r in facilities}
    contracts=registry()
    assert {c['facilityId'] for c in contracts}==ids
    assert len({c['id'] for c in contracts})==len(contracts)
    for c in contracts:
        p=urlsplit(c['url'])
        assert p.scheme=='https' and p.hostname and not p.username and not p.password
        assert c['scope'] in ('facility','project','documentary')
        assert c['anchors'] and all(group and all(normalise(a) for a in group) for group in c['anchors'])
        stage=next(r['stage'] for r in facilities if r['id']==c['facilityId'])
        assert c['scope']!='project' or stage!='Existing'

def review_queue(alerts, previous, readings, stamp):
    """Keep content-change review tasks until an explicit human disposition."""
    closed=json.loads((ROOT/'dispositions.json').read_text())['closed']
    persistent={'source changed','source missing','coverage changed','redirect','expected evidence absent','repeated source failure'}
    queue={a['id']:a for a in previous.get('reviewQueue',[]) if a['id'] not in closed}
    for a in alerts:
        identity={k:a.get(k) for k in ('type','facilityId','url','contractId','previous','status','finalUrl')}
        if a['type']=='source changed':
            identity['digest']=readings[a['url']].get('digest')
        key=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()[:20]
        a['id']=key
        if key in closed: continue
        if a['type'] in persistent:
            old=queue.get(key,{})
            queue[key]={**a,'firstSeen':old.get('firstSeen',stamp),'lastSeen':stamp}
    return sorted(queue.values(),key=lambda a:(a['severity']!='high',a['firstSeen'],a['id']))

def report(facilities, readings, previous, stamp, events):
    validate_registry(facilities)
    by_facility=defaultdict(list)
    for c in registry():
        r=readings[c['url']]
        state='matched' if r['result']=='ok' and c['id'] in r.get('contractMatches',[]) else 'anchor mismatch' if r['result']=='ok' else r['result']
        if c['id'] in r.get('pendingContracts',[]):state='not yet checked'
        recent=(not denied(r) and not r.get('lastFailure')) and (state=='matched' or (r['result']=='deferred' and not r.get('lastFailure') and c['id'] in r.get('contractMatches',[]) and c['id'] not in r.get('pendingContracts',[]))) and r.get('read') and datetime.fromisoformat(stamp)-timedelta(days=8)<=datetime.fromisoformat(r['read'])<=datetime.fromisoformat(stamp)
        by_facility[c['facilityId']].append(dict(contractId=c['id'],url=c['url'],scope=c['scope'],recentMatch=bool(recent),
          result=state,anchorGroups=c['anchors'],lastRead=r.get('read'),nextAttempt=r.get('nextAttempt'),method=r.get('method'),
          failuresConsecutive=r.get('failuresConsecutive',0)))
    rows=[]
    alerts=[]
    old_rows={r['facilityId']:r for r in previous.get('facilities',[])}
    source_members=defaultdict(set)
    for f in facilities:
        for url in f['sources']:
            source_members[url].add(f['id'])
    from census import registry as census_registry
    for fid,decision in census_registry()['decisions'].items():
        for u in decision['evidenceUrls']:
            source_members[u].add(fid)
    for f in facilities:
        evidence=by_facility[f['id']]
        scopes={c['scope'] for c in evidence if c['result']=='matched'}
        status='facility' if 'facility' in scopes else 'project' if 'project' in scopes else 'documentary' if 'documentary' in scopes else 'unverified'
        recent_scopes={c['scope'] for c in evidence if c['recentMatch']}
        recent_status=next((k for k in ('facility','project','documentary') if k in recent_scopes),'unverified')
        primary_read=sum(readings[u]['result']=='ok' for u in set(f['sources']))
        alternatives=sum(c['result']=='matched' and c['url'] not in f['sources'] for c in evidence)
        row=dict(facilityId=f['id'],name=f['name'],city=f['city'],stage=f['stage'],status=status,recentStatus=recent_status,primaryRead=primary_read,primaryTotal=len(set(f['sources'])),alternativeMatches=alternatives,evidence=evidence)
        row['failover']=failover.choose(f['sources'],evidence,readings,stamp)
        rows.append(row)
        # Compare the same eight-day evidence window on both sides. A deferred
        # check changes the run's raw counts but can leave coverage intact.
        old=old_rows.get(f['id'],{})
        before=old.get('failover',{}).get('scope',old.get('recentStatus',old.get('status')))
        effective=row['failover']['scope']
        if row['failover']['scope']=='unverified':
            alerts.append(dict(type='coverage gap',facilityId=f['id'],severity='high',status='unverified',urls=[c['url'] for c in evidence]))
        elif row['failover']['scope']=='documentary':
            alerts.append(dict(type='documentary only',facilityId=f['id'],severity='review',status='documentary',urls=[c['url'] for c in evidence if c['recentMatch'] and c['scope']=='documentary']))
        if before and before!=effective:
            alerts.append(dict(type='coverage changed',facilityId=f['id'],severity='review',previous=before,status=effective))
        for c in evidence:
            if c['result']=='anchor mismatch':
                alerts.append(dict(type='expected evidence absent',facilityId=f['id'],severity='review',url=c['url'],contractId=c['contractId']))
    for url,r in readings.items():
        event=events[url]
        if event=='retired':continue
        ids=sorted({c['facilityId'] for c in by_url().get(url,[])}|source_members[url])
        if event=='changed':
            alerts.append(dict(type='source changed',severity='high' if set(r.get('added',[])+r.get('removed',[])) & {'construction','commissioning','operator','funding','procurement','pilot production','RFI','RFP','booking','maintenance'} else 'review',url=url,facilityIds=ids,added=r.get('added',[]),removed=r.get('removed',[])))
        elif event=='missing' or (r.get('failuresConsecutive',0)>=2 and r['result'] not in ('ok','deferred')):
            alerts.append(dict(type='source missing' if event=='missing' else 'repeated source failure',severity='review',url=url,facilityIds=ids,result=r['result']))
        if r.get('finalUrl') and urldefrag(r['finalUrl'])[0]!=urldefrag(url)[0]:
            alerts.append(dict(type='redirect',severity='review',url=url,finalUrl=r['finalUrl'],facilityIds=ids))
    queue=review_queue(alerts,previous,readings,stamp)
    alerts.sort(key=lambda a:(a['severity']!='high',a['type'],a.get('facilityId',''),a.get('url','')))
    primary={u for f in facilities for u in f['sources']}
    from census import counted_ids
    counted=counted_ids()
    fab_coverage=Counter(r['status'] for r in rows if r['facilityId'] in counted)
    from scripts.versioning import META
    return dict(version=META['version'],schemaVersion=1,at=stamp,summary=dict(records=len(rows),coverage=dict(Counter(r['status'] for r in rows)),documentedFabGroups=len(counted),fabGroupCoverage=dict(fab_coverage),failover=failover.summary(rows,counted),
      http403=dict(primary=sum(readings[u]['result']=='HTTP 403' or readings[u].get('http')==403 for u in primary),supplementary=sum(readings[u]['result']=='HTTP 403' or readings[u].get('http')==403 for u in set(readings)-primary)),
      primaryTotal=len(primary),primaryRead=sum(readings[u]['result']=='ok' for u in primary),recordsWithReadablePrimary=sum(r['primaryRead']>0 for r in rows),recordsWithNoReadablePrimaryAndMatchedAlternative=sum(r['primaryRead']==0 and r['alternativeMatches']>0 for r in rows),
      supplementaryTotal=len(set(readings)-primary),supplementaryRead=sum(readings[u]['result']=='ok' for u in set(readings)-primary),
      deferred=sum(r['result']=='deferred' for r in readings.values()),hostRateLimited=sum(r['result']=='host rate limited' for r in readings.values()),hostBudgetSkipped=sum(r['result']=='host time budget' for r in readings.values()),recentCoverage=dict(Counter(r['recentStatus'] for r in rows)),alerts=len(alerts),pendingReview=len(queue)),facilities=rows,alerts=alerts,reviewQueue=queue)

