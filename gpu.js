import {checkpoint,beacon} from './effects.js'
import {trafficLight} from './traffic.js'
import * as T from 'three/webgpu'
import {finish} from './finishes.js'
import {panels,trafficModel,laneArrow} from './tokyo.js'
import {roadSign,storeSign} from './street.js'
import {roadLayer,pavementLight} from './road.js'
import {texture,uniform,vec3,positionWorld} from 'three/tsl'
import {world,PI,abs,min,max,sin,cos,hypot,dragon,train,animateActor,screen,wrap} from './world.js'
import {loadModels} from './models.js'
import {makeWater} from './water.js'
import {asphalt,halo,makePlate,sign} from './textures.js'
import views from './assets/images.js'
function map(image,srgb=true){
 const t=new T.CanvasTexture(image)
 if(srgb)t.colorSpace=T.SRGBColorSpace
 return t
}
function basic(color,params={}){return new T.MeshBasicMaterial({color,...params})}
function place(parent,obj,x,y,z,a=0){
 obj.position.set(x,y,z);obj.rotation.y=a;parent.add(obj);return obj
}
function mesh(parent,geometry,material,x=0,y=0,z=0,a=0){return place(parent,new T.Mesh(geometry,material),x,y,z,a)}
const rect=new T.PlaneGeometry(),box=new T.BoxGeometry()
function kerbs(scene){
 const geometry=new T.BufferGeometry(),coords=[],colors=[],ids=[]
 function add(x,y,z,w,h,d,color,a=0){
  const c=cos(a),s=sin(a),base=coords.length/3
  const p=box.attributes.position,ink=new T.Color(color)
  for(let i=0;i<p.count;i++){
   let u=p.getX(i)*w,v=p.getZ(i)*d;const tone=[.7,.6,1,.25,.9,.8][i>>2]
   coords.push(x+c*u+s*v,y+h*p.getY(i),z-s*u+c*v);colors.push(ink.r*tone,ink.g*tone,ink.b*tone)
  }
  for(const i of box.index.array)ids.push(base+i)
 }
 for(const b of world.blocks)if(!b.wild)add(b.x,-1.41,b.z,80,3.15,80,world.tokyo?0xa59f94:0x534f65)
 for(const {x,z,a,wild} of world.rails){
  const co=cos(a),si=sin(a)
  const B=(u,y,v,w,h,d,col)=>add(x+co*u+si*v,y,z-si*u+co*v,w,h,d,col,a)
  if(wild)B(0,-.62,-1.98,80,1.56,4.15,0x3b445a)
  B(0,.14,0,80,.17,.19,0xb6b0b9)
  B(0,.022,1.56,75,.018,.16,0xe3e0d8)
  if(co>.5||si>.5||abs(x)>380||abs(z)>380){
   for(const side of [-1,1])B(22.6*side,.022,10.06,30,.018,.15,0xe59d32)
   for(let j=-6;j<=6;j+=6)B(j,.022,10.06,3,.018,.15,0xe9e7df)
  }
  for(let i=-33;i<=33;i+=8.25)B(i,.022,5.31,3.85,.02,.15,0xe6e5de)
  B(36.6,.022,5.8,.36,.02,8.5,0xf5f2e9)
  for(let i=0;i<17;i++)B(38.9,.02,1.26+i*1.1,2.55,.018,.52,0xe4e3dd)
  B(0,.79,-.18,74,.09,.11,0xefeee4)
  B(0,.47,-.18,74,.08,.08,0xc9cec6)
  if(world.tokyo)B(0,.181,-.91,77,.016,.26,0xc7a859)
  for(let i=-36;i<37;i+=4){
   B(i,.48,-.18,.092,.72,.12,0xe1e2dd)
   if(i%12===0)B(i,.674,-.18,.108,.083,.135,0xf8a12b)
  }
  B(35.18,3,-.07,.18,6,.18,0x202f45);B(35.18,6,3.5,.09,.12,7.24,0x1b2337)
  B(35.2,5.71,6,.43,.61,2.26,0x16273b)
  for(let i=0;i<3;i++)B(34.96,5.72,5.31+i*.69,.1,.38,.38,0x302839)
 }
 if(world.tokyo){
  for(const {x,z,y,type,w,h,a} of world.signs){
   const b=sin(a),c=cos(a)
   if(type==='guide'){
    add(x-4.36*b,3.5,z-4.36*c,.17,7.05,.17,0x586269)
    for(const d of [-.48,.48])add(x-.85*b+.24*c,y+d,z-.85*c-.24*b,.09,.09,7.04,0x717b81,a)
    add(x+c*.09,y,z-b*.09,.104,h,w,0x8a9192,a)
    for(let j=-2;j<=2;j++)add(x+.18*c+j*b,y,z-.18*b+j*c,.058,h,.07,0xbfc3bd,a)
   }else if(type==='limit')add(x+c*.06,2,z-b*.06,.077,4,.077,0x6a7477)
  }
  // All lane arrows share the static kerb draw, including their cast shade.
  const arrows=[]
  for(const turn of [-1,1])arrows[turn]=laneArrow(turn).map(path=>{
   const vertices=path.map(q=>new T.Vector2(...q))
   return {path,tri:T.ShapeUtils.triangulateShape(vertices,[])}
  })
  for(const {x,z,a,turn} of world.paint){
   const b=sin(a),c=cos(a)
   for(const {path,tri} of arrows[turn]){
    const base=coords.length/3
    for(const [u,v] of path){coords.push(x+c*u+b*v,.02,z-b*u+c*v);colors.push(.82,.8,.74)}
    for(const [l,m,r] of tri)ids.push(base+l,base+r,base+m)
   }
  }
 }
 geometry.setAttribute('position',new T.Float32BufferAttribute(coords,3))
 geometry.setAttribute('color',new T.Float32BufferAttribute(colors,3));geometry.setIndex(ids);geometry.computeVertexNormals()
 // Vary the road paint and concrete albedo at both aggregate and slab scale.
 const noise=map(asphalt(),false);noise.wrapS=noise.wrapT=T.RepeatWrapping
 const concrete=new T.MeshBasicNodeMaterial({vertexColors:true})
 const p=positionWorld.xz.add(positionWorld.y.mul(.76))
 const stains=texture(noise,p.mul(.091)).b,granules=texture(noise,p.mul(.44)).r
 concrete.colorNode=vec3(granules.mul(.58).add(.46).add(stains.mul(.24))).mul(pavementLight(positionWorld.xz))
 mesh(scene,geometry,concrete)
}
// Pre-integrate a cross section through a dusty pool of street light. A
// vertical slice faces the camera and a second instance lights the kerb.
// Both batches share the lamps' culling and take only two draws together.
function lampMist(scene,lights,glowMap){
 const field=screen(128,192),c=field.getContext('2d'),pixels=c.createImageData(128,192)
 for(let y=0;y<192;y++)for(let x=0;x<128;x++){
  const u=(x-63.5)/64,h=(y+.5)/192
  const r=.052+h*.93,edge=max(0,1-u*u/(r*r))
  const d=4*(x+y*128)
  pixels.data[d]=pixels.data[d+1]=pixels.data[d+2]=255
  pixels.data[d+3]=255*edge**2.4*(1-h**3)/(1+9*h)
 }
 c.putImageData(pixels,0,0)
 const batch=image=>{
  const material=basic(0xffc98f,{map:image,depthWrite:false,blending:T.AdditiveBlending,transparent:true,fog:false})
  const obj=new T.InstancedMesh(rect,material,lights.length)
  obj.frustumCulled=false;obj.instanceMatrix.setUsage(T.DynamicDrawUsage);scene.add(obj);return obj
 }
 const haze=batch(map(field)),pool=batch(glowMap),transform=new T.Object3D()
 return (cam,level)=>{
  let n=0
  if(level>0)for(const light of lights){
   if(!light.visible)continue
   const {x,y,z}=light.position
   transform.position.set(x,y/2,z)
   transform.rotation.set(0,Math.atan2(cam.position.x-x,cam.position.z-z),0)
   transform.scale.set(10,y,1);transform.updateMatrix();haze.setMatrixAt(n,transform.matrix)
   transform.position.set(x,.041,z)
   transform.rotation.set(-PI/2,0,0);transform.scale.set(12.2,12.2,1)
   transform.updateMatrix();pool.setMatrixAt(n,transform.matrix);n++
  }
  haze.material.opacity=.19;pool.material.opacity=.1
  for(const batch of [haze,pool]){
   batch.count=n;batch.visible=n>0
   if(n)batch.instanceMatrix.needsUpdate=true
  }
 }
}
export async function createGPU(s,sky,forceWebGL,lost){
 const renderer=new T.WebGPURenderer({antialias:true,forceWebGL,colorBufferType:T.UnsignedByteType,alpha:false})
 await renderer.init()
 const name=renderer.backend.isWebGPUBackend?'WebGPU':'WebGL 2'
 const models=await loadModels(s.tokyo),scene=new T.Scene(),cam=new T.PerspectiveCamera(59,1,.11,1180)
 renderer.onDeviceLost=lost
 scene.fog=new T.FogExp2(s.tokyo?0xccd7df:0xb3889a,.0053)
 const time=uniform(0)
 const skyMap=map(sky);skyMap.repeat.x=-1;skyMap.offset.x=1
 const background=mesh(scene,new T.CylinderGeometry(743,743,1360,128,1,true),basic(0xffffff,{map:skyMap,side:T.BackSide,fog:false}))
 const {setDetail}=roadLayer(scene);kerbs(scene)
 const updateWater=s.tokyo?null:makeWater(scene,world)
 const rock=finish(time,'rock'),standard=finish(time),leaf=finish(time,'leaf'),paint=finish(time,'car'),draco=finish(time,'serpent')
 draco.fog=false
 const railCars=Array.from({length:4},()=>mesh(scene,models.train,paint))
 const serpent=s.tokyo?null:mesh(scene,models.dragon,draco)
 const player=place(scene,new T.Group(),0,0,0)
 const chassis=mesh(player,models.coupe,paint)
 const tag=mesh(chassis,rect,basic(0xffffff,{map:map(makePlate())}),0,.46,2.293);tag.scale.set(.457,.215,1)
 const wheels=s.wheel.map(({s,z})=>mesh(player,models.wheel,paint,s*.935,.354,z))
 const glowMap=map(halo('#ffffff'))
 function glow(parent,color,x,y,z,w,h,power=.7){
  const m=new T.Sprite(new T.SpriteMaterial({map:glowMap,color,transparent:true,depthWrite:false,opacity:power,blending:T.AdditiveBlending}))
  m.scale.set(w,h,1);return place(parent,m,x,y,z)
 }
 const stop=[]
 for(const k of [-1,1])for(const x of [.464,.795]){
  stop.push(glow(chassis,0xff1634,k*x,.697,2.31,1.18,1.07,.69))
  if(!s.tokyo)glow(chassis,0xff1332,k*x,.697,2.319,1.59,.14)
 }
 const shadow=basic(0x030720,{map:glowMap,transparent:true,opacity:.97,depthWrite:false})
 function ground(parent,m,x,z,w,d){
  const obj=mesh(parent,rect,m,x,.045,z);obj.scale.set(w,d,1);obj.rotation.x=-PI/2
 }
 ground(player,shadow,0,0,6.6,11.5);ground(player,shadow,0,0,5,10)
 const contact=screen(128,256),gc=contact.getContext('2d')
 gc.fillStyle='#050917';gc.filter='blur(7px)';gc.fillRect(19,28,90,200)
 const umbra=basic(0x121928,{map:map(contact),transparent:true,depthWrite:false,opacity:.78})
 ground(player,umbra,.32,.63,3.67,6.33)
 const driveMaterials=[[1,1,1],[1.5,.53,.52],[.55,.58,.77],[1.6,1.39,.92],[.25,1.25,2.7]].map(color=>finish(time,'car',vec3(...color)))
 const traffic=s.cars.map(car=>{
  const {color,rival}=car,type=trafficModel(s,car)
  const m=mesh(scene,models[type],type==='sedan'?driveMaterials[rival?4:color]:paint)
  ground(m,umbra,.22,.4,3.88,6.2)
  if(!s.tokyo)for(let side of [-1,1]){
   glow(m,0xff141b,side*.67,.65,2.38,1.44,.7)
   glow(m,0xe2ffff,side*.6,.65,-2.42,2.7,1.33)
  }
  return m
 })
 // Reuse a small set of articulated rigs for people in the camera's
 // neighbourhood. Distant blocks only store the walking parameters.
 const rigs=new Map()
 function newActor(p){
  const m=mesh(scene,models[p.type],standard)
  const bird=p.type==='heron',y=({heron:.08,deer:.78,walker:.91,clerk:.91,local:.91,robot:1.01})[p.type]
  const parts=[1,-1].map(d=>{
   const x=bird?.066*d:0,pivot=place(m,new T.Group(),x,y,0)
   mesh(pivot,models[p.type+(bird?'_wing':'_leg')+(d>0?'L':'R')],standard,-x,-y)
   return pivot
  })
  if(!bird)ground(m,shadow,0,0,2,1.4)
  if(p.type==='robot')glow(m,0x21ffff,0,1.88,.39,.85,.34,.67)
  return {m,bird,parts}
 }
 // Instancing keeps the number of draws bounded even with foliage, lightboxes and signs.
 const sets=[],dummy=new T.Object3D(),groups=new Map()
 function queue(key,geometry,material,entry,limit,lower=0){
  if(!groups.has(key))groups.set(key,{geometry,material,limit,lower,items:[]})
  dummy.position.set(entry.x,entry.y,entry.z);dummy.rotation.y=entry.a
  dummy.scale.set(entry.scale,entry.sy,entry.sz);dummy.updateMatrix()
  groups.get(key).items.push({...entry,matrix:dummy.matrix.clone()})
 }
 const facade={}
 await Promise.all((s.tokyo?['office','tenement','retail','tree']:['arcade','tower','shrine','gardenhub','tree','sakura','karst']).map(async key=>{
  const [bounds,src]=views[key],img=new Image();img.src='data:image/webp;base64,'+src;await img.decode()
  facade[key]={bounds,material:basic(0xffffff,{map:map(img),alphaTest:.42,side:T.DoubleSide})}
 }))
 const maps={}
 function lightbox(p,x,y,z,w,h,v,off=0){
  const key=(p.label+off)+(v?'V':'H')
  if(!maps[key])maps[key]=basic(0xffffff,{map:map(world.tokyo?storeSign(p.label+off,v):sign(p.label,v))})
  const c=cos(p.a),s=sin(p.a)
  queue(key,rect,maps[key],{x:p.x+x*c+z*s,y:p.y+y*p.sy,z:p.z+z*c-x*s,a:p.a,scale:w,sy:h*p.sy,sz:1},97)
 }
 if(s.tokyo)for(const p of world.signs){
  const key=p.type+p.variant
  if(!maps[key])maps[key]=basic(0xffffff,{map:map(roadSign(p)),alphaTest:.38})
  queue(key,rect,maps[key],{...p,a:p.a-PI/2,scale:p.w,sy:p.h,sz:1},110)
 }
 for(const p of [...world.props,...world.houses]){
  const {type}=p,house=!!panels[type]||type==='shrine'||type==='gardenhub',limit=({track:269,pier:207,karst:121,tree:50,sakura:50,vine:49,garden:36,lamp:100,kiosk:56})[type]||78
  queue(type,models[type],type==='karst'?rock:['tree','sakura','garden','vine'].includes(type)?leaf:standard,p,limit)
  if(panels[type])for(const values of panels[type])lightbox(p,...values)
  if(facade[type]){
   const {bounds:[l,b,r,t],material}=facade[type]
   queue(type+'LOD',rect,material,{...p,x:p.x+(house?sin(p.a)*6:0),z:p.z+(house?cos(p.a)*6:0),scale:p.scale*(r-l),sy:p.sy*(t-b),y:p.y+(b+t)*p.sy/2},type==='karst'?270:218,limit-(house?7:1))
  }
 }
 for(const [key,{geometry,material,items,limit,lower}] of groups){
  const obj=new T.InstancedMesh(geometry,material,items.length)
  obj.frustumCulled=false;obj.instanceMatrix.setUsage(T.DynamicDrawUsage);scene.add(obj)
  sets.push({obj,items,limit,lower,turn:lower>0&&!/^(office|tenement|retail|arcade|tower|shrine|gardenhub)/.test(key)})
 }
 const signalMaterials={red:basic(0xff1c38),amber:basic(0xffb05a),green:basic(0x3bffbe)}
 const signals=world.rails.map(({x,z,a})=>{
  const b=sin(a),t=cos(a)
  const lit=mesh(scene,box,signalMaterials.green,0,0,0,a)
  lit.scale.set(.125,.395,.391)
  return {lit,horizontal:abs(t)>.5,x:x+34.91*t,z:z-34.91*b,b,t}
 })
 const sunFlare=glow(scene,0xffab5d,0,0,0,66,48,.49)
 sunFlare.visible=!s.tokyo;sunFlare.material.fog=false
 const lights=s.tokyo?[]:world.props.filter(p=>p.type==='lamp').map(p=>glow(scene,0xffd799,p.x+1.91*sin(p.a),7.94,p.z+1.91*cos(p.a),4,4))
 const air=s.tokyo?null:lampMist(scene,lights,glowMap)
 const ads=world.houses.filter(p=>p.type==='tower'||p.type==='arcade').map(p=>{
  const t=p.type==='tower',dx=t?4.9:-6.55
  return glow(scene,t?0x28c5ff:0xff1870,p.x+dx*cos(p.a)+7.1*sin(p.a),(t?15:10.2)*p.sy,p.z-dx*sin(p.a)+7.1*cos(p.a),t?9:6,13,.37)
 })
 const gate=place(scene,new T.Group(),0,0,0)
 const banner=basic(0xffffff,{map:map(beacon()),transparent:true,side:T.DoubleSide,depthWrite:false})
 for(const side of [-1,1]){
  mesh(gate,rect,banner,side*9,3.52,0).scale.set(1.35,7.04,1)
  glow(gate,0xc7ff77,side*9,1.2,0,4,7,.84)
 }
 mesh(gate,box,basic(0xceff65,{transparent:true,opacity:.76}),0,.054,0).scale.set(18,.032,.23)
 const debris=new T.Group();scene.add(debris);debris.visible=false
 const tracks=Array.from({length:130},()=>{
  const m=mesh(debris,rect,basic(0x06141b,{transparent:true,depthWrite:false}))
  m.rotation.x=-PI/2;return m
 })
 let level=1
 function resize({width,height,level:detail}){
  level=detail;setDetail(level)
  cam.aspect=width/height;cam.updateProjectionMatrix()
  if(renderer.domElement.width!==width||renderer.domElement.height!==height)renderer.setSize(width,height,false)
 }
 function draw(s,view){
  const {pos,clock,weather}=s
  time.value=clock
  cam.position.set(view.x,view.y,view.z);cam.rotation.set(-view.pitch,view.a,0,'YXZ')
  cam.fov=view.fov;cam.updateProjectionMatrix()
  background.position.copy(cam.position);background.position.y+=200
  background.material.color.setScalar([1,.85,.65][weather])
  scene.fog.density=[.0048,.0063,.009][weather]
  player.position.copy(pos);player.rotation.y=s.yaw
  chassis.position.y=s.bounce;chassis.rotation.set(s.pitch,0,s.roll)
  stop.forEach(glow=>glow.material.opacity=s.keys.s||s.keys[' ']?1:s.tokyo?.05:.54)
  wheels.forEach((w,i)=>{
   const spring=s.wheel[i]
   w.rotation.set(-s.distance/.354*spring.s,(spring.z<0?s.steer*.42:0)+(spring.s<0?PI:0),0,'YXZ')
   w.position.y=.354+spring.travel
  })
  railCars.forEach((o,i)=>{const p=train(clock,i);o.position.set(p.x,p.y,p.z)})
  if(serpent){
   const beast=dragon(clock)
   serpent.position.set(beast.x,beast.y,beast.z);serpent.rotation.y=beast.angle
  }
  const cx=cos(view.a),sz=sin(view.a),slope=cam.aspect/(view.lens*2)
  const visible=(x,z,r=5)=>{
   const dx=x-view.x,dz=z-view.z,d=-dx*sz-dz*cx
   return d>-r&&abs(dx*cx-dz*sz)<(d+r)*slope+r
  }
  const behind=(x,z)=>{
   const dx=x-pos.x,dz=z-pos.z
   return abs(dx*cx-dz*sz)<2.65&&dx*sz+dz*cx>0&&dx*sz+dz*cx<view.gap+1
  }
  traffic.forEach((o,i)=>{
   const p=s.cars[i].p
   o.visible=p.visible&&visible(p.position.x,p.position.z)&&!behind(p.position.x,p.position.z)
   if(o.visible){o.position.copy(p.position);o.rotation.y=p.rotation.y}
  })
  for(const pool of rigs.values())pool.used=0
  for(const p of world.actors){
   if((p.x-pos.x)**2+(p.z-pos.z)**2>(75+p.travel)**2||!visible(p.x,p.z,p.travel+1))continue
   if(!rigs.has(p.type))rigs.set(p.type,{used:0,items:[]})
   const pool=rigs.get(p.type)
   if(pool.used===pool.items.length)pool.items.push(newActor(p))
   const {m,bird,parts}=pool.items[pool.used++]
   m.visible=true
   const {x,y,z,a,stride}=animateActor(p,clock)
   m.position.set(x,y,z);m.rotation.y=a
   const axis=bird?'z':'x'
   parts[0].rotation[axis]=stride*(bird?.65:.46);parts[1].rotation[axis]=-parts[0].rotation[axis]
  }
  for(const pool of rigs.values())for(let i=pool.used;i<pool.items.length;i++)pool.items[i].m.visible=false
  const scale=[.74,1,1.22,1.46][level]
  for(const {obj,items,limit,lower,turn} of sets){
   let count=0
   for(const p of items){
    const dx=p.x-pos.x,dz=p.z-pos.z,d2=dx*dx+dz*dz
    if(d2>(limit>300?limit:limit*scale)**2||d2<(lower*scale)**2||!visible(p.x,p.z,lower?max(13,p.scale*.6):14))continue
    if(d2<180&&behind(p.x,p.z))continue
    if(turn){
     dummy.position.set(p.x,p.y,p.z);dummy.rotation.y=view.a;dummy.scale.set(p.scale,p.sy,1);dummy.updateMatrix()
     obj.setMatrixAt(count++,dummy.matrix)
    }else obj.setMatrixAt(count++,p.matrix)
   }
   obj.count=count;obj.visible=count>0
   if(count)obj.instanceMatrix.needsUpdate=true
  }
  for(const {lit,x,z,b,t,horizontal} of signals){
   lit.visible=visible(x,z,8)&&hypot(x-view.x,z-view.z)<100
   if(!lit.visible)continue
   const lamp=trafficLight(clock,horizontal),side=lamp==='green'?5.31:lamp==='amber'?6:6.69
   lit.material=signalMaterials[lamp];lit.position.set(x+b*side,5.72,z+t*side)
  }
  sunFlare.position.set(view.x+18.1,view.y+11.2,view.z-120)
  for(const list of [lights,ads])for(const light of list)light.visible=light.position.distanceToSquared(cam.position)<78**2&&visible(light.position.x,light.position.z)
  air?.(cam,level);debris.visible=!!s.tracks;gate.visible=s.racing
  if(s.racing){
   const cp=checkpoint(s)
   gate.position.set(cp.x,0,cp.z);gate.rotation.y=cp.a;banner.opacity=.87+.12*sin(clock*5)
  }
  s.tracks?.forEach((p,i)=>{
   const t=clock-p.time,m=tracks[i];m.visible=t<4.5
   if(m.visible){
    m.scale.set(.255,p.len,1);m.rotation.set(-PI/2,p.a,0,'YXZ')
    m.position.set(p.x,.039,p.z);m.material.opacity=p.opacity*(1-t/4.5)
   }
  })
  updateWater?.(clock,cam.position)
  renderer.render(scene,cam)
 }
 return {canvas:renderer.domElement,name,draw,resize,dispose(){renderer.onDeviceLost=()=>{};renderer.dispose()}}
}
