"""Offline cross-cycle checks for the source queue, coverage and watchdog."""
import contextlib
import io
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from automation import health
from maintenance import state
from monitoring import engine, reader, refresh, verify

READ = '2026-12-19T13:00:00+00:00'
LATER = '2026-12-22T13:00:00+00:00'
EXPIRED = '2026-12-28T13:00:00+00:00'
URL = 'https://example.org/lab.pdf#page=3'
FACILITY = dict(id='sample', name='Sample', city='Sydney', stage='Existing', sources=[URL])
CONTRACT = dict(id='sample:1', facilityId='sample', url=URL, scope='facility', anchors=[['sample']])


def reading(at=READ):
    return dict(result='ok', read=at, checked=at, lastAttempt=at, digest='a'*64,
                terms=[], contractMatches=['sample:1'])


class SourceQueueTests(TestCase):
    def test_weekly_run_keeps_pending_and_retired_sources(self):
        facilities = json.loads(Path('data/facilities.json').read_text())
        primary = sorted({u for f in facilities for u in f['sources']})
        pending = primary[0]
        retired = 'https://example.org/retired'
        initial = dict(sources={pending:dict(result='not yet checked', lastAttempt=None,
            checked=None, holdReason='HTTP 403; no page request', nextAttempt='2100-01-01T00:00:00+00:00')},
            supplementarySources={retired:dict(result='HTTP 403', lastFailure='HTTP 403',
                http=403, lastAttempt=READ, nextAttempt=LATER)}, runs=[])

        def collect(urls):
            self.assertTrue({pending,retired}.isdisjoint(urls))
            return {u:dict(result='ok', http=200, digest='a'*64, terms=[],
                contractMatches=[c['id'] for c in engine.by_url().get(u,[])]) for u in urls}

        with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp), \
                patch.object(reader,'collect',side_effect=collect), \
                patch.dict(os.environ,{},clear=True), contextlib.redirect_stdout(io.StringIO()):
            Path('data').mkdir()
            Path('data/facilities.json').write_text(json.dumps(facilities))
            Path('data/audit.json').write_text(json.dumps(initial))
            reader.main()
            result = json.loads(Path('data/audit.json').read_text())
            verify.verify(result,facilities)
        self.assertEqual(result['runs'][0]['events'][pending],'deferred')
        self.assertEqual(result['sources'][pending],initial['sources'][pending])
        self.assertEqual(result['supplementarySources'][retired],
                         {**initial['supplementarySources'][retired],'retired':True})
        tasks = state.queues(result,facilities,{},LATER)[1]
        self.assertEqual([(t['url'],t['result']) for t in tasks],[(pending,'not yet checked')])
        self.assertNotIn(retired,[u for batch in refresh.plan(result,EXPIRED).values() for u in batch])

    def test_legacy_deferrals_preserve_prior_failures_and_unread_work(self):
        self.assertEqual(state.problem({'result':'deferred'}),'not yet checked')
        self.assertEqual(state.problem(dict(result='deferred',lastFailure='HTTP 403')),'HTTP 403')
        self.assertIsNone(state.problem(dict(result='deferred',read=READ)))

    @patch.object(engine,'registry',return_value=[CONTRACT])
    @patch.object(engine,'by_url',return_value={URL:[CONTRACT]})
    def test_fresh_deferral_keeps_coverage_until_expiry(self,_by_url,_registry):
        def report(record,previous,at):
            return engine.report([FACILITY],{URL:record},previous,at,{URL:'retained'})
        original=report(reading(),{},READ)
        deferred,_=reader.compare(reading(),{'result':'deferred'},LATER)
        current=report(deferred,original,LATER)
        self.assertEqual(deferred['checked'],READ)
        self.assertEqual(current['facilities'][0]['status'],'unverified')
        self.assertEqual(current['facilities'][0]['recentStatus'],'facility')
        self.assertFalse(current['reviewQueue'])
        self.assertFalse(report(reading(LATER),current,LATER)['reviewQueue'])
        expired=report(deferred,current,EXPIRED)
        self.assertEqual([(a['previous'],a['status']) for a in expired['reviewQueue']
                          if a['type']=='coverage changed'],[('facility','unverified')])

    @patch.object(engine,'registry',return_value=[CONTRACT])
    def test_offline_redirect_keeps_original_observation(self,_):
        row=dict(facilityId='sample',name='Sample',status='facility',recentStatus='facility')
        data=dict(sources={URL:dict(reading(),finalUrl='https://example.org/relocated')},
                  monitor=dict(at=LATER,facilities=[row],reviewQueue=[]))
        first=state.build(data,[FACILITY],{},LATER)
        second=state.build(data,[FACILITY],first,EXPIRED)
        self.assertEqual(second['summary']['requests'],0)
        self.assertEqual(second['candidates'][0]['lastChecked'],READ)
        self.assertEqual(second['candidates'][0]['matchedContracts'],[])
        self.assertEqual(second['candidates'],first['candidates'])


