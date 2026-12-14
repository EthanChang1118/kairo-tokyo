const assert=require('node:assert/strict'),fs=require('node:fs')
const {chromium}=require('playwright')
;(async()=>{
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader']})
 try{
  const page=await browser.newPage({viewport:{width:1366,height:768}})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message));page.on('console',e=>{if(e.type()==='error')errors.push(e.text())})
  await page.addInitScript(()=>localStorage.setItem('kairo.graphics.v1','balanced'))
  const res=await page.goto('http://localhost:3000/#lite')
  assert(res.ok());await page.waitForSelector('body[data-ready]')
  const shot=async name=>page.screenshot({path:'/tmp/street-'+name+'.png'})
  const text=async id=>page.locator('#'+id).textContent()
  assert.equal(await text('title'),'東京 · 日本橋')
  await shot('day')
  for(const label of ['多雲','陰天','晴朗']){
   await page.keyboard.press('t')
   assert((await text('weather')).includes(label))
  }
  await page.keyboard.press('q')
  await shot('menu')
  for(const [name,label] of [['ryusen','新東京 · 龍川區'],['tokyo','東京 · 日本橋']]){
   await page.click('#district')
   await page.waitForFunction(()=>!document.querySelector('#district').disabled)
   assert.equal(await text('title'),label)
   assert.equal(await page.locator('#display').count(),1)
   await page.click('#resume');await page.waitForTimeout(240)
   await shot(name);await page.keyboard.press('q')
  }
  await page.click('[data-preset=auto]');await page.click('#race')
  await page.keyboard.down('w');await page.waitForTimeout(4680)
  assert(Number(await text('speed'))>12)
  const speed=await text('speed')
  await page.keyboard.up('w')
  await page.keyboard.press('q')
  await page.setViewportSize({width:844,height:390})
  await shot('landscape')
  assert.deepEqual(errors,[])
  console.log('Tokyo, weather, both districts, race, landscape passed',speed)
  for(const file of ['road.js','gpu.js','lite.js','effects.js','game.js']){
   assert(!/\breflector\b|\bs\.wet\b|\bs\.spray\b|\bpuddles?\b|\brefl\b|\brainSlopes\b/.test(fs.readFileSync(file,'utf8')),file)
  }
 }finally{await browser.close()}
})()
