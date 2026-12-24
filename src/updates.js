import { dateLabel, loadJSON } from './data.js'
import { esc, safeHref } from './text.js'

// Publish the timeline with the HTML. Retrieve the larger source ledger only on demand.
function checkHeading(run, index) {
  const entries = Object.entries(run.events)
  const supported = entries.filter(
    ([url, state]) => ['missing', 'unconfirmed'].includes(state) && run.support?.[url]?.digest
  ).length
  const changes = entries.filter(([, state]) => state === 'changed').length
  const kind = run.recovery?.mode?.startsWith('registry migration')
    ? 'Registry migration (no page requests)'
    : run.recovery
      ? 'Targeted recovery'
      : run.releaseProbe?.mode === 'registry reconciliation'
        ? 'Registry reconciliation'
        : 'Source check'
  const { recovery } = run
  return `<details class="box directoryItem" data-run="${index}">
    <summary>${dateLabel(run.at)} · ${esc(run.at.slice(11, 16))} UTC · ${kind} · ${run.read}/${run.total} readable · ${changes} changed</summary>
    ${recovery ? `<p>${recovery.attempted.length} URLs requested · ${recovery.held.length} held without a page request · ${recovery.retained} prior observations retained. Underlying dates are unchanged.</p>` : ''}
    ${supported ? `<p>${supported} incomplete checks have readable supporting material. These are excluded from the primary success count.</p>` : ''}
    <div data-readings><p>Enable JavaScript to see the individual source readings.</p></div>
  </details>`
}

export function updateSections(runs) {
  const timeline = runs.map(checkHeading)
  return [
    { id: 'latest', title: 'Latest snapshot', body: timeline[0] || '<p>First check pending.</p>' },
    timeline.length > 1 && {
      id: 'history',
      title: 'Previous checks',
      body: timeline.slice(1).join(''),
    },
    {
      id: 'notes',
      title: 'How to read the checks',
      body:
        '<p>Weekly checks compare text on official websites. A change in wording needs review. An access error does not establish that a facility or instrument is unavailable.</p>' +
        '<p>A registry migration retains earlier observations without requesting pages. Dated reviews and supporting documents are separate from automatic totals. Search results may reflect older pages.</p>' +
        '<div class="actions"><a href="../audit.json" download>Source history JSON ↓</a><a href="https://github.com/Xiaolong-6/fab-atlas-au/actions" target="_blank" rel="noopener">View GitHub Actions history ↗</a></div>',
    },
  ].filter(Boolean)
}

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
// Independent, dated readings. Never use these to set automatic check results.
function reviewNote(url, run, state, reviewedSources) {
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
function independentStatus(run, url, independent) {
  if (
    !independent ||
    independent.auditAt !== run.at ||
    !['missing', 'unconfirmed'].includes(run.events[url])
  )
    return ''
  const code = independent.results?.[url]
  return readingLabels.has(code) ? code : ''
}
function independentSummary(run, independent) {
  const values = Object.keys(run.events)
    .map((url) => independentStatus(run, url, independent))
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

const priority = [
  'missing',
  'unconfirmed',
  'not yet checked',
  'deferred',
  'extractor changed',
  'changed',
  'restored',
  'baseline',
  'retained',
  'unchanged',
]
function readings(index, [audit, independent, notes, records]) {
  const run = audit.runs[index]
  return (
    independentSummary(run, independent) +
    Object.entries(run.events)
      .sort((a, b) => priority.indexOf(a[1]) - priority.indexOf(b[1]))
      .map(([url, state]) => {
        const rec = audit.sources[url] || {}
        const names = records.filter((f) => f.sources.includes(url)).map((f) => f.name)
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
          (independentStatus(run, url, independent)
            ? '<p class=small>Independent review · ' +
              readingLabels.get(independentStatus(run, url, independent)) +
              '</p>'
            : '') +
          reviewNote(url, run, state, notes?.sources || {}) +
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
          (index === 0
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
      .join('')
  )
}

export function initUpdates() {
  let ledger
  for (const panel of document.querySelectorAll('details[data-run]')) {
    const host = panel.querySelector('[data-readings]')
    async function openRun() {
      if (!panel.open) return
      panel.removeEventListener('toggle', openRun)
      host.textContent = 'Loading source readings…'
      try {
        ledger ??= Promise.all([
          loadJSON('audit.json'),
          loadJSON('independent.json').catch(() => null),
          loadJSON('reviewed-sources.json').catch(() => null),
          loadJSON('facilities.json'),
        ])
        host.innerHTML = readings(Number(panel.dataset.run), await ledger)
      } catch {
        ledger = null
        host.textContent = 'Source history unavailable. Close and reopen this check to retry.'
        panel.addEventListener('toggle', openRun)
      }
    }
    panel.addEventListener('toggle', openRun)
    if (panel.open) openRun()
  }
}

if (globalThis.document) initUpdates()
