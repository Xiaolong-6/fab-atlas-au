// The same source records feed the interactive explorer and the crawlable pages.
import {mkdirSync,readFileSync,writeFileSync,existsSync,cpSync,rmSync} from 'node:fs'
import {correction,csv,facilityRows,pinFields} from '../src/exports.js'
import {pinLabel} from '../src/map.js'
import {isProject} from '../src/data.js'
import {inventory,specHTML,scopeLabels,evidenceQualifier} from '../src/catalog.js'
import {places,setPlaces} from '../src/locations.js'
import {esc,safeHref} from '../src/text.js'
import {execFileSync} from 'node:child_process'
import {buildIndex} from '../src/search.js'
import {buildMonitor} from '../monitoring/page.mjs'
import {buildMaintenance} from '../maintenance/page.mjs'
import {census} from '../census/build.mjs'
import {createHash} from 'node:crypto'
import {buildDirectoryPages} from './directory-pages.mjs'
import {report, resourceMenu} from './resources.mjs'
import {buildDiscovery} from '../discovery/page.mjs'
const base='https://xiaolong-6.github.io/fab-atlas-au/'
const records=JSON.parse(readFileSync('data/facilities.json'))
const geo=JSON.parse(readFileSync('data/geography.json'));setPlaces(geo.places)
if(records.some(r=>!geo.cities[r.city]))throw Error('Unmapped city state')
const censusData=census(records)
const censusRows=censusData.records,censusSummary=censusData.summary
const censusById=new Map(censusRows.map(r=>[r.facilityId,r]))
const recordById=new Map(records.map(r=>[r.id,r]))
if(!existsSync('data/audit.json'))throw Error('Missing audit snapshot: run python3 -B -m scripts.audit_store restore')
if(!existsSync('discovery/state.json'))throw Error('Missing operational state: run python3 -B -m scripts.ops_store restore')
const rawAudit=JSON.parse(readFileSync('data/audit.json'))
const monitorByFacility=new Map((rawAudit.monitor?.facilities||[]).map(r=>[r.facilityId,r]))
const moduleFiles=['app.js','navigation.js','selection.js','updates.js','data.js','search.js','state.js','catalog.js','insights.js','records.js','map.js','locations.js','ui.js','exports.js','inventory.js','text.js']
const sourcePath=f=>moduleFiles.includes(f)||['index.html','atlas.css'].includes(f)?'src/'+f:['facilities.json','audit.json','marks.json','independent.json','geography.json','reviewed-sources.json'].includes(f)?'data/'+f:f
// Fresh output, not a second curated source. All legacy public URLs remain stable.
rmSync('public',{recursive:true,force:true})
mkdirSync('public')
cpSync('assets','public/assets',{recursive:true})
for(const file of [...moduleFiles,'atlas.css','facilities.json','audit.json','marks.json','independent.json','geography.json','reviewed-sources.json'])cpSync(sourcePath(file),'public/'+file)
const releaseMeta=JSON.parse(readFileSync('version.json'))
const revision=createHash('sha256').update([...moduleFiles,'index.html','atlas.css','facilities.json','census/registry.json','audit.json','marks.json','independent.json','geography.json','reviewed-sources.json','version.json','src/text.js','census/build.mjs','scripts/build.mjs','scripts/resources.mjs','scripts/hubs.mjs','scripts/directory-pages.mjs'].map(f=>readFileSync(sourcePath(f))).reduce((a,b)=>Buffer.concat([a,b]),Buffer.alloc(0))).digest('hex').slice(0,16)
const releaseDir='release/'+revision+'/'
const versioned=f=>releaseDir+f
const html=readFileSync('src/index.html','utf8').replace('<!-- resources -->',resourceMenu()).replace('href="atlas.css"','href="'+versioned('atlas.css')+'"').replace('src="app.js"','src="'+versioned('app.js')+'"')

