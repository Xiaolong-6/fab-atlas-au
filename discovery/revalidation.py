"""Recheck excluded/uncertain operations without ever promoting a Fab.

The curated watch registry supplements the live census, not its count. Direct
observations and indexed excerpts remain separate, with one review case per
target and URL/content dedup. State is embedded in the existing archive.
"""
import argparse,hashlib,json,re
from collections import Counter
from datetime import datetime,timedelta
from pathlib import Path
from urllib.parse import urlsplit
from census import registry as census_registry,counted_ids
from maintenance.discovery import Crawler,origin,safe_link
from maintenance.state import stamp,blocked_hosts
from monitoring.engine import matches,normalise,registry as contracts
from monitoring.reader import Text,parse

REG=Path(__file__).with_name('review-watch.json')
STATE=Path(__file__).with_name('state.json')
POLICY={'maxRequests':36,'maxHostRequests':6,'maxSeconds':220}
MAX_TARGETS=8
RELEASE_MAX_TARGETS=12
RELEASE_POLICY={**POLICY,'maxRequests':60,'maxSeconds':250}
MAX_SOURCES=3
DIGEST=re.compile(r'[a-f0-9]{64}')
CUES=re.compile(r'\b(?:microfabricat\w*|nanofabricat\w*|microchannel\w*|microfluidic\w*|wafer\w*|fabricat\w*|manufactur\w*|photolithograph\w*|lithograph\w*|etch\w*|bond\w*|commission\w*|clean\s*room|assembly|relocat\w*|production|facility|facilities|sputter\w*|evaporat\w*|acqui\w*|clos\w*|repurpos\w*|decommission\w*|transfer\w*|outsourc\w*|merg\w*|renam\w*|sold|sale|liquidat\w*|asset\w*)\b',re.I)

def read(p):return json.loads(Path(p).read_text())
def write(p,v):
    p=Path(p);tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n');tmp.replace(p)
def key(s):return hashlib.sha256(s.encode()).hexdigest()
def urlkey(url):
    from discovery.ai_search import canonical
    return canonical(url)
def groups_valid(gs):return isinstance(gs,list) and bool(gs) and all(isinstance(g,list) and g and all(isinstance(s,str) and normalise(s) for s in g) for g in gs)

def catalog(facilities=None,census=None):
    """Manual leads + every existing-directory non-representative classification.
    Shared members share their existing group; they are not new count groups.
    Projects are already covered by project monitoring, not exclusion watches.
    """
    facilities=read('data/facilities.json') if facilities is None else facilities
    census=census_registry() if census is None else census
    rep=counted_ids(census);dec=census['decisions'];ids={f['id'] for f in facilities}
    manual=read(REG);assert manual['schemaVersion']==1
    assert len(set(manual['reviewedChanges']))==len(manual['reviewedChanges']) and all(re.fullmatch('[a-f0-9]{24}',i) for i in manual['reviewedChanges'])
    rows={}
    for t in manual['targets']:
        assert re.fullmatch('[a-z0-9-]+',t['id']) and t['id'] not in rows
        assert t['facilityId'] is None or t['facilityId']==t['id'] and t['facilityId'] in ids
        assert set(t['relatedFacilityIds'])<=ids
        assert t['decision'] in ('excluded','unresolved') and t['rationale'] and t['reviewedAt']
        assert t['priority'] in (0,1,2) and 7<=t['intervalDays']<=90 and groups_valid(t['indexAnchors'])
        assert t['query'] and t['sources']
        assert isinstance(t.get('releaseReview',False),bool)
        assert all(isinstance(a,str) and a.strip() for a in t.get('aliases',[]))
        assert set(t.get('relatedWatchIds',[]))<= {x['id'] for x in manual['targets']} - {t['id']}
        for s in t['sources']:
            assert safe_link(s['url'],s['url'],{origin(s['url'])})==s['url'] and groups_valid(s['anchors'])
            assert s['role'] in ('primary','alternate','context')
        assert len({urlkey(s['url']) for s in t['sources']})==len(t['sources'])
        if t['facilityId'] not in rep:rows[t['id']]=t
    by_id={}
    for c in contracts():by_id.setdefault(c['facilityId'],[]).append(c)
    for f in facilities:
        fid=f['id'];d=dec[fid]
        if fid in rep or fid in rows or d['classification']=='Project':continue
        # Derive safe, exact source contracts, not new arbitrary origins.
        sources=[];seen=set()
        for c in by_id.get(fid,[]):
            u=c['url']
            if urlkey(u) in seen or not safe_link(u,u,{origin(u)})==u or urlsplit(u).path.lower().endswith('.pdf'):continue
            sources.append(dict(url=u,anchors=c['anchors'],role='primary' if not sources else 'alternate'));seen.add(urlkey(u))
            if len(sources)>=3:break
        # Index target names + operator/locality; source-specific anchors
        # only identify the reviewed contract, not current local manufacture.
        name=f['name'];host=f['host'].split(' · ')[0];city=f['city']
        identity=[name]
        short=name.split(' · ')[0]
        if len(short.split())>=2 and short!=name:identity.append(short)
        rows[fid]=dict(id=fid,name=name,facilityId=fid,decision='unresolved' if d['classification'] in ('Unresolved','Shared/possible duplicate') else 'excluded',
            rationale=d['rationale'],reviewedAt=d['reviewed'],priority=1 if d['classification']=='Unresolved' else 2,intervalDays=21 if d['classification']=='Unresolved' else 42,
            query=f'{name} {host} {city} Australia independent microfabrication device fabrication facility equipment production',indexAnchors=[identity,[host,city]],sources=sources,
            relatedFacilityIds=[g['representativeId'] for g in census['groups'] if g['id']==d['groupId'] and fid!=g['representativeId']])
    return rows

