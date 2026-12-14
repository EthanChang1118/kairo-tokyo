import {presets,presetFor,settings,adaptiveScale} from './quality.cjs'
import {createAudio} from './audio.js'
import {advanceEffects} from './effects.js'
import {step,safeReset} from './physics.cjs'
import {abs,max,min,cos,sin,hypot,PI,clamp,wrap,randomStream,spawn,route,makeTraffic,camera} from './world.js'
import {makeDaySky} from './daytime.js'
import {chooseDistrict} from './world.js'
import {makeSky} from './sky.js'
import {createLite} from './lite.js'
import {createGPU} from './gpu.js'
const $=id=>document.getElementById(id)
const keys={},cars=makeTraffic(),ai=cars[cars.length-1],ctx=$('map').getContext('2d')
const s={pos:{...spawn},cars,route,keys,wheel:[-1,1].flatMap(sign=>[-1.39,1.39].map(z=>({s:sign,z,travel:0,velocity:0}))),
 yaw:0,viewYaw:0,steer:0,v:0,lateral:0,roll:0,pitch:0,bounce:0,vertical:0,clock:0,near:false,
 weather:0,tokyo:true,racing:false,cp:0,elapsed:0,count:0,aiFinish:0,drift:0,distance:0,impact:0}
let selected=location.hash.slice(1)
let paused=false,notice=0,visual,sky,muted=false,audio,ready=false
const preference='kairo.graphics.v1'
let profile=presets[0],adaptive=adaptiveScale(),fpsText=''
try{if(selected!=='auto')profile=presetFor(localStorage.getItem(preference))}catch{}
if(selected==='auto')selected=''
function updateStats(){
 if(!visual)return
 const {canvas,name}=visual
 $('stats').textContent=name+' · '+canvas.width+'×'+canvas.height+(fpsText?' · '+fpsText:'')
}
function syncMenu(){
 for(const button of $('presets').children)button.setAttribute('aria-pressed',String(button.dataset.preset===profile.id))
 const light=visual?.name==='輕量'
 const low=profile.height&&parseFloat(fpsText)<25
 $('hint').textContent=low?'目前幀率偏低，建議改用「自動」再繼續駕駛。'
  :light&&profile.id==='auto'?'輕量模式會依幀率調整解析度，目標為 60 FPS。'
  :light&&profile.id==='cinema'?'輕量模式的 4K 繪圖負載很高，適合靜態觀景。'
  :profile.hint
 $('race').textContent=s.racing?'退出競賽':'龍川衝刺'
 $('climate').textContent='天氣　'+['晴朗','多雲','陰天'][s.weather]
 $('district').textContent=s.tokyo?'街景　東京　／　切換至龍川':'街景　龍川　／　切換至東京'
 updateStats()
}
for(const p of presets){
 const button=document.createElement('button')
 button.dataset.preset=p.id
 button.append(p.title,document.createElement('span'))
 button.lastChild.textContent=p.tag
 button.onclick=()=>{
  if(switching)return
  try{localStorage.setItem(preference,p.id)}catch{}
  if(p===profile)return
  profile=p;adaptive=adaptiveScale();pendingResize=false;fpsText='';slow=0
  resize()
 }
 $('presets').appendChild(button)
}
const destination=()=>route[s.racing?s.cp:0]
function sound(){
 if(muted)return
 try{
  audio??=createAudio()
  audio.resume()
 }catch{muted=true;$('sound').textContent='音效 不支援'}
}
function message(t,delay=2){$('msg').textContent=t;notice=s.clock+delay}
function changeWeather(){s.weather=(s.weather+1)%3;$('weather').textContent=['☀　晴朗','⛅　多雲','☁　陰天'][s.weather]}
function districtTitle(){return s.tokyo?'東京 · 日本橋':'新東京 · 龍川區'}
function reset(){
 if(safeReset(s)){s.viewYaw=s.yaw;message('已返回車道',1)}
}
function startRace(){
 s.racing=!s.racing;ai.p.visible=s.racing;ai.speed=0;ai.index=s.aiFinish=s.cp=s.elapsed=0;s.count=s.racing?3:0
 if(s.racing){
  Object.assign(s.pos,spawn);Object.assign(ai.p.position,{...spawn,x:-7});ai.p.rotation.y=0
  s.v=s.steer=s.lateral=s.viewYaw=s.yaw=s.impact=s.roll=s.pitch=0
  for(const c of cars)if(!c.rival&&abs(c.p.position.x)<9&&abs(c.p.position.z-spawn.z)<12)c.p.position.z-=30
 }
 $('mode').textContent=s.racing?'KAIRO　/　RIVER SPRINT':'KAIRO　/　FREE ROAM'
 $('title').textContent=s.racing?'龍川衝刺':districtTitle();message('')
}
const pressed=new Map()
function releaseAll(){
 pressed.clear();for(const k in keys)keys[k]=false
 document.querySelectorAll('.pressed').forEach(el=>el.classList.remove('pressed'))
}
function pause(state){
 if(!ready)return
 paused=state;releaseAll()
 if(state){syncMenu();$('menu').showModal();audio?.suspend().catch(()=>{})}
 else{$('menu').close();audio?.resume().catch(()=>{});last=performance.now()}
}
$('graphics').onclick=$('pause').onclick=()=>pause(true);$('resume').onclick=()=>pause(false)
$('return').onclick=()=>{if(ready)reset()}
$('menu').oncancel=e=>{e.preventDefault();pause(false)}
$('race').onclick=()=>{sound();startRace();pause(false)}
$('district').onclick=async()=>{
 if(switching)return
 $('district').disabled=true
 try{
  s.tokyo=!s.tokyo
  chooseDistrict(s.tokyo)
  sky=s.tokyo?makeDaySky():makeSky()
  if(!s.racing)$('title').textContent=districtTitle()
  $('daytime').textContent=s.tokyo?'14:20':'18:42'
  await selectRenderer(visual.name!=='輕量')
 }finally{$('district').disabled=false}
}
$('climate').onclick=()=>{changeWeather();syncMenu();redraw()}
$('sound').onclick=()=>{muted=!muted;$('sound').textContent='音效 '+(muted?'關':'開')}
$('quality').onclick=async()=>{
 if(switching)return
 selected=visual.name==='輕量'?'gpu':'lite'
 $('quality').disabled=true;$('stats').textContent='正在切換畫面…'
 try{await selectRenderer(selected==='gpu')}finally{$('quality').disabled=false}
}
const binding={ArrowUp:'w',ArrowDown:'s',ArrowLeft:'a',ArrowRight:'d',KeyA:'a',KeyS:'s',KeyW:'w',KeyD:'d',KeyT:'t',KeyR:'r',KeyC:'c',KeyF:'f',KeyQ:'q',Space:' ',Escape:'Escape'}
function press(id,k){
 pressed.set(id,k);keys[k]=true
 if(k==='c')s.near=!s.near
 if(k==='t')changeWeather()
 if(k==='f')reset()
 if(k==='r')startRace()
 sound()
}
function release(id){
 const k=pressed.get(id);pressed.delete(id)
 if(k&&!Array.from(pressed.values()).includes(k))keys[k]=false
}
addEventListener('keydown',e=>{
 if(e.ctrlKey||e.metaKey||e.altKey)return
 if(paused){if(e.code==='KeyQ'&&!e.repeat)pause(false);return}
 const k=binding[e.code]||binding[e.key]||e.key.toLowerCase()
 if(!Object.values(binding).includes(k))return
 e.preventDefault()
 if(e.repeat||(!ready&&!['w','s','a','d'].includes(k)))return
 if(k==='Escape'||k==='q'){pause(true);return}
 press(e.code||e.key,k)
})
addEventListener('keyup',e=>release(e.code||e.key))
addEventListener('blur',releaseAll)
document.addEventListener('visibilitychange',()=>{releaseAll();last=performance.now();if(document.hidden&&ready&&!paused)pause(true)})
document.querySelectorAll('[data-key]').forEach(el=>{
 el.onpointerdown=e=>{e.preventDefault();if(!ready||paused)return;el.setPointerCapture(e.pointerId);el.classList.add('pressed');press(e.pointerId,el.dataset.key)}
 el.onpointerup=el.onpointercancel=el.onlostpointercapture=e=>{el.classList.remove('pressed');release(e.pointerId)}
 el.oncontextmenu=e=>e.preventDefault()
})
function advance(dt){
 const before=s.clock;s.clock+=dt
 if(Math.floor(s.clock/65)!==Math.floor(before/65))changeWeather()
 step(s,keys,dt);advanceEffects(s,dt)
 if(s.count>0){s.count=max(0,s.count-dt);if(!s.count)message('GO!',.75)}
 else if(s.racing){
  s.elapsed+=dt
  const [x,z]=destination()
  if(hypot(s.pos.x-x,s.pos.z-z)<13){
   s.cp++
   if(s.cp===route.length){
    const result=(s.aiFinish?'第 2 名':'第 1 名')+'　'+s.elapsed.toFixed(2)+' s'
    startRace();message(result,7)
   }else message('通過檢查點　'+s.cp+' / '+route.length,1)
  }
 }
 s.viewYaw+=wrap(s.yaw-s.viewYaw)*(1-Math.exp(-8*dt))

}
let lastMap=-1
function hud(cam){
 const {v,drift,racing,count,clock,elapsed,cp,pos,impact,viewYaw,yaw}=s
 let speed=Math.round(abs(v)*3.6),gear=1+Math.floor(abs(v)/11),rev=(abs(v)%11)/13+.135
 $('speed').textContent=String(speed).padStart(3,'0');$('gear').textContent=v<-.1?'R':speed?gear:'N';$('rpm').style.width=rev*100+'%'
 audio?.update(s,muted)
 if(impact>.26&&clock>notice)message('↻　返回車道',.84)
 if(!racing&&drift>3)message('DRIFT　'+Math.round(Math.atan2(drift,abs(v))*180/PI)+'°',.25)
 if(clock>notice&&$('msg').textContent)$('msg').textContent=''
 if(count>0)message(Math.ceil(count),.05)
 if(racing)$('title').textContent='龍川衝刺　'+(cp+1)+' / 7　'+elapsed.toFixed(1)+' s'
 let [gx,gz]=destination(),dx=gx-pos.x,dz=gz-pos.z,d=hypot(dx,dz),angle=wrap(Math.atan2(dx,-dz)+viewYaw)
 if(racing&&d<68&&count<=0){
 let next=route[cp+1]
 if(!next)$('msg').textContent='🏁　終點'
 else{
 let turn=wrap(Math.atan2(next[0]-gx,gz-next[1])+yaw)
 $('msg').textContent=abs(turn)<.55?'↑　直行':turn>0?'右轉　↱':'↰　左轉'
 }
 }
 $('goal').style.left=clamp(50+50*Math.tan(clamp(angle,-1.4,1.4))/(Math.tan(cam.fov*PI/360)*aspect),max(8,4500/vw),min(92,100-4500/vw))+'%'
 $('dist').textContent=(angle<-.9?'‹ ':'')+Math.round(d)+' m'+(angle>.9?' ›':'')
 $('goal').style.display=!racing&&d<14?'none':'block'
 if(clock-lastMap<.065)return
 lastMap=clock
 ctx.save();ctx.clearRect(0,0,400,400);ctx.translate(200,200);ctx.rotate(viewYaw);ctx.scale(1.28,1.28);ctx.translate(-pos.x,-pos.z)
 if(!s.tokyo){ctx.fillStyle='#2c626c99';ctx.fillRect(-400,-90,800,80);ctx.fillRect(10,10,80,80)}
 ctx.lineWidth=17;ctx.strokeStyle='#c6cdd877';ctx.beginPath()
 for(let i=-400;i<=400;i+=100){ctx.moveTo(i,-407);ctx.lineTo(i,407);ctx.moveTo(-407,i);ctx.lineTo(407,i)}
 ctx.stroke();ctx.strokeStyle='#c5ff61';ctx.lineWidth=5;ctx.beginPath()
 if(racing){ctx.moveTo(0,71);for(let [x,z] of route)ctx.lineTo(x,z)}
 else{ctx.moveTo(0,71);ctx.lineTo(0,-100)}
 ctx.stroke();ctx.fillStyle='#c5ff61';ctx.beginPath();ctx.arc(gx,gz,10,0,PI*2);ctx.fill()
 for(const {p,rival} of cars)if(p.visible&&!rival){
  ctx.fillStyle='#e4f4ff';ctx.beginPath();ctx.arc(p.position.x,p.position.z,3.5,0,PI*2);ctx.fill()
 }
 if(ai.p.visible){
 ctx.fillStyle='#53cffd';ctx.beginPath();ctx.arc(ai.p.position.x,ai.p.position.z,7,0,PI*2);ctx.fill()
 }
 ctx.translate(pos.x,pos.z);ctx.rotate(-yaw);ctx.beginPath();ctx.moveTo(0,-20);ctx.lineTo(14,14);ctx.lineTo(0,8);ctx.lineTo(-14,14);ctx.closePath();ctx.lineWidth=4;ctx.strokeStyle='#14202b';ctx.stroke();ctx.fillStyle='white';ctx.fill();ctx.restore()
}
let pendingResize=false,vw=1,vh=1,aspect=1,last=0,start=0,frames=0,slow=0,switching=false
const mode=selected
function redraw(){
 if(!ready||!paused||!visual)return
 try{visual.draw(s,camera(s,aspect))}
 catch(error){if(visual.name==='輕量'||switching)throw error; console.error(error);selectRenderer(false)}
}
function resize(){
 const w=max(1,document.body.clientWidth),h=max(1,document.body.clientHeight)
 if(vw!==w||vh!==h)fpsText=''
 vw=w;vh=h;aspect=vw/vh
 if(!visual)return
 const next=settings(profile.id,vw,vh,devicePixelRatio,visual.name==='輕量',adaptive.value)
 visual.resize(next)
 if(paused)syncMenu();else updateStats()
 redraw()
}
addEventListener('resize',resize)
window.visualViewport?.addEventListener('resize',resize)
function hardware(){
 if(mode==='lite')return false
 if(mode==='gpu'||mode==='webgl')return true
 try{
  const gl=document.createElement('canvas').getContext('webgl2',{failIfMajorPerformanceCaveat:true})
  if(!gl)return false
  const dbg=gl.getExtension('WEBGL_debug_renderer_info')
  const model=dbg?gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL):''
  gl.getExtension('WEBGL_lose_context')?.loseContext()
  return !/swiftshader|llvmpipe|software|softpipe|lavapipe/i.test(model)
 }catch{return false}
}
async function selectRenderer(high){
 if(switching)return
 switching=true
 try{
  const next=high?await createGPU(s,sky,mode==='webgl',()=>selectRenderer(false)):await createLite(s,sky)
  visual?.canvas.remove();visual?.dispose?.()
  visual=next;adaptive=adaptiveScale();fpsText='';visual.canvas.id='display'
  document.body.prepend(visual.canvas)
  $('quality').textContent=visual.name==='輕量'?'切換 3D':'切換輕量'
  resize()
  syncMenu()
  console.log('KAIRO',visual.name)
 }catch(e){
  switching=false;console.error(e)
  if(high)return selectRenderer(false)
  message('載入失敗，請重新開啟遊戲',Infinity);throw e
 }
 last=start=performance.now();frames=slow=0;switching=false
}
function loop(now){
 requestAnimationFrame(loop)
 if(paused||switching||document.hidden){last=start=now;frames=0;return}
 const dt=clamp((now-last)/1000,0,.18);last=now
 if(pendingResize){resize();pendingResize=false}
 advance(dt)
 const cam=camera(s,aspect)
 hud(cam)
 try{visual.draw(s,cam)}catch(e){
  if(visual.name==='輕量')throw e
  console.error(e);selectRenderer(false);return
 }
 frames++
 if(!ready){ready=true;document.body.dataset.ready='true';message('');start=last=performance.now();return}
 if(now-start>=1400){
  const fps=frames*1000/(now-start)
  fpsText=fps.toFixed(1)+' FPS'
  updateStats()
  if(profile.id==='auto'){
   const before=adaptive.value
   if(adaptive.sample(fps,visual.name==='輕量')!==before)pendingResize=true
   if(!selected&&visual.name!=='輕量'&&fps<21){
    if(++slow>=3)selectRenderer(false)
   }else slow=0
  }
  start=now;frames=0
 }
}
async function run(){
 chooseDistrict(s.tokyo);sky=makeDaySky();await selectRenderer(hardware())
 requestAnimationFrame(loop)
}
run().catch(console.error)
