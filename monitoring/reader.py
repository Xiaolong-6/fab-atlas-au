"""Weekly source audit. Persist fingerprints and terms, never external page HTML."""
import shutil, subprocess, tempfile
import concurrent.futures, datetime, hashlib, json, os, re, time
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen, HTTPRedirectHandler, build_opener
from urllib.error import HTTPError
from urllib.parse import urlsplit, urldefrag, urlunsplit
from monitoring import engine

terms = ['RFI','RFP','construction','commissioning','operator','funding','procurement','packaging','pilot production','ICP-RIE','DRIE','RIE','ALD','LPCVD','PECVD','MOCVD','EBL','SEM','TEM',
         'AFM','FIB','FTIR','DLTS','Raman','photolithography','photoluminescence',
         'probe station','four point probe','ellipsometer','sputtering','etching',
         'lithography','evaporation','profilometer','epitaxy','deposition','microscope',
         'reflectometer','spectrometer','nanoimprint','dicing','induction','training',
         'industry','fee for service','external users','booking','maintenance']
patterns = {s:re.compile(r'\b'+s.replace(' ',r'[\s-]+')+r's?\b',re.I) for s in terms}

class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = []
        self.parts = []
    def handle_starttag(self, tag, attrs):
        if tag in ('script','style','nav','footer','header','svg','noscript','template'):
            self.skip.append(tag)
    def handle_endtag(self, tag):
        if tag in self.skip:
            self.skip = self.skip[:self.skip.index(tag)]
    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)

def parse(html):
    parser = Text()
    parser.feed(html)
    body = ' '.join(' '.join(parser.parts).lower().split())
    if re.search('verify (you are|you are a|that you are) human|just a moment[.]{3}|checking your browser|access denied|enable javascript and cookies|please verify you are a human|request rejected|security check required|human verification|blocked request|checking if the site connection is secure',body[:500]):
        return {'result':'access check'}
    if len(body)<120:
        if re.search(r'cf-chl-|challenge-platform|captcha-delivery|captcha-form|well-known/captcha',html[:500000],re.I):
            return {'result':'access check'}
        return {'result':'unreadable'}
    if re.search('page not found|404 not found|page could not be found',body[:240]):
        return {'result':'possible 404'}
    return dict(result='ok', digest=hashlib.sha256(body.encode()).hexdigest(),
                terms=sorted(k for k,v in patterns.items() if v.search(body)))

# Require page-specific evidence, not just a long HTML response.
SIGNALS = {
    'electron-beam-lithography-ebl':('electron beam lithography','available equipment'),
    'fourier-transform-infrared-ftir-spectroscopy':('fourier transform infrared','available equipment'),
    'nano-imprint-lithography':('nano imprint lithography','available equipment'),
    'optical-profilometry':('optical profilometry','available equipment'),
    'act-node':('act node','photonic'),
    'nsw-node':('nsw node','lithography'),
    'wa-node':('wa node','microelectronic'),
    'vic-node':('vic node','melbourne centre'),
    'services':('anff','fee for service'),
    'foundry-services-by-epiblu':('epiblu','epitaxy'),
    'central-analytical-research-facility':('central analytical research facility','carf'),
    'new-csiro-facility-takes-printed-flexible-solar-tech-from-lab-to-real-world':('printed','solar','csiro'),
}

QLD = {
    'facilities': ('facilities','anff'),
    'inductions-and-training': ('access and training','griffith','st lucia'),
    'locations': ('long pocket','griffith','queensland microtechnology facility'),
    'deposition': ('deposition','sic','specifications'),
    'device-testing': ('semiprobe','qex7','wire bonder','specifications'),
    'etching': ('multiplex','prog 200','specifications'),
    'imaging-surface-characterisation': ('microscope','afm','material systems'),
    'lithography': ('lithography','heidelberg','photolithography'),
    'synthesis': ('synthesis','thermal processor','specifications'),
    'instrument': ('instrument list and contacts','make and model','campus','st lucia'),
}

def validate(url,html):
    if len(html)>5000000:
        return {'result':'oversize HTML'}
    result=parse(html)
    if result['result']!='ok':
        return result
    parser=Text()
    parser.feed(html)
    body=' '.join(re.findall('[a-z0-9]+',' '.join(parser.parts).lower()))
    signals=SIGNALS.get(urlsplit(url).path.strip('/').split('/')[-1],()) if urlsplit(url).hostname in ('anff.org.au','www.csiro.au','www.qut.edu.au','bluglass.com') else ()
    if urlsplit(url).hostname=='anff-qld.org.au':
        signals=QLD.get(urlsplit(url).path.strip('/').split('/')[-1])
        if not signals:
            return {'result':'unconfigured source'}
        if urlsplit(url).path.rstrip('/')=='/instrument':
            # Dynamic archives can paginate. Require real model rows on the first page.
            if body.count('make and model')<2 or not any(m in body for m in ('nt1100','cary 630','1260 infinity','cypher afm','mask aligner nxq','nanowizard 4 xp','silanisation bell jar','raith ebpg')):
                return {'result':'instrument rows absent'}
    if urlsplit(url).hostname in GOV_HOSTS:
        signals=GOV_EVIDENCE.get(urlsplit(url).path.rstrip('/').split('/')[-1],())
    if not all(s in body for s in signals):
        return {'result':'expected content absent'}
    return {**result, **evidence(url, body), 'method':'html'}

