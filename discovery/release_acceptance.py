"""Actual live index + zero-price model acceptance using a separate candidate state."""
import json,os
from pathlib import Path
from discovery import ai_search as a,free_models
from automation.quota import reserve,reserve_model
def main():
    key=os.getenv('TAVILY_API_KEY');router=os.getenv('OPENROUTER_API_KEY')
    if not key or not router:raise SystemExit('Both free API keys must be configured; do not publish')
    facilities=a.read('data/facilities.json');audit=a.read('data/audit.json');old=a.read(a.STATE)
    now=a.now_stamp();state=a.empty()
    state['routerHealth']=old.get('routerHealth') or free_models.empty()
    from discovery.model_probe import bootstrap_health
    state['routerHealth']=bootstrap_health(state['routerHealth'])
    n=reserve(now,3)
    if n<3:raise SystemExit('Shared free search quota unavailable; rerun after UTC reset; do not publish')
    out=a.run(facilities,audit,state,now,key,router,limit=n,checkpoint=lambda x:a.write('v3-live-state.json',x),
              other_leads=a.read('discovery/state.json').get('leads',[]),only_index='mixed',router_reserve=reserve_model)
    a.verify(out,facilities)
    last=out.get('lastRun') or {}
    sessions=(out.get('routerHealth') or {}).get('lastSession') or {}
    attempts=sessions.get('attempts',[])
    report={'at':now,'searches':last.get('attempts',[]),'classified':last.get('triageClassified',0),
            'mode':last.get('triageStatus'),'modelAttempts':attempts,'candidates':len(out['candidates'])}
    passed=(len(report['searches'])==3 and all(x['result']=='ok' for x in report['searches']) and not last.get('halt') and
            report['classified']>=1 and attempts and all(x.get('zeroCostConfirmed') for x in attempts if x.get('accepted')))
    report['passed']=bool(passed)
    a.write('v3-live-report.json',report);print(json.dumps(report),flush=True)
    if not passed:raise SystemExit('Live acceptance failed; do not publish')
if __name__=='__main__':main()
