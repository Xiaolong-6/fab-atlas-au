"""Conservative source-level discovery and finance quality controls.

These are routing/dedup hints, never a decision about current Fab status. The
original observations stay in the archive; matching text is not a verified award.
"""
import re
from monitoring.engine import normalise

FINANCE_TITLE=re.compile(r'\b(?:rais(?:es|ed|ing)|secur(?:es|ed)|award(?:s|ed)|receiv(?:es|ed)|invest(?:s|ed)|backs|backed|funding round|(?:pre )?series [a-e]|seed round|grant recipient|grant awarded|loan agreement|contract award)\b')
AMOUNT=re.compile(r'\b(?:aud|australian dollars|au?\s*\$|\$)\s*\d',re.I)
GENERIC=re.compile(r'\b(?:portfolio|roundup|round up|weekly digest|funding opportunities|grant opportunities|open tenders|funding programs|grant recipients|all announcements|annual report|quarterly report)\b')
LIST_PATH=re.compile(r'/(?:portfolio|news|announcements|grant-recipients|funded-projects|investments|projects)/?$')
# Strong physical change phrasing for national discovery, not generic homepages.
PHYSICAL_CHANGE=re.compile(r'\b(?:commission(?:ed|ing|s)?|open(?:ed|ing|s)?|launch(?:ed|es|ing)?|establish(?:ed|ing|es)?|expand(?:ed|ing|s)?|expansion|construct(?:ed|ion|ing)?|build(?:ing|s)?|built|upgrad(?:ed|es|ing)|installed|installation|relocat(?:ed|ion|ing)|pilot production|pilot line|manufacturing site|manufacturing plant|production line|fabrication line|in house fabrication|in house manufacturing)\b')
PROCESS=re.compile(r'\b(?:microfabricat\w*|nanofabricat\w*|wafer\w*|lithograph\w*|etch\w*|sputter\w*|epitax\w*|microchannel\w*|microfluidic\s+(?:chip|device)\w*|chip\s+(?:fabricat\w*|manufactur\w*)|device\s+fabricat\w*|semiconductor\s+(?:fab|fabricat\w*|manufactur\w*)|photolithograph\w*|roll\s+to\s+roll)\b')
SITE=re.compile(r'\b(?:facility|facilities|lab(?:s|oratory|oratories)?|plant|line|pilot|centre|center|campus|site|factory|foundry|clean\s*room|fab)\b')

def physical_change(body):
    """Require process and site within a bounded local context of a change."""
    s=normalise(body)
    return any(PROCESS.search(s[max(0,m.start()-160):m.end()+160]) and
               SITE.search(s[max(0,m.start()-160):m.end()+160])
               for m in PHYSICAL_CHANGE.finditer(s))

def event_headline(title,url=None):
    """Strict single-announcement headline identity. Do not merge listing rows.

    URL-specific identity is only enabled for newly observed headlines. A title
    needs an action, a funding/round term or explicit amount, and specificity.
    Repeated generic listings, programmes and portfolio pages remain separate.
    """
    from urllib.parse import urlsplit
    s=normalise(title)
    if len(s.split())<6 or not FINANCE_TITLE.search(s) or GENERIC.search(s):return None
    if url and (urlsplit(url).path in ('','/') or LIST_PATH.search(urlsplit(url).path)):return None
    if not re.search(r'\b(?:grant|grants|funding|investment|equity|capital|loan|round|contract|million|billion|\d+\s*(?:m|mn|bn))\b',s):return None
    return s

def priority(row,body):
    """Spend scarce free-model calls on actionable items ahead of generic links."""
    return (0 if row['kind']=='funding lead' else 1 if row.get('purpose')=='source repair' else 2 if physical_change(body) else 3,
            not bool(row.get('awardId')),row['id'])
