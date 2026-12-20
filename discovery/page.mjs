export function buildDiscovery({state,registry,write,page,esc,link,csv}){
 const s=state.summary
 write('discovery.json',JSON.stringify({registry,state},null,2))
 write('discovery.csv',csv(state.leads.map(r=>({...r,signals:r.signals.join(' | '),possibleDuplicates:r.possibleDuplicates.map(d=>d.groupId||d.facilityId).join(' | ')}))))
 page('discovery/','Fab discovery','Automatic discovery of potentially new Australian physical fabrication sites, pending evidence review.',
 '<h1>Fab discovery</h1><p>Official operator, university, research infrastructure and government sources. Leads are not confirmed Fab groups.</p>'+
 '<div class="totals"><div><b>'+s.registeredSources+'</b>Registered sources</div><div><b>'+s.sourcesEverReadable+'</b>Ever readable</div><div><b>'+s.pendingLeads+'</b>Pending leads</div><div><b>'+s.bodySupported+'</b>Body-supported leads</div></div>'+
 '<p class="hint">Last run: '+esc(state.at)+' · '+esc(state.mode)+' · '+s.readable+'/'+s.checked+' source checks readable · '+s.requests+' requests. Source coverage is not nationwide completeness.</p>'+
 '<div class="actions">'+link('../census/','Fab census')+link('../monitor/','Known Fab monitoring')+link('../discovery.json','JSON ↓')+link('../discovery.csv','CSV ↓')+'</div>'+
 '<h2>Review queue</h2>'+(state.leads.length?state.leads.map(r=>'<details class="box directoryItem"><summary>'+esc(r.headline)+' · '+esc(r.disposition)+'</summary><p>'+esc(r.status)+'</p>'+link(r.url,'Source ↗')+'<p>'+esc(r.signals.join(' · '))+'</p>'+r.possibleDuplicates.map(d=>link(d.groupId?'../fabs/'+d.groupId+'/':'../facilities/'+d.facilityId+'/','Possible overlap: '+d.facilityId)).join('')+'</details>').join(''):'<p>No current candidates. This does not establish that no additional fabs exist.</p>')+
 '<h2>Source registry</h2>'+registry.sources.map(r=>{const h=state.sourceHistory[r.id];return '<details class="box directoryItem"><summary>'+esc(r.organisation)+' · '+esc(r.sector)+' · '+esc(r.region)+'</summary>'+link(r.url,'Official source ↗')+'<p>'+esc(h?'Last attempt '+h.lastAttempt+' · '+h.lastResult:'Not yet checked')+'</p><small>'+esc(h?.lastSuccess?'Last readable '+h.lastSuccess:'No successful reading')+'</small></details>'}).join(''))
}
