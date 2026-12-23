"""Optional index-first search and evidence triage. No automatic census promotion.

Tavily returns indexed results, not a direct observation of the original site.
OpenRouter is optional; health-ranked, explicitly zero-price models only classify supplied results.
All user-visible data is metadata; no generated claim becomes monitor evidence.
"""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

from census import counted_ids, registry
from discovery import funding,events,free_models,revalidation,quality
from discovery.engine import signals, duplicate_hints, clip, words
from monitoring.engine import normalise,registry as contract_registry,matches

ROOT=Path(__file__).resolve().parent
STATE=ROOT/'ai-state.json'
DISPOSITIONS=ROOT/'ai-dispositions.json'
TAVILY='https://api.tavily.com/search'
MAX_DAY=36
MAX_MONTH=800
MAX_CANDIDATES=750  # legacy limit; pending observations are never evicted
MAX_BODY=2_000_000
# Separate physical facility, procurement, capital, government and network searches.
NATIONAL={
    'fab-nsw':'Australia New South Wales Sydney Newcastle Wollongong new semiconductor photonic microfabrication facility pilot production',
    'fab-vic':'Australia Victoria Melbourne Geelong semiconductor microfabrication photonics perovskite pilot manufacturing facility expansion',
    'fab-qld':'Australia Queensland Brisbane microelectronics quantum semiconductor device fabrication facility manufacturing site expansion',
    'fab-sa':'Australia South Australia Adelaide semiconductor photonics microelectronics wafer cleanroom fabrication facility expansion',
    'fab-west':'Australia Western Australia Perth Tasmania Hobart ACT Canberra NT Darwin microfabrication photonics semiconductor device fabrication facility',
    'grant-federal':'Australia semiconductor photonics quantum device fabrication research infrastructure government grant award ARC LIEF CRC-P Industry Growth Program ARENA',
    'grant-state':'Australia state investment government grant semiconductor photonics microfabrication manufacturing facility Queensland Victoria NSW South Australia',
    'capital':'Australian semiconductor photonic chip manufacturing startup raised capital secured funding investment round',
    'debt':'Australia semiconductor photonics advanced manufacturing facility debt funding loan Export Finance Australia National Reconstruction Fund investment',
    'procurement':'Australia semiconductor photonics cleanroom microfabrication facility equipment tender procurement contract award fabrication infrastructure',
    'finance-medtech':'Australia microfluidic biosensor photonic device manufacturing grant award NHMRC MRFF AEA commercialisation',
    'finance-operator':'Australian semiconductor fabrication photonics perovskite company ASX investor announcement capital placement grant funding facility',
    'finance-investor':'Australian semiconductor photonics microelectronics microfluidic manufacturing venture capital investor Series grant investment announced',
    'finance-procurement':'Australia semiconductor wafer cleanroom photonics equipment fabrication award AusTender contract notice CN',
    'fab-methods':'Australian research laboratory Methods in-house fabricated microfluidic chips photolithography sputtering cleanroom equipment new pilot facility',
    'fab-lifecycle':'Australia semiconductor microfabrication photonics cleanroom facility relocation repurposed new line acquired commissioned manufacturing',
}
MONEY=re.compile(r'\b(?:grant\w*|fund\w*|invest\w*|equity|capital raising|venture capital|seed round|series [a-e]|loan\w*|debt|procurement|tender|contract award|financ\w*)\b',re.I)
# Generic investor conferences, corporate profiles and "interested in investing" are not financing events.
FINANCE_EVENT=re.compile(r'\b(?:raised|raises|received|receives|secured|secures|awarded|awards|granted|funded|invested|invests|backs|backed|selected for funding|funding round|capital raising|seed funding|series [a-e] round|grant recipient|grant recipients|financing agreement|loan agreement|contract award|tender awarded|grant funding|investment commitment|funding package)\b',re.I)
FINANCE_AMOUNT=re.compile(r'(?:A\$|AU\$|\$|AUD\s*)\s*\d',re.I)
PHYSICAL_SECTOR=re.compile(r'\b(?:semiconductor\w*|microelectronics|photonics|photonic\s*chips?|optoelectronic\w*|micro\s*fabricat\w*|nano\s*fabricat\w*|clean\s*room|wafer\w*|perovskite\w*|photovoltaic\w*|quantum\s*(?:chips?|devices?|processors?|sensors?|hardware\s*manufacturing))\b',re.I)
# Broad "quantum computing" alone includes software, and hardware compatibility
# is not device manufacturing. Require the physical sector and finance event
# to occur near each other rather than mixing unrelated roundup entries.
def financing_event(body):
    sectors=list(PHYSICAL_SECTOR.finditer(body))
    for sector in sectors:
        context=body[max(0,sector.start()-240):sector.end()+240]
        if MONEY.search(context) and (FINANCE_EVENT.search(context) or (FINANCE_AMOUNT.search(context) and re.search(r'\b(?:funding|investment|grant|capital|loan)\b',context,re.I))):
            return True
    return False
