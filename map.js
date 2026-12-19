// Coordinates are matched by facility name. Never infer a precise site from a city.
let atlas, markers, mapped=[], mapKey='', tileOk=false
const placeOf=d=>places[d.name]
function googleLink(d){
  const p=placeOf(d)
  if(!p)return ''
  const query=p.query||p.coords.join(',')
  return '<a class="googleLink" target="_blank" rel="noopener" href="https://www.google.com/maps/search/?api=1&query='+encodeURIComponent(query)+'">Google Maps ↗</a>'
}
function locationActions(d){
  const p=placeOf(d)
  if(!p)return '<p class=small>No confirmed map location.</p>'
  return '<div class="geoActions"><span>'+p.level+'</span><a target="_blank" rel="noopener" href="'+p.source+'">Pin source ↗</a>'+(atlas?'<button class=link onclick="locate('+facilities.indexOf(d)+')">Show on map</button>':'')+googleLink(d)+'</div>'
}
function initAtlas(){
  if(!window.L){
    $('atlas').textContent='Interactive map unavailable. Open Google Maps from a facility’s details.'
    return
  }
  atlas=L.map('atlas',{minZoom:2.5,maxZoom:19,zoomSnap:0.25,scrollWheelZoom:false,zoomControl:false,worldCopyJump:true})
  $('zoomIn').onclick=()=>atlas.zoomIn()
  $('zoomOut').onclick=()=>atlas.zoomOut()
  const tiles=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{
    maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors'
  })
  tiles.on('tileload',()=>{tileOk=true;$('tileNote').hidden=true})
  tiles.on('tileerror',()=>{if(!tileOk)$('tileNote').hidden=false})
  tiles.addTo(atlas)
  markers=L.layerGroup().addTo(atlas)
  atlas.on('zoomend',()=>{if(atlas.hasLayer(markers)&&markers.getLayers().length)paintPins()})
  $('fit').onclick=fit
  $('expand').onclick=()=>{
    const active=$('mapPanel').classList.toggle('expanded')
    $('expand').textContent=active?'Close map':'Expand'
    $('expand').setAttribute('aria-expanded',active)
    document.body.classList.toggle('mapOpen',active)
    if(active)atlas.scrollWheelZoom.enable()
    else atlas.scrollWheelZoom.disable()
    atlas.invalidateSize({pan:true,animate:false})
    fit()
  }
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!modal.open&&$('mapPanel').classList.contains('expanded'))$('expand').click()})
  new ResizeObserver(()=>atlas.invalidateSize({animate:false})).observe($('atlas'))
}
function fit(){
  if(!atlas)return
  atlas.closePopup()
  if(!mapped.length){atlas.setView([-26,134],3,{animate:false});return}
  atlas.fitBounds(mapped.map(i=>placeOf(facilities[i]).coords),{padding:[36,40],maxZoom:Math.max(...mapped.map(i=>placeOf(facilities[i]).zoom)),animate:false})
  paintPins()
}
function updateMap(matches){
  if(!atlas)return
  const ids=matches.map(r=>rows.indexOf(r)).filter(i=>placeOf(facilities[i])).sort((a,b)=>a-b)
  const key=ids.join(',')+'|'+matches.length
  if(key===mapKey)return
  mapKey=key;mapped=ids
  $('mapCount').textContent=ids.length+' of '+matches.length+' mapped'
  $('emptyMap').hidden=ids.length>0
  $('emptyMap').textContent=matches.length?'No confirmed locations in these results.':'No matching facilities.'
  fit()
}
function pinGroups(){
  const groups=[]
  for(const i of mapped){
    const xy=atlas.latLngToLayerPoint(placeOf(facilities[i]).coords)
    const group=groups.find(g=>g.xy.distanceTo(xy)<42)
    if(group)group.ids.push(i)
    else groups.push({xy,ids:[i]})
  }
  return groups
}
function paintPins(){
  if(!markers)return
  markers.clearLayers()
  for(const {ids} of pinGroups()){
    const d=facilities[ids[0]],p=placeOf(d),n=ids.length
    const cities=[...new Set(ids.map(i=>facilities[i].city))]
    const title=n===1?d.name+' · '+p.level:cities.join(', ')+' · '+n+' records'
    const cls=n>1?'cluster':p.kind
    const symbol=n>1?n:'<span></span>'
    const icon=L.divIcon({className:'geoPin '+cls,html:String(symbol),iconSize:[32,32]})
    const marker=L.marker(p.coords,{icon,title,keyboard:true}).addTo(markers)
    marker.getElement()?.setAttribute('aria-label',title)
    marker.on('click',()=>{
      if(n>1&&atlas.getZoom()<16&&ids.some(i=>placeOf(facilities[i]).coords.join()!==p.coords.join())){
        atlas.fitBounds(ids.map(i=>placeOf(facilities[i]).coords),{padding:[48,48],maxZoom:16,animate:false})
      }else openGroup(ids)
    })
  }
}
function openGroup(ids){
  const box=document.createElement('div')
  const city=facilities[ids[0]].city
  box.className='pinList'
  box.innerHTML='<strong>'+city+'</strong>'+ids.map(i=>{
    const d=facilities[i],p=placeOf(d)
    return '<div><button data-show="'+i+'">'+d.name+'</button><small>'+p.level+(isProject(d)?' · Project':'')+'</small>'+googleLink(d)+'</div>'
  }).join('')+'<button class=filterCity>Filter by '+city+'</button>'
  box.onclick=e=>{
    const id=e.target.dataset.show
    if(id!==undefined)showFacility(+id)
    if(e.target.matches('.filterCity')){$('city').value=city;atlas.closePopup();render()}
  }
  L.popup({maxWidth:Math.min(270,atlas.getSize().x-84),minWidth:170,maxHeight:Math.max(145,atlas.getSize().y-125),autoPanPadding:[22,30]})
    .setLatLng(placeOf(facilities[ids[0]]).coords).setContent(box).openOn(atlas)
}
function locate(i){
  if(!atlas)return
  if(modal.open)modal.close()
  if(!mapped.includes(i))clearFilters()
  const p=placeOf(facilities[i])
  atlas.setView(p.coords,p.zoom,{animate:false})
  paintPins()
  openGroup([i])
  if(!$('mapPanel').classList.contains('expanded'))$('mapPanel').scrollIntoView({block:'center'})
}
