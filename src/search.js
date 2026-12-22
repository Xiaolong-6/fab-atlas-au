// Treat compound processes as one term, never as words from different fields.
import { matchingSpecs } from './catalog.js'
const aliases = [
  [/\bmicro\s*x\b/g, 'microx'],
  [/\b(?:e|electron) beam lithography\b|电子束(?:光刻|曝光)/g, 'ebl'],
  [/\b(?:e|electron) beam evaporation\b|电子束蒸发/g, 'ebeam evaporation'],
  [/\b(?:e|electron) beam\b/g, 'ebeam'],
  [/\batomic layer deposition\b|原子层沉积/g, 'ald'],
  [/\binductively coupled plasma reactive ion etching\b|\bicp rie\b/g, 'icprie'],
  [/\bdeep reactive ion etching\b|深反应离子刻蚀/g, 'drie'],
  [/\breactive ion etching\b|反应离子刻蚀/g, 'rie'],
  [/\bplasma enhanced (?:chemical vapou?r deposition|cvd)\b/g, 'pecvd'],
  [/\bchemical vapou?r deposition\b/g, 'cvd'],
  [/\b(?:optical|photo) lithography\b|光刻/g, 'photolithography'],
  [/\bfocused ion beam\b|聚焦离子束/g, 'fib'],
  [/\bscanning electron microscop(?:e|y)\b|扫描电镜/g, 'sem'],
  [/\bmolecular beam epitaxy\b|分子束外延/g, 'mbe'],
  [/溅射/g, 'sputtering'],
]
const clean = (s) =>
  s
    .toLowerCase()
    .normalize('NFKC')
    .replace(/[-‐‑–—_/(),:]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
export const normalise = (value) =>
  aliases.reduce((s, [pattern, key]) => s.replace(pattern, key), clean(value))
const exact = new Set('ebl ald rie icprie drie pecvd cvd fib sem mbe microx'.split(' '))
export function tokens(value) {
  return normalise(value).split(' ').filter(Boolean)
}
export function searchable(d) {
  const values = [
    d.city,
    d.name,
    d.host,
    d.type,
    d.access,
    d.overview,
    d.category,
    d.stage,
    d.highlight,
    ...(d.specs || []).flatMap((t) => [
      t.label,
      t.detail,
      ...(t.fixedWavelengths || []).map((n) => n + ' nm'),
      ...(t.material || []),
    ]),
    ...d.fabrication,
    ...d.optical,
    ...d.electrical,
    ...d.equipment,
    ...(d.planned || []),
    ...(d.milestones || []),
    ...(d.updates || []),
    ...(d.hubs || []).flatMap((h) => [h.node, h.host]),
  ]
  return values
    .filter(Boolean)
    .map((v) => normalise(v) + ' ' + clean(v).replace(/\bicp rie\b/g, 'icprie'))
    .join(' ')
}
export function contains(s, w) {
  return exact.has(w) ? (' ' + s + ' ').includes(' ' + w + ' ') : s.includes(w)
}
export const groups = {
  fabrication: 'Fabrication',
  optical: 'Optical characterisation',
  electrical: 'Electrical characterisation',
  equipment: 'Other equipment',
}
export const capabilityKey = (field, label) =>
  field +
  '.' +
  normalise(label)
    .replace(/\b(\w+) \1\b/g, '$1')
    .replaceAll(' ', '-')
export function buildIndex(records) {
  const options = new Map()
  const indexed = records.map((d) => {
    const keys = new Set()
    for (const field in groups)
      for (const entry of d[field]) {
        const label = entry.split(':')[0].trim()
        const key = capabilityKey(field, label)
        if (!options.has(key)) options.set(key, { field, key, label, count: 0 })
        if (!keys.has(key)) options.get(key).count++
        keys.add(key)
      }
    return { d, keys, text: searchable(d) }
  })
  return { options, indexed }
}
export function inScope(d, stage) {
  if (stage === 'Fabs') return !!d.census?.countsTowardDocumentedFab
  if (stage === 'Other') return d.stage === 'Existing' && !d.census?.countsTowardDocumentedFab
  if (stage === 'Projects') return d.stage !== 'Existing'
  if (stage === 'Existing') return d.stage === 'Existing'
  return true
}
export function results(index, s) {
  const words = tokens(s.q)
  const selected = [...s.caps]
  const matches = []
  const fabMatches = new Map()
  for (const { d, text, keys } of index) {
    if (
      (s.region && d.region !== s.region) ||
      (s.city && d.city !== s.city) ||
      (s.type && !d.type.split(' · ').includes(s.type)) ||
      (s.category && d.category !== s.category) ||
      (s.node && !d.hubs?.some((h) => h.node === s.node)) ||
      !(s.stage === 'Fabs'
        ? d.stage === 'Existing' && d.census?.countGroup
        : inScope(d, s.stage)) ||
      (s.phase && d.stage !== s.phase) ||
      !words.every((w) => contains(text, w))
    )
      continue
    if (s.access && !d.accessModes?.includes(s.access)) continue
    const specs = matchingSpecs(d, s)
    if (specs && !specs.length) continue
    // When technical parameters are selected, fabrication capabilities must be cited on
    // the same operation, not merely present elsewhere on the facility inventory.
    const specKeys = (t) =>
      new Set((t.capabilityRefs || []).map((r) => capabilityKey(r.field, r.label)))
    const hits = selected.filter(
      (k) =>
        keys.has(k) &&
        (!specs || !k.startsWith('fabrication.') || specs.some((t) => specKeys(t).has(k)))
    )
    if (selected.length && (s.match === 'any' ? !hits.length : hits.length !== selected.length))
      continue
    const linked = hits.filter((k) => k.startsWith('fabrication.'))
    const row = {
      d,
      hits,
      specs:
        specs && linked.length
          ? specs.filter((t) => linked.some((k) => specKeys(t).has(k)))
          : specs,
    }
    if (s.stage !== 'Fabs') {
      matches.push(row)
      continue
    }
    const group = d.census.countGroup
    const prior = fabMatches.get(group)
    // Choose a matching member, not unrelated attributes from the representative.
    // Keep a single result per physical group; representative wins equal matches.
    if (
      !prior ||
      hits.length > prior.hits.length ||
      (hits.length === prior.hits.length && d.census.countsTowardDocumentedFab)
    )
      fabMatches.set(group, row)
  }
  if (s.stage === 'Fabs') {
    const reps = new Map(
      index
        .filter((x) => x.d.census?.countsTowardDocumentedFab)
        .map((x) => [x.d.census.countGroup, x.d])
    )
    for (const [group, row] of fabMatches)
      matches.push({ ...row, groupRepresentative: reps.get(group) })
  }
  return matches.sort((a, b) =>
    s.sort ? a.d[s.sort].localeCompare(b.d[s.sort]) : b.hits.length - a.hits.length
  )
}
