import { test } from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { cpSync, mkdtempSync, readFileSync, readdirSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { census } from '../census/build.mjs'
import { buildIndex, results } from '../src/search.js'
import { accessBreakdown, breakdownTarget, selectionSummary } from '../src/insights.js'
import { csv, selectionRows } from '../src/exports.js'
import { fields } from '../src/records.js'
import { pinLabel } from '../src/map.js'
import { setPlaces } from '../src/locations.js'
import { esc } from '../src/text.js'
import { evidenceQualifier, scopeLabels } from '../src/catalog.js'

const json = (path) => JSON.parse(readFileSync(path))
const records = json('data/facilities.json')
const geo = json('data/geography.json')
setPlaces(geo.places)
const registry = census(records)
const decisions = new Map(registry.records.map((d) => [d.facilityId, d]))
const directory = records.map((d) => ({ ...d, census: decisions.get(d.id) }))
const { indexed, options } = buildIndex(directory)
const state = { q: '', caps: [], stage: 'Fabs' }
const run = (patch) => results(indexed, { ...state, ...patch })

test('every capability and commercial group search uses the same unit in list and overview', () => {
  for (const key of options.keys()) {
    const matches = run({ caps: [key] })
    const summary = selectionSummary(matches, 'Fabs')
    assert.equal(summary.groups, matches.length, key)
    assert.equal(summary.other, 0, key)
  }
  const matches = run({ type: 'Commercial' })
  const summary = selectionSummary(matches, 'Fabs')
  assert.equal(summary.groups, matches.length)
  assert.equal(
    new Map(summary.representativeTypes).get('Commercial'),
    registry.summary.byOperatorType.Commercial
  )
  assert(summary.viaMember >= 2)
  assert.equal(selectionSummary(run({ q: 'Modular' }), 'Fabs').groups, 1)
  for (const stage of ['All', 'Other', 'Projects']) {
    const rows = run({ stage })
    const counts = selectionSummary(rows, stage)
    assert.equal(counts.groups, stage === 'All' ? registry.groups.length : 0)
    assert.equal(counts.groups + counts.projects + counts.other, rows.length)
  }
})

test('chart navigation preserves narrower stages and counts access across matching members', () => {
  for (const stage of ['Fabs', 'Other', 'Existing', 'All']) {
    const next = breakdownTarget({ stage }, 'stage', 'Existing')
    assert.deepEqual(next, ['stage', stage === 'All' ? 'Existing' : stage])
  }
  for (const patch of [{}, { type: 'Commercial' }, { q: 'Modular' }, { access: 'Contract work' }]) {
    const current = { ...state, ...patch }
    const matches = run(patch)
    const modes = accessBreakdown(
      matches.map((m) => m.d),
      current,
      indexed
    )
    const groups = new Set(matches.map((m) => m.d.census.countGroup))
    assert(modes.length)
    for (const mode of new Set(modes)) {
      const [key, value] = breakdownTarget(current, 'access', mode)
      const narrowed = run({ ...patch, [key]: value })
      assert(narrowed.every((m) => groups.has(m.d.census.countGroup)))
      assert.equal(narrowed.length, modes.filter((v) => v === mode).length, mode)
    }
  }
})

test('filtered exports retain matched IDs, group identity, pin precision and roles', () => {
  const members = run({ q: 'Modular' }).map((row) => row.d)
  for (const kind of ['facilities', 'equipment']) {
    const rows = selectionRows(members, kind, 'csv')
    assert(rows.length)
    for (const row of rows) {
      assert.equal(row.matchedId, 'modular-photonics-glass-chip-manufacturing')
      assert.equal(row.countGroup, 'optofab-macquarie')
      assert.equal(row.representativeId, 'optofab-macquarie')
      assert.equal(row.countsTowardDocumentedFab, false)
    }
    assert(!csv(rows).includes('[object Object]'))
  }
  for (const format of ['csv', 'json']) {
    for (const d of selectionRows(directory, 'facilities', format)) {
      const p = geo.places[d.id]
      assert.equal(d.pinRole, p?.pinRole)
      assert.equal(d.pinKind, p?.kind)
      assert.equal(d.pinPrecision, p?.level)
      assert.equal(d.latitude, p?.coords[0])
      assert.equal(d.longitude, p?.coords[1])
    }
  }
  assert.match(pinLabel(geo.places['anff-south-australia-mawson-lakes']), /^Historical location/)
  assert.match(
    pinLabel(geo.places['central-analytical-research-facility']),
    /^Reference location only/
  )
})

function checkResourcePages(load) {
  const routes = [
    'census/', 'equipment/', 'hubs/',
    'monitor/', 'updates/', 'discovery/',
    'data/', 'downloads/', 'guide/',
  ]
  const sitemap = load('sitemap.xml')
  for (const route of ['', ...routes]) {
    const file = route + 'index.html'
    const html = load(file)
    const header = html.match(/<header\b[^>]*>.*?<\/header>/s)?.[0] || ''
    const menu = header.match(/<details id="resourceMenu"[^>]*>.*?<\/details>/s)?.[0] || ''
    assert.doesNotMatch(menu, /<button\b|data-panel\b|aria-haspopup="dialog"|\bneedsJS\b/, file)
    const links = [...menu.matchAll(/<a\b[^>]*>/g)].map(([a]) => ({
      href: a.match(/\bhref="([^"]+)"/)?.[1],
      current: a.includes('aria-current="page"'),
    }))
    assert.deepEqual(
      links,
      routes.map((path) => ({ href: (route ? '../' : '') + path, current: route === path })),
      file + ' Resources links'
    )
    if (!route) continue
    assert.match(header, /<a href="\.\.\/" class="wordmark">/, file)
    assert.match(header, /<a href="\.\.\/" class="push">← Explorer<\/a>/, file)
    assert.doesNotMatch(html, /<dialog\b|role="dialog"/, file)
    const canonical = html.match(/<link rel="canonical" href="([^"]+)"/)?.[1]
    assert(canonical?.endsWith('/' + route), file + ' canonical URL')
    assert(sitemap.includes('<loc>' + canonical + '</loc>'), file + ' sitemap entry')
  }
}

