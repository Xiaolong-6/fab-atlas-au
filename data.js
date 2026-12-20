import {$,show} from './ui.js'
export const facilities=[]
export let censusInfo=null
export const loc={"Perth":"WA","Adelaide":"SA","Toowoomba":"QLD","Brisbane":"QLD","Townsville":"QLD","Darwin":"NT","Sydney":"NSW","Newcastle":"NSW","Wollongong":"NSW","Wagga Wagga":"NSW","Canberra":"ACT","Melbourne":"VIC","Geelong":"VIC","Hobart":"TAS"}
export const hubKeys=d=>(d.hubs||[]).map(h=>h.node+' / '+h.host)
export const isProject=d=>d.stage!=='Existing'
let independent=null
export let marks={}
let audit={runs:[],sources:{}}
async function loadJSON(file){
  const res=await fetch(new URL(file,import.meta.url),{cache:'no-cache'})
  if(!res.ok)throw Error(file)
  return res.json()
}
export async function loadRecords(onReady){
  const extras=Promise.all(['audit','marks','independent'].map(k=>loadJSON(k+'.json').catch(()=>null)))
  const [records,census]=await Promise.all([loadJSON('facilities.json'),loadJSON('census.json')])
  censusInfo=census
  const decisions=new Map(census.records.map(r=>[r.facilityId,r]))
  if(census.version!=='2.6.1'||decisions.size!==records.length||records.some(r=>!decisions.has(r.id))||census.records.filter(r=>r.countsTowardDocumentedFab).length!==census.summary.documentedFabGroups)throw Error('Census mismatch')
  facilities.push(...records.map(d=>({...d,region:loc[d.city],census:decisions.get(d.id)})))
  onReady()
  const [report,icons,review]=await extras
  independent=review
  marks=icons||{}
  if(report?.runs)audit=report
  $('updates').title='Source snapshot: '+dateLabel(audit.runs[0]?.releaseProbe?.retainedAt||audit.runs[0]?.at)
  $('updates').disabled=false
  $('updates').onclick=reportView
}
const dateLabel=s=>s?new Date(s).toLocaleDateString('en-AU',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'}):'Pending'
const states={retained:'Prior reading retained','not yet checked':'First check pending',deferred:'Deferred (retry policy)','extractor changed':'Extraction changed',baseline:'First reading',missing:'Link missing',unconfirmed:'Check incomplete',changed:'Text changed',restored:'Access restored',unchanged:'No change'}
export function summary(facility){
  const run=audit.runs[0]
  let msg='Record reviewed '+dateLabel(facility.reviewed)
  if(run){
    const affected=facility.sources.filter(url=>['missing','unconfirmed','changed'].includes(run.events[url]))
    if(facility.sources.some(url=>!run.events[url]||run.events[url]==='not yet checked'))return msg+' · New source check pending'
    msg+=' · '+(run.recovery?'Targeted recovery snapshot ':run.releaseProbe?.mode==='registry reconciliation'?'Prior source snapshot ':'Checked ')+dateLabel(run.releaseProbe?.mode==='registry reconciliation'?run.releaseProbe.retainedAt:run.at)
    if(affected.length)msg+=' · '+affected.length+' to review'
  }
  return msg
}
// Independent, dated readings. Never use these to set automatic check results.
const reviewedSources={
 "https://www.ansto.gov.au/media/9687/download": [
  "Indexed official source",
  "ANSTO semiconductor infrastructure report, figure 3.2, includes Silanna PicoFAB."
 ],
 "https://anff-qld.org.au/access/inductions-and-training/": [
  "Official page review",
  "Queensland access, induction and training instructions."
 ],
 "https://anff-qld.org.au/facilities/deposition/": [
  "Official page review",
  "Deposition systems and cleanroom locations."
 ],
 "https://anff-qld.org.au/facilities/imaging-surface-characterisation/": [
  "Official page review",
  "Microscopy and surface characterisation instruments."
 ],
 "https://anff-qld.org.au/facilities/lithography/": [
  "Official page review",
  "Direct-write and mask lithography equipment."
 ],
 "https://anff-qld.org.au/facilities/synthesis/": [
  "Official page review",
  "Synthesis equipment and rapid thermal processing."
 ],
 "https://anff-qld.org.au/instrument/": [
  "Official page review",
  "Instrument archive, including the St Lucia DRIE system."
 ],
 "https://www.industry.gov.au/national-measurement-institute/about-us/locations": [
  "Official page review",
  "NMI lists 36 Bradfield Road in West Lindfield."
 ],
 "https://www.industry.gov.au/national-measurement-institute/nmi-services/physical-measurement-services/nanometrology-client-services": [
  "Official page review",
  "Nanometrology services and fees."
 ],
 "https://www.industry.gov.au/national-measurement-institute/nmi-services/physical-measurement-services/nanometrology-client-services/nanometrology-equipment": [
  "Official page review",
  "Laboratory equipment for nanoscale measurements."
 ],
 "https://www.industry.gov.au/news/69-million-manufacturing-printed-solar-and-semiconductor-packaging-tool": [
  "Official page review",
  "Printed solar funding for Kardinia Energy."
 ],
 "https://www.industry.gov.au/sites/default/files/aip/2026-03/sovereign-semiconductor-manufacturing-facility-aipp-summary.pdf": [
  "Official page review",
  "The project document lists Toowoomba. It does not confirm commissioning."
 ],
 "https://www.csiro.au/en/news/all/news/2024/october/new-csiro-facility-takes-printed-flexible-solar-tech-from-lab-to-real-world": [
  "Official page review",
  "CSIRO printed flexible solar manufacturing facility."
 ],
 "https://www.csiro.au/en/news/all/news/2026/september/qapp-facility-launch": [
  "Official page review",
  "Brisbane photonic chip packaging facility announcement."
 ],
 "https://www.csiro.au/en/research/health-medical/biomedical/BMTF": [
  "Official page review",
  "Biomedical Materials Translational Facility services."
 ],
 "https://www.csiro.au/en/research/production/materials/thin-film-coating-technologies": [
  "Official page review",
  "Thin-film coating capabilities."
 ],
 "https://www.monash.edu/energy-institute/research/facilities/renewable-energy-laboratory": [
  "Official page review",
  "Monash Renewable Energy Laboratory information."
 ],
 "https://www.monash.edu/researchinfrastructure/mcem/access": [
  "Official page review",
  "MCEM project request and access process."
 ],
 "https://www.monash.edu/researchinfrastructure/mcem/facilities": [
  "Official page review",
  "MCEM microscopy facilities."
 ],
 "https://silanna.com/about-us/": [
  "Official page review",
  "Silanna describes a Brisbane fabrication facility."
 ],
 "https://silanna.com/silanna-uv/": [
  "Official page review",
  "Brisbane UV LED manufacturing."
 ],
 "https://www.newcastle.edu.au/__data/assets/pdf_file/0009/712278/Equipment-List-with-photos-1.pdf": [
  "Official page review",
  "Newcastle ANFF Hub equipment list."
 ],
 "https://www.newcastle.edu.au/research/centre/anff": [
  "Official page review",
  "Newcastle ANFF Hub overview."
 ],
 "https://www.utas.edu.au/across/about": [
  "Official page review",
  "ACROSS research programs."
 ],
 "https://www.utas.edu.au/across/resources": [
  "Official page review",
  "ACROSS instrumentation and microfluidics resources."
 ],
 "https://science.qld.gov.au/industry/quantum/programs/infrastructure-program/qcip-facilities": [
  "Indexed official source",
  "Queensland infrastructure program and facility announcements."
 ],
 "https://www.qut.edu.au/research/why-qut/infrastructure/central-analytical-research-facility": [
  "Official page review",
  "CARF equipment and analytical services."
 ],
 "https://www.ecu.edu.au/schools/science/research/research-facilities/spectroscopy-and-surface-science-researchfacility": [
  "Official page review",
  "ECU spectroscopy and surface science facility."
 ],
 "https://bluglass.com/foundry-services-by-epiblu/": [
  "Official page review",
  "EpiBlu foundry and epitaxy services."
 ],
 "https://researchportalplus.anu.edu.au/en/projects/3d-nanofabrication-facility/": [
  "Indexed official source",
  "ANU project participation. Site of installation unconfirmed."
 ],
 "https://dbis.vic.gov.au/news-and-articles/quantum-sensing-company-nomad-atomics-expands-in-victoria": [
  "Official page review",
  "Nomad Atomics expansion in Richmond."
 ],
 "https://amio.net.au/news/queensland-photon-detector-characterisation-facility/": [
  "Official page review",
  "Queensland Photon Detector Characterisation Facility."
 ],
 "https://www.mq.edu.au/faculty-of-science-and-engineering/departments-and-schools/school-of-mathematical-and-physical-sciences/our-research/facilities": [
  "Official page review",
  "Macquarie OptoFab laser micromachining."
 ],
 "https://eng.unimelb.edu.au/nanomaterials/access": [
  "Official page review",
  "Melbourne equipment access instructions."
 ],
 "https://www.deakin.edu.au/ifm": [
  "Official page review",
  "Deakin Institute for Frontier Materials."
 ],
 "https://www.latrobe.edu.au/research/centres/surface/analytical-services": [
  "Official page review",
  "Centre for Materials and Surface Science analytical services."
 ],
 "https://sasic.sa.gov.au/space-ecosystem/industry-directory/norseld-photonics/": [
  "Official page review",
  "Norseld optical thin-film coatings."
 ],
 "https://www.adelaide.edu.au/ipas/system/files/media/documents/2020-06/IPAS%20Annual%20Report%202019.pdf#page=31": [
  "Indexed official source",
  "IPAS 2019 annual report, page 31, describes the Silanna partnership. Original PDF now redirects to the institute homepage."
 ],
 "https://buy.nsw.gov.au/supplier/profile/12462134": [
  "Indexed official source",
  "Finisar wavelength management manufacturing in Rosebery."
 ],
 "https://research-repository.uwa.edu.au/en/equipments/electron-microscopy-fei-helios-fib-sem/": [
  "Indexed official source",
  "UWA Helios FIB-SEM record lists Physics 245."
 ],
 "https://www.jcu.edu.au/college-of-science-and-engineering/CSE-Research/engineering-research/electrical-and-electronic": [
  "Official page review",
  "JCU Electronic Materials Engineering research."
 ],
 "https://dtb.solutions/news/announcement/trailblazer-boosts-defence-industry-manufacturing-capability-through-csiro-partnership/": [
  "Official page review",
  "Defence Trailblazer and CSIRO manufacturing partnership."
 ],
 "https://research.csiro.au/iphd-opportunities/on-chip-quantum-light-sources/": [
  "Official page review",
  "Quantum light sources project lists CSIRO Lindfield."
 ],
 "https://www.nzea.gov.au/new-manufacturing-facility-coming-hunter": [
  "Official page review",
  "Hunter manufacturing facility announcement."
 ],
 "https://www.chiefscientist.nsw.gov.au/research-support/infrastructure-support/tech-central-research-and-innovation-infrastructure-fund/tech-central-research-and-innovation-infrastructure-fund-recipients": [
  "Official page review",
  "NSW funding for the Advanced Prototype Packaging Facility."
 ],
 "https://physics.unimelb.edu.au/research/facilities-and-services": [
  "Official page review",
  "Physics cleanrooms for materials and detector work."
 ]
}
function reviewNote(url,run,state){
  const item=reviewedSources[url]
  if(!item||!['missing','unconfirmed'].includes(state)||run.at.slice(0,10)<'2026-12-18')return ''
  return '<p class=small>'+item[0]+' · 18 Dec 2026 · '+item[1]+'</p>'
}
const readingLabels=new Map([['body','Page text retrieved'],['indexed','Search index only'],['redirect','Redirected away from source'],['unknown','Unconfirmed']])
function independentStatus(run,url){
  if(!independent || independent.auditAt!==run.at || !['missing','unconfirmed'].includes(run.events[url]))return ''
  const code=independent.results?.[url]
  return readingLabels.has(code)?code:''
}
function independentSummary(run){
  const values=Object.keys(run.events).map(url=>independentStatus(run,url)).filter(Boolean)
  if(!values.length)return ''
  const counts=[...readingLabels].map(([key,title])=>[values.filter(v=>v===key).length,title]).filter(([n])=>n).map(([n,title])=>n+' '+title.toLowerCase())
  return '<p class=small><strong>Independent web review · '+dateLabel(independent.reviewed)+'</strong><br>'+counts.join(' · ')+'<br>Web retrieval may use cached pages. These results do not change GitHub’s direct checks.</p>'
}
function reportView(){
  const runs=audit.runs
  const intro='<p><a href="discovery/">Fab discovery and review queue →</a></p><p><a href="maintenance/">Automated source maintenance →</a></p><p><a href="monitor/">Automated facility monitoring and review queue →</a></p><p><a href="sources/">V2.5.1: source-by-source review and repaired links →</a></p><p>Weekly checks compare official webpage text. Dated review notes and supporting documents are separate from the automatic totals. Indexed sources may reflect older versions. Changes in wording or equipment terms need human review. Access errors do not establish that a facility or instrument is unavailable.</p>'
  const panels=runs.map((run,i)=>{
    const entries=Object.entries(run.events)
    const supported=entries.filter(([url,state])=>['missing','unconfirmed'].includes(state)&&run.support?.[url]?.digest).length
    const changes=entries.filter(([,state])=>state==='changed').length
    return '<details '+(i===0?'open':'')+'><summary>'+dateLabel(run.at)+' · '+run.at.slice(11,16)+' UTC · '+(run.recovery?'Targeted recovery · ':run.releaseProbe?.mode==='registry reconciliation'?'Registry reconciliation · ':'')+run.read+'/'+run.total+' readable · '+changes+' changed</summary>'+ (run.recovery?'<p class=small>'+run.recovery.attempted.length+' URLs requested; '+run.recovery.held.length+' held without page request; '+run.recovery.retained+' prior observations retained. Underlying dates are unchanged.</p>':'')+(supported?'<p class=small>'+supported+' incomplete checks have readable supporting material. These are excluded from the primary success count.</p>':'')+
      independentSummary(run)+entries.sort((a,b)=>['missing','unconfirmed','deferred','extractor changed','changed','restored','baseline','unchanged'].indexOf(a[1])-['missing','unconfirmed','deferred','extractor changed','changed','restored','baseline','unchanged'].indexOf(b[1])).map(([url,state])=>{
        const rec=audit.sources[url]||{}
        const names=facilities.filter(f=>f.sources.includes(url)).map(f=>f.name)
        const diff=run.diffs?.[url]
        const doc=run.support?.[url]
        return '<div class="source"><b>'+states[state]+'</b> · '+(run.results?.[url]||'')+
        '<a href="'+url+'" rel="noopener" target="_blank">'+url+'</a>'+
        '<small>'+(names.length>4?names.length+' facilities':names.join(' · '))+'</small>'+
        (independentStatus(run,url)?'<p class=small>Independent review · '+readingLabels.get(independentStatus(run,url))+'</p>':'')+
        reviewNote(url,run,state)+(doc?'<p class=small>Supplementary source · '+doc.status+'</p><a href="'+doc.url+'" target="_blank" rel="noopener">'+doc.label+'</a><small>Background only. This does not confirm the current equipment list.</small>':'')+
        (diff?'<p>'+['added','removed'].map(k=>diff[k].length?k+' terms: '+diff[k].join(', '):'').filter(Boolean).join(' · ')+'</p>':'')+
        (!i?'<p class=small>Last readable by GitHub: '+(rec.read?dateLabel(rec.read):'No successful reading')+' · Next eligible check: '+(rec.nextAttempt?dateLabel(rec.nextAttempt):'Pending')+(rec.holdReason?' · '+rec.holdReason:'')+'</p>':'')+'</div>'
      }).join('')+'</details>'
  })
  show('Source updates',intro+(panels.join('')||'<h3>First check pending</h3>')+'<a href="https://github.com/Xiaolong-6/fab-atlas-au/actions" target="_blank" rel="noopener">View GitHub Actions history</a>')
}
