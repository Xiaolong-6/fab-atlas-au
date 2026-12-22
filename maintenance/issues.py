"""Synchronise one bot-owned tracking Issue. Dry-run is default; no PRs or data edits."""
import argparse,json,os,subprocess
from pathlib import Path
from .state import STATE
from .verify import verify

TITLE='Fab Atlas · automated maintenance queue'
MARKER='<!-- fab-atlas-maintenance-bot:v1 -->'
BOT='github-actions[bot]'
DASH='https://xiaolong-6.github.io/fab-atlas-au/maintenance/'

def clean(value):
    # All strings are from vetted records or status enums, never web body/title.
    return str(value).replace('\n',' ').replace('|','/').replace('<','&lt;').replace('>','&gt;').replace('@','＠')

def body(report,discovery=None,ai=None,deadlines=()):
    s=report['summary']
    lines=[MARKER,'## Monitoring and repair queue','This issue is maintained by GitHub Actions. Use comments for discussion; review/approval lives in the repository. No discovered link is automatically counted as facility evidence.',
           '',f"- {s['facilityTasks']} facility tasks ({s['coverageTasks']} evidence gaps; {s['countedCoverageTasks']} counted Fab evidence gaps)",f"- {s['sourceTasks']} unresolved primary endpoints",
           f"- {s['proposals']} anchor-matched proposals (not approved)",f"- {s['pendingReview']} persistent evidence review alerts",
           f"- {discovery['summary']['pendingLeads'] if discovery else s['newFabLeads']} unreviewed discovery leads (not confirmed Fabs) · [Discovery dashboard](https://xiaolong-6.github.io/fab-atlas-au/discovery/)",'',f'[Full maintenance dashboard]({DASH}) · [Monitor](https://xiaolong-6.github.io/fab-atlas-au/monitor/)','',
           '### Facility priorities','| Priority | Record | Evidence status | Last discovery disposition |','|---:|---|---|---|']
    if discovery:
        d=discovery['summary']
        lines.insert(8,f"- {d['sourcesEverReadable']}/{d['registeredSources']} discovery sources ever readable; {d['bodySupported']} body-supported candidates; {d.get('pendingFundingLeads',0)} financing leads pending review")
    if ai and ai.get('lastRun'):
        from discovery.ai_search import canonical
        prior={canonical(x['url']) for x in (discovery or {}).get('leads',[])}
        n=sum(x['urlKey'] not in prior for x in ai['candidates'])
        lines.insert(8,f"- {n} indexed AI candidate URLs outside the direct discovery queue (unverified) · [AI review queue](https://xiaolong-6.github.io/fab-atlas-au/discovery/)")
    if discovery and (discovery.get('reviewWatch') or (ai or {}).get('reviewWatch')):
        from discovery.revalidation import pending_targets
        pending=pending_targets(discovery.get('reviewWatch'),(ai or {}).get('reviewWatch'))
        lines.insert(8,f"- {len(pending)} excluded/unresolved targets with new observations (one review case per target; not new Fabs) · [Revalidation ledger](https://xiaolong-6.github.io/fab-atlas-au/revalidation.json)")
    if discovery and ai:
        from discovery.events import reconcile
        fs=reconcile(discovery,ai)['summary']
        lines.insert(8,f"- {fs['reviewedEvents']} reviewed financing events; {fs['pendingClusters']} unresolved source clusters (not confirmed events); {fs['linkedCandidateSources']} reports linked to existing events")
    if deadlines:
        lines[lines.index('### Facility priorities'):lines.index('### Facility priorities')]=['### Project milestone reviews','Dates trigger evidence review, not automatic status changes.']+[f"- {clean(r['name'])}: review due {r['milestoneReviewDue']}" for r in deadlines]+['']
    for t in sorted(report['tasks'],key=lambda t:(t['priority'],t['facilityId'])):
        lines.append(f"| {t['priority']} | [{clean(t['name'])}]({DASH}#{t['facilityId']}) | {clean(t['effectiveStatus']+' · '+t['reason'])} | {clean(t.get('lastAction') or 'not yet attempted')} |")
    lines+=['','### Primary-source failures']
    for result,n in sorted(s['sourceResultCounts'].items()):lines.append(f'- {clean(result)}: {n}')
    lines+=['','### Anchor-matched proposals requiring explicit review']
    for c in sorted(report['candidates'],key=lambda c:c['id']):
        if c['matchedContracts']:lines.append(f"- `{c['facilityId']}`: {clean(c['url'])} ({clean(c['method'])})")
    lines+=['','See the dashboard for individual endpoints, source dates, original evidence rules and unreviewed discovery leads. This is not a finding of closure or operation.']
    return '\n'.join(lines)+'\n'