def empty():return {'schemaVersion':1,'targets':{},'changes':{},'lastRun':None,'holds':{}}
def due(last,now,days):return not last or datetime.fromisoformat(last)+timedelta(days=days)<=datetime.fromisoformat(now)
def observations(state,tid):return state['targets'].setdefault(tid,{'sources':{}})
def fingerprint(body):
    # Body normalisation avoids punctuation/whitespace churn. Watch only bounded
    # context windows near process/site terms rather than an entire nav/footer.
    norm=normalise(body)
    parts=set()
    for m in CUES.finditer(norm):
        parts.add(norm[max(0,m.start()-90):min(len(norm),m.end()+90)])
        if len(parts)>=150:break
    return key('\n'.join(sorted(parts))) if parts else None

def record(state,t,url,body,now,channel):
    """Anchor matched observations only. Index != direct, no content stored."""
    uk=urlkey(url);digest=fingerprint(body)
    if not uk or not digest:return False
    target=observations(state,t['id']);sources=target['sources'];sid=key(channel+'|'+uk)[:24]
    old=sources.get(sid,{})
    row={'url':url,'urlKey':uk,'channel':channel,'digest':digest,'seenDigests':sorted(set(old.get('seenDigests',[old['digest']] if old else []))|{digest}),'firstSeen':old.get('firstSeen',now),'lastSeen':now,'matched':True}
    sources[sid]=row
    # First direct read of a reviewed source establishes baseline only. A
    # previously unseen indexed result is a lead, unless it is a curated URL.
    known=uk in {urlkey(s['url']) for s in t['sources']}
    changed=(old and digest not in old.get('seenDigests',[old['digest']])) or (channel=='index' and not old and not known)
    if changed:
        ident=key(t['id']+'|'+uk+'|'+digest)[:24]
        if ident not in state['changes']:
            state['changes'][ident]={'id':ident,'targetId':t['id'],'url':url,'urlKey':uk,'digest':digest,'channel':channel,'firstSeen':now,'reviewRequired':True}
    return True

def index_queries(facilities=None):
    return [dict(id='review:'+t['id'],kind='revalidation',facilityId=None,watchId=t['id'],query=t['query'],priority=t['priority'],intervalDays=t['intervalDays']) for t in catalog(facilities).values()]

