"""Generate deterministic maintenance tasks from the validated audit; read-only discovery."""
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
import hashlib,json,re
from pathlib import Path
from scripts.versioning import snapshot_fields
from urllib.parse import urldefrag,urlsplit
from monitoring import engine
from .discovery import Crawler, origin, safe_link, discover_links, link_score

ROOT=Path(__file__).resolve().parent
POLICY=json.loads((ROOT/'policy.json').read_text())
STATE=ROOT/'state.json'

def stamp():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def key(*parts):return hashlib.sha256('\x1f'.join(parts).encode()).hexdigest()[:20]
def utc(s):return datetime.fromisoformat(s)
def recent(s,now,days):return bool(s and utc(s)>utc(now)-timedelta(days=days))
def canonical(url):return urldefrag(url)[0].rstrip('/')
from census import counted_ids
def problem(r):
    if engine.pending_first_read(r):return 'not yet checked'
    if r['result']=='deferred':return r.get('lastFailure')
    return None if r['result']=='ok' else r['result']

def queues(data,facilities,old,now):
    rows=data['monitor']['facilities']; counted=counted_ids()
    prior={r['facilityId']:r for r in old.get('tasks',[])}
    by_facility={f['id']:f for f in facilities}
    tasks=[]
    for row in rows:
        status=row['status']
        # A routine deferred read is not an evidence gap while rolling coverage remains valid.
        effective=row['failover']['scope'] if 'failover' in row else row['recentStatus'] if status=='unverified' and row.get('recentStatus')!='unverified' else status
        f=row['facilityId']; item=prior.get(f,{})
        failures=sum(bool(problem(data['sources'][u])) for u in set(by_facility[f]['sources']))
        if effective not in ('unverified','documentary') and not failures:continue
        reason='coverage gap' if effective=='unverified' else 'documentary only' if effective=='documentary' else 'incomplete primary sources'
        priority=(0 if effective=='unverified' else 1 if effective=='documentary' else 6)+(0 if f in counted else 3)
        tasks.append(dict(facilityId=f,name=row['name'],status=status,effectiveStatus=effective,counted=f in counted,priority=priority,reason=reason,incompletePrimary=failures,
                          firstSeen=item.get('firstSeen',now),lastDiscovery=item.get('lastDiscovery'),lastAction=item.get('lastAction'),attempts=item.get('attempts',0)))
    tasks.sort(key=lambda t:(t['priority'],t['lastDiscovery'] or '',t['facilityId']))
    member=defaultdict(set)
    for f in facilities:
        for u in f['sources']:member[u].add(f['id'])
    old_sources={r['url']:r for r in old.get('sourceQueue',[])}
    sources=[]
    for u,r in sorted(data['sources'].items()):
        result=problem(r)
        if not result:continue
        entry=old_sources.get(u,{})
        sources.append(dict(id=key(u),url=u,facilityIds=sorted(member[u]),counted=bool(member[u]&counted),result=result,
            observedResult=r['result'],firstSeen=entry.get('firstSeen',now),lastAttempt=r.get('lastAttempt'),nextAttempt=r.get('nextAttempt'),failuresConsecutive=r.get('failuresConsecutive',0)))
    sources.sort(key=lambda r:(not r['counted'],r['url']))
    return tasks,sources

def blocked_hosts(data,now,old=None):
    out={}
    for url,r in {**data['sources'],**data.get('supplementarySources',{})}.items():
        if r.get('retired') and engine.due(r,now):continue
        if origin(url) and (engine.denied(r) or r.get('lastFailure') in ('access check','HTTP 401','HTTP 403','HTTP 429','HTTP 451')):
            # Hold until official source audit runs again; never use discovery to bypass a denial.
            out[origin(url)]=r.get('lastFailure') or r['result']
    for host,h in (old or {}).get('discoveryHolds',{}).items():
        if utc(h['until'])>utc(now):out.setdefault(host,h['reason'])
    return out

def candidate_map(old,known):
    c={}
    for item in old.get('candidates',[]):
        if canonical(item['url']) in known:continue
        if any(c not in {x['id'] for x in engine.registry()} for c in item.get('matchedContracts',[])):continue
        c[item['id']]=item
    return c

def proposed_link(candidates,facility,url,source,method,result,now):
    ident=key(facility,url)
    old=candidates.get(ident,{})
    candidates[ident]=dict(id=ident,facilityId=facility,url=url,discoveredFrom=source,method=method,firstSeen=old.get('firstSeen',now),
                           lastChecked=now,**result)
    return candidates[ident]

