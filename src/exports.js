import { inventory } from './catalog.js'
import { places } from './locations.js'

// Keep cells quoted and guard against spreadsheet interpretation of text as formulas.
function cell(value) {
  const s = Array.isArray(value) ? value.join(' | ') : String(value ?? '')
  return (
    '"' +
    (typeof value !== 'number' && /^\s*[=+@-]/.test(s) ? "'" : '') +
    s.replaceAll('"', '""') +
    '"'
  )
}
export function csv(rows) {
  const columns = [...new Set(rows.flatMap((r) => Object.keys(r)))]
  return (
    '\uFEFF' +
    [columns, ...rows.map((r) => columns.map((k) => r[k]))]
      .map((row) => row.map(cell).join(','))
      .join('\r\n') +
    '\r\n'
  )
}
export function pinFields(id) {
  const pin = places[id]
  return {
    latitude: pin?.coords[0],
    longitude: pin?.coords[1],
    pinKind: pin?.kind,
    pinRole: pin?.pinRole,
    pinPrecision: pin?.level,
    pinSource: pin?.source,
  }
}
function membership(d) {
  return {
    matchedId: d.id,
    countGroup: d.census?.countGroup,
    representativeId: d.census?.representativeId,
    countsTowardDocumentedFab: d.census?.countsTowardDocumentedFab,
    classification: d.census?.classification,
    operationStatus: d.census?.operationStatus,
    operationNote: d.census?.operationNote,
  }
}
export function facilityRows(records) {
  return records.map((d) => {
    return {
      id: d.id,
      ...membership(d),
      name: d.name,
      city: d.city,
      host: d.host,
      type: d.type,
      category: d.category,
      stage: d.stage,
      ANFF: (d.hubs || []).map((h) => h.node + ' / ' + h.host),
      overview: d.overview,
      updates: d.updates,
      planned: d.planned,
      milestones: d.milestones,
      milestoneReviewDue: d.milestoneReviewDue,
      fabrication: d.fabrication,
      optical: d.optical,
      electrical: d.electrical,
      equipment: d.equipment,
      reviewNote: d.reviewNote,
      accessModes: d.accessModes,
      access: d.access,
      reviewed: d.reviewed,
      sources: d.sources,
      address: d.address?.address,
      addressLevel: d.address?.level,
      addressSource: d.address?.url,
      ...pinFields(d.id),
      specifications: d.specs?.map(
        (t) =>
          t.label + ' — ' + t.detail + ' (' + [t.url, ...(t.additionalUrls || [])].join(' | ') + ')'
      ),
    }
  })
}
export function selectionRows(records, kind, format) {
  if (kind === 'equipment') {
    const byId = new Map(records.map((d) => [d.id, membership(d)]))
    return inventory(records).map((t) => ({ ...t, ...byId.get(t.facilityId) }))
  }
  if (format === 'csv') return facilityRows(records)
  return records.map((d) => ({ ...d, ...pinFields(d.id) }))
}
export function exportRows(records, kind, format) {
  const rows = selectionRows(records, kind, format)
  const link = document.createElement('a')
  link.href = URL.createObjectURL(
    new Blob([format === 'csv' ? csv(rows) : JSON.stringify(rows, null, 2)], {
      type: format === 'csv' ? 'text/csv;charset=utf-8' : 'application/json',
    })
  )
  link.download = 'fab-atlas-' + kind + '-' + rows.length + '.' + format
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}
export function correction(d) {
  const query = new URLSearchParams({
    title: d ? 'Update · ' + d.name : 'Suggest an Australian facility',
    body:
      (d
        ? 'Facility ID: ' +
          d.id +
          '\nhttps://xiaolong-6.github.io/fab-atlas-au/facilities/' +
          d.id +
          '/'
        : 'Facility and host:\nCity and state:') +
      '\n\nProposed change or addition:\n\nOfficial source URL:\n\nRelevant equipment, location or access details:\n\nDate checked:\n\nPlease use public information only.',
  })
  return 'https://github.com/Xiaolong-6/fab-atlas-au/issues/new?' + query
}
