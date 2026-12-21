import copy,hashlib,json,unittest
from pathlib import Path
from census import registry,summary
from discovery import ai_search as a, events
from monitoring import engine
from scripts.versioning import META, snapshot_fields, verify_schema

def read(p):return json.loads(Path(p).read_text())
class V28Core(unittest.TestCase):
    def setUp(self):
        self.f=read('data/facilities.json');self.audit=read('data/audit.json')
    def test_schema_is_independent_of_release_version(self):
        for kind in ('discovery','maintenance'):
            with self.subTest(kind=kind):
                fields=snapshot_fields(kind)
                self.assertEqual(fields['version'],META['version'])
                self.assertEqual(fields['schemaVersion'],META['schemas'][kind])
                old=read(f'{kind}/state.json')
                verify_schema({**old,'version':'99.0.0'},kind)
                for invalid in (None,True,999,'1'):
                    with self.assertRaises(AssertionError):
                        verify_schema({**old,'schemaVersion':invalid},kind)
    def test_geography_complete(self):
        geo=read('data/geography.json');self.assertEqual(geo['schemaVersion'],1)
        self.assertEqual(set(geo['cities']),{f['city'] for f in self.f})
        self.assertTrue(set(geo['places'])<={f['id'] for f in self.f})
        for place in geo['places'].values():
            lat,lon=place['coords'];self.assertTrue(-45<=lat<=-10 and 110<=lon<=155)
        self.assertEqual(summary(self.f)['documentedFabGroups'],45)
        self.assertEqual(len(self.f),95)
    def test_reviewed_halocell_grants_are_distinct(self):
        ledger=events.reconcile(read('discovery/state.json'),read('discovery/ai-state.json'))
        rows={e['eventId']:e for e in ledger['reviewedEvents']}
        crc=rows['halocell-crcp-round19-lead-free-2026'];igp=rows['halocell-industry-growth-program-2026-05']
        self.assertEqual(crc['amountAUD'],2928698);self.assertEqual(crc['projectTotalAUD'],7636589)
        self.assertEqual(igp['amountAUD'],606680)
        self.assertEqual(len(crc['candidateSources']),2);self.assertEqual(len(igp['candidateSources']),1)
        self.assertEqual(events.hint('Halocell lead-free perovskite CRC-P round 19'),crc['eventId'])
        self.assertIsNone(events.hint('Halocell perovskite equity'))
    def test_award_identity_cross_channel_but_not_company(self):
        d={'leads':[dict(id='direct1',reviewRequired=True,method='funding listing',fundingIdentity='award:GA12345',headline='A',url='https://example.org/',lastSeen='2026-12-20'),dict(id='direct2',reviewRequired=True,method='funding listing',fundingIdentity='award:GA12346',headline='A',url='https://example.org/',lastSeen='2026-12-20')]}
        ai={'candidates':[dict(id='ai1',kind='funding lead',title='A',url='https://example.org/news',lastSeen='2026-12-20',awardId='GA12345')]}
        result=events.reconcile(d,ai,[])
        self.assertEqual(result['summary']['pendingClusters'],2)
        self.assertEqual(result['summary']['pendingSourceObservations'],3)
        self.assertEqual(result['summary']['reviewedEvents'],0)
    def test_indexed_fallback_kept_separate(self):
        c=next(x for x in engine.registry() if x['facilityId']=='across-microfluidic-chip-fabrication' and x['scope']=='facility')
        body=' '.join(g[0] for g in c['anchors'])
        result=dict(url=c['url'],content=body)
        q=dict(facilityId=c['facilityId'])
        blocked=copy.deepcopy(self.audit);blocked['sources'][c['url']]['result']='HTTP 403'
        found=a.indexed_fallback(result,q,blocked,'2026-12-20T08:00:00+00:00')
        self.assertIsNotNone(found);self.assertEqual(found['contractIds'],[c['id']])
        fresh=copy.deepcopy(self.audit);fresh['sources'][c['url']]['result']='ok'
        self.assertIsNone(a.indexed_fallback(result,q,fresh,'2026-12-20T08:00:00+00:00'))
        self.assertEqual(sum(self.audit['monitor']['summary']['failover']['groupScopes'].values()),45)
