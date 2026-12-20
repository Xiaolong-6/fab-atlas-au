"""Discovery candidates only: no mutation of the curated census or evidence contracts."""
import hashlib,json,re
from collections import Counter,defaultdict
from datetime import datetime,timedelta
from pathlib import Path
from scripts.versioning import snapshot_fields
from urllib.parse import urlsplit,unquote
from html.parser import HTMLParser
from maintenance.discovery import Crawler,origin,safe_link,discover_links
from maintenance.state import canonical
from monitoring.engine import normalise
from monitoring.reader import Text
from census import registry as census_registry
from . import funding
ROOT=Path(__file__).resolve().parent
STATE=ROOT/'state.json'
POLICY=json.loads((ROOT/'policy.json').read_text())
SECTORS=('government','university','commercial','network')
FAB=re.compile(r'\b(?:clean\s*room|micro\s*fabrication|nano\s*fabrication|nanomanufactur\w*|foundry|fabs?|wafer\s*(?:fabrication|manufactur\w*|processing)|semiconductor\s*(?:fabrication|manufactur\w*|production)|chip\s*(?:fabrication|manufactur\w*|production)|microfluidic\s*(?:chip|device|fabrication)|(?:solar|photovoltaic|perovskite)\s*(?:cell|module|device)\s*(?:fabrication|manufactur\w*|production)|quantum\s*(?:chip|device)\s*(?:fabrication|manufactur\w*))\b',re.I)
# Headlines use a broader discovery cue so named micro/nano research facilities
# and semiconductor infrastructure are not silently missed; body evidence remains strict.
BIO_FOUNDRY=re.compile(r'\b(?:rna|mrna|dna|protein|genomic\w*|cell\s*therapy|biologics)\b',re.I)
DEVICE_FAB=re.compile(FAB.pattern.replace('|foundry',''),re.I)
CUE=re.compile(r'\b(?:micro\s*nano(?:technology)?(?:\s*research)?|nano\s*technology|semiconductor|microelectronics|photonics|photonic\s*chips?|microcombs?|optoelectronics|quantum\s*(?:technology|devices?)|national\s*fabrication)\b',re.I)
SITE=re.compile(r'\b(?:facility|facilities|lab(?:s|oratory|oratories)?|plant|line|pilot|centre|center|campus|site|factory|foundry|clean\s*room|fab)\b',re.I)
CHANGE=re.compile(r'\b(?:new|open\w*|commission\w*|launch\w*|fund\w*|establish\w*|upgrade\w*|expand\w*|invest\w*|construct\w*|build\w*|grant\w*)\b',re.I)
AU=re.compile(r'\b(?:australia\w*|nsw|queensland|victoria|tasmania|adelaide|brisbane|sydney|melbourne|perth|darwin|canberra|hobart|wollongong|newcastle|wagga wagga|flinders|geelong|clayton|toowoomba|tonsley|mawson lakes)\b',re.I)
STOP=set('a an the for and of in at to Australian Australia University facility facilities lab laboratory centre center micro nano fabrication manufacturing semiconductor foundry technology news site research quantum device devices advanced cleanroom new'.lower().split())

def load_registry():
    data=json.loads((ROOT/'registry.json').read_text())
    assert data['schemaVersion']==1
    rows=data['sources'];assert len({r['id'] for r in rows})==len(rows) and len({canonical(r['url']) for r in rows})==len(rows)
    for r in rows:
        assert r['sector'] in SECTORS and r['kind'] in ('directory','news','grant','watch','funding') and r['region'] in ('National','ACT','NSW','NT','QLD','SA','TAS','VIC','WA')
        assert safe_link(r['url'],r['url'],{origin(r['url'])})==r['url'] and r['priority'] in (1,2) and 7<=r['intervalDays']<=90
        assert r['organisation'] and r['registered'] and r['provenance']
        if r['kind']=='funding':
            assert r.get('fundingType') in ('equity','grant','debt','market','procurement','mixed')
            assert r.get('coverageMode') in ('listing','portal','announcement')
            assert isinstance(r.get('pagination',False),bool) and isinstance(r.get('contextOnly',False),bool)
            assert all(re.fullmatch(r'/[a-zA-Z0-9/_-]+/',p) for p in r.get('detailPrefixes',[]))
            assert not r.get('pagination') or r['coverageMode']=='listing'
    return rows

