import { esc, show, $ } from './ui.js'
import { inventory } from './catalog.js'
import { places } from './locations.js'
import { exportRows, correction } from './exports.js'
import { facilities, isProject } from './data.js'

function chart(title, values, filter) {
  const counts = new Map()
  for (const v of values) counts.set(v, (counts.get(v) || 0) + 1)
  const rows = [...counts].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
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
function stats(ds) {
  if (!ds.length) return '<p>No matching records. Adjust the filters to see a breakdown.</p>'
  const existing = ds.filter((d) => !isProject(d)).length
  const groups = ds.filter((d) => d.census?.countsTowardDocumentedFab).length
  const counts = [
    [groups, 'Fab groups'],
    [existing - groups, 'Other records'],
    [ds.length - existing, 'Projects'],
    [ds.length, 'Records'],
  ]
  return (
    '<div class="totals">' +
    counts.map(([n, t]) => '<div><b>' + n + '</b>' + t + '</div>').join('') +
    '</div>' +
    '<p><a href="census/">Australian fab census and counting method →</a> · <a href="sources/">Source verification →</a></p>' +
    '<p class="hint">Select a row to filter the explorer. Fab totals count representative records only. Shared sites are not counted twice.</p>' +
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
    chart(
      'External access',
      ds.flatMap((d) => d.accessModes),
      'access'
    ) +
    '</div></div>'
  )
}
function downloads(ds) {
  const tools = inventory(ds)
  return (
    '<p>Download your current selection in list order or choose the full directory below. CSV uses UTF-8. JSON retains nested evidence and source URLs.</p>' +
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
    '<h3>Complete datasets</h3><div class="actions">' +
    [
      'fab-groups.csv',
      'fab-groups.json',
      'census.csv',
      'census.json',
      'discovery.csv',
      'discovery.json',
      'funding-events.json',
      'facilities.csv',
      'facilities.json',
      'equipment.csv',
      'equipment.json',
      'history.json',
    ]
      .map((file) => '<a download href="' + file + '">' + file + ' ↓</a>')
      .join('') +
    '</div>' +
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
export function dataPanel(tab, ds) {
  const section = tab || 'Overview'
  const content = {
    Overview: () => stats(ds),
    Downloads: () => downloads(ds),
    History: () =>
      '<p>Published record edits since permanent IDs were introduced, within the latest 100 dataset revisions. Source updates tracks external page changes separately.</p><div id="revisions">Loading history…</div><div class="actions"><a href="https://github.com/Xiaolong-6/fab-atlas-au/commits/main/data/facilities.json" target="_blank" rel="noopener">All dataset commits ↗</a><button id="sourceHistory" class="link">Source updates</button></div>',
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
    $('sourceHistory').onclick = () => $('updates').click()
  }
  if (section === 'Contribute')
    $('fixRecord').onchange = (e) =>
      ($('issue').href = correction(ds.find((d) => d.id === e.target.value)))
  for (const b of document.querySelectorAll('[data-export]'))
    b.onclick = () => exportRows(ds, b.dataset.export, b.dataset.format)
}