def evidence(url, body):
    support_matches=[]
    for original,(link,label,signal) in {**SUPPORT,**RELATED}.items():
        if link==url and signal:
            required=signal if isinstance(signal,list) else [signal] if urlsplit(url).path.endswith('.pdf') else [signal,'csiro' if 'arena.gov.au' in url else 'microscopy']
            if engine.matches(body,[[t] for t in required]):
                support_matches.append(original)
    return dict(contractMatches=engine.observe(url, body),supportMatches=support_matches)

def challenge_url(url):
    return bool(re.search(r'(?:^|/)(?:captcha|challenge|challenge-platform)(?:/|$)',urlsplit(url).path,re.I))

def safe_final(url,original):
    p,old=urlsplit(url),urlsplit(original)
    return urlunsplit((p.scheme,p.netloc,p.path,p.query if p.query==old.query else '',p.fragment if p.fragment==old.fragment else ''))

def render_page(url):
    # A disposable browser for public scripted pages. No login, challenges or credentials.
    chrome=shutil.which('google-chrome') or shutil.which('chromium')
    if not chrome:
        return {'result':'unreadable'}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        try:
            proc=subprocess.run([chrome,'--headless','--disable-gpu','--disable-background-networking',
                         '--user-data-dir='+profile,'--virtual-time-budget=9000','--timeout=15000','--dump-dom',url],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,timeout=45,
                         env={key:os.environ[key] for key in ('HOME','PATH','LANG') if key in os.environ})
            html=proc.stdout.decode('utf8','replace')
            if proc.returncode or 'chrome-error://' in html or 'net::ERR_' in html:
                return {'result':'render failed'}
            return validate(url,html)
        except subprocess.TimeoutExpired:
            return {'result':'render timeout'}


def render_group(urls):
    # One fresh, nonpersistent browser session per host. Do not interact with interstitials.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True,chromium_sandbox=True)
        try:
            ctx=browser.new_context(accept_downloads=False)
            rate_limit=None
            deadline=time.monotonic()+540
            for url in urls:
                if time.monotonic()>=deadline:
                    yield url, {'result':'host time budget'}
                    continue
                if rate_limit is not None:
                    yield url, {'result':'host rate limited','retryAfter':rate_limit,'http':429}
                    continue
                page=ctx.new_page()
                result={'result':'render timeout'}
                try:
                    response=page.goto(url,wait_until='commit',timeout=32000)
                    status=response.status if response else None
                    if challenge_url(page.url):
                        result={'result':'access check','http':status,'finalUrl':safe_final(page.url,url)}
                    elif status and status>=400:
                        result={'result':f'HTTP {status}','http':status,'retryAfter':response.headers.get('retry-after')}
                    else:
                        end=min(deadline,time.monotonic()+(28 if urlsplit(url).hostname=='anff-qld.org.au' else 12 if urlsplit(url).hostname=='anff.org.au' else 15))
                        stable=None
                        while time.monotonic()<end:
                            page.wait_for_timeout(1000)
                            try:
                                if challenge_url(page.url):
                                    result={'result':'access check'}
                                    break
                                if urlsplit(page.url).hostname!=urlsplit(url).hostname:
                                    result={'result':'other host'}
                                    break
                                result=validate(url,page.content())
                                if url=='https://anff-qld.org.au/instrument/' and result['result'] in ('instrument rows absent','expected content absent'):
                                    from html import escape
                                    visible=page.locator('body').inner_text(timeout=3000)
                                    result=validate(url,'<main>'+escape(visible)+'</main>')
                            except Exception:
                                continue
                            if result['result'] in ('access check','possible 404'):
                                break
                            if result['result']=='ok':
                                if stable==result['digest']:
                                    break
                                stable=result['digest']
                        result['http']=status
                        result['finalUrl']=safe_final(page.url,url)
                except Exception as exc:
                    reason=re.search(r'net::(ERR_[A-Z0-9_]+)',str(exc))
                    result={'result':'access check','finalUrl':safe_final(page.url,url)} if challenge_url(page.url) else {'result':reason[1] if reason else 'browser '+type(exc).__name__}
                finally:
                    page.close()
                print('Browser',url,result['result'],flush=True)
                yield url,result
                if result.get('http')==429:
                    rate_limit=result.get('retryAfter') or ''
                time.sleep(2 if urlsplit(url).hostname=='anff-qld.org.au' else 1)
        finally:
            browser.close()

