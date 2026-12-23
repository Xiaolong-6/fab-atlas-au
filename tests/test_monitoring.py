import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from monitoring import engine
from monitoring.reader import audit, validate, supporting_sources, compare

class MonitorTests(TestCase):
    def test_registry(self):
        facilities=json.loads(Path('data/facilities.json').read_text())
        engine.validate_registry(facilities)
        self.assertEqual({c["facilityId"] for c in engine.registry()},{f["id"] for f in facilities})
    def test_shared_contracts_are_independent(self):
        url='https://anff-qld.org.au/instrument/'
        text='Instrument list and contacts make and model campus Long Pocket NT1100. Make and model campus St Lucia. '
        result=validate(url,text*3)
        self.assertEqual(result['result'],'ok')
        ids=result['contractMatches']
        self.assertFalse(any(x.startswith('anff-queensland-st-lucia:') for x in ids))
        self.assertTrue(any(x.startswith('anff-queensland-long-pocket:') for x in ids))
        self.assertFalse(any(x.startswith('queensland-microtechnology-facility:') for x in ids))
    def test_challenge_detection_and_redaction(self):
        from monitoring.reader import challenge_url,safe_final,parse
        url='https://example.org/.well-known/captcha/?secret=abc'
        self.assertTrue(challenge_url(url))
        self.assertEqual(safe_final(url,'https://example.org/fab'),'https://example.org/.well-known/captcha/')
        self.assertEqual(parse('<script src="/challenge-platform/x"></script>')['result'],'access check')
    def test_denial_no_browser_or_retry(self):
        for result in ('HTTP 403','HTTP 401','HTTP 429','access check'):
            with patch('monitoring.reader.fetch',return_value={'result':result}) as fetch, patch('monitoring.reader.render_group') as render, patch('monitoring.reader.transport_retry') as retry:
                self.assertEqual(audit(['https://example.org/page'])['https://example.org/page']['result'],result)
                fetch.assert_called_once(); render.assert_not_called(); retry.assert_not_called()
    def test_rate_limit_stops_host_queue(self):
        with patch('monitoring.reader.fetch',return_value={'result':'HTTP 429','http':429,'retryAfter':'3600'}) as fetch:
            result=audit(['https://example.org/a','https://example.org/b'])
        fetch.assert_called_once()
        self.assertEqual(result['https://example.org/b']['result'],'host rate limited')
    def test_browser_rate_limit_suppresses_transport_retry(self):
        urls=['https://anff.org.au/a','https://anff.org.au/b']
        with patch('monitoring.reader.render_group',return_value=iter([(urls[0],{'result':'ERR_HTTP2_PROTOCOL_ERROR'}),(urls[1],{'result':'HTTP 429','http':429})])),patch('monitoring.reader.transport_retry') as retry:
            result=audit(urls)
        self.assertEqual(result[urls[0]]['result'],'ERR_HTTP2_PROTOCOL_ERROR')
        retry.assert_not_called()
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
        deferred_success={'result':'deferred','digest':'abc','terms':[],'lastFailure':None}
        self.assertEqual(compare(deferred_success,{'result':'ok','digest':'abc','terms':[]},stamp)[1],'unchanged')
    def test_legacy_shared_support_independent(self):
        shared='https://example.org/shared'
        support={'a':(shared,'A',['alpha']),'b':(shared,'B',['beta'])}
        with patch('monitoring.reader.SUPPORT',support),patch('monitoring.reader.RELATED',{}):
            result=validate(shared,'alpha specific details about researchers and facilities '*10)
            r=supporting_sources({'a':{'result':'HTTP 403'},'b':{'result':'HTTP 403'},shared:result})
        self.assertEqual(r['a']['status'],'readable')
        self.assertEqual(r['b']['status'],'content unconfirmed')
    def test_coverage_never_counts_stale_data(self):
        f=json.loads(Path('data/facilities.json').read_text())
        readings={c['url']:{'result':'deferred','contractMatches':[c['id']],'read':'2026-12-12T00:00:00+00:00','lastFailure':'HTTP 403'} for c in engine.registry()}
        readings.update({u:readings.get(u,{'result':'deferred'}) for r in f for u in r['sources']})
        report=engine.report(f,readings,{},'2026-12-19T00:00:00+00:00',{u:'deferred' for u in readings})
        self.assertEqual(report['summary']['coverage'],{'unverified':len(f)})
    def test_systemic_outage_guard(self):
        urls={str(n) for n in range(50)}
        prior={u:{'result':'ok'} for u in urls}
        results={u:{'result':'TimeoutError'} for u in urls}
        self.assertFalse(engine.collection_healthy(urls,urls,results,prior))
        self.assertTrue(engine.collection_healthy(urls,{'1'},results,prior))
        results.update({str(n):{'result':'ok'} for n in range(26)})
        self.assertTrue(engine.collection_healthy(urls,urls,results,prior))
    def test_review_queue_persists_content_changes(self):
        a={'type':'source changed','severity':'review','url':'https://example.org/a'}
        queue=engine.review_queue([a],{}, {a['url']:{'digest':'x'}}, '1')
        self.assertEqual(len(queue),1)
        next_queue=engine.review_queue([],{'reviewQueue':queue},{},'2')
        self.assertEqual(next_queue,queue)
    def test_pdf_page_ocr(self):
        import subprocess
        from monitoring.reader import parse_pdf
        def proc(cmd,**kwargs):
            if cmd[0]=='pdftotext':
                self.assertEqual(cmd[1:5],['-f','2','-l','2'])
                return subprocess.CompletedProcess(cmd,0,stdout=b'')
            if cmd[0]=='pdftoppm':
                Path(cmd[-1]+'-2.png').touch()
                return subprocess.CompletedProcess(cmd,0)
            return subprocess.CompletedProcess(cmd,0,stdout=b'Campus map directory and research facility information. '*10)
        with patch('monitoring.reader.shutil.which',return_value='/usr/bin/tool'),patch('monitoring.reader.subprocess.run',side_effect=proc):
            result=parse_pdf('https://example.org/map.pdf#page=2',b'%PDF-1.6',200)
        self.assertEqual(result['method'],'pdf-ocr-page')
        self.assertEqual(result['result'],'ok')

    def test_end_to_end_candidate_schedule(self):
        import contextlib
        import hashlib
        import io
        import os
        import tempfile
        from monitoring.reader import main, SUPPORT, RELATED
        from monitoring.verify import verify
        cwd=Path.cwd()
        facilities=json.loads((cwd/'data/facilities.json').read_text())
        primary={u for f in facilities for u in f['sources']}
        urls=primary|engine.citation_urls()|set(engine.by_url())|{v[0] for v in (SUPPORT|RELATED).values()}
        deny=sorted(primary)[0]
        def mocked(only):
            assert set(only)==urls
            return {u:({'result':'HTTP 403','http':403} if u==deny else {'result':'ok','http':200,
                'digest':hashlib.sha256(u.encode()).hexdigest(),'terms':[],'method':'html',
                'contractMatches':[c['id'] for c in engine.by_url().get(u,[])],'supportMatches':[]})
                for u in only}
        with tempfile.TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp)
                Path('data').mkdir(exist_ok=True)
                Path('data/facilities.json').write_text(json.dumps(facilities))
                Path('data/audit.json').write_text(json.dumps({'sources':{},'runs':[]}))
                with patch('monitoring.reader.collect',side_effect=mocked),contextlib.redirect_stdout(io.StringIO()),patch.dict(os.environ,{},clear=True):
                    main()
                snapshot=Path('data/audit.json').read_text()
                data=json.loads(snapshot)
                with contextlib.redirect_stdout(io.StringIO()):
                    verify(data,facilities)
                self.assertEqual(data['sources'][deny]['failuresConsecutive'],1)
                self.assertEqual(data['runs'][0]['read'],len(primary)-1)
                self.assertEqual(len(data['monitor']['facilities']),len(facilities))
                with patch('monitoring.reader.collect',return_value={}) as collect,contextlib.redirect_stdout(io.StringIO()),patch.dict(os.environ,{},clear=True):
                    main()
                collect.assert_called_once_with(set())
                self.assertEqual(Path('data/audit.json').read_text(),snapshot)
            finally:
                os.chdir(cwd)
