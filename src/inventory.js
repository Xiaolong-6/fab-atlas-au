import { tokens, contains, normalise } from './search.js'
const lookup = document.querySelector('#lookup')
const category = document.querySelector('#inventoryCategory')
const rows = [...document.querySelectorAll('.directoryItem')].map((el) => [
  el,
  normalise(el.innerText),
  el.querySelector('[data-category]').dataset.category,
])
function filterInventory() {
  const words = tokens(lookup.value)
  let n = 0
  for (const [el, text, kind] of rows) {
    el.hidden =
      (category.value && category.value !== kind) || !words.every((w) => contains(text, w))
    if (!el.hidden) n++
  }
  document.querySelector('#inventoryCount').textContent = n + (n === 1 ? ' entry' : ' entries')
}
lookup.oninput = category.onchange = () => {
  filterInventory()
  const tools = document.getElementById('inventoryTools')
  if (tools.getBoundingClientRect().top <= 0) tools.scrollIntoView()
}
filterInventory()