test('published resources, profiles, evidence labels, group snapshots and discovery CSV', (t) => {
  // The builder recreates public/. Run in an isolated copy, never in the working tree.
  const cwd = mkdtempSync(join(tmpdir(), 'atlas-ui-'))
  t.after(() => rmSync(cwd, { recursive: true, force: true }))
  for (const path of readdirSync('.')) {
    if (!path.startsWith('.') && !['node_modules', 'public'].includes(path))
      cpSync(path, join(cwd, path), { recursive: true })
  }
  execFileSync(process.execPath, ['scripts/build.mjs'], { cwd })
  const load = (name) => readFileSync(join(cwd, 'public', name), 'utf8')
  checkResourcePages(load)
  const rowsFromCSV = (name) =>
    JSON.parse(
      execFileSync(
        'python3',
        [
          '-B',
          '-c',
          'import csv,json,sys; print(json.dumps(list(csv.DictReader(open(sys.argv[1], encoding="utf-8-sig", newline="")))))',
          'public/' + name,
        ],
        { cwd, maxBuffer: 8 * 1024 * 1024 }
      )
    )
  const equipment = load('equipment/index.html').split('<div class="box directoryItem">')
  for (const d of directory) {
    const page = load('facilities/' + d.id + '/index.html')
    const detail = fields(d)
    const existing = d.stage === 'Existing'
    for (const section of [
      'Fabrication',
      'Optical characterisation',
      'Electrical characterisation',
      'Other equipment',
      'Planned scope',
      'Milestones',
    ]) {
      const expected = ['Planned scope', 'Milestones'].includes(section) ? !existing : existing
      assert.equal(section in detail, expected, d.id + ' ' + section)
      assert.equal(page.includes('<h2>' + section + '</h2>'), expected, d.id + ' ' + section)
    }
    for (const field of ['operationStatus', 'operationNote']) {
      if (!d.census[field]) continue
      assert(detail['Operations review'].includes(esc(d.census[field])), d.id)
      assert(page.includes(esc(d.census[field])), d.id)
    }
    for (const spec of d.specs || []) {
      const item = equipment.find((html) => html.includes('/#' + spec.id + '"'))
      assert(item?.includes(esc(scopeLabels[spec.scope])), spec.id)
      const qualifier = evidenceQualifier(spec)
      if (qualifier) assert(item.includes(esc(qualifier)), spec.id)
      assert(page.includes('id="' + spec.id + '"'), spec.id)
    }
  }
  for (const key of ['diamond-synthesis', 'embossing', 'laser-patterning', '3d-laser-nanoprinting'])
    assert(load('techniques/' + key + '/index.html').includes('facilities/'), key)
  const monitor = json('data/audit.json').monitor
  const byId = new Map(monitor.facilities.map((r) => [r.facilityId, r]))
  const groups = JSON.parse(load('fab-groups.json')).groups
  const groupCSV = rowsFromCSV('fab-groups.csv')
  assert.equal(groups.length, registry.groups.length)
  assert.equal(groups.length, groupCSV.length)
  for (const group of groups) {
    const id = group.representativeId
    const m = byId.get(id)
    const row = groupCSV.find((r) => r.id === group.id)
    const active = m.failover?.active
    const expected = {
      operationStatus: decisions.get(id).operationStatus,
      operationNote: decisions.get(id).operationNote,
      monitorAt: monitor.at,
      monitorStatus: m.status,
      effectiveStatus: m.failover?.scope || m.recentStatus || m.status,
      activeReadAt: active?.lastRead || null,
      expiresAt: active?.expiresAt || null,
      activeSource: active?.url || null,
      route: m.failover?.route || null,
      pinRole: geo.places[id]?.pinRole,
    }
    for (const [k, v] of Object.entries(expected)) {
      assert.equal(group[k], v, id + ' ' + k)
      assert.equal(row[k], v ?? '', id + ' ' + k)
    }
  }
  const citations = JSON.parse(load('census-sources.json')).citations
  const checks = rowsFromCSV('census-sources.csv')
  assert.equal(citations.length, registry.records.flatMap(d => d.evidenceUrls).length)
  assert.equal(checks.length,citations.length)
  for(const [i,c] of citations.entries()){
    const d = decisions.get(c.facilityId)
    assert(d.evidenceUrls.includes(c.url))
    assert.equal(checks[i].url,c.url)
    const m=byId.get(c.facilityId)
    assert.deepEqual(c.contracts,m.evidence.filter(e=>e.url===c.url).map(e=>e.contractId))
    assert.equal(c.activeCitedByDecision,m.failover.active?d.evidenceUrls.includes(m.failover.active.url):null)
  }
  const leads = JSON.parse(load('discovery.json')).state.leads
  const direct = rowsFromCSV('discovery.csv')
  assert.equal(direct.length, leads.length)
  assert(!load('discovery.csv').includes('[object Object]'))
  for (const { id, review } of leads) {
    const r = direct.find((row) => row.id === id)
    assert.equal(r.reviewLeadId, review?.leadId || '')
    assert.equal(r.reviewDecision, review?.decision || '')
    assert.equal(r.reviewedAt, review?.reviewedAt || '')
    assert.equal(r.reviewRationale, review?.rationale || '')
    assert.equal(r.reviewGroupId, review?.groupId || '')
    assert.equal(r.reviewEvidenceUrl, review?.evidenceUrl || '')
    assert.equal(r.reviewEvidenceUrls, review?.evidenceUrls?.join(' | ') || '')
  }
})
