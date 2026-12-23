import { selectionQuery } from './state.js'

// Native links support opening a new tab and copying a filtered URL.
const links = [...document.querySelectorAll('header nav a, [data-selection]')].map((a) => [
  a,
  a.getAttribute('href').split('#'),
])
let lastQuery
export function syncSelectionLinks() {
  const query = selectionQuery(location.search)
  if (query === lastQuery) return
  lastQuery = query
  for (const [a, [path, hash]] of links)
    a.setAttribute('href', path + query + (hash ? '#' + hash : ''))
}
syncSelectionLinks()

// The same native disclosure is available on interactive and static pages.
const menu = document.getElementById('resourceMenu')
const toggle = menu.querySelector('summary')
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape' && menu.open) {
    menu.open = false
    toggle.focus()
  }
})
document.addEventListener('click', (event) => {
  if (!menu.contains(event.target) || event.target.closest('a')) menu.open = false
})
document.addEventListener('focusin', (event) => {
  if (!menu.contains(event.target)) menu.open = false
})

// Follow direct evidence links into the matching record, even on an already-open report.
function revealRecord() {
  const target = document.getElementById(location.hash.slice(1))
  if (target?.matches('details.directoryItem')) target.open = true
}
revealRecord()
window.addEventListener('hashchange', revealRecord)

const contents = document.querySelector('.contents')
if (contents && 'IntersectionObserver' in window) {
  contents.id ||= 'sections'
  const back = document.createElement('a')
  back.className = 'backToSections'
  back.href = '#' + contents.id
  back.textContent = '↑ Sections'
  back.hidden = true
  document.body.append(back)
  new IntersectionObserver(([entry]) => {
    back.hidden = entry.boundingClientRect.bottom > 0
  }).observe(contents)
}
