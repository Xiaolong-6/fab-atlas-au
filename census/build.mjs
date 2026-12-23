// Cross-language projection of the validated active registry; no research paths.
import {readFileSync} from 'node:fs'
const releaseMeta=JSON.parse(readFileSync(new URL('../version.json',import.meta.url)))
export function census(facilities,registry=JSON.parse(readFileSync('census/registry.json','utf8'))){
  const groups=registry.groups, decisions=registry.decisions
  const byId=new Map(facilities.map(f=>[f.id,f]))
  const byGroup=new Map(groups.map(g=>[g.id,g]))
  const representatives=new Set(groups.map(g=>g.representativeId))
  if(byId.size!==facilities.length||Object.keys(decisions).length!==byId.size||byGroup.size!==groups.length||representatives.size!==groups.length)throw Error('Census identity mismatch')
  const seen=new Set()
  for(const g of groups){
    if(!['Semiconductor/general fab','Specialised device fab'].includes(g.classification)||!g.memberIds.includes(g.representativeId))throw Error('Invalid counted group '+g.id)
    for(const id of g.memberIds){
      if(seen.has(id)||!byId.has(id)||byId.get(id).stage!=='Existing'||decisions[id]?.groupId!==g.id||decisions[id].classification!==(id===g.representativeId?g.classification:'Shared/possible duplicate'))throw Error('Invalid group membership '+id)
      seen.add(id)
    }
  }
  const tally=(a,key)=>Object.fromEntries([...a.reduce((m,r)=>m.set(key(r),(m.get(key(r))||0)+1),new Map())].sort(([a],[b])=>a.localeCompare(b)))
  const records=facilities.map(f=>{
    const d=decisions[f.id]
    if(!d||!d.evidenceUrls.length||!d.rationale||((d.classification==='Project')!==(f.stage!=='Existing'))||Boolean(d.groupId)!==seen.has(f.id))throw Error('Invalid census decision '+f.id)
    return {facilityId:f.id,name:f.name,city:f.city,stage:f.stage,classification:d.classification,countGroup:d.groupId,representativeId:d.groupId?byGroup.get(d.groupId).representativeId:null,countsTowardDocumentedFab:representatives.has(f.id),rationale:d.rationale,evidenceUrls:d.evidenceUrls,reviewed:d.reviewed,basis:d.basis,operationStatus:d.operationStatus??null,operationNote:d.operationNote??null}
  })
  const fabs=facilities.filter(f=>representatives.has(f.id)),projects=facilities.filter(f=>f.stage!=='Existing').length
  return {schemaVersion:releaseMeta.schemas.census,version:releaseMeta.version,censusRevision:registry.censusRevision,reviewedAt:registry.reviewedAt,groups,records,summary:{directoryRecords:facilities.length,documentedFabGroups:fabs.length,otherRecords:facilities.length-fabs.length-projects,projectRecords:projects,existingRecords:facilities.length-projects,classes:tally(records,r=>r.classification),byCity:tally(fabs,r=>r.city),byOperatorType:tally(fabs,r=>r.type)}}
}
