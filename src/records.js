import { $, esc, show } from './ui.js'
import { facilities, marks, hubKeys, summary, isProject } from './data.js'
import { locationActions, placeOf } from './map.js'
import { correction } from './exports.js'
import { specHTML, metrics, evidenceQualifier } from './catalog.js'
import { tokens, contains, normalise } from './search.js'
const icon = (d, n = 18) =>
    '<svg width="' +
    n +
    '" height="' +
    n +
    '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="' +
    d +
    '"/></svg>',
  pin = icon('M12 22S4 14 4 9a8 8 0 1116 0c0 5-8 13-8 13M15 9a3 3 0 11-6 0 3 3 0 016 0', 16),
  building = icon(
    'M2 21H22M5 21V4H16V21M16 10H20V21M8 8H9M12 8H13M8 12H9M12 12H13M9 21V16H12V21',
    25
  )
function brandMark(d) {
  if (d.brand === 'CSIRO')
    return '<img alt="CSIRO" width="36" height="36" src="assets/csiro-profile.jpg">'
  // QSi uses an unverified hosting icon.
  const mark = d.brand === 'QSi' ? null : marks[d.brand]
  if (!mark) return d.brand || building
  const n = mark.width < 30 ? 26 : 36
  return (
    '<img alt="" width="' + n + '" height="' + n + '" src="data:image/png;base64,' + mark.png + '">'
  )
}
function addressHTML(d) {
  const a = d.address
  if (!a?.url) return 'Exact site address unconfirmed.' + locationActions(d)
  return (
    esc(a.address) +
    '<div class="addressMeta"><span class="pill">' +
    esc(a.level) +
    '</span><a target="_blank" rel="noopener" href="' +
    esc(a.url) +
    '">Address source ↗</a>' +
    (a.support
      ? '<a target="_blank" rel="noopener" href="' + esc(a.support) + '">Context ↗</a>'
      : '') +
    '</div>' +
    locationActions(d)
  )
}
const note =
  '<p class=small>Unknown means the official sources reviewed did not confirm this information. Check availability with the facility.</p>'