def stamp_key(*parts):return hashlib.sha256('\x1f'.join(parts).encode()).hexdigest()[:24]
def words(s):return {w for w in normalise(unquote(s)).split() if len(w)>=4 and w not in STOP}
def clip(s,n=180):return ' '.join(s.split())[:n]
def signals(s):
    s=normalise(funding.physical_text(s))
    out=[k for k,p in [('fabrication',FAB),('facility',SITE),('change',CHANGE),('australian context',AU)] if p.search(s)]
    if 'fabrication' in out and BIO_FOUNDRY.search(s) and not DEVICE_FAB.search(s):out.remove('fabrication')
    return out
def score(s,kind):
    t=signals(s)
    if 'fabrication' not in t and not (CUE.search(normalise(s)) and 'facility' in t):return 0
    if 'facility' not in t and kind!='directory':return 0
    if kind=='news' and 'change' not in t:return 0
    return (2 if 'fabrication' in t else 1)+('facility' in t)+('change' in t)+('australian context' in t)

class Blocks(HTMLParser):
    """Short text fragments only, e.g. grant-table rows with no unique detail link."""
    def __init__(self):super().__init__();self.stack=[];self.blocks=[];self.ignore=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style','nav','footer','header'):self.ignore+=1
        if not self.ignore and tag in ('tr','p','li','h2','h3','h4','article'):self.stack.append((tag,[]))
    def handle_data(self,data):
        if self.ignore:return
        for tag,parts in self.stack:
            if len(parts)<80:parts.append(data)
    def handle_endtag(self,tag):
        if tag in ('script','style','nav','footer','header'):self.ignore=max(0,self.ignore-1);return
        for i in range(len(self.stack)-1,-1,-1):
            t,parts=self.stack[i]
            if t==tag:
                self.stack.pop(i)
                s=' '.join(parts).strip()
                if 25<=len(s)<=1500 and len(self.blocks)<5000:self.blocks.append(s)
                break

def due_sources(sources,history,now):
    nowd=datetime.fromisoformat(now); pools=defaultdict(list)
    for r in sources:
        prev=history.get(r['id'],{}).get('lastAttempt')
        if prev and datetime.fromisoformat(prev)>nowd-timedelta(days=r['intervalDays']):continue
        pools[r['sector']].append((prev or '',r['priority'],r['id'],r))
    for pool in pools.values():pool.sort(key=lambda t:t[:3])
    # Oldest within every sector, round-robin across sectors, never one sector monopolising the run.
    while any(pools.values()):
        for sector in SECTORS:
            if pools[sector]:yield pools[sector].pop(0)[-1]

def duplicate_hints(hint,url,facilities,group_ids):
    w=words(hint+' '+urlsplit(url).path)
    found=[]
    for f in facilities:
        v=words(f['name'])
        common=v&w
        if v and len(common)>=2 and len(common)/len(v)>=.66:
            found.append((len(common),f['id'],group_ids.get(f['id'])))
    return [{'facilityId':i,'groupId':g,'overlapTokens':n} for n,i,g in sorted(found,key=lambda x:(-x[0],x[1]))[:4]]