def parse_pdf(url,data,status):
    if len(data)>64000000:
        return {'result':'PDF over 64 MB'}
    if not data.startswith(b'%PDF'):
        return {'result':'non-PDF response','http':status}
    page = re.search(r'(?:^|&)page=(\d+)',urlsplit(url).fragment)
    selected = int(page[1]) if page and int(page[1]) > 0 else None
    args=['pdftotext']+(['-f',str(selected),'-l',str(selected)] if selected else [])+['-','-']
    proc=subprocess.run(args,input=data,capture_output=True,timeout=40,check=True)
    body=' '.join(proc.stdout.decode('utf8','replace').lower().split())
    method='pdf-page' if selected else 'pdf-text'
    if len(body)<120:
        # Only trusted local parsers, at most three pages; do not imply complete OCR.
        if not (shutil.which('pdftoppm') and shutil.which('tesseract')):
            return {'result':'no readable PDF text'}
        with tempfile.TemporaryDirectory() as work:
            pdf=Path(work)/'source.pdf'; pdf.write_bytes(data)
            prefix=str(Path(work)/'page')
            first=selected or 1
            last=selected or 3
            subprocess.run(['pdftoppm','-f',str(first),'-l',str(last),'-r','150','-png',str(pdf),prefix],
                           capture_output=True,timeout=40,check=True)
            parts=[]
            for image in sorted(Path(work).glob('page-*.png')):
                ocr=subprocess.run(['tesseract',str(image),'stdout','--psm','11'],capture_output=True,timeout=25,check=True)
                parts.append(ocr.stdout.decode('utf8','replace'))
            body=' '.join(' '.join(parts).lower().split())
            method='pdf-ocr-page' if selected else 'pdf-ocr-first-3'
        if len(body)<120:
            return {'result':'no readable PDF text'}
    if 'aipp-summary.pdf' in url and ('semiconductor' not in body or 'toowoomba' not in body):
        return {'result':'project PDF needs review'}
    return dict(result='ok',http=status,digest=hashlib.sha256(body.encode()).hexdigest(),
                terms=sorted(k for k,v in patterns.items() if v.search(body)),method=method,**evidence(url,body))


GOV_HOSTS={'www.industry.gov.au','www.nzea.gov.au'}
GOV_EVIDENCE={
    'locations':('bradfield','lindfield'),
    'nanometrology-client-services':('nanometrology','services','measurement'),
    'nanometrology-equipment':('nanometrology','equipment','microscope'),
    '69-million-manufacturing-printed-solar-and-semiconductor-packaging-tool':('kardinia','solar','packaging'),
    'new-manufacturing-facility-coming-hunter':('kardinia','hunter','solar'),
}

def transport_retry(url,previous):
    # Retry only network failures, never HTTP denials, challenges or invalid content.
    if not engine.transient(previous):
        return previous
    pdf=urlsplit(url).path.endswith('.pdf')
    limit=64000000 if pdf else 5000000
    try:
        with tempfile.TemporaryDirectory() as work:
            dest=Path(work)/'response'
            head=Path(work)/'headers'
            cmd=['curl','-q','--http1.1','--proto','=https','--silent','--show-error',
                 '--connect-timeout','12','--max-time','35','--max-filesize',str(limit),
                 '--compressed','--user-agent','FabAtlasAU/1.0 (+https://github.com/Xiaolong-6/fab-atlas-au)',
                 '--dump-header',str(head),'--output',str(dest),'--write-out','%{http_code} %{content_type}',url]
            p=subprocess.run(cmd,capture_output=True,timeout=40)
            if p.returncode:
                return {**previous,'retry':'curl '+str(p.returncode)}
            code,_,kind=p.stdout.decode('ascii','replace').partition(' ')
            if not code.isdigit():
                return previous
            if code!='200':
                if code in ('301','302','303','307','308') and head.exists():
                    location=re.search(r'^Location:\s*(.+)$',head.read_text(errors='replace'),re.I|re.M)
                    if location and challenge_url(location[1].strip()):
                        return {'result':'access check','http':int(code),'finalUrl':safe_final(location[1].strip(),url)}
                retry=re.search(r'^Retry-After:\s*(.+)$',head.read_text(errors='replace'),re.I|re.M) if head.exists() else None
                return {'result':'HTTP '+code,'http':int(code),'retryAfter':retry[1].strip() if retry else None}
            if dest.stat().st_size>limit:
                return {'result':'oversize'}
            data=dest.read_bytes()
            if pdf:
                result=parse_pdf(url,data,200)
            elif kind.lower().startswith(('text/html','application/xhtml+xml')):
                result=validate(url,data.decode('utf8','replace'))
            else:
                return {'result':'unsupported format'}
            return {**result,'http':200,'transport':'HTTP/1.1'}
    except Exception as exc:
        return {**previous,'retry':type(exc).__name__}