def build(data,facilities,old,now,crawler=None):
    tasks,sources=queues(data,facilities,old,now)
    readings={**data['sources'],**data.get('supplementarySources',{})}
    known={canonical(u) for u in readings}
    registry=engine.registry()
    by_id=defaultdict(list)
    for c in registry:by_id[c['facilityId']].append(c)
    candidates=candidate_map(old,known)
    # A successfully matched, real same-origin migration is a deterministic repair proposal.
    # No extra network fetch or retry of any denied endpoint.
    for contract in registry:
        u=contract['url'];r=readings.get(u,{})
        final=r.get('finalUrl')
        if r.get('result')!='ok' or contract['id'] not in r.get('contractMatches',[]) or not final or not r.get('digest'):continue
        # A redirect is observed by the reader. Offline queue regeneration
        # must preserve the observation date even when run days later.
        observed=r.get('read')
        if not observed:continue
        v=safe_link(u,final,{origin(u)} if origin(u) else set())
        if v and canonical(v)!=canonical(u) and canonical(v) not in known:
            ident=key(contract['facilityId'],v)
            if urlsplit(u).fragment or urlsplit(u).query:
                # The exact page/query matters. Do not equate an untested base URL with a page-specific match.
                proposed_link(candidates,contract['facilityId'],v,u,'page/query-scoped redirect review',
                    dict(result='manual migration review',matchedContracts=[],requiredOriginalUrl=u),observed)
            else:
                prior=candidates.get(ident,{})
                old_ids=prior.get('matchedContracts',[]) if prior.get('lastChecked')==observed and prior.get('digest')==r['digest'] else []
                proposed_link(candidates,contract['facilityId'],v,u,'verified same-origin redirect',
                    dict(result='anchor-matched proposal',matchedContracts=sorted(set(old_ids+[contract['id']])),digest=r['digest']),observed)
    # Dedicated public news listing, restricted to configured feed origins.
    feed_map={x['id']:x for x in old.get('feedCandidates',[]) if canonical(x['url']) not in known}
    feed_runs=[]
    feed_history=dict(old.get('feedHistory',{}))
    for r in old.get('feedChecks',[]):feed_history.setdefault(r['feed'],old.get('at'))
    if crawler:
        for feed in POLICY.get('legacyFeeds',[]):
            if crawler.exhausted:break
            if recent(feed_history.get(feed),now,POLICY['retryDays']):continue
            feed_history[feed]=now
            r=crawler.get(feed);found=0
            if r.status=='ok':
                for u,label in discover_links(feed,r.body,{origin(feed)}):
                    if canonical(u) in known:continue
                    txt=engine.normalise(urlsplit(u).path+' '+label)
                    if not re.search(r'\b(new|open(?:s|ed|ing)?|commission(?:ing|ed)?|launch(?:es|ed)?|fund(?:ed|ing)?|establish(?:ed|ment)?|upgrade)\b',txt):continue
                    if not re.search(r'\b(cleanroom|clean room|microfabrication|nanofabrication|foundry|fab|fabrication facility|manufacturing facility|semiconductor packaging)\b',txt):continue
                    ident=key('feed',u); prior=feed_map.get(ident,{})
                    feed_map[ident]=dict(id=ident,url=u,feed=feed,firstSeen=prior.get('firstSeen',now),lastSeen=now,status='headline lead only; identity and duplication unreviewed');found+=1
                    if found>=10:break
            feed_runs.append(dict(feed=feed,result=r.status,leads=found))
    attempts=[]
    if crawler:
        for t in sorted(tasks,key=lambda x:(x['lastDiscovery'] or '',x['priority'],x['facilityId'])):
            if len(attempts)>=POLICY['maxTasks'] or crawler.exhausted:break
            fid=t['facilityId']
            if recent(t['lastDiscovery'],now,POLICY['retryDays']):continue
            # Rotate successful, exact public source seeds; failed URLs are never discovery seeds.
            # Seed origins must already be associated with an evidence contract for this facility.
            eligible=sorted({c['url'] for c in by_id[fid] if readings.get(c['url'],{}).get('result')=='ok'
                and origin(c['url']) and origin(c['url']) not in crawler.blocked
                and safe_link(c['url'],c['url'],{origin(c['url'])}) and not urlsplit(c['url']).path.lower().endswith(('.pdf','/download'))})
            t['lastDiscovery']=now;t['attempts']+=1
            if not eligible:
                t['lastAction']='no eligible readable seed; manual alternate source'
                attempts.append({'facilityId':fid,'result':t['lastAction']});continue
            seed=eligible[(t['attempts']-1)%len(eligible)];host=origin(seed)
            related=[c for c in by_id[fid] if origin(c['url'])==host]
            res=crawler.get(seed)
            options={}
            if res.status=='ok' and res.kind in ('text/html','application/xhtml+xml'):
                for u,label in discover_links(seed,res.body,{host}):
                    options[u]=(link_score(u,label,t),'linked page')
            if host not in crawler.blocked and res.status=='ok':
                for u in crawler.sitemap(host):
                    options.setdefault(u,(link_score(u,'',t),'sitemap'))
            scored=[]
            for url,(score,method) in options.items():
                if canonical(url) in known or score<1 or urlsplit(url).path in ('','/'):continue
                # A word-overlap merely makes a link worth examining. It never establishes identity.
                prior=candidates.get(key(fid,url),{})
                if recent(prior.get('lastChecked'),now,POLICY['candidateRetryDays']):continue
                scored.append((-score,url,method))
            inspected=0;matched=0
            for _,u,method in sorted(scored)[:POLICY['maxCandidatesPerTask']]:
                if crawler.exhausted or host in crawler.blocked:break
                result=crawler.check_candidate(u,related)
                if result['result']=='request budget':break
                proposed_link(candidates,fid,u,seed,method,result,now)
                inspected+=1; matched+=bool(result['matchedContracts'])
            t['lastAction']='matched proposal' if matched else 'no matched proposal' if res.status=='ok' else res.status
            attempts.append(dict(facilityId=fid,seed=seed,result=t['lastAction'],inspected=inspected,matched=matched))
    # Bound stored history; prioritise matches, then most recently examined.
    items=sorted(candidates.values(),key=lambda c:(bool(c['matchedContracts']),c['lastChecked'],c['id']),reverse=True)
    omitted=max(0,len(items)-300);items=items[:300]
    feeds=sorted(feed_map.values(),key=lambda c:(c['lastSeen'],c['id']),reverse=True)[:100]
    # Review-ready additive contract suggestions. No source deletion and no implicit scope promotion.
    reg={c['id']:c for c in registry}
    patches=[]
    for item in items:
        for i in item['matchedContracts']:
            old_contract=reg[i]
            proposal=dict(id=item['facilityId']+':proposal-'+key(i,item['url'])[:12],facilityId=item['facilityId'],url=item['url'],scope=old_contract['scope'],anchors=old_contract['anchors'])
            patches.append(dict(candidateId=item['id'],derivedFrom=i,contract=proposal,approval='required'))
    tasks.sort(key=lambda t:(t['priority'],t['lastDiscovery'] or '',t['facilityId']))
    summary=dict(facilityTasks=len(tasks),countedTasks=sum(t['counted'] for t in tasks),coverageTasks=sum(t['reason']!='incomplete primary sources' for t in tasks),countedCoverageTasks=sum(t['counted'] and t['reason']!='incomplete primary sources' for t in tasks),sourceTasks=len(sources),
        sourceResultCounts=dict(Counter(r['result'] for r in sources)),proposals=sum(bool(c['matchedContracts']) for c in items),
        candidates=len(items),newFabLeads=len(feeds),pendingReview=len(data['monitor']['reviewQueue']),
        requests=sum(crawler.counts.values()) if crawler else 0,discoveryTasks=len(attempts),feedChecks=len(feed_runs),omittedCandidateHistory=omitted)
    holds={h:v for h,v in old.get('discoveryHolds',{}).items() if utc(v['until'])>utc(now)}
    if crawler:holds.update(crawler.holds)
    return dict(**snapshot_fields('maintenance'),monitorAt=data['monitor']['at'],at=now,mode='live' if crawler else 'offline triage',
                summary=summary,tasks=tasks,sourceQueue=sources,candidates=items,proposedContracts=patches,feedCandidates=feeds,discoveryAttempts=attempts,feedChecks=feed_runs,feedHistory=feed_history,
                requests=crawler.log if crawler else [],discoveryHolds=holds,heldHosts=dict(sorted(crawler.blocked.items())) if crawler else blocked_hosts(data,now,old))
