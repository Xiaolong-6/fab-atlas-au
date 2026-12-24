// Share only validated URL values. IDs are assigned once in facilities.json.
import { filterTitles, nominalRoom } from './catalog.js'
export const filterKeys = [
  ...Object.keys(filterTitles),
  'region',
  'city',
  'category',
  'type',
  'node',
  'phase',
]
const defaults = {
  q: '',
  stage: 'Fabs',
  sort: '',
  match: 'all',
  map: 'cities',
  view: '',
  facility: '',
  panel: '',
  tab: '',
}
export function readURL(search, allowed, byId, options) {
  const p = new URLSearchParams(search)
  const s = { ...defaults, q: p.get('q') || '' }
  if (
    !p.has('stage') &&
    [...p.keys()].some((k) => ['q', 'cap', 'facility', ...filterKeys].includes(k))
  )
    s.stage = 'All'
  for (const key of filterKeys) {
    const value = key === 'room' ? nominalRoom(p.get(key)) : p.get(key)
    s[key] = allowed[key]?.includes(value) ? value : ''
  }
  for (const [key, values] of Object.entries({
    stage: ['Fabs', 'Other', 'All', 'Existing', 'Projects'],
    sort: ['name', 'city'],
    match: ['any'],
    map: ['street'],
    view: ['map', 'list', 'split'],
    panel: ['data', 'hubs', 'updates'],
    tab: ['Overview', 'Downloads', 'History', 'Contribute'],
  })) {
    if (values.includes(p.get(key))) s[key] = p.get(key)
  }
  if (s.panel !== 'data') s.tab = ''
  if (s.phase) s.stage = 'Projects'
  if (s.stage === 'Projects')
    for (const key of Object.keys(filterTitles)) {
      if (key !== 'access' || s.access !== 'Project only') s[key] = ''
    }
  if (
    s.city &&
    s.region &&
    ![...byId.values()].some((d) => d.city === s.city && d.region === s.region)
  )
    s.region = ''
  if (s.node) s.type = 'ANFF'
  s.caps = new Set(s.stage === 'Projects' ? [] : p.getAll('cap').filter((k) => options.has(k)))
  if (byId.has(p.get('facility'))) s.facility = p.get('facility')
  return s
}
export function encode(s) {
  const p = new URLSearchParams()
  for (const k of [...filterKeys, ...Object.keys(defaults)])
    if (s[k] && s[k] !== defaults[k]) p.set(k, s[k])
  for (const k of s.caps) p.append('cap', k)
  if (p.toString() && s.stage === 'Fabs') p.set('stage', 'Fabs')
  return p.toString() ? '?' + p.toString() : ''
}
export function syncURL(s, replace = false) {
  const url = location.pathname + encode(s)
  if (location.pathname + location.search !== url)
    history[replace ? 'replaceState' : 'pushState'](null, '', url)
}

// Retain repeated capability filters. Never pass dialog state or unrelated query parameters on.
const selectionKeys = new Set([...filterKeys, 'q', 'stage', 'sort', 'match', 'map', 'view', 'cap'])
export function selectionQuery(search) {
  const params = new URLSearchParams(search)
  for (const key of [...params.keys()]) if (!selectionKeys.has(key)) params.delete(key)
  const query = params.toString()
  return query ? '?' + query : ''
}

export function legacyDestination(search) {
  const params = new URLSearchParams(search)
  if (params.get('facility')) return ''
  const panel = params.get('panel')
  const query = selectionQuery(params)
  if (panel === 'hubs' || panel === 'updates') return panel + '/' + query
  if (panel !== 'data') return ''
  const tab = params.get('tab')
  if (tab === 'Downloads') return 'downloads/' + query
  const hash = tab === 'History' || tab === 'Contribute' ? '#' + tab.toLowerCase() : ''
  return 'data/' + query + hash
}
