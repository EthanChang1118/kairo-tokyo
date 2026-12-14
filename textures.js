import {screen,gradient,labels,shops,randomStream} from './world.js'
const signs=new Map()
export function sign(i,vertical){
 const key=i+(vertical?'V':'H')
 if(signs.has(key))return signs.get(key)
 const w=vertical?192:768,h=vertical?576:108,el=screen(w,h),g=el.getContext('2d')
 const bg=['#b50047','#072f72','#ca3916','#3c2081','#044d50','#af0253','#31106b','#007575'][i%8]
 const ink=['#fff4eb','#57ffff','#fff698','#ffa3e3','#72ffde','#fff6dc','#57faff','#fff'][i%8]
 g.fillStyle=gradient(g,0,h,bg,'#151332',bg);g.fillRect(0,0,w,h)
 g.lineWidth=5;g.fillStyle=g.strokeStyle=ink;g.strokeRect(6,6,w-12,h-12)
 g.textAlign='center';g.textBaseline='middle';g.font='900 '+(vertical?'130':'72')+'px sans-serif';g.shadowColor=ink;g.shadowBlur=12
 if(vertical){
  const text=labels[i].replace(/ /g,'')
  for(let j=0;j<text.length;j++)g.fillText(text[j],w/2,h*(j+.5)/text.length)
 }else g.fillText(shops[i%shops.length],w/2,h*.47)
 signs.set(key,el);return el
}
export function makePlate(){
 const el=screen(512,244),g=el.getContext('2d')
 g.fillStyle='#fcf6d9';g.fillRect(0,0,512,244);g.textAlign='center';g.fillStyle='#16352d';g.font='bold 55px sans-serif';g.fillText('品 川  ３３０',256,64);g.font='bold 148px Arial';g.fillText('86-07',281,211);g.font='bold 54px sans-serif';g.fillText('な',53,180)
 return el
}
export function halo(color){
 const el=screen(128,128),g=el.getContext('2d'),r=g.createRadialGradient(64,64,0,64,64,64)
 for(const [t,a] of [[0,'ff'],[.09,'9c'],[.24,'4d'],[.5,'13'],[1,'00']])r.addColorStop(t,color+a)
 g.fillStyle=r;g.fillRect(0,0,128,128);return el
}
export function asphalt(){
 const c=screen(512,512),g=c.getContext('2d'),d=g.createImageData(512,512),rnd=randomStream(871),a=d.data
 const field=Float32Array.from({length:65536},rnd)
 function noise(x,y,n){
  let fx=x/n,fy=y/n,X=fx|0,Y=fy|0,u=fx-X,v=fy-Y,mask=512/n-1
  const i=X+Y*256,j=((X+1)&mask)+Y*256,k=X+((Y+1)&mask)*256,l=((X+1)&mask)+((Y+1)&mask)*256
  return (field[i]*(1-u)+field[j]*u)*(1-v)+(field[k]*(1-u)+field[l]*u)*v
 }
 for(let i=0;i<512*512;i++){
  const x=i%512,y=i>>9,f=noise(x,y,64)*.36+noise(x,y,16)*.24+noise(x,y,8)*.14+noise(x,y,4)*.13+noise(x,y,2)*.13
  const n=rnd()-.5;a[i*4]=104+f*92+n*139;a[i*4+1]=126+n*232;a[i*4+2]=Math.max(26,(f-.31)*572);a[i*4+3]=255
 }
 g.putImageData(d,0,0);return c
}