class AccessInterstitial(Exception):
    pass

class PublicRedirect(HTTPRedirectHandler):
    def __init__(self, redirect_allowed=None):
        self.redirect_allowed=redirect_allowed

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old,new=urlsplit(req.full_url),urlsplit(newurl)
        if challenge_url(newurl):
            raise AccessInterstitial(safe_final(newurl,req.full_url))
        if new.scheme!='https' or new.hostname is None or new.hostname.removeprefix('www.')!=old.hostname.removeprefix('www.') or new.username or new.password:
            raise HTTPError(req.full_url,code,'Unverified redirect',headers,fp)
        if self.redirect_allowed is not None and not self.redirect_allowed(newurl):
            raise HTTPError(req.full_url,code,'Redirect not authorised by robots policy',headers,fp)
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def fetch(url, redirect_allowed=None):
    try:
        req = Request(url,headers={'User-Agent':'FabAtlasAU/1.0 (+https://github.com/Xiaolong-6/fab-atlas-au)'})
        pdf=urlsplit(url).path.lower().endswith(('.pdf','/download'))
        with build_opener(PublicRedirect(redirect_allowed)).open(req, timeout=50 if pdf else 24) as res:
            final=res.geturl()
            if challenge_url(final):
                return {'result':'access check','http':res.status,'finalUrl':safe_final(final,url)}
            final=safe_final(final,url)
            if urlsplit(final).scheme!='https' or urlsplit(final).hostname.removeprefix('www.')!=urlsplit(url).hostname.removeprefix('www.'):
                return {'result':'other host','http':res.status,'finalUrl':final}
            if pdf or res.headers.get_content_type()=='application/pdf':
                import subprocess
                data=res.read(64000001)
                return {**parse_pdf(url,data,res.status),'finalUrl':final}
            if res.headers.get_content_type() not in ('text/html','application/xhtml+xml'):
                return {'result':'unsupported format'}
            raw=res.read(5000001)
            if len(raw)>5000000:
                return {'result':'oversize'}
            result=validate(url,raw.decode(res.headers.get_content_charset() or 'utf8','replace'))
            return {**result,'http':res.status,'finalUrl':final}
    except AccessInterstitial as err:
        return {'result':'access check','finalUrl':str(err)}
    except HTTPError as err:
        if err.code in (301,302,303,307,308):
            return {'result':'redirect unverified','http':err.code,'finalUrl':safe_final(err.headers.get('Location') or url,url) if err.headers else None}
        return {'result':'HTTP '+str(err.code),'http':err.code,'retryAfter':err.headers.get('Retry-After') if err.headers else None}
    except Exception as err:
        return {'result':type(err).__name__}

def audit(group):
    output={}
    browser_urls=[]
    http_started=set()
    rate_limit=None
    deadline=time.monotonic()+540
    for url in group:
        if time.monotonic()>=deadline:
            output[url]={'result':'host time budget'}
            continue
        if rate_limit is not None:
            output[url]={'result':'host rate limited','http':429,'retryAfter':rate_limit}
            continue
        if urlsplit(url).hostname in ('anff.org.au','anff-qld.org.au','silanna.com','amio.net.au','dtb.solutions','www.industry.gov.au','www.nzea.gov.au') and not urlsplit(url).path.endswith('.pdf'):
            browser_urls.append(url)
            continue
        if output:
            time.sleep(1)
        http_started.add(url)
        result=fetch(url)
        if engine.transient(result):
            time.sleep(2)
            result=transport_retry(url,result)
        print(url,result['result'],flush=True)
        output[url]=result
        if result.get('http')==429:
            rate_limit=result.get('retryAfter') or ''
        if not engine.denied(result) and not urlsplit(url).path.lower().endswith(('.pdf','/download')) and result['result'] in ('unreadable','expected content absent','instrument rows absent'):
            browser_urls.append(url)
    if browser_urls and rate_limit is not None:
        for url in browser_urls:
            output[url]={'result':'host rate limited','http':429,'retryAfter':rate_limit}
        browser_urls=[]
    if browser_urls:
        try:
            for link,doc in render_group(browser_urls):
                output[link]=doc
        except Exception as error:
            print('Browser unavailable:',str(error)[:350],flush=True)
        limit=next((r for r in output.values() if r.get('http')==429),None)
        for url in browser_urls:
            if url not in output:
                output[url]={'result':'host rate limited','http':429,'retryAfter':limit.get('retryAfter')} if limit else fetch(url)
            elif not limit and url not in http_started and not engine.denied(output[url]) and (engine.transient(output[url]) or output[url]['result']=='unreadable'):
                time.sleep(1)
                direct=fetch(url)
                output[url]=transport_retry(url,direct) if engine.transient(direct) else direct
                if output[url].get('http')==429:
                    limit=output[url]
    return output

