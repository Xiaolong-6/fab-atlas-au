const {chromium}=require('playwright'),assert=require('assert')
;(async()=>{
let br=await chromium.launch({channel:'chrome'})
try{
for(let width of [1366,390]){
 const p=await br.newPage({viewport:{width,height:855}})
 p.setDefaultTimeout(7000)
 let err=[]
 p.on('console',m=>{if(m.type()==='error'&&!m.text().includes('Failed to load resource'))console.log(m.text())})
 p.on('pageerror',e=>{err.push(e.message);console.log(e.message)})
 await p.route('https://tile.openstreetmap.org/**',r=>r.abort())
 await p.goto('http://127.0.0.1:8760/')
 await p.waitForSelector('article')
 console.log(width,await p.locator('#mapCount').textContent(),await p.locator('.geoPin').count())
 assert.equal(await p.locator('article').count(),await p.evaluate(()=>facilities.length))
 assert.equal(await p.locator('.locate').count(),await p.evaluate(()=>Object.keys(places).length))
 await p.click('#expand');await p.click('#expand')
 await p.locator('.geoPin.cluster').first().click()
 await p.waitForTimeout(300)
 await p.click('#fit')
 for(let [city,n] of [['Adelaide',7],['Brisbane',13],['Perth',4]]){
 await p.selectOption('#city',city);await p.waitForTimeout(330);assert.equal(await p.locator('article').count(),n)
 await p.locator('.locate').first().click();await p.waitForTimeout(280)
 const link=p.locator('.pinList a').first()
 assert((await link.getAttribute('href')).startsWith('https://www.google.com/maps/search/?api=1&query='))
 await p.locator('[data-show]').first().click()
 assert(await p.locator('dialog .googleLink').isVisible())
 await p.click('dialog .geoActions button')
 await p.click('.leaflet-popup-close-button')
 }
 await p.click('#reset')
 await p.locator('article label').nth(0).click();await p.locator('article label').nth(1).click()
 await p.click('#compare');assert.equal(await p.locator('dialog .geoActions').count(),0)
 await p.keyboard.press('Escape')
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth>window.innerWidth),false)
 assert.equal(err.length,0);console.log('PASS')
}
}finally{await br.close()}
})()
