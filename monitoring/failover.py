"""One active, freshly verified contract per record; no new census identities.

A different publisher domain is a *network* alternative, not a claim that two
publishers are editorially independent. Documentary evidence cannot substitute
for facility-level evidence. Explicit denials are never treated as fresh.
"""
from collections import Counter
from datetime import datetime, timedelta
from urllib.parse import urlsplit

WINDOW_DAYS = 8
SCOPES = ('facility', 'project', 'documentary')

def site(url):
    host = (urlsplit(url).hostname or '').lower().rstrip('.')
    parts = host.split('.')
    # Treat www and other subdomains of Australian institutional sites as one site.
    suffix = '.'.join(parts[-2:])
    n = 3 if suffix in ('edu.au','gov.au','com.au','org.au','net.au','ac.uk','co.uk','org.uk') else 2
    return '.'.join(parts[-n:])

def fresh(evidence, now):
    if not evidence.get('recentMatch') or not evidence.get('lastRead'):
        return False
    read = datetime.fromisoformat(evidence['lastRead'])
    at = datetime.fromisoformat(now)
    return at-timedelta(days=WINDOW_DAYS) <= read <= at

def choose(primary_urls, evidence, readings, now):
    """Select best eligible scope, then primary / distinct-domain secondary.

    A source's *latest* observed failure or pending contract always overrides
    its earlier successful content. Deferred checks can use a still fresh match.
    """
    primary = set(primary_urls)
    primary_sites = {site(u) for u in primary}
    eligible=[]
    for e in evidence:
        r=readings[e['url']]
        if (fresh(e, now) and r['result'] in ('ok','deferred')
            and not r.get('lastFailure') and r.get('http') not in (401,403,429,451)
            and e['contractId'] not in r.get('pendingContracts',[])
            and e['contractId'] in r.get('contractMatches',[])):
            eligible.append(e)
    def role(e):
        if e['url'] in primary: return 'primary'
        return 'distinct-domain fallback' if site(e['url']) not in primary_sites else 'same-domain fallback'
    def order(e):
        return (SCOPES.index(e['scope']), ('primary','distinct-domain fallback','same-domain fallback').index(role(e)),
                -datetime.fromisoformat(e['lastRead']).timestamp(), e['contractId'])
    eligible.sort(key=order)
    active=eligible[0] if eligible else None
    blocked=sorted(u for u in primary if readings[u].get('http')==403 or readings[u]['result']=='HTTP 403')
    if active:
        route=role(active)
        active_data={k:active[k] for k in ('contractId','url','scope','lastRead','nextAttempt')}
        active_data['expiresAt']=(datetime.fromisoformat(active['lastRead'])+timedelta(days=WINDOW_DAYS)).isoformat(timespec='seconds')
        alternative_sites=sorted({site(e['url']) for e in eligible
                                  if e['scope']==active['scope'] and site(e['url'])!=site(active['url'])})
    else:
        route='unavailable'; active_data=None; alternative_sites=[]
    return dict(route=route, scope=active['scope'] if active else 'unverified', active=active_data,
                otherFreshSites=alternative_sites, blockedPrimary=blocked)

def summary(rows, counted):
    groups=[r for r in rows if r['facilityId'] in counted]
    return dict(groupScopes=dict(Counter(r['failover']['scope'] for r in groups)),
                groupRoutes=dict(Counter(r['failover']['route'] for r in groups)),
                groupsWithBlockedPrimary=sum(bool(r['failover']['blockedPrimary']) for r in groups),
                groupsWithFacilityFallback=sum(r['failover']['scope']=='facility' and r['failover']['route'].endswith('fallback') for r in groups),
                groupsWithDistinctDomainFacilityFallback=sum(r['failover']['scope']=='facility' and r['failover']['route']=='distinct-domain fallback' for r in groups),
                groupsWithoutFreshFacility=sum(r['failover']['scope']!='facility' for r in groups))
