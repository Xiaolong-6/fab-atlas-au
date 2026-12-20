"""Limited, robots-aware discovery; untrusted links never become authoritative evidence.
Only exact curated origins, no arbitrary redirects, no query parameters, no credentials,
no public-to-private routing, no browser fallback. Retrieved bodies are not persisted.
"""
from collections import Counter
from dataclasses import dataclass
from datetime import datetime,timezone,timedelta
import hashlib
from html.parser import HTMLParser
import ipaddress
import re
import socket
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit, urlunsplit, unquote
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.robotparser import RobotFileParser
import xml.etree.ElementTree as ET
from monitoring import engine
from monitoring.reader import Text, parse

UA='FabAtlasAU'
USER_AGENT=UA+'/1.0 (+https://github.com/Xiaolong-6/fab-atlas-au)'
BLOCKED={401,403,429,451}
MAX_BODY=2_000_000
STOP=set('a an of and for the in au australia australian university research national centre center facility laboratory labs lab services science engineering technology technologies page news equipment node group advanced process manufacturing fabrication micro nano'.split())

def origin(url):
    try:
        p=urlsplit(url)
        if p.scheme!='https' or not p.hostname or p.netloc!=p.hostname or not re.fullmatch(r'[a-z0-9.-]+',p.hostname) or '.' not in p.hostname:
            return None
        try: ipaddress.ip_address(p.hostname); return None
        except ValueError: pass
        return p.hostname
    except ValueError: return None

def safe_link(base, href, allowed):
    try:
        if not isinstance(href,str) or len(href)>1000 or re.search(r'[\x00-\x20\x7f\\]',href):return None
        u=urljoin(base,href)
        p=urlsplit(u)
        if origin(u) not in allowed or p.query or p.fragment or not p.path.startswith('/') or len(p.path)>600:return None
        if re.search(r'/(?:login|logout|signin|sign-in|cart|checkout|captcha|challenge|admin|wp-admin|search)(?:/|$)',unquote(p.path),re.I):return None
        return urlunsplit(('https',p.hostname,p.path,'',''))
    except ValueError:return None

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):return None

@dataclass
class Reply:
    status:str
    body:str=''
    kind:str=''
    http:int=0
    retry_after:str|None=None

class Links(HTMLParser):
    def __init__(self):
        super().__init__();self.urls=[];self.href=None;self.parts=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='a' and a.get('href'):
            self.href=a['href'];self.parts=[]
        if tag=='link' and a.get('href') and a.get('rel','').lower()=='canonical':
            self.urls.append((a['href'],'canonical'))
    def handle_data(self,data):
        if self.href and len(self.parts)<20:self.parts.append(data)
    def handle_endtag(self,tag):
        if tag=='a' and self.href:
            if len(self.urls)<3000:self.urls.append((self.href,' '.join(self.parts)[:250]))
            self.href=None;self.parts=[]

def xml_links(body):
    if re.search(r'<!DOCTYPE|<!ENTITY',body,re.I):return None,[]
    try:
        root=ET.fromstring(body)
        kind=root.tag.rsplit('}',1)[-1]
        if kind not in ('urlset','sitemapindex'):return None,[]
        return kind,[x.text.strip() for x in root.iter() if x.tag.rsplit('}',1)[-1]=='loc' and x.text][:5000]
    except ET.ParseError:return None,[]

def keywords(value):
    return {x for x in engine.normalise(unquote(value)).split() if len(x)>=4 and x not in STOP}

def link_score(url,label,facility):
    # URL tokens alone are merely discovery hints, not evidence.
    expected=keywords(facility['facilityId']+' '+facility['name'])
    got=keywords(urlsplit(url).path+' '+label)
    return len(expected&got)

def discover_links(url,body,allowed):
    p=Links();p.feed(body)
    return [(u,label) for href,label in p.urls if (u:=safe_link(url,href,allowed))]

def public_dns(host):
    try:
        addresses=socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)
        return bool(addresses) and all(ipaddress.ip_address(item[4][0]).is_global for item in addresses)
    except (OSError,ValueError):return False

