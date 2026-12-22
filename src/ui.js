import { esc } from './text.js'
export { esc } from './text.js'
export const $ = (id) => globalThis.document?.getElementById(id) ?? null
export const modal = $('modal')
export function show(title, html, wide = false) {
  modal.setAttribute('aria-labelledby', 'modal-title')
  modal.style.width = wide ? 'min(1200px,96vw)' : 'min(680px,96vw)'
  modal.innerHTML =
    '<div class="row head"><h2 id="modal-title">' +
    esc(title) +
    '</h2><button aria-label="Close" id="dismiss">✕</button></div><div class="body">' +
    html +
    '</div>'
  $('dismiss').onclick = () => modal.close()
  if (!modal.open) modal.showModal()
  modal.scrollTop = 0
}
