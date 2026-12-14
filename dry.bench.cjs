// Use the same input, navigation and fixed pixel count in alternating runs.
// Optional baseline is the previous self-contained build, read locally.
const {chromium}=require('playwright'),fs=require('node:fs'),assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader']})
 const baseline=process.argv[2]
 try{
  for(const file of baseline?[baseline,'Kairo.html','Kairo.html',baseline]:['Kairo.html']){
   const p=await browser.newPage({viewport:{width:1280,height:720}})
   const errors=[]
   p.on('pageerror',e=>errors.push(e.message))
   await p.route('http://localhost:3000/compare',r=>r.fulfill({body:fs.readFileSync(file),contentType:'text/html'}))
   await p.addInitScript(()=>localStorage.setItem('kairo.graphics.v1','performance'))
   await p.goto('http://localhost:3000/compare#lite')
   await p.waitForSelector('body[data-ready]')
   await p.waitForTimeout(2400)
   const dims=await p.locator('#display').evaluate(c=>[c.width,c.height])
   assert.deepEqual(dims,[1280,720])
   await p.keyboard.down('w')
   const result=await p.evaluate(()=>new Promise(resolve=>{
    const times=[]
    function tick(now){
     times.push(now)
     if(now-times[0]<4400)return requestAnimationFrame(tick)
     const ms=times.slice(1).map((t,i)=>t-times[i]).sort((a,b)=>a-b)
     resolve({samples:ms.length,fps:ms.length*1000/(now-times[0]),p95:ms[Math.floor(.95*ms.length)],speed:document.querySelector('#speed').textContent})
    }
    requestAnimationFrame(tick)
   }))
   console.log(file,result)
   assert.deepEqual(errors,[])
   await p.close()
  }
 }finally{await browser.close()}
})()
