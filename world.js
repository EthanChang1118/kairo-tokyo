import {buildTokyo} from './tokyo.js'
// Y is up. Heading zero drives north, toward -Z.
export const PI=Math.PI,{abs,sin,cos,min,max,hypot,floor}=Math
export const clamp=(x,a,b)=>min(b,max(a,x)),wrap=a=>Math.atan2(sin(a),cos(a))
export function randomStream(seed){return ()=>((seed=seed*16807%2147483647)/2147483647)}
export const screen=(w,h)=>{const c=document.createElement('canvas');c.width=w;c.height=h;return c}
export function gradient(c,y,h,...colors){
 const g=c.createLinearGradient(0,y,0,y+h)
 colors.forEach((color,i)=>g.addColorStop(i/(colors.length-1),color))
 return g
}
export const route=[[0,-100],[200,-100],[200,100],[-100,100],[-100,0],[0,0],[0,-100]]
export const spawn={x:-2.5,y:0,z:71}
export const labels=['龍 川','電脳街','焼肉苑','夜の森','薬 局','月 光','不夜城','音 楽','秋葉原','極 東','東京湾','麺 工房']
export const shops=['龍 川 電 機','東 京 銀 行','夜 桜 市 場','焼 肉 千 代','星 空 食 堂','喫 茶 月 光','珈 琲 工 房','海 路 商 店']
export let world={blocks:[],props:[],houses:[],actors:[],falls:[],lanes:[],rails:[]}
const rnd=randomStream(3941)
function prop(type,x,y,z,scale=1,a=0,sy=scale,sz=scale){
 world.props.push({type,x,y,z,a,scale,sy,sz})
}
function actor(type,x,y,z,a,travel){
 world.actors.push({type,x,y,z,a,travel,phase:rnd()*6.28})
}
function buildBlock(X,Z){
 const wild=Z===-50||X===50&&Z===50||rnd()<.095
 const block={x:X,z:Z,wild};world.blocks.push(block)
 for(let i=0;i<4;i++){
  const a=i*PI/2,s=sin(a),c=cos(a)
  const pt=(x,z)=>[X+c*x+s*z,Z-s*x+c*z]
  const place=(type,x,y,z,k=1,angle=0,sy=k,sz=k)=>{
   const [u,v]=pt(x,z);prop(type,u,y,v,k,a+angle,sy,sz)
  }
  for(let j=0;j<4;j++){
   const x=-27+18*j
   if(!wild){
    const [px,pz]=pt(x,30)
    let type=(rnd()<.42&&j!==0||j===3&&i===0)?'tower':'arcade'
    let district=Math.abs((X-50)/100*7+(Z-50)/100*11+i*2+j*3)%11
    if(district===2||district===5)type='shrine'
    else if(district===0||district===8)type='gardenhub'
    if(X===-50&&Z===50&&i===1)type=['arcade','arcade','shrine','tower'][j]
    const h=type==='tower'?.77+rnd()*.62:.92+rnd()*.23
    const house={type,x:px,z:pz,y:.17,a,scale:1,sy:h,sz:1,label:floor(rnd()*labels.length)}
    world.houses.push(house)
    if(rnd()<.68&&type!=='shrine')place('vine',x+2,(type==='tower'?14:9.35)*h,36.7,1.55)
    if(type==='tower'||type==='arcade'){
     const tier=type==='arcade'?5.25:16.96
     place('garden',x-2.8,tier*h+.2,35.98,1.22)
    }
    if(j===1||j===2)place('kiosk',x-4.8,.18,37,1)
   }
   if((j+i)%2===0||wild)place(rnd()<.31?'sakura':'tree',x+4,.18,wild?36:38,.61+rnd()*.32,rnd()*2)
   if(j===0||j===2)place('lamp',x-2,.18,39.35)
   for(let k=0;k<(wild?4:2);k++)place('garden',x+k*4-5,.17,39,.72+rnd()*.46)
   const [u,v]=pt(x+2,37.6)
   if(rnd()<.44)actor(wild?'deer':rnd()<.32?'robot':'walker',u,.18,v,a+PI/2,5+rnd()*2)
  }
  const [x,z]=pt(0,39.94);world.rails.push({x,z,a,wild})
 }
 if(wild){
  if(X===50&&Z===50){
   prop('karst',51,-3,31,.37,1,.31,.27)
   prop('karst',34,-4,26,.29,2,.22,.19)
   world.falls.push({x:36,y:21,z:34,w:9,h:23,a:0})
   world.falls.push({x:45,y:28,z:37,w:5,h:30,a:0})
   for(let i=0;i<16;i++)prop(i%3?'tree':'sakura',21+rnd()*42,0,57+rnd()*18,.72+rnd()*.58,rnd()*6)
   actor('deer',15,.2,44,0,4)
  }else{
   prop('karst',X+6,-3,Z-7,.48,rnd()*6,.3+rnd()*.54,.45)
   world.falls.push({x:X+3,y:28,z:Z+12,w:13,h:31,a:0})
  }
 }
}
for(let X=-350;X<400;X+=100)for(let Z=-350;Z<400;Z+=100)buildBlock(X,Z)
// Forty metres of clear channel on either side of the river line.
for(let x=-437.5;x<450;x+=25)prop('track',x,11,-86)
for(let x=-350;x<400;x+=100)for(let side of [-1,1])prop('pier',x+side*25,0,-86)
export function train(time,i){
 return {x:(time*21+415)%1010-505-i*23.85,y:world.tokyo?10.65:11.05,z:world.tokyo?-87:-86,a:0,type:'train'}
}
for(let j=0;j<26;j++){
 let a=j/26*2*PI
 prop('karst',cos(a)*555,-6,sin(a)*555,1.75,a,.7+rnd()*1.5,1.55)
}
for(let j=0;j<12;j++)actor('heron',-22+j*6,8+rnd()*5,5+rnd()*24,PI*.5,55)
// Forest side of the bridge has an inspection robot, with pedestrian traffic
// concentrated around the market entrance across the road.
for(const p of world.actors){
 if(p.type==='deer'&&p.x>10&&p.x<14&&p.z>50&&p.z<74){p.z=60;p.travel=2.7;p.phase=.08}
 if(p.type==='deer'&&p.x===15)p.x=12.6
}
world.actors.push({type:'robot',x:-11.45,y:.175,z:64,a:0,phase:.27,travel:4.6},
 {type:'walker',x:-11.42,y:.175,z:56,a:0,phase:1.6,travel:3.8},
 {type:'walker',x:-12.52,y:.175,z:54,a:0,phase:.61,travel:4.1})