def compare(old,new,stamp):
    if new['result']=='deferred':
        # A scheduling decision cannot create a check or erase a pending first read.
        state='not yet checked' if engine.pending_first_read(old) else 'deferred'
        return {**old,'result':state},'deferred'
    record={**old,**new,'checked':stamp,'result':new['result'],'http':new.get('http')}
    record.pop('added',None); record.pop('removed',None)
    if new['result']=='ok':record.pop('pendingContracts',None)
    if new['result']!='ok':
        return record,'missing' if new.get('http') in (404,410) else 'unconfirmed'
    changed=old.get('digest')!=new['digest']
    was_healthy=old.get('result')=='ok' or (old.get('result')=='deferred' and not old.get('lastFailure'))
    status='baseline' if not old.get('digest') else 'changed' if changed else 'restored' if not was_healthy else 'unchanged'
    if status=='changed' and new.get('method','html')!=old.get('method','pdf-text' if urlsplit(old.get('finalUrl') or '').path.endswith('.pdf') else 'html') and new.get('method') in ('pdf-page','pdf-ocr-page','pdf-ocr-first-3'):
        status='extractor changed'
    if status=='changed':
        record.update(added=sorted(set(new['terms'])-set(old['terms'])),
                      removed=sorted(set(old['terms'])-set(new['terms'])),changed=stamp)
    return {**record,**new,'read':stamp},status

# These are separate supporting documents, never facsimiles of a primary page.
SUPPORT = {
    "https://www.csiro.au/en/news/all/news/2024/october/new-csiro-facility-takes-printed-flexible-solar-tech-from-lab-to-real-world": [
        "https://arena.gov.au/projects/printed-perovskite-pv-modules/",
        "ARENA · CSIRO printed perovskite project",
        "printed perovskite"
    ],
    "https://www.qut.edu.au/research/why-qut/infrastructure/central-analytical-research-facility": [
        "https://science.qld.gov.au/research/capability-directory/central-analytical-research-facility",
        "Queensland Government · CARF facility and equipment directory",
        "central analytical research facility"
    ],
    "https://bluglass.com/foundry-services-by-epiblu/": [
        "https://announcements.asx.com.au/asxpdf/20240827/pdf/067398t7dm4xmf.pdf",
        "BluGlass · ASX foundry disclosure (2024)",
        "foundry services"
    ]
}

