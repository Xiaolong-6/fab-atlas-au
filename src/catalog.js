// Parameters belong to the cited operation. No maxima are propagated across tools.
export const technical = [
  'instrument',
  'material',
  'materialRole',
  'wafer',
  'metrology',
  'feature',
  'wavelength',
  'room',
]
export const filterTitles = {
  access: 'External access',
  instrument: 'Instrument or process',
  material: 'Documented material',
  materialRole: 'Material role',
  wafer: 'Process wafer diameter',
  metrology: 'Measurement sample diameter',
  feature: 'Process feature / resolution',
  wavelength: 'Optical range includes',
  room: 'Cleanroom class (nominal)',
}
const unique = (items) =>
  [...new Set(items)].sort((a, b) => a.localeCompare(b, 'en', { numeric: true }))
// Only record-attributed capabilities are eligible by default. Scope is independent of evidence quality.
export const eligibleSpec = (t) => t.scope === 'attributed'
export const evidenceQualifier = (t) =>
  t.evidenceLevel === 'Conflicting'
    ? 'Sources differ'
    : t.evidenceLevel === 'Indexed'
      ? 'Indexed listing'
      : ''
export const scopeLabels = {
  attributed: 'Record-attributed',
  shared: 'Shared equipment',
  partner: 'Partner capability',
  'site-unconfirmed': 'Site attribution unconfirmed',
}
const diameterLabels = {
  process: 'process wafer diameter',
  metrology: 'measurement sample diameter',
  chamber: 'chamber capacity (not a wafer process)',
}
const materialLabels = {
  substrate: 'substrate',
  film: 'film/coating',
  mixed: 'multiple roles',
  device: 'device material',
  ingot: 'ingot',
  resist: 'resist',
  unspecified: 'role unspecified',
}
const legacyRooms = { 'Class 100': 'ISO 5', 'Class 1,000': 'ISO 6', 'Class 10,000': 'ISO 7' }
export const nominalRoom = (value) => legacyRooms[value] || value
const roleOf = (t, m) =>
  materialLabels[t.materialRoles?.[m] || t.materialRole] || 'role unspecified'
const atWavelength = (t, nm) =>
  t.fixedWavelengths?.includes(nm) || (t.range && t.range[0] <= nm && nm <= t.range[1])
