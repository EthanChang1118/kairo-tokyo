import * as T from 'three/webgpu'
import {manifest,payload} from './assets/models.js'
// Each local axis is independently quantized. Sharing vertices with the
// same normal and finish preserves crisp edges on the Blender models.
export async function loadModels(day){
 const compressed=Uint8Array.from(atob(payload),s=>s.charCodeAt(0))
 const stream=new Blob([compressed]).stream().pipeThrough(new DecompressionStream('deflate'))
 const buffer=await new Response(stream).arrayBuffer()
 const models={}
 for(const [name,{offset,v,n,min,span}] of Object.entries(manifest)){
  if(day&&/^(karst|dragon|sakura|vine|garden|robot|deer|heron|walker|shrine|arcade|tower)/.test(name))continue
  if(!day&&/^(clerk|local|office|retail|tenement|taxi|van)/.test(name))continue
  const pos=new Uint16Array(buffer,offset,v*3),normal=new Int8Array(buffer,offset+v*6,v*3)
  const finish=new Uint8Array(buffer,offset+v*9,v*5)
  const xyz=new Float32Array(v*3),dir=new Float32Array(v*3),paint=new Uint8Array(v*4),metal=new Float32Array(v)
  for(let i=0;i<v;i++){
   for(let j=0;j<3;j++){
    xyz[3*i+j]=min[j]+span[j]*pos[j*v+i]/65535
    dir[3*i+j]=normal[j*v+i]/127
    paint[4*i+j]=finish[j*v+i]
   }
   paint[4*i+3]=finish[3*v+i];metal[i]=finish[4*v+i]/255
  }
  const Index=v>65535?Uint32Array:Uint16Array
  const g=new T.BufferGeometry()
  g.setAttribute('position',new T.BufferAttribute(xyz,3))
  g.setAttribute('normal',new T.BufferAttribute(dir,3))
  g.setAttribute('finish',new T.BufferAttribute(paint,4,true))
  g.setAttribute('metal',new T.BufferAttribute(metal,1))
  g.setIndex(new T.BufferAttribute(new Index(buffer,offset+14*v,n),1))
  g.computeBoundingSphere()
  models[name]=g
 }
 return models
}