# Empty signals reuse the independently audited status of a related primary URL.
RELATED = {
  "https://www.industry.gov.au/national-measurement-institute/about-us/locations": [
    "https://nata.com.au/accredited-organisation/length-and-dimensional-standards-project-1-14319/",
    "NATA · Lindfield dimensional calibration accreditation",
    [
      "lindfield",
      "dimensional"
    ]
  ],
  "https://www.industry.gov.au/national-measurement-institute/nmi-services/physical-measurement-services/nanometrology-client-services": [
    "https://nata.com.au/accredited-organisation/length-and-dimensional-standards-project-1-14319/",
    "NATA · Lindfield dimensional calibration accreditation",
    [
      "lindfield",
      "dimensional"
    ]
  ],
  "https://www.industry.gov.au/national-measurement-institute/nmi-services/physical-measurement-services/nanometrology-client-services/nanometrology-equipment": [
    "https://nata.com.au/accredited-organisation/length-and-dimensional-standards-project-1-14319/",
    "NATA · Lindfield dimensional calibration accreditation",
    [
      "lindfield",
      "dimensional"
    ]
  ],
  "https://www.industry.gov.au/news/69-million-manufacturing-printed-solar-and-semiconductor-packaging-tool": [
    "https://kardiniaenergy.com/",
    "Kardinia · PRINCEPS demonstration manufacturing",
    [
      "princeps",
      "manufacturing"
    ]
  ],
  "https://www.nzea.gov.au/new-manufacturing-facility-coming-hunter": [
    "https://kardiniaenergy.com/",
    "Kardinia · PRINCEPS demonstration manufacturing",
    [
      "princeps",
      "manufacturing"
    ]
  ],
  "https://www.csiro.au/en/news/all/news/2026/september/qapp-facility-launch": [
    "https://statements.qld.gov.au/statements/101515",
    "Queensland · photonic packaging investment",
    [
      "csiro",
      "packaging",
      "photonic"
    ]
  ],
  "https://science.qld.gov.au/industry/quantum/programs/infrastructure-program/qcip-facilities": [
    "https://statements.qld.gov.au/statements/101515",
    "Queensland · photonic packaging investment",
    [
      "csiro",
      "packaging",
      "photonic"
    ]
  ],
  "https://www.monash.edu/energy-institute/research/facilities/renewable-energy-laboratory": [
    "https://arena.gov.au/assets/2024/07/ACAP-Australian-Centre-for-Advanced-Photovoltaics-Appendix-to-Annual-Report-2023.pdf#page=73",
    "ARENA · ACAP report, Monash laboratory (2023)",
    [
      "renewable energy laboratory",
      "monash"
    ]
  ],
  "https://www.utas.edu.au/across/about": [
    "https://electromaterials.edu.au/wp-content/uploads/2020/09/ACES-Symposium-Booklet-2021_REDUCED.pdf#page=44",
    "ACES · ACROSS microfluidics research (2021)",
    [
      "separation science",
      "university of tasmania",
      "microfluidic"
    ]
  ],
  "https://www.utas.edu.au/across/resources": [
    "https://electromaterials.edu.au/wp-content/uploads/2020/09/ACES-Symposium-Booklet-2021_REDUCED.pdf#page=44",
    "ACES · ACROSS microfluidics research (2021)",
    [
      "separation science",
      "university of tasmania",
      "microfluidic"
    ]
  ],
  "https://www.ecu.edu.au/schools/science/research/research-facilities/spectroscopy-and-surface-science-researchfacility": [
    "https://www.ecu.edu.au/newsroom/articles/campus-and-community/ecu-launches-spectroscopy-and-surface-science-research-facility",
    "ECU · facility launch",
    [
      "spectroscopy",
      "surface science"
    ]
  ],
  "https://researchportalplus.anu.edu.au/en/projects/3d-nanofabrication-facility/": [
    "https://www.unsw.edu.au/content/dam/pdfs/science/materials-science-engineering/research-reports/2026-06-MSE-AnnualReport-2025.pdf#page=20",
    "UNSW · UTS-led 3D nanofabrication award (LE260100016)",
    [
      "le260100016",
      "nanofabrication"
    ]
  ],
  "https://dbis.vic.gov.au/news-and-articles/quantum-sensing-company-nomad-atomics-expands-in-victoria": [
    "https://www.nomadatomics.com/contact-us",
    "Nomad Atomics · Richmond contact, not a factory address",
    [
      "richmond",
      "nomad atomics"
    ]
  ],
  "https://buy.nsw.gov.au/supplier/profile/12462134": [
    "https://www.coherent.com/content/dam/coherent/site/en/resources/legal/quality-management-documentation/iso-9001/qm15-10014370-qm15-en.pdf#page=3",
    "Coherent · Finisar photonics manufacturing certificate",
    [
      "rosebery",
      "finisar australia",
      "photonic modules"
    ]
  ],
  "https://www.chiefscientist.nsw.gov.au/research-support/infrastructure-support/tech-central-research-and-innovation-infrastructure-fund/tech-central-research-and-innovation-infrastructure-fund-recipients": [
    "https://www.nsw.gov.au/grants-and-funding/tech-central-research-and-innovation-infrastructure-fund/recipients",
    "NSW · Tech Central funding recipients",
    [
      "advanced prototype packaging facility"
    ]
  ],
  "https://www.industry.gov.au/sites/default/files/aip/2026-03/sovereign-semiconductor-manufacturing-facility-aipp-summary.pdf": [
    "https://www.qld-semi.com/",
    "QSi · project website",
    []
  ],
  "https://www.csiro.au/en/research/health-medical/biomedical/BMTF": [
    "https://nanomelbourne.com/about-us/governance-and-network/csiro/",
    "MCN · CSIRO facilities",
    []
  ],
  "https://www.csiro.au/en/research/production/materials/thin-film-coating-technologies": [
    "https://people.csiro.au/b/a/avi-bendavid",
    "CSIRO · thin films researcher profile",
    []
  ],
  "https://www.monash.edu/researchinfrastructure/mcem/access": [
    "https://nanomelbourne.com/about-us/governance-and-network/monash-university/",
    "MCN · Monash microscopy",
    []
  ],
  "https://www.monash.edu/researchinfrastructure/mcem/facilities": [
    "https://nanomelbourne.com/about-us/governance-and-network/monash-university/",
    "MCN · Monash microscopy",
    []
  ],
  "https://www.newcastle.edu.au/__data/assets/pdf_file/0009/712278/Equipment-List-with-photos-1.pdf": [
    "https://anff.org.au/locations/materials-node/",
    "ANFF · Materials node",
    []
  ],
  "https://www.newcastle.edu.au/research/centre/anff": [
    "https://anff.org.au/locations/materials-node/",
    "ANFF · Materials node",
    []
  ],
  "https://eng.unimelb.edu.au/nanomaterials/access": [
    "https://nanomelbourne.com/about-us/governance-and-network/university-of-melbourne/",
    "MCN · University of Melbourne",
    []
  ],
  "https://www.deakin.edu.au/ifm": [
    "https://nanomelbourne.com/about-us/governance-and-network/deakin-university/",
    "MCN · Deakin",
    []
  ],
  "https://www.latrobe.edu.au/research/centres/surface/analytical-services": [
    "https://nanomelbourne.com/about-us/governance-and-network/la-trobe-university/",
    "MCN · La Trobe",
    []
  ],
  "https://sasic.sa.gov.au/space-ecosystem/industry-directory/norseld-photonics/": [
    "https://norseld.com/norseld-photonics/capabilities/",
    "Norseld · manufacturing capabilities",
    []
  ],
  "https://www.adelaide.edu.au/ipas/system/files/media/documents/2020-06/IPAS%20Annual%20Report%202019.pdf#page=31": [
    "https://www.ansto.gov.au/media/9687/download",
    "ANSTO · semiconductor landscape, figure 3.2",
    []
  ],
  "https://research-repository.uwa.edu.au/en/equipments/electron-microscopy-fei-helios-fib-sem/": [
    "https://www.uwa.edu.au/cmca/microscopy-and-analysis/sem",
    "UWA · CMCA microscopy",
    []
  ],
  "https://www.jcu.edu.au/college-of-science-and-engineering/CSE-Research/engineering-research/electrical-and-electronic": [
    "https://researchonline.jcu.edu.au/82317/1/82317.pdf",
    "JCU · research publication",
    []
  ],
  "https://research.csiro.au/iphd-opportunities/on-chip-quantum-light-sources/": [
    "https://dtb.solutions/news/announcement/trailblazer-boosts-defence-industry-manufacturing-capability-through-csiro-partnership/",
    "Defence Trailblazer · CSIRO partnership",
    []
  ],
  "https://physics.unimelb.edu.au/research/facilities-and-services": [
    "https://go8.edu.au/wp-content/uploads/2019/10/Go8-Space-Capability-Statement.pdf#page=25",
    "Group of Eight · Melbourne clean room and materials fabrication (2019)",
    [
      "university of melbourne",
      "clean room complex",
      "materials fabrication"
    ]
  ]
}