const mark=html.match(/<nav>(<svg.*?<\/svg>)/)[1]
const slug=v=>v.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'')
const urls=[]
const paths=new Set()
function write(name,content){
  if(paths.has(name))throw Error('Duplicate '+name)
  paths.add(name)
  mkdirSync('public/'+name.slice(0,name.lastIndexOf('/')+1),{recursive:true})
  writeFileSync('public/'+name,content)
}
function meta(path,title,description){
  const url=base+path
  urls.push(url)
  return `<link rel="license" href="${base}LICENSE.txt"><link rel="canonical" href="${url}"><meta property="og:url" content="${url}">
  <meta property="og:type" content="website"><meta property="og:site_name" content="Fab Atlas Australia">
  <meta property="og:title" content="${esc(title)}"><meta property="og:description" content="${esc(description)}">
  <meta property="og:image" content="${base}share.png"><meta property="og:image:alt" content="Fab Atlas Australia · Semiconductor cleanrooms and micro/nanofabrication">
  <meta name="twitter:card" content="summary_large_image">`
}
function page(path,title,desc,body){
  const root='../'.repeat(path.split('/').length-1)
  write(path+'index.html',`<!doctype html><html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
  <title>${esc(title)} | Fab Atlas Australia</title><meta name="description" content="${esc(desc)}">
  ${meta(path,title,desc)}<link rel="stylesheet" href="${root}${versioned("atlas.css")}"></head>
  <body class="archive">
  <header><nav><a href="${root}" class="wordmark">${mark}Fab Atlas<span>Australia</span></a>
    <a href="${root}" class="push">← Explorer</a>${resourceMenu(root,path)}</nav></header>
  <noscript><style>.needsJS{display:none!important}</style></noscript>
  <script type="module" src="${root}${versioned('navigation.js')}"></script>
  <main>${body}</main></body></html>`)
}
function list(items,prefix){
  return items.map(d=>`<div class="box directoryItem"><a href="${prefix}facilities/${d.id}/">${esc(d.name)}</a><small>${esc(d.city)} · ${esc(d.host)} · ${esc(d.stage)}</small><p>${esc(d.overview||d.highlight)}</p></div>`).join('')
}
const link=(url,label)=>`<a href="${esc(url)}">${esc(label)}</a>`
const block=(title,body)=>`<div class="box fact"><h2>${esc(title)}</h2>${body||'<span class="unknown">Unknown</span>'}</div>`
const tags=items=>'<div class="tags">'+items.map(t=>'<span>'+esc(t)+'</span>').join('')+'</div>'
function operationsReview(decision) {
  const values = [decision.operationStatus, decision.operationNote].filter(Boolean)
  return values.length ? block('Operations review', values.map(esc).join('<br>')) : ''
}
function monitorFields(m) {
  const active = m?.failover?.active
  return {
    monitorStatus: m?.status || 'unverified',
    monitorAt: rawAudit.monitor?.at || null,
    effectiveStatus: m?.failover?.scope || m?.recentStatus || m?.status || 'unverified',
    activeReadAt: active?.lastRead || null,
    expiresAt: active?.expiresAt || null,
    activeSource: active?.url || null,
    route: m?.failover?.route || null,
  }
}
function monitorHTML(fields, id) {
  const labels = {
    facility: 'Facility-specific evidence', project: 'Project-specific evidence',
    documentary: 'Documentary evidence only', unverified: 'No current matching evidence',
  }
  const lines = [
    '<strong>' + esc(labels[fields.effectiveStatus]) + '</strong>',
    'Monitoring snapshot · ' + esc(fields.monitorAt || 'Pending'),
  ]
  if (fields.activeSource) {
    lines.push('Last matched reading · ' + esc(fields.activeReadAt || 'Unknown'),
      'Expires · ' + esc(fields.expiresAt || 'Unknown'),
      link(fields.activeSource, 'Source ↗') + ' · ' + esc(fields.route))
  }
  lines.push(link('../../monitor/#' + id, 'Review source evidence →'))
  return lines.join('<br>')
}
const {options,indexed}=buildIndex(records)
for(const {d,keys} of indexed){
  const p=places[d.id],addr=d.address
  const monitor=monitorByFacility.get(d.id),decision=censusById.get(d.id)
  const monitoring=monitor?monitorHTML(monitorFields(monitor),d.id):link('../../monitor/','Automated monitoring →')
  const address=addr?.address?esc(addr.address)+'<br><small>'+esc(addr.level)+'</small>'+link(addr.url,'Address source ↗')+(addr.support?link(addr.support,'Context ↗'):''):'Site address unconfirmed'
  const pin=p?'<small>'+esc(pinLabel(p))+'</small>'+link('https://www.google.com/maps/search/?api=1&query='+encodeURIComponent(p.query||p.coords.join(',')),'Google Maps ↗')+link(p.source,'Pin source ↗'):''
  const fab=[...keys].filter(k=>options.get(k).field==='fabrication').map(k=>link('../../techniques/'+slug(k.slice(12))+'/',options.get(k).label)).join('')
  const desc=[d.host,d.city,d.overview||d.highlight].join(' · ')
  page('facilities/'+d.id+'/',d.name+' · '+d.city,desc,`
    <div class="actions">${link('../../cities/'+slug(d.city)+'/',d.city)}<span class="pill">${esc(d.stage)}</span><small>${esc(d.type)}</small></div>
    <h1>${esc(d.name)}</h1><p>${esc(d.host)} · ${esc(d.category)}</p>
    <div class="actions">${link('../../?facility='+d.id,'Open in explorer')}${link(correction(d),'Report error ↗')}</div>
    <div class="facts">${block('Census classification',esc(decision.classification)+'<p>'+esc(decision.rationale)+'</p>'+(decision.countGroup?link('../../fabs/'+decision.countGroup+'/', 'Physical Fab group →'):''))}${operationsReview(decision)}${block('Overview',esc(d.overview||d.highlight))}${block('Location',address+pin)}
    ${isProject(d)?block('Planned scope',tags(d.planned))+block('Milestones',d.milestones.map(esc).join('<br>')+(d.milestoneReviewDue?'<p>Review due '+esc(d.milestoneReviewDue)+'; status unchanged pending evidence.</p>':'')):block('Fabrication',fab)+['Optical characterisation','Electrical characterisation','Other equipment'].map((t,i)=>{const a=[d.optical,d.electrical,d.equipment][i];return block(t,a.length?tags(a):'')}).join('')}
    ${block('External access',tags(d.accessModes)+'<p>'+esc(d.access||'Unknown')+'</p>')}
    ${(d.updates?.length?block('Recent updates',d.updates.map(esc).join('<br>')):'')+block('Technical specifications',specHTML(d,esc))}${block('Automated source monitoring',monitoring)}${block('Evidence sources','<small>Curated evidence review '+esc(d.reviewed)+'</small>'+d.sources.map((u,i)=>link(u,(i+1)+' · '+new URL(u).hostname+' ↗')).join(''))}</div>
    <p class="hint">Unknown means the available documentation did not confirm this capability. Confirm availability and visitor access with the operator.</p>`)
}
function collection(path,title,items,query){
  page(path,title,title+' · '+items.length+' directory records in Australia.',`<h1>${esc(title)}</h1><div class="actions">${link('../../?'+query,'View in explorer')}<small>${items.length} records</small></div>${list(items,'../../')}`)
}
for(const city of new Set(records.map(d=>d.city))){
  collection('cities/'+slug(city)+'/',city+' · Facilities and projects',records.filter(d=>d.city===city),'city='+encodeURIComponent(city))
}
for(const [k,o] of options){
  if(o.field==='fabrication')collection('techniques/'+slug(k.slice(12))+'/',o.label+' in Australia',indexed.filter(r=>r.keys.has(k)).map(r=>r.d),'cap='+encodeURIComponent(k))
}
// Preserve published technique URLs when their last active capability is withdrawn.
const legacyTechniques = {
  '3d-laser-nanoprinting': 'centre-for-atomaterials-and-nanomanufacturing',
  'laser-patterning': 'centre-for-atomaterials-and-nanomanufacturing',
  'diamond-synthesis': 'quantum-diamond-foundry',
  embossing: 'across-microfluidic-chip-fabrication',
}
for(const [key,id] of Object.entries(legacyTechniques)){
  if(paths.has('techniques/'+key+'/index.html')) continue
  const record=recordById.get(id)
  const title=key.replaceAll('-', ' ')+' · Fabrication status under review'
  page('techniques/'+key+'/',title,record.reviewNote,
    '<h1>'+esc(title)+'</h1><p>'+esc(record.reviewNote)+'</p>'+link('../../facilities/'+id+'/',record.name))
}
const items=inventory(records)
write('facilities.csv',csv(facilityRows(records.map(d=>({...d,census:censusById.get(d.id)})))))
write('equipment.csv',csv(items))
write('equipment.json',JSON.stringify(items,null,2))
page('equipment/','Equipment and specifications','Browse equipment records and linked specifications in Australia.',
  '<h1>Equipment and specifications</h1><p>Inventory entries link to facility records. Specifications identify cited evidence and attribution; indexed or conflicting sources are labelled. Shared equipment and related entries can appear more than once.</p>'+
  `<div id="inventoryTools" class="actions">
    <input class="needsJS" id="lookup" type="search" placeholder="Search equipment, facility or city" aria-label="Search equipment">
    <select class="needsJS" id="inventoryCategory" aria-label="Equipment category">
      <option value="">All categories</option><option value="electrical">Electrical</option>
      <option value="optical">Optical</option><option value="equipment">Other equipment</option>
      <option value="specification">Specifications</option>
    </select>
    <small id="inventoryCount" aria-live="polite">${items.length} entries</small>
    ${link('../equipment.csv','Full CSV ↓')}${link('../equipment.json','Full JSON ↓')}
  </div>`+
  items.sort((a,b)=>a.instrument.localeCompare(b.instrument)).map(t=>{
    const evidence = t.specId
      ? tags([evidenceQualifier(t) || t.evidence, scopeLabels[t.scope] || 'Scope unconfirmed'])
      : ''
    return '<div class="box directoryItem"><small data-category="'+esc(t.category)+'">'+esc(t.category)+' · '+esc(t.city)+' · '+esc(t.reviewed)+'</small><h2>'+esc(t.instrument)+'</h2>'+evidence+'<p>'+esc(t.description)+'</p>'+link('../facilities/'+t.facilityId+'/'+(t.specId?'#'+t.specId:''),t.facility)+(t.specId?t.sources.map((url,i)=>link(url,'Source '+(i+1)+' ↗')).join(' '):'')+'</div>'
  }).join('')+
  '<script type="module" src="../'+versioned('inventory.js')+'"></script>')
