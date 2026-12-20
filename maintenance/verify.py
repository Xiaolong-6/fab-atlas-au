"""Reconcile the public repair queue to audit data; reject automatic source promotion."""
import json,re
from pathlib import Path
from scripts.versioning import verify_schema
from collections import Counter
from .state import STATE,queues,canonical,origin
from .discovery import safe_link
from monitoring import engine

def verify(state,audit,facilities):
    verify_schema(state, 'maintenance')
    assert state['monitorAt']==audit['monitor']['at']
    tasks,sources=queues(audit,facilities,state,state['at'])
    assert tasks==state['tasks']
    assert len(tasks)==len(state['tasks'])
    assert sources==state['sourceQueue']
    s=state['summary']
    assert s['facilityTasks']==len(tasks) and s['countedTasks']==sum(t['counted'] for t in tasks)
    assert s['coverageTasks']==sum(t['reason']!='incomplete primary sources' for t in tasks)
    assert s['countedCoverageTasks']==sum(t['counted'] and t['reason']!='incomplete primary sources' for t in tasks)
    assert s['sourceTasks']==len(sources) and s['sourceResultCounts']==dict(Counter(r['result'] for r in sources))
    assert s['requests']==len(state['requests']) and s['discoveryTasks']==len(state['discoveryAttempts'])
    assert s['feedChecks']==len(state['feedChecks']) and s['pendingReview']==len(audit['monitor']['reviewQueue'])
    known={canonical(u) for u in set(audit['sources'])|set(audit.get('supplementarySources',{}))}
    reg={c['id']:c for c in engine.registry()}
    ids={f['id'] for f in facilities}
    assert len({c['id'] for c in state['candidates']})==len(state['candidates'])
    for c in state['candidates']:
        assert c['facilityId'] in ids and canonical(c['url']) not in known
        assert origin(c['url']) and origin(c['discoveredFrom'])==origin(c['url'])
        assert safe_link(c['discoveredFrom'],c['url'],{origin(c['url'])})==c['url']
        assert all(reg[i]['facilityId']==c['facilityId'] and origin(reg[i]['url'])==origin(c['url']) for i in c['matchedContracts'])
        assert bool(c['matchedContracts'])==(c['result']=='anchor-matched proposal')
        if c['matchedContracts']:assert re.fullmatch('[a-f0-9]{64}',c['digest'])
    items={c['id']:c for c in state['candidates']}
    pairs={(x['candidateId'],x['derivedFrom']) for x in state['proposedContracts']}
    assert pairs=={(c['id'],i) for c in state['candidates'] for i in c['matchedContracts']}
    assert len(pairs)==len(state['proposedContracts'])
    for p in state['proposedContracts']:
        c=items[p['candidateId']];old=reg[p['derivedFrom']];new=p['contract']
        assert p['approval']=='required' and new['url']==c['url'] and new['facilityId']==old['facilityId']
        assert new['scope']==old['scope'] and new['anchors']==old['anchors'] and new['id'] not in reg
    assert s['candidates']==len(state['candidates']) and s['proposals']==sum(bool(c['matchedContracts']) for c in state['candidates'])
    assert s['newFabLeads']==len(state['feedCandidates'])
    for c in state['feedCandidates']:
        assert origin(c['url']) and origin(c['url'])==origin(c['feed']) and canonical(c['url']) not in known
    print('Maintenance report verified:',s)

if __name__=='__main__':verify(json.loads(STATE.read_text()),json.loads(Path('data/audit.json').read_text()),json.loads(Path('data/facilities.json').read_text()))
