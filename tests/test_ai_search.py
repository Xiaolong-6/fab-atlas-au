import copy
from datetime import datetime,timedelta
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from discovery import ai_search as a

NOW='2026-12-20T08:00:00+00:00'

class AiSearchTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facilities=json.loads(Path('data/facilities.json').read_text())
        cls.audit=json.loads(Path('data/audit.json').read_text())
    def test_queries_cover_exact_46_not_aliases_and_funding(self):
        queries=a.query_catalog(self.facilities)
        local=[q for q in queries if q['facilityId']]
        self.assertEqual(len(local),95)
        self.assertEqual(len({q['facilityId'] for q in local}),46)
        self.assertEqual(len({q['id'] for q in queries}),len(queries))
        self.assertTrue({'capital','debt','procurement','grant-federal'}<={q['id'] for q in queries})
        self.assertEqual(len(a.plan(self.facilities,self.audit,a.empty(),NOW)),36)
    def test_four_rotations_cover_core_catalog_with_review_budget(self):
        state=a.empty()
        core={q['id'] for q in a.query_catalog(self.facilities)}
        seen=set();review_seen=set()
        for d in (0,2,4,6):
            stamp=(datetime.fromisoformat(NOW)+timedelta(days=d)).isoformat()
            chosen=a.plan(self.facilities,self.audit,state,stamp)
            self.assertLessEqual(len(chosen),36)
            self.assertLessEqual(sum(q['kind']=='revalidation' for q in chosen),4)
            for q in chosen:
                state['queryHistory'][q['id']]={'lastAttempt':stamp}
                if q['id'] in core:seen.add(q['id'])
                else:review_seen.add(q['id'])
        self.assertEqual(seen,core)
        self.assertGreaterEqual(len(review_seen),12)
    def test_urls_tracking_dedup_and_reject_secret_unsafe(self):
        self.assertEqual(a.canonical('https://www.example.org/release/?utm_source=x&award=GA12345#p'),a.canonical('https://example.org/release?award=GA12345'))
        for url in ('http://example.org/x','https://user:pass@example.org/','https://10.0.0.1/x','https://abc.local/x','https://example.org/x?token=abc','https://example.org:8080/x','javascript:alert(1)'):
            self.assertIsNone(a.canonical(url))
    def two_gap_fixture(self):
        # Keep the three-query dedup case independent of production gap rotation.
        audit=copy.deepcopy(self.audit)
        for r in audit['monitor']['facilities']:
            if r['facilityId'] in {'across-microfluidic-chip-fabrication','monash-applied-microfluidics-bioengineering-lab'}:
                r['failover']={'scope':'documentary','blockedPrimary':['https://www.utas.edu.au/across/resources' if r['facilityId'].startswith('across-') else 'https://www.monash.edu/engineering/amblab/facilities']}
            else:r['failover']={'scope':'facility'}
        return audit
    def test_free_only_payload_and_dedup(self):
        state=a.empty();calls=[]
        def mock(endpoint,key,payload):
            calls.append((endpoint,payload))
            return {'results':[{'url':'https://example.org/fab?utm_source=a','title':'Australian photonics fabrication facility','content':'New Australian photonics microfabrication facility receives government grant and investment. Australian Centre for Research on Separation Science ACROSS University of Tasmania and Monash Applied Microfluidics and Bioengineering Lab have microfabrication facilities. Micro-X in Adelaide has CNT field-emitter fabrication.'},{'url':'https://www.example.org/fab','title':'Australian photonics fabrication facility','content':'New Australian photonics microfabrication facility receives government grant and investment. Australian Centre for Research on Separation Science ACROSS University of Tasmania and Monash Applied Microfluidics and Bioengineering Lab have microfabrication facilities. Micro-X in Adelaide has CNT field-emitter fabrication.'}]}
        result=a.run(self.facilities,self.two_gap_fixture(),state,NOW,'fake',limit=3,transport=mock)
        self.assertEqual(result['budget']['monthAttempts'],3)
        self.assertEqual(len(result['candidates']),1)
        self.assertTrue(result['candidates'][0]['reviewRequired'])
        self.assertEqual(result['candidates'][0]['status'],'unverified search candidate')
        self.assertEqual(len(result['candidates'][0]['queryIds']),3)
        self.assertTrue(all(endpoint==a.TAVILY and p['search_depth']=='basic' and p['auto_parameters'] is False and p['include_raw_content'] is False for endpoint,p in calls))
    def test_missing_key_no_calls_and_cap(self):
        state=a.empty()
        def fail(*args):self.fail('No request expected')
        self.assertEqual(a.run(self.facilities,self.audit,state,NOW,'',transport=fail),state)
        state['budget']=dict(month=NOW[:7],monthAttempts=800,day=NOW[:10],dayAttempts=0)
        self.assertEqual(a.plan(self.facilities,self.audit,state,NOW),[])
    def test_failure_stops_and_reserves(self):
        checkpoints=[]
        def fail(*args):raise a.ProviderFailure('HTTP 429')
        result=a.run(self.facilities,self.audit,a.empty(),NOW,'fake',transport=fail,checkpoint=lambda s:checkpoints.append(copy.deepcopy(s)))
        self.assertEqual(result['budget']['monthAttempts'],1)
        self.assertEqual(result['lastRun']['halt'],'HTTP 429')
        self.assertEqual(checkpoints[0]['lastRun']['attempts'][0]['result'],'reserved before API request')
    def test_no_known_urls_or_other_queue_duplicates(self):
        q=a.query_catalog(self.facilities)[0]
        u=next(iter(self.audit['sources']))
        if a.canonical(u):
            self.assertIsNone(a.candidate(dict(url=u,title='Australian photonics fabrication facility',content='New Australian photonics fabrication facility'),q,self.facilities,a.known_sources(self.audit),NOW))
        self.assertIn(a.canonical('https://example.org/site'),a.known_sources(self.audit,[dict(url='https://www.example.org/site?utm_medium=x')]))
    def test_funding_arrangement_not_facility(self):
        q=dict(id='arbitrary',facilityId=None,kind='discovery')
        r=dict(url='https://example.org/news',title='Australian finance funding facility',content='Revolving credit facility for a restaurant.')
        self.assertIsNone(a.candidate(r,q,self.facilities,set(),NOW))
    def test_gap_search_avoids_blocked_primary_domains(self):
        queries=a.plan(self.facilities,self.two_gap_fixture(),a.empty(),NOW,4)
        byid={q['id']:q for q in queries}
        self.assertIn('utas.edu.au',byid['facility:across-microfluidic-chip-fabrication']['excludeDomains'])
        self.assertIn('monash.edu',byid['facility:monash-applied-microfluidics-bioengineering-lab']['excludeDomains'])
    def test_facility_and_finance_noise_rejected(self):
        nat=dict(id='capital',facilityId=None,kind='funding')
        unknown=dict(url='https://example.org/conference',title='Global investors to explore Australian quantum industry',content='Investors may attend a conference on Australian quantum technology and venture capital.')
        self.assertIsNone(a.candidate(unknown,nat,self.facilities,set(),NOW))
        software=dict(url='https://example.org/software',title='Quantum computing startup raises capital',content='Australian quantum computing startup raised $3.1 million to develop software for different types of quantum hardware.')
        self.assertIsNone(a.candidate(software,nat,self.facilities,set(),NOW))
        self.assertIsNone(a.candidate(dict(url='https://youtube.com/watch?v=123',title='Australian photonics startup raises funding',content='Australian photonics startup raised a grant'),nat,self.facilities,set(),NOW))
        monash=dict(id='facility:monash-applied-microfluidics-bioengineering-lab',facilityId='monash-applied-microfluidics-bioengineering-lab',kind='facility')
        unrelated=dict(url='https://example.org/monash',title='Monash Australian microfabrication facility',content='A different Monash nanofabrication facility.')
        self.assertIsNone(a.candidate(unrelated,monash,self.facilities,set(),NOW))
        verified_query_hit=dict(url='https://example.org/amb',title='Applied Microfluidics and Bioengineering Monash Australia',content='Monash AMB lab microfabrication facility equipment.')
        self.assertIsNotNone(a.candidate(verified_query_hit,monash,self.facilities,set(),NOW))
    def test_model_only_returns_valid_exact_quotes(self):
        from discovery import free_models as f
        items=[({'id':'one'},'Australian semiconductor fabrication facility.')]
        model='example/safe:free'
        response={'model':model,'usage':{'cost':0},'choices':[{'message':{'content':json.dumps([{'id':'one','label':'facility evidence candidate','quote':'Australian semiconductor fabrication'},{'id':'made-up','label':'funding lead','quote':'not in input'}])}}]}
        self.assertEqual(f.validate_response(response,model,items),{'one':'facility evidence candidate'})
        response['choices'][0]['message']['content']='[{"id":"one","label":"facility evidence candidate","quote":"operating since 2024"}]'
        self.assertEqual(f.validate_response(response,model,items),{})
