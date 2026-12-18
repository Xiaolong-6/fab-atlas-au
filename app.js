const $=id=>document.getElementById(id),list=s=>s?s.split('|'):[],equipment=r=>r.slice(5,8).flatMap(list).map(v=>v.split(':')[0]),sel=new Set,loc={Perth:[74,355,21,5,'WA'],Adelaide:[364,394,-19,20,'SA'],Toowoomba:[541,296,-20,17,'QLD'],Brisbane:[575,279,-19,-13,'QLD'],Sydney:[535,386,20,1,'NSW'],'Wagga Wagga':[471,388,-20,-4,'NSW'],Canberra:[505,403,19,17,'ACT'],Melbourne:[451,440,-20,22,'VIC']}
function fill(id,label,fn){$(id).setAttribute('aria-label',label);$(id).innerHTML='<option value="">'+label+'</option>'+[...new Set(rows.flatMap(fn))].sort().map(v=>'<option>'+v+'</option>').join('')}
function initialise(){fill('city','All cities',r=>r[0]);fill('tech','Fabrication technique',r=>list(r[4]));fill('tool','Equipment',equipment);fill('type','Facility type',r=>r[3].split(' · '))
}
const icon=(d,n=18)=>'<svg width="'+n+'" height="'+n+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="'+d+'"/></svg>',pin=icon('M12 22S4 14 4 9a8 8 0 1116 0c0 5-8 13-8 13M15 9a3 3 0 11-6 0 3 3 0 016 0',16),building=icon('M2 21H22M5 21V4H16V21M16 10H20V21M8 8H9M12 8H13M8 12H9M12 12H13M9 21V16H12V21',25)
function check(i){return '<label><input type=checkbox data-i="'+i+'" '+(sel.has(i)?'checked':'')+'>Compare</label>'}
let stage=''
const isProject=d=>d.stage!=='Existing'
$('stages').onclick=ev=>{
 const key=ev.target.dataset.stage
 if(key===undefined)return
 stage=key
 if(stage && stage!=='Existing'){$('tech').value='';$('tool').value=''}
 render()
}
function render(){
const futureOnly=stage && stage!=='Existing'
for(const id of ['tool','tech'])$(id).disabled=!!futureOnly
for(const button of $('stages').querySelectorAll('button')){
 const v=button.dataset.stage
 button.setAttribute('aria-pressed',String(stage===v))
 button.textContent=(v||'All')+' · '+facilities.filter(d=>!v||(v==='Projects'?isProject(d):d.stage===v)).length
}
$('stageNote').textContent=futureOnly?'Search planned capabilities by keyword. Equipment and process filters apply only to existing facilities.':'Amber labels mark future projects. Equipment and process filters show existing facilities only.'
let [city,f,e,t]=['city','tech','tool','type'].map(id=>{let el=$(id);el.classList.toggle('active',!!el.value);return el.value})
let matches=rows.filter((r,i)=>{const d=facilities[i];return (!stage||(stage==='Projects'?isProject(d):d.stage===stage))&&(!city||r[0]==city)&&(!f||list(r[4]).includes(f))&&(!e||equipment(r).includes(e))&&r[3].includes(t)&&$('query').value.toLowerCase().trim().split(/\s+/).every(word=>[...r.slice(0,10),d.stage,d.planned,d.milestones,d.highlight].join(' ').toLowerCase().includes(word))})
if(!stage)matches.sort((x,y)=>Number(isProject(facilities[rows.indexOf(y)]))-Number(isProject(facilities[rows.indexOf(x)])))
let s=$('sort').selectedIndex;if(s)matches.sort((x,y)=>x[2-s].localeCompare(y[2-s]))
$('compare').innerHTML=icon('M3 4H10V20H3ZM14 4H21V20H14Z')+'Compare <b>'+sel.size+'</b>'
$('count').textContent=matches.length+(matches.some(r=>isProject(facilities[rows.indexOf(r)]))?(matches.length===1?' result':' results'):(matches.length===1?' facility':' facilities'))
$('cards').innerHTML=matches.map(r=>{
let i=rows.indexOf(r),d=facilities[i],tags=isProject(d)?d.planned:(r[4]?list(r[4]):equipment(r));return `<article class=box data-id="${i}"><div class=top><div class=tile>${building}</div><div><button class=name>${r[1]}</button><p class=small>${r[2]}</p></div></div><div class=meta>${isProject(d)?'<span class="pill project">'+d.stage+'</span>':''}${pin}${r[0]}, ${loc[r[0]][4]} &nbsp; ${r[3].split(' · ').map(x=>'<span class="pill '+x+'">'+x+'</span>').join('')}</div>${isProject(d)?'<p class=small>Planned capabilities</p>':''}<div class=tags>${tags.slice(0,3).map(x=>'<span>'+x+'</span>').join('')}${tags.length>3?'<span>+'+(tags.length-3)+'</span>':''}</div>${isProject(d)?'<p class=milestone>'+d.highlight+'</p>':''}<div class="row bottom">${check(i)}<button class=link>View details</button></div></article>`
}).join('')||'<div class="box empty">No verified matches. Try fewer filters.<br><br><button class=link onclick="clearFilters()">Reset filters</button></div>'
$('pins').innerHTML=Object.entries(loc).map(([name,[x,y,dx,dy]])=>{let group=matches.filter(r=>r[0]==name),n=group.length;return n?`<g class="city ${group.every(r=>isProject(facilities[rows.indexOf(r)]))?'future':''}" tabindex="0" role="button" aria-label="${name}, ${n} records" data-city="${name}" transform="translate(${x} ${y})"><circle r="15"/><text class=num y="5" text-anchor="middle">${n}</text><text x="${dx}" y="${dy}" text-anchor="${dx<0?'end':'start'}">${name}</text></g>`:''}).join('')
}
const modal=$('modal'),unknown='<span class=unknown>Unknown</span>'
function show(title,html,wide=false){modal.style.width=wide?'min(1200px,96vw)':'';modal.innerHTML='<div class="row head"><h2>'+title+'</h2><button aria-label="Close" onclick="modal.close()">'+icon('M5 5L19 19M5 19L19 5',24)+'</button></div><div class=body>'+html+'</div>';if(!modal.open)modal.showModal();modal.scrollTop=0}
function fields(i){let r=rows[i],d=facilities[i];return {'Project stage':d.stage,'Location':r[2]+' · '+r[0],'Facility type':r[3],'Overview':r[9],'Planned scope':d.planned?.join('<br>')||'—','Milestones':d.milestones?.join('<br>')||'—','Fabrication':list(r[4]).join('<br>'),'Optical characterisation':list(r[5]).join('<br>'),'Electrical characterisation':list(r[6]).join('<br>'),'Other equipment':list(r[7]).join('<br>'),'External access':r[8],'Source checks':summary(i),'Official sources':r[10].map(url=>'<a target="_blank" rel="noopener" href="'+url+'">'+new URL(url).hostname.replace(/^www\./,'')+' · '+url.split('/').filter(Boolean).pop().replace(/\.html$/,'').replaceAll('-',' ')+'</a>').join('')}}
const note='<p class=small>Unknown means the official sources reviewed did not confirm this information. Check availability with the facility.</p>'
$('cards').onclick=ev=>{if(ev.target.closest('label'))return;let art=ev.target.closest('article');if(art){let i=+art.dataset.id;show(rows[i][1],check(i)+Object.entries(fields(i)).map(([k,v])=>'<h3>'+k+'</h3>'+(v||unknown)).join('')+note)}}
document.onchange=ev=>{if(ev.target.matches('[data-i]')){let i=+ev.target.dataset.i;if(ev.target.checked)sel.add(i);else sel.delete(i);render()}}
function compare(){let ids=[...sel];show('Compare facilities',ids.length?'<div class=row><p class=small>'+ (ids.length===1?'Select another facility in the directory to compare.':'Selections stay across filters.')+'</p><button class=link onclick="sel.clear();render();modal.close()">Clear all</button></div><br><div style="overflow:auto;max-height:58vh"><table><thead style="position:sticky;top:0;z-index:1"><tr><th>Facility</th>'+ids.map(i=>'<th>'+rows[i][1]+'<button class=link onclick="sel.delete('+i+');render();compare()">Remove</button></th>').join('')+'</tr></thead>'+Object.keys(fields(ids[0])).map(k=>'<tr><th>'+k+'</th>'+ids.map(i=>'<td>'+(fields(i)[k]||unknown)+'</td>').join('')+'</tr>').join('')+'</table></div><br>'+note:'Select Compare on two or more facility cards to see their capabilities side by side.',true)}
$('compare').onclick=compare
$('about').onclick=()=>show('About the data','<p>Projects include equipment upgrades, materials supply and related quantum manufacturing. Individual records can share facilities. Project stages reflect the latest evidence reviewed. Planned dates never advance a project automatically. Existing means a documented facility, with availability subject to confirmation. Toowoomba is the proposed QSi location in the government plan. Each record lists its manual review date separately from automated source checks. This curated directory covers cleanrooms, specialist fabrication labs and commercial producers. It is not a national census or a live booking system.</p><h3>How to read the map</h3>Markers represent approximate metro areas, not street addresses. Select one to filter, or select it again to clear the city. Drag to pan when zoomed.<h3>Evidence and filters</h3>Details link to operator and Australian National Fabrication Facility (ANFF) pages. Filters use documented terms only. University and ANFF labels can overlap. Search for models or acronyms across records. Cleanroom status is unknown unless specified.<br><br>'+note)
function clearFilters(){stage='';for(let el of document.querySelectorAll('#filters input,#filters select'))el.value='';fit();render()}
$('reset').onclick=clearFilters;$('filters').oninput=render;$('sort').onchange=render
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
start().catch(()=>{$('cards').innerHTML='<div class="box empty">Directory could not load. <button onclick="location.reload()">Retry</button></div>'})
