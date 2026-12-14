// Verify WebGPU shaders independent of whether the host can present a GPU swap chain.
const {chromium}=require('playwright'),esbuild=require('esbuild'),fs=require('fs'),assert=require('node:assert/strict')
const height=Number(process.argv[2]||1440),width=Math.round(height*16/9)
assert([720,1080,1440,2160].includes(height))
;(async()=>{
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-webgpu','--enable-unsafe-swiftshader']})
 try{
 const p=await browser.newPage({viewport:{width,height}})
 const errors=[]
 p.on('console',e=>{console.log(e.text().slice(0,850));if(e.type()==='error') errors.push(e.text())})
 p.on('pageerror',e=>{console.log(e.stack?.slice(0,550));errors.push(e.message)})
 let bundle=await esbuild.build({stdin:{contents:fs.readFileSync('game.js','utf8').replace('await selectRenderer(hardware())',`profile=presets.find(p=>p.height===${height});await selectRenderer(true)`).replace('requestAnimationFrame(loop)\n}', 'await inspect(s,visual,camera);\n}').replace('run().catch(console.error)',"window.probe=run")+
 `\nimport * as T from 'three/webgpu'
 async function inspect(s,visual,camera){
  const renderer=window.renderer
  const initial=profile
  if(${process.argv.includes('--cycle')}){
   for(const next of [presets[1],presets[3],presets[1]]){
    profile=next;resize()
    const {width:w,height:h}=visual.canvas
    if(h!==next.height||w!==Math.round(h*16/9))throw Error('resize failed')
    const pass=new T.RenderTarget(w,h,{samples:4})
    renderer.setRenderTarget(pass)
    advance(.016);visual.draw(s,camera(s,w/h))
    const pixels=await renderer.readRenderTargetPixelsAsync(pass,0,0,w,h)
    const sample=new Set()
    for(let j=0;j<pixels.length;j+=1204)sample.add(pixels[j])
    if(sample.size<25)throw Error('empty frame')
    console.log('Reconfigured',next.id,w,h,sample.size)
    renderer.setRenderTarget(null);pass.dispose()
   }
   profile=initial;resize()
  }
  const {width,height}=visual.canvas
  if(width!==${width}||height!==${height})throw Error('unexpected size '+width+'x'+height)
  console.log(visual.name,width,height)
  const rt=new T.RenderTarget(width,height,{samples:4})
  renderer.setRenderTarget(rt)
  advance(.016)
  visual.draw(s,camera(s,width/height))
  const bytes=await renderer.readRenderTargetPixelsAsync(rt,0,0,width,height)
  console.log('Bytes',bytes.length,bytes.slice(0,4).join(' '))
  const c=document.createElement('canvas');c.width=width;c.height=height
  const ctx=c.getContext('2d'),img=ctx.createImageData(width,height)
  for(let j=0;j<bytes.length;j++)img.data[j]=j%4===3?255:255*(bytes[j]/255)**.4545
  ctx.putImageData(img,0,0)
  window.result={name:visual.name,url:c.toDataURL()}
 }`,resolveDir:process.cwd()},bundle:true,write:false,minify:true,plugins:[{name:'inspection',setup(build){build.onLoad({filter:/\/gpu\.js$/},args=>({contents:fs.readFileSync(args.path,'utf8').replace('await renderer.init()', 'await renderer.init(); window.renderer=renderer')}))}}]})
 await p.route('**/drive.js',r=>r.fulfill({body:Buffer.from(bundle.outputFiles[0].contents),contentType:'text/javascript'}))
 await p.goto('http://localhost:3000/')
 const result=await p.evaluate(async()=>{await window.probe();return window.result})
 fs.writeFileSync('/tmp/webgpu.png',Buffer.from(result.url.split(',')[1],'base64'))
 assert.equal(result.name,'WebGPU');assert(!errors.length)
 }finally{await browser.close()}
})()
