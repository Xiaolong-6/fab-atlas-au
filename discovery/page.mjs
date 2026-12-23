import { report } from '../scripts/resources.mjs'

export function discoveryRows(leads) {
  return leads.map(({ review, signals, possibleDuplicates, sourceRefs, ...lead }) => ({
    ...lead,
    signals: signals.join(' | '),
    possibleDuplicates: possibleDuplicates.map((d) => d.groupId || d.facilityId).join(' | '),
    sourceRefs: (sourceRefs || []).map((d) => d.url).join(' | '),
    reviewLeadId: review?.leadId,
    reviewDecision: review?.decision,
    reviewedAt: review?.reviewedAt,
    reviewRationale: review?.rationale,
    reviewGroupId: review?.groupId,
    reviewEvidenceUrl: review?.evidenceUrl,
    reviewEvidenceUrls: review?.evidenceUrls?.join(' | '),
  }))
}

function canonicalCandidate(raw) {
  try {
    const u = new URL(raw)
    u.hostname = u.hostname.replace(/^www\./, '')
    u.hash = ''
    u.pathname = u.pathname.replace(/\/$/, '') || '/'
    for (const k of [...u.searchParams.keys()])
      if (
        /^utm_/i.test(k) ||
        ['fbclid', 'gclid', 'mc_cid', 'mc_eid', 'ref', 'referrer'].includes(k.toLowerCase())
      )
        u.searchParams.delete(k)
    u.searchParams.sort()
    return u.href
  } catch {
    return raw
  }
}