const repairRoot='research/v2.5.1/'
const sourceReview=JSON.parse(readFileSync(repairRoot+'source-review.json'))
const repairSummary=JSON.parse(readFileSync(repairRoot+'summary.json'))
const countedGroups=censusData.groups
const groupRows=countedGroups.map(g=>{
 const r=recordById.get(g.representativeId),m=monitorByFacility.get(r.id)
 const decision = censusById.get(g.representativeId)
 return {
   ...g, name:r.name, city:r.city, host:r.host, representativeType:r.type,
   operationStatus:decision.operationStatus, operationNote:decision.operationNote,
   ...pinFields(r.id), ...monitorFields(m),
 }
})
// Preserve each decision–source association, even for shared documents.
// Matching a different record's anchors never validates this decision.
const citations = censusRows.flatMap(d => {
 const monitor=monitorByFacility.get(d.facilityId)
 const active=monitor?.failover?.active
 return d.evidenceUrls.map(url => {
   const reading=rawAudit.sources[url] || rawAudit.supplementarySources[url]
   if(!reading || reading.retired)throw Error('Missing active census citation '+url)
   const evidence=monitor.evidence.filter(e=>e.url===url)
   return {
     facilityId:d.facilityId,countGroup:d.countGroup,url,
     sourceList:recordById.get(d.facilityId).sources.includes(url)?'record primary':rawAudit.sources[url]?'another record primary':'supplementary',
     result:reading.result,lastAttempt:reading.lastAttempt||null,lastRead:reading.read||null,
     contracts:evidence.map(e=>e.contractId),recentScopes:[...new Set(evidence.filter(e=>e.recentMatch).map(e=>e.scope))],
     activeForRecord:active?.url===url,activeUrl:active?.url||null,activeScope:active?.scope||null,
     activeCitedByDecision:active ? d.evidenceUrls.includes(active.url) : null,
   }
 })
})
write('census-sources.json',JSON.stringify({version:releaseMeta.version,at:rawAudit.monitor.at,citations},null,2))
write('census-sources.csv',csv(citations))
write('census.json',JSON.stringify(censusData,null,2))
write('census.csv',csv(censusRows.map(r=>({...r,evidenceUrls:r.evidenceUrls.join(' | ')}))))
write('fab-groups.json',JSON.stringify({schemaVersion:censusData.schemaVersion,version:censusData.version,reviewedAt:censusData.reviewedAt,groups:groupRows},null,2))
write('fab-groups.csv',csv(groupRows.map(g=>({...g,memberIds:g.memberIds.join(' | ')}))))
for(const g of groupRows){
 const members=g.memberIds.map(id=>recordById.get(id))
 page('fabs/'+g.id+'/',g.name+' · Fab group','Documented physical fabrication group: '+g.name,
 '<h1>'+esc(g.name)+'</h1><p>'+esc(g.city)+' · '+esc(g.classification)+'</p><p class="hint">Group '+esc(g.id)+' · One provisional physical fabrication group, not a confirmed count of cleanrooms or operating status.</p>'+
 '<div class="actions">'+link('../../census/','Fab census')+'</div>'+
 '<div class="facts">'+operationsReview(g)+block('Representative monitoring',monitorHTML(g,g.representativeId))+'</div>'+
 '<h2>Member records</h2>'+list(members,'../../')+
 '<h2>Counting evidence</h2>'+g.memberIds.map(id=>{const r=censusById.get(id);return block(r.name,esc(r.rationale)+'<div class="actions">'+r.evidenceUrls.map((u,i)=>link(u,'Source '+(i+1)+' ↗')).join('')+'</div>')}).join(''))
}
function groupSection(classification, id, nav, title) {
  const groups = groupRows.filter(g => g.classification === classification)
    .sort((a,b) => a.city.localeCompare(b.city) || a.name.localeCompare(b.name))
  const body = groups.map(g => `<div class="directoryItem box">
    ${link('../fabs/'+g.id+'/',g.name)}
    <small>${esc(g.city)} · ${g.memberIds.length} ${g.memberIds.length===1?'record':'records'}${g.operationStatus?' · '+esc(g.operationStatus):''}</small>
  </div>`).join('')
  return {id, nav, title:title+' · '+groups.length, body}
}
const otherClasses = Object.entries(censusSummary.classes)
  .filter(([name])=>!['Semiconductor/general fab','Specialised device fab'].includes(name))
  .map(([name,n])=>`<details class="box directoryItem"><summary>${esc(name)} · ${n}</summary>
    ${censusRows.filter(r=>r.classification===name).map(r=>`<div class="directoryItem">
      ${link('../facilities/'+r.facilityId+'/',r.name)}<p>${esc(r.rationale)}</p>
      ${r.countGroup?link('../fabs/'+r.countGroup+'/','Related physical group'):''}
    </div>`).join('')}</details>`).join('')
