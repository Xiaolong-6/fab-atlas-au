import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {buildIndex,results} from '../src/search.js'
import {places,setPlaces} from '../src/locations.js'
setPlaces(JSON.parse(readFileSync('data/geography.json')).places)
import {encode,readURL,selectionQuery,legacyDestination} from '../src/state.js'
const facilities=JSON.parse(readFileSync('data/facilities.json'))
const ids=new Map(facilities.map(d=>[d.id,d]))
const {indexed,options}=buildIndex(facilities)
const run=(q,params={})=>results(indexed,{q,caps:[],...params}).map(r=>r.d.id)
test('permanent IDs and coordinates',()=>{
  assert.equal(ids.size,facilities.length)
  for(const key of ids.keys())assert.match(key,/^[a-z0-9]+(-[a-z0-9]+)*$/)
  for(const [id,p] of Object.entries(places)){
    assert(ids.has(id))
    assert(p.coords[0]<-9&&p.coords[0]>-45&&p.coords[1]>110&&p.coords[1]<155)
  }
})
test('V2.5 additions have sourced map positions with precision labels',()=>{
  const additions=JSON.parse(readFileSync('research/v2.5/new-records.json'))
  for (const {facilityId} of additions) {
    const p=places[facilityId]
    assert(p, facilityId)
    assert(['site','campus','contact','area'].includes(p.kind))
    assert(p.level && p.source.startsWith('https://'))
  }
  assert.equal(places['innofocus-nano-manufacturing-plant'].kind,'area')
  assert.equal(places['neo-bionica-microfabrication'].kind,'campus')
  assert.equal(places['modular-photonics-glass-chip-manufacturing'].kind,'contact')
})
test('process synonyms do not mix evaporation and lithography',()=>{
  const ebl=facilities.filter(d=>d.fabrication.includes('Electron beam lithography (EBL)')).map(d=>d.id)
  for(const q of ['EBL','electron beam lithography','E-beam lithography','电子束曝光'])assert.deepEqual(run(q),ebl)
  assert.deepEqual(run('ALD'),run('atomic layer deposition'))
  assert.deepEqual(run('ICP–RIE'),run('ICP RIE'))
  const single=buildIndex([{...facilities[0],fabrication:['ICP-RIE','DRIE']}])
  assert.equal(results(single.indexed,{q:'RIE',caps:[]}).length,0)
})
test('Micro-X brand search preserves the compound name',()=>{
  for(const q of ['Micro-X','Micro X','MicroX'])assert.deepEqual(run(q),['micro-x-cnt-emitter-manufacturing'])
})
test('union, intersection and evidence ranking',()=>{
  const caps=['fabrication.ald','fabrication.photolithography']
  const all=run('',{caps}),any=run('',{caps,match:'any'})
  assert(all.length&&any.length>all.length)
  assert.deepEqual(any.slice(0,all.length),all)
  assert.deepEqual(run('',{caps,stage:'Projects'}),[])
  assert.deepEqual(run('Brisbane ALD'),run('ALD',{city:'Brisbane'}))
})
test('URL roundtrip and invalid fields',()=>{
  const allowed={city:['Brisbane'],region:[],category:[],type:[],node:[],phase:[]}
  const parse=q=>readURL(q,allowed,ids,options)
  const s=parse('?city=Brisbane&cap=fabrication.ald&cap=missing&selected=missing&map=street&view=split&q=EBL')
  assert.equal(s.caps.size,1)
  assert.equal(Object.hasOwn(s,"selected"),false)
  assert.deepEqual(parse(encode(s)),s)
  assert.equal(parse('?city=unknown&facility=no').facility,'')
  const old=parse('?panel=compare&selected='+facilities[0].id+'&diff=1')
  assert.equal(old.stage,'Fabs')
  assert.equal(old.panel,'')
  assert.equal(Object.hasOwn(old,'diff'),false)
  assert.equal(encode(old),'')
  const legacy=parse('?panel=compare&selected='+facilities[0].id+'&diff=1&city=Brisbane&cap=fabrication.ald')
  assert.equal(legacy.stage,'All')
  assert.equal(legacy.city,'Brisbane')
  assert.equal(legacy.caps.size,1)
  assert.deepEqual(parse(encode(legacy)),legacy)
  for(const panel of ['updates','hubs']){
    const resource=parse('?panel='+panel+'&tab=Downloads&city=Brisbane')
    assert.equal(resource.panel,panel)
    assert.equal(resource.tab,'')
    assert.deepEqual(parse(encode(resource)),resource)
  }
  const valid=parse('?panel=data&tab=Downloads&facility='+facilities[0].id+'&selected=ignored')
  assert.equal(valid.panel,'data')
  assert.equal(valid.tab,'Downloads')
  assert.equal(valid.facility,facilities[0].id)
  assert(!encode(valid).includes('selected='))
})
import {matchingSpecs,inventory} from '../src/catalog.js'
test('source coverage and inventory scope',()=>{
 for(const d of facilities){
  assert(d.accessModes.length)
  for(const spec of d.specs||[]){
    assert(d.sources.includes(spec.url))
    assert(spec.reviewed && spec.label && spec.detail)
    if(spec.range)assert(spec.range[0]<spec.range[1])
  }
 }
 assert.equal(inventory(facilities).length,facilities.reduce((n,d)=>n+d.optical.length+d.electrical.length+d.equipment.length+(d.specs||[]).length,0))
})
test('bind material, capacity and spectral filters to a single specification',()=>{
 const qmf=ids.get('queensland-microtechnology-facility')
 assert.equal(matchingSpecs(qmf,{material:'Sapphire',wafer:'≥ 300 mm'}).length,0)
 const epi={material:'SiC',wafer:'≥ 300 mm'}
 assert.match(matchingSpecs(qmf,epi)[0].label,/EpiFlx/)
 assert.equal(matchingSpecs(qmf,{...epi,materialRole:'substrate'}).length,0)
 assert.equal(matchingSpecs(qmf,{...epi,materialRole:'film/coating'}).length,1)
 assert.equal(matchingSpecs(qmf,{...epi,material:'Silicon',materialRole:'substrate'}).length,1)
 assert.equal(matchingSpecs(qmf,{...epi,material:'Silicon',materialRole:'film/coating'}).length,0)
 assert.equal(matchingSpecs(qmf,{...epi,metrology:'≥ 300 mm'}).length,0)
 assert.match(matchingSpecs(qmf,{material:'SiC',materialRole:'substrate',wafer:'≥ 150 mm'})[0].label,/STS Multiplex/)
 assert.match(matchingSpecs(qmf,{metrology:'≥ 300 mm'})[0].label,/VUV-VASE/)
 assert.equal(matchingSpecs(qmf,{wafer:'≥ 300 mm'}).length,1)
 assert(!run('',{caps:['fabrication.photolithography'],wafer:'≥ 200 mm'}).includes(qmf.id))
 assert(run('',{caps:['fabrication.photolithography'],wafer:'≥ 150 mm'}).includes(qmf.id))
 assert(run('',{caps:['fabrication.sic-epitaxy'],wafer:'≥ 300 mm'}).includes(qmf.id))
 const st=ids.get('anff-queensland-st-lucia')
 assert.equal(matchingSpecs(st,{metrology:'≥ 200 mm'})[0].label,'J.A. Woollam RC2')
 assert(!matchingSpecs(st,{metrology:'≥ 150 mm'}).some(t=>t.label.includes('Semiprobe')))
 assert(!matchingSpecs(ids.get('optofab-adelaide'),{wavelength:'1550 nm'}).length)
 assert(!matchingSpecs(ids.get('cope-device-fabrication-cleanroom'),{metrology:'≥ 150 mm'}).length)
 assert.deepEqual(matchingSpecs(st,{room:'ISO 6'}),matchingSpecs(st,{room:'Class 1,000'}))
 assert(!run('',{wavelength:'1550 nm'}).includes('queensland-photon-detector-characterisation-facility'))
 assert(!run('',{wafer:'≥ 150 mm'}).includes('opal-silicon-irradiation-service'))
 assert(run('',{access:'Trained use'}).includes('anff-queensland-st-lucia'))
})
import {csv,facilityRows,correction} from '../src/exports.js'
test('CSV escapes formula-like text, commas and quotes while preserving southern latitudes',()=>{
 assert.equal(csv([{a:'=X',b:'Alpha, "Beta"',c:-34.5}]),'\ufeff"a","b","c"\r\n"\'=X","Alpha, ""Beta""","-34.5"\r\n')
 assert.equal(facilityRows(facilities).length,facilities.length)
 const issue=new URL(correction(facilities[0]))
 assert.equal(issue.pathname,'/Xiaolong-6/fab-atlas-au/issues/new')
 assert(issue.searchParams.get('body').includes(facilities[0].id))
})