export function animateActor(p,time){
 let bird=p.type==='heron',t=p.phase+time*(bird?.16:.22),k=sin(t)*p.travel
 return {x:p.x+sin(p.a)*k,y:p.y+(bird?.7*sin(t*3):.022*cos(t*31)),z:p.z+cos(p.a)*k,
  a:p.a+(cos(t)<0?PI:0),stride:sin(p.phase+time*(bird?4.2:6.2))}
}
export function dragon(time){
 const a=time*.102
 return {x:14+79*sin(a),y:22+4*sin(time*.52)+34*(1-cos(a))*.5,z:-38+17*cos(a),angle:a}
}
export function makeTraffic(){
 const cars=[]
 function add(x,z,dir,rival=false){
  const p={position:{x,y:0,z},rotation:{y:dir},visible:rival?false:true}
  cars.push({p,rival,dir,index:0,speed:8+rnd()*7,color:floor(rnd()*4)})
 }
 for(let i=-4;i<=4;i++)for(let j=0;j<8;j++){
  const d=j%2?1:-1,z=-380+100*j+25*rnd(),x=i*100-d*7
  if(i!==0||z<0||z>100)add(x,z,d===1?0:PI)
  add(z,-x,d===1?PI/2:-PI/2)
 }
 add(2.5,-22,PI);add(-7,33,0);add(-7,71,0,true)
 return cars
}
// Compose the chase view around the rear axle, also on tall screens.
export function camera(s,aspect){
 const tall=max(0,1-aspect)
 const fov=(s.near?55:59)+abs(s.v)*.24+8*tall
 const lens=.5/Math.tan(fov*PI/360)
 const gap=max((s.near?5.55:7.08)+abs(s.v)*.018,2.42+2.5*lens/(.72*aspect))
 const height=(s.near?1.64:2.32)+.235*max(0,gap-7.3)+s.bounce*.34
 let a=s.viewYaw
 // Keep the chase camera out of the buildings when reversing up to the curb.
 const offset=(x)=>abs(x-Math.round(x/100)*100)
 const inside=(a,d)=>min(offset(s.pos.x+sin(a)*d),offset(s.pos.z+cos(a)*d))>11.85
 let lift=0
 if(inside(a,gap)){
  const x=s.pos.x+sin(a)*gap,z=s.pos.z+cos(a)*gap
  lift=min(2.55,gap*.36,(min(offset(x),offset(z))-11.85)*.9)
 }
 const y=height+lift,pitch=Math.atan2(y-(s.near?.86:1.19),gap+6)+lift*.053
 return {x:s.pos.x+sin(a)*gap,z:s.pos.z+cos(a)*gap,y,a,gap,pitch,fov,lens}
}

const ryusen=world
let tokyo
export function chooseDistrict(day){
 if(day)tokyo??=buildTokyo(randomStream(14567))
 world=day?tokyo:ryusen
}
