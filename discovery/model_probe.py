"""Mandatory live release acceptance: actual free API classifications, no Tavily credits."""
import argparse,json,os
from pathlib import Path
from discovery import free_models as f
from automation.quota import reserve_model

FIXTURES=[
    ({'id':'facility'},'The existing Australian semiconductor fabrication facility offers electron beam lithography and wafer processing.'),
    ({'id':'funding'},'An Australian photonics manufacturer was awarded a government grant for semiconductor fabrication.'),
    ({'id':'project'},'The company announced plans to construct a future Australian semiconductor fab, not yet built or operating.'),
    ({'id':'irrelevant'},'The restaurant is offering a discounted lunch menu this weekend.'),
]
EXPECTED=dict(facility='facility evidence candidate',funding='funding lead',project='project or announcement',irrelevant='irrelevant or uncertain')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--production',action='store_true')
    parser.add_argument('--output',type=Path,default=Path('router-smoke.json'))
    args=parser.parse_args()
    if not os.getenv('OPENROUTER_API_KEY'):raise SystemExit('OPENROUTER_API_KEY missing; live test not passed')
    from discovery.ai_search import read,write,STATE
    state=read(STATE)
    # Candidate tests never modify production candidate status or ledger.
    health=state.get('routerHealth') or f.empty()
    router=f.Router(os.environ['OPENROUTER_API_KEY'],health,reserve=reserve_model,limit=f.MAX_CALLS)
    labels=router.classify(FIXTURES,max_tries=6,expected=EXPECTED)
    actual=[({'id':x['id']},x['title']) for x in state['candidates'] if x.get('title') and x.get('kind')=='funding lead'][:2]
    actual_labels=router.classify(actual,max_tries=3) if labels==EXPECTED else {}
    passed=labels==EXPECTED and len(actual)==2 and len(actual_labels)==2 and not router.stop and all(x['zeroCostConfirmed'] for x in router.attempts if x['accepted'])
    report={'at':f.stamp(),'passed':passed,'fixtureLabels':labels,'realCandidateLabels':actual_labels,'modelHealth':health}
    f.verify_health(health)
    write(args.output,report)
    print(json.dumps({'passed':passed,'fixtureLabels':labels,'realCandidateLabels':actual_labels,'catalog':health['lastCatalog'],'attempts':router.attempts,'status':router.status},ensure_ascii=False),flush=True)
    if not passed:raise SystemExit('Live free model classification did not pass; do not publish')
    if args.production:
        state['routerHealth']=health
        state['routerProbe']={k:v for k,v in report.items() if k!='modelHealth'}
        write(STATE,state)
if __name__=='__main__':main()
