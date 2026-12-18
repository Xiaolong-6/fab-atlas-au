const rows=[],facilities=[]
let marks={}
let audit={runs:[],sources:{}}
async function loadJSON(file){
  const res=await fetch(file,{cache:'no-cache'})
  if(!res.ok)throw Error(file)
  return res.json()
}
async function start(){
  const [records,report,icons]=await Promise.all([loadJSON('facilities.json'),loadJSON('audit.json').catch(()=>null),loadJSON('marks.json').catch(()=>({}))])
  marks=icons
  if(report)audit=report
  for(const d of records){
    facilities.push(d)
    rows.push([d.city,d.name,d.host,d.type,...[d.fabrication,d.optical,d.electrical,d.equipment].map(a=>a.join('|')),d.access,d.overview,d.sources])
  }
  setup()
}
const dateLabel=s=>s?new Date(s).toLocaleDateString('en-AU',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'}):'Pending'
const states={baseline:'First reading',missing:'Link missing',unconfirmed:'Check incomplete',changed:'Text changed',restored:'Access restored',unchanged:'No change'}
function summary(i){
  const run=audit.runs[0],facility=facilities[i]
  let msg='Record reviewed '+dateLabel(facility.reviewed)
  if(run){
    const affected=facility.sources.filter(url=>['missing','unconfirmed','changed'].includes(run.events[url]))
    if(facility.sources.some(url=>!run.events[url]))return msg+' · New source check pending'
    msg+=' · Checked '+dateLabel(run.at)
    if(affected.length)msg+=' · '+affected.length+' to review'
  }
  return msg
}
function reportView(){
  const runs=audit.runs
  const intro='<p>Weekly checks compare official webpage text. Changes in wording or equipment terms need human review. Access errors do not establish that a facility or instrument is unavailable.</p>'
  const panels=runs.map((run,i)=>{
    const entries=Object.entries(run.events)
    const changes=entries.filter(([,state])=>state==='changed').length
    return '<details '+(i===0?'open':'')+'><summary>'+dateLabel(run.at)+' · '+run.at.slice(11,16)+' UTC · '+run.read+'/'+run.total+' readable · '+changes+' changed</summary>'+
      entries.sort((a,b)=>['missing','unconfirmed','changed','restored','baseline','unchanged'].indexOf(a[1])-['missing','unconfirmed','changed','restored','baseline','unchanged'].indexOf(b[1])).map(([url,state])=>{
        const rec=audit.sources[url]||{}
        const names=facilities.filter(f=>f.sources.includes(url)).map(f=>f.name)
        const diff=run.diffs?.[url]
        const doc=run.support?.[url]
        return '<div class="source"><b>'+states[state]+'</b> · '+(run.results?.[url]||'')+
        '<a href="'+url+'" rel="noopener" target="_blank">'+url+'</a>'+
        '<small>'+(names.length>4?names.length+' facilities':names.join(' · '))+'</small>'+
        (doc?'<p class=small>Supplementary source · '+doc.status+'</p><a href="'+doc.url+'" target="_blank" rel="noopener">'+doc.label+'</a><small>Background only. This does not confirm the current equipment list.</small>':'')+
        (diff?'<p>'+['added','removed'].map(k=>diff[k].length?k+' terms: '+diff[k].join(', '):'').filter(Boolean).join(' · ')+'</p>':'')+
        (!i&&rec.result!=='ok'?'<p class=small>Last readable: '+(rec.read?dateLabel(rec.read):'No successful reading')+'</p>':'')+'</div>'
      }).join('')+'</details>'
  })
  show('Source updates',intro+(panels.join('')||'<h3>First check pending</h3>')+'<a href="https://github.com/Xiaolong-6/fab-atlas-au/actions" target="_blank" rel="noopener">View GitHub Actions history</a>')
}
function setup(){
  initialise()
  const run=audit.runs[0]
  $('updates').textContent='Source updates'+(run?' · '+dateLabel(run.at):'')
  $('updates').onclick=reportView
  render()
}
