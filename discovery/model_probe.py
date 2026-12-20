"""Mandatory live release acceptance: actual free API classifications, no Tavily credits."""
import argparse,json,os,subprocess,tempfile
from datetime import datetime,timedelta,timezone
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

def bootstrap_health(health, now=None):
    """Warm a cold release probe from a recent verified ancestor candidate run.

    The artifact is an observation, never a model allow-list or a substitute
    for the fresh catalog and live classifications.
    """
    if health.get('models') or health.get('holdUntil'):return health
    now=now or datetime.now(timezone.utc)
    try:
        runs=json.loads(subprocess.run(['gh','run','list','--workflow','ai-discovery-candidate.yml',
            '--branch','v2.9.1-candidate','--status','success','--limit','5','--json',
            'databaseId,headSha'],check=True,capture_output=True,timeout=20).stdout)
        for run in runs:
            if subprocess.run(['git','merge-base','--is-ancestor',run['headSha'],'HEAD'],
                capture_output=True,timeout=10).returncode:continue
            with tempfile.TemporaryDirectory() as tmp:
                subprocess.run(['gh','run','download',str(run['databaseId']),'-n','router-smoke','-D',tmp],
                    check=True,capture_output=True,timeout=20)
                report=json.loads((Path(tmp)/'router-smoke.json').read_text())
            at=datetime.fromisoformat(report['at'])
            if not timedelta(0)<=now-at<=timedelta(days=1):continue
            if report.get('passed') is not True or report.get('fixtureLabels')!=EXPECTED or len(report.get('realCandidateLabels',{}))!=2:continue
            observed=report['modelHealth']
            f.verify_health(observed)
            if not observed.get('models') or observed.get('holdUntil'):continue
            print('Warm-start model ranking from successful candidate run '+str(run['databaseId']),flush=True)
            return observed
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError):
        print('No usable recent candidate model-health artifact; discover free models cold',flush=True)
    return health

def classify_probe(router,actual):
    # One combined request whenever possible. A partial response retries only
    # unresolved IDs, retaining exact fixture validation and real-title checks.
    all_labels=router.classify(FIXTURES+actual,max_tries=f.MAX_CALLS,expected=EXPECTED)
    return ({k:v for k,v in all_labels.items() if k in EXPECTED},
            {k:v for k,v in all_labels.items() if k not in EXPECTED})

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--production',action='store_true')
    parser.add_argument('--output',type=Path,default=Path('router-smoke.json'))
    args=parser.parse_args()
    if not os.getenv('OPENROUTER_API_KEY'):raise SystemExit('OPENROUTER_API_KEY missing; live test not passed')
    from discovery.ai_search import read,write,STATE
    state=read(STATE)
    # Candidate tests never modify production candidate status or ledger.
    health=bootstrap_health(state.get('routerHealth') or f.empty())
    router=f.Router(os.environ['OPENROUTER_API_KEY'],health,reserve=reserve_model,limit=f.MAX_CALLS)
    actual=[({'id':x['id']},x['title']) for x in state['candidates'] if x.get('title') and x.get('kind')=='funding lead'][:2]
    labels,actual_labels=classify_probe(router,actual)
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
