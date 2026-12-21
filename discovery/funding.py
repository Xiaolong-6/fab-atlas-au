"""Conservative finance-led discovery. A financing clue is never a Fab assertion."""
import re
from urllib.parse import urlsplit,urljoin,urlunsplit,unquote
from monitoring.engine import normalise
from maintenance.discovery import origin,Links
from maintenance.state import canonical

# "Funding facility" and other credit terminology are not physical infrastructure.
FINANCIAL_FACILITY=re.compile(r'\b(?:funding|financing|finance|credit|debt|loan|lending|borrowing|overdraft|revolving credit|working capital|capital raising)\s+facilit(?:y|ies)\b',re.I)
TOPIC=re.compile(r'\b(?:semiconductor\w*|microelectronics|micro\s*fabricat\w*|nano\s*fabricat\w*|clean\s*room|wafer\w*|photonics?|optoelectronic\w*|integrated circuits?|chiplets?|quantum\s*(?:chips?|devices?|computing|technology|hardware)|perovskite\w*|photovoltaic\w*|solar\s*(?:cells?|modules?|pv)|electron\s*beam\s*lithograph\w*|nanolithograph\w*|chip\s*(?:packaging|manufactur\w*|fabricat\w*|production))\b',re.I)
MONEY=re.compile(r'\b(?:fund\w*|financ\w*|grant\w*|invest\w*|equity|capital raising|series [a-e]|seed round|loan\w*|award\w*|procurement|contract\w*|aip plan|manufactur\w*|pilot|scale up|scaleup|commercialis\w*|commercializ\w*)\b',re.I)
# IDs are explicitly printed government award numbers, not inferred fund/recipient names.
PROJECT_ID=re.compile(r'\b(?:GA\d{5,9}|CN\d{5,12}(?:-[AV]\d+)?|(?:LE|LP|DP|CE|IC|DE|FT|FL|IH|IE|LA|CIEF)\d{9})\b',re.I)

def relevant(value):return bool(TOPIC.search(normalise(value)))
def indicative(value):return bool(MONEY.search(normalise(value)))
def physical_text(value):return FINANCIAL_FACILITY.sub(' financial arrangement ',value)
def award_id(value):
    ids=set(re.sub(r'-[AV]\d+$','',x.upper()) for x in PROJECT_ID.findall(value))
    return next(iter(ids)) if len(ids)==1 else None

def page_url(base,href,enabled):
    """Only numeric pagination, explicitly permitted on one exact registered listing path.
    No filters, arbitrary queries, duplicate keys, fragments, redirects, or host changes.
    """
    if not enabled or not isinstance(href,str) or len(href)>1000 or re.search(r'[\x00-\x20\x7f\\]',href):return None
    try:
        p=urlsplit(urljoin(base,href)); b=urlsplit(base)
        m=re.fullmatch(r'page=(0|[1-9][0-9]{0,2})',p.query)
        if origin(p.geturl())!=origin(base) or p.path!=b.path or p.fragment or not m:return None
        return urlunsplit(('https',p.hostname,p.path,p.query,''))
    except ValueError:return None

def pagination_links(seed,body):
    parser=Links();parser.feed(body)
    return {u for href,_ in parser.urls if (u:=page_url(seed['url'],href,seed.get('pagination')))}
def page_number(url):return int(urlsplit(url).query.split('=')[-1])
def is_detail(seed,url):
    path=urlsplit(url).path
    return any(path.startswith(prefix) and len(path)>len(prefix) for prefix in seed.get('detailPrefixes',[]))
def lead_identity(url,hint,method,listing_base=None,version=1):
    # Cross-source merge for explicit unique award IDs. Never conflate successive rounds,
    # amounts, co-investors, or companies. Non-ID listings stay source-scoped.
    id=award_id(unquote(urlsplit(url).path)+' '+hint)
    return ('award:'+id if id else 'detail:'+canonical(url)+('|' + normalise(hint) if version==2 else '') if method=='funding detail' else 'listing:'+canonical(listing_base or url)+'|'+normalise(hint))
def aliases(hint,url,facilities,group_ids):
    text=' '+normalise(hint+' '+unquote(urlsplit(url).path))+' '
    matches=[]
    for f in facilities:
        # Exact multiword organisation names or carefully curated corporate aliases.
        vals=f.get('fundingAliases',[])
        for a in vals:
            n=normalise(a)
            if n and (' '+n+' ') in text:
                matches.append(dict(facilityId=f['id'],groupId=group_ids.get(f['id']),overlapTokens=len(n.split())))
                break
    return matches[:10]