def supporting_sources(results):
    docs={}
    for url,(link,label,signals) in {**SUPPORT,**RELATED}.items():
        if url not in results or results[url]['result']=='ok':
            continue
        item=results.get(link,{})
        valid=item.get('result')=='ok' and (not signals or url in item.get('supportMatches',[]))
        if valid and isinstance(signals,str):
            fac_ids={r['id'] for r in json.loads(Path('data/facilities.json').read_text()) if url in r['sources']}
            valid=any(c['id'] in item.get('contractMatches',[]) and c['facilityId'] in fac_ids for c in engine.by_url().get(link,[]))
        if item:
            docs[url]=dict(url=link,label=label,status='readable' if valid else 'content unconfirmed' if item.get('result')=='ok' else item.get('result','unconfirmed'),digest=item.get('digest') if valid else None)
    return docs

def collect(only=None):
    facilities=json.loads(Path('data/facilities.json').read_text())
    urls={url for row in facilities for url in row['sources']}
    urls.update(engine.by_url())
    urls.update(engine.citation_urls())
    urls.update(v[0] for v in {**SUPPORT,**RELATED}.values())
    if only is not None:
        urls &= set(only)
    groups={}
    # PDF fragments retain evidence scope but a source is never used as a substitute for another.
    for url in urls:
        parsed=urlsplit(url)
        assert parsed.scheme=='https' and parsed.hostname
        groups.setdefault(parsed.hostname,set()).add(url)
    results={}
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        for batch in pool.map(audit,[sorted(group,key=lambda u:(u not in engine.by_url(),u)) for group in sorted(groups.values(),key=len,reverse=True)]):
            results.update(batch)
    assert set(results)==urls, 'Incomplete collection'
    return results


def compare_runners(results,second):
    # Compare only the same source URL, never a supporting page.
    comparisons={}
    for url,other in second.items():
        if url not in results:
            continue
        first=results[url]
        comparisons[url]={'ubuntu':first['result'],'macos':other['result']}
        if engine.transient(first) and other['result']=='ok':
            if (other.get('http')==200 and re.fullmatch('[a-f0-9]{64}',other.get('digest',''))
                and isinstance(other.get('terms'),list) and set(other['terms'])<=set(terms)):
                results[url]=other
                comparisons[url]['used']='macos'
    return comparisons

