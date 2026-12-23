"""Transactional lane execution and independent scheduled-run watchdog."""
import argparse,json,os,subprocess
from datetime import datetime,timezone,timedelta
from pathlib import Path
from scripts.audit_store import atomic_write,REPO
from monitoring.failover import WINDOW_DAYS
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
    if lane in ('audit','recovery'):
        # A heartbeat is recorded even if the run had no eligible requests.
        row['lastReadAt']=prev.get('lastReadAt')
        row['lastRequestAt']=prev.get('lastRequestAt')
    s['lanes'][lane]=row
    return s

def source_activity(previous,current):
    """Measure changed request timestamps, ignoring projections and retained observations."""
    before={**previous.get('supplementarySources',{}),**previous.get('sources',{})}
    after={**current.get('supplementarySources',{}),**current['sources']}
    attempted=[r for u,r in after.items() if not r.get('retired') and r.get('lastAttempt')
               and r['lastAttempt']!=before.get(u,{}).get('lastAttempt')]
    successful=[r for r in attempted if r['result']=='ok' and r.get('read')==r['lastAttempt']]
    latest=current['monitor']
    held=0
    if latest['at']!=previous.get('monitor',{}).get('at'):
        held=len(latest.get('recovery',{}).get('held',[])) + latest.get('heldRequests',0)
    due=latest.get('dueRequests') if latest['at']!=previous.get('monitor',{}).get('at') else None
    return dict(due=due if due is not None else len(attempted)+held,
                attempted=len(attempted),readable=len(successful),held=held,
                matched=sum(bool(r.get('contractMatches')) for r in successful),
                lastRequestAt=max((r['lastAttempt'] for r in attempted),default=None),
                lastReadAt=max((r['read'] for r in successful),default=None))

def source_health(audit,counted):
    """Persist actual read dates for the watchdog, which restores only the ops bundle."""
    primary=list(audit['sources'].values())
    expires={}
    for row in audit['monitor']['facilities']:
        if row['facilityId'] not in counted:continue
        # An alternative may stay fresh longer than the preferred route.
        dates=[datetime.fromisoformat(e['lastRead']) for e in row['evidence']
               if e['scope']=='facility' and e.get('recentMatch') and e.get('lastRead')]
        if dates:
            expires[row['facilityId']]=(max(dates)+timedelta(days=WINDOW_DAYS)).isoformat(timespec='seconds')
    return dict(snapshotAt=audit['monitor']['at'],
                lastPrimaryRequestAt=max((r['lastAttempt'] for r in primary if r.get('lastAttempt')),default=None),
                lastPrimaryReadAt=max((r['read'] for r in primary if r.get('read')),default=None),
                facilityCoverageExpiresAt=expires)

def run(lane,cmd):
    files={Path(p):Path(p).read_bytes() if Path(p).exists() else None for p in LANES[lane]}
    s=read();now=stamp();code=1;reason=None;activity=None
    try:
        if lane=='index' and os.getenv('FAB_AI_SEARCH_ENABLED')=='false':
            status='disabled'
        elif lane=='index' and not os.getenv('TAVILY_API_KEY'):
            status='not configured'
        else:
            code=subprocess.run(cmd,timeout=780 if lane=='audit' else 210 if lane=='repair' else 720 if lane=='index' else 360).returncode
            status='ok' if code==0 else 'failed'
            if code:reason=f'exit {code}'
            if status=='ok' and lane in ('audit','recovery'):
                path=Path(LANES[lane][0])
                activity=source_activity(json.loads(files[path] or b'{}'),json.loads(path.read_text()))
                if not activity['attempted']:
                    status='held (no source requests)'
                    reason='no eligible sources or all selected sources held'
                elif not activity['readable']:
                    status='degraded'
                    reason='no successful source reads'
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
    result(s,lane,now,status,reason)
    if activity is not None:
        row=s['lanes'][lane]
        row['activity']={k:activity[k] for k in ('due','attempted','readable','matched','held')}
        for field in ('lastReadAt','lastRequestAt'):
            if activity[field]:row[field]=activity[field]
        if status=='ok':row['lastSuccess']=activity['lastReadAt']
    write(s)
    print(f'{lane}: {status}; {reason or ""}',flush=True)
    if status in ('failed','degraded'):print(f'::warning::{lane} {status}; validated previous data retained where needed')
def stale_sources(s,now):
    # Older ops snapshots have no sourceHealth. Do not invent a read time from
    # the date of the most recent build or a successful process exit.
    state=s.get('sourceHealth')
    if state is None:return []
    failed=[]
    last=state.get('lastPrimaryReadAt')
    if not last or now-datetime.fromisoformat(last)>timedelta(days=WINDOW_DAYS):
        failed.append('no primary source read within the evidence window')
    expired=sorted(fid for fid,until in state['facilityCoverageExpiresAt'].items()
                   if now>datetime.fromisoformat(until))
    if expired:failed.append('expired facility evidence for '+', '.join(expired))
    return failed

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
    failed.extend(stale_sources(s,now))
    if s.get('lanes',{}).get('index',{}).get('status')=='not configured':failed.append('index credentials missing')
    for name in ('audit','recovery','discovery','index','revalidation'):
        row=s['lanes'].get(name,{})
        if row.get('status')=='disabled':continue
        last=row.get('lastAttempt') if name in ('audit','recovery') and 'sourceHealth' in s else row.get('lastSuccess')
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
        from census import counted_ids
        s['sourceHealth']=source_health(json.loads(Path(LANES['audit'][0]).read_text()),counted_ids())
        if s.get('trigger')=='schedule':s['lastScheduled']=stamp()
        write(s)
    else:watchdog()
if __name__=='__main__':main()