test('fixed laser lines are discrete and preserve continuous tuning ranges',()=>{
 const ecu=ids.get('spectroscopy-and-surface-science-research-facility')
 for(const nm of [205,266,355,532,710,1064])assert.equal(matchingSpecs(ecu,{wavelength:nm+' nm'}).length,1)
 for(const nm of [711,850,940,1063,1065])assert.equal(matchingSpecs(ecu,{wavelength:nm+' nm'}).length,0)
 const qld=ids.get('anff-queensland-st-lucia')
 assert.equal(matchingSpecs(qld,{instrument:'Heidelberg MLA150',wavelength:'390 nm'}).length,0)
 assert.equal(matchingSpecs(qld,{instrument:'Heidelberg MLA150',wavelength:'405 nm'}).length,1)
})
test('all specification IDs are unique and additional citations are tracked',()=>{
 const specs=facilities.flatMap(d=>d.specs||[])
 assert.equal(new Set(specs.map(t=>t.id)).size,specs.length)
 for(const d of facilities)for(const t of d.specs||[]){
   assert(t.id.startsWith(d.id+'-spec-'))
   for(const u of t.additionalUrls||[])assert(d.sources.includes(u))
 }
 assert(!ids.get('anff-queensland-st-lucia').specs.some(t=>t.label.includes('EBPG')))
 assert.match(ids.get('focused-ion-beam-facility').specs[0].label,/LYRA3 GM/)
})
import {census} from '../census/build.mjs'
test('Fab-first scope and stable group exports',()=>{
 const c=census(facilities)
 const rows=new Map(c.records.map(r=>[r.facilityId,r]))
 const fs=facilities.map(d=>({...d,census:rows.get(d.id)}))
 const {indexed,options}=buildIndex(fs),ids=new Map(fs.map(d=>[d.id,d]))
 const parse=q=>readURL(q,{city:['Brisbane']},ids,options)
 const counts=stage=>results(indexed,{q:'',caps:[],stage}).length
 assert.equal(counts('Fabs'),c.summary.documentedFabGroups)
 const member='modular-photonics-glass-chip-manufacturing'
 const hit=results(indexed,{q:'',caps:['fabrication.glass-microchip-fabrication'],stage:'Fabs'}).find(r=>r.d.id===member)
 assert.equal(hit.groupRepresentative.id,'optofab-macquarie')
 assert.equal(results(indexed,{q:'',caps:[],stage:'Fabs'}).filter(r=>r.d.census.countGroup===hit.d.census.countGroup).length,1)
 assert.equal(counts('Other'),c.summary.otherRecords)
 assert.equal(counts('Projects'),c.summary.projectRecords)
 assert.equal(counts('All'),fs.length)
 assert.equal(parse('').stage,'Fabs')
 assert.equal(parse('?city=Brisbane').stage,'All')
 const s=parse('?stage=Fabs&city=Brisbane')
 assert.equal(parse(encode(s)).stage,'Fabs')
})

