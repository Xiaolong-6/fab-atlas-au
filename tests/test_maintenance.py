import copy,json,unittest
from datetime import datetime,timezone,timedelta
from pathlib import Path
from unittest.mock import patch
from collections import Counter
from maintenance import discovery,state,issues
from maintenance.verify import verify

URL='https://example.org'
POLICY=dict(state.POLICY,maxRequests=5,maxHostRequests=4,maxSeconds=50)
NOW='2026-12-19T15:00:00+00:00'

class MaintenanceTests(unittest.TestCase):
    def crawler(self,replies,policy=POLICY,held=None):
        calls=[]
        def fetch(url,limit):
            calls.append(url)
            return replies.get(url,discovery.Reply('HTTP 404',http=404))
        return discovery.Crawler(policy,held or {},request=fetch,sleep=lambda _:None),calls

    def test_exact_origin_only(self):
        for url in ('http://example.org/a','https://evil.org/a','https://example.org:443/a','https://user@example.org/a','https://127.0.0.1/a','https://example.org/a?tracking=x','https://example.org/a#page=1','https://example.org/login','https://example.org/captcha/x'):
            self.assertIsNone(discovery.safe_link(URL,url,{'example.org'}),url)
        self.assertEqual(discovery.safe_link(URL+'/old','/facility',{'example.org'}),URL+'/facility')

    def test_robots_disallows(self):
        c,calls=self.crawler({URL+'/robots.txt':discovery.Reply('ok','User-agent: *\nDisallow: /hidden','text/plain',200)})
        self.assertEqual(c.get(URL+'/hidden/page').status,'robots unavailable or disallowed')
        self.assertEqual(calls,[URL+'/robots.txt'])

    def test_robots_unavailable_fail_closed(self):
        c,calls=self.crawler({URL+'/robots.txt':discovery.Reply('HTTP 503',http=503)})
        self.assertEqual(c.get(URL+'/facility').status,'robots unavailable or disallowed')
        self.assertEqual(calls,[URL+'/robots.txt'])

    def test_robot_rate_conservative(self):
        c,calls=self.crawler({URL+'/robots.txt':discovery.Reply('ok','User-agent: *\nCrawl-delay: 15','text/plain',200)})
        c.get(URL+'/facility')
        self.assertEqual(calls,[URL+'/robots.txt'])

    def test_explicit_429_halts_host_and_retains_retry_after(self):
        c,calls=self.crawler({URL+'/a':discovery.Reply('HTTP 429',http=429,retry_after='2592000')})
        self.assertEqual(c.get(URL+'/a').status,'HTTP 429')
        c.get(URL+'/b')
        self.assertEqual(calls,[URL+'/robots.txt',URL+'/a'])
        self.assertGreater(datetime.fromisoformat(c.holds['example.org']['until']),datetime.now(timezone.utc)+timedelta(days=29))

    def test_held_host_no_request(self):
        c,calls=self.crawler({},held={'example.org':'HTTP 403'})
        c.get(URL+'/a')
        self.assertFalse(calls)

    def test_budget_and_cache(self):
        c,calls=self.crawler({URL+'/a':discovery.Reply('ok','some text','text/plain',200)},dict(POLICY,maxRequests=2))
        c.get(URL+'/a');c.get(URL+'/a');c.get(URL+'/b')
        self.assertEqual(calls,[URL+'/robots.txt',URL+'/a'])

    def test_challenge_body_blocks(self):
        c,calls=self.crawler({URL+'/a':discovery.Reply('ok','<h1>Verify you are human</h1>','text/html',200)})
        self.assertEqual(c.get(URL+'/a').status,'access check')
        c.get(URL+'/next');self.assertEqual(len(calls),2)

    def test_sitemap_index_bounded_and_no_external_host(self):
        c,_=self.crawler({
            URL+'/robots.txt':discovery.Reply('ok','User-agent: *\nAllow: /\nSitemap: '+URL+'/sitemap.xml','text/plain',200),
            URL+'/sitemap.xml':discovery.Reply('ok','<sitemapindex><sitemap><loc>'+URL+'/page-sitemap.xml</loc></sitemap></sitemapindex>','application/xml',200),
            URL+'/page-sitemap.xml':discovery.Reply('ok','<urlset><url><loc>'+URL+'/facility</loc></url><url><loc>https://evil.org/x</loc></url></urlset>','application/xml',200)})
        self.assertEqual(c.sitemap('example.org'),[URL+'/facility'])
        self.assertEqual(discovery.xml_links('<!DOCTYPE a [<!ENTITY x SYSTEM "file:///etc/passwd">]><urlset/>'),(None,[]))

    def test_link_match_is_not_evidence(self):
        html='<a href="/candidate">Exact fabrication name</a><a href="https://evil.org/">Exact fabrication name</a>'
        self.assertEqual(discovery.discover_links(URL,html,{'example.org'}),[(URL+'/candidate','Exact fabrication name')])
        text='<main>'+'Exact facility name device fabrication and special process. '*8+'</main>'
        c,_=self.crawler({URL+'/candidate':discovery.Reply('ok',text,'text/html',200)})
        rule={'id':'r','anchors':[['exact facility name'],['special process']]}
        result=c.check_candidate(URL+'/candidate',[rule,{'id':'other','anchors':[['unrelated site']]}])
        self.assertEqual(result['matchedContracts'],['r'])
        self.assertEqual(result['result'],'anchor-matched proposal')

    def test_page_scope_and_no_reclassification(self):
        audit=json.loads(Path('data/audit.json').read_text()); f=json.loads(Path('data/facilities.json').read_text())
        old=copy.deepcopy(audit)
        s=state.build(audit,f,{},NOW)
        verify(s,audit,f)
        self.assertEqual(audit,old)
        self.assertEqual(s['summary']['sourceTasks'],sum(bool(state.problem(x)) for x in audit['sources'].values()))
        self.assertTrue(all(c['result']!='anchor-matched proposal' for c in s['candidates'] if 'page/query-scoped' in c['method']))

    def test_expired_discovery_hold(self):
        audit={'sources':{},'supplementarySources':{}}
        old={'discoveryHolds':{'a.example.org':{'reason':'HTTP 429','until':'2027-01-19T00:00:00+00:00'},'b.example.org':{'reason':'HTTP 403','until':'2026-12-10T00:00:00+00:00'}}}
        self.assertEqual(state.blocked_hosts(audit,NOW,old),{'a.example.org':'HTTP 429'})

    def test_persistent_source_queue_uses_first_seen_and_next_date(self):
        a=json.loads(Path('data/audit.json').read_text());f=json.loads(Path('data/facilities.json').read_text())
        first=state.build(a,f,{},NOW)
        second=state.build(a,f,first,'2026-12-26T15:00:00+00:00')
        self.assertEqual(first['sourceQueue'],second['sourceQueue'])
        self.assertEqual([x['firstSeen'] for x in first['tasks']],[x['firstSeen'] for x in second['tasks']])

    def issue_report(self):
        return {'summary':{'facilityTasks':1,'countedTasks':1,'coverageTasks':1,'countedCoverageTasks':1,'sourceTasks':2,'sourceResultCounts':{'HTTP 403':2},'proposals':0,'pendingReview':0,'newFabLeads':0},'tasks':[{'facilityId':'abc','name':'Fab A','priority':0,'effectiveStatus':'unverified','reason':'coverage gap','lastAction':None}],'candidates':[]}
    def issue(self,body=None,state='open',author=issues.BOT,n=7):
        return dict(number=n,title=issues.TITLE,body=body or issues.body(self.issue_report()),state=state,user={'login':author})
    def test_issue_create_no_write_in_planning(self):
        action,num,_=issues.plan(self.issue_report(),[])
        self.assertEqual((action,num),('create',None))
    def test_issue_same_body_idempotent(self):
        self.assertEqual(issues.plan(self.issue_report(),[self.issue()])[:2],('noop',7))
    def test_issue_changed_reopens_only_when_needed(self):
        r=self.issue_report();r['tasks'][0]['lastAction']='no eligible readable seed'
        self.assertEqual(issues.plan(r,[self.issue(state='closed')])[:2],('reopen',7))
        self.assertEqual(issues.plan(self.issue_report(),[self.issue(state='closed')])[:2],('noop',7))
    def test_issue_never_edits_human_issue_or_pr(self):
        self.assertEqual(issues.plan(self.issue_report(),[self.issue(author='someone')])[0],'create')
        item=self.issue();item['pull_request']={}
        # A PR with an empty pull_request object still needs to be excluded.
        self.assertEqual(issues.plan(self.issue_report(),[item])[0],'create')
    def test_issue_duplicate_refuses(self):
        with self.assertRaises(RuntimeError):issues.plan(self.issue_report(),[self.issue(),self.issue(n=8)])
    def test_issue_can_close_only_its_own_when_resolved(self):
        r=self.issue_report()
        for k in ('facilityTasks','countedTasks','coverageTasks','countedCoverageTasks','sourceTasks','proposals','pendingReview','newFabLeads'):r['summary'][k]=0
        r['summary']['sourceResultCounts']={};r['tasks']=[]
        self.assertEqual(issues.plan(r,[self.issue()])[:2],('close',7))

if __name__=='__main__':unittest.main()
