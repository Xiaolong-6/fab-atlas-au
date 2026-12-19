/** Build readable and machine-readable monitoring outputs from the same verified report. */
export function buildMonitor({monitor,write,page,esc,link,csv}){
  if(!monitor){
    page('monitor/','Automated monitoring','Facility monitoring candidate; no verified run yet.','<h1>Automated monitoring</h1><p>No V2.5.2 verified run has been published.</p>')
    return
  }
  const s=monitor.summary
  const labels={facility:'Facility-specific evidence',project:'Project-specific evidence',documentary:'Documentary evidence only',unverified:'No current matching evidence'}
  const count=k=>s.coverage[k]||0
  write('monitor.json',JSON.stringify(monitor,null,2))
  write('monitor.csv',csv(monitor.facilities.flatMap(r=>r.evidence.map(e=>({facilityId:r.facilityId,name:r.name,city:r.city,stage:r.stage,coverage:r.status,...e})))))
  write('monitor-alerts.json',JSON.stringify({at:monitor.at,alerts:monitor.alerts},null,2))
  const rows=Object.keys(labels).map(k=>'<h2>'+labels[k]+' · '+count(k)+'</h2>'+monitor.facilities.filter(r=>r.status===k).map(r=>'<details class="box directoryItem"><summary><b>'+esc(r.name)+'</b> · '+esc(r.city)+' · '+esc(r.stage)+'</summary>'+link('../facilities/'+r.facilityId+'/','Facility profile')+r.evidence.map(e=>'<p>'+link(e.url,new URL(e.url).hostname+' ↗')+' · '+esc(e.scope)+' · <strong>'+esc(e.result)+'</strong><br><small>Last successful read: '+esc(e.lastRead||'Never')+' · Next eligible check: '+esc(e.nextAttempt||'Unknown')+' · '+esc(e.method||'Not extracted')+'</small></p>').join('')+'</details>').join('')).join('')
  page('monitor/','Automated facility monitoring · V2.5.2','Weekly monitoring of facility-specific evidence and primary source health.',
    '<h1>Automated facility monitoring</h1><p>V2.5.2 · Latest run '+esc(monitor.at)+' UTC</p>'+
    '<div class="totals"><div><b>'+s.records+'</b>Records monitored</div><div><b>'+count('facility')+'</b>Facility-specific evidence</div><div><b>'+count('project')+'</b>Project-specific evidence</div><div><b>'+count('documentary')+'</b>Documentary only</div><div><b>'+count('unverified')+'</b>Unverified this run</div></div>'+
    '<p>Primary sources: <strong>'+s.primaryRead+'/'+s.primaryTotal+'</strong> readable this run. Supplementary sources: '+s.supplementaryRead+'/'+s.supplementaryTotal+' readable. '+s.deferred+' checks deferred under retry policy. A matched source documents a named facility or project; it does not certify day-to-day operations, equipment availability, access, or commissioning. Historical evidence is not current operational confirmation.</p>'+
    '<div class="actions">'+link('../monitor.csv','Evidence CSV ↓')+link('../monitor.json','Monitoring JSON ↓')+link('../monitor-alerts.json','Alerts JSON ↓')+link('../sources/','Source repair archive →')+link('https://github.com/Xiaolong-6/fab-atlas-au/tree/main/monitoring','Method & policy ↗')+'</div>'+
    '<details class="box directoryItem"><summary><b>Review queue · '+s.alerts+'</b></summary>'+monitor.alerts.map(a=>'<p><strong>'+esc(a.type)+'</strong> · '+esc(a.facilityId||a.facilityIds?.join(', ')||'source')+(a.url?' · '+link(a.url,new URL(a.url).hostname+' ↗'):'')+(a.added?.length||a.removed?.length?' · Added: '+esc(a.added?.join(', ')||'—')+' · Removed: '+esc(a.removed?.join(', ')||'—'):'')+'</p>').join('')+'</details>'+rows)
}
