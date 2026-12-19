import unittest
from check import parse,compare

class AuditTest(unittest.TestCase):
    def test_chromium_sandbox(self):
        from pathlib import Path
        source=Path('check.py').read_text()
        self.assertIn("chromium_sandbox=True",source)
        self.assertNotIn("'--no-sandbox'",source)
    def test_changes(self):
        sample='<main>'+'Optical instruments for research. '*8
        a=parse(sample+'Raman</main>')
        b=parse(sample+'ALD</main>')
        first,kind=compare({},a,'1')
        self.assertEqual(kind,'baseline')
        self.assertEqual(compare(first,parse(sample+'Raman</main><script>noise</script>'),'2')[1],'unchanged')
        changed,kind=compare(first,b,'3')
        self.assertEqual((kind,changed['added'],changed['removed']),('changed',['ALD'],['Raman']))
        missing,kind=compare(changed,{'result':'HTTP 404','http':404},'4')
        self.assertEqual((kind,missing['read']),('missing','3'))
        self.assertEqual(compare(missing,b,'5')[1],'restored')
        self.assertEqual(compare(first,{'result':'HTTP 403','http':403},'6')[1],'unconfirmed')
        self.assertEqual(parse('Just a moment...')['result'],'access check')
        self.assertEqual(parse('<body><script>init()</script></body>')['result'],'unreadable')

    def test_require_correct_facility(self):
        from check import validate
        url='https://anff.org.au/locations/wa-node/'
        intro='<main>WA Node '+'Research services and analysis. '*10
        self.assertNotEqual(validate(url,intro+'</main>')['result'],'ok')
        self.assertEqual(validate(url,intro+'microelectronic device fabrication</main>')['result'],'ok')
        self.assertNotEqual(validate(url,'Access denied '+intro+'microelectronic</main>')['result'],'ok')

    def test_queensland_requires_instrument_content(self):
        from check import validate
        url='https://anff-qld.org.au/facilities/lithography/'
        menu='Lithography and equipment access. '*20
        self.assertNotEqual(validate(url,menu)['result'],'ok')
        self.assertEqual(validate(url,menu+'Heidelberg photolithography')['result'],'ok')
        self.assertNotEqual(validate(url,'Access denied '+menu+'Heidelberg photolithography')['result'],'ok')

    def test_queensland_etching_and_device_testing(self):
        from check import validate, QLD
        from urllib.parse import urlsplit
        from pathlib import Path
        import json
        urls={u for d in json.loads(Path('facilities.json').read_text()) for u in d['sources']}
        for url in urls:
            if urlsplit(url).hostname=='anff-qld.org.au':
                self.assertIn(urlsplit(url).path.strip('/').split('/')[-1],QLD)
        base='https://anff-qld.org.au/facilities/'
        for path, body in [('etching','STS ICP Multiplex and Prog 200 etcher'),
                           ('device-testing','Semiprobe SA-6 QEX7 and wire bonder')]:
            page=base+path+'/'
            menu='ANFF Queensland instrument menu '*10
            self.assertNotEqual(validate(page,menu)['result'],'ok')
            self.assertEqual(validate(page,menu+body+' Specifications')['result'],'ok')
        self.assertEqual(validate(base+'new/',menu)['result'],'unconfigured source')

    def test_instrument_archive(self):
        from check import validate
        url='https://anff-qld.org.au/instrument/'
        menu='Instrument list and contacts Nanoscribe Leica Mask Aligner '*8
        self.assertNotEqual(validate(url,menu)['result'],'ok')
        rows='Make and Model: Veeco Wyko NT1100 Campus: St Lucia. Make and Model: Agilent CARY 630 FTIR Campus: St Lucia'
        self.assertEqual(validate(url,menu+rows)['result'],'ok')

    def test_related_does_not_replace_primary(self):
        from check import RELATED,supporting_sources
        url=next(u for u,v in RELATED.items() if not v[2])
        link=RELATED[url][0]
        results={url:{'result':'HTTP 403'},link:{'result':'ok','digest':'123'}}
        self.assertEqual(supporting_sources(results)[url]['url'],link)
        self.assertEqual(results[url]['result'],'HTTP 403')

    def test_transport(self):
        from unittest.mock import patch
        from pathlib import Path
        import subprocess
        from check import transport_retry,parse_pdf
        url='https://www.industry.gov.au/national-measurement-institute/about-us/locations'
        failure={'result':'ERR_HTTP2_PROTOCOL_ERROR'}
        def respond(cmd,**kwargs):
            self.assertIn('--http1.1',cmd)
            Path(cmd[cmd.index('--output')+1]).write_text('NMI Bradfield Road, Lindfield. '*10)
            return subprocess.CompletedProcess(cmd,0,stdout=b'200 text/html')
        with patch('check.subprocess.run',side_effect=respond) as run:
            denied={'http':403,'result':'HTTP 403'}
            self.assertIs(transport_retry(url,denied),denied)
            run.assert_not_called()
            self.assertEqual(transport_retry('https://example.org/',failure)['result'],'ok')
            self.assertEqual(transport_retry(url,failure)['result'],'ok')
            self.assertEqual(transport_retry(url.replace('locations','nanometrology-equipment'),failure)['result'],'expected content absent')
            self.assertEqual(parse_pdf('test.pdf',b'<html>',200)['result'],'non-PDF response')

    def test_compare_runners(self):
        from check import compare_runners
        good=dict(result='ok',http=200,digest='b'*64,terms=['AFM'])
        error=dict(result='HTTP 403',http=403)
        temporary={'result':'ERR_HTTP2_PROTOCOL_ERROR'}
        results={'a':temporary,'b':good,'c':error,'e':error}
        log=compare_runners(results,{'a':good,'b':error,'c':dict(good,digest=''),'d':good,'e':good})
        self.assertEqual(results,{'a':good,'b':good,'c':error,'e':error})
        self.assertEqual(log['a']['ubuntu'],'ERR_HTTP2_PROTOCOL_ERROR')
        self.assertEqual(log['a']['used'],'macos')

