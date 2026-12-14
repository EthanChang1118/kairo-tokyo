// River and cascades. A single periodic field drives three different length
// scales, so the moving foam and wind ripples don't require a second camera.
import * as T from 'three/webgpu'
import {cameraPosition,positionWorld,texture,uniform,vec2,vec3,uv,smoothstep,mix,float} from 'three/tsl'
import {randomStream} from './world.js'

function flowField(random){
 const size=256
 const data=new Uint8Array(size*size*4)
 const values=Float32Array.from({length:16384},random)
 function sample(x,y,n){
  const i=Math.floor(x),j=Math.floor(y)
  const a=i%n,b=(i+1)%n,c=j%n*128,d=(j+1)%n*128
  let u=x-i,v=y-j
  u*=u*(3-2*u);v*=v*(3-2*v)
  return (values[a+c]*(1-u)+values[b+c]*u)*(1-v)+(values[a+d]*(1-u)+values[b+d]*u)*v
 }
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){
  const i=4*(x+y*size)
  let f=0,g=0
  for(let n=8,amp=.47;n<=128;n*=2,amp*=.565){
   let a=x*n/size,b=y*n/size
   f+=amp*sample(a,b,n)
   g+=amp*sample(b+4,a+6,n)
  }
  data[i]=255*f
  data[i+1]=255*g
  data[i+2]=255*sample(x*.25,y*.25,64)
  data[i+3]=255
 }
 const field=new T.DataTexture(data,size,size)
 field.wrapS=field.wrapT=T.RepeatWrapping
 field.magFilter=T.LinearFilter
 field.minFilter=T.LinearMipmapLinearFilter
 field.generateMipmaps=true
 field.needsUpdate=true
 return field
}

function riverMaterial(field,t){
 const mat=new T.MeshBasicNodeMaterial()
 const p=positionWorld.xz
 const swell=texture(field,p.mul(vec2(.033,.105)).add(vec2(t.mul(.025),t.mul(.049))))
 const ripple=texture(field,p.mul(vec2(.095,.203)).add(vec2(t.mul(-.044),t.mul(.06))).add(swell.rg.mul(.021)))
 const normalXZ=swell.rg.add(ripple.rg).sub(1).mul(.47)
 const normal=vec3(normalXZ.x,1,normalXZ.y).normalize()
 const eye=cameraPosition.sub(positionWorld).normalize()
 const fresnel=float(1).sub(normal.dot(eye).abs()).pow(4)
 const sky=vec3(.072,.214,.334).add(vec3(.125,.234,.105).mul(ripple.g))
 const lagoon=vec3(.002,.078,.12).add(vec3(.003,.37,.285).mul(swell.r.pow(2)))
 const surface=mix(lagoon,sky,fresnel.mul(.87))
 // Two independent travelling wave fronts catch the light at their crests.
 const caustics=smoothstep(1.27,1.58,ripple.g.add(swell.b))
 const specular=normal.dot(eye.add(vec3(-.49,.3,-.82)).normalize()).saturate().pow(76)
 mat.colorNode=surface.add(vec3(.52,1,.89).mul(caustics.mul(.61).add(specular.mul(1.2))))
 return mat
}

function cascadeMaterial(field,t){
 const mat=new T.MeshBasicNodeMaterial({side:T.DoubleSide,transparent:true,depthWrite:false,forceSinglePass:true})
 const s=uv().x,h=uv().y
 const bank=s.sub(.5).abs().mul(2)
 const eddies=texture(field,vec2(s.mul(1.03),h.mul(1.39).sub(t.mul(.52))))
 const run=s.add(eddies.g.sub(.5).mul(h.mul(.038).add(.011)))
 const ribbon=texture(field,vec2(run.mul(1.47),h.mul(.18).sub(t.mul(.072))))
 const lace=texture(field,vec2(run.mul(2.21),h.mul(.95).sub(t.mul(.413))))
 const churn=smoothstep(.73,1,h.add(eddies.g.sub(.46).mul(.26)))
 const light=smoothstep(.29,.72,ribbon.r.mul(.5).add(lace.r.mul(.28)).add(eddies.b.mul(.22)))
 const froth=light.mul(.85).add(churn.mul(.47)).add(smoothstep(.74,.94,lace.b).mul(.17)).saturate()
 const core=mix(vec3(.015,.45,.58),vec3(.8,1,1),froth)
 const edge=float(1).sub(smoothstep(.77,1.13,bank.add(ribbon.g.sub(.5).mul(.35))))
 mat.colorNode=core.add(vec3(.1,.15,.18).mul(eddies.g))
 mat.opacityNode=edge.mul(smoothstep(.21,.56,ribbon.r).mul(.71).add(.25))
 return mat
}

// UV.y is the elapsed fraction of travel time. Gravity then gives the flow
// its parabolic profile and accelerates the texture vertically near the pool.
function curtain(w,h,landing,offset){
 const sheet=new T.PlaneGeometry(1,1,32,16)
 const pos=sheet.attributes.position,tex=sheet.attributes.uv
 for(let i=0;i<pos.count;i++){
  const u=tex.getX(i),v=1-tex.getY(i)
  const bend=Math.sin(22*u+offset)*.36+Math.cos(10*u+offset)*.24
  const width=w*(.91+.27*v*v)
  pos.setXYZ(i,(u-.5)*width+v*bend,-h*v*v+.17*bend,landing*v-6.5*(1-v)**4+bend)
  tex.setY(i,v)
 }
 sheet.computeVertexNormals()
 return sheet
}

