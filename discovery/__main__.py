import argparse,json
from pathlib import Path
from collections import Counter
from maintenance.discovery import Crawler,origin
from maintenance.state import stamp,blocked_hosts
from .engine import STATE,POLICY,build
from .verify import verify
from .revalidation import inherited_holds,shared_reports

def main():
    p=argparse.ArgumentParser();p.add_argument('--offline',action='store_true');args=p.parse_args()
    audit=json.loads(Path('data/audit.json').read_text());facilities=json.loads(Path('data/facilities.json').read_text())
    old=json.loads(STATE.read_text()) if STATE.exists() else {}
    maint=json.loads(Path('maintenance/state.json').read_text());now=stamp()
    hold=blocked_hosts(audit,now,maint)
    hold.update(blocked_hosts(audit,now,{'discoveryHolds':inherited_holds(old)}))
    # A same-day follow-up shares per-origin budgets with the previous discovery and maintenance passes.
    prior=Counter(origin(x['url']) for state in (maint,*shared_reports(old)) if state.get('at','')[:10]==now[:10] for x in state.get('requests',[]))
    crawler=None if args.offline else Crawler(POLICY,hold,prior_counts=prior)
    state=build(facilities,audit,old,now,crawler)
    # Offline registry reconciliation cannot erase same-day request accounting.
    if args.offline and old.get('at') and old.get('checks') is not None:
        state.update(at=old['at'],mode='registry reconciliation',checks=old['checks'],requests=old['requests'])
        for key in ('checked','readable','checkedBySector','requests'):
            state['summary'][key]=old['summary'][key]
    verify(state,audit,facilities);tmp=STATE.with_suffix('.tmp');tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n');tmp.replace(STATE)
if __name__=='__main__':main()
