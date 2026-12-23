"""Protect evidence identity across the V3.0.4 migration and future snapshots."""
from contextlib import redirect_stdout
import copy
from io import StringIO
import json
from pathlib import Path
from unittest import TestCase

from census import counted_ids, registry
from monitoring import contract_sync, engine


def load(path):
    return json.loads(Path(path).read_text())


class EvidenceIdentity(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facilities=load('data/facilities.json')
        cls.audit=load('data/audit.json')

    def test_exact_citations_have_observations_or_explicit_pending_states(self):
        rows={**self.audit['sources'],**self.audit['supplementarySources']}
        for url in engine.citation_urls():
            self.assertIn(url,rows)
            self.assertFalse(rows[url].get('retired'),url)
            self.assertTrue(rows[url]['result'])
        for fid in counted_ids():
            decision=registry()['decisions'][fid]
            self.assertTrue(decision['operationNote'] and decision['operationStatus'])

    def test_independent_facility_rules(self):
        groups=registry()['decisions']
        owners={}
        for c in engine.registry():
            group=groups[c['facilityId']]['groupId']
            if not group or c['scope']!='facility':continue
            anchors=frozenset(frozenset(map(engine.normalise,a)) for a in c['anchors'])
            key=(c['url'],anchors)
            self.assertEqual(owners.setdefault(key,group),group,c['id'])

    def test_buildings_and_strength_of_evidence(self):
        aibn='anff-queensland-st-lucia'
        url='https://cope.centre.uq.edu.au/lab-facilities/device-fabrication'
        results=engine.observe(url,'COPE device fabrication cleanroom in Building 68.')
        self.assertTrue(any(x.startswith('cope-device-fabrication-cleanroom:') for x in results))
        self.assertFalse(any(x.startswith(aibn+':') for x in results))
        url='https://anff-qld.org.au/access/inductions-and-training/'
        self.assertIn(aibn+':304-aibn',engine.observe(url,'AIBN-UQ Hub Cleanroom Induction · Building 75'))
        self.assertNotIn(aibn+':304-aibn',engine.observe(url,'St Lucia AIBN, cleanroom induction at COPE.'))
        url='https://anff-qld.org.au/facilities/etching/'
        self.assertIn(aibn+':304-aibn-rie',engine.observe(url,'PlasmaPro 80 RIE, AIBN (Bldg #75)'))
        for c in engine.registry():
            if 'jobs.lever.co/sundrivesolar/' in c['url'] or 'nmotta5.wixsite.com/' in c['url']:
                self.assertEqual(c['scope'],'documentary')

    def test_only_exact_retirements_allowed_and_new_contracts_cannot_inherit(self):
        stamp=self.audit['monitor']['at']
        self.assertIs(contract_sync.sync(self.audit,self.facilities,stamp),self.audit)
        base=copy.deepcopy(self.audit)
        target=next(f for f in base['monitor']['facilities'] if f['facilityId']=='anff-queensland-st-lucia')
        old=engine.retired_contracts()['anff-queensland-st-lucia:2']['contract']
        target['evidence']=[dict(contractId=old['id'],anchorGroups=old['anchors'],url=old['url'],scope=old['scope'])]
        with redirect_stdout(StringIO()):
            migrated=contract_sync.sync(base,self.facilities,stamp)
        row=next(r for r in migrated['monitor']['facilities'] if r['facilityId']==target['facilityId'])
        self.assertTrue(row['evidence'])
        self.assertTrue(all(e['result']=='not yet checked' and not e['recentMatch'] for e in row['evidence']))
        self.assertEqual(migrated['runs'][0]['recovery']['attempted'],[])
        self.assertEqual(migrated['runs'][1:],base['runs'][:51])
        target['evidence'][0]['anchorGroups']=[['other anchor']]
        with self.assertRaises(AssertionError):
            contract_sync.sync(base,self.facilities,stamp)
