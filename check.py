"""Weekly source audit. Persist fingerprints and terms, never external page HTML."""
import shutil, subprocess, tempfile
import concurrent.futures, datetime, hashlib, json, os, re, time
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urlsplit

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
    'inductions-and-training': ('access and training','griffith','st lucia'),
    'deposition': ('deposition','sic','specifications'),
    'device-testing': ('semiprobe','qex7','wire bonder','specifications'),
    'etching': ('multiplex','prog 200','specifications'),
    'imaging-surface-characterisation': ('microscope','afm','material systems'),
    'lithography': ('lithography','heidelberg','photolithography'),
    'synthesis': ('synthesis','thermal processor','specifications'),
    'instrument': ('instrument list and contacts','make and model','campus','st lucia'),
}

def validate(url,html):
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
            if body.count('make and model')<2 or not any(m in body for m in ('nt1100','cary 630','1260 infinity','cypher afm')):
                return {'result':'instrument rows absent'}
    if urlsplit(url).hostname in GOV_HOSTS:
        signals=GOV_EVIDENCE.get(urlsplit(url).path.rstrip('/').split('/')[-1],())
    if not all(s in body for s in signals):
        return {'result':'expected content absent'}
    return result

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
            for url in urls:
                page=ctx.new_page()
                result={'result':'render timeout'}
                try:
                    response=page.goto(url,wait_until='commit',timeout=32000)
                    status=response.status if response else None
                    if status and status>=400:
                        result={'result':f'HTTP {status}','http':status}
                    else:
                        end=time.monotonic()+(28 if urlsplit(url).hostname in ("anff.org.au","anff-qld.org.au") else 15)
                        stable=None
                        while time.monotonic()<end:
                            page.wait_for_timeout(1000)
                            try:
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
                except Exception as exc:
                    reason=re.search(r'net::(ERR_[A-Z0-9_]+)',str(exc))
                    result={'result':reason[1] if reason else 'browser '+type(exc).__name__}
                finally:
                    page.close()
                if result['result']=='unreadable' and result.get('http')==200:
                    result={**render_page(url),'http':200}
                print('Browser',url,result['result'],flush=True)
                yield url,result
                time.sleep(2 if urlsplit(url).hostname=='anff-qld.org.au' else 1)
        finally:
            browser.close()

def parse_pdf(url,data,status):
    if len(data)>64000000:
        return {'result':'PDF over 64 MB'}
    if not data.startswith(b'%PDF'):
        return {'result':'non-PDF response','http':status}
    proc=subprocess.run(['pdftotext','-','-'],input=data,capture_output=True,timeout=40,check=True)
    body=' '.join(proc.stdout.decode('utf8','replace').lower().split())
    if len(body)<120:
        return {'result':'no readable PDF text'}
    if 'aipp-summary.pdf' in url and ('semiconductor' not in body or 'toowoomba' not in body):
        return {'result':'project PDF needs review'}
    return dict(result='ok',http=status,digest=hashlib.sha256(body.encode()).hexdigest(),
                terms=sorted(k for k,v in patterns.items() if v.search(body)))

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
    host=urlsplit(url).hostname
    if host not in GOV_HOSTS or previous.get('http') is not None or previous['result'] not in (
        'ERR_HTTP2_PROTOCOL_ERROR','TimeoutError','browser TimeoutError','ERR_TIMED_OUT'):
        return previous
    pdf=urlsplit(url).path.endswith('.pdf')
    limit=64000000 if pdf else 5000000
    try:
        with tempfile.TemporaryDirectory() as work:
            dest=Path(work)/'response'
            cmd=['curl','-q','--http1.1','--proto','=https','--silent','--show-error',
                 '--connect-timeout','12','--max-time','35','--max-filesize',str(limit),
                 '--compressed','--user-agent','FabAtlasAU/1.0 (+https://github.com/Xiaolong-6/fab-atlas-au)',
                 '--output',str(dest),'--write-out','%{http_code} %{content_type}',url]
            p=subprocess.run(cmd,capture_output=True,timeout=40)
            if p.returncode:
                return {**previous,'retry':'curl '+str(p.returncode)}
            code,_,kind=p.stdout.decode('ascii','replace').partition(' ')
            if code!='200':
                return {'result':'HTTP '+code,'http':int(code)}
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

