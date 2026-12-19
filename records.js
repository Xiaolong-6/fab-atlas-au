import {$,esc,show,modal,share} from './ui.js'
import {facilities,marks,hubKeys,summary,isProject} from './data.js'
import {locationActions,placeOf} from './map.js'
import {correction} from './exports.js'
import {specHTML,metrics} from './catalog.js'
import {tokens,contains,normalise} from './search.js'
const icon=(d,n=18)=>'<svg width="'+n+'" height="'+n+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="'+d+'"/></svg>',pin=icon('M12 22S4 14 4 9a8 8 0 1116 0c0 5-8 13-8 13M15 9a3 3 0 11-6 0 3 3 0 016 0',16),building=icon('M2 21H22M5 21V4H16V21M16 10H20V21M8 8H9M12 8H13M8 12H9M12 12H13M9 21V16H12V21',25)
function brandMark(d){
  if(d.brand==='CSIRO')return '<img alt="CSIRO" width="36" height="36" src="assets/csiro-profile.jpg">'
  // QSi uses an unverified hosting icon.
  const mark=d.brand==='QSi'?null:marks[d.brand]
  if(!mark)return d.brand||building
  const n=mark.width<30?26:36
  return '<img alt="" width="'+n+'" height="'+n+'" src="data:image/png;base64,'+mark.png+'">'
}
function addressHTML(d){
  const a=d.address
  if(!a?.url)return 'Exact site address unconfirmed.'+locationActions(d)
  return a.address+'<div class="addressMeta"><span class="pill">'+a.level+'</span><a target="_blank" rel="noopener" href="'+a.url+'">Address source ↗</a>'+(a.support?'<a target="_blank" rel="noopener" href="'+a.support+'">Context ↗</a>':'')+'</div>'+locationActions(d)
}
const note='<p class=small>Unknown means the official sources reviewed did not confirm this information. Check availability with the facility.</p>'
const unknown='<span class="unknown">Unknown</span>'
export function initReference(){
$('about').onclick=()=>show('About the data','<p>Site icons identify facilities or their hosts. Initials appear where an icon is unavailable. Address sources are reviewed separately from weekly capability checks. Confirm visitor access with the operator.</p><p>Projects include equipment upgrades, materials supply and related quantum manufacturing. Individual records can share facilities. Project stages reflect the latest evidence reviewed. Planned dates never advance a project automatically. Existing means a documented facility, with availability subject to confirmation. Toowoomba is the proposed QSi location in the government plan. Each record lists its manual review date separately from automated source checks. This curated directory covers cleanrooms, specialist fabrication labs and commercial producers. This national survey covers public evidence across all six states and both mainland territories. Private and undisclosed facilities may be missing. Counts refer to records, including specialist services that may share a campus, building or tool. They do not measure installed capacity or bookable cleanrooms.</p><h3>National survey · 18 December 2026</h3>We checked ANFF node directories, university equipment pages, company disclosures, public infrastructure, grant announcements and project plans. Screening covered these institutions, including cases with no qualifying entry.<details><summary>University screening by state</summary><p>ACT · ANU, Canberra<br>NSW · Sydney, UNSW, UTS, Macquarie, Western Sydney, Newcastle, Wollongong, Southern Cross, Charles Sturt, New England, Australian Catholic University<br>NT · Charles Darwin<br>QLD · Queensland, QUT, Griffith, James Cook, CQUniversity, UniSC, UniSQ, Bond<br>SA · Adelaide University including the former University of Adelaide and UniSA, Flinders<br>TAS · Tasmania<br>VIC · Melbourne, Monash, RMIT, Swinburne, Deakin, La Trobe, Victoria University, Federation<br>WA · Western Australia, Curtin, Edith Cowan, Murdoch, Notre Dame</p></details><h3>Counting and exclusions</h3>Shared services can have distinct records when they offer separate processes. Host institutions appearing in several nodes are listed within each node. A partnership, design office or tender for a tool alone does not establish a facility. Closed operations are excluded. Equipment inventories are illustrative, and a university listing does not establish public access. Select Specialisation to separate fabrication from testing or related manufacturing.<h3>How to read the map</h3>City overview shows record counts by metropolitan area. Select a city to filter, or select again to clear. Street map groups nearby locations. Numbered groups expand as you zoom. A site marker represents a building or street location, a campus marker represents a shared campus, and an area marker represents an approximate suburb or city. Purple markers show contact addresses only. Select a marker to see its precision. Unconfirmed locations are omitted. Google Maps opens a search. Map data © OpenStreetMap contributors (ODbL).<h3>Evidence and filters</h3>Details link to operator and Australian National Fabrication Facility (ANFF) pages. Filters use documented terms only. University and ANFF labels can overlap. Search for models or acronyms across records. Cleanroom status is unknown unless specified.<br><br>'+note)
$('hubs').onclick=()=>{
 const groups=new Map()
 for(const [i,d] of facilities.entries())for(const h of d.hubs||[]){
   if(!groups.has(h.node))groups.set(h.node,new Map())
   const bucket=groups.get(h.node)
   if(!bucket.has(h.host))bucket.set(h.host,[])
   bucket.get(h.host).push(i)
 }
 const blocks=[...groups].sort(([a],[b])=>a.localeCompare(b)).map(([node,hosts])=>
 '<section class="nodeGroup" style="display:block"><div class=row><h3>'+node+' · '+hosts.size+'</h3><a target="_blank" rel="noopener" href="https://anff.org.au/locations/'+node.toLowerCase()+'-node/">Node source</a></div>'+
 [...hosts].map(([host,ids])=>'<div class=hubCard><b>'+host+'</b>'+ids.map(i=>'<button data-record="'+facilities[i].id+'">'+facilities[i].name+'</button>').join('')+'<small>'+[...new Set(ids.map(i=>facilities[i].city))].join(', ')+'</small></div>').join('')+'</section>').join('')
 show('ANFF · 22 institutional hubs', '<p>Reviewed 18 December 2026 across eight nodes. Choose a facility to open its record and evidence. Each row represents one institution within a node.</p><div class=hubgrid>'+blocks+'</div><h3>How the count works</h3><p>UQ has several sites and services within one Queensland hub. Sydney Nano Foundry covers NSW and OptoFab fibre work in one record. ANU provides separate ACT and OptoFab services. MCN is counted once with Monash. Victoria University is a joint venture member without a separate location in the Victorian directory.</p><a target="_blank" href="https://anff.org.au/wp-content/uploads/2026/10/ANFF-2026-Casebook.pdf#page=4" rel="noopener">ANFF 2026 Casebook · national network</a><a href="https://anff.org.au/wp-content/uploads/2025/05/access_and_pricing_policy.pdf" target="_blank" rel="noopener">ANFF access and pricing policy</a><a href="https://www.ansto.gov.au/media/9687/download#page=14" target="_blank" rel="noopener">National semiconductor roadmap · infrastructure map</a>',true)
}
}
export function check(d,s){
  return '<label><input type="checkbox" data-pick="'+d.id+'" '+(s.selected.has(d.id)?'checked':s.selected.size>=4?'disabled':'')+'>Compare</label>'
}
export function card({d,hits,specs},s,options){
  const project=isProject(d)
  const words=tokens(s.q)
  const tags=project?[...d.planned]:[...d.fabrication,...d.optical,...d.electrical,...d.equipment]
  const rank=t=>words.some(w=>contains(normalise(t),w))?1:0
  tags.sort((a,b)=>rank(b)-rank(a))
  const visible=tags.slice(0,3)
  const labels=s.caps.size?[...s.caps].map(k=>'<span class="'+(hits.includes(k)?'hit':'miss')+'">'+esc(options.get(k).label)+(hits.includes(k)?' ✓':' · Unknown')+'</span>').join(''):
    visible.map(t=>'<span class="'+(rank(t)?'hit':'')+'">'+esc(t.split(':')[0])+'</span>').join('')+(tags.length>3?'<span>+'+(tags.length-3)+'</span>':'')
  return `<article class="box" data-id="${d.id}">
    <div class="top"><div class="tile">${brandMark(d)}</div><div><button class="name">${esc(d.name)}</button><p class="small">${esc(d.host)}</p></div></div>
    <div class="meta">${pin}${d.city}, ${d.region} ${d.type.split(' · ').map(t=>'<span class="pill '+t+'">'+t+'</span>').join('')}
    ${project?'<span class="pill project">'+d.stage+'</span>':''}</div>
    <div class="focusName">${d.category}</div>
    ${s.caps.size?'<p class="matchCount">'+hits.length+' of '+s.caps.size+' confirmed</p>':''}
    ${project?'<p class="small">Planned capabilities</p>':''}
    ${specs?'<div class="specHits">'+specs.map(t=>'<b>'+esc(t.label)+'</b><br>'+esc(metrics(t).join(' · ')||t.detail)).join('<br>')+'</div>':''}
    <div class="tags">${labels}</div>
    ${project?'<p class="milestone">'+esc(d.highlight)+'</p>':''}
    <div class="accessLine">${esc(d.accessModes.join(' · '))}${d.specs?.length?' · '+d.specs.length+' cited specs':''}</div>
    <div class="row bottom">${check(d,s)}${placeOf(d)&&window.L?'<button class="link locate">Map</button>':''}<button class="link">View details →</button></div>
  </article>`
}
export function fields(d,detail=false){
  return {'Stage':d.stage,'Specialisation':d.category,'ANFF node / hub':hubKeys(d).join('<br>')||'—',
    'Location':d.host+' · '+d.city,...(detail?{'Address':addressHTML(d)}:{}),'Facility type':d.type,
    'Overview':d.overview,'Planned scope':d.planned?.join('<br>')||'—','Milestones':d.milestones?.join('<br>')||'—',
    'Fabrication':d.fabrication.join('<br>'),'Optical characterisation':d.optical.join('<br>'),
    'Electrical characterisation':d.electrical.join('<br>'),'Other equipment':d.equipment.join('<br>'),
    'External access':esc(d.accessModes.join(' · '))+'<br>'+esc(d.access||'Unknown'),
    'Technical specifications':specHTML(d,esc),'Source checks':summary(d),
    'Official sources':d.sources.map(url=>'<a target="_blank" rel="noopener" href="'+esc(url)+'">'+esc(new URL(url).hostname.replace(/^www\./,'')+' · '+url.split('/').filter(Boolean).pop().replace(/\.html$/,'').replaceAll('-',' '))+'</a>').join('')}
}
export function details(d,s){
  show(d.name,'<div class="actions">'+check(d,s)+'<a href="facilities/'+d.id+'/">Full page ↗</a><button class="link" id="recordLink">Copy link</button><a target="_blank" rel="noopener" href="'+esc(correction(d))+'">Report error ↗</a><button class="link" id="allHubs">ANFF hubs</button></div>'+
    Object.entries(fields(d,true)).map(([k,v])=>'<h3>'+k+'</h3>'+(v||unknown)).join('')+note)
  $('recordLink').onclick=e=>share(e.currentTarget,new URL("facilities/"+d.id+"/",location.href).href)
  $('allHubs').onclick=()=>$('hubs').click()
}
export function comparison(records,s){
  const data=records.map(d=>fields(d))
  const keys=data.length?Object.keys(data[0]).filter(k=>!s.diff||new Set(data.map(row=>row[k])).size>1):[]
  const html='<div class="actions"><button id="copyCompare" class="link">Copy link</button><button id="export" class="link">Export CSV</button><button id="clearAll" class="link">Clear all</button><label><input id="diff" type="checkbox" '+(s.diff?'checked':'')+'>Differences only</label></div>'
  show('Compare facilities',!records.length?'Select two to four facilities to compare.':html+
    (records.length<2?'<p>Select another facility from the list.</p>':'')+
    '<div class="tableFrame"><table><thead><tr><th>Facility</th>'+records.map(d=>'<th>'+esc(d.name)+'<button class="link" data-remove="'+d.id+'">Remove</button></th>').join('')+'</tr></thead><tbody>'+
    keys.map(k=>'<tr><th>'+k+'</th>'+data.map(row=>'<td>'+(row[k]||unknown)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'+note,true)
  if(!records.length)return
  $('copyCompare').onclick=e=>share(e.currentTarget)
  $('export').onclick=()=>{
    const quote=v=>'"'+String(v).replace(/^[=+@-]/,"'$&").replaceAll('"','""')+'"'
    const plain=v=>{const el=document.createElement('template');el.innerHTML=(v||'Unknown').replaceAll('<br>',' | ');return el.content.textContent}
    const rows=[['Facility',...records.map(d=>d.name)],['ID',...records.map(d=>d.id)],...keys.map(k=>[k,...data.map((r,i)=>k==='Official sources'?records[i].sources.join(' | '):plain(r[k]))])]
    const link=document.createElement('a')
    link.href=URL.createObjectURL(new Blob(['\ufeff'+rows.map(row=>row.map(quote).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}))
    link.download='fab-atlas-comparison.csv'
    link.click()
    setTimeout(()=>URL.revokeObjectURL(link.href),1000)
  }
}
