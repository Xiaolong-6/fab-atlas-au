import argparse,json,os
from pathlib import Path
from .state import STATE,POLICY,build,stamp,blocked_hosts
from .discovery import Crawler
from .verify import verify
from collections import Counter
from .discovery import origin
from discovery.revalidation import inherited_holds,shared_reports

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--offline',action='store_true',help='Only compute review queues; no network or Issue changes')
    args=parser.parse_args()
    audit=json.loads(Path('data/audit.json').read_text()); facilities=json.loads(Path('data/facilities.json').read_text())
    old=json.loads(STATE.read_text()) if STATE.exists() else {}
    now=stamp()
    discovery=Path('discovery/state.json')
    direct=json.loads(discovery.read_text()) if discovery.exists() else {}
    inherited=inherited_holds(direct)
    hold=blocked_hosts(audit,now,old);hold.update(blocked_hosts(audit,now,{'discoveryHolds':inherited}))
    crawler=None if args.offline else Crawler(POLICY,hold,prior_counts=Counter(origin(x['url']) for s in shared_reports(direct) if s.get('at','')[:10]==now[:10] for x in s.get('requests',[])))
    report=build(audit,facilities,old,now,crawler)
    verify(report,audit,facilities)
    tmp=STATE.with_suffix('.tmp');tmp.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');tmp.replace(STATE)
    print('Maintenance:',report['summary'],flush=True)
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:print('\n### Maintenance queue\n\n'+str(report['summary']),file=f)

if __name__=='__main__':main()