// Keep saved queries restrictive even when a formerly listed option is no longer offered.
export function facets(records, includeLegacy = false) {
  const all = records.flatMap((d) => d.specs || [])
  const rows = all.filter(eligibleSpec)
  const listed = includeLegacy ? all : rows
  return {
    access: unique(records.flatMap((d) => d.accessModes || [])),
    instrument: unique(listed.map((t) => t.label)),
    material: unique(listed.flatMap((t) => t.material || [])),
    materialRole: unique(rows.flatMap((t) => (t.material || []).map((m) => roleOf(t, m)))),
    room: unique(rows.flatMap((t) => (t.cleanroom || []).map(nominalRoom))),
    wafer: unique(
      listed
        .filter((t) => t.diameter && (includeLegacy || t.diameterKind === 'process'))
        .map((t) => '≥ ' + t.diameter + ' mm')
    ),
    metrology: unique(
      rows.filter((t) => t.diameterKind === 'metrology').map((t) => '≥ ' + t.diameter + ' mm')
    ),
    feature: unique(rows.filter((t) => t.feature).map((t) => '≤ ' + t.feature + ' nm')),
    wavelength: [
      ...new Set([
        365,
        405,
        532,
        633,
        780,
        850,
        940,
        1064,
        1310,
        1550,
        1650,
        2000,
        3000,
        5000,
        ...rows.flatMap((t) => t.fixedWavelengths || []),
      ]),
    ]
      .filter((n) => includeLegacy || rows.some((t) => atWavelength(t, n)))
      .sort((a, b) => a - b)
      .map((n) => n + ' nm'),
  }
}
export function matchingSpecs(d, s) {
  if (!technical.some((key) => s[key])) return null
  const nm = parseInt(s.wavelength)
  return (d.specs || []).filter(
    (t) =>
      eligibleSpec(t) &&
      (!s.instrument || t.label === s.instrument) &&
      ((!s.material && !s.materialRole) ||
        t.material?.some(
          (m) =>
            (!s.material || m === s.material) &&
            (!s.materialRole || roleOf(t, m) === s.materialRole)
        )) &&
      (!s.room || t.cleanroom?.some((c) => nominalRoom(c) === nominalRoom(s.room))) &&
      (!s.wafer || (t.diameterKind === 'process' && t.diameter >= parseInt(s.wafer.slice(2)))) &&
      (!s.metrology ||
        (t.diameterKind === 'metrology' && t.diameter >= parseInt(s.metrology.slice(2)))) &&
      (!s.feature || t.feature <= parseInt(s.feature.slice(2))) &&
      (!s.wavelength || atWavelength(t, nm))
  )
}
export function metrics(t) {
  return [
    ...(t.material || []).map((m) => m + ' (' + roleOf(t, m) + ')'),
    ...(t.cleanroom || []),
    t.area && t.area + ' m²',
    t.feature &&
      t.feature +
        ' nm ' +
        (t.featureKind === 'process-resolution' ? 'process resolution' : 'reported feature'),
    t.diameter && t.diameter + ' mm ' + (diameterLabels[t.diameterKind] || 'unclassified diameter'),
    t.range && t.range.join('–') + ' nm',
    t.fixedWavelengths?.length && 'Fixed: ' + t.fixedWavelengths.join(', ') + ' nm',
  ].filter(Boolean)
}
export function specHTML(d, esc) {
  const note = d.reviewNote
    ? '<div class="spec"><b>' +
      (d.specs?.length ? 'Scope of evidence' : 'Specifications unconfirmed') +
      '</b><p>' +
      esc(d.reviewNote) +
      '</p></div>'
    : ''
  return (
    note +
    (d.specs || [])
      .map(
        (t) => `<div class="spec" id="${esc(t.id)}"><b>${esc(t.label)}</b>
 <div class="tags">${metrics(t)
   .map((m) => '<span>' + esc(m) + '</span>')
   .join('')}</div>
 <p>${esc(t.detail)}</p><small>Evidence review: ${esc(t.reviewed)} · ${evidenceQualifier(t) ? esc(evidenceQualifier(t)) + ' · ' : ''}${esc(scopeLabels[t.scope] || 'Scope unconfirmed')} · ${[t.url, ...(t.additionalUrls || [])].map((u, i) => '<a href="' + esc(u) + '" target="_blank" rel="noopener">Source ' + (i + 1) + ' ↗</a>').join(' · ')}</small></div>`
      )
      .join('')
  )
}
export function inventory(records) {
  const out = []
  for (const d of records) {
    const emit = (row) => out.push({ facilityId: d.id, facility: d.name, city: d.city, ...row })
    for (const field of ['optical', 'electrical', 'equipment']) {
      for (const text of d[field]) {
        const [instrument, ...rest] = text.split(':')
        emit({
          category: field,
          instrument,
          description: rest.join(':').trim(),
          evidence: 'Facility inventory',
          reviewed: d.reviewed,
          sources: d.sources,
        })
      }
    }
    for (const t of d.specs || [])
      emit({
        category: 'specification',
        instrument: t.label,
        description: t.detail,
        evidence:
          t.evidenceLevel === 'Indexed'
            ? 'Indexed source'
            : t.evidenceLevel === 'Conflicting'
              ? 'Conflicting sources'
              : 'Cited source',
        reviewed: t.reviewed,
        sources: [t.url, ...(t.additionalUrls || [])],
        specId: t.id,
        evidenceLevel: t.evidenceLevel,
        scope: t.scope,
        diameter: t.diameter,
        diameterKind: t.diameterKind,
        materialRole: t.materialRole,
        materialRoles: t.material?.map((m) => m + ' — ' + roleOf(t, m)),
        featureKind: t.featureKind,
        capabilityRefs: t.capabilityRefs?.map((r) => r.field + ': ' + r.label),
        parameters: metrics(t),
        fixedWavelengths: t.fixedWavelengths,
        range: t.range,
      })
  }
  return out
}
