import { tokens, contains, normalise } from './search.js'
const lookup = document.querySelector('#lookup')
const rows = [...document.querySelectorAll('.directoryItem')].map((el) => [
  el,
  normalise(el.innerText),
])
lookup.oninput = () => {
  const words = tokens(lookup.value)
  let n = 0
  for (const [el, text] of rows) {
    el.hidden = !words.every((w) => contains(text, w))
    if (!el.hidden) n++
  }
  document.querySelector('#inventoryCount').textContent = n + (n === 1 ? ' entry' : ' entries')
}
