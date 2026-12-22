import { $, show } from './ui.js'
import { esc, safeHref } from './text.js'
import { setPlaces } from './locations.js'
export const facilities = []
export let censusInfo = null
export let loc = {}
export const hubKeys = (d) => (d.hubs || []).map((h) => h.node + ' / ' + h.host)
export const isProject = (d) => d.stage !== 'Existing'
let independent = null
let reviewedSources = {}
let sourceLoad = null
let auditBrief = null
export let marks = {}
let audit = { runs: [], sources: {} }
async function loadJSON(file) {
  const res = await fetch(new URL(file, import.meta.url), { cache: 'default' })
  if (!res.ok) throw Error(file)
  return res.json()
}
export function validateDirectory(records, census, geo) {
  if (
    !Array.isArray(records) ||
    census.schemaVersion !== 1 ||
    geo.schemaVersion !== 1 ||
    !Array.isArray(census.records) ||
    !Array.isArray(census.groups)
  )
    throw Error('Unsupported directory schema')
  const ids = new Set(records.map((r) => r.id))
  const decisions = new Map(census.records.map((r) => [r.facilityId, r]))
  const reps = new Set(census.groups.map((g) => g.representativeId))
  if (
    ids.size !== records.length ||
    decisions.size !== records.length ||
    census.records.length !== records.length ||
    reps.size !== census.groups.length ||
    reps.size !== census.summary.documentedFabGroups ||
    records.some((r) => !decisions.has(r.id) || !geo.cities[r.city]) ||
    census.records.some(
      (r) => !ids.has(r.facilityId) || r.countsTowardDocumentedFab !== reps.has(r.facilityId)
    )
  )
    throw Error('Census mismatch')
  return decisions
}
export async function loadRecords(onReady) {
  const [records, census, geo, brief] = await Promise.all([
    loadJSON('facilities.json'),
    loadJSON('census.json'),
    loadJSON('geography.json'),
    loadJSON('audit-summary.json').catch(() => null),
  ])
  const decisions = validateDirectory(records, census, geo)
  censusInfo = census
  loc = geo.cities
  setPlaces(geo.places)
  auditBrief = brief
  facilities.push(
    ...records.map((d) => ({ ...d, region: loc[d.city], census: decisions.get(d.id) }))
  )
  const button = $('updates')
  button.title = 'Source snapshot: ' + dateLabel(brief?.at)
  button.disabled = false
  button.onclick = async () => {
    show('Source updates', '<p>Loading detailed source history…</p>')
    try {
      sourceLoad ??= Promise.all(
        ['audit', 'independent', 'reviewed-sources'].map((k) =>
          loadJSON(k + '.json').catch(() => null)
        )
      )
      const [report, review, notes] = await sourceLoad
      if (!report?.runs) {
        sourceLoad = null
        throw Error('Source history unavailable')
      }
      audit = report
      independent = review
      reviewedSources = notes?.sources || {}
      if ($('modal')?.open && $('modal-title')?.textContent === 'Source updates') reportView()
    } catch {
      if ($('modal')?.open && $('modal-title')?.textContent === 'Source updates')
        show(
          'Source updates',
          '<p>Source history unavailable. Reopen to retry.</p><a href="monitor/">Monitoring report</a>'
        )
    }
  }
  onReady()
  // Logos are decorative; neither dataset loading nor first render blocks on them.
  marks = await loadJSON('marks.json').catch(() => ({}))
}
const dateLabel = (s) =>
  s
    ? new Date(s).toLocaleDateString('en-AU', {
        day: 'numeric',
        month: 'short',
        year: 'numeric',
        timeZone: 'UTC',
      })
    : 'Pending'
