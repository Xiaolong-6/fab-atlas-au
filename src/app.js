import './navigation.js'
import { $, esc, modal } from './ui.js'
import { facilities, censusInfo, loadRecords, isProject, sourceUpdates, loc } from './data.js'
import { groups, buildIndex, results, inScope, tokens, contains, normalise } from './search.js'
import { filterKeys, readURL, syncURL } from './state.js'
import { facets, filterTitles, technical } from './catalog.js'
import { breakdownTarget, dataPanel } from './insights.js'
import { card, initReference, showHubs, details } from './records.js'
import { initAtlas, renderMap, locate, highlightMap, resizeMap } from './map.js'

let s,
  byId,
  options,
  indexed,
  allowed,
  matches = [],
  typing = false,
  searchTimer = 0
const mobile = matchMedia('(max-width:800px)')
const titles = {
  ...filterTitles,
  region: 'State or territory',
  city: 'All cities',
  category: 'Specialisation',
  type: 'Facility type',
  node: 'ANFF node',
  phase: 'Project stage',
}
const unique = (a) => [...new Set(a)].sort()
// Preserve old shared capability URLs even if their last evidence has been
// moved to a historical note. A retired filter must not expand to all results.
const retired = new Map([
  ['fabrication.diamond-synthesis', 'Diamond synthesis'],
  ['fabrication.embossing', 'Embossing'],
  ['optical.spectrometer', 'Spectrometer'],
  ['equipment.uv-lamp', 'UV lamp'],
  ['equipment.laminator', 'Laminator'],
  ['equipment.embosser', 'Embosser'],
])
const read = (query = location.search) =>
  readURL(query, allowed, byId, new Map([...retired, ...options]))