const censusDownloads = [
  ['fab-groups','Physical Fab groups'], ['census','All decisions'], ['census-sources','Citation checks']
].map(([file,label])=>`<div class="row downloadRow"><b>${label}</b>
  ${['csv','json'].map(format=>`<a href="../${file}.${format}" aria-label="${label} ${format.toUpperCase()}">${format.toUpperCase()} ↓</a>`).join('')}</div>`).join('')
page('census/','Australian fab census','Documentary census of Australian fabrication groups and separately classified directory records.',
  `<h1>Australian fab census</h1>
   <p>Each physical Fab group counts once, with a stable ID and one representative. These preliminary counts do not establish how many fabs operate today or how many cleanrooms they have.</p>
   <p class="hint">V${esc(releaseMeta.version)} · Classification reviewed ${esc(censusData.reviewedAt)}</p>
   <div class="totals">
     <div><b>${censusSummary.documentedFabGroups}</b>Fab groups</div>
     <div><b>${censusSummary.classes['Semiconductor/general fab']}</b>Semiconductor / general</div>
     <div><b>${censusSummary.classes['Specialised device fab']}</b>Specialised</div>
     <div><b>${censusSummary.projectRecords}</b>Projects</div>
   </div>` + report([
    groupSection('Semiconductor/general fab','general','Semiconductor / general','Semiconductor and general Fabs'),
    groupSection('Specialised device fab','specialised','Specialised Fabs','Specialised device Fabs'),
    {id:'other',title:'Other records and projects',nav:'Other & projects',
     body:`<p>${censusSummary.otherRecords} other records, including shared facilities, and ${censusSummary.projectRecords} projects are excluded from the Fab count.</p>`+otherClasses},
    {id:'census-downloads',title:'Census downloads',body:
      '<p>Citation checks connect each decision to its exact URLs. A readable page may lack the required evidence. An alternative source can identify a facility without supporting every claim.</p>'+
      censusDownloads+'<div class="actions">'+link('../monitor/','Facility monitoring →')+link('../discovery/','Fab discovery →')+'</div>'}
  ]))
