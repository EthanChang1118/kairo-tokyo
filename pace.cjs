const {chromium}=require('playwright')
;(async()=>{
 for(const [w,h,extra,mode] of [[1280,760,[],''],[390,844,[],'']]){
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox','--enable-unsafe-swiftshader','--disable-dev-shm-usage',...extra]})
 try{
 const p=await browser.newPage({viewport:{width:w,height:h}})
 await p.goto('http://localhost:3000/'+mode)
 await p.waitForSelector('body[data-ready]')
 await p.evaluate(()=>{window.log=[];let last=0;function tick(now){if(last)log.push(now-last);last=now;requestAnimationFrame(tick)}requestAnimationFrame(tick)})
 await p.waitForTimeout(4900)
 await p.keyboard.down('w')
 await p.evaluate(()=>log.length=0)
 await p.waitForTimeout(4700)
 console.log(w,h,extra,await p.evaluate(()=>{
 const mean=log.reduce((x,y)=>x+y,0)/log.length
 log.sort((a,b)=>a-b)
 return {samples:log.length,rate:1000/mean,p95:log[log.length*.95|0],info:document.getElementById('stats').textContent,kmh:document.getElementById('speed').textContent}
 }))
 }finally{await browser.close()}
 }
})()
