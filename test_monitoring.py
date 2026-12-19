import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from monitoring import engine
from check import audit, validate, supporting_sources, compare

class MonitorTests(TestCase):
    def test_registry(self):
        facilities=json.loads(Path('facilities.json').read_text())
        engine.validate_registry(facilities)
        self.assertEqual(len(facilities),89)
    def test_shared_contracts_are_independent(self):
        url='https://anff-qld.org.au/instrument/'
        text='Instrument list and contacts make and model campus St Lucia NT1100. Make and model campus St Lucia. '
        result=validate(url,text*3)
        self.assertEqual(result['result'],'ok')
        ids=result['contractMatches']
        self.assertTrue(any(x.startswith('anff-queensland-st-lucia:') for x in ids))
        self.assertFalse(any(x.startswith('anff-queensland-long-pocket:') for x in ids))
        self.assertFalse(any(x.startswith('queensland-microtechnology-facility:') for x in ids))
    def test_denial_no_browser_or_retry(self):
        for result in ('HTTP 403','HTTP 401','HTTP 429','access check'):
            with patch('check.fetch',return_value={'result':result}) as fetch, patch('check.render_group') as render, patch('check.transport_retry') as retry:
                self.assertEqual(audit(['https://example.org/page'])['https://example.org/page']['result'],result)
                fetch.assert_called_once(); render.assert_not_called(); retry.assert_not_called()
    def test_backoff_and_deferred(self):
        stamp='2026-12-19T14:00:00+00:00'
        old={'result':'ok','read':'2026-12-12','digest':'abc'}
        fail={'result':'HTTP 429','http':429,'retryAfter':'2592000'}
        schedule=engine.schedule(old,fail,stamp)
        self.assertFalse(engine.due(schedule,'2027-01-01T14:00:00+00:00'))
        self.assertTrue(engine.due(schedule,'2027-01-19T14:00:00+00:00'))
        existing={**old,**schedule}
        rec,event=compare(existing,{'result':'deferred'},stamp)
        self.assertEqual(event,'deferred'); self.assertEqual(rec['read'],old['read'])
        self.assertEqual(engine.schedule(existing,{'result':'deferred'},stamp),schedule)
    def test_legacy_shared_support_independent(self):
        shared='https://example.org/shared'
        support={'a':(shared,'A',['alpha']),'b':(shared,'B',['beta'])}
        with patch('check.SUPPORT',support),patch('check.RELATED',{}):
            result=validate(shared,'alpha specific details about researchers and facilities '*10)
            r=supporting_sources({'a':{'result':'HTTP 403'},'b':{'result':'HTTP 403'},shared:result})
        self.assertEqual(r['a']['status'],'readable')
        self.assertEqual(r['b']['status'],'content unconfirmed')
    def test_coverage_never_counts_stale_data(self):
        f=json.loads(Path('facilities.json').read_text())
        readings={c['url']:{'result':'deferred','contractMatches':[c['id']],'read':'2026-12-12'} for c in engine.registry()}
        readings.update({u:readings.get(u,{'result':'deferred'}) for r in f for u in r['sources']})
        report=engine.report(f,readings,{},'2026-12-19',{u:'deferred' for u in readings})
        self.assertEqual(report['summary']['coverage'],{'unverified':89})
    def test_pdf_page_ocr(self):
        import subprocess
        from check import parse_pdf
        def proc(cmd,**kwargs):
            if cmd[0]=='pdftotext':
                self.assertEqual(cmd[1:5],['-f','2','-l','2'])
                return subprocess.CompletedProcess(cmd,0,stdout=b'')
            if cmd[0]=='pdftoppm':
                Path(cmd[-1]+'-2.png').touch()
                return subprocess.CompletedProcess(cmd,0)
            return subprocess.CompletedProcess(cmd,0,stdout=b'Campus map directory and research facility information. '*10)
        with patch('check.shutil.which',return_value='/usr/bin/tool'),patch('check.subprocess.run',side_effect=proc):
            result=parse_pdf('https://example.org/map.pdf#page=2',b'%PDF-1.6',200)
        self.assertEqual(result['method'],'pdf-ocr-page')
        self.assertEqual(result['result'],'ok')