def build(facilities,audit,old,now,crawler=None,sources=None):
    sources=load_registry() if sources is None else sources
    reg={s['id']:s for s in sources}
    known={canonical(u) for u in set(audit['sources'])|set(audit.get('supplementarySources',{}))}
    group_ids={i:d['groupId'] for i,d in census_registry()['decisions'].items()}
    decisions={r['leadId']:r for r in json.loads((ROOT/'dispositions.json').read_text())}
    history={k:v for k,v in old.get('sourceHistory',{}).items() if k in reg}
    leads={r['id']:r for r in old.get('leads',[]) if r['sourceId'] in reg and (r['method'] in ('listing fragment','watch page','funding listing','funding detail') or canonical(r['url']) not in known)}
    checks=[]
    # Stable bounded history of detail reads includes irrelevant portfolio entries.
    # This prevents opaque company-name links monopolising a portfolio forever.
    detail_history={k:v for k,v in old.get('fundingDetailHistory',{}).items() if v['sourceId'] in reg}
    found_ids=set()
    def keep(seed,url,hint,method,status,sig,digest=None):
        norm=normalise(hint)
        ident=stamp_key(method,canonical(url),digest if method=='watch page' else norm if method=='listing fragment' else '')
        prev=leads.get(ident,{})
        lead=dict(id=ident,sourceId=seed['id'],url=url,method=method,headline=clip(hint),firstSeen=prev.get('firstSeen',now),lastSeen=now,
                  status=status,signals=sig,possibleDuplicates=duplicate_hints(hint,url,facilities,group_ids),reviewRequired=True)
        if digest:lead['digest']=digest
        leads[ident]=lead;found_ids.add(ident)
    def keep_funding(seed,url,hint,method,status,sig,digest=None):
        hint=clip(hint)
        identity=funding.lead_identity(url,hint,method,seed['url'],2)
        legacy=stamp_key('funding',funding.lead_identity(url,hint,method,seed['url']))
        if legacy in leads and normalise(leads[legacy]['headline'])==normalise(hint):identity=leads[legacy]['fundingIdentity']
        ident=stamp_key('funding',identity)
        prev=leads.get(ident,{})
        ref=dict(sourceId=seed['id'],url=url,method=method,headline=hint,lastSeen=now)
        if digest:ref['digest']=digest
        refs={(x['sourceId'],x['url'],x['method']):x for x in prev.get('sourceRefs',[])}
        refs[(seed['id'],url,method)]=ref
        refs=list(refs.values())
        hints=duplicate_hints(hint,url,facilities,group_ids)+funding.aliases(hint,url,facilities,group_ids)
        unique={x['facilityId']:x for x in prev.get('possibleDuplicates',[])+hints}
        lead=dict(id=ident,sourceId=seed['id'],url=url,method=method,headline=hint,firstSeen=prev.get('firstSeen',now),lastSeen=now,
                  status=status,signals=sig,possibleDuplicates=list(unique.values())[:10],reviewRequired=True,
                  fundingIdentity=identity,identityVersion=1 if ident==legacy else 2,sourceRefs=refs)
        if digest:lead['digest']=digest
        leads[ident]=lead;found_ids.add(ident)

    def scan_funding(seed,r,u,previous):
        # Scan the primary page and at most one explicitly linked numeric listing page.
        # Site-specific public portals can be JS-only; report unreadable content without pretending completeness.
        pages=[(u,r)];seen_pages=dict(previous.get('pageHistory',{}))
        frontier=set(previous.get('pageFrontier',[]))
        frontier.update(funding.pagination_links(seed,r.body))
        frontier={x for x in frontier if funding.page_url(u,x,seed.get('pagination'))==x}
        attempted_pages=0
        if frontier and not crawler.exhausted:
            choice=min(frontier,key=lambda x:(seen_pages.get(x,''),funding.page_number(x)))
            last=seen_pages.get(choice)
            if not last or datetime.fromisoformat(last)<=datetime.fromisoformat(now)-timedelta(days=seed['intervalDays']):
                reply=crawler.get(choice)
                if reply.status!='request budget':
                    attempted_pages=1;seen_pages[choice]=now
                    if reply.status=='ok' and reply.kind in ('text/html','application/xhtml+xml'):
                        pages.append((choice,reply));frontier.update(funding.pagination_links(seed,reply.body))
        hints={};fragments=[]
        for page,reply in pages:
            parser=Blocks();parser.feed(reply.body)
            raw=sorted(set(parser.blocks),key=lambda b:(-len(b),b))
            chosen=[]
            for block in raw:
                n=normalise(block)
                if any(n in full for full in chosen):continue
                if funding.relevant(block) and (funding.indicative(block) or seed['coverageMode']=='listing'):
                    chosen.append(n)
                    sig=signals(block);hint=clip(block)
                    # Preserve award ID even where an HTML row exceeds display width.
                    aid=funding.award_id(block)
                    if aid and aid not in hint:hint=clip(aid+' '+hint)
                    ident=stamp_key('funding',funding.lead_identity(page,hint,'funding listing',seed['url']))
                    oldlead=leads.get(ident,{})
                    current_ref=next((x for x in oldlead.get('sourceRefs',[]) if x['sourceId']==seed['id'] and x['url']==page and x['method']=='funding listing'),None)
                    if not current_ref or datetime.fromisoformat(current_ref['lastSeen'])<=datetime.fromisoformat(now)-timedelta(days=POLICY['candidateRetryDays']):
                        fragments.append((-(2*('fabrication' in sig)+('facility' in sig)),oldlead.get('lastSeen',''),page,hint,sig,hashlib.sha256(block.encode()).hexdigest()))
            for url,label in discover_links(page,reply.body,{origin(u)}):
                if canonical(url)==canonical(u):continue
                title=clip(label or unquote(urlsplit(url).path).replace('-',' '))
                value=title+' '+unquote(urlsplit(url).path).replace('-',' ')
                rank=(4 if funding.relevant(value) else 0)+(2 if funding.indicative(value) else 0)
                if funding.is_detail(seed,url):rank=max(1,rank)
                if not funding.relevant(value) and not funding.is_detail(seed,url):continue
                # PDFs cannot be parsed here, but a relevant title remains a manual lead.
                hints[url]=max(hints.get(url,(0,'')),(rank,title))
        count=0;attempted=0
        # The sort is oldest-first within rank, with never-read candidates first.
        eligible=[]
        for url,(rank,title) in hints.items():
            prior=detail_history.get(canonical(url),{}).get('lastAttempt')
            if prior and datetime.fromisoformat(prior)>datetime.fromisoformat(now)-timedelta(days=POLICY['candidateRetryDays']):continue
            eligible.append((prior or '',-rank,url,title))
        for _,rank,url,title in sorted(eligible):
            if attempted>=POLICY['maxCandidatesPerSeed'] or crawler.exhausted:break
            reply=crawler.get(url) if not urlsplit(url).path.lower().endswith(('.pdf','.docx')) else None
            if reply and reply.status=='request budget':break
            attempted+=1;detail_history[canonical(url)]={'sourceId':seed['id'],'lastAttempt':now,'result':reply.status if reply else 'document review required'}
            hint=title;sig=signals(title);digest=None
            if reply and reply.status=='ok' and reply.kind in ('text/html','application/xhtml+xml'):
                parser=Text();parser.feed(reply.body);body=' '.join(parser.parts)
                if not funding.relevant(body):continue
                sig=signals(body);digest=hashlib.sha256(body.encode()).hexdigest()
                aid=funding.award_id(body)
                if aid and aid not in hint:hint=clip(aid+' '+hint)
                status='funding evidence lead — fabrication site and use of proceeds unverified'
            else:
                if not funding.relevant(title+' '+unquote(urlsplit(url).path)):continue
                status='funding headline/document lead — detail not verified'
            keep_funding(seed,url,hint,'funding detail',status,sig,digest);count+=1
        # Bound listing fragments; never refresh the same two before newer fragments.
        used=set()
        for _,_,page,hint,sig,digest in sorted(fragments,key=lambda x:(x[1],x[0],x[2],x[3])):
            ident=funding.lead_identity(page,hint,'funding listing',seed['url'])
            if ident in used:continue
            used.add(ident)
            keep_funding(seed,page,hint,'funding listing','funding listing lead — independent site evidence required',sig,digest);count+=1
            if len(used)>=POLICY['maxFundingFragments']:break
        return count,attempted,attempted_pages,seen_pages,sorted(frontier,key=funding.page_number)

    if crawler:
        for seed in due_sources(sources,history,now):
            if crawler.exhausted or len(checks)>=POLICY['maxSeeds']:break
            u=seed['url'];host=origin(u);prev=history.get(seed['id'],{});page_digest=prev.get('digest')
            r=crawler.get(u);count=0;attempted=0;page_attempts=0;page_history=prev.get('pageHistory',{});page_frontier=prev.get('pageFrontier',[])
            if r.status=='request budget':continue
            if r.status=='ok' and r.kind in ('text/html','application/xhtml+xml') and seed['kind']=='funding':
                count,attempted,page_attempts,page_history,page_frontier=scan_funding(seed,r,u,prev)
                if seed['coverageMode']=='portal':
                    # An accessible shell is not evidence that the underlying dataset was read.
                    parser=Text();parser.feed(r.body)
                    digest=hashlib.sha256(normalise(' '.join(parser.parts)).encode()).hexdigest()
                    if digest!=page_digest:
                        keep(seed,u,seed['organisation']+' — portal requires dataset review','watch page','watch source — public dataset not automatically verified',[],digest);count+=1
                        page_digest=digest
            elif r.status=='ok' and r.kind in ('text/html','application/xhtml+xml'):
                # Watch sources track meaningful body changes; they never assert a facility.
                body_text=Text();body_text.feed(r.body)
                if seed['kind']=='watch':
                    digest=hashlib.sha256(normalise(' '.join(body_text.parts)).encode()).hexdigest()
                    if digest!=page_digest and normalise(' '.join(body_text.parts)):
                        keep(seed,u,seed['organisation']+' — '+('page changed' if page_digest else 'initial review'),'watch page','watch source — human review required',[],digest);count+=1
                        page_digest=digest
                seen=set();hints=[]
                for url,label in discover_links(u,r.body,{host}):
                    if canonical(url) in known or canonical(url)==canonical(u) or canonical(url) in seen:continue
                    seen.add(canonical(url))
                    title=clip(label or unquote(urlsplit(url).path).replace('-',' '))
                    rank=score(title+' '+unquote(urlsplit(url).path).replace('-',' '),seed['kind'])
                    if rank and seed['kind']!='watch':hints.append((-rank,url,title))
                for _,url,title in sorted(hints):
                    if attempted>=POLICY['maxCandidatesPerSeed'] or crawler.exhausted:break
                    ident=stamp_key('detail link',canonical(url),'')
                    prev=leads.get(ident,{})
                    if prev.get('lastSeen') and datetime.fromisoformat(prev['lastSeen'])>datetime.fromisoformat(now)-timedelta(days=POLICY['candidateRetryDays']):continue
                    reply=crawler.get(url) if not urlsplit(url).path.lower().endswith('.pdf') else None
                    if reply and reply.status=='request budget':break
                    attempted+=1
                    sig=signals(title+' '+url)
                    status='headline only — detail not readable'
                    digest=None
                    if reply and reply.status=='ok' and reply.kind in ('text/html','application/xhtml+xml'):
                        text=Text();text.feed(reply.body);body=' '.join(text.parts)
                        sig=signals(body);digest=hashlib.sha256(body.encode()).hexdigest()
                        status='body-supported candidate — site and scope unverified' if {'fabrication','facility','australian context'}<=set(sig) else 'detail lacks required signals — review'
                    elif reply is None:status='PDF lead — page review required'
                    keep(seed,url,title,'detail link',status,sig,digest);count+=1
                # Some grant and facility directories contain evidence without detail links.
                if seed['kind'] in ('grant','directory'):
                    parser=Blocks();parser.feed(r.body)
                    def eligible(b):
                        sig=set(signals(b))
                        return score(b,seed['kind']) and ({'change','facility'}<=sig if seed['kind']=='grant' else {'fabrication','facility','australian context'}<=sig)
                    fragments=sorted({clip(b) for b in parser.blocks if eligible(b)},key=lambda b:(-score(b,seed['kind']),b))
                    for hint in fragments[:2]:
                        keep(seed,u,hint,'listing fragment',seed['kind']+' listing lead — independent site evidence required',signals(hint),hashlib.sha256(r.body.encode()).hexdigest());count+=1
            prev=history.get(seed['id'],{})
            history[seed['id']]={'lastAttempt':now,'lastResult':r.status,'attempts':prev.get('attempts',0)+1,'lastSuccess':now if r.status=='ok' else prev.get('lastSuccess')}
            if page_digest:history[seed['id']]['digest']=page_digest
            if seed['kind']=='funding':
                history[seed['id']]['pageHistory']=page_history
                history[seed['id']]['pageFrontier']=page_frontier
            checks.append({'sourceId':seed['id'],'url':u,'sector':seed['sector'],'region':seed['region'],'result':r.status,'leads':count,'detailAttempts':attempted,'pageAttempts':page_attempts})
    # Explicit human decisions persist independently; no candidate becomes a curated record.
    for i,r in leads.items():
        r['disposition']=decisions.get(i,{}).get('decision','pending')
        r['reviewRequired']=r['disposition']=='pending'
        if i in decisions:r['review']=decisions[i]
        else:r.pop('review',None)
    items=sorted(leads.values(),key=lambda x:(x['reviewRequired'],x['lastSeen'],x['id']),reverse=True)
    overflow=0  # pending and reviewed observations are retained
    holds={h:v for h,v in old.get('holds',{}).items() if datetime.fromisoformat(v['until'])>datetime.fromisoformat(now)}
    if crawler:holds.update(crawler.holds)
    detail_history=dict(sorted(detail_history.items(),key=lambda x:x[1]['lastAttempt'],reverse=True)[:POLICY['maxFundingDetailHistory']])
    summary=dict(fundingSources=sum(r['kind']=='funding' for r in sources),
        fundingSourcesEverReadable=sum(bool(history.get(r['id'],{}).get('lastSuccess')) for r in sources if r['kind']=='funding'),
        fundingSourcesByType=dict(Counter(r['fundingType'] for r in sources if r['kind']=='funding')),
        fundingReadableByType=dict(Counter(r['fundingType'] for r in sources if r['kind']=='funding' and history.get(r['id'],{}).get('lastSuccess'))),
        pendingFundingLeads=sum(r['reviewRequired'] and r['method'].startswith('funding ') for r in items),
        registeredSources=len(sources),registeredBySector=dict(Counter(r['sector'] for r in sources)),registeredByRegion=dict(Counter(r['region'] for r in sources)),
        checked=len(checks),readable=sum(r['result']=='ok' for r in checks),checkedBySector=dict(Counter(r['sector'] for r in checks)),
        sourcesEverChecked=len(history),sourcesEverReadable=sum(bool(r.get('lastSuccess')) for r in history.values()),pendingLeads=sum(r['reviewRequired'] for r in items),
        bodySupported=sum(r['status'].startswith('body-supported') and r['reviewRequired'] for r in items),possibleDuplicates=sum(bool(r['possibleDuplicates']) and r['reviewRequired'] for r in items),
        requests=len(crawler.log) if crawler else 0,newOrRefreshed=len(found_ids),omittedLeadHistory=overflow)
    return dict(**snapshot_fields('discovery'),**({'reviewWatch':old['reviewWatch']} if 'reviewWatch' in old else {}),at=now,mode='live' if crawler else 'offline',monitorAt=audit['monitor']['at'],summary=summary,checks=checks,sourceHistory=history,fundingDetailHistory=detail_history,leads=items,holds=holds,requests=crawler.log if crawler else [])
