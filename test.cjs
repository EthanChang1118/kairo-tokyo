const {chromium}=require('playwright'),assert=require('node:assert/strict')
;(async()=>{
 let args=process.argv.slice(2),gpu=args.includes('webgl'),drive=args.includes('drive'),tall=args.includes('phone')
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox','--enable-unsafe-swiftshader','--disable-dev-shm-usage']})
 try{
 const p=await browser.newPage({viewport:tall?{width:390,height:844}:{width:1280,height:760},hasTouch:tall})
 let errors=[]
 p.on('console',e=>{console.log(e.text().slice(0,700));if(e.type()==='error')errors.push(e.text())})
 p.on('pageerror',e=>{console.log(e.stack?.slice(0,550));errors.push(e.message)})
 if(args.includes('offline')){
  // Managed Chromium disables file URLs. Load the exact release document
  // in an offline page and fail on any attempted network dependency.
  await p.context().setOffline(true)
  p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push(req.url())})
  await p.setContent(require('node:fs').readFileSync('Kairo.html','utf8'))
 }else{
  const url='http://localhost:3000/'+(args.includes('html')?'Kairo.html':'')
  await p.goto(url+(gpu?'#webgl':args.includes('lite')?'#lite':''))
 }
 await p.waitForSelector('body[data-ready]',{timeout:90000})
 const stats=()=>p.evaluate(()=>['speed','dist','stats','gear','title','msg'].map(id=>document.getElementById(id).textContent))
 const shot=id=>p.screenshot({path:'/tmp/'+id+'.png',timeout:60000})
 console.log(await stats())
 await shot(tall?'phone':gpu?'webgl':'first')
 if(drive||tall){
  if(tall){const rect=await p.locator('[data-key=w]').boundingBox();await p.mouse.move(rect.x+20,rect.y+20);await p.mouse.down()}
  else await p.keyboard.down('ArrowUp')
  await p.waitForTimeout(2250);console.log(await stats())
  if(tall)await p.mouse.up();else await p.keyboard.up('ArrowUp')
  assert(+((await stats())[0])>12)
  await shot(tall?'phoneDrive':'inmotion')
  await p.keyboard.down('d');await p.waitForTimeout(500);await p.keyboard.up('d');await shot('steer')
  await p.keyboard.press('f');await p.keyboard.press('t')
  await p.keyboard.press('Escape');await p.locator('dialog[open]').waitFor()
  console.log(await stats())
  await p.locator('#race').click()
  await p.keyboard.down('w');await p.waitForTimeout(4750);console.log(await stats());await p.keyboard.up('w');await shot('sprint')
  assert(+((await stats())[0])>15)
 }
 assert(!errors.length)
 } finally{await browser.close()}
})()