def index_observation(state,t,result,now):
    if not isinstance(result,dict) or not isinstance(result.get('content'),str) or not isinstance(result.get('title'),str):return False
    url=result.get('url');uk=urlkey(url)
    if not uk:return False
    from discovery.ai_search import NON_SOURCE_DOMAINS
    host=urlsplit(uk).hostname
    if any(host==d or host.endswith('.'+d) for d in NON_SOURCE_DOMAINS):return False
    body=(result['title']+' '+result['content'])[:2500]
    if not matches(body,t['indexAnchors']) or not CUES.search(body):return False
    return record(state,t,url,body,now,'index')

def direct(state,targets,now,crawler,focus=False):
    """Bounded fair rotation. Separate last consideration from actual reads.
    Failed/unmatched primary triggers exact allowed alternate, not evasion.
    """
    state=state or empty();holds={h:v for h,v in state.get('holds',{}).items() if v['until']>now}
    due_rows=[t for t in targets.values() if t['sources'] and ((focus and t.get('releaseReview',False)) or (not focus and due(state['targets'].get(t['id'],{}).get('lastConsidered'),now,t['intervalDays'])))]
    due_rows.sort(key=lambda t:(state['targets'].get(t['id'],{}).get('lastConsidered',''),t['priority'],t['id']))
    checks=[]
    for t in due_rows[:RELEASE_MAX_TARGETS if focus else MAX_TARGETS]:
        if crawler.exhausted:break
        target=observations(state,t['id']);target['lastConsidered']=now
        previous=target.get('checks',{});current=[];matched=[]
        # Primary + distinct-domain alternative, prioritise unread sources
        # and periodically rotate context even when preferred source works.
        choices=t['sources'];first=choices[0];rest=sorted(choices[1:],key=lambda s:(origin(s['url'])==origin(first['url']),previous.get(s['url'],{}).get('at',''),s['role']=='context',s['url']))
        for s in ([first]+rest)[:MAX_SOURCES]:
            if crawler.exhausted:break
            u=s['url'];r=crawler.get(u);result=r.status
            if result=='ok':
                if r.kind not in ('text/html','application/xhtml+xml','text/plain'):result='unsupported body'
                else:
                    if r.kind=='text/plain':body=r.body
                    else:
                        p=Text();p.feed(r.body);body=' '.join(p.parts)
                    result='anchor matched' if matches(body,s['anchors']) and record(state,t,u,body,now,'direct') else 'readable, anchors unmatched'
            check={'url':u,'result':result,'at':now,'role':s['role']}
            current.append(check);previous[u]=check
            if result=='anchor matched' and s['role']=='context':
                check['result']='context anchor matched'
            elif result=='anchor matched':matched.append(u)
            # Even a successful primary gets at least one alternate check for
            # independent evidence; no unbounded detail traversal.
            if len(current)>=2 and matched:break
        target['checks']=previous
        if matched:target['lastDirectMatch']=now
        target['activeSource']=matched[0] if matched else None
        checks.append({'targetId':t['id'],'checks':current,'matched':matched,'activeSource':target['activeSource']})
    holds.update(crawler.holds);state['holds']=holds
    state['lastRun']={'at':now,'checks':checks,'requests':list(crawler.log),'mode':'release review' if focus else 'scheduled review'}
    return state