buildDirectoryPages({page,records,runs:rawAudit.runs,versioned})
const latestAudit=rawAudit.runs[0]
const auditBrief=Object.fromEntries(['at','events','read','total','recovery','releaseProbe'].filter(k=>latestAudit[k]!==undefined).map(k=>[k,latestAudit[k]]))
write(releaseDir+'audit-summary.json',JSON.stringify(auditBrief))
const health=JSON.parse(readFileSync('automation/health-state.json'))
const aiRepair=JSON.parse(readFileSync('maintenance/ai-repair-state.json'))
write('automation-health.json',JSON.stringify(health,null,2))
write('ai-repair.json',JSON.stringify(aiRepair,null,2))
buildMonitor({health,aiRepair,groupRows,monitor:rawAudit.monitor,aiState:JSON.parse(readFileSync('discovery/ai-state.json')),write,page,esc,link,csv})
buildMaintenance({releaseMeta,records,state:existsSync('maintenance/state.json')?JSON.parse(readFileSync('maintenance/state.json')):null,write,page,esc,link,csv})
const fundingEvents=JSON.parse(execFileSync('python3',['-B','-m','discovery.events','--json'],{encoding:'utf8'}))
write('funding-events.json',JSON.stringify(fundingEvents,null,2))
buildDiscovery({reviewWatch:JSON.parse(execFileSync('python3',['-B','-m','discovery.revalidation','--export'],{encoding:'utf8',maxBuffer:10_000_000})),fundingEvents,aiState:existsSync('discovery/ai-state.json')?JSON.parse(readFileSync('discovery/ai-state.json')):null,state:JSON.parse(readFileSync('discovery/state.json')),registry:JSON.parse(readFileSync('discovery/registry.json')),write,page,esc,link,csv})
const sourceById=new Map(records.map(d=>[d.id,d]))
write('source-review.json',JSON.stringify({summary:repairSummary,records:sourceReview},null,2))
write('source-review.csv',csv(sourceReview.map(r=>({...r,affectedFacilityIds:r.affectedFacilityIds.join(' | '),relatedFacilityIds:(r.relatedFacilityIds||[]).join(' | '),alternatives:r.alternatives.map(a=>a.url+' ['+a.mode+'] '+a.scope).join(' | '),activeReplacementUrls:r.activeReplacementUrls.join(' | ')}))))
function reviewSection(id,title,items) {
  const body = items.map(r=>'<details class="box directoryItem"><summary><b>'+r.id+'. '+esc(r.title)+'</b> · '+esc(r.decision)+'</summary><p><strong>V2.5 result:</strong> '+esc(r.baselineResult)+' · <strong>Evidence:</strong> '+esc(r.evidenceMode)+(r.snapshotAge?' · snapshot '+esc(r.snapshotAge):'')+'</p>'+
    '<p>'+esc(r.evidence)+'</p><p>'+link(r.originalUrl,'Original: '+new URL(r.originalUrl).hostname+' ↗')+'</p>'+
    (r.alternatives.length?'<h3>Supporting or replacement evidence</h3>'+r.alternatives.map(a=>'<p>'+link(a.url,new URL(a.url).hostname+' ↗')+' · '+esc(a.mode)+' — '+esc(a.scope)+'</p>').join(''):'')+
    (r.activeReplacementUrls.length?'<div class="actions">'+r.activeReplacementUrls.map((u,i)=>link(u,'Active replacement '+(i+1)+' ↗')).join('')+'</div>':'')+
    '<div class="actions">'+[...new Set([...r.affectedFacilityIds,...(r.relatedFacilityIds||[])])].map(id=>link('../facilities/'+id+'/',sourceById.get(id)?.name||id)).join('')+'</div><small>'+esc(r.countEffect)+'</small></details>').join('')
  return {id, nav:title, title:title+' · '+items.length, body}
}
page('sources/','Source verification archive · V2.5.1','Source-by-source review of the 55 incomplete V2.5 checks and replacement evidence.',
  '<h1>Source verification archive</h1><p>This review covers the 55 incomplete checks from V2.5. For the latest evidence, see '+link('../monitor/','facility monitoring')+'.</p>'+
  '<p class="hint">V2.5.1 · 19 December 2026 · Counts reflect the directory at the time of review.</p>'+
  '<div class="totals"><div><b>'+repairSummary.reviewedSources+'</b>Original failures reviewed</div><div><b>'+repairSummary.replacementOriginalUrls+'</b>Original URLs replaced</div><div><b>'+repairSummary.affectedFacilityRecords+'</b>Facility records reviewed</div><div><b>'+repairSummary.documentedFabGroups+'</b>Fab groups at review</div></div>'+
  '<div class="actions">'+link('../source-review.csv','Review CSV ↓')+link('../source-review.json','Review JSON ↓')+'</div>'+
  report([
    reviewSection('retained','Retained sources',sourceReview.filter(r=>r.decision.startsWith('Retain'))),
    reviewSection('replaced','Replaced sources',sourceReview.filter(r=>r.decision.startsWith('Replace'))),
    {id:'method',title:'Review method',body:
      '<p>In V2.5, 164 of 219 sources were readable. Of the 55 incomplete checks, reviewers retained 39 sources with relevant body evidence and seven with indexed, alternate or context-only evidence. They replaced nine active URLs.</p>'+
      '<p>Public web retrieval may use cached snapshots. Indexed documents are not live readings. Replacement cannot certify commissioning, independent fab identity, tool availability or live access.</p>'+
      '<div class="actions">'+link('https://github.com/Xiaolong-6/fab-atlas-au/tree/main/research/v2.5.1','Review dossier ↗')+link('../census/','Current Fab census →')+'</div>'+
      '<h3>Latest automated check</h3>'+
      '<p><strong>'+ (latestAudit.recovery?'Targeted recovery (prior observations retained)':latestAudit.releaseProbe?.mode==='registry reconciliation'?'Registry reconciliation (prior bot readings; no new requests)':'Automated source check') +':</strong> '+latestAudit.read+'/'+latestAudit.total+' readable · '+esc(latestAudit.at.slice(0,10))+' '+esc(latestAudit.at.slice(11,16))+' UTC. These totals count successful automated reads only; the historical review does not change them.</p>'}
  ]))
