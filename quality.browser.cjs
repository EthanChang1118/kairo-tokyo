// Check actual production canvases + keyboard, pointer and persisted settings.
// Uses a software renderer so the suite can run on machines without a GPU.
const {chromium}=require('playwright'), assert=require('node:assert/strict')
const fs=require('fs')
const {presets,settings}=require('./quality.cjs')
;(async()=>{
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader']})
 try{
  const p=await browser.newPage({viewport:{width:1280,height:720}})
  const errors=[]
  p.on('console',e=>{if(e.type()==='error')errors.push(e.text())})
  p.on('pageerror',e=>errors.push(e.message))
  const wait=()=>p.waitForSelector('body[data-ready]')
  const open=async()=>{await p.locator('#graphics').click();await p.waitForSelector('#menu[open]')}
  const check=async id=>{
   const v=await p.evaluate(()=>{
    const c=document.querySelector('#display'), r=c.getBoundingClientRect()
    return {vw:innerWidth,vh:innerHeight,w:c.width,h:c.height,cw:r.width,ch:r.height,x:r.x,y:r.y,
     status:document.getElementById('stats').textContent,
     mode:document.querySelector('[aria-pressed=true]')?.dataset.preset}
   })
   assert.deepEqual([v.x,v.y,v.cw,v.ch],[0,0,v.vw,v.vh])
   assert.equal(v.mode,id)
   if(id!=='auto'){
    const {width,height}=settings(id,v.vw,v.vh,1,true)
    assert.deepEqual([v.w,v.h],[width,height])
   }
   assert(v.status.includes(v.w+'×'+v.h))
   console.log(v.mode,v.status)
  }
  const path='http://localhost:3000/'
  const response=await p.goto(path+'#lite')
  assert(response.ok());await wait();await open();await check('auto')
  for(const {id} of presets.slice(1)){
   await p.click('[data-preset='+id+']')
   await check(id)
   if(id==='cinema'){
    const data=await p.evaluate(()=>document.querySelector('#display').toDataURL().split(',')[1])
    fs.writeFileSync('/tmp/lite4k.png',Buffer.from(data,'base64'))
    await p.screenshot({path:'/tmp/quality-menu.png'})
   }
  }
  await p.keyboard.press('q');await p.waitForSelector('dialog',{state:'hidden'})
  await p.keyboard.down('w');await p.waitForTimeout(1900);await p.keyboard.up('w')
  assert(Number(await p.textContent('#speed'))>5)
  await p.keyboard.press('q');await check('cinema')
  await p.click('[data-preset=balanced]');await p.reload();await wait();await open();await check('balanced')
  for(const [width,height] of [[390,844],[844,390],[320,568],[1280,720]]){
   await p.setViewportSize({width,height});await p.waitForTimeout(250);await check('balanced')
   const box=await p.locator('#menu').boundingBox()
   assert(box.x>=0&&box.x+box.width<=width+.5&&box.y>=0&&box.y+box.height<=height+.5)
   await p.screenshot({path:'/tmp/panel'+width+'.png'})
  }
  await p.click('[data-preset=auto]');await p.click('#resume')
  await p.goto(path+'Kairo.html#lite');await wait()
  await p.keyboard.press('q');await p.waitForSelector('#menu[open]');await check('auto')
  await p.click('[data-preset=ultra]');await check('ultra')
  await p.keyboard.press('Escape');await p.waitForSelector('dialog',{state:'hidden'})
  assert.deepEqual(errors,[]);console.log('Quality controls passed')
 }finally{await browser.close()}
})()