class HeartbeatTests(TestCase):
    def test_noop_does_not_refresh_success_or_actual_request(self):
        for lane in ['audit','recovery']:
            with self.subTest(lane=lane), tempfile.TemporaryDirectory() as tmp, \
                    patch.object(health,'STATE',Path(tmp)/'health.json'), \
                    patch.object(health.subprocess,'run') as command, contextlib.redirect_stdout(io.StringIO()):
                path=Path(tmp)/'audit.json'
                path.write_text(json.dumps(dict(sources={URL:reading()},monitor={'at':READ})))
                def update():
                    path.write_text(json.dumps(dict(sources={URL:reading(LATER)},monitor={'at':LATER})))
                    return type('Completed',(),{'returncode':0})()
                command.side_effect=lambda *a,**k:update()
                with patch.dict(health.LANES,{lane:(str(path),)}):
                    health.run(lane,['mock'])
                    success=health.read()['lanes'][lane]
                    self.assertEqual(success['activity'],dict(due=1,attempted=1,readable=1,matched=1,held=0))
                    health.run(lane,['mock'])
                    held=health.read()['lanes'][lane]
                    self.assertEqual(held['status'],'held (no source requests)')
                    self.assertEqual(held['activity']['attempted'],0)
                    for key in ['lastRequestAt','lastReadAt','lastSuccess']:
                        self.assertEqual(held[key],LATER)

    def test_held_recovery_and_failed_request_are_distinct(self):
        before=dict(sources={URL:reading()},monitor={'at':READ})
        after=dict(sources=before['sources'],monitor=dict(at=LATER,recovery={'held':[URL]}))
        held=health.source_activity(before,after)
        self.assertEqual((held['attempted'],held['held'],held['readable']),(0,1,0))
        after['sources']={URL:dict(reading(),result='HTTP 403',lastAttempt=LATER)}
        after['monitor']={'at':LATER}
        failed=health.source_activity(before,after)
        self.assertEqual((failed['attempted'],failed['held'],failed['readable']),(1,0,0))
        self.assertIsNone(failed['lastReadAt'])

    def test_watchdog_uses_latest_eligible_match_and_real_read_only(self):
        evidence=[dict(scope='facility',recentMatch=True,lastRead=t) for t in (READ,LATER)]
        audit=dict(sources={URL:reading(LATER)},monitor=dict(at=EXPIRED,
                   facilities=[dict(facilityId='sample',evidence=evidence)]))
        now=datetime.fromisoformat(EXPIRED)
        self.assertFalse(health.stale_sources({},now))
        self.assertFalse(health.stale_sources({'sourceHealth':health.source_health(audit,{'sample'})},now))
        evidence[-1]['recentMatch']=False
        audit['sources'][URL]=reading()
        problems=health.stale_sources({'sourceHealth':health.source_health(audit,{'sample'})},now)
        self.assertEqual(len(problems),2)
        self.assertIn('sample',problems[-1])
