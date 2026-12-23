import copy,json,unittest
from datetime import datetime,timedelta
from discovery import free_models as f
from automation import quota
from unittest.mock import patch

NOW='2026-12-20T08:00:00+00:00'
A='example/quick:free'
B='example/second:free'
C='example/third:free'
ITEMS=[({'id':'one'},'Australian semiconductor fabrication facility.'),({'id':'two'},'A government grant was awarded.')]
LABELS={'one':'facility evidence candidate','two':'funding lead'}

def model(ident,pricing=None,params=None):
    return {'id':ident,'pricing':pricing if pricing is not None else {'prompt':'0','completion':'0','request':'0','web_search':'0'},
            'architecture':{'input_modalities':['text'],'output_modalities':['text']},
            'supported_parameters':params or ['max_tokens','temperature','response_format']}
def response(ident,ids=('one','two'),cost=0):
    return {'model':ident,'usage':{'cost':cost,'is_byok':False},'choices':[{'finish_reason':'stop','message':{'content':json.dumps({'items':[{'id':i,'label':LABELS[i],'quote':dict((x['id'],b) for x,b in ITEMS)[i]} for i in ids]})}}]}
def router(transport,health=None,limit=8,reserve=lambda now,n:n):
    return f.Router('fake',health,transport=transport,reserve=reserve,limit=limit,now=lambda:NOW)

