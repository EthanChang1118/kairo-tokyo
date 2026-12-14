import {sin,cos,abs,min,max,screen,gradient,route,spawn} from './world.js'
const tracks=Array.from({length:130},()=>({time:-10}))
let head=0,lastMark=0
export function advanceEffects(s,dt){
 const c=cos(s.yaw),a=sin(s.yaw)
 s.tracks=tracks
 const slip=min(1,s.drift/9+(s.keys.s&&s.v>7?.6:0))
 if(slip>.05&&abs(s.distance-lastMark)>.28){
  const len=min(2.9,abs(s.distance-lastMark)+.14)
  lastMark=s.distance
  for(let side of [-.935,.935]){
   const offset=1.39+len/2
   const mark=tracks[head++%tracks.length]
   Object.assign(mark,{x:s.pos.x+side*c+a*offset,z:s.pos.z-side*a+c*offset,a:s.yaw,len,time:s.clock,opacity:.62*slip})
  }
 }

}
export function checkpoint(s){
 const [x,z]=route[s.cp],[px,pz]=s.cp?route[s.cp-1]:[spawn.x,spawn.z]
 return {x,z,a:Math.atan2(px-x,pz-z),last:s.cp===route.length-1}
}
export function beacon(){
 const c=screen(128,512),g=c.getContext('2d')
 g.fillStyle=gradient(g,0,512,'#faffec00','#ceff6c77','#c9ff55ef');g.fillRect(0,0,128,512)
 for(let i=0;i<3;i++){
  g.beginPath();g.moveTo(8,356-64*i);g.lineTo(64,322-64*i);g.lineTo(120,356-64*i)
  g.lineWidth=18;g.strokeStyle='#172635';g.stroke()
 }
 g.fillStyle='#efffc6';g.fillRect(60,0,8,170);g.fillRect(0,482,128,8)
 return c
}
