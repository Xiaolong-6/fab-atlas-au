"""One reviewed funding event, many source observations. Never mutate the census.

Unreviewed source clusters are not confirmed funding events. Only explicit award
identifiers or reviewed event-specific links can merge separate source identities.
A recipient, program, amount, or portfolio URL alone is never enough.
"""
import argparse,json,re
from collections import defaultdict
from datetime import date
from pathlib import Path
from census import registry
from discovery.funding import award_id
from discovery.quality import event_headline
from monitoring.engine import normalise

ROOT=Path(__file__).resolve().parent
HISTORICAL=ROOT.parent/'research/v2.6.4/funding-review.json'
REVIEWED=ROOT/'reviewed-events.json'

def read(p):return json.loads(Path(p).read_text())

def reviewed_events():
    extra=read(REVIEWED)
    assert extra['schemaVersion']==1
    events=read(HISTORICAL)+extra['events']
    ids=set(registry()['decisions']);seen=set();links=set()
    for e in events:
        assert re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',e['eventId']) and e['eventId'] not in seen
        seen.add(e['eventId'])
        assert e['recipient'] and e['amountBasis'] and e['decision'] and e['officialSources']
        assert all(u.startswith('https://') for u in e['officialSources'])
        assert set(e['facilityIds'])<=ids and e['fundingType'] in ('grant','equity','debt','procurement')
        date.fromisoformat(e['reviewed'])
        if e['announced']:date.fromisoformat(e['announced'])
        amount=e['amountAUD']
        assert amount is None or type(amount) is int and amount>0
        if 'projectTotalAUD' in e:assert type(e['projectTotalAUD']) is int and amount<=e['projectTotalAUD']
        for c in e.get('includedContributions',[]):assert 0<c['amountAUD']<=amount and c['relationship']=='included in total round'
        refs=e.get('reviewedCandidateIds',[])
        assert all(re.fullmatch('[a-f0-9]{24}',x) and x not in links for x in refs)
        assert len(refs)==len(set(refs));links.update(refs)
        assert all(normalise(t) for t in e.get('matchTerms',[]))
    return events

def hint(body,events=None):
    """Match only a reviewed event-specific conjunction, never recipient alone."""
    value=' '+normalise(body)+' '
    matched=[e['eventId'] for e in (reviewed_events() if events is None else events) if e.get('matchTerms') and
             all(' '+normalise(t)+' ' in value for t in e['matchTerms'])]
    return matched[0] if len(matched)==1 else None

def reconcile(direct,ai,events=None):
    events=reviewed_events() if events is None else events
    byid={e['eventId']:e for e in events}
    reviewed_links={i:e['eventId'] for e in events for i in e.get('reviewedCandidateIds',[])}
    clusters=defaultdict(list);confirmed=defaultdict(list);context=[]
    from discovery.engine import load_registry
    context_ids={r['id'] for r in load_registry() if r.get('contextOnly')}
    from discovery.ai_search import canonical
    def source_key(ref):
        headline=event_headline(ref['title'],ref['url'])
        url=canonical(ref['url'])
        if headline and url:
            import hashlib
            return 'article:'+hashlib.sha256((url+'|'+headline).encode()).hexdigest()[:24]
        return ref['channel']+':'+ref['id']
    def keep(ref,award,reviewed=None):
        if reviewed in byid:confirmed[reviewed].append(ref);return
        key='award:'+award if award else source_key(ref)
        clusters[key].append(ref)
    for x in direct.get('leads',[]):
        if not x.get('reviewRequired') or not x['method'].startswith('funding '):continue
        aid=x.get('fundingIdentity','').removeprefix('award:') if x.get('fundingIdentity','').startswith('award:') else None
        if not aid and x.get('sourceId') in context_ids and all(r['sourceId'] in context_ids for r in x.get('sourceRefs',[])):
            context.append(dict(channel='direct',id=x['id'],title=x['headline'],url=x['url'],lastSeen=x['lastSeen'],reason='investor portfolio context, not an announced financing event'));continue
        keep(dict(channel='direct',id=x['id'],title=x['headline'],url=x['url'],lastSeen=x['lastSeen'],
                  sourceRefs=x.get('sourceRefs',[]),matchBasis='event-specific term hint (unverified)'),aid,hint(x['headline'],events) if events else None)
    for x in ai.get('candidates',[]):
        if x['kind']!='funding lead':continue
        association=next((reviewed_links[i] for i in [x['id']]+x.get('legacyIds',[]) if i in reviewed_links),None)
        keep(dict(channel='index',id=x['id'],title=x['title'],url=x['url'],lastSeen=x['lastSeen'],matchBasis='reviewed source association' if association else 'event-specific term hint (unverified)'),
             x.get('awardId'),association or x.get('eventHint'))
    # Multiple listing rows on the same government URL remain separate.
    # An explicit common award ID can merge direct and indexed records without
    # guaranteeing that the identifier was accurately extracted.
    return dict(schemaVersion=1,reviewedEvents=[{**e,'candidateSources':confirmed[e['eventId']]} for e in events],
                pendingClusters=[dict(id=k,identityBasis='explicit award ID (unverified)' if k.startswith('award:') else 'same article and specific headline (unverified)' if k.startswith('article:') else 'individual source observation',sources=v) for k,v in sorted(clusters.items())],contextObservations=context,
                summary=dict(reviewedEvents=len(events),linkedCandidateSources=sum(map(len,confirmed.values())),
                             pendingSourceObservations=sum(map(len,clusters.values())),pendingClusters=len(clusters),contextObservations=len(context)))

def main():
    p=argparse.ArgumentParser();p.add_argument('--json',action='store_true');args=p.parse_args()
    state=reconcile(read(ROOT/'state.json'),read(ROOT/'ai-state.json'))
    print(json.dumps(state if args.json else state['summary'],ensure_ascii=False))
if __name__=='__main__':main()
