"""Require checked candidate ancestry, actual API report, and successful cron heartbeat."""
import json,subprocess
from datetime import datetime,timezone,timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from scripts.audit_store import REPO

def gh(*args):return subprocess.check_output(['gh',*args],timeout=45)
def eligible(run,now):
    if run.get('conclusion')!='success' or run.get('status')!='completed':return False
    return now-datetime.fromisoformat(run['updated_at'].replace('Z','+00:00'))<=timedelta(days=7)
def main():
    now=datetime.now(timezone.utc)
    runs=json.loads(gh('api',f'repos/{REPO}/actions/workflows/v3-candidate.yml/runs?branch=v3.0-candidate&per_page=10'))['workflow_runs']
    candidate=next((r for r in runs if eligible(r,now) and subprocess.run(['git','merge-base','--is-ancestor',r['head_sha'],'HEAD'],capture_output=True,timeout=10).returncode==0),None)
    if not candidate:raise SystemExit('No successful actual candidate acceptance in this revision ancestry')
    paths=subprocess.check_output(['git','diff','--name-only',candidate['head_sha'],'HEAD'],text=True,timeout=15).splitlines()
    if set(paths)-{'data/audit-manifest.json','data/ops-manifest.json'}:raise SystemExit('Production code differs from live-tested candidate')
    with TemporaryDirectory() as d:
        gh('run','download',str(candidate['id']),'-n','v3-live-report','-D',d)
        report=json.loads((Path(d)/'v3-live-report.json').read_text())
        if report['passed'] is not True or report['classified']<1 or len(report['searches'])!=3 or not all(a['result']=='ok' for a in report['searches']):raise SystemExit('Actual API acceptance missing')
    cron=json.loads(gh('api',f'repos/{REPO}/actions/workflows/audit.yml/runs?event=schedule&per_page=5'))['workflow_runs']
    if not any(eligible(r,now) for r in cron):raise SystemExit('No successful unattended scheduled production workflow observed')
    print('V3.0 acceptance verified: candidate',candidate['id'],'and real scheduled production run',next(r['id'] for r in cron if eligible(r,now)),flush=True)
if __name__=='__main__':main()