def fetch(url):
    try:
        req = Request(url,headers={'User-Agent':'FabAtlasAU/1.0 (+https://github.com/Xiaolong-6/fab-atlas-au)'})
        pdf=urlsplit(url).path.lower().endswith(('.pdf','/download'))
        with urlopen(req, timeout=50 if pdf else 24) as res:
            if pdf or res.headers.get_content_type()=='application/pdf':
                import subprocess
                data=res.read(64000001)
                return parse_pdf(url,data,res.status)
            if res.headers.get_content_type() not in ('text/html','application/xhtml+xml'):
                return {'result':'unsupported format'}
            raw=res.read(5000001)
            if len(raw)>5000000:
                return {'result':'oversize'}
            result=validate(url,raw.decode(res.headers.get_content_charset() or 'utf8','replace'))
            return {**result,'http':res.status}
    except HTTPError as err:
        return {'result':'HTTP '+str(err.code),'http':err.code}
    except Exception as err:
        return {'result':type(err).__name__}

def audit(group):
    output={}
    browser_urls=[]
    for url in group:
        if urlsplit(url).hostname in ('anff.org.au','anff-qld.org.au','silanna.com','amio.net.au','dtb.solutions','www.industry.gov.au','www.nzea.gov.au') and not urlsplit(url).path.endswith('.pdf'):
            browser_urls.append(url)
            continue
        if output:
            time.sleep(1)
        result=fetch(url)
        if urlsplit(url).hostname not in GOV_HOSTS and result['result']!='ok' and result.get('http') in (None,500,502,503,504):
            time.sleep(2)
            result=fetch(url)
        print(url,result['result'],flush=True)
        output[url]=result
        if not urlsplit(url).path.lower().endswith(('.pdf','/download')) and (
            result['result'] in ('unreadable','expected content absent','instrument rows absent','TimeoutError','HTTP 403')
        ):
            browser_urls.append(url)
    if browser_urls:
        try:
            for link,doc in render_group(browser_urls):
                output[link]=doc
        except Exception as error:
            print('Browser unavailable:',str(error)[:350],flush=True)
        for url in browser_urls:
            if url not in output:
                output[url]=fetch(url)
    for url,doc in output.items():
        retry=transport_retry(url,doc)
        if retry is not doc:
            print('Transport retry',url,retry['result'],retry.get('retry',''),flush=True)
            output[url]=retry
            time.sleep(1)
    return output

def compare(old,new,stamp):
    record={**old,'checked':stamp,'result':new['result'],'http':new.get('http')}
    if new['result']!='ok':
        return record,'missing' if new.get('http') in (404,410) else 'unconfirmed'
    changed=old.get('digest')!=new['digest']
    status='baseline' if not old.get('digest') else 'changed' if changed else 'restored' if old.get('result')!='ok' else 'unchanged'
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

def support_attempt(item):
    url,(link,label,signal)=item
    try:
        if urlsplit(link).path.endswith('.pdf'):
            import subprocess
            req=Request(link,headers={'User-Agent':'FabAtlasAU/1.0 (+https://github.com/Xiaolong-6/fab-atlas-au)'})
            with urlopen(req,timeout=22) as response:
                data=response.read(64000001)
            if not data.startswith(b'%PDF') or len(data)>64000000:
                raise ValueError('Not a PDF')
            proc=subprocess.run(['pdftotext','-','-'],input=data,
                                capture_output=True,timeout=40,check=True)
            plain=' '.join(proc.stdout.decode('utf8','replace').lower().split())
            valid=all(t in plain for t in signal) if isinstance(signal,list) else signal in plain
            digest=hashlib.sha256(plain.encode()).hexdigest()
        else:
            req=Request(link,headers={'User-Agent':'FabAtlasAU/1.0 (+https://github.com/Xiaolong-6/fab-atlas-au)'})
            with urlopen(req,timeout=22) as response:
                html=response.read(5000000).decode('utf8','replace')
            parser=Text()
            parser.feed(html)
            plain=' '.join(' '.join(parser.parts).lower().split())
            required=signal if isinstance(signal,list) else [signal,'csiro' if 'arena.gov.au' in link else 'microscopy']
            valid=parse(html)['result']=='ok' and all(t in plain for t in required)
            digest=hashlib.sha256(plain.encode()).hexdigest()
        status='readable' if valid else 'content unconfirmed'
    except HTTPError as exc:
        status=f'HTTP {exc.code}'
    except Exception as exc:
        status=type(exc).__name__
    print('Supporting document',link,status,flush=True)
    return url,dict(url=link,label=label,status=status,digest=digest if status=='readable' else None)

def support_check(item):
    url,record=support_attempt(item)
    if record['status']!='readable' and 'science.qld.gov.au' in record['url']:
        secondary=('https://cmm.centre.uq.edu.au/article/2019/03/qut-and-uq-join-forces-optimise-research-efforts',
                   'University of Queensland · CARF and CMM collaboration (2019)','central analytical research facility')
        _,other=support_attempt((url,secondary))
        if other['status']=='readable':
            record=other
    return url,record

