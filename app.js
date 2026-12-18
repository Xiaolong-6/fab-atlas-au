const $=id=>document.getElementById(id),list=s=>s?s.split('|'):[],equipment=r=>r.slice(5,8).flatMap(list).map(v=>v.split(':')[0]),sel=new Set,loc={
Perth:[74,355,21,5,'WA'],Adelaide:[364,394,-19,20,'SA'],Toowoomba:[539,292,-21,10,'QLD'],Brisbane:[575,279,-19,-14,'QLD'],Townsville:[498,157,20,-7,'QLD'],Darwin:[262,59,-19,-1,'NT'],Sydney:[538,381,18,4,'NSW'],Newcastle:[552,348,18,3,'NSW'],Wollongong:[541,413,17,5,'NSW'],'Wagga Wagga':[465,381,-19,-3,'NSW'],Canberra:[508,406,10,37,'ACT'],Melbourne:[453,437,17,26,'VIC'],Geelong:[418,450,-19,8,'VIC'],Hobart:[470,490,20,6,'TAS']}
const hubKeys=d=>(d.hubs||[]).map(h=>h.node+' / '+h.host)
const stateOf=d=>loc[d.city][4]
const options=(id,title,values)=>{let el=$(id);el.setAttribute('aria-label',title);el.replaceChildren(new Option(title,''),...[...new Set(values)].sort().map(v=>new Option(v,v)))}
function fill(id,label,fn){$(id).setAttribute('aria-label',label);$(id).innerHTML='<option value="">'+label+'</option>'+[...new Set(rows.flatMap(fn))].sort().map(v=>'<option>'+v+'</option>').join('')}
function initialise(){
options('region','State or territory',facilities.map(stateOf))
options('category','Specialisation',facilities.map(d=>d.category))
options('node','ANFF node',facilities.flatMap(d=>(d.hubs||[]).map(h=>h.node)))
options('phase','Project stage',facilities.filter(isProject).map(d=>d.stage))
$('scope').textContent=facilities.filter(d=>!isProject(d)).length+' existing facilities and services · '+facilities.filter(isProject).length+' projects · '+new Set(rows.map(r=>r[0])).size+' cities and regions'
$('hubs').textContent='ANFF hubs · '+new Set(facilities.flatMap(hubKeys)).size
fill('city','All cities',r=>r[0]);fill('tech','Fabrication technique',r=>list(r[4]));fill('tool','Equipment',equipment);fill('type','Facility type',r=>r[3].split(' · '))
}
const icon=(d,n=18)=>'<svg width="'+n+'" height="'+n+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="'+d+'"/></svg>',pin=icon('M12 22S4 14 4 9a8 8 0 1116 0c0 5-8 13-8 13M15 9a3 3 0 11-6 0 3 3 0 016 0',16),building=icon('M2 21H22M5 21V4H16V21M16 10H20V21M8 8H9M12 8H13M8 12H9M12 12H13M9 21V16H12V21',25)
function check(i){return '<label><input type=checkbox data-i="'+i+'" '+(sel.has(i)?'checked':'')+'>Compare</label>'}
let stage=''
$('phase').onchange=()=>{
 stage=$('phase').value
 if(stage){$('tech').value='';$('tool').value=''}
 render()
}
const isProject=d=>d.stage!=='Existing'
$('stages').onclick=ev=>{
 const key=ev.target.dataset.stage
 if(key===undefined)return
 stage=key;$('phase').value=''
 if(stage && stage!=='Existing'){$('tech').value='';$('tool').value=''}
 render()
}
function render(){
const futureOnly=stage && stage!=='Existing'
for(const id of ['tool','tech'])$(id).disabled=!!futureOnly
const nodeEl=$('node'),typeEl=$('type')
nodeEl.disabled=typeEl.value!=='ANFF'
if(nodeEl.disabled)nodeEl.value=''
for(const button of $('stages').querySelectorAll('button')){
 const v=button.dataset.stage
 button.setAttribute('aria-pressed',String(stage===v||(v==='Projects'&&!!futureOnly)))
 button.textContent=(v||'All')+' · '+facilities.filter(d=>!v||(v==='Projects'?isProject(d):d.stage===v)).length
}
$('stageNote').textContent=futureOnly?'Search planned capabilities by keyword. Equipment and process filters apply only to existing facilities.':'Amber labels mark future projects. Equipment and process filters show existing facilities only.'
let [city,f,e,t,region,category,node]=['city','tech','tool','type','region','category','node'].map(id=>{let el=$(id);el.classList.toggle('active',!!el.value);return el.value})
let matches=rows.filter((r,i)=>{const d=facilities[i];return (!region||stateOf(d)===region)&&(!category||d.category===category)&&(!node||d.hubs?.some(h=>h.node===node))&&(!stage||(stage==='Projects'?isProject(d):d.stage===stage))&&(!city||r[0]==city)&&(!f||list(r[4]).includes(f))&&(!e||equipment(r).includes(e))&&r[3].includes(t)&&$('query').value.toLowerCase().trim().split(/\s+/).every(word=>[...r.slice(0,10),d.category,...hubKeys(d),d.stage,d.planned,d.milestones,d.highlight].join(' ').toLowerCase().includes(word))})
let s=$('sort').selectedIndex;if(s)matches.sort((x,y)=>x[2-s].localeCompare(y[2-s]))
$('compare').innerHTML=icon('M3 4H10V20H3ZM14 4H21V20H14Z')+'Compare <b>'+sel.size+'</b>'
$('count').textContent=matches.length+(matches.some(r=>isProject(facilities[rows.indexOf(r)]))?(matches.length===1?' result':' results'):(matches.length===1?' facility':' facilities'))
$('cards').innerHTML=matches.map(r=>{
let i=rows.indexOf(r),d=facilities[i],tags=isProject(d)?d.planned:(r[4]?list(r[4]):equipment(r));return `<article class=box data-id="${i}"><div class=top><div class=tile>${brandMark(d)}</div><div><button class=name>${r[1]}</button><p class=small>${r[2]}</p></div></div><div class=focusName>${d.category}</div><div class=meta>${isProject(d)?'<span class="pill project">'+d.stage+'</span>':''}${pin}${r[0]}, ${loc[r[0]][4]} &nbsp; ${r[3].split(' · ').map(x=>'<span class="pill '+x+'">'+x+'</span>').join('')}</div>${isProject(d)?'<p class=small>Planned capabilities</p>':''}<div class=tags>${tags.slice(0,3).map(x=>'<span>'+x+'</span>').join('')}${tags.length>3?'<span>+'+(tags.length-3)+'</span>':''}</div>${isProject(d)?'<p class=milestone>'+d.highlight+'</p>':''}<div class="row bottom">${check(i)}<button class=link>View details</button></div></article>`
}).join('')||'<div class="box empty">No verified matches. Try fewer filters.<br><br><button class=link onclick="clearFilters()">Reset filters</button></div>'
$('pins').innerHTML=Object.entries(loc).map(([name,[x,y,dx,dy]])=>{let group=matches.filter(r=>r[0]==name),n=group.length;return n?`<g class="city ${group.every(r=>isProject(facilities[rows.indexOf(r)]))?'future':''}" tabindex="0" role="button" aria-label="${name}, ${n} records" data-city="${name}" transform="translate(${x} ${y})"><circle r="14"/><text class=num y="5" text-anchor="middle">${n}</text><text x="${dx}" y="${dy}" text-anchor="${dx<0?'end':'start'}">${name}</text></g>`:''}).join('')
}
const modal=$('modal'),unknown='<span class=unknown>Unknown</span>'
function show(title,html,wide=false){modal.style.width=wide?'min(1200px,96vw)':'';modal.innerHTML='<div class="row head"><h2>'+title+'</h2><button aria-label="Close" onclick="modal.close()">'+icon('M5 5L19 19M5 19L19 5',24)+'</button></div><div class=body>'+html+'</div>';if(!modal.open)modal.showModal();modal.scrollTop=0}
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
  if(!a?.url)return 'Exact site address unconfirmed.'
  return a.address+'<div class="addressMeta"><span class="pill">'+a.level+'</span><a target="_blank" rel="noopener" href="'+a.url+'">Address source ↗</a></div>'
}
function fields(i,detail=false){let r=rows[i],d=facilities[i];return {'Stage':d.stage,'Specialisation':d.category,'ANFF node / hub':hubKeys(d).join('<br>')||'—','Location':r[2]+' · '+r[0],...(detail?{'Address':addressHTML(d)}:{}),'Facility type':r[3],'Overview':r[9],'Planned scope':d.planned?.join('<br>')||'—','Milestones':d.milestones?.join('<br>')||'—','Fabrication':list(r[4]).join('<br>'),'Optical characterisation':list(r[5]).join('<br>'),'Electrical characterisation':list(r[6]).join('<br>'),'Other equipment':list(r[7]).join('<br>'),'External access':r[8],'Source checks':summary(i),'Official sources':r[10].map(url=>'<a target="_blank" rel="noopener" href="'+url+'">'+new URL(url).hostname.replace(/^www\./,'')+' · '+url.split('/').filter(Boolean).pop().replace(/\.html$/,'').replaceAll('-',' ')+'</a>').join('')}}
const note='<p class=small>Unknown means the official sources reviewed did not confirm this information. Check availability with the facility.</p>'
$('cards').onclick=ev=>{if(ev.target.closest('label'))return;let art=ev.target.closest('article');if(art){let i=+art.dataset.id;show(rows[i][1],check(i)+Object.entries(fields(i,true)).map(([k,v])=>'<h3>'+k+'</h3>'+(v||unknown)).join('')+note)}}
document.onchange=ev=>{if(ev.target.matches('[data-i]')){let i=+ev.target.dataset.i;if(ev.target.checked)sel.add(i);else sel.delete(i);render()}}
function compare(){let ids=[...sel];show('Compare facilities',ids.length?'<div class=row><p class=small>'+ (ids.length===1?'Select another facility in the directory to compare.':'Selections stay across filters.')+'</p><button class=link onclick="sel.clear();render();modal.close()">Clear all</button></div><br><div style="overflow:auto;max-height:58vh"><table><thead style="position:sticky;top:0;z-index:1"><tr><th>Facility</th>'+ids.map(i=>'<th>'+rows[i][1]+'<button class=link onclick="sel.delete('+i+');render();compare()">Remove</button></th>').join('')+'</tr></thead>'+Object.keys(fields(ids[0])).map(k=>'<tr><th>'+k+'</th>'+ids.map(i=>'<td>'+(fields(i)[k]||unknown)+'</td>').join('')+'</tr>').join('')+'</table></div><br>'+note:'Select Compare on two or more facility cards to see their capabilities side by side.',true)}
$('compare').onclick=compare
$('about').onclick=()=>show('About the data','<p>Site icons identify facilities or their hosts. Initials appear where an icon is unavailable. Address sources are reviewed separately from weekly capability checks. Confirm visitor access with the operator.</p><p>Projects include equipment upgrades, materials supply and related quantum manufacturing. Individual records can share facilities. Project stages reflect the latest evidence reviewed. Planned dates never advance a project automatically. Existing means a documented facility, with availability subject to confirmation. Toowoomba is the proposed QSi location in the government plan. Each record lists its manual review date separately from automated source checks. This curated directory covers cleanrooms, specialist fabrication labs and commercial producers. This national survey covers public evidence across all six states and both mainland territories. Private and undisclosed facilities may be missing. Counts refer to records, including specialist services that may share a campus, building or tool. They do not measure installed capacity or bookable cleanrooms.</p><h3>National survey · 18 December 2026</h3>We checked ANFF node directories, university equipment pages, company disclosures, public infrastructure, grant announcements and project plans. Screening covered these institutions, including cases with no qualifying entry.<details><summary>University screening by state</summary><p>ACT · ANU, Canberra<br>NSW · Sydney, UNSW, UTS, Macquarie, Western Sydney, Newcastle, Wollongong, Southern Cross, Charles Sturt, New England, Australian Catholic University<br>NT · Charles Darwin<br>QLD · Queensland, QUT, Griffith, James Cook, CQUniversity, UniSC, UniSQ, Bond<br>SA · Adelaide University including the former University of Adelaide and UniSA, Flinders<br>TAS · Tasmania<br>VIC · Melbourne, Monash, RMIT, Swinburne, Deakin, La Trobe, Victoria University, Federation<br>WA · Western Australia, Curtin, Edith Cowan, Murdoch, Notre Dame</p></details><h3>Counting and exclusions</h3>Shared services can have distinct records when they offer separate processes. Host institutions appearing in several nodes are listed within each node. A partnership, design office or tender for a tool alone does not establish a facility. Closed operations are excluded. Equipment inventories are illustrative, and a university listing does not establish public access. Select Specialisation to separate fabrication from testing or related manufacturing.<h3>How to read the map</h3>Markers represent approximate metro areas, not street addresses. Dense city groups use offset markers for legibility. Select one to filter, or select it again to clear the city. Drag to pan when zoomed.<h3>Evidence and filters</h3>Details link to operator and Australian National Fabrication Facility (ANFF) pages. Filters use documented terms only. University and ANFF labels can overlap. Search for models or acronyms across records. Cleanroom status is unknown unless specified.<br><br>'+note)
function clearFilters(){stage='';$('phase').value='';for(let el of document.querySelectorAll('#filters input,#filters select'))el.value='';fit();render()}
$('reset').onclick=clearFilters;$('filters').oninput=ev=>{
 if(ev.target.id==='region')$('city').value=''
 if(ev.target.id==='city'&&ev.target.value&&$('region').value!==loc[ev.target.value][4])$('region').value=''
 render()
};$('sort').onchange=render
let zoom=1,x=320,y=260,drag,moved=false
const map=$('atlas')
function view(){let w=320/zoom,h=260/zoom;x=Math.max(w,Math.min(640-w,x));y=Math.max(h,Math.min(520-h,y));map.setAttribute('viewBox',[x-w,y-h,w*2,h*2].join(' '));map.style.touchAction=zoom>1?'none':'pan-y';map.style.cursor=zoom>1?'grab':''}
function fit(){zoom=1;view()}
$('fit').onclick=fit;$('plus').onclick=()=>{zoom=Math.min(4,zoom*1.5);view()};$('minus').onclick=()=>{zoom=Math.max(1,zoom/1.5);view()}
map.onpointerdown=e=>{moved=false;if(zoom>1)drag=[e.clientX,e.clientY,x,y]}
map.onpointermove=e=>{if(!drag)return;let dx=e.clientX-drag[0],dy=e.clientY-drag[1];if(Math.abs(dx)+Math.abs(dy)>4){moved=true;map.setPointerCapture(e.pointerId);x=drag[2]-dx/map.getScreenCTM().a;y=drag[3]-dy/map.getScreenCTM().a;view()}}
map.onpointerup=map.onpointercancel=()=>drag=null
function pick(e){let v=e.target.closest('[data-city]')?.dataset.city;if(v){$('city').value=$('city').value===v?'':v;render()}}
map.onclick=e=>{if(!moved)pick(e)};map.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();pick(e)}}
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
 [...hosts].map(([host,ids])=>'<div class=hubCard><b>'+host+'</b>'+ids.map(i=>'<button onclick="focusHub('+i+')">'+rows[i][1]+'</button>').join('')+'<small>'+[...new Set(ids.map(i=>rows[i][0]))].join(', ')+'</small></div>').join('')+'</section>').join('')
 show('ANFF · 22 institutional hubs', '<p>Reviewed 18 December 2026 across eight nodes. Choose a facility to open its record and evidence. Each row represents one institution within a node.</p><div class=hubgrid>'+blocks+'</div><h3>How the count works</h3><p>UQ has several sites and services within one Queensland hub. Sydney Nano Foundry covers NSW and OptoFab fibre work in one record. ANU provides separate ACT and OptoFab services. MCN is counted once with Monash. Victoria University is a joint venture member without a separate location in the Victorian directory.</p><a target="_blank" href="https://anff.org.au/wp-content/uploads/2026/10/ANFF-2026-Casebook.pdf#page=4" rel="noopener">ANFF 2026 Casebook · national network</a><a href="https://anff.org.au/wp-content/uploads/2025/05/access_and_pricing_policy.pdf" target="_blank" rel="noopener">ANFF access and pricing policy</a><a href="https://www.ansto.gov.au/media/9687/download#page=14" target="_blank" rel="noopener">National semiconductor roadmap · infrastructure map</a>',true)
}
function focusHub(i){
 show(rows[i][1],'<div class=row><button class=link onclick="document.getElementById(&quot;hubs&quot;).onclick()">All ANFF hubs</button>'+check(i)+'</div>'+Object.entries(fields(i,true)).map(([k,v])=>'<h3>'+k+'</h3>'+(v||unknown)).join('')+note)
}
start().catch(()=>{$('cards').innerHTML='<div class="box empty">Directory could not load. <button onclick="location.reload()">Retry</button></div>'})

