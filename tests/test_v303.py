"""Regression tests for the evidence boundary of the V3.0.3 candidate review."""
import json
from pathlib import Path
from unittest import TestCase

from census import registry, counted_ids
from discovery import revalidation, ai_search
from monitoring import engine

MICRO_X = 'micro-x-cnt-emitter-manufacturing'
TRITON = 'triton-biosensors-rowville'

def read(path):
    return json.loads(Path(path).read_text())

class CandidateReview(TestCase):
    def test_micro_x_addition_and_scope(self):
        facilities = {f['id']: f for f in read('data/facilities.json')}
        self.assertEqual(len(facilities), 96)
        self.assertEqual(len(counted_ids()), 46)
        self.assertIn(MICRO_X, counted_ids())
        self.assertNotIn(TRITON, facilities)
        self.assertEqual(registry()['decisions'][MICRO_X]['classification'],
                         'Specialised device fab')
        r = facilities[MICRO_X]
        self.assertEqual(r['stage'], 'Existing')
        self.assertEqual(r['city'], 'Adelaide')
        self.assertEqual(r['address']['level'], 'Building')
        self.assertFalse(r['equipment'])
        for s in r['specs']:
            self.assertFalse({'diameter', 'minLinewidth', 'cleanroom'}.intersection(s))
        self.assertEqual(read('data/geography.json')['places'][MICRO_X]['source'],
                         'https://www.openstreetmap.org/way/918518277')
        self.assertIn(r['brand'], read('data/marks.json'))

    def test_monitoring_contracts_and_watch_only(self):
        fs = read('data/facilities.json')
        audit = read('data/audit.json')
        contracts = [c for c in engine.registry() if c['facilityId'] == MICRO_X]
        self.assertEqual(len(contracts), 6)
        self.assertTrue(any(c['scope'] == 'facility' for c in contracts))
        self.assertTrue(all(c['scope'] == 'documentary' for c in contracts
                            if c['url'].endswith('new-era-in-x-ray-imaging/')))
        evidence = next(r for r in audit['monitor']['facilities']
                        if r['facilityId'] == MICRO_X)['evidence']
        self.assertEqual({e['contractId'] for e in evidence}, {c['id'] for c in contracts})
        self.assertTrue(all(e['lastRead'] is None for e in evidence
                            if e['result'] == 'not yet checked'))
        target = revalidation.catalog()[TRITON]
        self.assertEqual(target['decision'], 'unresolved')
        self.assertIsNone(target['facilityId'])
        self.assertEqual(target['priority'], 0)
        self.assertTrue(any(q['facilityId'] == MICRO_X for q in ai_search.query_catalog(fs)))
        self.assertTrue(any(q['id'] == 'review:' + TRITON
                            for q in revalidation.index_queries(fs)))
        self.assertNotIn(TRITON, registry()['decisions'])
        ledger = read('research/v3.0.3/agent_checked-2026-12-22.json')
        self.assertFalse(ledger['automaticObservationsModified'])
        self.assertEqual({r['recordId'] for r in ledger['records']}, {MICRO_X, TRITON})
        self.assertTrue(all(r['status'] == 'agent_checked' for r in ledger['records']))