function poolMaterial(field,t){
 const mat=new T.MeshBasicNodeMaterial({transparent:true,depthWrite:false})
 const p=uv().sub(.5).mul(2)
 const foam=texture(field,p.mul(.75).add(vec2(t.mul(.05),t.mul(.17))))
 const r=p.length().add(foam.g.sub(.5).mul(.33))
 const swell=r.mul(27).sub(t.mul(5.3)).sin().mul(.5).add(.5)
 mat.colorNode=mix(vec3(.012,.66,.77),vec3(.92,1,1),foam.r.mul(swell).add(.25))
 mat.opacityNode=float(1).sub(smoothstep(.18,.93,r)).mul(.6).add(swell.pow(5).mul(.7)).mul(float(1).sub(smoothstep(.72,.99,r)))
 return mat
}

function mistMap(field){
 const size=128,data=new Uint8Array(size*size*4)
 for(let j=0;j<size;j++)for(let i=0;i<size;i++){
  const a=4*(j*size+i)
  const r=Math.hypot(i-63.5,j-63.5)/64
  const noise=field.image.data[4*(j*256+i)]/255
  data[a]=data[a+1]=data[a+2]=255
  data[a+3]=Math.min(255,Math.max(0,1-r*r)**3*(.22+noise)*250)
 }
 const map=new T.DataTexture(data,size,size)
 map.magFilter=map.minFilter=T.LinearFilter
 map.needsUpdate=true
 return map
}

export function makeWater(scene,world){
 const random=randomStream(19071)
 const field=flowField(random),time=uniform(0)
 const river=new T.Mesh(new T.PlaneGeometry(1000,1000),riverMaterial(field,time))
 river.rotation.x=-Math.PI/2
 river.position.y=-2
 scene.add(river)
 const silk=cascadeMaterial(field,time),pool=poolMaterial(field,time)
 const mist=new T.SpriteMaterial({map:mistMap(field),color:0xb1faff,transparent:true,opacity:.37,depthWrite:false})
 const drops=new T.LineBasicMaterial({color:0xbbfdff,transparent:true,opacity:.63,depthWrite:false})
 const basin=new T.PlaneGeometry(1,1)
 const systems=world.falls.map(({x,y,z,w,h,a})=>{
  const group=new T.Group()
  const landing=Math.sqrt(2*h/9.81)*2.65
  group.position.set(x,y,z)
  group.rotation.y=a
  group.add(new T.Mesh(curtain(w,h,landing,x),silk))
  const ripples=new T.Mesh(basin,pool)
  ripples.rotation.x=-Math.PI/2
  ripples.position.set(0,-y-1.93,landing+.61)
  ripples.scale.set(w*2.5,11,1)
  group.add(ripples)
  const vapor=Array.from({length:7},(_,i)=>{
   const cloud=new T.Sprite(mist)
   cloud.renderOrder=1
   group.add(cloud)
   return {cloud,size:4+random()*4,phase:random()*6.28,u:(i/6-.5)*w}
  })
  const splashes=Array.from({length:80},()=>({
   x:(random()-.5)*w*1.1,z:landing+(random()-.5)*1.7,
   phase:random(),dx:(random()-.5)*4,dz:random()*4.1,life:.61+random()*.88
  }))
  const geometry=new T.BufferGeometry()
  const points=new T.BufferAttribute(new Float32Array(splashes.length*6),3).setUsage(T.DynamicDrawUsage)
  geometry.setAttribute('position',points)
  geometry.boundingSphere=new T.Sphere(new T.Vector3(0,-y,landing),w+7)
  const spray=new T.LineSegments(geometry,drops)
  spray.renderOrder=2
  group.add(spray)
  scene.add(group)
  return {group,x,y,z,landing,vapor,spray,splashes,points}
 })
 return (seconds,cameraPosition)=>{
  time.value=seconds
  for(const {group,x,y,z,landing,vapor,spray,splashes,points} of systems){
   const d2=(x-cameraPosition.x)**2+(z-cameraPosition.z)**2
   group.visible=d2<210**2
   if(!group.visible)continue
   for(const {cloud,size,phase,u} of vapor){
    const t=seconds*.79+phase
    cloud.position.set(u+.57*Math.cos(t),-y-.49+Math.sin(t),landing+1+Math.cos(t*.71))
    const span=size*(1+.18*Math.sin(t))
    cloud.scale.set(span*1.15,span,1)
   }
   spray.visible=d2<92**2
   if(!spray.visible)continue
   for(let i=0;i<splashes.length;i++){
    const p=splashes[i]
    const t=(seconds+p.phase*p.life)%p.life
    for(let j=0;j<2;j++){
     const s=t+j*.029
     points.setXYZ(2*i+j,p.x+p.dx*s,-y-1.87+4.905*s*(p.life-s),p.z+p.dz*s)
    }
   }
   points.needsUpdate=true
  }
 }
}