class DirectoryTest(unittest.TestCase):
    def test_v24_baseline_register(self):
        from pathlib import Path
        import json
        root=Path('research/v2.4')
        baseline=json.loads((root/'baseline.json').read_text())
        facilities=json.loads((root/'facility-review.json').read_text())
        hubs=json.loads((root/'hub-review.json').read_text())
        unresolved=json.loads((root/'unresolved.json').read_text())
        self.assertEqual(baseline['baselineCommit'],'40cdcf6095fe16161a5443bf99471860ce0072ef')
        self.assertEqual(baseline['counts']['records'],78)
        self.assertEqual(baseline['counts']['existingFacilities'],67)
        self.assertEqual(baseline['counts']['projects'],11)
        self.assertEqual(baseline['counts']['anffInstitutionalHubs'],22)
        self.assertEqual(len(facilities),78)
        self.assertEqual(len(hubs),22)
        self.assertTrue(all(r['reviewStatus'] in ('Pending','In review','Partial','Verified','Unpublished','Inaccessible','Conflicting','Historical') for r in facilities))
        self.assertTrue(all(h['status'] in ('Pending','In review','Partial','Verified','Unpublished','Inaccessible','Conflicting','Historical') for h in hubs))
        p0=json.loads((root/'p0-evidence.json').read_text())
        evidence={row['facilityId']:row for row in p0['evidence']}
        self.assertEqual(len(evidence),10)
        for facility_id,row in evidence.items():
            review=next(r for r in facilities if r['facilityId']==facility_id)
            self.assertEqual(review['reviewStatus'],row['status'])
        from json import loads
        data=loads(Path('facilities.json').read_text())
        by_id={r['id']:r for r in data}
        for facility_id in ('focused-ion-beam-facility','spectroscopy-and-surface-science-research-facility','cmm-electron-beam-lithography-cleanroom'):
            for spec in by_id[facility_id].get('specs',[]):
                if spec['reviewed']=='2026-12-19':
                    self.assertIn(spec['url'],by_id[facility_id]['sources'])
        project_review=json.loads((root/'project-review.json').read_text())
        self.assertEqual(len(project_review['projects']),11)
        for project in project_review['projects']:
            record=by_id[project['facilityId']]
            self.assertEqual(record['stage'],project['stage'])
            review=next(r for r in facilities if r['facilityId']==project['facilityId'])
            self.assertEqual(review['reviewStatus'],project['status'])

    def test_frozen_and_current_coverage(self):
        import json
        from pathlib import Path
        root=Path('research/v2.4')
        def read(name):
            return json.loads((root/(name+'.json')).read_text())
        baseline=read('baseline')
        self.assertEqual(len(set(baseline['originalGaps'])),44)
        self.assertEqual(baseline['counts']['technicalSpecificationEntries'],41)
        self.assertEqual(baseline['counts']['existingFacilitiesWithSpecifications'],23)
        self.assertEqual(baseline['counts']['equipmentInventoryEntries'],234)
        self.assertEqual(baseline['counts']['projectStages']['Build complete'],1)
        self.assertNotIn('Commissioning',baseline['counts']['projectStages'])
        rows=json.loads(Path('facilities.json').read_text())
        # V2.4 is a historical release snapshot. New records belong to subsequent reviews.
        v24_ids={r['facilityId'] for r in read('facility-review')}
        rows=[r for r in rows if r['id'] in v24_ids]
        self.assertEqual(len(rows),len(v24_ids))
        ids={r['id'] for r in rows if r['stage']=='Existing'}
        evidence=read('facility-evidence')
        self.assertEqual({e['facilityId'] for e in evidence},ids)
        self.assertEqual(len(evidence),len(ids))
        self.assertTrue(all(e['scope'] and e['sourceUrl'] for e in evidence))
        self.assertEqual(set(read('unresolved')['noCitedSpecification']),
            {r['id'] for r in rows if r['id'] in ids and not r.get('specs')})
        current=read('current-status')['counts']
        self.assertEqual(sum(len(d.get('specs',[])) for d in rows),current['technicalSpecificationEntries'])
        self.assertEqual(len(read('unresolved')['awaitingSnapshot']),current['sourceUrlsNotInAudit'])
        self.assertEqual(set(read('change-summary')['newlyCovered']),
            set(baseline['originalGaps'])-set(read('unresolved')['noCitedSpecification']))
        self.assertTrue(all(h['status']!='Pending' and h['evidenceIds'] for h in read('hub-review')))
        urls={s['url'] for s in read('source-register')}
        for row in evidence+read('project-review')['projects']:
            self.assertTrue({row['sourceUrl'],*row.get('additionalUrls',[])} <= urls)

    def test_ui_icon_and_node_filter(self):
        from pathlib import Path
        app=Path('app.js').read_text()
        html=Path('index.html').read_text()
        self.assertIn("nodeEl.disabled=typeEl.value!=='ANFF'",app)
        self.assertLess(html.index('id=type'),html.index('id=node'))
        self.assertTrue(Path('assets/csiro-profile.jpg').is_file())
    def test_inventory(self):
        import json
        from pathlib import Path
        from urllib.parse import urlsplit
        from collections import Counter
        data=json.loads(Path('facilities.json').read_text())
        self.assertEqual(len(data),len(set((r['name'],r['city']) for r in data)))
        hubs={(h['node'],h['host']) for r in data for h in r.get('hubs',[])}
        self.assertEqual(Counter(node for node,_ in hubs),dict(ACT=1,Materials=2,NSW=3,OptoFab=4,QLD=2,SA=2,VIC=7,WA=1))
        for r in data:
            self.assertTrue(r['category'] and r['sources'])
            self.assertTrue(all(urlsplit(u).scheme=='https' for u in r['sources']))
            if r['stage']!='Existing':
                self.assertTrue(r['planned'] and r['highlight'] and r['milestones'])
                self.assertFalse(any(r[k] for k in ('fabrication','optical','electrical','equipment')))
