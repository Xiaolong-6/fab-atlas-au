import { buildIndex } from './search.js'
import { facets, technical } from './catalog.js'
import { isProject, loc } from './data.js'
import { readURL } from './state.js'

const unique = (a) => [...new Set(a)].sort()
// Preserve old shared capability URLs even if their last evidence has been
// moved to a historical note. A retired filter must not expand to all results.
export const retired = new Map([
  ['fabrication.diamond-synthesis', 'Diamond synthesis'],
  ['fabrication.embossing', 'Embossing'],
  ['optical.spectrometer', 'Spectrometer'],
  ['equipment.uv-lamp', 'UV lamp'],
  ['equipment.laminator', 'Laminator'],
  ['equipment.embosser', 'Embosser'],
])

// Share the same valid filters and historical aliases across the explorer, charts and exports.
export function directoryIndex(facilities) {
  const byId = new Map(facilities.map((d) => [d.id, d]))
  const { options, indexed } = buildIndex(facilities)
  const allowed = {
    ...facets(facilities, true),
    city: unique(facilities.map((d) => d.city)),
    region: unique(facilities.map((d) => d.region)),
    category: unique(facilities.map((d) => d.category)),
    type: unique(facilities.flatMap((d) => d.type.split(' · '))),
    node: unique(facilities.flatMap((d) => (d.hubs || []).map((h) => h.node))),
    phase: unique(facilities.filter(isProject).map((d) => d.stage)),
  }
  const read = (query = location.search) =>
    readURL(query, allowed, byId, new Map([...retired, ...options]))
  return { byId, options, indexed, allowed, read }
}
export function applyFilter(s, key, value) {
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
}
