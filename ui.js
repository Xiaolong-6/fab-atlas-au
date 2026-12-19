export const $=id=>document.getElementById(id)
export const esc=value=>String(value).replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;').replaceAll('>','&gt;')
export const modal=$('modal')
export function show(title,html,wide=false){
  modal.style.width=wide?'min(1200px,96vw)':'min(680px,96vw)'
  modal.innerHTML='<div class="row head"><h2>'+esc(title)+'</h2><button aria-label="Close" id="dismiss">✕</button></div><div class="body">'+html+'</div>'
  $('dismiss').onclick=()=>modal.close()
  if(!modal.open)modal.showModal()
  modal.scrollTop=0
}
export async function share(button){
  try{
    await navigator.clipboard.writeText(location.href)
    const old=button.innerHTML
    button.textContent='Copied!'
    setTimeout(()=>button.innerHTML=old,1400)
  }catch{window.prompt('Copy this link',location.href)}
}