class FreeModelsTests(unittest.TestCase):
    def test_catalog_accepts_only_explicit_zero_price_chat_models(self):
        rows=[model(A),model('example/paid'),model(B,{'prompt':'0','completion':'0.00001'}),model(C,{'prompt':'0'}),model('example/request:free',{'prompt':'0','completion':'0','request':'1'}),model('example/unknown:free',{'prompt':'0','completion':'0','other':None}),model('openrouter/free'),model('example/cache:free',{'prompt':'0','completion':'0','input_cache_read':'0.001'})]
        self.assertEqual([x['id'] for x in f.eligible({'data':rows})],[A])
        self.assertEqual(f.eligible({'data':[model(A),model(A)]}),[])
        self.assertFalse(f.free_model(model(A,{'prompt':False,'completion':0})))
    def test_zero_cap_and_no_implicit_routing(self):
        p=f.payload(model(A),ITEMS)
        self.assertEqual(p['model'],A)
        self.assertEqual(p['provider']['max_price'],f.CAP)
        self.assertIs(p['provider']['allow_fallbacks'],False)
        self.assertNotIn('models',p);self.assertNotIn('tools',p)
        self.assertEqual(p['plugins'],[])
        with self.assertRaises(f.Failure):f.payload(model('example/paid'),ITEMS)
        with patch.object(f,'build_opener') as network:
            p['model']='example/paid'
            with self.assertRaises(f.Failure):f.request(f.CHAT,'fake',p)
            network.assert_not_called()
    def test_dynamic_failover_then_winner_first(self):
        calls=[]
        def transport(endpoint,key,p):
            if endpoint==f.CATALOG:return {'data':[model(A),model(B)]}
            calls.append(p['model'])
            if p['model']==A:raise f.Failure('HTTP 429')
            return response(B)
        r=router(transport)
        self.assertEqual(r.classify(ITEMS),LABELS)
        self.assertEqual(calls,[A,B])
        self.assertEqual(r.health['models'][B]['successes'],1)
        self.assertEqual(r.health['models'][A]['consecutiveFailures'],1)
        # Reboot with persistent history; cooldown excludes failed A.
        other=router(transport,copy.deepcopy(r.health))
        self.assertEqual(other.classify(ITEMS),LABELS)
        self.assertEqual(calls,[A,B,B])
        self.assertTrue(f.verify_health(other.health))
    def test_partial_classification_switches_only_missing_items(self):
        seen=[]
        def transport(e,k,p):
            if e==f.CATALOG:return {'data':[model(A),model(B)]}
            ids=[x['id'] for x in json.loads(p['messages'][1]['content'])]
            seen.append(ids)
            return response(p['model'],ids[:1] if p['model']==A else ids)
        r=router(transport)
        self.assertEqual(r.classify(ITEMS),LABELS)
        self.assertEqual(seen,[['one','two'],['two']])
        self.assertEqual(r.successful_models,{'one':A,'two':B})
    def test_cost_or_wrong_model_global_stop(self):
        for bad in (response(A,cost=0.01),response('example/paid'),{'model':A,'choices':[]}):
            calls=[]
            def transport(e,k,p):
                if e==f.CATALOG:return {'data':[model(A),model(B)]}
                calls.append(p['model']);return bad
            r=router(transport)
            self.assertEqual(r.classify(ITEMS),{})
            self.assertEqual(calls,[A]);self.assertTrue(r.stop)
            self.assertTrue(r.health['holdUntil'])
    def test_no_catalog_or_reservation_never_calls_model(self):
        for reserve in (None,lambda n,k:0):
            calls=[]
            def transport(e,k,p):
                calls.append(e);return {'data':[model(A)]}
            r=router(transport,reserve=reserve)
            self.assertEqual(r.classify(ITEMS),{})
            self.assertEqual(calls,[f.CATALOG])
        def broken(*args):raise f.Failure('HTTP 503')
        r=router(broken);self.assertEqual(r.classify(ITEMS),{});self.assertEqual(r.attempts,[])
    def test_auth_failure_does_not_spam_models(self):
        calls=[]
        def transport(e,k,p):
            if e==f.CATALOG:return {'data':[model(A),model(B)]}
            calls.append(p['model']);raise f.Failure('HTTP 401',True)
        r=router(transport)
        self.assertEqual(r.classify(ITEMS),{})
        self.assertEqual(calls,[A]);self.assertTrue(r.stop)
    def test_bounded_calls_and_recovery_after_cooldown(self):
        def transport(e,k,p):
            if e==f.CATALOG:return {'data':[model(A),model(B),model(C)]}
            raise f.Failure('response deadline exceeded')
        r=router(transport,limit=2)
        self.assertEqual(r.classify(ITEMS),{});self.assertEqual(len(r.attempts),2)
        self.assertEqual(r.classify(ITEMS),{});self.assertEqual(len(r.attempts),2)
        later=(datetime.fromisoformat(NOW)+timedelta(days=1)).isoformat()
        self.assertEqual(len(f.rank([model(A),model(B),model(C)],r.health,later)),3)
    def test_duplicate_and_fabricated_quotes_rejected(self):
        r=response(A);items=json.loads(r['choices'][0]['message']['content'])['items']
        items.append(copy.deepcopy(items[0]));items[1]['quote']='invented'
        r['choices'][0]['message']['content']=json.dumps(items)
        self.assertEqual(f.validate_response(r,A,ITEMS),{})
    def test_model_budget_is_independent_and_limited(self):
        old={'schemaVersion':1,'day':NOW[:10],'month':NOW[:7],'dayReserved':38,'monthReserved':38,'reservations':{}}
        new,n=quota.allocate(old,NOW,'a',8,quota.MODEL_DAY,quota.MODEL_MONTH)
        self.assertEqual(n,2);self.assertEqual(new['dayReserved'],40)
        self.assertEqual(quota.allocate(new,NOW,'b',2,quota.MODEL_DAY,quota.MODEL_MONTH)[1],0)
        self.assertEqual(quota.allocate(new,'2026-12-21T00:00:00+00:00','b',8,quota.MODEL_DAY,quota.MODEL_MONTH)[1],8)

    def test_partial_expected_labels_allow_real_candidates(self):
        def transport(e,k,p):
            if e==f.CATALOG:return {'data':[model(A)]}
            return response(A)
        r=router(transport)
        self.assertEqual(r.classify(ITEMS,expected={'one':LABELS['one']}),LABELS)
        self.assertEqual(r.attempts[0]['accepted'],2)
        r=router(transport)
        self.assertEqual(r.classify(ITEMS,expected={'one':'irrelevant or uncertain'}),{'two':LABELS['two']})

    def test_probe_combines_examples_and_real_titles(self):
        from discovery.model_probe import classify_probe,FIXTURES,EXPECTED
        class MockRouter:
            def classify(self,items,max_tries,expected):
                self.items=items;self.max_tries=max_tries;self.expected=expected
                return dict(EXPECTED,**LABELS)
        r=MockRouter()
        self.assertEqual(classify_probe(r,ITEMS),(EXPECTED,LABELS))
        self.assertEqual(r.items,FIXTURES+ITEMS)
        self.assertEqual(r.max_tries,f.MAX_CALLS)

    def test_bootstrap_only_recent_verified_ancestor(self):
        from discovery.model_probe import bootstrap_health, EXPECTED
        from pathlib import Path
        from types import SimpleNamespace
        health=f.empty()
        f.record(health,A,NOW,'classified',1000,2,2,True)
        report={'at':NOW,'passed':True,'fixtureLabels':EXPECTED,'realCandidateLabels':LABELS,'modelHealth':health}
        def mock_run(args,**kwargs):
            if args[:3]==['gh','run','list']:
                return SimpleNamespace(stdout=json.dumps([{'databaseId':123,'headSha':'abc'}]))
            if args[0]=='git':
                return SimpleNamespace(returncode=0)
            if args[:3]==['gh','run','download']:
                Path(args[-1],'router-smoke.json').write_text(json.dumps(report))
                return SimpleNamespace(returncode=0)
            raise AssertionError(args)
        with patch('discovery.model_probe.subprocess.run',side_effect=mock_run):
            now=datetime.fromisoformat(NOW)
            self.assertEqual(bootstrap_health(f.empty(),now),health)
            self.assertEqual(bootstrap_health(f.empty(),now+timedelta(days=2)),f.empty())
            report['passed']=False
            self.assertEqual(bootstrap_health(f.empty(),now),f.empty())
            self.assertEqual(bootstrap_health(health,now),health)

    def test_incomplete_and_invalid_outputs_split_without_accepting_other_ids(self):
        for failure in ('incomplete','invalid JSON','invalid shape','timeout'):
            seen=[]
            def transport(e,k,p):
                if e==f.CATALOG:return {'data':[model(A),model(B)]}
                ids=[x['id'] for x in json.loads(p['messages'][1]['content'])]
                seen.append(ids)
                self.assertEqual(p['provider']['max_price'],f.CAP)
                self.assertFalse(p['provider']['allow_fallbacks'])
                r=response(p['model'])
                if p['model']==A:
                    if failure=='incomplete':r['choices'][0]['finish_reason']='length'
                    if failure=='invalid JSON':r['choices'][0]['message']['content']='{'
                    if failure=='invalid shape':r['choices']=[None]
                    if failure=='timeout':raise f.Failure('response deadline exceeded')
                # B always returns both labels, including an ID outside the sub-batch.
                return r
            r=router(transport)
            self.assertEqual(r.classify(ITEMS),LABELS)
            self.assertEqual(seen,[['one','two'],['one'],['two']])
            self.assertEqual([x['accepted'] for x in r.attempts],[0,1,1])
            self.assertTrue(f.verify_health(r.health))

    def test_small_batch_still_requires_exact_quotes_and_stops_on_billing(self):
        def transport(e,k,p):
            if e==f.CATALOG:return {'data':[model(A),model(B),model(C)]}
            if p['model']==A:raise f.Failure('incomplete model output')
            if p['model']==B:
                bad=response(B,['one'])
                bad['choices'][0]['message']['content']=bad['choices'][0]['message']['content'].replace('Australian','Fabricated')
                return bad
            return response(C,['one'],cost=0.01)
        r=router(transport)
        self.assertEqual(r.classify(ITEMS),{})
        self.assertEqual([a['requested'] for a in r.attempts],[2,1,1])
        self.assertEqual([a['result'] for a in r.attempts],
                         ['incomplete model output','no validated labels','zero cost not confirmed'])
        self.assertTrue(r.stop)
        self.assertEqual(r.classify(ITEMS),{})
        self.assertEqual(len(r.attempts),3)

    def test_split_respects_call_reservation_deadline_and_rate_limits(self):
        def transport(e,k,p):
            if e==f.CATALOG:return {'data':[model(A),model(B),model(C)]}
            if p['model']==A:raise f.Failure('HTTP 429')
            if p['model']==B:raise f.Failure('incomplete model output')
            return response(C)
        r=router(transport,reserve=lambda now,limit:3)
        self.assertEqual(r.classify(ITEMS),{'one':LABELS['one']})
        self.assertEqual([a['requested'] for a in r.attempts],[2,2,1])
        self.assertEqual(r.remaining,0)
        self.assertEqual(r.classify(ITEMS),{})
        r=router(transport)
        r.clock=iter([0,0,0,0,0,0,1,151]).__next__
        self.assertEqual(r.classify(ITEMS),{})
        self.assertEqual([a['requested'] for a in r.attempts],[2,2])

    def test_discovery_records_actual_batch_sizes_without_promoting_results(self):
        from discovery import ai_search as a
        facilities=a.read('data/facilities.json')
        audit=a.read('data/audit.json')
        def search(e,k,p):
            self.assertEqual(e,a.TAVILY)
            return {'results':[dict(url='https://example.org/fab-'+str(i),
                title='Australian photonics foundry opens microfabrication facility',
                content='Australian photonics fabrication facility with wafer lithography in Sydney.')
                for i in range(4)]}
        def transport(e,k,p):
            if e==f.CATALOG:return {'data':[model(A),model(B)]}
            rows=json.loads(p['messages'][1]['content'])
            if p['model']==A:raise f.Failure('incomplete model output')
            answer=response(B,[])
            answer['choices'][0]['message']['content']=json.dumps({'items':[
                dict(id=row['id'],label='facility evidence candidate',quote='Australian photonics')
                for row in rows]})
            return answer
        query=dict(id='fab-west',kind='discovery',facilityId=None,query='Australian fab')
        with patch.object(a,'plan',return_value=[query]):
            out=a.run(facilities,audit,a.empty(),NOW,'fake','fake',transport=search,
                      router_transport=transport,router_reserve=lambda now,n:n)
        last=out['lastRun']
        self.assertEqual(last['triageBatchSizes'],[4,2,2])
        self.assertEqual((last['triageCandidates'],last['triageClassified'],last['triageCalls']),(4,4,3))
        self.assertEqual(last['triageStatus'],'classified')
        self.assertEqual(len(out['candidates']),4)
        self.assertTrue(all(c['reviewRequired'] and c['status']=='unverified search candidate'
                            and c['aiModel']==B for c in out['candidates']))
