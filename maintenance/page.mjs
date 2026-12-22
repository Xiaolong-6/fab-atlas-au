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
  const candidateHtml=state.candidates.map(c=>'<div class="box directoryItem"><b>'+esc(c.facilityId)+'</b><p>'+link(c.url,c.url)+' · '+esc(c.result)+' · '+esc(c.method)+'</p><small>Last checked '+esc(c.lastChecked)+' · '+esc(c.matchedContracts.join(', ')||'No evidence rule matched')+'</small><p>Discovered via '+link(c.discoveredFrom,new URL(c.discoveredFrom).hostname)+'</p></div>').join('')
  page('maintenance/','Automated maintenance · V'+releaseMeta.version,'Priority facility gaps, incomplete primary endpoints and unapproved source proposals.',
    '<h1>Automated maintenance</h1><p>V'+esc(releaseMeta.version)+' · '+esc(state.mode)+' · '+esc(state.at)+' · Evidence snapshot '+esc(state.monitorAt)+'</p>'+
    '<div class="totals"><div><b>'+s.facilityTasks+'</b>Facility tasks</div><div><b>'+s.countedCoverageTasks+'</b>Counted Fab evidence gaps</div><div><b>'+s.sourceTasks+'</b>Primary-source tasks</div><div><b>'+s.proposals+'</b>Matched proposals</div><div><b>'+s.pendingReview+'</b>Evidence review items</div></div>'+
    '<p>Discovery requests: '+s.requests+' · facility investigations: '+s.discoveryTasks+' · news feed checks: '+s.feedChecks+'. A candidate is not an approved source. No candidate, lead, or failure changes a curated record or the census count. Requests respect robots rules and access denials; some tasks require new human-verified evidence.</p>'+
    '<div class="actions">'+link('../monitor/','Current evidence →')+link('../discovery/','New Fab discovery →')+link('../maintenance.json','Maintenance JSON ↓')+link('../maintenance-sources.csv','Source queue CSV ↓')+link('../maintenance-proposals.csv','Proposal CSV ↓')+link('../maintenance-contract-proposals.json','Proposed contract additions JSON ↓')+link('https://github.com/Xiaolong-6/fab-atlas-au/issues','GitHub review queue ↗')+link('https://github.com/Xiaolong-6/fab-atlas-au/tree/main/maintenance','Method ↗')+'</div>'+
    (deadlines.length?'<h2>Project milestone reviews</h2><p>Dates are review reminders, not commissioning or closure decisions.</p>'+deadlines.map(r=>'<p>'+link('../facilities/'+r.id+'/',r.name)+' · '+esc(r.milestoneReviewDue)+(r.milestoneReviewDue<=state.at.slice(0,10)?' · due for review':' · upcoming')+'</p>').join(''):'')+
    '<h2>Facility priorities</h2>'+state.tasks.map(t=>'<details class="box directoryItem" id="'+esc(t.facilityId)+'"><summary><b>'+esc(t.name)+'</b> · '+esc(t.effectiveStatus)+' · '+esc(t.reason)+(t.counted?' · counted Fab representative':'')+'</summary><p>'+link('../monitor/#'+t.facilityId,'Evidence record')+' · '+esc(t.lastAction||'Not yet investigated')+' · attempts '+t.attempts+'</p><small>First seen '+esc(t.firstSeen)+' · Last discovery '+esc(t.lastDiscovery||'Never')+'</small></details>').join('')+
    '<h2>Unresolved primary sources · '+s.sourceTasks+'</h2>'+state.sourceQueue.map(r=>'<details class="box directoryItem"><summary>'+esc(new URL(r.url).hostname)+' · '+esc(r.result)+'</summary>'+link(r.url,r.url)+'<p>'+r.facilityIds.map(f=>link('../monitor/#'+f,f)).join(' · ')+'</p><small>Next eligible source check '+esc(r.nextAttempt||'Unknown')+'</small></details>').join('')+
    '<h2>Discovered source candidates · '+s.candidates+'</h2>'+(candidateHtml||'<p>No new candidates retained. This does not imply no other sources exist.</p>')+
    '<h2>Archived legacy new-Fab leads · '+s.newFabLeads+'</h2>'+('<p>These are headline/link matches only, not verified or deduplicated facility records.</p>')+state.feedCandidates.map(c=>'<div class="box directoryItem">'+link(c.url,c.url)+'<p>'+esc(c.status)+'</p></div>').join('')+
    '<details class="box directoryItem"><summary>Discovery attempts and access holds</summary>'+state.discoveryAttempts.map(a=>'<p>'+esc(a.facilityId)+' · '+esc(a.result)+(a.seed?' · '+link(a.seed,new URL(a.seed).hostname):'')+'</p>').join('')+state.feedChecks.map(a=>'<p>'+link(a.feed,a.feed)+' · '+esc(a.result)+' · '+a.leads+' leads</p>').join('')+Object.entries(state.heldHosts).map(([h,r])=>'<p>'+esc(h)+' · '+esc(r)+'</p>').join('')+'</details>')
}
