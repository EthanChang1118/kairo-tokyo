import * as T from 'three/webgpu'
import {texture, vec2, vec3, uniform, positionWorld, smoothstep, step, mix} from 'three/tsl'
import {randomStream, world} from './world.js'

// All maps store linear data. Mip filtering removes sub-pixel gravel and
// drain slats at the shallow angles of the driving camera.
function field(bytes,w,h,format=T.RedFormat,repeat=true){
 const t=new T.DataTexture(bytes,w,h,format)
 if(repeat)t.wrapS=t.wrapT=T.RepeatWrapping
 t.magFilter=T.LinearFilter
 t.minFilter=T.LinearMipmapLinearFilter
 t.generateMipmaps=true
 t.needsUpdate=true
 return t
}

function aggregate(){
 const size=512,rand=randomStream(73157)
 const bytes=new Uint8ClampedArray(size*size*4)
 const lattice=Float32Array.from({length:size*size},rand)
 function noise(x,y,n){
  const a=x/n,b=y/n,u=a|0,v=b|0,m=size/n-1
  let tx=a-u,ty=b-v
  tx*=tx*(3-2*tx);ty*=ty*(3-2*ty)
  const l=u&m,r=(u+1)&m,top=size*(v&m),bottom=size*((v+1)&m)
  return (1-ty)*(lattice[l+top]*(1-tx)+lattice[r+top]*tx)+ty*(lattice[l+bottom]*(1-tx)+lattice[r+bottom]*tx)
 }
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){
  const i=4*(y*size+x)
  const stones=noise(x,y,2),grit=noise(x,y,4),fine=rand()
  const broad=.49*noise(x,y,128)+.26*noise(x,y,64)+.16*noise(x,y,32)+.09*noise(x,y,16)
  const pores=Math.max(0,.42-stones)*Math.max(0,.72-fine)
  // Patch tone, exposed chips, tar and warm mineral flecks.
  bytes[i]=128+(broad-.5)*303+(grit-.5)*27
  bytes[i+1]=130+(stones-.5)*129+(grit-.5)*69+(fine-.5)*142-pores*244
  bytes[i+2]=128+(grit-.5)*151+(stones-.5)*91
  bytes[i+3]=119+Math.max(0,stones-.56)*151+(fine-.5)*37
 }
 return field(new Uint8Array(bytes.buffer),size,size,T.RGBAFormat)
}

// One channel for an 80 m paving run. Wear is integrated here at load time,
// avoiding a separate shader evaluation for each wheel, joint and scuff.
function pavingRun(){
 const w=512,h=2048,rand=randomStream(39025)
 const pixels=new Uint8ClampedArray(w*h)
 const ppm=w/20
 const columns=Float32Array.from({length:w},()=>rand()-.5)
 const bands=Float32Array.from({length:h},(_,i)=>Math.sin(i*2*Math.PI/h))
 for(let x=0;x<w;x++){
  const d=Math.abs((x+.5)/ppm-10)
  const wheel=Math.abs(d-(d<4.75?2.375:6.625))-.835
  const shoulder=Math.max(0,(d-8.5)/1.5)
  const gutter=d>9.47?29:0
  const seam=Math.abs(d-9.47)<.031||Math.abs(d-4.61)<.023
  for(let y=0;y<h;y++){
   const a=bands[(y*3+x+371)&2047],b=bands[(y*7+682)&2047]
   const track=Math.max(0,1-Math.abs(wheel+a*.08+b*.041)/.52)
   const rubber=track*track*(23+8*a+13*columns[x])
   const abrasion=columns[x]*(5+2*b)+rand()*6-3
   const joint=seam?27+(rand()-.5)*19:0
   pixels[y*w+x]=145-rubber+abrasion-shoulder*22+gutter-joint
  }
 }
 // Repairs stop at utility trenches or the boundary of the lane.
 for(let j=0;j<14;j++){
  const edge=rand()*w|0,start=rand()*h|0
  const width=38+(rand()*97|0),length=21+(rand()*126|0)
  const tone=rand()<.7?-.063:.047
  for(let y=0;y<length;y++)for(let x=0;x<width&&edge+x<w;x++){
   const k=((start+y)%h)*w+edge+x
   const rim=x===0||x===width-1||y===0||y===length-1
   pixels[k]*=rim?.79+rand()*.12:1+tone
  }
 }
 for(let j=0;j<10;j++){
  const start=j%3===0?0:(rand()*w|0),end=Math.min(w,start+74+rand()*w)
  let y=rand()*h
  const slope=(rand()-.5)*.063
  for(let x=start;x<end;x++){
   y+=slope+(rand()-.5)*.41
   const k=(Math.floor(y)&2047)*w+x
   pixels[k]*=.48+rand()*.26
   pixels[(k+w)%pixels.length]*=.86
  }
 }
 // Narrow roadside drains cut into the lighter concrete channel.
 for(const side of [-1,1]){
  const at=side===1?w-13:1
  for(let n=0;n<5;n++){
   const start=(n*h/5+rand()*137+24)|0
   for(let y=0;y<23;y++)for(let x=0;x<12;x++){
    const edge=y===0||y===22||x===0||x===11
    const gap=x>1&&x<10&&x!==6&&y%3!==1
    pixels[(start+y)*w+at+x]=edge?55:gap?24:101+rand()*26
   }
  }
 }
 const map=field(new Uint8Array(pixels.buffer),w,h)
 map.wrapS=T.ClampToEdgeWrapping
 map.anisotropy=2
 return map
}

