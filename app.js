import {$,esc,modal,share} from './ui.js'
import {facilities,censusInfo,loadRecords,isProject,hubKeys,loc} from './data.js'
import {groups,buildIndex,results,inScope,tokens,contains,normalise} from './search.js'
import {filterKeys,readURL,syncURL} from './state.js'
import {facets,filterTitles,technical} from './catalog.js'
import {dataPanel} from './insights.js'
import {card,initReference,details,comparison} from './records.js'
import {initAtlas,renderMap,locate,highlightMap,resizeMap} from './map.js'

let s,byId,options,indexed,allowed,matches=[],typing=false
const mobile=matchMedia('(max-width:800px)')
const titles={...filterTitles,region:'State or territory',city:'All cities',category:'Specialisation',type:'Facility type',node:'ANFF node',phase:'Project stage'}
const unique=a=>[...new Set(a)].sort()
const read=(query=location.search)=>readURL(query,allowed,byId,options)
const selected=()=>[...s.selected].map(id=>byId.get(id))
function init(){
  byId=new Map(facilities.map(d=>[d.id,d]))
  ;({options,indexed}=buildIndex(facilities))
  allowed={
    ...facets(facilities),
    city:unique(facilities.map(d=>d.city)),region:unique(facilities.map(d=>d.region)),
    category:unique(facilities.map(d=>d.category)),type:unique(facilities.flatMap(d=>d.type.split(' · '))),
    node:unique(facilities.flatMap(d=>(d.hubs||[]).map(h=>h.node))),
    phase:unique(facilities.filter(isProject).map(d=>d.stage))
  }
  for(const key of filterKeys){
    $(key).setAttribute('aria-label',titles[key])
    $(key).replaceChildren(new Option(titles[key],''),...allowed[key].map(v=>new Option(v,v)))
    $(key).onchange=e=>filter(key,e.target.value)
  }
  const projects=facilities.filter(isProject).length
  $('scope').textContent=censusInfo.summary.documentedFabGroups+' documented Fab groups · '+censusInfo.summary.otherRecords+' other records · '+projects+' projects'
  $('hubs').textContent='ANFF hubs · '+new Set(facilities.flatMap(hubKeys)).size
  initReference()
  initAtlas(facilities,{city:v=>filter('city',v),mode:map=>change({map}),details:openDetails})
  s=read()
  drawOptions()
  render()
  panel()
  syncURL(s,true)
  window.onpopstate=()=>{
    if($('drawerModal').open)$('drawerModal').close()
    s=read()
    render()
    panel()
  }
}
function filter(key,value){
  s[key]=value
  if(key==='region'&&value&&loc[s.city]!==value)s.city=''
  if(key==='city'&&value&&loc[value]!==s.region)s.region=''
  if(key==='node'&&value)s.type='ANFF'
  if(key==='type'&&value!=='ANFF')s.node=''
  if(key==='stage')s.phase=''
  if(key==='phase'&&value)s.stage='Projects'
  if(s.stage==='Projects'){
    s.caps.clear()
    for(const k of technical)s[k]=''
    if(s.access!=='Project only')s.access=''
  }
  if(s.stage==='Existing'&&s.access==='Project only')s.access=''
  change()
}
function change(patch={},replace=false){
  Object.assign(s,patch)
  syncURL(s,replace)
  render()
}
function reset(){
  const {selected,view,map,stage}=s
  $('findCap').value=''
  drawOptions()
  change({...read(''),selected,view,map,stage})
  $('fit').click()
}
function drawOptions(){
  const words=tokens($('findCap').value)
  $('capList').innerHTML=Object.entries(groups).map(([field,title])=>{
    const list=[...options.values()].filter(o=>o.field===field&&words.every(w=>contains(normalise(o.label)+' '+o.label.toLowerCase(),w))).sort((a,b)=>a.label.localeCompare(b.label))
    if(!list.length)return ''
    return '<details '+(words.length||field==='fabrication'||list.some(o=>s.caps.has(o.key))?'open':'')+'><summary>'+title+'</summary><div class="capOptions">'+
      list.map(o=>'<label><input type="checkbox" data-cap="'+esc(o.key)+'" '+(s.caps.has(o.key)?'checked':'')+'>'+esc(o.label)+'<small>'+o.count+'</small></label>').join('')+'</div></details>'
  }).join('')||'<p class="hint">No matching capabilities</p>'
}
function layout(){
  const view=mobile.matches&&s.view!=='map'?'list':s.view||'split'
  const changed=$('workspace').className!==view
  $('workspace').className=view
  for(const b of $('layout').children)b.setAttribute('aria-pressed',String(b.dataset.view===view))
  if(changed&&view!=='list')requestAnimationFrame(resizeMap)
}
function render(){
  layout()
  const projects=s.stage==='Projects'
  for(const key of filterKeys){
    $(key).value=s[key]
    $(key).classList.toggle('active',!!s[key])
  }
  for(const o of $('city').options)o.hidden=!!(s.region&&o.value&&loc[o.value]!==s.region)
  const nodeEl=$('node'),typeEl=$('type')
  nodeEl.disabled=typeEl.value!=='ANFF'
  nodeEl.hidden=nodeEl.disabled
  $('phase').hidden=!projects
  $('technical').hidden=projects
  $('access').hidden=projects
  if(technical.some(k=>s[k]))$('technical').open=true
  $('query').value=s.q
  $('sort').value=s.sort
  for(const b of $('stages').children){
    const v=b.dataset.stage
    b.setAttribute('aria-pressed',String(v===s.stage||(s.stage==='Existing'&&v==='All')))
    b.title=v==='Fabs'?'One representative per documented physical Fab group.':v==='Other'?'Services, shared records and unresolved facilities.':v==='Projects'?'Planned or developing capacity, including upgrades.':'All records in the national directory'
    const count=facilities.filter(d=>inScope(d,v)).length
    b.innerHTML=(v||'All')+' <b>'+count+'</b>'
  }
  for(const el of $('logic').children)el.setAttribute('aria-pressed',String(el.dataset.match===s.match))
  for(const id of ['capList','findCap','logic'])$(id).hidden=projects
  $('stageNote').textContent=projects?'Search planned capabilities by keyword. Select Fabs or All for verified equipment filters.':'Fabs counts one representative per physical group. Other includes shared services and unresolved records. Unknown means the source did not confirm a match.'
  for(const el of document.querySelectorAll('[data-cap]'))el.checked=s.caps.has(el.dataset.cap)
  const chips=[...filterKeys,'q','stage'].filter(k=>s[k]&&(k!=='stage'||s.stage!=='Fabs')).map(k=>'<button data-clear="'+k+'">'+esc((technical.includes(k)?titles[k]+' · ':'')+s[k])+' ×</button>')
  for(const k of s.caps)chips.push('<button data-drop="'+esc(k)+'">'+esc(options.get(k).label)+' ×</button>')
  $('chips').innerHTML=chips.join('')
  $('drawer').textContent='Filters'+(chips.length?' · '+chips.length:'')
  matches=results(indexed,s)
  $('count').textContent=matches.length+(s.stage==='Fabs'?(matches.length===1?' Fab group':' Fab groups'):(matches.length===1?' result':' results'))
  $('done').textContent='Show results · '+matches.length
  $('cards').innerHTML=matches.map(row=>card(row,s,options)).join('')||'<div class="box empty">No verified matches. Try fewer filters.<br><br><button class="link" id="emptyReset">Reset filters</button></div>'
  if($('emptyReset'))$('emptyReset').onclick=reset
  renderSelection()
  renderMap(matches.map(m=>m.d),s.map)
}
function renderSelection(){
  const n=s.selected.size
  $('tray').hidden=!n
  $('compare').innerHTML='Compare <b>'+n+'</b>'
  $('picks').innerHTML=selected().map(d=>'<button data-remove="'+d.id+'" aria-label="Remove '+esc(d.name)+'" title="'+esc(d.name)+'"><span>'+esc(d.name)+'</span> ×</button>').join('')
  $('openCompare').textContent='Compare '+n+'/4'
  for(const el of document.querySelectorAll('[data-pick]')){
    el.checked=s.selected.has(el.dataset.pick)
    el.disabled=!el.checked&&n>=4
    el.parentElement.title=el.disabled?'Remove a selection to compare a different facility':''
  }
}
function panel(){
  if(s.facility)details(byId.get(s.facility),s)
  else if(s.panel==='data')dataPanel(s.tab,matches.map(m=>m.d))
  else if(s.panel==='compare')comparison(selected(),s)
  else if(modal.open)modal.close()
}
function openDetails(id){
  Object.assign(s,{facility:id,panel:'',diff:''})
  syncURL(s)
  panel()
}
function toggle(id,enabled){
  if(enabled&&s.selected.size<4)s.selected.add(id)
  if(!enabled)s.selected.delete(id)
  if(s.selected.size<2)s.diff=''
  syncURL(s,true)
  renderSelection()
  if(s.panel==='compare')panel()
}
function clearPicks(){
  s.selected.clear()
  s.diff=''
  syncURL(s,true)
  renderSelection()
  if(modal.open)modal.close()
}
function showOnMap(id){
  if(modal.open)modal.close()
  if(!matches.some(m=>m.d.id===id)){reset();if(!matches.some(m=>m.d.id===id))change({stage:'All'})}
  change({facility:'',map:'street',view:mobile.matches?'map':s.view==='map'?'map':'split'})
  requestAnimationFrame(()=>locate(id))
}
modal.onclose=()=>{
  if(modal.open)return
  Object.assign(s,{panel:'',tab:'',facility:'',diff:''})
  syncURL(s,true)
}
$('query').oninput=e=>{
  change({q:e.target.value},typing)
  typing=true
}
$('query').onblur=()=>typing=false
$('sort').onchange=e=>change({sort:e.target.value})
$('findCap').oninput=drawOptions
$('reset').onclick=reset
$('dataCenter').onclick=()=>{
  Object.assign(s,{panel:'data',tab:''})
  syncURL(s)
  panel()
}
$('share').onclick=e=>share(e.currentTarget)
$('drawer').onclick=()=>{
  $('drawerContent').append($('filters'))
  $('drawerModal').showModal()
}
$('done').onclick=()=>$('drawerModal').close()
$('drawerModal').onclose=()=>$('filterSlot').append($('filters'))
$('clearPicks').onclick=clearPicks
$('openCompare').onclick=$('compare').onclick=()=>{
  s.panel='compare'
  syncURL(s)
  panel()
}
document.addEventListener('change',({target:t})=>{
  if(t.dataset.pick)toggle(t.dataset.pick,t.checked)
  if(t.dataset.cap){
    if(t.checked)s.caps.add(t.dataset.cap)
    else s.caps.delete(t.dataset.cap)
    change()
  }
  if(t.id==='diff'){
    s.diff=t.checked?'1':''
    syncURL(s,true)
    panel()
  }
})
document.addEventListener('click',e=>{
  if(!e.target.closest('#resourceMenu'))$('resourceMenu').open=false
  const b=e.target.closest('button')
  if(!b)return
  if(b.closest('#resourceMenu'))$('resourceMenu').open=false
  const p=b.dataset
  if(p.tab){s.tab=p.tab;syncURL(s,true);panel()}
  if(p.breakdown){
    modal.close()
    Object.assign(s,{panel:'',tab:''})
    if(p.breakdown==='stage'&&p.value!=='Existing'&&!['Fabs','Other','All','Projects'].includes(p.value))filter('phase',p.value)
    else filter(p.breakdown,p.value)
  }
  if(p.stage!==undefined)filter('stage',p.stage)
  if(p.view)change({view:p.view})
  if(p.match)change({match:p.match})
  if(p.clear)filter(p.clear,p.clear==='stage'?'Fabs':'')
  if(p.drop){s.caps.delete(p.drop);change()}
  if(p.remove)toggle(p.remove,false)
  if(p.record)openDetails(p.record)
  if(p.locate)showOnMap(p.locate)
  if(b.id==='clearAll')clearPicks()
})
$('cards').onclick=e=>{
  if(e.target.closest('label'))return
  const article=e.target.closest('article')
  if(article)(e.target.closest('.locate')?showOnMap:openDetails)(article.dataset.id)
}
function link(target){
  const article=target?.closest('article')
  highlightMap(article?byId.get(article.dataset.id):null)
  const pin=target?.closest('[data-city],[data-ids]')
  for(const el of $('cards').querySelectorAll('article')){
    const d=byId.get(el.dataset.id)
    el.classList.toggle('linked',!!pin&&(pin.dataset.city===d.city||!!pin.dataset.ids?.split(' ').includes(d.id)))
  }
}
for(const id of ['cards','mapPanel']){
  $(id).onmouseover=$(id).onfocusin=e=>link(e.target)
  $(id).onmouseleave=$(id).onfocusout=()=>link(null)
}
mobile.onchange=()=>{layout();requestAnimationFrame(resizeMap)}
loadRecords(init).then(()=>{
  render()
  if(s.facility||s.panel)panel()
}).catch(error=>{
  console.error(error)
  $('cards').innerHTML='<div class="box empty">Directory could not load. <button id="retry">Retry</button></div>'
  $('retry').onclick=()=>location.reload()
})
