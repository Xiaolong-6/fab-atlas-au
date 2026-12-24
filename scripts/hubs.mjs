import { esc } from '../src/text.js'
import { report } from './resources.mjs'

const byName = ([a], [b]) => a.localeCompare(b, 'en-AU')

function hubCard([host, members]) {
  const cities = [...new Set(members.map(({ record }) => record.city))]
  const links = members.map(
    ({ record }) =>
      `<a data-selection href="../facilities/${encodeURIComponent(record.id)}/">${esc(record.name)}</a>`
  )
  return `<div class="box directoryItem hubCard">
    <h3>${esc(host)}</h3><small>${esc(cities.join(', '))}</small>
    ${links.join('')}
  </div>`
}

export function hubsPage(records) {
  // A record can belong to two nodes, and several records can share one institutional hub.
  const facilities = records.filter((r) => r.hubs?.length)
  const memberships = facilities.flatMap((record) =>
    record.hubs.map(({ node, host }) => ({ node, host, record }))
  )
  const nodes = Map.groupBy(memberships, (m) => m.node)
  let hubCount = 0
  const sections = [...nodes].sort(byName).map(([node, members]) => {
    const hosts = Map.groupBy(members, (m) => m.host)
    hubCount += hosts.size
    const slug = node.toLowerCase().replace(/[^a-z0-9]+/g, '-')
    return {
      id: slug,
      nav: node,
      title: `${node} node · ${hosts.size} ${hosts.size === 1 ? 'hub' : 'hubs'}`,
      body:
        [...hosts].sort(byName).map(hubCard).join('') +
        `<a href="https://anff.org.au/locations/${slug}-node/" target="_blank" rel="noopener">ANFF ${esc(node)} node ↗</a>`,
    }
  })
  sections.push({
    id: 'counting',
    nav: 'How hubs are counted',
    title: 'How hubs are counted',
    body: `<p>Each institution counts once within a node. The University of Queensland has several sites and services within one Queensland hub. Sydney Nano Foundry has a single record covering NSW and OptoFab fibre work. ANU provides separate ACT and OptoFab services.</p>
      <p>MCN counts once with Monash. Victoria University is a joint venture member without a separate location in the Victorian directory.</p>
      <div class="actions">
        <a target="_blank" rel="noopener" href="https://anff.org.au/wp-content/uploads/2026/10/ANFF-2026-Casebook.pdf#page=4">ANFF 2026 Casebook · national network ↗</a>
        <a target="_blank" rel="noopener" href="https://anff.org.au/wp-content/uploads/2025/05/access_and_pricing_policy.pdf">ANFF access and pricing policy ↗</a>
        <a target="_blank" rel="noopener" href="https://www.ansto.gov.au/media/9687/download#page=14">National semiconductor roadmap · infrastructure map ↗</a>
      </div>`,
  })
  return (
    `<h1>ANFF hubs</h1>
    <p>Browse the Australian National Fabrication Facility network by node and host institution. Select a facility to see its capabilities, location and evidence.</p>
    <p class="hint">Network membership reviewed 18 December 2026</p>
    <div class="totals">
      <div><b>${hubCount}</b>Institutional hubs</div>
      <div><b>${nodes.size}</b>Network nodes</div>
      <div><b>${facilities.length}</b>Facility records</div>
      <div><b>${new Set(facilities.map((r) => r.city)).size}</b>Cities</div>
    </div>` + report(sections)
  )
}