page('guide/','User guide','Browse the census, find facilities, check evidence and download data.',readFileSync('docs/guide.html','utf8')+'<p class="hint">'+link('../license/','License and third-party rights')+'</p>')
page('license/','License and third-party rights','MITNC-1.0 license and third-party rights for Fab Atlas Australia.',`<h1>License and third-party rights</h1><p>Fab Atlas Australia original material is distributed under MITNC-1.0, to the extent the copyright holder holds those rights. Third-party content retains its own rights and licenses.</p><div class="actions">${link('../LICENSE.txt','Full MITNC-1.0 license')}${link('../THIRD_PARTY_NOTICES.txt','Third-party notices')}${link('../assets/leaflet/LICENSE','Leaflet BSD 2-Clause license')}</div><p>This is a custom source-available license, not an OSI-approved open-source license. The reservation of rights and crawler directives are distinct from technical access control. This project has no host-root robots.txt policy under its control.</p><p>${link('../robots-host-root.example.txt','Host-root robots.txt example')} · ${link('../sitemap.xml','Sitemap')}</p>`)
write('LICENSE.txt',readFileSync('LICENSE','utf8'))
write('THIRD_PARTY_NOTICES.txt',readFileSync('THIRD_PARTY_NOTICES.md','utf8'))
const title='Australian Semiconductor Cleanrooms & Micro/Nanofabrication Facilities'
const description='Explore Australian fabrication, optical and electrical characterisation, external access and planned projects.'
write('index.html',html.replace('<body>',meta('',title,description)+'<body>').replace('<div id=cards></div>','<div id=cards>'+list(groupRows.map(g=>recordById.get(g.representativeId)),'')+'</div>').replace('Documented Fab groups, other records and projects across Australia.',censusSummary.documentedFabGroups+' documented Fab groups · '+censusSummary.otherRecords+' other records · '+censusSummary.projectRecords+' projects').replace('<noscript>','<noscript><style>.toolbar,#stages,#filterSlot,#mapPanel,.bar{display:none!important}#workspace{display:block}</style>'))
write('sitemap.xml','<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+urls.map(u=>'<url><loc>'+esc(u)+'</loc></url>').join('\n')+'</urlset>')
// A project-path robots.txt is not an origin-level policy. Publish a clearly named template instead.
write('robots-host-root.example.txt',readFileSync('docs/robots-host-root.example.txt','utf8'))
for(const d of records)if(!existsSync('public/facilities/'+d.id+'/index.html'))throw Error(d.id)
console.log('Built',records.length,'profiles and',urls.length,'sitemap URLs')
const map=html.match(/<svg id=overview[\s\S]*?<\/svg>/)[0]
write('social.html',`<!doctype html><meta charset="utf-8"><style>body{margin:0;background:#103846;color:white;display:flex;align-items:center;font:600 36px Arial;height:630px}div{padding-left:67px;width:580px}h1{font-size:57px;line-height:1.13;letter-spacing:-2px}small{color:#55dfc2}#overview{width:530px}svg{vertical-align:middle}</style><div>${mark} Fab Atlas <small>Australia</small><h1>Semiconductor cleanrooms &amp; micro/nanofabrication</h1><small>${censusSummary.documentedFabGroups} documented Fab groups</small></div>${map}`)

// Physical content-addressed paths keep HTML, JS and census data in a single release.
for(const file of [...moduleFiles,'atlas.css','facilities.json','audit.json','marks.json','independent.json','geography.json','reviewed-sources.json']){
  write(releaseDir+file,readFileSync(sourcePath(file),'utf8'))
}
write(releaseDir+'census.json',JSON.stringify(censusData,null,2))
