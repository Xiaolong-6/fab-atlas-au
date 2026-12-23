import { $, esc, modal } from './ui.js'
import { places } from './locations.js'
import { isProject } from './data.js'
let facilities, actions
export function renderMap(matches, mode) {
  currentRows = matches
  if (street !== (mode === 'street')) selectView(mode === 'street')
  else updateMap(matches)
}
let street = false,
  currentRows = []
const cityPoints = {
  Perth: [74, 355, 21, 5, 'WA'],
  Adelaide: [364, 394, -19, 20, 'SA'],
  Toowoomba: [539, 292, -21, 10, 'QLD'],
  Brisbane: [575, 279, -19, -14, 'QLD'],
  Townsville: [498, 157, 20, -7, 'QLD'],
  Darwin: [262, 59, -19, -1, 'NT'],
  Sydney: [538, 381, 18, 4, 'NSW'],
  Newcastle: [552, 348, 18, 3, 'NSW'],
  Wollongong: [541, 413, 17, 5, 'NSW'],
  'Wagga Wagga': [465, 381, -13, -22, 'NSW'],
  Canberra: [508, 406, 10, 37, 'ACT'],
  Melbourne: [453, 437, 17, 26, 'VIC'],
  Geelong: [418, 450, -19, 8, 'VIC'],
  Hobart: [470, 490, 20, 6, 'TAS'],
}
function drawOverview(matches) {
  $('pins').innerHTML = Object.entries(cityPoints)
    .map(([name, [x, y, dx, dy]]) => {
      let group = matches.filter((r) => r.city === name),
        n = group.length
      return n
        ? `<g class="city ${group.every((r) => isProject(r)) ? 'future' : ''}" tabindex="0" role="button" aria-pressed="${name === $('city').value}" aria-label="${name}, ${n} record${n === 1 ? '' : 's'}" data-city="${name}" transform="translate(${x} ${y})"><circle r="14"/><text class=num y="5" text-anchor="middle">${n}</text><text x="${dx}" y="${dy}" text-anchor="${dx < 0 ? 'end' : 'start'}">${name}</text></g>`
        : ''
    })
    .join('')
  const count = new Set(matches.map((r) => r.city)).size
  $('mapCount').textContent =
    count +
    (count === 1 ? ' city' : ' cities') +
    ' · ' +
    matches.length +
    (matches.length === 1 ? ' record' : ' records')
  $('cityLegend').textContent = $('city').value
    ? 'Select again to clear city'
    : matches.length
      ? 'Choose a city to filter'
      : 'No matching facilities'
}
function selectView(next) {
  street = next
  $('mapPanel').classList.toggle('street', next)
  $('citiesMode').setAttribute('aria-pressed', !next)
  $('streetMode').setAttribute('aria-pressed', next)
  $('overview').toggleAttribute('hidden', next)
  $('streetWrap').hidden = !next
  if (next && atlas) atlas.invalidateSize({ animate: false })
  updateMap(currentRows)
}
function initOverview() {
  let zoom = 1,
    x = 320,
    y = 260,
    drag,
    moved = false
  const map = $('overview')
  function view() {
    let w = 320 / zoom,
      h = 260 / zoom
    x = Math.max(w, Math.min(640 - w, x))
    y = Math.max(h, Math.min(520 - h, y))
    map.setAttribute('viewBox', [x - w, y - h, w * 2, h * 2].join(' '))
    map.style.touchAction = zoom > 1 ? 'none' : 'pan-y'
    map.style.cursor = zoom > 1 ? 'grab' : ''
  }
  function resetCityView() {
    zoom = 1
    view()
  }
  // Non-passive only over map content. Leave browser zoom elsewhere alone.
  function wheel(e) {
    if (e.target.closest('.leaflet-popup,.leaflet-control')) return
    const expanded = $('mapPanel').classList.contains('expanded')
    if (!(e.ctrlKey || e.metaKey || expanded) || !e.deltaY) return
    if (street && !atlas) return
    e.preventDefault()
    const pixels = e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? 400 : 1)
    const step = Math.sign(-pixels) * Math.min(1, Math.max(0.25, Math.abs(pixels) / 120))
    if (street) {
      const target = Math.min(
        atlas.getMaxZoom(),
        Math.max(atlas.getMinZoom(), atlas.getZoom() + step)
      )
      atlas.setZoomAround(atlas.mouseEventToContainerPoint(e), target, { animate: false })
    } else {
      const point = new DOMPoint(e.clientX, e.clientY).matrixTransform(map.getScreenCTM().inverse())
      const next = Math.max(1, Math.min(4, zoom * 1.5 ** step))
      x += (point.x - x) * (1 - zoom / next)
      y += (point.y - y) * (1 - zoom / next)
      zoom = next
      view()
    }
  }
  map.addEventListener('wheel', wheel, { passive: false })
  $('atlas').addEventListener('wheel', wheel, { passive: false })
  $('wheelKey').textContent = /Mac/.test(navigator.platform) ? '⌘' : 'Ctrl'
  map.onpointerdown = (e) => {
    moved = false
    if (zoom > 1) drag = [e.clientX, e.clientY, x, y]
  }
  map.onpointermove = (e) => {
    if (!drag) return
    let dx = e.clientX - drag[0],
      dy = e.clientY - drag[1]
    if (Math.abs(dx) + Math.abs(dy) > 4) {
      moved = true
      map.setPointerCapture(e.pointerId)
      x = drag[2] - dx / map.getScreenCTM().a
      y = drag[3] - dy / map.getScreenCTM().a
      view()
    }
  }
  map.onpointerup = map.onpointercancel = () => (drag = null)
  function pick(e) {
    const v = e.target.closest('[data-city]')?.dataset.city
    if (v) actions.city($('city').value === v ? '' : v)
  }
  map.onclick = (e) => {
    if (!moved) pick(e)
  }
  map.onkeydown = (e) => {
    if (['Enter', ' '].includes(e.key)) {
      e.preventDefault()
      pick(e)
    }
  }
  $('citiesMode').onclick = () => actions.mode('cities')
  $('streetMode').onclick = () => actions.mode('street')
  $('zoomIn').onclick = () => {
    if (street) return atlas?.zoomIn()
    zoom = Math.min(4, zoom * 1.5)
    view()
  }
  $('zoomOut').onclick = () => {
    if (street) return atlas?.zoomOut()
    zoom = Math.max(1, zoom / 1.5)
    view()
  }
  $('fit').onclick = () => (street ? fit() : resetCityView())
  resetCityView()
}
// Coordinates are matched by permanent ID. Never infer a precise site from a city.
let atlas,
  markers,
  mapped = [],
  mapKey = '',
  tileOk = false
