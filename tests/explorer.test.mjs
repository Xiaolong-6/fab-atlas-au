import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {buildIndex,results} from '../src/search.js'
import {places,setPlaces} from '../src/locations.js'
setPlaces(JSON.parse(readFileSync('data/geography.json')).places)
import {encode,readURL} from '../src/state.js'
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
 assert.match(matchingSpecs(qmf,{material:'SiC',wafer:'≥ 300 mm'})[0].label,/EpiFlx/)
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
 assert.equal(counts('Other'),c.summary.otherRecords)
 assert.equal(counts('Projects'),c.summary.projectRecords)
 assert.equal(counts('All'),fs.length)
 assert.equal(parse('').stage,'Fabs')
 assert.equal(parse('?city=Brisbane').stage,'All')
 const s=parse('?stage=Fabs&city=Brisbane')
 assert.equal(parse(encode(s)).stage,'Fabs')
})