import {facets,metrics} from '../src/catalog.js'
test('all structured specifications declare scope and parameter semantics',()=>{
 const validScope=new Set(['attributed','shared','partner','site-unconfirmed'])
 for(const d of facilities){
  for(const t of d.specs||[]){
   assert(validScope.has(t.scope),t.id)
   assert(/^\d{4}-\d{2}-\d{2}$/.test(t.reviewed),t.id)
   assert(new URL(t.url).protocol==='https:',t.id)
   if(t.range)assert(t.range.length===2&&t.range.every(n=>Number.isFinite(n)&&n>0)&&t.range[0]<t.range[1],t.id)
   if(t.fixedWavelengths)assert(t.fixedWavelengths.every(n=>Number.isFinite(n)&&n>0),t.id)
   assert(['A','Indexed','Conflicting'].includes(t.evidenceLevel),t.id)
   assert(Array.isArray(t.capabilityRefs))
   for(const r of t.capabilityRefs)assert(d[r.field]?.some(x=>x.split(':')[0].trim()===r.label),t.id)
   if(t.diameter!==undefined){assert(Number.isFinite(t.diameter)&&t.diameter>0,t.id);assert(['process','metrology','chamber'].includes(t.diameterKind),t.id)}
   if(t.feature!==undefined){assert(t.feature>0);assert(['reported-feature','process-resolution'].includes(t.featureKind),t.id)}
   if(t.material?.length)assert(['substrate','film','mixed','device','ingot','resist','unspecified'].includes(t.materialRole),t.id)
   for(const c of t.cleanroom||[])assert(['ISO 5','ISO 6','ISO 7','Class 100','Class 1,000','Class 10,000'].includes(c),t.id)
  }
 }
 const a=facets(facilities)
 assert(a.wafer.includes('≥ 300 mm'))
 assert(a.metrology.includes('≥ 300 mm'))
 assert(!a.instrument.includes('Transmission spectroscopy & ellipsometry'))
 const legacy=facets(facilities,true)
 assert(legacy.instrument.includes('Transmission spectroscopy & ellipsometry'))
 assert.equal(readURL('?wavelength=5000+nm',legacy,ids,options).wavelength,'5000 nm')
 for(const [key,values] of Object.entries(a))if(key!=='access')for(const v of values)
  assert(facilities.some(d=>matchingSpecs(d,{[key]:v})?.length),key+' '+v)

 assert(!matchingSpecs(ids.get('optofab-adelaide'),{instrument:'Transmission spectroscopy & ellipsometry'}).length)
 const state=readURL('?wafer=%E2%89%A5+300+mm&room=Class+1%2C000',a,ids,options)
 assert.equal(state.wafer,'≥ 300 mm');assert.equal(state.room,'ISO 6')
 const values=metrics(ids.get('queensland-microtechnology-facility').specs[1])
 for(const text of ['Silicon (substrate)','SiC (film/coating)','300 mm process wafer diameter'])assert(values.includes(text))
 for(const d of facilities)for(const t of d.specs||[]){
  if(t.materialRole==='mixed')assert.deepEqual(Object.keys(t.materialRoles).sort(),[...t.material].sort())
  if(t.diameterKind==='process')assert(t.capabilityRefs.length,t.id)
 }
})
test('documented capability and process queries select the correct operation',()=>{
 const qmf='queensland-microtechnology-facility'
 const aibn='anff-queensland-st-lucia'
 const mcn='melbourne-centre-for-nanofabrication'
 const physics='school-of-physics-cleanrooms'
 assert.deepEqual(run('',{caps:['fabrication.ebeam-evaporation'],wafer:'≥ 150 mm'}),[qmf])
 assert.deepEqual(run('',{caps:['fabrication.rie'],wafer:'≥ 200 mm'}),[aibn])
 assert.deepEqual(run('',{caps:['fabrication.sic-epitaxy'],material:'Silicon',materialRole:'substrate',wafer:'≥ 300 mm'}),[qmf])
 assert(!run('',{caps:['fabrication.sic-epitaxy'],material:'AlN',wafer:'≥ 300 mm'}).includes(qmf))
 assert(run('',{caps:['fabrication.hot-embossing'],feature:'≤ 50 nm'}).includes(mcn))
 for(const id of [mcn,physics])assert(run('',{caps:['fabrication.photolithography']}).includes(id))
 assert(run('EBL').includes(physics))
 const projects=readURL('?stage=Projects&wafer=%E2%89%A5+150+mm&materialRole=substrate',facets(facilities),ids,options)
 assert(!projects.materialRole&&!projects.wafer)
})
test('Resources carry explorer filters into permanent URLs without forwarding panel state',()=>{
  const filters='?stage=Fabs&city=Perth&cap=fabrication.ald&cap=fabrication.photolithography&match=any&view=list'
  const legacy=filters+'&panel=data&tab=History&source=ignored'
  assert.equal(selectionQuery(legacy),filters)
  assert.equal(legacyDestination(legacy),'data/'+filters+'#history')
  assert.equal(legacyDestination('?panel=data&tab=Contribute'),'data/#contribute')
  assert.equal(legacyDestination('?panel=data&tab=Downloads'),'downloads/')
  assert.equal(legacyDestination('?panel=data&tab=unexpected'),'data/')
  assert.equal(legacyDestination('?panel=hubs&tab=Downloads'),'hubs/')
  assert.equal(legacyDestination('?panel=updates&q=thin%20film'),'updates/?q=thin+film')
  assert.equal(legacyDestination('?panel=compare'),'')
  assert.equal(legacyDestination('?panel=updates&facility='+facilities[0].id),'')
  assert.equal(legacyDestination('?panel=//example.org'),'')
})
