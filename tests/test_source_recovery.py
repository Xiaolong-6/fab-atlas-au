import copy
import hashlib
import json
from pathlib import Path
from datetime import datetime, timedelta
from unittest import TestCase
from unittest.mock import patch, Mock
from monitoring import engine
from monitoring.refresh import plan, merge, read_host, MAX_ENDPOINTS, MAX_PER_HOST
from urllib.error import HTTPError
from urllib.request import Request
from monitoring.reader import PublicRedirect

class RecoveryTests(TestCase):
    def setUp(self):
        self.data=json.loads(Path('data/audit.json').read_text())
        self.facilities=json.loads(Path('data/facilities.json').read_text())
        self.stamp=(datetime.fromisoformat(self.data['monitor']['at'])+timedelta(seconds=10)).isoformat()
    def test_select_pending_and_due_failures_not_denials(self):
        urls=['https://example.org/'+str(k) for k in range(10)]
        d={'sources':{u:{'result':'not yet checked'} for u in urls},'monitor':{'facilities':[]}}
        d['sources'][urls[0]]={'result':'HTTP 403','nextAttempt':'2026-12-19T00:00:00+00:00'}
        d['sources'][urls[1]]={'result':'TimeoutError','nextAttempt':'2027-01-02T00:00:00+00:00'}
        d['sources'][urls[2]]={'result':'ok'}
        selected=plan(d,'2026-12-20T08:30:00+00:00')
        self.assertEqual(len(selected['example.org']),MAX_PER_HOST)
        self.assertTrue(set(selected['example.org']).isdisjoint(urls[:3]))
        self.assertLessEqual(sum(map(len,selected.values())),MAX_ENDPOINTS)
    def test_robots_failure_no_page_request(self):
        with patch('monitoring.refresh.Crawler') as c,patch('monitoring.reader.fetch') as f:
            c.return_value.rules.return_value=None;c.return_value.blocked={}
            r=read_host('example.org',['https://example.org/a'],{})
            self.assertIn('held',r['https://example.org/a']);f.assert_not_called()
    def test_origin_denial_stops_queue(self):
        with patch('monitoring.refresh.Crawler') as c,patch('monitoring.reader.fetch',return_value={'result':'HTTP 403','http':403}) as f,patch('monitoring.refresh.time.sleep'):
            c.return_value.rules.return_value=Mock(can_fetch=Mock(return_value=True));c.return_value.blocked={}
            r=read_host('example.org',['https://example.org/a','https://example.org/b'],{})
            self.assertEqual(r['https://example.org/b']['held'],'HTTP 403');f.assert_called_once()
    def test_redirect_must_be_allowed(self):
        req=Request('https://example.org/old')
        with self.assertRaises(HTTPError):
            PublicRedirect(lambda url:False).redirect_request(req,None,301,'',{},'https://example.org/new')
    def test_retains_observations_and_counts_attempted_only(self):
        good=next(u for u,r in self.data['sources'].items() if r['result']=='ok')
        bad,held=[u for u in self.data['sources'] if u!=good][:2]
        for u in (bad,held): self.data['sources'][u]={'result':'not yet checked','lastAttempt':None}
        self.data['runs'][0]['read']=sum(r['result']=='ok' for r in self.data['sources'].values())
        body={'result':'ok','http':200,'digest':hashlib.sha256(b'new').hexdigest(),'terms':[],'contractMatches':[],'method':'html'}
        original=copy.deepcopy(self.data)
        output=merge(self.data,self.facilities,{bad:{'reading':body,'at':self.stamp},held:{'held':'robots unavailable or disallowed','at':self.stamp}},self.stamp)
        self.assertEqual(output['sources'][good],original['sources'][good])
        self.assertEqual(output['sources'][held].get('lastAttempt'),original['sources'][held].get('lastAttempt'))
        self.assertEqual(output['sources'][held]['result'],'not yet checked')
        self.assertEqual(output['runs'][0]['total'],original['runs'][0]['total'])
        self.assertEqual(output['runs'][0]['read'],original['runs'][0]['read']+1)
        self.assertEqual(output['monitor']['recovery']['primaryAfter'],output['runs'][0]['read'])
    def test_rolling_recent_match_expires(self):
        records={**self.data['sources'],**self.data['supplementarySources']}
        later=(datetime.fromisoformat(self.data['monitor']['at'])+timedelta(days=9)).isoformat()
        r=engine.report(self.facilities,records,self.data['monitor'],later,{u:'retained' for u in records})
        self.assertEqual(r['summary']['recentCoverage'],{'unverified':len(self.facilities)})
