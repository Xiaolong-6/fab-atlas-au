import { esc } from '../src/text.js'

// The explorer opens panels in place. Permanent pages link to the same panels by URL.
const groups = [
  [
    'Explore',
    [
      { label: 'Fab census', path: 'census/', hint: 'Physical groups and counting rules' },
      { label: 'Equipment', path: 'equipment/', hint: 'Tools and specifications' },
      { label: 'ANFF hubs', panel: 'hubs', id: 'hubs', hint: 'Institutions by network node' },
    ],
  ],
  [
    'Evidence & leads',
    [
      { label: 'Facility monitoring', path: 'monitor/', hint: 'Evidence by facility or project' },
      {
        label: 'Source updates',
        panel: 'updates',
        id: 'updates',
        hint: 'Changes to source websites',
      },
      { label: 'Fab discovery', path: 'discovery/', hint: 'Site leads and financing events' },
    ],
  ],
  [
    'Data & help',
    [
      {
        label: 'Data & stats',
        panel: 'data',
        id: 'dataCenter',
        hint: 'Charts and directory edits',
      },
      {
        label: 'Downloads',
        panel: 'data',
        tab: 'Downloads',
        id: 'downloads',
        hint: 'Filtered results and full datasets',
      },
      { label: 'User guide', path: 'guide/', id: 'guideLink', hint: 'Search tips and corrections' },
    ],
  ],
]

export function resourceMenu(root = '', current = '') {
  function item({ label, path, hint, panel, tab, id }) {
    const name = id ? ` id="${id}"` : ''
    const content = `<b>${esc(label)}</b><small>${esc(hint)}</small>`
    if (panel && !root) {
      return `<button${name} data-panel="${panel}"${tab ? ` data-panel-tab="${tab}"` : ''} aria-haspopup="dialog" disabled>${content}</button>`
    }
    const href = path || '?panel=' + panel + (tab ? '&tab=' + tab : '')
    const attrs = path === current ? ' aria-current="page"' : panel ? ' class="needsJS"' : ''
    return `<a${name}${attrs} href="${esc(root + href)}">${content}</a>`
  }
  return `<details id="resourceMenu"><summary>Resources</summary><div class="resourceLinks">
    ${groups.map(([title, items]) => `<div role="group" aria-label="${esc(title)}"><div class="resourceHeading">${esc(title)}</div>${items.map(item).join('')}</div>`).join('')}
  </div></details>`
}

// Keep section links and headings together, including on reports with optional sections.
export function report(sections) {
  const visible = sections.filter(Boolean)
  const links = visible
    .map(({ id, title, nav }) => `<a href="#${esc(id)}">${esc(nav || title)}</a>`)
    .join('')
  const content = visible
    .map(
      ({ id, title, body }) =>
        `<section class="reportSection" id="${esc(id)}" aria-labelledby="${esc(id)}-heading"><h2 id="${esc(id)}-heading">${esc(title)}</h2>${body}</section>`
    )
    .join('')
  return `<div class="reportLayout">
    <div id="sections" class="contents" role="navigation" aria-label="On this page">
      <div class="resourceHeading">On this page</div>${links}
    </div>
    <div class="reportBody">${content}</div>
  </div>`
}