NON_SOURCE_DOMAINS={'youtube.com','youtu.be','linkedin.com','facebook.com','instagram.com','tiktok.com','x.com','twitter.com','reddit.com','muckrack.com','en-academic.com','tavily.com','e-architect.com'}
# Explicit reviewed search names for the remaining three documentary-level groups.
TARGETS={
 'across-microfluidic-chip-fabrication':('Australian Centre for Research on Separation Science University of Tasmania microchip fabrication facility equipment Hobart',('australian centre for research on separation science','across'),('university of tasmania','utas','hobart')),
 'monash-applied-microfluidics-bioengineering-lab':('Applied Microfluidics and Bioengineering Monash microfabrication laboratory Nosrati',('applied microfluidics and bioengineering','amb lab'),('monash',)),
 'printed-photovoltaics-facility':('CSIRO Clayton Printed Photovoltaics Facility PPVF pilot production roll to roll',('printed photovoltaics facility','ppvf'),('csiro',)),
}
LABELS=free_models.LABELS
TRACKING={'fbclid','gclid','mc_cid','mc_eid','ref','referrer'}
SENSITIVE={'token','key','auth','signature','access_token','api_key','password','credential','sig','expires'}

def now_stamp():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def read(path):return json.loads(Path(path).read_text())
def write(path,value):
    p=Path(path);tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n');tmp.replace(p)

def canonical(value):
    """Deduplicate public HTTPS links only; no IP targets or secret-bearing URLs."""
    if not isinstance(value,str) or len(value)>1500 or re.search(r'[\x00-\x20\x7f\\]',value):return None
    try:
        p=urlsplit(value);host=(p.hostname or '').lower().rstrip('.')
        if p.scheme.lower()!='https' or p.username or p.password or p.port not in (None,443):return None
        if not re.fullmatch(r'(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z][a-z0-9-]{1,63}',host):return None
        if host.endswith(('.local','.internal','.localhost','.test','.invalid','.example','.onion')):return None
        query=parse_qsl(p.query,keep_blank_values=True,max_num_fields=50)
        if any(k.lower() in SENSITIVE or k.lower().startswith(('x-amz-','x-goog-')) for k,_ in query):return None
        query=sorted((k,v) for k,v in query if k.lower() not in TRACKING and not k.lower().startswith('utm_'))
        # Do not silently drop nontracking query arguments, e.g. announcement IDs.
        return urlunsplit(('https',host.removeprefix('www.'),p.path.rstrip('/') or '/',urlencode(query),''))
    except (ValueError,TypeError):return None

def identity(url):return hashlib.sha256(url.encode()).hexdigest()[:24]

def observation_id(x):
    if x['kind']!='funding lead':return identity(x['urlKey'])
    return identity('funding|'+x['urlKey']+'|'+('award:'+x['awardId'] if x.get('awardId') else 'headline:'+x['eventHeadline'] if x.get('eventHeadline') else 'snippet:'+x['snippetSha256']))

