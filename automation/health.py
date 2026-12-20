"""Transactional lane execution and independent scheduled-run watchdog."""
import argparse,json,os,subprocess
from datetime import datetime,timezone,timedelta
from pathlib import Path
from scripts.audit_store import atomic_write,REPO
STATE=Path('automation/health-state.json')
LANES={
 'audit':('data/audit.json',),
 'recovery':('data/audit.json',),
 'maintenance':('maintenance/state.json',),
 'discovery':('discovery/state.json',),
 'index':('discovery/ai-state.json',),
 'repair':('maintenance/ai-repair-state.json',),
 'revalidation':('discovery/state.json',),
}
def stamp():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def read():return json.loads(STATE.read_text()) if STATE.exists() else {'schemaVersion':1,'lanes':{},'lastScheduled':None}
def write(s):atomic_write(STATE,(json.dumps(s,indent=2)+'\n').encode())
def start(s,now,event,run):
    s.update(at=now,trigger=event,runId=run)
    return s
def result(s,lane,now,status,detail=None):
    prev=s['lanes'].get(lane,{})
    row={'firstObserved':prev.get('firstObserved') or prev.get('lastAttempt') or now,'lastAttempt':now,'status':status,'lastSuccess':now if status=='ok' else prev.get('lastSuccess'),'consecutiveFailures':prev.get('consecutiveFailures',0)+1 if status in ('failed','degraded') else 0 if status=='ok' else prev.get('consecutiveFailures',0)}
    if detail:row['detail']=detail
    s['lanes'][lane]=row
    return s
def run(lane,cmd):
    files={Path(p):Path(p).read_bytes() if Path(p).exists() else None for p in LANES[lane]}
    s=read();now=stamp();code=1;reason=None
    try:
        if lane=='index' and os.getenv('FAB_AI_SEARCH_ENABLED')=='false':
            status='disabled'
        elif lane=='index' and not os.getenv('TAVILY_API_KEY'):
            status='not configured'
        else:
            code=subprocess.run(cmd,timeout=780 if lane=='audit' else 210 if lane=='repair' else 720 if lane=='index' else 360).returncode
            status='ok' if code==0 else 'failed'
            if code:reason=f'exit {code}'
            if status=='ok' and lane=='index':
                old=json.loads(files[Path(LANES[lane][0])] or b'{}').get('lastRun')
                new=json.loads(Path(LANES[lane][0]).read_text()).get('lastRun')
                if new==old:status='held (quota or freshness)'
                elif not new or new.get('halt'):status='failed';reason=(new or {}).get('halt') or 'no run'
                elif not any(a['result']=='ok' for a in new.get('attempts',[])):status='degraded';reason='no successful indexed searches'
                elif new.get('triageStatus') not in ('classified','no candidates'):status='degraded';reason='Model triage: '+new.get('triageStatus','not recorded')
                else:reason='Model triage: '+new.get('triageStatus','not recorded')
            if status=='ok' and lane=='revalidation':
                old=json.loads(files[Path(LANES[lane][0])] or b'{}').get('reviewWatch',{}).get('lastRun')
                new=json.loads(Path(LANES[lane][0]).read_text()).get('reviewWatch',{}).get('lastRun')
                if new==old or not new or not new.get('checks'):status='held (no due targets)'
                elif not new.get('requests'):status='degraded';reason='all selected sources held; no requests'
            if status=='ok' and lane=='discovery':
                old=json.loads(files[Path(LANES[lane][0])] or b'{}')
                new=json.loads(Path(LANES[lane][0]).read_text())
                if new==old or not new.get('checks'):status='held (no due sources)'
                elif not any(c['result']=='ok' for c in new['checks']):status='degraded';reason='no readable sources in rotation'
    except (OSError,ValueError,subprocess.TimeoutExpired) as e:
        status='failed';reason=type(e).__name__
    if status=='failed' and (lane!='index' or code!=0):
        # A partial but well-formed index run keeps its observed leads. Other lane failures roll back.
        for p,data in files.items():
            if data is None:p.unlink(missing_ok=True)
            else:atomic_write(p,data)
    result(s,lane,now,status,reason);write(s)
    print(f'{lane}: {status}; {reason or ""}',flush=True)
    if status in ('failed','degraded'):print(f'::warning::{lane} {status}; validated previous data retained where needed')
def watchdog():
    now=datetime.now(timezone.utc)
    runs=json.loads(subprocess.check_output(['gh','api',f'repos/{REPO}/actions/workflows/audit.yml/runs?event=schedule&per_page=5']))['workflow_runs']
    if not runs:
        first=datetime.fromisoformat('2026-12-20T22:17:00+00:00')
        if now>first+timedelta(days=2):raise SystemExit('No scheduled production run observed')
        print('First scheduled production run not yet observed');return
    latest=runs[0]
    if now-datetime.fromisoformat(latest['created_at'].replace('Z','+00:00'))>timedelta(days=4):raise SystemExit('Scheduled monitoring heartbeat overdue')
    if latest['status']=='completed' and latest['conclusion']!='success':raise SystemExit('Latest scheduled monitoring workflow failed')
    s=read()
    failed=[name for name,x in s['lanes'].items() if x['status']=='failed' or x.get('consecutiveFailures',0)>=2]
    if s.get('lanes',{}).get('index',{}).get('status')=='not configured':failed.append('index credentials missing')
    for name in ('audit','discovery','index','revalidation'):
        row=s['lanes'].get(name,{})
        if row.get('status')=='disabled':continue
        last=row.get('lastSuccess')
        if last and now-datetime.fromisoformat(last)>timedelta(days=10):failed.append(name+' stale')
        if not last and now-datetime.fromisoformat(row.get('firstObserved') or row.get('lastAttempt') or runs[-1]['created_at'].replace('Z','+00:00'))>timedelta(days=7):failed.append(name+' never succeeded')
    if failed:raise SystemExit('Degraded monitoring lanes: '+', '.join(failed))
    print('Scheduled monitoring heartbeat verified:',latest['html_url'])
def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['begin','run','finish','watchdog']);p.add_argument('lane',nargs='?');p.add_argument('command',nargs=argparse.REMAINDER);a=p.parse_args()
    if a.action=='begin':write(start(read(),stamp(),os.getenv('GITHUB_EVENT_NAME','local'),os.getenv('GITHUB_RUN_ID','local')))
    elif a.action=='run':run(a.lane,a.command)
    elif a.action=='finish':
        s=read()
        if s.get('trigger')=='schedule':s['lastScheduled']=stamp()
        write(s)
    else:watchdog()
if __name__=='__main__':main()
