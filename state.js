// Share only validated URL values. IDs are assigned once in facilities.json.
import {filterTitles} from './catalog.js'
export const filterKeys=[...Object.keys(filterTitles),'region','city','category','type','node','phase']
const defaults={q:'',stage:'Fabs',sort:'',match:'all',map:'cities',view:'',facility:'',panel:'',tab:'',diff:''}
export function readURL(search,allowed,byId,options){
  const p=new URLSearchParams(search)
  const s={...defaults,q:p.get('q')||''}
  if(!p.has('stage')&&[...p.keys()].some(k=>['q','cap','facility','selected',...filterKeys].includes(k)))s.stage='All'
  for(const key of filterKeys) s[key]=allowed[key]?.includes(p.get(key))?p.get(key):''
  for(const [key,values] of Object.entries({stage:['Fabs','Other','All','Existing','Projects'],sort:['name','city'],match:['any'],map:['street'],view:['map','list','split'],panel:['compare','data'],tab:['Overview','Downloads','History','Contribute'],diff:['1']})){
    if(values.includes(p.get(key))) s[key]=p.get(key)
  }
  if(s.phase)s.stage='Projects'
  if(s.city&&s.region&&![...byId.values()].some(d=>d.city===s.city&&d.region===s.region))s.region=''
  if(s.node)s.type='ANFF'
  s.caps=new Set(s.stage==='Projects'?[]:p.getAll('cap').filter(k=>options.has(k)))
  s.selected=new Set([...new Set(p.getAll('selected').filter(id=>byId.has(id)))].slice(0,4))
  if(byId.has(p.get('facility')))s.facility=p.get('facility')
  return s
}
export function encode(s){
  const p=new URLSearchParams()
  for(const k of [...filterKeys,...Object.keys(defaults)])if(s[k]&&s[k]!==defaults[k])p.set(k,s[k])
  for(const k of s.caps)p.append('cap',k)
  for(const id of s.selected)p.append('selected',id)
  if(p.size&&s.stage==='Fabs')p.set('stage','Fabs')
  return p.size?'?'+p.toString():''
}
export function syncURL(s,replace=false){
  const url=location.pathname+encode(s)
  if(location.pathname+location.search!==url)history[replace?'replaceState':'pushState'](null,'',url)
}