def supporting_sources(results):
    docs={}
    requests={}
    for url,(link,label,terms) in {**SUPPORT,**RELATED}.items():
        if url not in results or results[url]['result']=='ok':
            continue
        if not terms:
            item=results.get(link,{})
            if item.get('result')=='ok':
                docs[url]=dict(url=link,label=label,status='readable',digest=item['digest'])
            continue
        requests.setdefault(link,[]).append((url,(link,label,terms)))
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for first,doc in pool.map(support_check,[group[0] for group in requests.values()]):
            link=({**SUPPORT,**RELATED})[first][0]
            for url,_ in requests[link]:
                docs[url]=dict(doc)
    return docs

def collect(only=None):
    facilities=json.loads(Path('facilities.json').read_text())
    groups={}
    for row in facilities:
        for url in row['sources']:
            if only is not None and url not in only:
                continue
            parsed=urlsplit(url)
            assert parsed.scheme=='https' and parsed.hostname
            groups.setdefault(parsed.hostname,set()).add(url)
    results={}
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        for batch in pool.map(audit,[sorted(group) for group in sorted(groups.values(),key=len,reverse=True)]):
            results.update(batch)
    # Retry only temporary failures after other hosts finish. Never retry a denial.
    for host in ('anff-qld.org.au','silanna.com','amio.net.au','dtb.solutions'):
        for url in sorted(groups.get(host,())):
            if results[url]['result'] in ('render timeout','browser TimeoutError','unreadable','render failed','browser Error','instrument rows absent','expected content absent'):
                retry=fetch(url)
                print('Recheck',url,retry['result'],flush=True)
                if retry['result']=='ok':
                    results[url]=retry
                time.sleep(2)
    return results

def compare_runners(results,second):
    # Compare only the same source URL, never a supporting page.
    comparisons={}
    for url,other in second.items():
        if url not in results:
            continue
        first=results[url]
        comparisons[url]={'ubuntu':first['result'],'macos':other['result']}
        if first['result']!='ok' and other['result']=='ok':
            if (other.get('http')==200 and re.fullmatch('[a-f0-9]{64}',other.get('digest',''))
                and isinstance(other.get('terms'),list) and set(other['terms'])<=set(terms)):
                results[url]=other
                comparisons[url]['used']='macos'
    return comparisons

def main():
    path=Path('audit.json')
    prev=json.loads(path.read_text())
    stamp=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
    if os.environ.get('FAB_RECHECK')=='1':
        failed={url for url,status in prev['runs'][0]['results'].items() if status!='ok'}
        Path('secondary.json').write_text(json.dumps(collect(failed)))
        return
    snapshot=Path('primary.json')
    if os.environ.get('FAB_FINALIZE')=='1':
        snapshot_data=json.loads(snapshot.read_text())
        results=snapshot_data['results']
        stamp=snapshot_data['at']
    else:
        results=collect()
    if os.environ.get('FAB_COLLECT_ONLY')=='1':
        Path('primary.json').write_text(json.dumps({'at':stamp,'results':results}))
        return
    comparisons={}
    if os.environ.get('FAB_FINALIZE')=='1' and Path('secondary.json').exists():
        comparisons=compare_runners(results,json.loads(Path('secondary.json').read_text()))
    records,events={},{}
    for url,new in sorted(results.items()):
        records[url],status=compare(prev['sources'].get(url,{}),new,stamp)
        events[url]=status
        print(status,new['result'],url,flush=True)
    total=len(results)
    read=sum(r['result']=='ok' for r in results.values())
    if not read:
        raise RuntimeError('No readable sources. Keeping previous audit.')
    report={'at':stamp,'read':read,'total':total,'events':events}
    if comparisons:
        report['runnerChecks']=comparisons
    report['support']=supporting_sources(results)
    for url,doc in report['support'].items():
        last=next((r['support'][url] for r in prev['runs'] if r.get('support',{}).get(url,{}).get('digest')),None)
        if last and last['url']==doc['url'] and doc['digest'] and last['digest']!=doc['digest']:
            doc['status']='supporting document changed'
    report['results']={k:v['result'] for k,v in results.items()}
    report['diffs']={k:{field:records[k][field] for field in ('added','removed')} for k in events if events[k]=='changed'}
    path.write_text(json.dumps({'sources':records,'runs':[report]+prev['runs'][:51]},indent=2)+'\n')
    if 'GITHUB_STEP_SUMMARY' in os.environ:
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as out:
            print(f'### {read}/{total} sources readable\n\nSource | Check | Result\n---|---|---',file=out)
            for url,status in events.items():
                print(url,status,results[url]['result'],sep=' | ',file=out)
if __name__=='__main__':
    main()
