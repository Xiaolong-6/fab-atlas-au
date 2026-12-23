import { setPlaces } from './locations.js'
export const facilities = []
export let censusInfo = null
export let loc = {}
export const hubKeys = (d) => (d.hubs || []).map((h) => h.node + ' / ' + h.host)
export const isProject = (d) => d.stage !== 'Existing'
let auditBrief = null
export let marks = {}
export async function loadJSON(file) {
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
export async function loadDirectory() {
  const [records, census, geo] = await Promise.all([
    loadJSON('facilities.json'),
    loadJSON('census.json'),
    loadJSON('geography.json'),
  ])
  const decisions = validateDirectory(records, census, geo)
  censusInfo = census
  loc = geo.cities
  setPlaces(geo.places)
  facilities.splice(
    0,
    facilities.length,
    ...records.map((d) => ({ ...d, region: loc[d.city], census: decisions.get(d.id) }))
  )
  return facilities
}
export async function loadRecords(onReady) {
  const [, brief] = await Promise.all([
    loadDirectory(),
    loadJSON('audit-summary.json').catch(() => null),
  ])
  auditBrief = brief
  onReady()
  // Logos are decorative; neither dataset loading nor first render blocks on them.
  marks = await loadJSON('marks.json').catch(() => ({}))
}
export const dateLabel = (s) =>
  s
    ? new Date(s).toLocaleDateString('en-AU', {
        day: 'numeric',
        month: 'short',
        year: 'numeric',
        timeZone: 'UTC',
      })
    : 'Pending'
export function summary(facility) {
  const run = auditBrief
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