export function buildDiscovery({
  state,
  registry,
  aiState: ai,
  fundingEvents,
  reviewWatch: watch,
  write,
  page,
  esc,
  link,
  csv,
}) {
  if (ai) write('ai-discovery.json', JSON.stringify(ai, null, 2))
  if (watch) write('revalidation.json', JSON.stringify(watch, null, 2))
  write('discovery.json', JSON.stringify({ registry, state }, null, 2))
  write('discovery.csv', csv(discoveryRows(state.leads)))

  const s = state.summary
  const rows = (items, render) => items.map(render).join('')
  const detail = (title, body) =>
    `<details class="box directoryItem"><summary>${esc(title)}</summary>${body}</details>`
  const group = (title, body) =>
    `<details class="box"><summary>${esc(title)}</summary>${body}</details>`
  const overlaps = (items) =>
    rows(items, (d) =>
      link(
        d.groupId ? '../fabs/' + d.groupId + '/' : '../facilities/' + d.facilityId + '/',
        'Possible overlap: ' + d.facilityId
      )
    )

  const direct = state.leads.filter((r) => !r.method.startsWith('funding '))
  const pending = direct.filter((r) => r.reviewRequired)
  const resolved = direct.filter((r) => !r.reviewRequired)
  function lead(r) {
    const refs = (r.sourceRefs || []).filter((x) => x.url !== r.url)
    return detail(
      r.headline + ' · ' + r.disposition,
      `<p>${esc(r.status)}</p>
      ${r.review ? '<p>' + esc(r.review.rationale) + ' · ' + esc(r.review.reviewedAt) + '</p>' : ''}
      ${link(r.url, 'Source ↗')}
      ${refs.length ? '<p>Corroborating links · ' + refs.map((x) => link(x.url, x.sourceId)).join(' · ') + '</p>' : ''}
      <p>${esc(r.signals.join(' · '))}</p>${overlaps(r.possibleDuplicates)}`
    )
  }

  function searchCandidates() {
    if (!ai) return ''
    const directLinks = new Set(state.leads.map((r) => canonicalCandidate(r.url)))
    const indexed = (ai.candidates || []).filter(
      (r) => r.kind !== 'funding lead' && !directLinks.has(canonicalCandidate(r.url))
    )
    const run = ai.lastRun
    const router = ai.routerHealth
    const status = router?.lastCatalog
      ? `<p>${esc(router.lastCatalog.eligible)} free models eligible at ${esc(router.lastCatalog.at)} · Last classification session ${esc(router.lastSession?.status || 'not started')}
      ${ai.routerProbe ? ' · Release acceptance ' + (ai.routerProbe.passed ? 'passed' : 'failed') + ' ' + esc(ai.routerProbe.at) : ''}. Only free models are used. Labels remain unverified.</p>`
      : ''
    const activity = run
      ? `Last search ${esc(run.at)} · ${run.attempts.filter((x) => x.result === 'ok').length} successful searches.
      Production search attempts this month · ${ai.budget.monthAttempts} (candidate runs share this budget).
      ${esc(run.triageStatus || 'Model triage status not recorded')}
      ${run.triageClassified != null ? ' · ' + esc(run.triageClassified) + ' classified' + (run.triageCandidates != null ? ' of ' + esc(run.triageCandidates) : '') + ' · ' + (run.triageDiagnostics || []).length + ' model attempts. Unclassified items remain subject to review.' : ''}
      ${run.halt ? 'Last run stopped · ' + esc(run.halt) + '.' : ''}`
      : 'No live API checks yet.'
    return group(
      'AI search candidates · ' + indexed.length + ' unverified URLs',
      `<p>These search results exclude financing leads and URLs already in the direct queue. Search excerpts cannot confirm a site reading or a Fab.</p>
      ${link('../ai-discovery.json', 'Search candidates JSON ↓')}
      ${group('Search activity and model checks', '<p>' + esc(ai.mode) + ' · ' + activity + '</p>' + status)}
      ${rows(indexed, (r) =>
        detail(
          r.title + ' · ' + (r.purpose || r.kind),
          link(r.url, 'Source ↗') +
            '<p>Unverified · ' +
            esc(r.aiTriage || 'Not model-classified') +
            ' · ' +
            esc(r.lastSeen) +
            '</p>' +
            overlaps(r.possibleDuplicates || [])
        )
      )}`
    )
  }

  function financing() {
    const f = fundingEvents.summary
    const reviewed = rows(fundingEvents.reviewedEvents, (e) =>
      detail(
        e.recipient +
          ' · ' +
          (e.program || e.fundingType) +
          ' · ' +
          (e.announced || 'Date unconfirmed'),
        `<p>${e.amountAUD === null ? 'Amount not entered' : 'A$' + e.amountAUD.toLocaleString('en-AU')} · ${esc(e.amountBasis)}</p>
      ${e.projectTotalAUD ? '<p>Project total · A$' + e.projectTotalAUD.toLocaleString('en-AU') + ' (not an additional grant)</p>' : ''}
      <p>${esc(e.decision)}</p>
      ${e.officialSources.map((u) => link(u, 'Official source ↗')).join(' ')}
      ${e.candidateSources.map((r) => link(r.url, r.matchBasis === 'reviewed source association' ? 'Reviewed related report ↗' : 'Possible related report (unverified) ↗')).join(' ')}`
      )
    )
    const clusters = rows(fundingEvents.pendingClusters, (c) =>
      detail(
        c.sources[0].title + ' · ' + c.identityBasis,
        rows(
          c.sources,
          (r) =>
            '<p>' + link(r.url, r.title) + ' · ' + esc(r.channel) + ' · ' + esc(r.lastSeen) + '</p>'
        )
      )
    )
    return `<p>${f.reviewedEvents} distinct events with ${f.linkedCandidateSources} linked source observations. Amounts may represent grants, investments or credit limits. They cannot be added together to measure total Fab spending.</p>
      <div class="actions">${link('../funding-events.json', 'Financing ledger JSON ↓')}</div>
      ${reviewed}
      ${group(
        'Unresolved financing source clusters · ' + f.pendingClusters,
        `<p>${f.pendingSourceObservations} observations in provisional clusters. Another ${f.contextObservations || 0} investor portfolio observations provide context only. These observations do not confirm financing events or new Fabs.</p>` +
          clusters
      )}`
  }

  function reviewCase(t) {
    const d = watch.direct.targets[t.id],
      i = watch.index.targets[t.id]
    const pending = watch.pendingTargetIds.includes(t.id)
    return detail(
      t.name + ' · ' + t.decision + (pending ? ' · new observation' : ''),
      `<p>${esc(t.rationale)}</p>
      ${t.lifecycleQuestion ? '<p>' + esc(t.lifecycleQuestion) + '</p>' : ''}
      ${t.aliases?.length ? '<p>Names and successors · ' + esc(t.aliases.join(' · ')) + '</p>' : ''}
      ${t.relatedWatchIds?.length ? '<p>Related review cases · ' + esc(t.relatedWatchIds.join(' · ')) + '</p>' : ''}
      ${t.facilityId ? link('../facilities/' + t.facilityId + '/', 'Existing record ↗') : ''}
      ${t.relatedFacilityIds.map((id) => link('../facilities/' + id + '/', 'Possible overlap: ' + id)).join(' ')}
      <p>${esc(d?.lastConsidered ? 'Last considered ' + d.lastConsidered : 'Not yet considered')} · ${d?.activeSource ? 'Matched source, not a verified Fab' : 'No active matched source'}</p>
      ${rows(t.sources, (s) => '<p>' + link(s.url, s.role + ' source ↗') + ' · ' + esc(d?.checks?.[s.url]?.result || 'not yet checked') + '</p>')}
      ${i ? '<p>Indexed observations (not direct readings) · ' + Object.keys(i.sources).length + '</p>' + rows(Object.values(i.sources), (s) => '<p>' + link(s.url, 'Indexed source ↗') + ' · ' + esc(s.lastSeen) + '</p>') : ''}`
    )
  }

  function revalidation() {
    const changed = watch.targets.filter((t) => watch.pendingTargetIds.includes(t.id))
    const remaining = watch.targets.filter((t) => !watch.pendingTargetIds.includes(t.id))
    const run = watch.direct.lastRun
    return `<p>New observations require review in ${changed.length} of ${watch.targets.length} excluded or unresolved cases. A source match identifies the reviewed document only. These cases do not count towards Fab groups, financing events or monitoring coverage.</p>
      <p class="hint">${run ? 'Last direct review ' + esc(run.at) + ' · ' + run.checks.length + ' targets considered · ' + run.checks.filter((t) => t.activeSource).length + ' with matched primary or alternate sources' : 'No direct revalidation run yet'}</p>
      <div class="actions">${link('../revalidation.json', 'Revalidation ledger JSON ↓')}</div>
      ${rows(changed, reviewCase)}
      ${remaining.length ? group('Cases without new observations · ' + remaining.length, rows(remaining, reviewCase)) : ''}`
  }

  function source(r) {
    const h = state.sourceHistory[r.id]
    return detail(
      r.organisation +
        ' · ' +
        r.sector +
        ' · ' +
        r.region +
        (r.kind === 'funding' ? ' · ' + r.fundingType + ' / ' + r.coverageMode : ''),
      `${link(r.url, 'Official source ↗')}
       <p>${esc(h ? 'Last attempt ' + h.lastAttempt + ' · ' + h.lastResult : 'Not yet checked')}</p>
       <small>${esc(h?.lastSuccess ? 'Last readable ' + h.lastSuccess : 'No successful reading')}</small>`
    )
  }

  function sources() {
    const fundingCoverage = s.fundingSourcesByType
      ? Object.entries(s.fundingSourcesByType)
          .map(
            ([k, n]) =>
              esc(k) + ' ' + (s.fundingReadableByType?.[k] || 0) + '/' + n + ' ever readable'
          )
          .join(' · ')
      : ''
    const fallbacks = ai?.indexedFallbacks || []
    const sectors = Map.groupBy(registry.sources, (r) => r.sector)
    return `<p>${s.sourcesEverChecked} sources considered at least once · ${s.registeredSources - s.sourcesEverChecked} yet to be considered. These checks do not establish nationwide coverage.</p>
      <p class="hint">Snapshot ${esc(state.at)} · ${esc(state.mode)} · ${s.readable}/${s.checked} source checks readable · ${s.requests} requests</p>
      <h3>Browse by sector</h3>
      ${rows([...sectors], ([sector, items]) => group(sector[0].toUpperCase() + sector.slice(1) + ' · ' + items.length, rows(items, source)))}
      <h3>Source coverage</h3>
      ${group(
        'Funding sources · ' +
          s.fundingSourcesEverReadable +
          '/' +
          s.fundingSources +
          ' ever readable',
        `<p>${s.pendingFundingLeads} pending funding leads include context and cannot be counted as unique financing events or confirmed Fabs. Interactive portals receive partial checks.</p>
        ${fundingCoverage ? '<p>' + fundingCoverage + '</p>' : ''}`
      )}
      ${
        fallbacks.length
          ? group(
              'Indexed monitoring fallbacks · ' + fallbacks.length,
              '<p>Search excerpts matched previously inaccessible registered URLs. These indirect observations are excluded from monitoring coverage.</p>' +
                rows(
                  fallbacks,
                  (x) =>
                    '<div class="box directoryItem">' +
                    link('../facilities/' + x.facilityId + '/', x.facilityId) +
                    ' · ' +
                    link(x.url, 'Indexed source ↗') +
                    '<p>' +
                    esc(x.lastSeen) +
                    ' · ' +
                    esc(x.status) +
                    ' · ' +
                    esc(x.availability || 'historical; freshness not assessed') +
                    '</p></div>'
                )
            )
          : ''
      }`
  }

  page(
    'discovery/',
    'Fab discovery',
    'Potential Australian fabrication sites, reviewed financing events and the sources behind them.',
    `<h1>Fab discovery</h1>
    <p>Explore possible fabrication sites and financing announcements. Only the ${link('../census/', 'Fab census')} counts documented groups. For evidence on existing records, see ${link('../monitor/', 'facility monitoring')}.</p>
    <div class="totals">
      <div><b>${s.registeredSources}</b>Registered sources</div>
      <div><b>${s.sourcesEverReadable}</b>Ever readable</div>
      <div><b>${s.pendingLeads}</b>Leads awaiting review</div>
      <div><b>${s.bodySupported}</b>Leads supported by page text</div>
    </div>` +
      report([
        {
          id: 'leads',
          title: 'Fab leads',
          body: `<p>The review queue includes ${pending.length} site leads and ${s.pendingFundingLeads} funding leads. We check announcements from operators, universities, research networks and government agencies. A lead alone cannot confirm a new Fab.</p>
        <div class="actions">${link('../discovery.csv', 'All leads CSV ↓')}${link('../discovery.json', 'Leads and source registry JSON ↓')}</div>
        ${pending.length ? rows(pending, lead) : '<p>No site leads currently await review. Other Fabs may still be missing from the directory.</p>'}
        ${resolved.length ? group('Previously reviewed leads · ' + resolved.length, rows(resolved, lead)) : ''}
        ${searchCandidates()}`,
        },
        fundingEvents && {
          id: 'funding',
          title: 'Reviewed financing events',
          nav: 'Financing events',
          body: financing(),
        },
        watch && {
          id: 'revalidation',
          title: 'Excluded and unresolved sites',
          nav: 'Site reviews',
          body: revalidation(),
        },
        { id: 'sources', title: 'Source registry', body: sources() },
      ])
  )
}
