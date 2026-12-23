import { report } from '../scripts/resources.mjs'

/** Maintenance dashboard: proposals and leads never count as facility evidence. */
export function buildMaintenance({state,records=[],releaseMeta,write,page,esc,link,csv}){
  if(!state){
    page('maintenance/','Fab Atlas maintenance','No maintenance report yet.','<h1>Automated maintenance</h1><p>No maintenance report generated.</p>')
    return
  }
  const s=state.summary
  const deadlines=records.filter(r=>r.milestoneReviewDue).sort((a,b)=>a.milestoneReviewDue.localeCompare(b.milestoneReviewDue))
  write('maintenance.json',JSON.stringify(state,null,2))
  write('maintenance-contract-proposals.json',JSON.stringify({approvalRequired:true,additions:state.proposedContracts},null,2))
  write('maintenance-sources.csv',csv(state.sourceQueue.map(r=>({...r,facilityIds:r.facilityIds.join(' | ')}))))
  write('maintenance-proposals.csv',csv(state.candidates.map(c=>({...c,matchedContracts:c.matchedContracts.join(' | ')}))))
  const names = new Map(records.map(r => [r.id, r.name]))
  const evidenceLink = id => link('../monitor/#'+id, names.get(id) || id)
  const facilities = state.tasks.map(t =>
    '<details class="box directoryItem" id="'+esc(t.facilityId)+'">'+
    '<summary><b>'+esc(t.name)+'</b> · '+esc(t.reason)+(t.counted?' · counted Fab representative':'')+'</summary>'+
    '<p>Evidence status · '+esc(t.effectiveStatus)+' · '+link('../monitor/#'+t.facilityId,'Evidence record')+'</p>'+
    '<p>'+esc(t.lastAction||'Not yet investigated')+' · attempts '+t.attempts+'</p>'+
    '<small>First seen '+esc(t.firstSeen)+' · Last discovery '+esc(t.lastDiscovery||'Never')+'</small></details>'
  ).join('')
  const sources = state.sourceQueue.map(r =>
    '<details class="box directoryItem"><summary>'+esc(new URL(r.url).hostname)+' · '+esc(r.result)+'</summary>'+
    link(r.url,r.url)+'<p>'+r.facilityIds.map(evidenceLink).join(' · ')+'</p>'+
    '<small>Last attempt '+esc(r.lastAttempt||'No recorded attempt')+' · Next eligible source check '+esc(r.nextAttempt||'Unknown')+'</small></details>'
  ).join('')
  const candidate = c =>
    '<div class="box directoryItem">'+evidenceLink(c.facilityId)+
    '<p>'+link(c.url,c.url)+' · '+esc(c.result)+' · '+esc(c.method)+'</p>'+
    '<small>'+(c.method.includes('redirect')?'Redirect observed at source ':'Candidate checked ')+esc(c.lastChecked)+
    ' · '+esc(c.matchedContracts.join(', ')||'No evidence rule matched')+'</small>'+
    '<p>Discovered via '+link(c.discoveredFrom,new URL(c.discoveredFrom).hostname)+'</p></div>'
  const matched = state.candidates.filter(c => c.matchedContracts.length)
  const other = state.candidates.filter(c => !c.matchedContracts.length)
  const proposals =
    '<p>'+s.proposals+' of '+s.candidates+' candidate sources matched an evidence rule. A reviewer must approve each proposed addition.</p>'+
    '<div class="actions">'+link('../maintenance-proposals.csv','Proposal CSV ↓')+
    link('../maintenance-contract-proposals.json','Proposed contract additions JSON ↓')+'</div>'+
    matched.map(candidate).join('')+
    (other.length?'<details class="box"><summary>Other candidates · '+other.length+'</summary>'+other.map(candidate).join('')+'</details>':'')+
    (!s.candidates?'<p>No new candidates retained. This does not imply no other sources exist.</p>':'')
  const milestones = deadlines.map(r =>
    '<p>'+link('../facilities/'+r.id+'/',r.name)+' · '+esc(r.milestoneReviewDue)+
    (r.milestoneReviewDue<=state.at.slice(0,10)?' · due for review':' · upcoming')+'</p>'
  ).join('')
  const automation =
    '<p>'+s.requests+' discovery requests · '+s.discoveryTasks+' facility investigations · '+s.feedChecks+' news feed checks. Requests respect robots rules and access denials. Some tasks require new human-verified evidence.</p>'+
    '<details class="box directoryItem"><summary>Discovery attempts and access holds</summary>'+state.discoveryAttempts.map(a=>'<p>'+esc(a.facilityId)+' · '+esc(a.result)+(a.seed?' · '+link(a.seed,new URL(a.seed).hostname):'')+'</p>').join('')+state.feedChecks.map(a=>'<p>'+link(a.feed,a.feed)+' · '+esc(a.result)+' · '+a.leads+' leads</p>').join('')+Object.entries(state.heldHosts).map(([h,r])=>'<p>'+esc(h)+' · '+esc(r)+'</p>').join('')+'</details>'+
    '<details class="box"><summary>Archived new-Fab leads · '+s.newFabLeads+'</summary>'+
    '<p>These are headline and link matches only. They have not been verified or checked for duplicates.</p>'+
    state.feedCandidates.map(c=>'<div class="box directoryItem">'+link(c.url,c.url)+'<p>'+esc(c.status)+'</p></div>').join('')+'</details>'+
    '<div class="actions">'+link('../discovery/','Fab discovery →')+link('https://github.com/Xiaolong-6/fab-atlas-au/tree/main/maintenance','Method ↗')+'</div>'

  page('maintenance/','Automated maintenance · V'+releaseMeta.version,'Priority facility gaps, incomplete primary endpoints and unapproved source proposals.',
    '<h1>Automated maintenance</h1>'+
    '<p>Review gaps in facility evidence and proposed sources. Failed checks, leads and proposals never change a directory record or the census count automatically.</p>'+
    '<p class="hint">V'+esc(releaseMeta.version)+' · '+esc(state.mode)+' · Queue generated '+esc(state.at)+' · Evidence snapshot '+esc(state.monitorAt)+'</p>'+
    '<div class="totals"><div><b>'+s.facilityTasks+'</b>Facility tasks</div><div><b>'+s.countedCoverageTasks+'</b>Counted Fab evidence gaps</div><div><b>'+s.sourceTasks+'</b>Primary-source tasks</div><div><b>'+s.proposals+'</b>Matched proposals</div><div><b>'+s.pendingReview+'</b>Evidence review items</div></div>'+
    '<div class="actions">'+link('../monitor/','Current evidence →')+link('https://github.com/Xiaolong-6/fab-atlas-au/issues','GitHub review queue ↗')+
    link('../maintenance.json','Maintenance JSON ↓')+'</div>'+
    report([
      { id:'facilities', title:'Facility priorities', body:
        '<p>Facilities with missing or historical evidence come first. Open a task to see its latest investigation and evidence record.</p>'+
        (facilities||'<p>No open facility tasks.</p>') },
      { id:'sources', nav:'Primary sources', title:'Unresolved primary sources · '+s.sourceTasks, body:
        '<p>Each entry covers one URL. An alternative source may still provide evidence for the affected facilities.</p>'+
        '<div class="actions">'+link('../maintenance-sources.csv','Source queue CSV ↓')+'</div>'+
        (sources||'<p>No unresolved primary sources.</p>') },
      { id:'proposals', nav:'Source proposals', title:'Proposed sources for review', body:proposals },
      milestones && { id:'milestones', nav:'Project reviews', title:'Project milestone reviews', body:
        '<p>These dates are reminders to review a project. They do not establish commissioning or closure.</p>'+milestones },
      { id:'automation', nav:'Automation & archive', title:'Automation and archive', body:automation },
    ]))
}
