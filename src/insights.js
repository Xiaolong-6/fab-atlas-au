import { esc, $ } from './ui.js'
import { inventory } from './catalog.js'
import { exportRows, correction } from './exports.js'
import { facilities, isProject, loadDirectory } from './data.js'
import { results } from './search.js'
import { directoryIndex, applyFilter, retired } from './selection.js'
import { encode, filterKeys, selectionQuery } from './state.js'

function frequencies(values) {
  const counts = new Map()
  for (const v of values) counts.set(v, (counts.get(v) || 0) + 1)
  return [...counts].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
}
function chart(state, title, values, filter) {
  const rows = frequencies(values)
  const max = rows[0]?.[1] || 1
  const links = rows.map(([value, n]) => {
    const next = { ...state, caps: new Set(state.caps) }
    applyFilter(next, ...breakdownTarget(state, filter, value))
    return `<a href="../${esc(encode(next))}" data-breakdown="${filter}" data-value="${esc(value)}">
      <span>${esc(value)}</span><i style="--pct:${(100 * n) / max}%"></i><b>${n}</b></a>`
  })
  return `<div class="box chart"><h3>${title}</h3>${links.join('')}</div>`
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
      ? '<p>Each matching physical group counts once.' +
        (viaMember
          ? ` The search matched ${viaMember} ${viaMember === 1 ? 'group' : 'groups'} through a member other than the representative.`
          : '') +
        '</p><p><strong>Group representatives by type</strong> · ' +
        representativeTypes.map(([type, n]) => esc(type) + ' (' + n + ')').join(' / ') +
        '</p>'
      : '<p>In record views, only the representative contributes to the Fab total. Other records include shared members.</p>'
  return (
    '<div class="totals">' +
    counts.map(([n, t]) => '<div><b>' + n + '</b>' + t + '</div>').join('') +
    '</div>' +
    scope +
    '<p class="hint">Select a row to narrow these results. Access modes can overlap.</p>' +
    '<div class="charts">' +
    chart(
      state,
      'City or region',
      ds.map((d) => d.city),
      'city'
    ) +
    '<div>' +
    chart(
      state,
      'Project stage',
      ds.map((d) => d.stage),
      'stage'
    ) +
    chart(state, 'External access', accessBreakdown(ds, state, indexed), 'access') +
    '</div></div>'
  )
}
function downloads(ds) {
  const rows = [
    ['facilities', ds.length, 'Facility records'],
    ['equipment', inventory(ds).length, 'Equipment & specifications'],
  ].map(([key, n, label]) => {
    const buttons = ['csv', 'json'].map(
      (format) =>
        `<button class="outline" aria-label="${esc(label)} ${format.toUpperCase()}" data-export="${key}" data-format="${format}" ${n ? '' : 'disabled'}>${format.toUpperCase()} ↓</button>`
    )
    return `<div class="row downloadRow"><b>${esc(label)} · ${n}</b>${buttons.join('')}</div>`
  })
  return (
    '<p>Export the filtered results in list order. CSV uses UTF-8. JSON retains nested evidence and source URLs.</p>' +
    rows.join('')
  )
}
export function completeDatasets() {
  return (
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
                `<a download href="../${file}.${format}" aria-label="${label} ${format.toUpperCase()}">${format.toUpperCase()} ↓</a>`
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
    const res = await fetch('../history.json', { cache: 'no-cache' })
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
            '<details class="box directoryItem"><summary>' +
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
function describeSelection(state, options, count) {
  const filters = [
    state.stage,
    state.q && '“' + state.q + '”',
    ...filterKeys.map((key) => state[key]),
    ...[...state.caps].map((key) => options.get(key)?.label || retired.get(key)),
  ].filter(Boolean)
  return [count + (count === 1 ? ' result' : ' results'), ...filters].join(' · ')
}

async function renderSelection() {
  await loadDirectory()
  const { indexed, read, options } = directoryIndex(facilities)
  const state = read(selectionQuery(location.search))
  const matches = results(indexed, state)
  const ds = matches.map(({ d }) => d)
  $('selectionSummary').textContent = describeSelection(state, options, ds.length)
  if ($('filteredExports')) {
    $('filteredExports').innerHTML = downloads(ds)
    for (const b of document.querySelectorAll('[data-export]'))
      b.onclick = () => exportRows(ds, b.dataset.export, b.dataset.format)
  } else {
    $('stats').innerHTML = stats(matches, ds, state, indexed)
    const select = $('fixRecord')
    if (ds.length) {
      select.replaceChildren(...ds.map((d) => new Option(d.name, d.id)))
      select.hidden = false
      const issue = $('issue')
      issue.hidden = false
      select.onchange = () => {
        issue.href = correction(ds[select.selectedIndex])
      }
      select.onchange()
    } else
      $('correctionHint').textContent =
        'No matching records. Adjust the filters to correct a listing.'
    await revisions(ds)
  }
  // The target may have moved as the charts and revision history loaded.
  const target = document.getElementById(location.hash.slice(1))
  if (target?.classList.contains('reportSection')) target.scrollIntoView()
}

if ($('selectionSummary'))
  renderSelection().catch((error) => {
    console.error(error)
    $('selectionSummary').textContent =
      'Could not load this selection. Reload the page to try again.'
    if ($('revisions')) $('revisions').textContent = 'Use the GitHub revision log below.'
  })