def verify(state,targets,channel):
    assert state['schemaVersion']==1
    for tid,t in state['targets'].items():
        # Retire obsolete target IDs without deleting historical observations.
        assert re.fullmatch('[a-z0-9-]+',tid)
        for sid,s in t['sources'].items():
            assert s['channel']==channel and urlkey(s['url'])==s['urlKey'] and s['matched'] is True
            assert sid==key(channel+'|'+s['urlKey'])[:24] and DIGEST.fullmatch(s['digest'])
            assert s['digest'] in s.get('seenDigests',[s['digest']]) and all(DIGEST.fullmatch(d) for d in s.get('seenDigests',[]))
            assert datetime.fromisoformat(s['firstSeen'])<=datetime.fromisoformat(s['lastSeen'])
        if channel=='direct':
            assert not t.get('activeSource') or t['checks'][t['activeSource']]['result']=='anchor matched'
    for ident,c in state['changes'].items():
        assert c['targetId'] in state['targets'] and c['channel']==channel and c['reviewRequired'] is True
        assert urlkey(c['url'])==c['urlKey'] and DIGEST.fullmatch(c['digest'])
        assert ident==c['id']==key(c['targetId']+'|'+c['urlKey']+'|'+c['digest'])[:24]
    last=state['lastRun']
    if channel=='direct' and last:
        release=last['mode']=='release review'
        policy=RELEASE_POLICY if release else POLICY
        assert len(last['checks'])<=(RELEASE_MAX_TARGETS if release else MAX_TARGETS) and len(last['requests'])<=policy['maxRequests']
        assert len({t['targetId'] for t in last['checks']})==len(last['checks'])
        assert max(Counter(origin(x['url']) for x in last['requests']).values(),default=0)<=POLICY['maxHostRequests']
        for t in last['checks']:
            assert len(t['checks'])<=MAX_SOURCES and len({x['url'] for x in t['checks']})==len(t['checks'])
            assert t['matched']==[x['url'] for x in t['checks'] if x['result']=='anchor matched']
            assert t['activeSource']==(t['matched'][0] if t['matched'] else None)
    return True

def pending_targets(direct_state,index_state,targets=None):
    reviewed=set(read(REG)['reviewedChanges'])
    # One case per target; overlapping direct/index observations don't add counts.
    active=set(targets if targets is not None else catalog())
    return sorted({c['targetId'] for s in (direct_state or empty(),index_state or empty()) for k,c in s['changes'].items() if k not in reviewed and c['targetId'] in active})

def shared_reports(direct_state):
    return (direct_state,(direct_state.get('reviewWatch') or {}).get('lastRun') or {})
def inherited_holds(direct_state):
    return {**direct_state.get('holds',{}),**(direct_state.get('reviewWatch') or {}).get('holds',{})}

def main():
    p=argparse.ArgumentParser();p.add_argument('--live',action='store_true');p.add_argument('--release',action='store_true');p.add_argument('--verify',action='store_true');p.add_argument('--export',action='store_true');args=p.parse_args()
    state=read(STATE);targets=catalog();old=state.get('reviewWatch') or empty()
    if args.export:
        index=read('discovery/ai-state.json').get('reviewWatch') or empty()
        verify(old,targets,'direct');verify(index,targets,'index')
        print(json.dumps({'targets':list(targets.values()),'direct':old,'index':index,'pendingTargetIds':pending_targets(old,index,targets),'reviewedChanges':read(REG)['reviewedChanges']},ensure_ascii=False));return
    if args.verify:
        verify(old,targets,'direct');print('Revalidation ledger verified');return
    if not args.live:raise SystemExit('Use --live or --verify')
    now=stamp();audit=read('data/audit.json');maint=read('maintenance/state.json');repair=read('maintenance/ai-repair-state.json') if Path('maintenance/ai-repair-state.json').exists() else {}
    blocked=blocked_hosts(audit,now,maint)
    for h,v in {**inherited_holds(state),**repair.get('holds',{})}.items():
        if v['until']>now:blocked[h]=v['reason']
    prior=Counter(origin(x['url']) for s in (maint,repair,*shared_reports(state)) if s.get('at','')[:10]==now[:10] for x in s.get('requests',[]))
    crawler=Crawler(RELEASE_POLICY if args.release else POLICY,blocked,prior_counts=prior)
    out=direct(old,targets,now,crawler,args.release)
    verify(out,targets,'direct')
    last=out['lastRun'];summary={'targets':len(targets),'considered':len(last['checks']),'matchedTargets':sum(bool(x['matched']) for x in last['checks']),'requests':len(last['requests']),'checks':last['checks']}
    print(json.dumps(summary,ensure_ascii=False),flush=True)
    if args.release and (not {t['id'] for t in targets.values() if t.get('releaseReview',False)}<={t['targetId'] for t in last['checks']} or not summary['matchedTargets']):
        raise SystemExit('Release revalidation did not consider all twelve release leads or no anchor match; do not publish')
    state['reviewWatch']=out;write(STATE,state)
if __name__=='__main__':main()
