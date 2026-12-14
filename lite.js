import {panels,trafficModel,laneArrow} from './tokyo.js'
import {roadSign,storeSign} from './street.js'
import {checkpoint,beacon} from './effects.js'
import {trafficLight} from './traffic.js'
import data from './assets/images.js'
import {screen,gradient,PI,abs,sin,cos,min,max,hypot,clamp,wrap,world,dragon,train,animateActor,randomStream} from './world.js'
import {sign,makePlate,halo,asphalt} from './textures.js'

// Project baked views of the Blender models through the same chase camera as the GPU path.
export async function createLite(s,sky){
 const canvas=screen(1,1),c=canvas.getContext('2d',{alpha:false,willReadFrequently:true}),g=c
 const db={},rnd=randomStream(192)
 await Promise.all(Object.entries(data).map(async ([key,[rect,src]])=>{
  if(s.tokyo&&/^(dragon|walker|heron|deer|robot|arcade|shrine|tower|garden|karst|vine|sakura)/.test(key))return
  if(!s.tokyo&&/^(local|clerk|van|taxi|office|retail|tenement)/.test(key))return
  const img=new Image();img.src='data:image/webp;base64,'+src;await img.decode()
  // Decode once. Repainting dozens of compressed WebPs in a software
  // compositor can otherwise cost more than an entire frame.
  const pixels=typeof createImageBitmap==='function'?await createImageBitmap(img).catch(()=>img):img
  db[key]={img:pixels,rect}
 }))
 // Cache filtered sizes for distant objects. Sampling a tiny part of a large
 // original each frame causes railings, roofs and leaves to flicker on turns.
 const mips=new WeakMap()
 function filtered(image,width){
  while(image.width>64&&image.width>width*2.35){
   let next=mips.get(image)
   if(!next){
    next=screen(Math.ceil(image.width/2),Math.ceil(image.height/2))
    next.getContext('2d',{willReadFrequently:true}).drawImage(image,0,0,next.width,next.height)
    mips.set(image,next)
   }
   image=next
  }
  return image
 }
 const banner=beacon()
 const plate=makePlate(),hot=halo('#ff0028'),ice=halo('#57eeff'),gold=halo('#ffe6c9'),shade=halo('#01030b')
 const grit=asphalt(),gc=grit.getContext('2d',{willReadFrequently:true}),pixels=gc.getImageData(0,0,512,512)
 // Pre-tint the dry crushed aggregate once. Its small luminance range
 // avoids distracting motion in the distance and on low-resolution displays.
 for(let i=0;i<pixels.data.length;i+=4){
  const v=102+(pixels.data[i]-150)*.28+(pixels.data[i+2]-108)*.17
  pixels.data[i]=v;pixels.data[i+1]=v+1;pixels.data[i+2]=v+3
 }
 gc.putImageData(pixels,0,0)
 const grain=c.createPattern(grit,'repeat')
 // A low flat umbra gives each sedan a distinct tyre contact patch.
 const contact=screen(256,96),shadow=contact.getContext('2d')
 shadow.scale(128,48)
 const penumbra=shadow.createRadialGradient(1,1,0,1,1,1)
 penumbra.addColorStop(0,'#10141ce0');penumbra.addColorStop(.53,'#0c1019c4')
 penumbra.addColorStop(.76,'#15192361');penumbra.addColorStop(1,'#10131c00')
 shadow.fillStyle=penumbra;shadow.fillRect(0,0,2,2)
 const stream=screen(132,512),flow=stream.getContext('2d',{willReadFrequently:true})
 for(let i=0;i<670;i++){
  flow.fillStyle=['#c5ffff40','#55ffff6a','#90d1dc72','#22868f7c','#ffffff88'][i%5]
  const x=4+rnd()*123,y=rnd()*512,h=rnd()*276
  flow.fillRect(x,y,1+rnd()*2,h);flow.fillRect(x,y-512,1,h)
 }
 const haze=halo('#ffb15a'),holo=halo('#ff1977')
 const facades={}
 function front(p,width){
  const {img:base,rect:[l,b,r,t]}=db[p.type]
  const img=filtered(base,width)
  if(!panels[p.type])return img
  const key=p.type+p.label+'@'+img.width+(s.tokyo?'/day':'/future')
  if(facades[key])return facades[key]
  // Only compose signs at the required size. Keep a bounded set of close-up
  // views so a long drive through the district does not retain every facade.
  if(Object.keys(facades).length>=24)delete facades[Object.keys(facades)[0]]
  const el=screen(img.width,img.height),f=el.getContext('2d',{willReadFrequently:true}),k=el.width/(r-l)
  f.drawImage(img,0,0)
  for(const [x,y,z,w,h,v,off=0] of panels[p.type]){
   const image=s.tokyo?storeSign(p.label+off,v):sign(p.label,v)
   f.drawImage(image,(x-l-w/2)*k,(t-y-h/2)*k,w*k,h*k)
  }
  return facades[key]=el
 }
 let W,H,F,mid,hz,cs,sn,cam,clock,level
 const resize=({width,height,level:detail})=>{
  const next=clamp(detail|0,0,3)
  if(W===width&&H===height&&level===next)return
  W=canvas.width=width;H=canvas.height=height;level=next
 }
 function pt(x,z){
  const dx=x-cam.x,dz=z-cam.z
  return [dx*cs-dz*sn,-dx*sn-dz*cs]
 }
 function stamp(ctx,img,x,y,w,h,opacity=1){
  const a=ctx.globalAlpha;ctx.globalAlpha=a*opacity;ctx.drawImage(img,x-w/2,y-h/2,w,h);ctx.globalAlpha=a
 }
 function plane(ctx,x,z,w,d,y,color,a=0){
  const [u,v]=pt(x,z),co=cos(a-cam.a),si=sin(a-cam.a)
  // Reject invisible paint before allocating corners or issuing canvas paths.
  const far=v+(abs(si)*w+abs(co)*d)*.5
  if(far<=.35||abs(u)>far*mid/F+(abs(co)*w+abs(si)*d)*.5)return
  const points=[]
  for(let i=0;i<4;i++){
   const U=i<2?-w/2:w/2,V=i===0||i===3?-d/2:d/2
   points.push([u+co*U+si*V,v+si*U-co*V])
  }
  ctx.beginPath()
  for(let i=0;i<4;i++){
   const [X,D]=points[i],[x1,d1]=points[(i+1)%4]
   if(D>.35)ctx.lineTo(mid+F*X/D,hz+F*(cam.y-y)/D)
   if((D>.35)!==(d1>.35))ctx.lineTo(mid+F*(X+(x1-X)*(.35-D)/(d1-D))/.35,hz+F*(cam.y-y)/.35)
  }
  ctx.closePath();ctx.fillStyle=color;ctx.fill()
 }
 function wall(p,a,offset,width,side){
  const b=sin(a),t=cos(a),[x,d]=pt(p.x+b*offset,p.z+t*offset)
  const U=cos(a-cam.a),V=sin(a-cam.a),left=x-U*width/2,right=x+U*width/2
  const dl=d-V*width/2,dr=d+V*width/2
  if(max(dl,dr)<1||right*dl-left*dr<=0)return
  const bounds=db[p.type].rect
  const sy=(cam.y-.17-bounds[3]*p.sy)*F,ht=(bounds[3]-bounds[1])*p.sy*F
  const x1=mid+left*F/max(1,dl),x2=mid+right*F/max(1,dr)
  if(x2<0||x1>W)return
  // Reciprocal depth, not depth, varies linearly along the screen.
  const from=max(0,x1),to=min(W,x2)
  if(from>=to||min(dl,dr)<=0)return
  const projected=width*F/min(dl,dr)
  const img=side?filtered((db[p.type+'Side']||db[p.type]).img,projected):front(p,projected)
  const spacing=d<58?[4,3.1,2.5,2][level]:[15,13,8,6][level]
  const steps=abs(dl-dr)<.05?1:Math.ceil((to-from)/spacing)
  const dx=(to-from)/steps,range=x2-x1
  let l=(from-x1)/range,il=(1-l)/dl+l/dr,u=l/dr/il
  for(let i=0;i<steps;i++){
   const a=from+dx*i,x=(a+dx-x1)/range,ir=(1-x)/dl+x/dr,v=x/dr/ir,k=(il+ir)/2
   g.drawImage(img,u*img.width,0,max(.01,(v-u)*img.width),img.height,a,hz+sy*k,dx+.85,ht*k)
   il=ir;u=v
  }
 }
 function drawDragon(p){
  const {rect:[l,b,r,t]}=db.dragon
  const [u,d]=pt(p.x,p.z)
  const img=filtered(db.dragon.img,F*(r-l)/max(1,d))
  const angle=cam.a-p.angle
  const n=min([120,156,260,384][level],Math.ceil(F*.245)),ac=cos(angle),as=-sin(angle)
  for(let i=0;i<n;i++){
   const X=l+(r-l)*i/n,X2=X+(r-l)/n,z=d+X*as,z2=d+X2*as
   if(min(z,z2)<3)continue
   const x=mid+F*(u+ac*X)/z,x2=mid+F*(u+ac*X2)/z2
   if(max(x,x2)<0||min(x,x2)>W)continue
   const yy=hz+F*(cam.y-p.y-t+1.5*sin(X*.24+clock*2))/z
   g.drawImage(img,i/n*img.width,0,img.width/n,img.height,min(x,x2),yy,abs(x2-x)+.7,(t-b)*F/z)
  }
 }
 let cachedAtX=Infinity,cachedAtZ=Infinity,closeActors=[],closeRails=[],closePaint=[],closeSigns=[]
 function updateVicinity(){
  if(abs(cam.x-cachedAtX)+abs(cam.z-cachedAtZ)<18)return
  cachedAtX=cam.x;cachedAtZ=cam.z
  const near=(p,r)=>(p.x-cam.x)**2+(p.z-cam.z)**2<r*r
  closeActors=world.actors.filter(p=>near(p,93+p.travel))
  closeRails=world.rails.filter(p=>near(p,193))
  closePaint=world.paint?.filter(p=>near(p,163))||[]
  closeSigns=world.signs?.filter(p=>near(p,224))||[]
 }
 function environments(){
  const queue=[]
  const add=(p,type=p.type)=>{
   const dx=p.x-cam.x,dz=p.z-cam.z
   const u=dx*cs-dz*sn,d=-dx*sn-dz*cs
   const extra=type==='karst'?p.scale*60:type==='house'?15:type==='fall'?p.w:type==='garden'?2:5
   // Opaque blocks hide the next parallel avenue. Test a point inside the
   // approach to avoid splatting entire hidden shopfronts over the road.
   if(d+extra<1||d>260||abs(u)>(d+extra)*mid/F+extra)return
   if(s.tokyo&&d>17&&type!=='track'&&type!=='train'&&type!=='pier'){
    const reach=type==='house'?13:1
    const off=v=>abs(v-100*Math.round(v/100))
    for(let t=9;t<d-reach;t+=14){
     if(off(cam.x+dx*t/d)>15.3&&off(cam.z+dz*t/d)>15.3)return
    }
   }
   const range=type==='house'?201:type==='karst'?241:type==='garden'?49:type==='vine'?74:type==='track'||type==='train'?225:142
   if(d>range)return
   if(d>82&&(type==='kiosk'||type==='lamp'||type==='signal'))return
   if(type==='npc'&&d<cam.gap&&abs(u)<2.2)return
   if(d<cam.gap&&abs(u)<1.8&&type!=='actor')return
   // Sort a building by the far edge of its footprint. Its shopfront must
   // sit behind trees and pedestrians on its own pavement, even when their
   // centres fall on opposite sides of a depth bucket.
   queue.push({p,type,u,d,sort:d+(type==='house'?10.8:0)})
  }
  for(const p of world.houses)add(p,'house')
  for(const p of world.props)add(p)
  if(s.tokyo)for(const p of closeSigns)if(sin(p.a-cam.a)>.06)add(p,'streetSign')
  for(const p of world.falls)add(p,'fall')
  for(let i=0;i<4;i++)add(train(clock,i))
  for(const p of closeRails){
   const b=sin(p.a),t=cos(p.a)
   add({x:p.x+35.18*t+6*b,z:p.z-35.18*b+6*t,y:5.73,a:p.a,horizontal:abs(t)>.5},'signal')
  }
  for(const actor of closeActors){
   if((actor.x-cam.x)**2+(actor.z-cam.z)**2>(75+actor.travel)**2)continue
   add({...animateActor(actor,clock),type:actor.type},'actor')
  }
  for(const car of s.cars)if(car.p.visible)add({...car.p.position,a:car.p.rotation.y,rival:car.rival,model:trafficModel(s,car)},'npc')
  if(s.racing){
   const cp=checkpoint(s)
   for(let k of [-9,9])add({x:cp.x+cos(cp.a)*k,z:cp.z-sin(cp.a)*k,y:0},'gate')
  }
  if(!s.tokyo){const serpent=dragon(clock);queue.push({p:serpent,type:'dragon',d:pt(serpent.x,serpent.z)[1]})}
  queue.sort((a,b)=>(b.sort??b.d)-(a.sort??a.d))
  for(const {p,type,u,d} of queue){
   g.globalAlpha=clamp(1-(d/(type==='karst'?780:245))**1.48,.13,1)
   if(type==='dragon'){if(d>-60&&d<290){g.globalAlpha=clamp(1-max(0,d-100)/192,.04,1);drawDragon(p)}continue}
   if(type==='house'){
    if(d>96){
     const {img,rect:[l,b,r,t]}=db[p.type],k=F/d
     g.drawImage(filtered(img,(r-l)*k),mid+(u+l)*k,hz+(cam.y-t*p.sy)*k,(r-l)*k,(t-b)*p.sy*k)
     continue
    }
    wall(p,p.a,6,18.35,false)
    wall(p,p.a+PI,6,18.35,false)
    for(let side of [1,-1])wall(p,p.a+PI/2*side,9,12.3,true)
    if(!s.tokyo&&d<62&&['arcade','tower'].includes(p.type)){
     const tower=p.type==='tower',sx=tower?4.9:-6.55
     const [U,D]=pt(p.x+sx*cos(p.a)+sin(p.a)*6.86,p.z-sx*sin(p.a)+cos(p.a)*6.86)
     if(D>2)stamp(g,tower?ice:holo,mid+U*F/D,hz+(cam.y-(tower?15:10.2)*p.sy)*F/D,12*F/D,14*F/D,.55)
    }
    continue
   }
   if(d<1.2)continue
   const k=F/d,x=mid+k*u,y=hz+k*(cam.y-p.y)
   if(type==='gate'){
    g.drawImage(banner,x-.72*k,y-7*k,1.44*k,7*k)
    if(!s.tokyo)stamp(g,gold,x,y-1.4*k,4*k,7*k,.67)
    continue
   }
   if(type==='streetSign'){
    const w=p.w*k*abs(sin(p.a-cam.a)),h=p.h*k
    const pole=p.type==='guide'?4.36:0
    if(p.type!=='block'){
     const xx=x-pole*k*sin(p.a-cam.a)
     g.fillStyle='#52636b';g.fillRect(xx-.07*k,y-.2*h,max(1,k*.14),k*(p.y-.1)+h*.2)
     if(pole)for(let n of [-1,1])g.fillRect(xx,y+n*.18*h,x-xx,.09*k)
    }
    g.drawImage(roadSign(p),x-w/2,y-h/2,w,h)
    continue
   }
   if(type==='signal'){
    if(s.tokyo){
     const face=sin(p.a-cam.a)
     if(abs(face)<.23)continue
     const xx=x-6*face*k
     g.fillStyle='#59666c';g.fillRect(xx-.08*k,y-.28*k,max(1,k*.16),k*5.84)
     g.fillRect(xx,y-.34*k,6.8*face*k,.1*k)
     if(face<0){g.fillRect(x-1.14*k,y-.33*k,2.28*k,.66*k);continue}
    }
    const light=trafficLight(clock,p.horizontal),col={red:'#ff2645',green:'#13ffd6',amber:'#ffb935'}[light]
    const xx=x+k*(light==='green'?-.68:light==='red'?.68:0)
    g.fillStyle='#19203a';g.fillRect(x-1.14*k,y-.33*k,2.28*k,.66*k)
    g.fillStyle=col;g.beginPath();g.arc(xx,y,.2*k,0,PI*2);g.fill()
    if(!s.tokyo)stamp(g,light==='green'?ice:hot,xx,y,1.1*k,1.1*k)
    continue
   }
   if(type==='train'||type==='track'){
    const w=type==='track'?25.1:23.3,h=type==='track'?1.59:3.06
    const img=db[type].img,l=type==='track'?-.02:.02
    const n=abs(sn)<.02?1:[24,32,50,76][level]
    for(let i=0;i<n;i++){
     const a=w*(i/n-.5),b=a+w/n,D=d-a*sn,E=d-b*sn
     if(min(D,E)<.35)continue
     const x1=mid+F*(u+a*cs)/D,x2=mid+F*(u+b*cs)/E
     if(min(x1,x2)>W||max(x1,x2)<0)continue
     const top=hz+F*(cam.y-p.y-(type==='track'?0:h))/D
     g.drawImage(img,img.width*(.016+.968*i/n),img.height*(type==='track'?.167:.1),img.width*.968/n,img.height*(type==='track'?.666:.804),min(x1,x2),top,abs(x1-x2)+1,h*F/D+1)
    }
    continue
   }
   if(type==='fall'){
    const t=clock*1.16%1,w=p.w*k,h=(p.h-2.1)*k
    g.drawImage(stream,0,(1-t)*512,132,t*512,x-w/2,y,w,h*t)
    g.drawImage(stream,0,0,132,(1-t)*512,x-w/2,y+t*h,w,h*(1-t))
    stamp(g,ice,x,y+h*.7,w*2,h*1.1,.6)
    stamp(g,ice,x,y+h*.96,w*2.1,h*.26,.99)
    for(let j=0;j<7;j++)stamp(g,ice,x+w*.55*sin(j*441+clock*.65),y+h*.95,w,w*.78,.5)
    continue
   }
   let key=type,flip=false
   if(type==='karst'){
    const {img,rect:[l,b,r,t]}=db.karst
    const base=clamp((t+p.y/p.sy)/(t-b),.1,1)
    g.drawImage(img,0,0,img.width,img.height*base,x+l*k*p.scale,y-t*k*p.sy,(r-l)*k*p.scale,(t-b)*k*p.sy*base)
    continue
   }
   if(type==='actor'){key=p.type+Math.round(p.stride*2+2);flip=sin(p.a-cam.a)>0}
   if(type==='npc'){
    const a=wrap(p.a-cam.a)
    key=(p.model==='sedan'?'npc':p.model)+Math.round(abs(a)/PI*12);flip=a<0
    const length=abs(sin(a)),depth=clamp(4*cam.y/d,.25,1.5)
    stamp(g,contact,x,y-.018*k,(3.28+length*2.82)*k,(depth+.3)*k,.93)
    if(!s.tokyo&&p.rival)stamp(g,ice,x,y-.38*k,5*k,2*k,.68)
   }
   const {rect:[l,b,r,t]}=db[key],scale=k*(p.scale||1),ht=k*(p.sy||1)
   const img=filtered(db[key].img,(r-l)*scale)
   if(type==='tree'||type==='sakura'||type==='garden'||type==='actor'||type==='kiosk'){
    stamp(g,shade,x,y,scale*(type==='actor'?1.75:4.3),.45*scale,.9)
   }
   if(flip){g.save();g.translate(x,0);g.scale(-1,1);g.drawImage(img,l*scale,y-t*ht,(r-l)*scale,(t-b)*ht);g.restore()}
   else g.drawImage(img,x+l*scale,y-t*ht,(r-l)*scale,(t-b)*ht)
   if(!s.tokyo&&type==='lamp')stamp(g,gold,x,y-7.84*k,3*k,3*k)
   if(!s.tokyo&&type==='npc')for(let side of [-1,1])stamp(g,cos(p.a-cam.a)<0?ice:hot,x+side*.74*k,y-.68*k,1.6*k,1.02*k)
  }
  g.globalAlpha=1
 }
 function street(){
  const daylight=s.weather===0,overcast=s.weather===2
  const far=s.tokyo?'#adb3b8':'#888794'
  c.fillStyle=gradient(c,hz,H-hz,far,daylight?'#80817f':'#76787b',overcast?'#5f6369':'#696a6c','#5a5c60')
  c.fillRect(0,hz-1,W,H-hz+1)
  c.save()
  const offset=Math.round(s.distance*58)%512
  c.translate(0,offset)
  c.fillStyle=grain;c.globalAlpha=.38
  c.fillRect(0,hz-offset,W,H-hz)
  c.restore()
  for(const b of world.blocks){
   const [u,d]=pt(b.x,b.z)
   if(d < -60||d>250||abs(u)>max(0,d)*mid/F+100)continue
   if(!b.wild){
    // Offset silhouettes follow the building footprint, with less contrast
    // under a cloudy sky. Painting them first keeps the pavement legible.
    const depth=6.4+2.25*sin(b.z*.053+b.x*.022)
    plane(c,b.x+depth,b.z+depth*.62,78,78,.004,daylight?'#17274060':overcast?'#19243520':'#1a283a3d')
   }
   plane(c,b.x,b.z,80,80,.13,b.wild?'#216572':s.tokyo?'#a19f98':'#565164')
   if(b.wild){
    plane(c,b.x,b.z,74,74,.09,'#183e50')
    if(d<88)for(let i=0;i<18;i++)plane(c,b.x+sin(i*51)*29,b.z+cos(i*120)*35,4+3*sin(i*74+clock),.42,.14,'#55dfe045')
   }
  }
  for(let p of closeRails){
   let [u,d]=pt(p.x,p.z)
   if(d< -42||d>115||abs(u)>max(0,d+40)*mid/F+42)continue
   const a=p.a,ca=cos(a),sa=sin(a)
   const mark=(x,z,w,h,color,y=.026)=>plane(c,p.x+x*ca+z*sa,p.z-x*sa+z*ca,w,h,y,color,a)
   // The rail origin is 39.94 m from the centre of an 80 m block.
   // Paint a shared centre stripe from one side of the avenue only.
   const centre=10.06
   if(ca>.5||sa>.5||abs(p.x)>380||abs(p.z)>380){
    for(let side of [-1,1])mark(22.6*side,centre,30,.15,'#e9a137')
    for(let x=-6;x<=6;x+=6)mark(x,centre,3,.15,'#f1eee1e6')
   }
   if(d<85){
    for(const lane of [3.44,7.7])for(const side of [-1,1]){
     mark(0,lane+side*.82,73,.41,'#17222c18')
     if(level>1)mark(0,lane+side*.82,72,.22,'#191e2510')
    }
    mark(0,.3,79,.57,'#28344255')
    if(level>0)for(let j=-32;j<36;j+=16){
     mark(j,.34,.7,.38,'#40454c')
     mark(j,.34,.61,.26,'#262931')
     if(level>1&&d<53)for(let k=-2;k<=2;k++)mark(j+k*.11,.34,.037,.26,'#686967')
    }
   }
   mark(0,centre-8.5,75,.156,'#efede4e6')
   mark(0,.12,80,.18,'#64676a',.088)
   mark(0,-.04,80,.24,'#d4d1c9',.16)
   mark(0,-.46,80,.55,'#938e85',.135)
   mark(0,-.91,77,.25,'#c8a75f',.138)
   // Both horizontal guard rails and columns are painted steel.
   mark(0,-.18,74,.088,'#ced1cb',.47)
   mark(0,-.18,74,.104,'#faf9ef',.78)
   for(let i=-36;i<=36;i+=4){
    const [px,pz]=pt(p.x+ca*i-.18*sa,p.z-sa*i-.18*ca)
    if(pz<=1||abs(px)>=mid*pz/F)continue
    const z=F/pz,x=mid+px*z,top=hz+(cam.y-.79)*z
    c.fillStyle='#f0f1e9';c.fillRect(x,top,max(.8,.084*z),.65*z)
    if(i%12===0){c.fillStyle='#ed8e26';c.fillRect(x,top+z*.065,max(.8,.084*z),.085*z)}
   }
   for(let j=-33;j<=33;j+=8.25)mark(j,centre-4.75,3.85,.15,'#efeee6d9')
   if(d<92)for(let j=0;j<17;j++)mark(38.9,1.26+j*1.1,2.55,.52,'#edece2d9')
   mark(36.6,5.8,.36,8.5,'#f3f1e8e9')
  }
 }
 const arrows={1:laneArrow(1),'-1':laneArrow(-1)}
 function roadPaint(){
  if(!s.tokyo)return
  c.fillStyle='#eeede3de'
  c.beginPath()
  for(const p of closePaint){
   const [u,d]=pt(p.x,p.z)
   if(d<3||d>85||abs(u)>d*mid/F+3)continue
   const co=cos(p.a-cam.a),si=sin(p.a-cam.a)
   for(const path of arrows[p.turn]){
    let first=true
    for(const [a,b] of path){
     const k=F/(d+a*si-b*co)
     const x=mid+k*(u+co*a+si*b),y=hz+k*(cam.y-.028)
     if(first)c.moveTo(x,y);else c.lineTo(x,y)
     first=false
    }
    c.closePath()
   }
  }
  c.fill()
 }
 function roadFX(){
  if(s.racing){
   const cp=checkpoint(s);plane(c,cp.x,cp.z,18,.24,.04,'#ccff68cf',cp.a)
  }
  for(const p of s.tracks){
   const t=clock-p.time
   if(t<4.5){
    c.globalAlpha=p.opacity*(1-t/4.5)
    plane(c,p.x,p.z,.255,p.len,.039,'#081528',p.a)
   }
  }
  c.globalAlpha=1
 }
 function player(){
  const a=wrap(s.yaw-cam.a),k=min(W*.188,F/cam.gap)*(s.near?1.08:1)
  const idx=min(7,Math.round(abs(a)/.045)),{img,rect:[l,b,r,t]}=db['car'+idx]
  const bottom=hz+cam.y*F/(cam.gap-1.67)
  c.save();c.translate(mid,min(H*.856,bottom)-.92*k-s.bounce*k);c.rotate(-s.roll*.65)
  const shift=sin(a)*3.09
  stamp(c,contact,.12*k,.49*k,4.64*k,1.06*k,s.weather===0 ? .96 : .75)
  stamp(c,contact,shift*k,.612*k,3.95*k,.54*k)
  for(const side of [-1,1])stamp(c,contact,(shift+side*1.3)*k,.613*k,.99*k,.32*k)
  if(a<0)c.scale(-1,1)
  c.drawImage(filtered(img,(r-l)*k),l*k,-t*k,(r-l)*k,(t-b)*k)
  if(a<0)c.scale(-1,1)
  c.drawImage(plate,(shift-.323)*k,.149*k,.646*k,.31*k)
  if(s.tokyo&&!s.keys.s&&!s.keys[' ']){c.restore();return}
  c.globalCompositeOperation='lighter'
  for(const o of [-1.17,-.68,.68,1.17]){
   stamp(c,hot,(o+shift)*k,-.02*k,.98*k,.81*k,s.keys.s||s.keys[' ']?1:.46)
   if(!s.tokyo)stamp(c,hot,(o+shift)*k,-.02*k,1.8*k,.08*k,.66)
  }
  c.restore()
 }
 function draw(state,view){
  cam=view;clock=s.clock;cs=cos(cam.a);sn=sin(cam.a);F=H*cam.lens;mid=W/2;hz=Math.floor(H*.5-F*Math.tan(cam.pitch))
  const skyW=F*PI*2,skyH=F*1.85,origin=mid-skyW*(.5-wrap(cam.a)/(PI*2))
  // Only the visible part of the cylinder above the horizon needs resampling.
  const top=sky.height*(580/896-hz/skyH)
  for(const pos of [origin-skyW,origin,origin+skyW]){
   const left=max(0,pos),right=min(W,pos+skyW)
   if(right<=left)continue
   c.drawImage(sky,(left-pos)*sky.width/skyW,top,(right-left)*sky.width/skyW,
    hz*sky.height/skyH,left,0,right-left+.5,hz)
  }
  updateVicinity()
  street()
  roadPaint()
  roadFX()
  environments()
  if(!s.tokyo)stamp(c,haze,mid+F*wrap(cam.a+.151),hz-.078*F,F*.81,F*.58,.38)
  if(s.weather){c.fillStyle=s.weather===1?'#aec4d917':'#596e8144';c.fillRect(0,0,W,H)}
  player()
 }
 return {name:'輕量',canvas,resize,draw,dispose(){for(const v of Object.values(db))v.img.close?.()}}
}