def migrate(state,audit,now):
    # Preserve old explicit review associations; never reuse a URL disposition for a new award.
    rows={}
    for x in state.get('candidates',[]):
        x=dict(x);ident=observation_id(x)
        if ident!=x['id']:x['legacyIds']=sorted(set(x.get('legacyIds',[]))|{x['id']})
        x.update(id=ident,sourceId=identity(x['urlKey']))
        merge(rows,x)
    state={**state,'candidates':list(rows.values())}
    contracts={c['id']:c for c in contract_registry()}
    records={**audit['sources'],**audit.get('supplementarySources',{})}
    fallbacks=[]
    for old in state.get('indexedFallbacks',[]):
        x=dict(old)
        expires=(datetime.fromisoformat(x['lastSeen'])+timedelta(days=14)).isoformat(timespec='seconds')
        valid=all(i in contracts and contracts[i]['facilityId']==x['facilityId'] and canonical(contracts[i]['url'])==canonical(x['url']) for i in x['contractIds'])
        x.update(expiresAt=expires,availability='contract retired' if not valid else 'direct reading recovered' if records.get(x['url'],{}).get('result')=='ok' else 'expired' if datetime.fromisoformat(expires)<=datetime.fromisoformat(now) else 'indexed only')
        fallbacks.append(x)
    state['indexedFallbacks']=fallbacks
    return state

def empty():
    return dict(schemaVersion=1,queryHistory={},candidates=[],budget={'month':'','monthAttempts':0,'day':'','dayAttempts':0},
                lastRun=None,mode='not configured')

def budget(old,now):
    b=old.get('budget',{})
    return dict(month=now[:7],monthAttempts=b.get('monthAttempts',0) if b.get('month')==now[:7] else 0,
                day=now[:10],dayAttempts=b.get('dayAttempts',0) if b.get('day')==now[:10] else 0)

def query_catalog(facilities):
    rows={r['id']:r for r in facilities};out=[]
    for fid in sorted(counted_ids()):
        r=rows[fid]
        who=f"{r['name']} {r['host']} {r['city']} Australia"
        facility_query=TARGETS[fid][0] if fid in TARGETS else who+' fabrication equipment facility'
        out.extend([dict(id=f'facility:{fid}',kind='facility',facilityId=fid,query=facility_query),
                    dict(id=f'funding:{fid}',kind='funding',facilityId=fid,query=who+' announced awarded grant investment funding procurement')])
    for fid,(query,_,_) in TARGETS.items():
        out.append(dict(id=f'index:{fid}',kind='index fallback',facilityId=fid,query=query+' official source'))
    for key,q in NATIONAL.items():
        out.append(dict(id=key,kind='funding' if not key.startswith('fab-') else 'discovery',facilityId=None,query=q))
    return out