def main():
    path=Path('data/audit.json')
    prev=json.loads(path.read_text())
    facilities=json.loads(Path('data/facilities.json').read_text())
    engine.validate_registry(facilities)
    stamp=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
    primary={u for f in facilities for u in f['sources']}
    urls=primary|engine.citation_urls()|set(engine.by_url())|{v[0] for v in {**SUPPORT,**RELATED}.values()}
    last={**prev.get('supplementarySources',{}),**prev['sources']}
    due={u for u in urls if engine.due(last.get(u,{}),stamp)}
    # A release probe may explicitly defer a new URL because robots were unavailable or disallowed.
    # Recheck the policy before the first eligible page request; never treat an old denial as permission.
    guarded={u for u in due if last.get(u,{}).get('holdReason','').endswith('no page request')}
    if guarded:
        from maintenance.discovery import Crawler,UA,origin
        policy={'maxRequests':40,'maxHostRequests':6,'maxSeconds':100}
        # New endpoints must not use a different path to evade a recent origin denial.
        blocked={origin(u):r.get('lastFailure') or r['result'] for u,r in last.items()
                 if not engine.due(r,stamp) and (engine.denied(r) or r.get('lastFailure') in ('HTTP 401','HTTP 403','HTTP 429','HTTP 451','access check'))}
        robot=Crawler(policy,blocked)
        allowed=set()
        for u in sorted(guarded):
            rules=robot.rules(origin(u))
            if rules and rules.can_fetch(UA,u):allowed.add(u)
        postponed=guarded-allowed
    else:postponed=set()
    results=collect(due-postponed)
    for u in postponed:results[u]={'result':'deferred'}
    for u in urls-due:
        results[u]={'result':'deferred'}
    # Keep retired references for historical traceability without requesting them.
    # Re-registration puts them back under the normal checks and backoff.
    retired=set(last)-urls
    records={u:{**last[u],'retired':True} for u in retired}
    events={u:'retired' for u in retired}
    for url,new in sorted(results.items()):
        old=last.get(url,{})
        records[url],status=compare(old,new,stamp)
        records[url].pop('retired',None)
        records[url].update(engine.schedule(old,new,stamp))
        if url in postponed:
            records[url]['nextAttempt']=(datetime.datetime.fromisoformat(stamp)+datetime.timedelta(days=14)).isoformat(timespec='seconds')
        elif url in guarded and new['result']!='deferred':records[url].pop('holdReason',None)
        events[url]=status
        print(status,new['result'],url,flush=True)
    total=len(primary)
    read=sum(results[u]['result']=='ok' for u in primary)
    if not engine.collection_healthy(primary,due,results,last):
        raise RuntimeError('Systemic source-reader failure; keeping previous audit. Review workflow logs.')
    # Do not publish a spurious all-deferred audit; normal recurring checks have 7-day cadence.
    if not due:
        print('No sources due; keeping previous audit.')
        return
    report={'at':stamp,'read':read,'total':total,'events':{u:events[u] for u in sorted(primary)}}
    report['support']=supporting_sources(results)
    for url,doc in report['support'].items():
        last_doc=next((r['support'][url] for r in prev['runs'] if r.get('support',{}).get(url,{}).get('digest')),None)
        if last_doc and last_doc['url']==doc['url'] and doc['digest'] and last_doc['digest']!=doc['digest']:
            doc['status']='supporting document changed'
    report['results']={u:records[u]['result'] for u in sorted(primary)}
    report['diffs']={k:{field:records[k][field] for field in ('added','removed')} for k in primary if events[k]=='changed'}
    monitor=engine.report(facilities,records,prev.get('monitor',{}),stamp,events)
    monitor['dueRequests']=len(due)
    monitor['heldRequests']=len(postponed)+monitor['summary']['hostRateLimited']+monitor['summary']['hostBudgetSkipped']
    report['monitorSummary']=monitor['summary']
    payload={'sources':{u:records[u] for u in sorted(primary)},'supplementarySources':{u:records[u] for u in sorted(set(records)-primary)},'monitor':monitor,'runs':[report]+prev['runs'][:51]}
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(payload,indent=2)+'\n')
    temp.replace(path)
    if 'GITHUB_STEP_SUMMARY' in os.environ:
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as out:
            print(f'### {read}/{total} primary sources readable\n\nFacility evidence: {monitor["summary"]["coverage"]}\n\nDeferred: {monitor["summary"]["deferred"]}; alerts: {len(monitor["alerts"])}',file=out)
if __name__=='__main__':
    main()