export const placeOf = (d) => places[d.id]
const pinRoles = {
  historical: 'Historical location',
  reference: 'Reference location only',
}
export function pinLabel(p) {
  const role = pinRoles[p.pinRole]
  return role ? role + ' · ' + p.level : p.level
}
function googleLink(d) {
  const p = placeOf(d)
  if (!p) return ''
  const query = p.query || p.coords.join(',')
  return (
    '<a class="googleLink" target="_blank" rel="noopener" href="https://www.google.com/maps/search/?api=1&query=' +
    encodeURIComponent(query) +
    '">Google Maps ↗</a>'
  )
}
export function locationActions(d) {
  const p = placeOf(d)
  if (!p) return '<p class=small>No confirmed map location.</p>'
  return (
    '<div class="geoActions"><span>' +
    esc(pinLabel(p)) +
    '</span><a target="_blank" rel="noopener" href="' +
    esc(p.source) +
    '">Pin source ↗</a>' +
    (atlas ? '<button class=link data-locate="' + d.id + '">Show on map</button>' : '') +
    googleLink(d) +
    '</div>'
  )
}
export function initAtlas(records, callbacks) {
  facilities = Object.fromEntries(records.map((d) => [d.id, d]))
  actions = callbacks
  initOverview()
  if (!window.L) {
    $('atlas').textContent =
      'Interactive map unavailable. Open Google Maps from a facility’s details.'
    return
  }
  atlas = L.map('atlas', {
    minZoom: 2.5,
    maxZoom: 19,
    zoomSnap: 0.25,
    scrollWheelZoom: false,
    zoomControl: false,
    worldCopyJump: true,
  })
  const tiles = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution:
      '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors',
  })
  tiles.on('tileload', () => {
    tileOk = true
    $('tileNote').hidden = true
  })
  tiles.on('tileerror', () => {
    if (!tileOk) $('tileNote').hidden = false
  })
  tiles.addTo(atlas)
  markers = L.layerGroup().addTo(atlas)
  atlas.on('zoomend', () => {
    $('atlas').dataset.zoom = atlas.getZoom()
    if (atlas.hasLayer(markers) && markers.getLayers().length) paintPins()
  })
  $('expand').onclick = () => {
    const active = $('mapPanel').classList.toggle('expanded')
    $('expand').textContent = active ? 'Close map' : 'Expand'
    $('expand').setAttribute('aria-expanded', active)
    document.body.classList.toggle('mapOpen', active)
    atlas.invalidateSize({ pan: true, animate: false })
    fit()
  }
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !modal.open && $('mapPanel').classList.contains('expanded'))
      $('expand').click()
  })
  new ResizeObserver(() => atlas.invalidateSize({ animate: false })).observe($('atlas'))
}
function fit() {
  if (!street || !atlas) return
  atlas.closePopup()
  if (!mapped.length) {
    markers.clearLayers()
    atlas.setView([-26, 134], 3, { animate: false })
    return
  }
  atlas.fitBounds(
    mapped.map((i) => placeOf(facilities[i]).coords),
    {
      padding: [36, 40],
      maxZoom: Math.max(...mapped.map((i) => placeOf(facilities[i]).zoom)),
      animate: false,
    }
  )
  paintPins()
}
function updateMap(matches) {
  currentRows = matches
  if (!street) {
    mapKey = ''
    drawOverview(matches)
    return
  }
  if (!atlas) return
  const ids = matches
    .map((r) => r.id)
    .filter((i) => placeOf(facilities[i]))
    .sort()
  const key = ids.join(',') + '|' + matches.length
  if (key === mapKey) return
  mapKey = key
  mapped = ids
  $('mapCount').textContent = ids.length + ' of ' + matches.length + ' mapped'
  $('emptyMap').hidden = ids.length > 0
  $('emptyMap').textContent = matches.length
    ? 'No confirmed locations in these results.'
    : 'No matching facilities.'
  fit()
}
function pinGroups() {
  const groups = []
  for (const i of mapped) {
    const xy = atlas.latLngToLayerPoint(placeOf(facilities[i]).coords)
    const group = groups.find((g) => g.xy.distanceTo(xy) < 42)
    if (group) group.ids.push(i)
    else groups.push({ xy, ids: [i] })
  }
  return groups
}
function paintPins() {
  if (!markers) return
  markers.clearLayers()
  for (const { ids } of pinGroups()) {
    const d = facilities[ids[0]],
      p = placeOf(d),
      n = ids.length
    const cities = [...new Set(ids.map((i) => facilities[i].city))]
    const title =
      n === 1 ? pinLabel(p) + ' · ' + d.name : cities.join(', ') + ' · ' + n + ' records'
    const cls = n > 1 ? 'cluster' : pinRoles[p.pinRole] ? p.pinRole : p.kind
    const symbol =
      n > 1 ? n : '<span>' + ({ historical: 'H', reference: 'R' }[cls] || '') + '</span>'
    const icon = L.divIcon({ className: 'geoPin ' + cls, html: String(symbol), iconSize: [32, 32] })
    const marker = L.marker(p.coords, { icon, title, keyboard: true }).addTo(markers)
    marker.getElement()?.setAttribute('aria-label', title)
    marker.getElement().dataset.ids = ids.join(' ')
    marker.on('click', () => {
      if (
        n > 1 &&
        atlas.getZoom() < 16 &&
        ids.some((i) => placeOf(facilities[i]).coords.join() !== p.coords.join())
      ) {
        atlas.fitBounds(
          ids.map((i) => placeOf(facilities[i]).coords),
          { padding: [48, 48], maxZoom: 16, animate: false }
        )
      } else openGroup(ids)
    })
  }
}
function openGroup(ids) {
  const box = document.createElement('div')
  const city = facilities[ids[0]].city
  box.className = 'pinList'
  box.innerHTML =
    '<strong>' +
    esc(city) +
    '</strong>' +
    ids
      .map((i) => {
        const d = facilities[i],
          p = placeOf(d)
        return (
          '<div><small class="pinRole">' +
          esc(pinLabel(p)) +
          (isProject(d) ? ' · Project' : '') +
          '</small><button data-show="' +
          esc(i) +
          '">' +
          esc(d.name) +
          '</button>' +
          googleLink(d) +
          '</div>'
        )
      })
      .join('') +
    '<button class=filterCity>Filter by ' +
    esc(city) +
    '</button>'
  box.onclick = (e) => {
    const id = e.target.dataset.show
    if (id !== undefined) actions.details(id)
    if (e.target.matches('.filterCity')) {
      atlas.closePopup()
      actions.city(city)
    }
  }
  L.popup({
    maxWidth: Math.min(270, atlas.getSize().x - 84),
    minWidth: 170,
    maxHeight: Math.max(145, atlas.getSize().y - 125),
    autoPanPadding: [22, 30],
  })
    .setLatLng(placeOf(facilities[ids[0]]).coords)
    .setContent(box)
    .openOn(atlas)
}
export function locate(i) {
  if (!atlas) return
  if (modal.open) modal.close()
  if (!mapped.includes(i)) return
  const p = placeOf(facilities[i])
  atlas.setView(p.coords, p.zoom, { animate: false })
  paintPins()
  openGroup([i])
  if (!$('mapPanel').classList.contains('expanded'))
    $('mapPanel').scrollIntoView({ block: 'center' })
}

export function highlightMap(d) {
  for (const el of document.querySelectorAll('#pins .city,.geoPin'))
    el.classList.toggle(
      'linked',
      !!d && (el.dataset.city === d.city || !!el.dataset.ids?.split(' ').includes(d.id))
    )
}
export function resizeMap() {
  if (!atlas || !street || !$('atlas').clientWidth) return
  atlas.invalidateSize({ animate: false })
  fit()
}