def plan(facilities,audit,old,now,limit=MAX_DAY,only_index=False):
    b=budget(old,now);n=min(MAX_DAY-b['dayAttempts'],MAX_MONTH-b['monthAttempts'],max(0,limit))
    history=old.get('queryHistory',{})
    rows={r['facilityId']:r for r in audit['monitor']['facilities']}
    gaps={fid for fid,r in rows.items() if r.get('failover',{}).get('scope',r['recentStatus'])!='facility' or (r.get('failover',{}).get('active') and datetime.fromisoformat(r['failover']['active']['expiresAt'])<=datetime.fromisoformat(now))}
    def due(q):
        last=history.get(q['id'],{}).get('lastAttempt')
        return not last or datetime.fromisoformat(last)<=datetime.fromisoformat(now)-timedelta(days=6)
    def rank(q):
        last=history.get(q['id'],{}).get('lastAttempt') or ''
        # Oldest first guarantees rotation; uncovered groups first among same age.
        return (last,q['facilityId'] not in gaps,q['id'])
    qs=[q for q in query_catalog(facilities) if due(q) and (only_index not in (True,'index') or q['kind']=='index fallback')]
    national=sorted((q for q in qs if q['facilityId'] is None),key=rank)[:min(6,max(1,n//3),n)]
    local=sorted((q for q in qs if q['facilityId'] is not None),key=rank)
    # Four rotating revalidation searches fit inside the same 36-request
    # free budget. Preserve short/mixed smoke plans and avoid funding starvation.
    review=[]
    if not only_index and n>=12:
        rq=[q for q in revalidation.index_queries(facilities) if revalidation.due(history.get(q['id'],{}).get('lastAttempt'),now,q['intervalDays'])]
        high=sorted((q for q in rq if q['priority']==0),key=rank)[:2]
        rest=sorted((q for q in rq if q not in high),key=rank)
        review=(high+rest)[:4]
    available=max(0,n-len(national)-len(review))
    if n>=12:
        # Force at least a third of local slots toward financing (if due), so
        # alphabetical facility IDs cannot push all finance to the last run.
        fund=sorted((q for q in local if q['kind']=='funding'),key=rank)[:available//3]
        local=fund+[q for q in local if q not in fund]
    chosen=(national+review+local)[:max(0,n)]
    if only_index=='mixed':
        chosen=[]
        for kind in ('index fallback','funding','facility'):
            choices=sorted((q for q in qs if q['kind']==kind),key=rank)
            preferred={'index fallback':'index:monash-applied-microfluidics-bioengineering-lab','funding':'funding:halocell-perovskite-manufacturing','facility':'facility:epiblu-foundry'}
            if choices:chosen.append(next((q for q in choices if q['id']==preferred[kind]),choices[0]))
        chosen=chosen[:max(0,n)]
    for q in chosen:
        if q['kind']=='facility' and q['facilityId'] in gaps:
            blocked=rows[q['facilityId']].get('failover',{}).get('blockedPrimary',[])
            domains=sorted({urlsplit(u).hostname.removeprefix('www.') for u in blocked if urlsplit(u).hostname})
            if domains:q['excludeDomains']=domains[:10]
        elif q['kind']=='index fallback':
            blocked=rows[q['facilityId']].get('failover',{}).get('blockedPrimary',[])
            domains=sorted({urlsplit(u).hostname.removeprefix('www.') for u in blocked if urlsplit(u).hostname})
            if domains:q['includeDomains']=domains[:10]
    return chosen

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

class ProviderFailure(Exception):
    def __init__(self,status):self.status=status

def post(endpoint,key,payload):
    # Fixed allowlisted API endpoints only; never send keys to search results.
    if endpoint!=TAVILY:raise ProviderFailure('unsupported search endpoint')
    req=Request(endpoint,data=json.dumps(payload).encode(),
        headers={'Authorization':'Bearer '+key,'Content-Type':'application/json','Accept':'application/json'},method='POST')
    try:
        # Socket timeouts alone do not bound slow responses that send keepalive bytes.
        deadline=time.monotonic()+35
        with build_opener(NoRedirect()).open(req,timeout=15) as resp:
            body=bytearray()
            while True:
                if time.monotonic()>=deadline:raise ProviderFailure('response deadline exceeded')
                chunk=resp.read1(min(65536,MAX_BODY+1-len(body)))
                if not chunk:break
                body.extend(chunk)
                if len(body)>MAX_BODY:raise ProviderFailure('response too large')
            value=json.loads(body)
            if not isinstance(value,dict):raise ProviderFailure('invalid response')
            return value
    except HTTPError as e:raise ProviderFailure('HTTP '+str(e.code)) from None
    except (URLError,TimeoutError,OSError,ValueError):raise ProviderFailure('network or response error') from None

def search(key,q,transport=post):
    payload=dict(query=q['query'],search_depth='basic',auto_parameters=False,
        max_results=5,topic='general',include_answer=False,include_raw_content=False,include_images=False)
    if q['kind']=='funding' or q['kind']=='discovery':payload['time_range']='month'
    if q.get('excludeDomains'):payload['exclude_domains']=q['excludeDomains']
    if q.get('includeDomains'):payload['include_domains']=q['includeDomains']
    result=transport(TAVILY,key,payload)
    if not isinstance(result.get('results'),list):raise ProviderFailure('invalid search response')
    return result['results'][:5]

def known_sources(audit,other_leads=()):
    raw=set(audit['sources'])|set(audit.get('supplementarySources',{}))
    raw.update(x['url'] for x in other_leads)
    return {u for u in (canonical(x) for x in raw) if u}

def dispositions():
    reviewed=read(DISPOSITIONS)
    assert isinstance(reviewed,dict)
    assert all(re.fullmatch('[a-f0-9]{24}',k) and v.get('decision') in ('rejected','duplicate','reviewed evidence') and v.get('reviewedAt') and v.get('rationale') for k,v in reviewed.items())
    return reviewed

def closed_candidate(x,closed):
    return x['id'] in closed or any(i in closed for i in x.get('legacyIds',[]))

def match_target(body,q,facilities):
    fid=q['facilityId']
    if not fid:return True
    f=next((x for x in facilities if x['id']==fid),None)
    if not f:return False
    value=' '+normalise(body)+' '
    def contains(s):return bool(s and (' '+normalise(s)+' ') in value)
    if fid in TARGETS:
        _,names,hosts=TARGETS[fid]
        return any(contains(n) for n in names) and any(contains(h) for h in hosts)
    if contains(f['name']):return True
    # Commercial financing can refer to the operating company rather than a lab name.
    host=f['host'].split(' · ')[0]
    if q['kind']=='funding' and f['type']=='Commercial' and contains(host):return True
    target=words(f['name']);overlap=target & words(body)
    return bool(target and len(overlap)>=min(2,len(target)) and len(overlap)/len(target)>=.66 and (contains(host) or contains(f['city'])))

def candidate(result,q,facilities,known,now):
    if not isinstance(result,dict):return None
    original=result.get('url');url=canonical(original)
    if not url:return None
    host=urlsplit(url).hostname
    if any(host==d or host.endswith('.'+d) for d in NON_SOURCE_DOMAINS):return None
    title=result.get('title');content=result.get('content')
    if not isinstance(title,str) or not isinstance(content,str):return None
    title=clip(title,140)
    if re.match(r'^https?://',title,re.I):return None
    if not title:return None
    # Search excerpts are untrusted index text; no site download or attempted 403 bypass.
    body=clip(title+' '+content,1200);sig=signals(body)
    isfund=financing_event(body)
    # Ignore incidental funding in equipment, staff profiles and generic sector commentary.
    if re.search(r'/(?:en/)?(?:equipments?|people|staff|media-outlet)/',urlsplit(original).path,re.I) or re.match(r'Insight Snapshot:',title,re.I):isfund=False
    if not isfund and url in known:return None
    country='australian context' in sig or urlsplit(url).hostname.endswith('.au')
    if not country or not match_target(body,q,facilities):return None
    if not isfund and not {'fabrication','facility'}<=set(sig):return None
    if q['kind']=='funding' and not isfund:return None
    if q['kind']=='discovery' and not isfund and not quality.physical_change(body):return None
    if q['kind']=='facility' and not {'fabrication','facility'}<=set(sig):return None
    group_ids={fid:d['groupId'] for fid,d in registry()['decisions'].items()}
    # Record overlap as a hint only; query target itself is never proof of a match.
    hints=duplicate_hints(body,original,facilities,group_ids)
    aid=funding.award_id(body) if isfund else None
    event_hint=events.hint(body) if isfund else None
    row=dict(id=identity(url),sourceId=identity(url),url=original,urlKey=url,title=title,kind='funding lead' if isfund else 'facility or project lead',
                 source='Tavily search index',status='unverified search candidate',reviewRequired=True,
                 firstSeen=now,lastSeen=now,queryIds=[q['id']],searchedFacilityIds=[q['facilityId']] if q['facilityId'] else [],
                 possibleDuplicates=hints,signals=sig,awardId=aid,eventHint=event_hint,snippetSha256=hashlib.sha256(body.encode()).hexdigest())
    row['purpose']='financing' if isfund else 'source repair' if q['kind']=='facility' else 'physical change review'
    if isfund and not aid and (headline:=quality.event_headline(title,original)):
        row['legacyIds']=[observation_id(row)];row['eventHeadline']=headline
    row['id']=observation_id(row)
    return row,body

def indexed_fallback(result,q,audit,now):
    if not isinstance(result,dict) or not q.get('facilityId'):return None
    url=canonical(result.get('url'))
    if not url or not isinstance(result.get('content'),str):return None
    records={**audit['sources'],**audit.get('supplementarySources',{})}
    contracts=[c for c in contract_registry() if c['facilityId']==q['facilityId'] and canonical(c['url'])==url]
    matching=[c for c in contracts if records.get(c['url'],{}).get('result')!='ok' and matches(result['content'],c['anchors'])]
    if not matching:return None
    return dict(id=identity(q['facilityId']+'|'+url),facilityId=q['facilityId'],url=matching[0]['url'],
                contractIds=sorted(c['id'] for c in matching),lastSeen=now,
                status='indexed anchors only — no direct reading',snippetSha256=hashlib.sha256(result['content'].encode()).hexdigest())

def merge(candidates,new):
    old=candidates.get(new['id'])
    if old:
        # One URL identity, union query provenance. Distinct awards are not merged by company name.
        new={**old,**new,'firstSeen':old['firstSeen'],
             'queryIds':sorted(set(old['queryIds'])|set(new['queryIds'])),
             'searchedFacilityIds':sorted(set(old['searchedFacilityIds'])|set(new['searchedFacilityIds'])),
             'legacyIds':sorted(set(old.get('legacyIds',[]))|set(new.get('legacyIds',[]))),
             'snippetDigests':sorted(set(old.get('snippetDigests',[old['snippetSha256']]))|set(new.get('snippetDigests',[new['snippetSha256']])))}
    if old and old['snippetSha256']==new['snippetSha256'] and old['kind']=='funding lead' and new['kind']!='funding lead':
        for k in ('kind','awardId','eventHint'):new[k]=old.get(k)
    if old and old['snippetSha256']!=new['snippetSha256']:
        for field in ('aiTriage','aiModel','aiClassifiedAt'):new.pop(field,None)
    candidates[new['id']]=new

def run(facilities,audit,old,now,key,router_key=None,limit=MAX_DAY,transport=post,checkpoint=None,other_leads=(),only_index=False,router_transport=free_models.request,router_reserve=None):
    if not key:return old
    old=migrate(old,audit,now)
    queries=plan(facilities,audit,old,now,limit,only_index)
    if not queries:return old  # quota or freshness hold: retain the last real run
    b=budget(old,now);history=dict(old.get('queryHistory',{}));known=known_sources(audit,other_leads);closed=dispositions()
    candidates={x['id']:x for x in old.get('candidates',[]) if (x['kind']=='funding lead' or x['urlKey'] not in known) and not closed_candidate(x,closed)}
    # Bound query ID history to current catalog. Historical candidates remain reviewable.
    watch_targets=revalidation.catalog(facilities)
    watch=old.get('reviewWatch') or revalidation.empty()
    allowed={q['id'] for q in query_catalog(facilities)+revalidation.index_queries(facilities)}
    history={k:v for k,v in history.items() if k in allowed}
    fallbacks={x['id']:x for x in old.get('indexedFallbacks',[])}
    attempts=[];batch={};halt=None
    router_health=old.get('routerHealth') or free_models.empty()
    router=None;new_labels={}
    def snapshot():
        kept=sorted(candidates.values(),key=lambda x:(x['lastSeen'],x['id']),reverse=True)
        return dict(schemaVersion=1,queryHistory=history,candidates=kept,budget=b,mode='search index only',routerHealth=router_health,**({'routerProbe':old['routerProbe']} if 'routerProbe' in old else {}),
                    indexedFallbacks=sorted(fallbacks.values(),key=lambda x:x['id']),omittedCandidates=max(0,len(candidates)-len(kept)),reviewWatch=watch,lastRun=dict(at=now,attempts=attempts,halt=halt,triageCalls=len(router.attempts) if router else 0))
    for q in queries:
        b['monthAttempts']+=1;b['dayAttempts']+=1
        attempt=dict(queryId=q['id'],result='reserved before API request',results=0)
        attempts.append(attempt)
        history[q['id']]=dict(lastAttempt=now,result=attempt['result'])
        if checkpoint:checkpoint(snapshot())  # quota reservation survives a local failure
        try:
            results=search(key,q,transport)
            attempt.update(result='ok',results=len(results),accepted=0)
            if q['kind']=='revalidation':
                attempt['reviewMatches']=sum(revalidation.index_observation(watch,watch_targets[q['watchId']],r,now) for r in results)
                target=revalidation.observations(watch,q['watchId'])
                target['lastConsidered']=now
            for result in results:
                if q['kind']=='revalidation':continue
                fallback=indexed_fallback(result,q,audit,now)
                if fallback:fallbacks[fallback['id']]=fallback
                if q['kind']=='index fallback':continue
                item=candidate(result,q,facilities,known,now)
                if item:
                    x,body=item
                    if not closed_candidate(x,closed):
                        if x.get('eventHeadline'):
                            legacy=[v for v in candidates.values() if v['id']!=x['id'] and v['kind']=='funding lead' and not v.get('awardId') and v['urlKey']==x['urlKey'] and quality.event_headline(v['title'],v['url'])==x['eventHeadline']]
                            if len(legacy)==1:
                                v=legacy[0];candidates.pop(v['id']);v={**v,'id':x['id'],'eventHeadline':x['eventHeadline'],'legacyIds':sorted(set(v.get('legacyIds',[]))|{v['id']})};merge(candidates,v)
                        merge(candidates,x)
                        attempt['accepted']+=1
                        if not candidates[x['id']].get('aiTriage'):batch[x['id']]=(x,body)
        except ProviderFailure as e:
            attempt['result']=e.status
            # Never keep retrying invalid keys, rate/credit limits or unexpected API errors.
            halt=e.status
        history[q['id']]=dict(lastAttempt=now,result=attempt['result'])
        if checkpoint:checkpoint(snapshot())
        if halt:break
    if router_key and batch:
        router=free_models.Router(router_key,router_health,transport=router_transport,reserve=router_reserve,
                                  checkpoint=(lambda:checkpoint(snapshot())) if checkpoint else None)
        values=sorted(batch.values(),key=lambda z:quality.priority(*z))[:32]
        for i in range(0,len(values),free_models.BATCH_SIZE):
            labels=router.classify(values[i:i+free_models.BATCH_SIZE])
            new_labels.update(labels)
            for ident,label in labels.items():
                candidates[ident].update(aiTriage=label,aiModel=router.successful_models[ident],aiClassifiedAt=now_stamp())
            if checkpoint:checkpoint(snapshot())
            if router.stop or not router.remaining or router.clock()>=router.deadline:break
    watch['lastRun']={'at':now,'attempts':[x for x in attempts if x['queryId'].startswith('review:')]} if any(x['queryId'].startswith('review:') for x in attempts) else watch.get('lastRun')
    state=migrate(snapshot(),audit,now)
    state['lastRun']['triageCandidates']=len(batch)
    state['lastRun']['triageClassified']=len(new_labels)
    state['lastRun']['triageStatus']='not configured' if not router_key else 'no candidates' if not batch else 'classified' if len(new_labels)==len(batch) else 'partial classification' if new_labels else router.status
    state['lastRun']['triageDiagnostics']=[x['result'] for x in router.attempts] if router else []
    state['lastRun']['triageBatchSizes']=[x['requested'] for x in router.attempts] if router else []
    if 'routerProbe' in old:state['routerProbe']=old['routerProbe']
    verify(state,facilities)
    if checkpoint:checkpoint(state)
    return state

def verify(state,facilities):
    assert state['schemaVersion']==1
    if 'routerHealth' in state:free_models.verify_health(state['routerHealth'])
    if 'reviewWatch' in state:revalidation.verify(state['reviewWatch'],revalidation.catalog(facilities),'index')
    b=state['budget'];assert 0<=b['dayAttempts']<=MAX_DAY and 0<=b['monthAttempts']<=MAX_MONTH
    ids={f['id'] for f in facilities};groups={g['id'] for g in registry()['groups']}
    candidates=state['candidates']
    assert len({x['id'] for x in candidates})==len(candidates)
    for x in candidates:
        assert canonical(x['url'])==x['urlKey']
        assert x['id']==(observation_id(x) if 'sourceId' in x else identity(x['urlKey']))
        assert x.get('sourceId',identity(x['urlKey']))==identity(x['urlKey'])
        assert all(re.fullmatch('[a-f0-9]{24}',i) for i in x.get('legacyIds',[]))
        assert x['status']=='unverified search candidate' and x['reviewRequired'] is True
        assert x['source']=='Tavily search index' and x['kind'] in ('funding lead','facility or project lead')
        assert len(x['title'])<=140 and re.fullmatch('[a-f0-9]{64}',x['snippetSha256'])
        if 'eventHeadline' in x:assert x['kind']=='funding lead' and not x.get('awardId') and x['eventHeadline']==quality.event_headline(x['title'],x['url'])
        if 'snippetDigests' in x:assert x['snippetSha256'] in x['snippetDigests'] and all(re.fullmatch('[a-f0-9]{64}',d) for d in x['snippetDigests'])
        assert set(x['searchedFacilityIds'])<=ids and len(set(x['queryIds']))==len(x['queryIds'])
        assert all(m['facilityId'] in ids and (m['groupId'] is None or m['groupId'] in groups) for m in x['possibleDuplicates'])
        assert not x.get('aiTriage') or x['aiTriage'] in LABELS
        if 'aiModel' in x:assert free_models.FREE_ID.fullmatch(x['aiModel']) and x.get('aiTriage') and x.get('aiClassifiedAt')
        assert not x.get('eventHint') or x['eventHint'] in {e['eventId'] for e in events.reviewed_events()}
        assert datetime.fromisoformat(x['firstSeen'])<=datetime.fromisoformat(x['lastSeen'])
    fallbacks=state.get('indexedFallbacks',[])
    assert len({x['id'] for x in fallbacks})==len(fallbacks)
    contracts={c['id']:c for c in contract_registry()}
    for x in fallbacks:
        assert x['facilityId'] in ids and x['status']=='indexed anchors only — no direct reading'
        assert x['id']==identity(x['facilityId']+'|'+canonical(x['url']))
        assert x['contractIds'] and (x.get('availability')=='contract retired' or all(i in contracts and contracts[i]['facilityId']==x['facilityId'] and canonical(contracts[i]['url'])==canonical(x['url']) for i in x['contractIds']))
        assert re.fullmatch('[a-f0-9]{64}',x['snippetSha256'])
        datetime.fromisoformat(x['lastSeen'])
    last=state['lastRun']
    if last:
        assert len(last['attempts'])<=MAX_DAY and len({a['queryId'] for a in last['attempts']})==len(last['attempts'])
        assert all(0<=a['results']<=5 for a in last['attempts']) and 0<=last['triageCalls']<=free_models.MAX_CALLS
        if 'triageBatchSizes' in last:
            assert len(last['triageBatchSizes'])==last['triageCalls']==len(last['triageDiagnostics'])
            assert all(1<=n<=free_models.BATCH_SIZE for n in last['triageBatchSizes'])
            assert 0<=last['triageClassified']<=last['triageCandidates']
    return True

def main():
    p=argparse.ArgumentParser();p.add_argument('--live',action='store_true');p.add_argument('--verify',action='store_true')
    p.add_argument('--shared-budget',action='store_true');p.add_argument('--reconcile',action='store_true');p.add_argument('--index-smoke',action='store_true');p.add_argument('--mixed-smoke',action='store_true');p.add_argument('--max-queries',type=int,default=MAX_DAY);p.add_argument('--state',type=Path,default=STATE)
    args=p.parse_args();
    if (args.index_smoke or args.mixed_smoke) and (args.state.resolve()==STATE.resolve() or args.max_queries>3):p.error('index smoke requires separate state and <=3 queries')
    facilities=read('data/facilities.json');audit=read('data/audit.json');old=read(args.state) if args.state.exists() else empty()
    now=now_stamp();old=migrate(old,audit,now);verify(old,facilities)
    if args.reconcile:
        known=known_sources(audit,read(ROOT/'state.json').get('leads',[])); closed=dispositions()
        old['candidates']=[x for x in old['candidates'] if not closed_candidate(x,closed) and (x['kind']=='funding lead' or x['urlKey'] not in known)]
        verify(old,facilities);write(args.state,old);return
    if args.verify:print('AI discovery state verified');return
    if not args.live:
        print(json.dumps(plan(facilities,audit,old,now,args.max_queries),indent=2));return
    smoke='mixed' if args.mixed_smoke else args.index_smoke
    key=os.environ.get('TAVILY_API_KEY')
    if not key:
        print('Tavily not configured; no external request or state change.');return
    other_leads=read(ROOT/'state.json').get('leads',[])
    limit=args.max_queries
    if os.environ.get('GITHUB_ACTIONS')=='true' and not args.shared_budget:p.error('CI live search requires shared quota')
    if args.shared_budget:
        from automation.quota import reserve
        limit=reserve(now,len(plan(facilities,audit,old,now,args.max_queries,smoke)))
        print('Shared API reservations:',limit)
    from automation.quota import reserve_model
    out=run(facilities,audit,old,now,key,os.environ.get('OPENROUTER_API_KEY'),limit,checkpoint=lambda s:write(args.state,s),other_leads=other_leads,only_index=smoke,router_reserve=reserve_model if args.shared_budget else None)
    print(json.dumps(dict(mode=out['mode'],budget=out['budget'],count=len(out['candidates']),lastRun=out['lastRun']),ensure_ascii=False))

if __name__=='__main__':main()
