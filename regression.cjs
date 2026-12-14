// Real browser input against the production game. Test-only poses are injected
// before bundling, so no teleports or diagnostic APIs ship in the game.
const {chromium}=require('playwright'),esbuild=require('esbuild'),fs=require('fs'),assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader']})
 try{
 const p=await browser.newPage({viewport:{width:1100,height:660}})
 const errors=[]
 p.on('console',e=>{if(e.type()==='error')errors.push(e.text())})
 p.on('pageerror',e=>{console.log(e.stack?.slice(0,300));errors.push(e.message)})
 const bundle=await esbuild.build({stdin:{contents:fs.readFileSync('game.js','utf8')+
 `\nwindow.state=s
 window.pose=(x,z,yaw)=>{Object.assign(s.pos,{x,z});s.yaw=s.viewYaw=yaw;s.v=s.lateral=s.steer=s.impact=s.bounce=0}
 window.approachTest=(behind)=>{
  window.pose(2.5,55,0)
  const car=s.cars.find(car=>!car.rival&&car.p.position.x===2.5)
  car.p.position.z=behind?59.3:44;car.p.position.x=2.5;car.p.rotation.y=behind?0:Math.PI;car.dir=car.p.rotation.y;car.speed=12
  s.cars=[car]
 }
 `,resolveDir:process.cwd()},bundle:true,write:false,minify:true})
 await p.route('**/drive.js',r=>r.fulfill({body:Buffer.from(bundle.outputFiles[0].contents),contentType:'text/javascript'}))
 await p.goto('http://localhost:3000/#lite')
 await p.waitForSelector('body[data-ready]')
 const wait=t=>p.waitForTimeout(t),info=()=>p.evaluate(()=>({x:state.pos.x,z:state.pos.z,v:state.v,h:state.impact,clock:state.clock,fps:document.querySelector('#stats').textContent}))
 const shot=async name=>{await wait(240);await p.screenshot({path:'/tmp/'+name+'.png'})}
 await shot('city')
 await p.evaluate(()=>window.pose(2.5,-135,Math.PI));await shot('rail')
 await p.evaluate(()=>window.pose(-2.5,-15,0));await shot('river')
 await p.evaluate(()=>window.pose(7.7,56,Math.PI/2));await shot('wallcam')
 await p.evaluate(()=>window.approachTest(false))
 await p.keyboard.down('KeyW');await wait(2100);await p.keyboard.up('KeyW')
 const stopped=await info();console.log('impact',stopped)
 assert(stopped.z>48&&stopped.z<54&&Math.abs(stopped.v)<.1)
 await shot('contact')
 await wait(900)
 assert(Math.abs((await info()).z-stopped.z)<.01,'player is pushed')
 await p.keyboard.down('KeyS');await wait(1300);await p.keyboard.up('KeyS')
 const reversed=await info();console.log('reversed',reversed)
 assert(reversed.v<-3&&reversed.z>stopped.z+2)
 await p.evaluate(()=>window.approachTest(true))
 await wait(1000)
 const stationary=await info();console.log('rear',stationary)
 assert(Math.abs(stationary.z-55)<.01)
 await p.keyboard.down('w');await wait(1300);await p.keyboard.up('w')
 const moving=await info();console.log('moving',moving)
 assert(moving.v>5&&moving.z<50)
 await p.keyboard.press('f')
 for(let [width,height] of [[360,782],[852,393],[1440,860]]){
  await p.setViewportSize({width,height});await wait(200)
  const ok=await p.evaluate(()=>{let r=document.querySelector('#display').getBoundingClientRect();return r.x===0&&r.y===0&&r.width===innerWidth&&r.height===innerHeight})
  assert(ok)
 }
 console.log('rotation and resize passed')
 assert(!errors.length)
 }finally{await browser.close()}
})()
