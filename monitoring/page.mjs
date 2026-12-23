import { report } from '../scripts/resources.mjs'

/** Build readable and machine-readable monitoring outputs from the same verified report. */
export function buildMonitor({monitor,groupRows=[],aiState,health,aiRepair,write,page,esc,link,csv}){
  if(!monitor){
    page('monitor/','Automated monitoring','Facility monitoring candidate; no verified run yet.','<h1>Automated monitoring</h1><p>No V2.5.2 verified run has been published.</p>')
    return
  }
  const s=monitor.summary
  const indexFallbacks=(aiState?.indexedFallbacks||[]).filter(x=>x.availability==='indexed only'&&monitor.facilities.some(r=>r.facilityId===x.facilityId&&r.failover?.scope!=='facility'))
  const indexEvidence=indexFallbacks.length?'<h3>Search-index fallback (not direct readings)</h3><p>These observations do not increase verified monitoring coverage.</p>'+indexFallbacks.map(x=>'<div class="box directoryItem">'+link('../facilities/'+x.facilityId+'/',x.facilityId)+' · '+link(x.url,'Indexed source ↗')+'<p>'+esc(x.status)+' · '+esc(x.lastSeen)+'</p></div>').join(''):''

  const representatives=new Set(groupRows.map(g=>g.representativeId))
  const expiring=monitor.facilities.filter(r=>representatives.has(r.facilityId) && r.failover?.active?.scope==='facility')
    .map(r=>{
      const active=r.failover.active
      const fresh=r.evidence.filter(e=>e.scope==='facility' && e.recentMatch)
      const other=new Set(fresh.map(e=>e.url)).size-1
      const latest=Math.max(...fresh.map(e=>Date.parse(e.lastRead)))
      const finalExpiry=new Date(latest+8*86400000).toISOString()
      const eligible=r.evidence.filter(e=>e.scope==='facility' && (!e.nextAttempt || Date.parse(e.nextAttempt)<=Date.parse(finalExpiry))
        && !['HTTP 401','HTTP 403','HTTP 429','HTTP 451','access check'].includes(e.result))
      return {id:r.facilityId,name:r.name,expiresAt:active.expiresAt,finalExpiry,other,
        otherDomains:r.failover.otherFreshSites.length,blocked:r.failover.blockedPrimary.length,
        eligible:eligible.length}
    }).sort((a,b)=>a.expiresAt.localeCompare(b.expiresAt))
  const expiryPanel='<details class="box" id="expiry"><summary>Upcoming facility checks · '+expiring.length+' groups with a fresh match</summary>'+
    '<p>Sorted by the selected source’s expiry (UTC). The last expiry includes fresh alternatives. The recovery count screens for direct denials and next check dates only. Host restrictions, access policy and request limits still apply.</p>'+
    expiring.map(x=>'<p>'+link('#'+x.id,x.name)+' · selected until '+esc(x.expiresAt)+' · last expiry '+esc(x.finalExpiry)+
      '<br><small>'+x.other+' alternate URLs · '+x.otherDomains+' additional domains · '+x.blocked+' primary HTTP 403 responses · '+x.eligible+' potential recovery rules before expiry</small></p>').join('')+'</details>'
  const migration=monitor.recovery?.mode==='registry migration (no page requests)'
  const snapshotKind=migration?'Registry migration · no page requests':monitor.recovery?'Targeted recovery':monitor.releaseProbe?.mode==='registry reconciliation'?'Registry reconciliation':'Source audit'
  const healthRows=Object.entries(health?.lanes||{}).map(([k,v])=>{
    const a=v.activity
    const dates=['audit','recovery'].includes(k)
      ? 'Heartbeat '+esc(v.lastAttempt||'Unknown')+' · Last actual request '+esc(v.lastRequestAt||'Unknown')+' · Last successful read '+esc(v.lastReadAt||'Unknown')
      : 'Last success '+esc(v.lastSuccess||'Never')
    const counts=a?' · '+esc(a.due??(a.attempted+a.held))+(k==='recovery'?' selected, ':' due, ')+esc(a.attempted)+' requested, '+esc(a.readable)+' readable, '+esc(a.matched)+' matched, '+esc(a.held)+' held':''
    return '<p>'+esc(k)+' · '+esc(v.status)+' · '+dates+counts+(v.detail?' · '+esc(v.detail):'')+'</p>'
  }).join('')
  const sourceDates=health?.sourceHealth?'<p>Latest primary source request '+esc(health.sourceHealth.lastPrimaryRequestAt||'Unknown')+' · Latest successful primary read '+esc(health.sourceHealth.lastPrimaryReadAt||'Unknown')+'</p>':''
  const repairRows=(aiRepair?.proposals||[]).map(r=>'<p>'+link(r.url,'Source ↗')+' · '+esc(r.facilityId)+' · '+esc(r.result)+' · '+esc(r.lastChecked)+' · Review required</p>').join('')
  const healthSection='<details class="box"><summary>Automation health and backup-source review</summary><p>Last scheduled heartbeat: '+esc(health?.lastScheduled||'Not yet observed')+'</p>'+healthRows+repairRows+'<p>'+link('../automation-health.json','Health JSON ↓')+' · '+link('../ai-repair.json','Backup proposals JSON ↓')+'</p></details>'
  const count=k=>(s.recentCoverage||s.coverage)[k]||0
  const active=r=>r.failover?.active?'<p><b>Active evidence</b> · '+link(r.failover.active.url,new URL(r.failover.active.url).hostname+' ↗')+' · '+esc(r.failover.route)+' · '+esc(r.failover.scope)+'<br><small>Fresh until '+esc(r.failover.active.expiresAt)+' · '+r.failover.otherFreshSites.length+' additional matching site domains.</small></p>':r.failover?'<p><b>No fresh matched evidence.</b></p>':''
  write('monitor.json',JSON.stringify(monitor,null,2))
  write('monitor.csv',csv(monitor.facilities.flatMap(r=>r.evidence.map(e=>({facilityId:r.facilityId,name:r.name,city:r.city,stage:r.stage,coverage:r.status,recentCoverage:r.recentStatus,...e,anchorGroups:e.anchorGroups?.map(g=>g.join(' OR ')).join(' AND ')})))))
  write('monitor-alerts.json',JSON.stringify({at:monitor.at,alerts:monitor.alerts,reviewQueue:monitor.reviewQueue||[]},null,2))
  // Keep the published data in its original order. Sort within each category for readers.
  function evidenceSection(scope, id, nav, title, description) {
    const rows = monitor.facilities
      .filter(r => (r.recentStatus || r.status) === scope)
      .sort((a, b) => a.name.localeCompare(b.name, 'en-AU'))
      .map(r=>'<details id="'+esc(r.facilityId)+'" class="box directoryItem"><summary><b>'+esc(r.name)+'</b> · '+esc(r.city)+' · '+esc(r.stage)+'</summary>'+link('../facilities/'+r.facilityId+'/','Facility profile')+'<p>Primary URLs readable: '+esc(r.primaryRead??'—')+'/'+esc(r.primaryTotal??'—')+' · matched alternate evidence: '+esc(r.alternativeMatches??'—')+'</p>'+active(r)+r.evidence.map(e=>'<p>'+link(e.url,new URL(e.url).hostname+' ↗')+' · '+esc(e.scope)+' · <b>'+esc(e.result)+'</b><br><small>Last successful read: '+esc(e.lastRead||'Never')+' · Next eligible check: '+esc(e.nextAttempt||'Unknown')+' · '+esc(e.method||'Not extracted')+'</small><br><small>Evidence rule: '+esc(e.anchorGroups?.map(g=>g.join(' OR ')).join(' AND ')||'—')+'</small></p>').join('')+'</details>').join('')
    return {
      id, nav, title: title + ' · ' + count(scope),
      body: '<p>' + description + '</p>' + (rows || '<p>No records in this category.</p>'),
    }
  }

  const alerts = expiryPanel +
    '<details class="box directoryItem"><summary><b>Snapshot alerts · '+s.alerts+'</b></summary>'+monitor.alerts.map(a=>'<p><b>'+esc(a.severity==='high'?'High priority · '+a.type:a.type)+'</b> · '+esc(a.facilityId||a.facilityIds?.join(', ')||'source')+(a.url?' · '+link(a.url,new URL(a.url).hostname+' ↗'):'')+(a.added?.length||a.removed?.length?' · Added: '+esc(a.added?.join(', ')||'—')+' · Removed: '+esc(a.removed?.join(', ')||'—'):'')+'</p>').join('')+'</details><details class="box"><summary><b>Persistent review queue · '+(s.pendingReview||0)+'</b></summary>'+(monitor.reviewQueue||[]).map(a=>'<p><b>'+esc(a.type)+'</b> · '+esc(a.facilityId||a.facilityIds?.join(', ')||'source')+(a.url?' · '+link(a.url,new URL(a.url).hostname+' ↗'):'')+'<br><small>First seen '+esc(a.firstSeen)+' · Review ID '+esc(a.id)+'</small></p>').join('')+'</details>' +
    '<div class="actions">'+link('../maintenance/','Automated maintenance →')+link('../monitor-alerts.json','Alerts JSON ↓')+'</div>'

  const coverage =
    '<p>The eight-day window ends at the snapshot time. A later failed request invalidates an earlier match.</p>'+
    '<p>Snapshot results for Fab representatives, excluding deferred matches · <b>'+ (s.fabGroupCoverage?.facility||0) +'/'+(s.documentedFabGroups||0)+'</b> with facility-specific evidence · '+(s.fabGroupCoverage?.documentary||0)+' documentary only · '+(s.fabGroupCoverage?.unverified||0)+' unverified. Shared records never inflate this group metric.</p>'+
    (s.failover?'<p><b>Fresh Fab coverage at snapshot time · '+(s.failover.groupScopes.facility||0)+'/'+s.documentedFabGroups+'</b> · '+s.failover.groupsWithFacilityFallback+' facility-level fallbacks ('+s.failover.groupsWithDistinctDomainFacilityFallback+' on different site domains) · '+s.failover.groupsWithoutFreshFacility+' without fresh facility-specific evidence. Fallbacks keep evidence available while the original URL remains unresolved.</p>':'')+
    '<p>Primary sources: <b>'+s.primaryRead+'/'+s.primaryTotal+'</b> readable in the snapshot. Supplementary sources: '+s.supplementaryRead+'/'+s.supplementaryTotal+' readable. '+(s.http403?'HTTP 403: '+s.http403.primary+' primary and '+s.http403.supplementary+' supplementary endpoints. ':'')+s.deferred+' checks deferred under retry policy; '+(s.hostRateLimited||0)+' skipped because their host rate-limited the queue; '+(s.hostBudgetSkipped||0)+' skipped by host time budget.</p>'+
    '<p>Records with at least one readable primary URL: '+(s.recordsWithReadablePrimary??'—')+'/'+s.records+'. Records with no readable primary but matching alternate evidence: '+(s.recordsWithNoReadablePrimaryAndMatchedAlternative??'—')+'.</p>'+
    '<p>Rolling eight-day coverage (including recent successful checks not yet due): '+(s.recentCoverage?.facility||0)+' facility, '+(s.recentCoverage?.project||0)+' project, '+(s.recentCoverage?.documentary||0)+' documentary, '+(s.recentCoverage?.unverified||0)+' unverified. A failed last attempt is excluded.</p>'+
    '<details class="box"><summary>Source checks and verification history</summary>'+sourceDates+
    (monitor.refinement?'<p>Release verification: initial readings '+esc(monitor.refinement.initialAt)+'; '+monitor.refinement.rechecked.length+' targeted rechecks in the final candidate; '+(monitor.refinement.retainedFailureLogs?.length||0)+' earlier failed readings retained from verified runner logs. Unchanged observations retain their actual check dates.</p>':'')+
    (migration?'<p>Registry reconciliation retained '+monitor.recovery.retained+' source records. Read dates reflect prior observations.</p>':monitor.recovery?'<p>Targeted recovery requested '+monitor.recovery.attempted.length+' URLs. '+monitor.recovery.held.length+' held without a page request. '+monitor.recovery.retained+' prior observations retained. Primary readability '+monitor.recovery.primaryBefore+'/'+s.primaryTotal+' → '+monitor.recovery.primaryAfter+'/'+s.primaryTotal+'. Exact source read dates remain visible.</p>':'')+(monitor.releaseProbe?'<p>Release verification: '+monitor.releaseProbe.attempted+' targeted source checks; '+monitor.releaseProbe.retainedObservations+' observations retained from '+esc(monitor.releaseProbe.retainedAt)+'. Exact last-read dates remain visible.</p>':'')+
    '<p>'+link('https://github.com/Xiaolong-6/fab-atlas-au/blob/main/research/v2.6.6/403-review.json','403 review ledger ↗')+'</p></details>'+
    healthSection+indexEvidence+
    '<div class="actions">'+link('../sources/','Source review archive')+
    '<a class="needsJS" href="../?panel=updates">Source updates</a>'+link('https://github.com/Xiaolong-6/fab-atlas-au/tree/main/monitoring','Method & policy ↗')+'</div>'

  page('monitor/','Automated facility monitoring · V'+esc(monitor.version),'Weekly monitoring of facility-specific evidence and primary source health.',
    '<h1>Automated facility monitoring</h1>'+
    '<p>See which sources matched each record in the eight days up to the snapshot date. A match cannot confirm daily operation, equipment availability, access or commissioning.</p>'+
    '<p class="hint">Snapshot V'+esc(monitor.version)+' · '+snapshotKind+' · '+esc(monitor.at)+'</p>'+
    '<div class="totals"><div><b>'+s.records+'</b>Records monitored</div>'+
    '<div><b>'+count('facility')+'</b>Facility-specific evidence</div>'+
    '<div><b>'+count('project')+'</b>Project-specific evidence</div>'+
    '<div><b>'+count('documentary')+'</b>Documentary only</div>'+
    '<div><b>'+count('unverified')+'</b>Unverified in snapshot</div></div>'+
    '<div class="actions">'+link('../monitor.csv','Evidence CSV ↓')+link('../monitor.json','Monitoring JSON ↓')+'</div>'+
    report([
      evidenceSection('facility','evidence','Facility evidence','Facility-specific evidence',
        'The source names the facility or documents a specific capability. Open a record to see the source and the terms checked.'),
      evidenceSection('project','projects','Project evidence','Project-specific evidence',
        'Funding, planning or construction documents can identify a project without confirming a change in its stage.'),
      evidenceSection('documentary','documentary','Documentary only','Documentary evidence only',
        'Only historical or supporting documents matched. They cannot establish current operating status.'),
      evidenceSection('unverified','unverified','Unverified','No current matching evidence',
        'The latest checks found no qualifying match. A failed request or a changed page alone cannot establish closure.'),
      { id:'alerts', nav:'Alerts & checks', title:'Alerts and upcoming checks', body:alerts },
      { id:'methods', nav:'Coverage & methods', title:'Coverage and methods', body:coverage },
    ]))
}