function init() {
  byId = new Map(facilities.map((d) => [d.id, d]))
  ;({ options, indexed } = buildIndex(facilities))
  const visible = facets(facilities)
  allowed = {
    ...facets(facilities, true),
    city: unique(facilities.map((d) => d.city)),
    region: unique(facilities.map((d) => d.region)),
    category: unique(facilities.map((d) => d.category)),
    type: unique(facilities.flatMap((d) => d.type.split(' · '))),
    node: unique(facilities.flatMap((d) => (d.hubs || []).map((h) => h.node))),
    phase: unique(facilities.filter(isProject).map((d) => d.stage)),
  }
  for (const key of filterKeys) {
    $(key).setAttribute('aria-label', titles[key])
    $(key).replaceChildren(
      new Option(titles[key], ''),
      ...allowed[key].map((v) => {
        const option = new Option(v, v)
        if (visible[key] && !visible[key].includes(v)) option.hidden = true
        return option
      })
    )
    $(key).onchange = (e) => filter(key, e.target.value)
  }
  const projects = facilities.filter(isProject).length
  $('scope').textContent =
    censusInfo.summary.documentedFabGroups +
    ' documented Fab groups · ' +
    censusInfo.summary.otherRecords +
    ' other records · ' +
    projects +
    ' projects'
  for (const button of document.querySelectorAll('#resourceMenu button')) button.disabled = false
  initReference()
  initAtlas(facilities, {
    city: (v) => filter('city', v),
    mode: (map) => change({ map }),
    details: openDetails,
  })
  s = read()
  drawOptions()
  render()
  panel()
  syncURL(s, true)
  window.onpopstate = () => {
    typing = false
    if ($('drawerModal').open) $('drawerModal').close()
    s = read()
    render()
    panel()
  }
}
function filter(key, value) {
  s[key] = value
  if (key === 'region' && value && loc[s.city] !== value) s.city = ''
  if (key === 'city' && value && loc[value] !== s.region) s.region = ''
  if (key === 'node' && value) s.type = 'ANFF'
  if (key === 'type' && value !== 'ANFF') s.node = ''
  if (key === 'stage') s.phase = ''
  if (key === 'phase' && value) s.stage = 'Projects'
  if (s.stage === 'Projects') {
    s.caps.clear()
    for (const k of technical) s[k] = ''
    if (s.access !== 'Project only') s.access = ''
  }
  if (s.stage === 'Existing' && s.access === 'Project only') s.access = ''
  change()
}
function change(patch = {}, replace = false) {
  Object.assign(s, patch)
  syncURL(s, replace)
  render()
}
function reset() {
  const { view, map, stage } = s
  $('findCap').value = ''
  drawOptions()
  change({ ...read(''), view, map, stage })
  $('fit').click()
}
function drawOptions() {
  const words = tokens($('findCap').value)
  $('capList').innerHTML =
    Object.entries(groups)
      .map(([field, title]) => {
        const list = [...options.values()]
          .filter(
            (o) =>
              o.field === field &&
              words.every((w) => contains(normalise(o.label) + ' ' + o.label.toLowerCase(), w))
          )
          .sort((a, b) => a.label.localeCompare(b.label))
        if (!list.length) return ''
        return (
          '<details ' +
          (words.length || field === 'fabrication' || list.some((o) => s.caps.has(o.key))
            ? 'open'
            : '') +
          '><summary>' +
          title +
          '</summary><div class="capOptions">' +
          list
            .map(
              (o) =>
                '<label><input type="checkbox" data-cap="' +
                esc(o.key) +
                '" ' +
                (s.caps.has(o.key) ? 'checked' : '') +
                '>' +
                esc(o.label) +
                '<small>' +
                o.count +
                '</small></label>'
            )
            .join('') +
          '</div></details>'
        )
      })
      .join('') || '<p class="hint">No matching capabilities</p>'
}
function layout() {
  const view = mobile.matches && s.view !== 'map' ? 'list' : s.view || 'split'
  const changed = $('workspace').className !== view
  $('workspace').className = view
  for (const b of $('layout').children)
    b.setAttribute('aria-pressed', String(b.dataset.view === view))
  if (changed && view !== 'list') requestAnimationFrame(resizeMap)
}
function render() {
  if (searchTimer) {
    cancelAnimationFrame(searchTimer)
    searchTimer = 0
  }
  layout()
  const projects = s.stage === 'Projects'
  for (const key of filterKeys) {
    $(key).value = s[key]
    $(key).classList.toggle('active', !!s[key])
  }
  for (const o of $('city').options) o.hidden = !!(s.region && o.value && loc[o.value] !== s.region)
  const nodeEl = $('node'),
    typeEl = $('type')
  nodeEl.disabled = typeEl.value !== 'ANFF'
  nodeEl.hidden = nodeEl.disabled
  $('phase').hidden = !projects
  $('technical').hidden = projects
  $('access').hidden = projects
  if (technical.some((k) => s[k])) $('technical').open = true
  $('query').value = s.q
  $('sort').value = s.sort
  for (const b of $('stages').children) {
    const v = b.dataset.stage
    b.setAttribute('aria-pressed', String(v === s.stage))
    b.title =
      v === 'Fabs'
        ? 'One matching record per documented physical Fab group.'
        : v === 'Other'
          ? 'Services, shared records and unresolved facilities.'
          : v === 'Projects'
            ? 'Planned or developing capacity, including upgrades.'
            : 'All records in the national directory'
    const count = facilities.filter((d) => inScope(d, v)).length
    b.innerHTML = (v || 'All') + ' <b>' + count + '</b>'
  }
  for (const el of $('logic').children)
    el.setAttribute('aria-pressed', String(el.dataset.match === s.match))
  for (const id of ['capList', 'findCap', 'logic']) $(id).hidden = projects
  $('stageNote').textContent = projects
    ? 'Search planned capabilities by keyword. Select Fabs or All for verified equipment filters.'
    : 'Fabs searches all group members and shows one matching record per physical group. Other includes shared services and unresolved records. Unknown means the evidence did not establish a match.'
  for (const el of document.querySelectorAll('[data-cap]')) el.checked = s.caps.has(el.dataset.cap)
  const chips = [...filterKeys, 'q', 'stage']
    .filter((k) => s[k] && (k !== 'stage' || s.stage !== 'Fabs'))
    .map(
      (k) =>
        '<button data-clear="' +
        k +
        '">' +
        esc((technical.includes(k) ? titles[k] + ' · ' : '') + s[k]) +
        ' ×</button>'
    )
  for (const k of s.caps)
    chips.push(
      '<button data-drop="' +
        esc(k) +
        '">' +
        esc(options.get(k)?.label || retired.get(k) + ' (archived)') +
        ' ×</button>'
    )
  $('chips').innerHTML = chips.join('')
  $('drawer').textContent = 'Filters' + (chips.length ? ' · ' + chips.length : '')
  matches = results(indexed, s)
  $('count').textContent =
    matches.length +
    (s.stage === 'Fabs'
      ? matches.length === 1
        ? ' Fab group'
        : ' Fab groups'
      : matches.length === 1
        ? ' result'
        : ' results')
  $('done').textContent = 'Show results · ' + matches.length
  $('cards').innerHTML =
    matches.map((row) => card(row, s, options)).join('') ||
    '<div class="box empty">No documented matches. Try fewer filters.<br><br><button class="link" id="emptyReset">Reset filters</button></div>'
  if ($('emptyReset')) $('emptyReset').onclick = reset
  renderMap(
    matches.map((m) => m.d),
    s.map
  )
}
function panel() {
  if (s.facility) details(byId.get(s.facility))
  else if (s.panel === 'hubs') showHubs()
  else if (s.panel === 'updates') sourceUpdates()
  else if (s.panel === 'data') dataPanel(s.tab, matches, s, indexed)
  else if (modal.open) modal.close()
}
function openDetails(id) {
  Object.assign(s, { facility: id, panel: '', tab: '' })
  syncURL(s)
  panel()
}
function showOnMap(id) {
  if (modal.open) modal.close()
  const view = mobile.matches ? 'map' : s.view === 'map' ? 'map' : 'split'
  const patch = matches.some((m) => m.d.id === id)
    ? {}
    : { ...read(''), stage: inScope(byId.get(id), s.stage) ? s.stage : 'All' }
  if (Object.keys(patch).length) {
    $('findCap').value = ''
    drawOptions()
  }
  change({ ...patch, facility: '', panel: '', tab: '', map: 'street', view })
  requestAnimationFrame(() => locate(id))
}
modal.onclose = () => {
  if (modal.open) return
  Object.assign(s, { panel: '', tab: '', facility: '' })
  syncURL(s, true)
}
$('query').oninput = (e) => {
  s.q = e.target.value
  syncURL(s, typing)
  typing = true
  cancelAnimationFrame(searchTimer)
  searchTimer = requestAnimationFrame(() => {
    searchTimer = 0
    render()
  })
}
$('query').onblur = () => (typing = false)
$('sort').onchange = (e) => change({ sort: e.target.value })
$('findCap').oninput = drawOptions
$('reset').onclick = reset
$('drawer').onclick = () => {
  $('drawerContent').append($('filters'))
  $('drawerModal').showModal()
}
$('done').onclick = () => $('drawerModal').close()
$('drawerModal').onclose = () => $('filterSlot').append($('filters'))
document.addEventListener('change', ({ target: t }) => {
  if (t.dataset.cap) {
    if (t.checked) s.caps.add(t.dataset.cap)
    else s.caps.delete(t.dataset.cap)
    change()
  }
})
document.addEventListener('click', (e) => {
  const b = e.target.closest('button')
  if (!b) return
  const p = b.dataset
  if (p.panel) {
    if (b.closest('#resourceMenu')) $('resourceMenu').querySelector('summary').focus()
    Object.assign(s, { facility: '', panel: p.panel, tab: p.panelTab || '' })
    syncURL(s)
    panel()
  }
  if (p.tab) {
    s.tab = p.tab
    syncURL(s, true)
    panel()
  }
  if (p.breakdown) {
    modal.close()
    Object.assign(s, { panel: '', tab: '' })
    filter(...breakdownTarget(s, p.breakdown, p.value))
  }
  if (p.stage !== undefined) filter('stage', p.stage)
  if (p.view) change({ view: p.view })
  if (p.match) change({ match: p.match })
  if (p.clear) filter(p.clear, p.clear === 'stage' ? 'Fabs' : '')
  if (p.drop) {
    s.caps.delete(p.drop)
    change()
  }
  if (p.record) openDetails(p.record)
  if (p.locate) showOnMap(p.locate)
})
$('cards').onclick = (e) => {
  const article = e.target.closest('article')
  if (article) (e.target.closest('.locate') ? showOnMap : openDetails)(article.dataset.id)
}
function link(target) {
  const article = target?.closest('article')
  highlightMap(article ? byId.get(article.dataset.id) : null)
  const pin = target?.closest('[data-city],[data-ids]')
  for (const el of $('cards').querySelectorAll('article')) {
    const d = byId.get(el.dataset.id)
    el.classList.toggle(
      'linked',
      !!pin && (pin.dataset.city === d.city || !!pin.dataset.ids?.split(' ').includes(d.id))
    )
  }
}
for (const id of ['cards', 'mapPanel']) {
  $(id).onmouseover = $(id).onfocusin = (e) => link(e.target)
  $(id).onmouseleave = $(id).onfocusout = () => link(null)
}
mobile.onchange = () => {
  layout()
  requestAnimationFrame(resizeMap)
}
loadRecords(init)
  .then(() => {
    render()
    if (s.facility) panel()
  })
  .catch((error) => {
    console.error(error)
    $('cards').innerHTML =
      '<div class="box empty">Directory could not load. <button id="retry">Retry</button></div>'
    $('retry').onclick = () => location.reload()
  })