class Crawler:
    def __init__(self,policy,blocked,request=None,clock=time.monotonic,sleep=time.sleep,prior_counts=None):
        self.policy=policy;self.blocked=dict(blocked);self.clock=clock;self.sleep=sleep
        self.request=request or self._request;self.start=clock();self.counts=Counter();self.prior_counts=Counter(prior_counts or {});self.cache={};self.robots={};self.log=[];self.last={};self.holds={}
    @property
    def exhausted(self):
        return sum(self.counts.values())>=self.policy['maxRequests'] or self.clock()-self.start>=self.policy['maxSeconds']
    def _request(self,url,limit):
        host=origin(url)
        if not host or not public_dns(host):return Reply('unsafe or unresolved host')
        req=Request(url,headers={'User-Agent':USER_AGENT,'Accept':'text/html, application/xml, text/xml, text/plain;q=0.8, */*;q=0.1','Accept-Encoding':'identity'})
        try:
            with build_opener(NoRedirect()).open(req,timeout=8) as r:
                body=r.read(limit+1)
                if len(body)>limit:return Reply('oversize',http=r.status)
                return Reply('ok',body.decode(r.headers.get_content_charset() or 'utf-8','replace'),r.headers.get_content_type(),r.status)
        except HTTPError as e:return Reply('HTTP '+str(e.code),http=e.code,retry_after=e.headers.get('Retry-After') if e.headers else None)
        except (URLError, OSError, ValueError, TimeoutError) as e:return Reply(type(e).__name__)
    def _get(self,url,limit=MAX_BODY):
        host=origin(url)
        if not host:return Reply('unsafe URL')
        # A newly encountered denial takes precedence over cache.
        if host in self.blocked:return Reply('host held: '+self.blocked[host])
        if url in self.cache:return self.cache[url]
        if self.exhausted or self.counts[host]+self.prior_counts[host]>=self.policy['maxHostRequests']:return Reply('request budget')
        if host in self.last:
            self.sleep(max(0,1-(self.clock()-self.last[host])))
        if self.exhausted:return Reply('request budget')
        r=self.request(url,limit);self.last[host]=self.clock();self.counts[host]+=1
        if r.status=='ok' and r.kind in ('text/html','application/xhtml+xml') and parse(r.body)['result']=='access check':
            r=Reply('access check',http=r.http)
        if r.http in BLOCKED or r.status=='access check':
            self.blocked[host]=r.status
            now=datetime.now(timezone.utc)
            until=now+timedelta(days=14)
            retry=engine.retry_after(r.retry_after,now) if r.http==429 else None
            if retry:until=max(until,retry)
            self.holds[host]={'reason':r.status,'until':until.isoformat(timespec='seconds')}
        self.cache[url]=r
        self.log.append({'url':url,'result':r.status,'http':r.http})
        return r
    def rules(self,host):
        if host in self.blocked:return None
        if host in self.robots:return self.robots[host]
        url='https://'+host+'/robots.txt'
        r=self._get(url,256000)
        # 404/410 means no robots file. All other errors are fail-closed.
        if r.http not in (404,410) and (r.status!='ok' or r.kind not in ('text/plain','text/robots')):
            self.robots[host]=None;return None
        parser=RobotFileParser();parser.set_url(url);parser.parse(r.body.splitlines() if r.status=='ok' else [])
        if (parser.crawl_delay(UA) or parser.crawl_delay('*') or 0)>1 or parser.request_rate(UA) or parser.request_rate('*'):
            # Skip hosts with declared slower rates rather than circumvent policy.
            self.robots[host]=None;return None
        self.robots[host]=parser;return parser
    def get(self,url):
        host=origin(url)
        if not host:return Reply('unsafe URL')
        if host in self.blocked:return Reply('host held: '+self.blocked[host])
        rules=self.rules(host)
        if not rules:
            if self.exhausted or self.counts[host]+self.prior_counts[host]>=self.policy['maxHostRequests']:return Reply('request budget')
            return Reply('robots unavailable or disallowed')
        if not rules.can_fetch(UA,url):return Reply('robots unavailable or disallowed')
        return self._get(url)
    def sitemap(self,host):
        rules=self.rules(host)
        if not rules:return []
        allowed={host};base='https://'+host+'/'
        candidates=[safe_link(base,u,allowed) for u in (rules.site_maps() or [base+'sitemap.xml'])]
        for source in [x for x in candidates if x][:1]:
            r=self.get(source)
            if r.status!='ok':continue
            kind,links=xml_links(r.body)
            if kind=='sitemapindex':
                children=[u for v in links if (u:=safe_link(source,v,allowed))]
                child=next((x for x in children if re.search(r'(page|news|post)[^/]*\.xml$',x,re.I)),children[0] if children else None)
                if not child:continue
                rr=self.get(child)
                kind,links=xml_links(rr.body) if rr.status=='ok' else (None,[])
            if kind=='urlset':return [u for v in links if (u:=safe_link(source,v,allowed))]
        return []
    def check_candidate(self,url,contracts):
        if urlsplit(url).path.lower().endswith('.pdf'):
            return {'result':'PDF candidate; manual page review','matchedContracts':[]}
        r=self.get(url)
        if r.status!='ok':return {'result':r.status,'matchedContracts':[]}
        if r.kind not in ('text/html','application/xhtml+xml'):return {'result':'unsupported format','matchedContracts':[]}
        result=parse(r.body)
        if result['result']!='ok':return {'result':result['result'],'matchedContracts':[]}
        p=Text();p.feed(r.body);body=' '.join(p.parts)
        matched=sorted(c['id'] for c in contracts if engine.matches(body,c['anchors']))
        return {'result':'anchor-matched proposal' if matched else 'unmatched candidate','matchedContracts':matched,'digest':result['digest']}
