"""Verify indexed leads against existing facility-level contracts; proposal only."""
import argparse,json
from collections import Counter
from datetime import datetime,timedelta
from pathlib import Path
from census import counted_ids
from discovery import ai_search as ai
from monitoring import engine
from monitoring.reader import Text,parse
from maintenance.discovery import Crawler,origin,safe_link
from maintenance.state import blocked_hosts
from discovery.revalidation import inherited_holds,shared_reports

STATE=Path('maintenance/ai-repair-state.json')
POLICY=dict(maxRequests=16,maxHostRequests=6,maxSeconds=90)
def empty():return dict(schemaVersion=1,at=None,proposals=[],holds={},requests=[])

def build(facilities,audit,index,old,now,crawler=None,limit=8):
    rows={x['id']:x for x in old['proposals']}
    contracts=engine.registry()
    current={x['facilityId']:x for x in audit['monitor']['facilities']}
    known={ai.canonical(u) for u in set(audit['sources'])|set(audit.get('supplementarySources',{}))}
    targets=[]
    for x in index['candidates']:
        u=x['url'];host=origin(u)
        if x['kind']=='funding lead' or not host or safe_link(u,u,{host})!=u or ai.canonical(u) in known:continue
        for fid in set(x['searchedFacilityIds'])&counted_ids():
            ident=ai.identity(fid+'|'+x['urlKey']);prior=rows.get(ident,{})
            if prior.get('nextAttempt','')>now:continue
            eligible=[c for c in contracts if c['facilityId']==fid and c['scope']=='facility']
            if not eligible:continue
            domains={origin(c['url']) for c in eligible}
            scope=current.get(fid,{}).get('failover',{}).get('scope')
            held=bool(crawler and (host in crawler.blocked or crawler.prior_counts[host]>=crawler.policy['maxHostRequests']))
            targets.append((held,scope=='facility',host in domains,prior.get('lastChecked',''),ident,fid,u,x,eligible))
    for _,_,_,_,ident,fid,url,x,eligible in sorted(targets,key=lambda t:t[:5])[:limit] if crawler else []:
        if crawler.exhausted:break
        r=crawler.get(url)
        if r.status=='request budget':continue
        status=r.status;matched=[];digest=None
        if r.status=='ok' and r.kind in ('text/html','application/xhtml+xml'):
            parsed=parse(r.body);status=parsed['result']
            if status=='ok':
                p=Text();p.feed(r.body);body=' '.join(p.parts)
                if ai.match_target(body,{'facilityId':fid,'kind':'facility'},facilities):
                    matched=sorted(c['id'] for c in eligible if engine.matches(body,c['anchors']))
                status='anchor-matched proposal' if matched else 'no facility-level match'
                digest=parsed['digest']
        elif r.status=='ok':status='unsupported format'
        rows[ident]=dict(id=ident,facilityId=fid,url=url,candidateId=x['id'],queryIds=x['queryIds'],firstSeen=rows.get(ident,{}).get('firstSeen',now),lastChecked=now,nextAttempt=(datetime.fromisoformat(now)+timedelta(days=14 if not matched else 7)).isoformat(timespec='seconds'),result=status,matchedContracts=matched,digest=digest,reviewRequired=True)
    holds={k:v for k,v in old.get('holds',{}).items() if v['until']>now}
    if crawler:holds.update(crawler.holds)
    return dict(schemaVersion=1,at=now,proposals=sorted(rows.values(),key=lambda x:x['id']),holds=holds,requests=crawler.log if crawler else [])

def verify(state):
    ids=counted_ids();contracts={c['id']:c for c in engine.registry()}
    assert state['schemaVersion']==1 and len({x['id'] for x in state['proposals']})==len(state['proposals'])
    for x in state['proposals']:
        assert x['facilityId'] in ids and x['reviewRequired'] is True
        assert safe_link(x['url'],x['url'],{origin(x['url'])})==x['url']
        assert x['id']==ai.identity(x['facilityId']+'|'+ai.canonical(x['url']))
        assert all(i in contracts and contracts[i]['scope']=='facility' and contracts[i]['facilityId']==x['facilityId'] for i in x['matchedContracts'])
        assert bool(x['matchedContracts'])==(x['result']=='anchor-matched proposal')
        assert x['queryIds'] and x['nextAttempt']>x['lastChecked']
    return True

def main():
    p=argparse.ArgumentParser();p.add_argument('--live',action='store_true');p.add_argument('--verify',action='store_true');p.add_argument('--limit',type=int,default=8);p.add_argument('--state',type=Path,default=STATE);args=p.parse_args()
    old=ai.read(args.state) if args.state.exists() else empty()
    if args.verify:verify(old);return
    now=ai.now_stamp();audit=ai.read('data/audit.json');maintenance=ai.read('maintenance/state.json');direct=ai.read('discovery/state.json')
    blocked=blocked_hosts(audit,now,maintenance)
    for h,v in {**inherited_holds(direct),**old.get('holds',{})}.items():
        if v['until']>now:blocked[h]=v['reason']
    prior=Counter(origin(x['url']) for s in (maintenance,*shared_reports(direct)) if s.get('at','')[:10]==now[:10] for x in s.get('requests',[]))
    crawler=Crawler(POLICY,blocked,prior_counts=prior) if args.live else None
    state=build(ai.read('data/facilities.json'),audit,ai.read(ai.STATE),old,now,crawler,args.limit)
    verify(state);ai.write(args.state,state)
    print(json.dumps({'requests':state['requests'],'proposals':state['proposals']},ensure_ascii=False))
if __name__=='__main__':main()