const states = {
  retained: 'Prior reading retained',
  'not yet checked': 'First check pending',
  deferred: 'Deferred (retry policy)',
  'extractor changed': 'Extraction changed',
  baseline: 'First reading',
  missing: 'Link missing',
  unconfirmed: 'Check incomplete',
  changed: 'Text changed',
  restored: 'Access restored',
  unchanged: 'No change',
}
export function summary(facility) {
  const run = audit.runs[0] || auditBrief
  let msg = 'Curated evidence review ' + dateLabel(facility.reviewed)
  if (run) {
    const affected = facility.sources.filter((url) =>
      ['missing', 'unconfirmed', 'changed'].includes(run.events[url])
    )
    if (facility.sources.some((url) => !run.events[url] || run.events[url] === 'not yet checked'))
      return msg + ' · New source check pending'
    msg +=
      ' · ' +
      (run.recovery?.mode?.startsWith('registry migration')
        ? 'Source registry reconciled (no page requests) '
        : run.recovery
          ? 'Targeted recovery snapshot '
          : run.releaseProbe?.mode === 'registry reconciliation'
            ? 'Prior source snapshot '
            : 'Automated source-check run ') +
      dateLabel(
        run.releaseProbe?.mode === 'registry reconciliation' ? run.releaseProbe.retainedAt : run.at
      )
    if (affected.length) msg += ' · ' + affected.length + ' to review'
  }
  return msg
}
// Independent, dated readings. Never use these to set automatic check results.
function reviewNote(url, run, state) {
  const item = reviewedSources[url]
  if (!item || !['missing', 'unconfirmed'].includes(state) || run.at.slice(0, 10) < '2026-12-18')
    return ''
  return '<p class=small>' + esc(item[0]) + ' · 18 Dec 2026 · ' + esc(item[1]) + '</p>'
}
const readingLabels = new Map([
  ['body', 'Page text retrieved'],
  ['indexed', 'Search index only'],
  ['redirect', 'Redirected away from source'],
  ['unknown', 'Unconfirmed'],
])
function independentStatus(run, url) {
  if (
    !independent ||
    independent.auditAt !== run.at ||
    !['missing', 'unconfirmed'].includes(run.events[url])
  )
    return ''
  const code = independent.results?.[url]
  return readingLabels.has(code) ? code : ''
}
function independentSummary(run) {
  const values = Object.keys(run.events)
    .map((url) => independentStatus(run, url))
    .filter(Boolean)
  if (!values.length) return ''
  const counts = [...readingLabels]
    .map(([key, title]) => [values.filter((v) => v === key).length, title])
    .filter(([n]) => n)
    .map(([n, title]) => n + ' ' + title.toLowerCase())
  return (
    '<p class=small><strong>Independent web review · ' +
    dateLabel(independent.reviewed) +
    '</strong><br>' +
    counts.join(' · ') +
    '<br>Web retrieval may use cached pages. These results do not change GitHub’s direct checks.</p>'
  )
}
function reportView() {
  const runs = audit.runs
  const intro =
    '<p><a href="discovery/">Fab discovery and review queue →</a></p><p><a href="maintenance/">Automated source maintenance →</a></p><p><a href="monitor/">Automated facility monitoring and review queue →</a></p><p><a href="sources/">V2.5.1: source-by-source review and repaired links →</a></p><p>Weekly checks compare official webpage text. Dated review notes and supporting documents are separate from the automatic totals. Indexed sources may reflect older versions. Changes in wording or equipment terms need human review. Access errors do not establish that a facility or instrument is unavailable.</p>'
  const panels = runs.map((run, i) => {
    const entries = Object.entries(run.events)
    const supported = entries.filter(
      ([url, state]) => ['missing', 'unconfirmed'].includes(state) && run.support?.[url]?.digest
    ).length
    const changes = entries.filter(([, state]) => state === 'changed').length
    return (
      '<details ' +
      (i === 0 ? 'open' : '') +
      '><summary>' +
      dateLabel(run.at) +
      ' · ' +
      run.at.slice(11, 16) +
      ' UTC · ' +
      (run.recovery?.mode?.startsWith('registry migration')
        ? 'Registry migration (no page requests) · '
        : run.recovery
          ? 'Targeted recovery · '
          : run.releaseProbe?.mode === 'registry reconciliation'
            ? 'Registry reconciliation · '
            : '') +
      run.read +
      '/' +
      run.total +
      ' readable · ' +
      changes +
      ' changed</summary>' +
      (run.recovery
        ? '<p class=small>' +
          run.recovery.attempted.length +
          ' URLs requested; ' +
          run.recovery.held.length +
          ' held without page request; ' +
          run.recovery.retained +
          ' prior observations retained. Underlying dates are unchanged.</p>'
        : '') +
      (supported
        ? '<p class=small>' +
          supported +
          ' incomplete checks have readable supporting material. These are excluded from the primary success count.</p>'
        : '') +
      independentSummary(run) +
      entries
        .sort(
          (a, b) =>
            [
              'missing',
              'unconfirmed',
              'deferred',
              'extractor changed',
              'changed',
              'restored',
              'baseline',
              'unchanged',
            ].indexOf(a[1]) -
            [
              'missing',
              'unconfirmed',
              'deferred',
              'extractor changed',
              'changed',
              'restored',
              'baseline',
              'unchanged',
            ].indexOf(b[1])
        )
        .map(([url, state]) => {
          const rec = audit.sources[url] || {}
          const names = facilities.filter((f) => f.sources.includes(url)).map((f) => f.name)
          const diff = run.diffs?.[url]
          const doc = run.support?.[url]
          return (
            '<div class="source"><b>' +
            esc(states[state] || state) +
            '</b> · ' +
            esc(run.results?.[url] || '') +
            '<a href="' +
            safeHref(url) +
            '" rel="noopener" target="_blank">' +
            esc(url) +
            '</a>' +
            '<small>' +
            (names.length > 4 ? names.length + ' facilities' : esc(names.join(' · '))) +
            '</small>' +
            (independentStatus(run, url)
              ? '<p class=small>Independent review · ' +
                readingLabels.get(independentStatus(run, url)) +
                '</p>'
              : '') +
            reviewNote(url, run, state) +
            (doc
              ? '<p class=small>Supplementary source · ' +
                esc(doc.status) +
                '</p><a href="' +
                safeHref(doc.url) +
                '" target="_blank" rel="noopener">' +
                esc(doc.label) +
                '</a><small>Background only. This does not confirm the current equipment list.</small>'
              : '') +
            (diff
              ? '<p>' +
                ['added', 'removed']
                  .map((k) => (diff[k].length ? k + ' terms: ' + esc(diff[k].join(', ')) : ''))
                  .filter(Boolean)
                  .join(' · ') +
                '</p>'
              : '') +
            (!i
              ? '<p class=small>Last readable by GitHub: ' +
                (rec.read ? dateLabel(rec.read) : 'No successful reading') +
                ' · Next eligible check: ' +
                (rec.nextAttempt ? dateLabel(rec.nextAttempt) : 'Pending') +
                (rec.holdReason ? ' · ' + esc(rec.holdReason) : '') +
                '</p>'
              : '') +
            '</div>'
          )
        })
        .join('') +
      '</details>'
    )
  })
  show(
    'Source updates',
    intro +
      (panels.join('') || '<h3>First check pending</h3>') +
      '<a href="https://github.com/Xiaolong-6/fab-atlas-au/actions" target="_blank" rel="noopener">View GitHub Actions history</a>'
  )
}
