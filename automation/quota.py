"""One durable UTC reservation ledger for all CI search jobs; no paid fallback."""
import base64,json,os,subprocess
from scripts.audit_store import REPO

DAY=60
MONTH=800
BRANCH='automation-budget'
ENDPOINT=f'repos/{REPO}/contents/automation/quota.json'

def allocate(old,now,run_id,requested,day_cap=DAY,month_cap=MONTH):
    if old['schemaVersion']!=1:raise ValueError('unknown quota schema')
    day=now[:10];month=now[:7]
    if old['day']>day or old['month']>month:raise ValueError('quota clock moved backwards')
    d=old['dayReserved'] if day==old['day'] else 0
    m=old['monthReserved'] if month==old['month'] else 0
    if not 0<=d<=day_cap or not 0<=m<=month_cap:raise ValueError('invalid reservation')
    reservations=dict(old['reservations']) if day==old['day'] else {}
    if run_id in reservations:return old,0
    n=max(0,min(requested,day_cap-d,month_cap-m))
    if not n:return old,0
    reservations[run_id]=n
    return dict(schemaVersion=1,day=day,dayReserved=d+n,month=month,monthReserved=m+n,reservations=reservations),n

def reserve(now,requested,*,endpoint=ENDPOINT,day_cap=DAY,month_cap=MONTH):
    run_id=os.environ['GITHUB_RUN_ID']+'-'+os.environ['GITHUB_RUN_ATTEMPT']
    for _ in range(3):
        get=subprocess.run(['gh','api',endpoint+'?ref='+BRANCH],capture_output=True,check=True,timeout=30)
        blob=json.loads(get.stdout);old=json.loads(base64.b64decode(blob['content']))
        new,n=allocate(old,now,run_id,requested,day_cap,month_cap)
        if not n:return 0
        body=dict(branch=BRANCH,sha=blob['sha'],message='Reserve free API requests '+run_id,
                  content=base64.b64encode((json.dumps(new,indent=2)+'\n').encode()).decode())
        put=subprocess.run(['gh','api','--method','PUT',endpoint,'--input','-'],input=json.dumps(body).encode(),capture_output=True,timeout=30)
        if put.returncode==0:return n
        if b'HTTP 409' not in put.stderr and b'HTTP 422' not in put.stderr:raise RuntimeError('quota reservation failed')
    raise RuntimeError('quota reservation contention; no API call made')

MODEL_DAY=40
MODEL_MONTH=400

def reserve_model(now,requested):
    return reserve(now,requested,endpoint=f'repos/{REPO}/contents/automation/model-quota.json',day_cap=MODEL_DAY,month_cap=MODEL_MONTH)