const unknown = '<span class="unknown">Unknown</span>'
export function initReference() {
  $('about').onclick = () =>
    show(
      'About the data',
      '<p>Fabs searches group members and shows one matching record per documented physical fabrication group. Other includes overlapping records, supporting services and unresolved sites. Projects cover planned work and upgrades. Availability and independent room counts are unconfirmed.</p><p><a href="census/">Counting decisions and evidence →</a><br><a href="discovery/">Fab discovery →</a><br><a href="monitor/">Facility monitoring →</a></p><p>Map markers show location precision. Historical (H) and reference (R) markers identify earlier locations or associated facilities. Confirm the current laboratory and visitor access with the operator. Map data © OpenStreetMap contributors (ODbL).</p>' +
        note
    )
}
export function showHubs() {
  const groups = new Map()
  for (const [i, d] of facilities.entries())
    for (const h of d.hubs || []) {
      if (!groups.has(h.node)) groups.set(h.node, new Map())
      const bucket = groups.get(h.node)
      if (!bucket.has(h.host)) bucket.set(h.host, [])
      bucket.get(h.host).push(i)
    }
  const blocks = [...groups]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(
      ([node, hosts]) =>
        '<section class="nodeGroup" style="display:block"><div class=row><h3>' +
        esc(node) +
        ' · ' +
        hosts.size +
        '</h3><a target="_blank" rel="noopener" href="https://anff.org.au/locations/' +
        encodeURIComponent(node.toLowerCase()) +
        '-node/">Node source</a></div>' +
        [...hosts]
          .map(
            ([host, ids]) =>
              '<div class=hubCard><b>' +
              esc(host) +
              '</b>' +
              ids
                .map(
                  (i) =>
                    '<button data-record="' +
                    esc(facilities[i].id) +
                    '">' +
                    esc(facilities[i].name) +
                    '</button>'
                )
                .join('') +
              '<small>' +
              esc([...new Set(ids.map((i) => facilities[i].city))].join(', ')) +
              '</small></div>'
          )
          .join('') +
        '</section>'
    )
    .join('')
  show(
    'ANFF · ' + new Set(facilities.flatMap(hubKeys)).size + ' institutional hubs',
    '<p>Reviewed 18 December 2026 across ' +
      groups.size +
      ' nodes. Choose a facility to open its record and evidence. Each row represents one institution within a node.</p><div class=hubgrid>' +
      blocks +
      '</div>' +
      '<h3>How the count works</h3><p>UQ has several sites and services within one Queensland hub. Sydney Nano Foundry covers NSW and OptoFab fibre work in one record. ANU provides separate ACT and OptoFab services. MCN is counted once with Monash. Victoria University is a joint venture member without a separate location in the Victorian directory.</p>' +
      '<a target="_blank" href="https://anff.org.au/wp-content/uploads/2026/10/ANFF-2026-Casebook.pdf#page=4" rel="noopener">ANFF 2026 Casebook · national network</a>' +
      '<a href="https://anff.org.au/wp-content/uploads/2025/05/access_and_pricing_policy.pdf" target="_blank" rel="noopener">ANFF access and pricing policy</a>' +
      '<a href="https://www.ansto.gov.au/media/9687/download#page=14" target="_blank" rel="noopener">National semiconductor roadmap · infrastructure map</a>',
    true
  )
}
export function card({ d, hits, specs, groupRepresentative }, s, options) {
  const project = isProject(d)
  const words = tokens(s.q)
  const tags = project
    ? [...d.planned]
    : [...d.fabrication, ...d.optical, ...d.electrical, ...d.equipment]
  const rank = (t) => (words.some((w) => contains(normalise(t), w)) ? 1 : 0)
  tags.sort((a, b) => rank(b) - rank(a))
  const visible = tags.slice(0, 3)
  const labels = s.caps.size
    ? [...s.caps]
        .map(
          (k) =>
            '<span class="' +
            (hits.includes(k) ? 'hit' : 'miss') +
            '">' +
            esc(options.get(k).label) +
            (hits.includes(k) ? ' ✓' : ' · Unknown') +
            '</span>'
        )
        .join('')
    : visible
        .map(
          (t) => '<span class="' + (rank(t) ? 'hit' : '') + '">' + esc(t.split(':')[0]) + '</span>'
        )
        .join('') + (tags.length > 3 ? '<span>+' + (tags.length - 3) + '</span>' : '')
  return `<article class="box" data-id="${d.id}">
    <div class="top"><div class="tile">${brandMark(d)}</div><div><button class="name">${esc(d.name)}</button><p class="small">${esc(d.host)}</p></div></div>
    <div class="meta">${pin}${d.city}, ${d.region} ${d.type
      .split(' · ')
      .map((t) => '<span class="pill ' + t + '">' + t + '</span>')
      .join('')}
    ${project ? '<span class="pill project">' + d.stage + '</span>' : ''}</div>
    <div class="focusName">${esc(groupRepresentative?.census?.classification || d.census?.classification || d.category)}</div>
    ${groupRepresentative && groupRepresentative.id !== d.id ? '<p class="small">Matched group member · Represented by ' + esc(groupRepresentative.name) + ' (' + esc(groupRepresentative.type) + ')</p>' : ''}
    ${d.census?.operationStatus ? '<p class="small">Operations · ' + esc(d.census.operationStatus) + '</p>' : ''}
    ${s.caps.size ? '<p class="matchCount">' + hits.length + ' of ' + s.caps.size + ' documented</p>' : ''}
    ${project ? '<p class="small">Planned capabilities</p>' : ''}
    ${specs ? '<div class="specHits">' + specs.map((t) => '<b>' + esc(t.label) + '</b><br>' + esc([metrics(t).join(' · ') || t.detail, evidenceQualifier(t)].filter(Boolean).join(' · '))).join('<br>') + '</div>' : ''}
    <div class="tags">${labels}</div>
    ${project ? '<p class="milestone">' + esc(d.highlight) + '</p>' : ''}
    <div class="accessLine">${esc(d.accessModes.join(' · '))}${d.specs?.length ? ' · ' + d.specs.length + ' cited specs' : ''}</div>
    <div class="row bottom">${placeOf(d) && window.L ? '<button class="link locate">Map</button>' : ''}<button class="link">View details →</button></div>
  </article>`
}
export function fields(d) {
  const stageFields = isProject(d)
    ? {
        'Milestone review': d.milestoneReviewDue
          ? 'Review due ' +
            esc(d.milestoneReviewDue) +
            '. Project status remains unchanged until review.'
          : '—',
        'Planned scope': d.planned?.map(esc).join('<br>'),
        Milestones: d.milestones?.map(esc).join('<br>'),
      }
    : {
        Fabrication: d.fabrication.map(esc).join('<br>'),
        'Optical characterisation': d.optical.map(esc).join('<br>'),
        'Electrical characterisation': d.electrical.map(esc).join('<br>'),
        'Other equipment': d.equipment.map(esc).join('<br>'),
      }
  return {
    'Census classification':
      esc(d.census?.classification || 'Unknown') +
      (d.census?.countGroup
        ? '<br><a href="fabs/' + esc(d.census.countGroup) + '/">Physical Fab group →</a>'
        : ''),
    Stage: esc(d.stage),
    ...(d.census?.operationStatus || d.census?.operationNote
      ? {
          'Operations review': [d.census.operationStatus, d.census.operationNote]
            .filter(Boolean)
            .map(esc)
            .join('<br>'),
        }
      : {}),
    Specialisation: d.category,
    'ANFF node / hub': hubKeys(d).join('<br>') || '—',
    Location: d.host + ' · ' + d.city,
    Address: addressHTML(d),
    'Facility type': d.type,
    Overview: esc(d.overview),
    'Recent updates': d.updates?.map(esc).join('<br>') || '—',
    ...stageFields,
    'External access': esc(d.accessModes.join(' · ')) + '<br>' + esc(d.access || 'Unknown'),
    'Technical specifications': specHTML(d, esc),
    'Source checks': summary(d),
    'Evidence sources': d.sources
      .map(
        (url) =>
          '<a target="_blank" rel="noopener" href="' +
          esc(url) +
          '">' +
          esc(
            new URL(url).hostname.replace(/^www\./, '') +
              ' · ' +
              url
                .split('/')
                .filter(Boolean)
                .pop()
                .replace(/\.html$/, '')
                .replaceAll('-', ' ')
          ) +
          '</a>'
      )
      .join(''),
  }
}
export function details(d) {
  show(
    d.name,
    '<div class="actions"><a href="facilities/' +
      d.id +
      '/">Full page ↗</a><a target="_blank" rel="noopener" href="' +
      esc(correction(d)) +
      '">Report error ↗</a></div>' +
      Object.entries(fields(d))
        .map(([k, v]) => '<h3>' + k + '</h3>' + (v || unknown))
        .join('') +
      note
  )
}
