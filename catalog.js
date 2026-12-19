// Parameters belong to the cited operation. No maxima are propagated across tools.
export const technical=['instrument','material','wafer','feature','wavelength','room']
export const filterTitles={
 access:'External access',instrument:'Instrument or process',material:'Material',wafer:'Wafer capacity',feature:'Feature size / resolution',wavelength:'Optical range includes',room:'Cleanroom class'
}
const unique=items=>[...new Set(items)].sort((a,b)=>a.localeCompare(b,'en',{numeric:true}))
export function facets(records){
 const rows=records.flatMap(d=>d.specs||[])
 return {
  access:unique(records.flatMap(d=>d.accessModes||[])),
  instrument:unique(rows.map(t=>t.label)),
  material:unique(rows.flatMap(t=>t.material||[])),
  room:unique(rows.flatMap(t=>t.cleanroom||[])),
  wafer:unique(rows.filter(t=>t.diameter).map(t=>'≥ '+t.diameter+' mm')),
  feature:unique(rows.filter(t=>t.feature).map(t=>'≤ '+t.feature+' nm')),
  wavelength:[...new Set([365,405,532,633,780,850,940,1064,1310,1550,1650,2000,3000,5000,...rows.flatMap(t=>t.fixedWavelengths||[])])].sort((a,b)=>a-b).map(n=>n+' nm')
 }
}
export function matchingSpecs(d,s){
 if(!technical.some(key=>s[key]))return null
 const nm=parseInt(s.wavelength)
 return (d.specs||[]).filter(t=>
  (!s.instrument||t.label===s.instrument)&&
  (!s.material||t.material?.includes(s.material))&&
  (!s.room||t.cleanroom?.includes(s.room))&&
  (!s.wafer||t.diameter>=parseInt(s.wafer.slice(2)))&&
  (!s.feature||t.feature<=parseInt(s.feature.slice(2)))&&
  (!s.wavelength||t.fixedWavelengths?.includes(nm)||(t.range&&t.range[0]<=nm&&nm<=t.range[1])))
}
export function metrics(t){
 return [...t.material||[],...t.cleanroom||[],
   t.area&&t.area+' m²',t.feature&&t.feature+' nm feature / resolution',
   t.diameter&&t.diameter+' mm wafer class',t.range&&t.range.join('–')+' nm',
   t.fixedWavelengths?.length&&'Fixed: '+t.fixedWavelengths.join(', ')+' nm'].filter(Boolean)
}
export function specHTML(d,esc){
 if(d.reviewNote&&!d.specs?.length)return '<div class="spec"><b>Specifications unconfirmed</b><p>'+esc(d.reviewNote)+'</p></div>'
 return (d.specs||[]).map(t=>`<div class="spec" id="${esc(t.id)}"><b>${esc(t.label)}</b>
 <div class="tags">${metrics(t).map(m=>'<span>'+esc(m)+'</span>').join('')}</div>
 <p>${esc(t.detail)}</p><small>${esc(t.reviewed)} · ${t.evidenceLevel==='Conflicting'?'Sources differ · ':t.evidenceLevel==='Indexed'?'Indexed listing · ':t.evidenceLevel==='Shared'?'Shared capability · ':''}${[t.url,...t.additionalUrls||[]].map((u,i)=>'<a href="'+esc(u)+'" target="_blank" rel="noopener">Source '+(i+1)+' ↗</a>').join(' · ')}</small></div>`).join('')
}
export function inventory(records){
 const out=[]
 for(const d of records){
  const emit=row=>out.push({facilityId:d.id,facility:d.name,city:d.city,...row})
  for(const field of ['optical','electrical','equipment']){
    for(const text of d[field]){
      const [instrument,...rest]=text.split(':')
      emit({category:field,instrument,description:rest.join(':').trim(),evidence:'Facility inventory',reviewed:d.reviewed,sources:d.sources})
    }
  }
  for(const t of d.specs||[])emit({category:'specification',instrument:t.label,description:t.detail,evidence:'Direct source',reviewed:t.reviewed,sources:[t.url,...t.additionalUrls||[]],specId:t.id,evidenceLevel:t.evidenceLevel,parameters:metrics(t),fixedWavelengths:t.fixedWavelengths,range:t.range})
 }
 return out
}