def plan(report,issues,discovery=None,ai=None,deadlines=()):
    own=[i for i in issues if 'pull_request' not in i and i.get('user',{}).get('login')==BOT and MARKER in (i.get('body') or '') and i.get('title')==TITLE]
    if len(own)>1:raise RuntimeError('Multiple bot-owned maintenance issues; human review required')
    existing=own[0] if own else None
    s=report['summary'];active=any(s[x] for x in ('facilityTasks','sourceTasks','proposals','pendingReview','newFabLeads'))
    active=active or bool(discovery and discovery["summary"]["pendingLeads"])
    active=active or bool(ai and ai.get('candidates'))
    if discovery and (discovery.get('reviewWatch') or (ai or {}).get('reviewWatch')):
        from discovery.revalidation import pending_targets
        active=active or bool(pending_targets(discovery.get('reviewWatch'),(ai or {}).get('reviewWatch')))
    active=active or bool(deadlines)
    desired=body(report,discovery,ai,deadlines)
    if not existing:return ('create',None,desired) if active else ('noop',None,desired)
    if existing['state']=='closed':
        # Human closing an unchanged issue is honoured. Reopen only upon substantive change.
        return ('reopen',existing['number'],desired) if active and existing['body'].rstrip()!=desired.rstrip() else ('noop',existing['number'],desired)
    if not active:return ('close',existing['number'],desired)
    if existing['body'].rstrip()!=desired.rstrip():return ('update',existing['number'],desired)
    return ('noop',existing['number'],desired)

def gh(path,method='GET',payload=None):
    cmd=['gh','api','--method',method,path]
    if payload is not None:cmd+=['--input','-']
    out=subprocess.run(cmd,input=json.dumps(payload) if payload is not None else None,text=True,capture_output=True,check=True)
    return json.loads(out.stdout)

def sync(report,repo,discovery=None,ai=None,deadlines=()):
    if repo.lower()!='xiaolong-6/fab-atlas-au':raise RuntimeError('Unexpected repository')
    # Creator filter returns all state and no unrelated user issues; pagination is bounded.
    found=[]
    for page in range(1,11):
        batch=gh(f'repos/{repo}/issues?state=all&creator=github-actions%5Bbot%5D&per_page=100&page={page}')
        if not isinstance(batch,list):raise RuntimeError('Unexpected issue response')
        found.extend(batch)
        if len(batch)<100:break
    else:raise RuntimeError('Issue listing budget exceeded; refusing duplicate creation')
    action,number,text=plan(report,found,discovery,ai,deadlines)
    if action=='create':
        result=gh(f'repos/{repo}/issues','POST',{'title':TITLE,'body':text});number=result['number']
    elif action in ('update','reopen','close'):
        payload={'body':text}
        if action in ('reopen','close'):payload['state']='open' if action=='reopen' else 'closed'
        gh(f'repos/{repo}/issues/{number}','PATCH',payload)
    print(f'Issue sync: {action}'+(f' https://github.com/{repo}/issues/{number}' if number else ''))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--apply',action='store_true',help='Only production GitHub Actions job has issues:write')
    args=parser.parse_args()
    state=json.loads(STATE.read_text()); verify(state,json.loads(Path('data/audit.json').read_text()),json.loads(Path('data/facilities.json').read_text()))
    discovery=json.loads(Path('discovery/state.json').read_text())
    ai=json.loads(Path('discovery/ai-state.json').read_text()) if Path('discovery/ai-state.json').exists() else None
    from datetime import date,timedelta
    today=date.fromisoformat(state['at'][:10])
    deadlines=[r for r in json.loads(Path('data/facilities.json').read_text()) if r.get('milestoneReviewDue') and date.fromisoformat(r['milestoneReviewDue'])<=today+timedelta(days=30)]
    if args.apply:
        if os.environ.get('GITHUB_REF')!='refs/heads/main' or os.environ.get('GITHUB_ACTIONS')!='true' or not os.environ.get('GH_TOKEN'):
            raise RuntimeError('Issue writing is only permitted in production Actions')
        sync(state,os.environ['GITHUB_REPOSITORY'],discovery,ai,deadlines)
    else:print(body(state,discovery,ai,deadlines))
if __name__=='__main__':main()