// Each world has its own projected shadow field. Project the building boxes
// along the daylight vector (-.366,.611,-.702) onto y=0 and soften their union.
const shadows=new WeakMap()
function bakeShade(city){
 const n=1024,scale=n/840,half=n/2
 const mask=new Uint8Array(n*n),tmp=new Uint8Array(n*n)
 const heights={office:32,tenement:30,retail:22,tower:35,arcade:21}
 for(const house of city.houses){
  const x=half+house.x*scale,z=half+house.z*scale
  const turned=Math.abs(Math.sin(house.a||0))>.5
  const side=8.75*(house.scale||1)*scale,depth=6*(house.sz||1)*scale
  const w=turned?depth:side,d=turned?side:depth
  const h=(heights[house.type]||19)*(house.sy||1)*scale
  const dx=.366/.611*h,dz=.702/.611*h
  const start=Math.max(0,Math.ceil(z-d)),end=Math.min(n-1,z+d+dz)
  for(let row=start;row<=end;row++){
   const left=x-w+dx*Math.max(0,(row-z-d)/dz)
   const right=x+w+dx*Math.min(1,(row-z+d)/dz)
   const a=Math.max(0,Math.ceil(left)),b=Math.min(n,Math.ceil(right))
   if(b>a)mask.fill(255,row*n+a,row*n+b)
  }
 }
 for(let i=1;i<mask.length-1;i++)tmp[i]=(mask[i-1]+2*mask[i]+mask[i+1])>>2
 for(let i=n;i<mask.length-n;i++)mask[i]=(tmp[i-n]+2*tmp[i]+tmp[i+n])>>2
 return field(mask,n,n,T.RedFormat,false)
}

// Use this on both the road and the paint above it so their shadows align.
export function pavementLight(p){
 let shade=shadows.get(world)
 if(!shade){
  shade=bakeShade(world)
  shadows.set(world,shade)
 }
 const shadow=texture(shade,p.mul(1/840).add(.5)).r
 return mix(vec3(1.03,1,.965),vec3(.51,.58,.72),shadow)
}

export function roadLayer(scene){
 const bed=aggregate(),wear=pavingRun(),bias=uniform(.2)
 const surface=new T.MeshBasicNodeMaterial()
 const p=positionWorld.xz
 const axis=p.mul(.01).round()
 const street=p.sub(axis.mul(100))
 const horizontal=step(street.y.abs(),street.x.abs())
 const across=mix(street.x,street.y,horizontal)
 // Shift each road's paving run, keeping its longitudinal texture continuous.
 const along=mix(p.y.add(axis.x.mul(23.71)),p.x.add(axis.y.mul(31.83)).add(8.61),horizontal)
 const visible=smoothstep(10,15,street.x.abs().max(street.y.abs()))
 const worn=texture(wear,vec2(across.mul(.05).add(.5),along.mul(.0125))).r
 const traffic=mix(1,worn.mul(255/145),visible)
 const large=texture(bed,p.mul(.0317))
 const small=texture(bed,p.mul(.322)).bias(bias)
 const tonal=large.r.sub(.5).mul(.24).add(large.b.sub(.5).mul(.18))
 const stone=small.g.sub(.5).mul(1.02).add(small.b.sub(.5).mul(.32))
 const shade=vec3(.123,.128,.139).mul(tonal.add(stone).add(1).max(.17))
 const mineral=vec3(.039,.015,-.012).mul(small.a.sub(.48))
 surface.colorNode=shade.add(mineral).mul(traffic).mul(pavementLight(p))

 const positions=[],indices=[]
 function plane(x,z,w,d){
  const n=positions.length/3
  positions.push(x-w/2,0,z-d/2,x-w/2,0,z+d/2,x+w/2,0,z+d/2,x+w/2,0,z-d/2)
  indices.push(n,n+1,n+2,n,n+2,n+3)
 }
 for(let i=-400;i<=400;i+=100){
  plane(i,0,20.1,820)
  for(let j=-350;j<=350;j+=100)plane(j,i,80,20.1)
 }
 const geo=new T.BufferGeometry()
 geo.setAttribute('position',new T.Float32BufferAttribute(positions,3))
 geo.setIndex(indices);geo.computeVertexNormals()
 scene.add(new T.Mesh(geo,surface))
 function setDetail(level){
  bias.value=[.65,.2,0,-.18][Math.min(3,Math.max(0,level|0))]
 }
 return {setDetail}
}
