"""One retry only: first candidate's ASX PDF failed because pdftotext was absent.
No retry of source denials, robots holds, or network failures.
"""
from pathlib import Path
from datetime import datetime,timezone
import json,shutil
import check
from monitoring import engine
from monitoring.verify import verify
def load(p):return json.loads(Path(p).read_text())
def save(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def main():
    before=load('audit.json'); facilities=load('facilities.json')
    url='https://announcements.asx.com.au/asxpdf/20260827/pdf/0739cqyqk94kz0.pdf#page=5'
    primary=set(before['sources']); readings={**before['sources'],**before['supplementarySources']}
    assert readings[url]['result']=='FileNotFoundError' and not engine.denied(readings[url])
    assert shutil.which('pdftotext') and shutil.which('tesseract') and shutil.which('pdftoppm')
    now=datetime.now(timezone.utc).isoformat(timespec='seconds')
    r=check.fetch(url)
    assert r['result']!='FileNotFoundError','PDF tooling still missing'
    save('pdf-retry-reading.json',{'url':url,'observedAt':now,'reading':r,'reason':'First candidate lacked local PDF parser'})
    readings[url],event=check.compare(readings[url],r,now)
    readings[url].update(engine.schedule({},r,now))
    events={u:'unchanged' if rec['result']=='ok' else 'unconfirmed' for u,rec in readings.items()};events[url]=event
    monitor=engine.report(facilities,readings,before['monitor'],now,events)
    probe=before['monitor']['releaseProbe'];probe.update(attempted=probe['attempted']+1,localToolRetry={'url':url,'at':now,'result':r['result']})
    monitor['releaseProbe']=probe
    run=dict(at=now,read=sum(readings[u]['result']=='ok' for u in primary),total=len(primary),events={u:events[u] for u in sorted(primary)},results={u:readings[u]['result'] for u in sorted(primary)},support=check.supporting_sources(readings),diffs={},monitorSummary=monitor['summary'],releaseProbe=probe)
    out=dict(sources={u:readings[u] for u in sorted(primary)},supplementarySources={u:readings[u] for u in sorted(set(readings)-primary)},monitor=monitor,runs=[run]+before['runs'][1:52])
    verify(out,facilities);save('audit.json',out)
    # The identical discovery source scan is retained, not run again or assigned a new observedAt.
    discovery=load('discovery/state.json');assert discovery['monitorAt']==before['monitor']['at']
    discovery['monitorAt']=now;save('discovery/state.json',discovery)
if __name__=='__main__':main()
