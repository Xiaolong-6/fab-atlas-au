import { esc, show, $ } from './ui.js'
import { inventory } from './catalog.js'
import { exportRows, correction } from './exports.js'
import { facilities, isProject } from './data.js'
import { results } from './search.js'

function frequencies(values) {
  const counts = new Map()
  for (const v of values) counts.set(v, (counts.get(v) || 0) + 1)
  return [...counts].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
}
function chart(title, values, filter) {
  const rows = frequencies(values)
  const max = rows[0]?.[1] || 1
  return (
    '<div class="box chart"><h3>' +
    title +
    '</h3>' +
    rows
      .map(
        ([k, n]) =>
          '<button data-breakdown="' +
          filter +
          '" data-value="' +
          esc(k) +
          '"><span>' +
          esc(k) +
          '</span><i style="--pct:' +
          (100 * n) / max +
          '%"></i><b>' +
          n +
          '</b></button>'
      )
      .join('') +
    '</div>'
  )
}
// Existing is a property of every Fabs and Other result. Only All can be narrowed to it.
export function breakdownTarget(state, key, value) {
  if (key === 'access' && state.access) return [key, state.access]
  if (key !== 'stage') return [key, value]
  if (value !== 'Existing') return ['phase', value]
  return ['stage', state.stage === 'All' ? 'Existing' : state.stage]
}
export function selectionSummary(matches, stage) {
  const grouped = stage === 'Fabs'
  const groups = new Map()
  let projects = 0
  let viaMember = 0
  for (const { d, groupRepresentative } of matches) {
    if (isProject(d)) projects++
    if (!d.census?.countGroup || (!grouped && !d.census.countsTowardDocumentedFab)) continue
    const representative = groupRepresentative || d
    groups.set(d.census.countGroup, representative)
    if (d.id !== representative.id) viaMember++
  }
  return {
    groups: groups.size,
    other: matches.length - projects - groups.size,
    projects,
    viaMember,
    representativeTypes: frequencies([...groups.values()].map((d) => d.type)),
  }
}
export function accessBreakdown(ds, state, indexed) {
  if (state.access) return ds.map(() => state.access)
  if (state.stage !== 'Fabs') return ds.flatMap((d) => d.accessModes)
  // An access filter can match a member hidden by the representative. Count each
  // mode once per group, using only records that also satisfy the other filters.
  const byGroup = new Map(ds.map((d) => [d.census.countGroup, new Set()]))
  for (const { d } of results(indexed, { ...state, stage: 'Existing' })) {
    const modes = byGroup.get(d.census?.countGroup)
    if (modes) for (const mode of d.accessModes) modes.add(mode)
  }
  return [...byGroup.values()].flatMap((modes) => [...modes])
}
function stats(matches, ds, state, indexed) {
  if (!ds.length) return '<p>No matching records. Adjust the filters to see a breakdown.</p>'
  const { groups, other, projects, viaMember, representativeTypes } = selectionSummary(
    matches,
    state.stage
  )
  const counts = [
    [groups, groups === 1 ? 'Fab group' : 'Fab groups'],
    [other, other === 1 ? 'Other record' : 'Other records'],
    [projects, projects === 1 ? 'Project' : 'Projects'],
    [ds.length, ds.length === 1 ? 'Record' : 'Records'],
  ]
  const scope =
    state.stage === 'Fabs'
      ? '<p>Each matched physical group counts once. The search matched ' +
        viaMember +
        (viaMember === 1 ? ' group' : ' groups') +
        ' through a member other than the representative.</p><p><strong>Group representatives by type</strong> · ' +
        representativeTypes.map(([type, n]) => esc(type) + ' (' + n + ')').join(' / ') +
        '</p>'
      : '<p>In record views, only the representative contributes to the Fab total. Other records include shared members.</p>'
  return (
    '<div class="totals">' +
    counts.map(([n, t]) => '<div><b>' + n + '</b>' + t + '</div>').join('') +
    '</div>' +
    '<p><a href="census/">Australian fab census and counting method →</a> · <a href="sources/">Source review archive →</a></p>' +
    scope +
    '<p class="hint">Select a row to narrow these results. Access modes can overlap.</p>' +
    '<div class="charts">' +
    chart(
      'City or region',
      ds.map((d) => d.city),
      'city'
    ) +
    '<div>' +
    chart(
      'Project stage',
      ds.map((d) => d.stage),
      'stage'
    ) +
    chart('External access', accessBreakdown(ds, state, indexed), 'access') +
    '</div></div>'
  )
}
function downloads(ds) {
  const tools = inventory(ds)
  return (
    '<h3>Current selection</h3><p>Export the filtered results in list order. CSV uses UTF-8. JSON retains nested evidence and source URLs.</p>' +
    [
      ['facilities', ds.length, 'Facility records'],
      ['equipment', tools.length, 'Equipment & specifications'],
    ]
      .map(
        ([key, n, label]) =>
          '<div class="row downloadRow"><b>' +
          label +
          ' · ' +
          n +
          '</b>' +
          ['csv', 'json']
            .map(
              (format) =>
                '<button class="outline" data-export="' +
                key +
                '" data-format="' +
                format +
                '" ' +
                (n ? '' : 'disabled') +
                '>' +
                format.toUpperCase() +
                ' ↓</button>'
            )
            .join('') +
          '</div>'
      )
      .join('') +
    '<h3>Complete datasets</h3>' +
    [
      ['facilities', 'Facilities and projects'],
      ['equipment', 'Equipment and specifications'],
      ['fab-groups', 'Physical Fab groups'],
      ['census', 'Census decisions'],
      ['census-sources', 'Census citations'],
      ['monitor', 'Facility monitoring'],
      ['discovery', 'Discovery leads'],
      ['funding-events', 'Financing events', ['json']],
      ['history', 'Directory edits', ['json']],
    ]
      .map(
        ([file, label, formats = ['csv', 'json']]) =>
          '<div class="row downloadRow"><b>' +
          label +
          '</b>' +
          formats
            .map(
              (format) =>
                `<a download href="${file}.${format}" aria-label="${label} ${format.toUpperCase()}">${format.toUpperCase()} ↓</a>`
            )
            .join('') +
          '</div>'
      )
      .join('') +
    '<p class="hint">Equipment rows describe inventory entries and source-linked specifications. They are not counts of unique instruments. Empty fields indicate missing evidence. Coordinates derived from OpenStreetMap contributors (ODbL), Mapcarta and cited plans. Respect the original sources and attribution requirements.</p>'
  )
}
async function revisions(ds) {
  const host = $('revisions')
  const ids = new Set(ds.map((d) => d.id))
  try {
    const res = await fetch('history.json', { cache: 'no-cache' })
    if (!res.ok) throw Error(res.status)
    const runs = await res.json()
    host.innerHTML =
      runs
        .map((run) => {
          const edits = run.edits.filter(
            (e) => ids.has(e.id) || (ds.length === facilities.length && e.action === 'removed')
          )
          if (!edits.length) return ''
          return (
            '<details><summary>' +
            esc(run.at.slice(0, 10)) +
            ' · ' +
            edits.length +
            ' records · ' +
            esc(run.subject) +
            '</summary>' +
            '<a target="_blank" rel="noopener" href="https://github.com/Xiaolong-6/fab-atlas-au/commit/' +
            run.sha +
            '">Review exact changes ↗</a>' +
            edits
              .map(
                (e) =>
                  '<div class="source"><b>' +
                  esc(e.name) +
                  '</b><p>' +
                  esc(e.action) +
                  ' · ' +
                  esc(e.fields.join(', ')) +
                  '</p></div>'
              )
              .join('') +
            '</details>'
          )
        })
        .join('') || '<p>No recorded edits for these results since the V2 baseline.</p>'
  } catch {
    host.textContent = 'History unavailable. Use the GitHub revision log below.'
  }
}
export function dataPanel(tab, matches, state, indexed) {
  const ds = matches.map(({ d }) => d)
  const section = tab || 'Overview'
  const content = {
    Overview: () => stats(matches, ds, state, indexed),
    Downloads: () => downloads(ds),
    History: () =>
      '<p>Published record edits since permanent IDs were introduced, within the latest 100 dataset revisions. For changes to external websites, see Source updates.</p><div id="revisions">Loading history…</div><div class="actions"><a href="https://github.com/Xiaolong-6/fab-atlas-au/commits/main/data/facilities.json" target="_blank" rel="noopener">All dataset commits ↗</a><button data-panel="updates" class="link">Source updates</button></div>',
    Contribute: () =>
      '<h3>Correct a listing</h3><p>Choose a record to open a prefilled public GitHub issue. Add an official source and review the draft before submitting. Include public information only.</p><select aria-label="Facility to correct" id="fixRecord">' +
      ds.map((d) => '<option value="' + d.id + '">' + esc(d.name) + '</option>').join('') +
      '</select><div class="actions">' +
      (ds.length
        ? '<a target="_blank" rel="noopener" id="issue" href="' +
          esc(correction(ds[0])) +
          '">Report an error ↗</a>'
        : '') +
      '<a target="_blank" rel="noopener" href="' +
      esc(correction()) +
      '">Suggest a facility ↗</a></div>',
  }
  show(
    'Directory data · ' + ds.length + ' of ' + facilities.length,
    '<div class="switch tabs">' +
      Object.keys(content)
        .map(
          (t) =>
            '<button data-tab="' + t + '" aria-pressed="' + (section === t) + '">' + t + '</button>'
        )
        .join('') +
      '</div>' +
      content[section](),
    true
  )
  if (section === 'History') {
    revisions(ds)
  }
  if (section === 'Contribute')
    $('fixRecord').onchange = (e) =>
      ($('issue').href = correction(ds.find((d) => d.id === e.target.value)))
  for (const b of document.querySelectorAll('[data-export]'))
    b.onclick = () => exportRows(ds, b.dataset.export, b.dataset.format)
}
