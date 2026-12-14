import * as T from 'three/webgpu'
import {
  attribute, cameraPosition, float, mix, normalWorld, positionLocal,
  positionWorld, smoothstep, texture, vec2, vec3
} from 'three/tsl'
import { asphalt } from './textures.js'
import { randomStream, screen, world } from './world.js'

// These textures are shared by the traffic paints, train and player. Nothing
// in the environment approximation needs a second render of the street.
let grainMap, frontageMap
function grain(){
  if(!grainMap){
    grainMap = new T.CanvasTexture(asphalt())
    grainMap.wrapS = grainMap.wrapT = T.RepeatWrapping
  }
  return grainMap
}

// One 100 m city block, including a gap at each end for the intersection.
// The transparent area above each roof lets the sky through. Luminance is
// deliberately low except for light boxes and occupied rooms.
function frontage(){
  if(frontageMap) return frontageMap
  const img = screen(1024,512), g = img.getContext('2d'), rand = randomStream(53573)
  const fill = (x,y,w,h,colour)=>{
    g.fillStyle = colour
    g.fillRect(x,y,w,h)
  }
  function light(x,y,w,h,colour){
    g.shadowBlur = 8
    g.shadowColor = colour
    fill(x,y,w,h,colour)
    g.shadowBlur = 0
  }
  const colours = ['#ff628b','#47e8ff','#ff8d38','#80efff']
  for(let i=0;i<4;i++){
    const x = 146+i*183, y = [136,22,249,83][i]
    const tone = colours[i]
    fill(x,y,181,512-y,['#222841','#121a2b','#272038','#182a3c'][i])
    fill(x+6,y-14,84,14,'#192039')
    fill(x+41,y-49,2,36,'#243453')
    fill(x+2,y+3,176,2,'#806f91')
    fill(x+173,y,4,499-y,'#53667e')
    for(let row=y+9;row<448;row+=31){
      fill(x+4,row-3,167,1,'#635a74')
      for(let col=0;col<8;col++){
        const u=x+8+20*col
        const c=rand()<.56?'#17233b':rand()<.46?'#de9566':'#6baccc'
        fill(u,row,16,22,c)
        fill(u,row+4,16,2,'#111428')
        fill(u,row+17,16,5,'#07112c80')
      }
    }
    fill(x+4,447,170,65,'#171024')
    light(x+13,456,149,10,tone)
    for(let j=0;j<8;j++) fill(x+12+j*19,475,16,33,rand()<.46?'#f5b267':'#8b4556')
    const bx = x+(i%2?131:14), by=y+41
    light(bx,by,28,113,tone)
    for(let k=0;k<4;k++){
      fill(bx+5,by+10+k*25,17,13,'#fff4df')
      fill(bx+10,by+12+k*25,6,11,tone)
    }
    light(x+95,y+10,3,121,tone)
    fill(x+113,422,3,90,'#050f23')
    light(x+112,422,22,5,'#fff9db')
  }
  frontageMap = new T.CanvasTexture(img)
  frontageMap.colorSpace = T.SRGBColorSpace
  frontageMap.wrapS = T.RepeatWrapping
  return frontageMap
}

// Intersect the reflected ray with a pair of facades on the nearest street.
// UVs use the hit point in metres so signs glide over the car as it moves.
// Blending the two road axes at intersections avoids a discontinuous turn.
function wall(cross,along,dx,dz,dy,blur){
  const offset = cross.sub(cross.mul(.01).round().mul(100))
  const travel = float(13.5).sub(offset.mul(dx.sign())).max(.1).div(dx.abs().max(.035))
  const height = positionWorld.y.add(travel.mul(dy))
  const uv = vec2(along.add(travel.mul(dz)).mul(.01),height.mul(.02))
  const panel = texture(frontage(),uv).bias(blur)
  const coverage = smoothstep(8,13,offset.abs()).oneMinus()
    .mul(smoothstep(37,76,travel).oneMinus()).mul(smoothstep(-1,.7,height))
  return {radiance:panel.rgb.mul(2.55),weight:coverage.mul(panel.a)}
}

function skyLight(ray){
  if(world.tokyo){
    const high=smoothstep(.01,.84,ray.y)
    const cloud=texture(grain(),ray.xz.mul(.29).add(.21)).b
    const blue=mix(vec3(.71,.83,.95),vec3(.18,.48,.82),high)
    const light=mix(blue,vec3(.92,.96,1),smoothstep(.39,.72,cloud).mul(.61))
    return mix(vec3(.055,.068,.097),light,smoothstep(-.09,.12,ray.y))
  }
  // Dusk, with cool zenith, peach haze and a bright patch towards the sun.
  const sky = mix(vec3(.95,.49,.37),vec3(.119,.297,.53),smoothstep(.01,.52,ray.y))
  const cloud = texture(grain(),ray.xz.mul(.32).add(vec2(.62,.31))).b
  const high = mix(sky,vec3(.038,.116,.236),smoothstep(.42,.98,ray.y))
  const west = ray.dot(vec3(.147,.092,-.985)).saturate()
  const dusk = high.mul(cloud.mul(.57).add(.65))
    .add(vec3(.97,.54,.26).mul(west.pow(18)))
  return mix(vec3(.027,.032,.066),dusk,smoothstep(-.085,.135,ray.y))
}

function carCoat(base,albedo,metal,data,normal,eye,ndv){
  const r = normal.mul(normal.dot(eye).mul(2)).sub(eye)
  // The original Blender glass pair uses .52 and .53 metallic. Classify
  // before tinting so traffic colour variations retain the tinted windows.
  const glass = smoothstep(.501,.515,metal).mul(smoothstep(.54,.557,metal).oneMinus())
  const body = smoothstep(.34,.37,metal).mul(smoothstep(.49,.506,metal).oneMinus())
    .mul(smoothstep(.32,.64,data.r.add(data.g)))
  const coated = glass.add(body)
  const polish = smoothstep(.18,.37,metal)
  const blur = float(1.68).sub(coated.mul(1.49))
  const a = wall(positionWorld.x,positionWorld.z,r.x,r.z,r.y,blur)
  const b = wall(positionWorld.z,positionWorld.x,r.z,r.x,r.y,blur)
  const coverage = a.weight.add(b.weight)
  const environment = skyLight(r).mul(coverage.saturate().oneMinus())
    .add(a.radiance.mul(a.weight).add(b.radiance.mul(b.weight)).div(coverage.max(1)))
  // Schlick clear coat. Dark laminated windows lose most of the diffuse
  // response, leaving their sky reflection distinct from that on the panels.
  const F = ndv.oneMinus().pow(5).mul(.956).add(.044)
  const flake = texture(grain(),positionLocal.xy.add(positionLocal.z.mul(.41)).mul(.36)).g
  const enamel = albedo.mul(body).mul(flake.sub(.5)).mul(.062)
  const under = base.mul(glass.mul(.75).oneMinus()).add(enamel)
    .mul(float(1).sub(F.mul(.65).mul(coated)))
  const response = F.mul(.88).add(metal.mul(.07)).add(glass.mul(.207)).add(body.mul(.055))
  const reflected = environment.mul(response).mul(polish)
  // A compact highlight at the sunset bearing and a softer overhead strip.
  const sun = r.dot(world.tokyo?vec3(-.366,.611,-.702):vec3(.147,.092,-.985)).saturate()
  const key = vec3(1,.76,.46).mul(sun.pow(430).mul(1.38).add(sun.pow(68).mul(.19)))
  const strip = r.dot(vec3(-.66,.741,.127)).saturate().pow(144)
  const glint = key.add(vec3(.35,.61,.94).mul(strip).mul(.49)).mul(coated)
  const lit = under.add(reflected).add(glint).max(0)
  // Shoulder compression in linear space, preserving blacks and midtones.
  const excess = lit.sub(.71).max(0)
  return lit.min(.71).add(excess.div(excess.mul(3.45).add(1)))
}

function architecture(base,metal,normal,eye){
  // Planar world coordinates keep weathering the same size on repeated and
  // scaled facade meshes. A second stretched octave creates vertical runoff.
  const p = vec2(positionWorld.x.add(positionWorld.z),positionWorld.y.add(positionWorld.z.mul(normal.y.abs())))
  const grit = texture(grain(),p.mul(.42))
  const stains = texture(grain(),p.mul(vec2(.073,.009))).b
  const wall = float(1).sub(metal.mul(.87))
  const weathering = stains.sub(.48).mul(.22).add(grit.r.sub(.58).mul(.245))
  const foot = smoothstep(.12,1.46,positionWorld.y).oneMinus().mul(.19)
  const aged = base.mul(weathering.sub(foot).mul(wall).add(1))
  const reflectedY = normal.y.mul(normal.dot(eye).mul(2)).sub(eye.y)
  const high = smoothstep(-.02,.65,reflectedY)
  const sky = mix(vec3(.025,.026,.059),vec3(.127,.214,.316),high)
  if(world.tokyo){
    // The glazing in the local Tokyo kit has metalness .4. Reflect an
    // opposite row of windows in the glazing without rendering another view.
    const glass=smoothstep(.391,.398,metal).mul(smoothstep(.403,.408,metal).oneMinus())
    const ray=normal.mul(normal.dot(eye).mul(2)).sub(eye)
    const dist=float(27).div(ray.dot(normal).abs().max(.23))
    const hit=positionWorld.add(ray.mul(dist))
    const uv=vec2(hit.x.add(hit.z).mul(.01),hit.y.mul(.02))
    const panel=texture(frontage(),uv).bias(1.35)
    const town=mix(vec3(.29,.46,.66),panel.rgb.mul(.37).add(vec3(.034,.055,.095)),panel.a)
    const amount=normal.dot(eye).abs().oneMinus().pow(3).mul(.37).add(.29)
    return mix(aged,town,glass.mul(amount))
  }
  return aged.add(sky.mul(smoothstep(.56,.64,metal)).mul(.32))
}

export function finish(time,kind='world',tint=vec3(1)){
  const mat = new T.MeshBasicNodeMaterial({side:T.DoubleSide})
  const data = attribute('finish','vec4'), metal = attribute('metal','float')
  const albedo = data.rgb.pow(2.2).mul(tint)
  const normal = normalWorld.normalize(), eye = cameraPosition.sub(positionWorld).normalize()
  const sun = vec3(-.366,.611,-.702), half = sun.add(eye).normalize()
  const ndl = normal.dot(sun).saturate(), ndv = normal.dot(eye).abs().max(.03), ndh = normal.dot(half).saturate()
  // GGX distribution, Schlick masking and Fresnel.
  const rough = float(.78).sub(metal.mul(.57))
  const a2 = rough.pow(4), k = rough.add(1).pow(2).mul(.125)
  const D = a2.div(ndh.pow(2).mul(a2.sub(1)).add(1).pow(2).mul(Math.PI))
  const f0 = mix(vec3(.042),albedo,metal)
  const fresnel = f0.add(float(1).sub(f0).mul(float(1).sub(half.dot(eye).saturate()).pow(5)))
  const geometry = ndv.div(ndv.mul(k.oneMinus()).add(k)).mul(ndl.div(ndl.mul(k.oneMinus()).add(k)))
  const spec = fresnel.mul(D).mul(geometry).div(ndv.mul(ndl).mul(4).add(.002)).min(2)
  const hemi = normal.y.mul(.5).add(.5)
  const ambient = world.tokyo?mix(vec3(.225,.224,.23),vec3(.62,.76,.94),hemi):mix(vec3(.22,.15,.26),vec3(.69,.92,1.23),hemi)
  const base = ambient.mul(albedo).mul(float(1).sub(metal.mul(.33)))
  const key = albedo.mul(float(1).sub(metal.mul(.69))).add(spec).mul(ndl).mul(world.tokyo?vec3(1.09,1.015,.934):vec3(1.85,1.21,.76))
  const rim = ndv.oneMinus().pow(3).mul(metal.add(.08)).mul(vec3(.43,.71,1.12))
  let result = base.add(key).add(rim)
  if(kind==='car')result=carCoat(base.add(key).add(rim.mul(.27)),albedo,metal,data,normal,eye,ndv)
  if(kind==='world')result=architecture(result,metal,normal,eye)
  result = result.add(albedo.mul(data.a).mul(world.tokyo?(kind==='car'?.54:.13):2.8))
  if(kind==='serpent'){
    const r = normal.mul(normal.dot(eye).mul(2)).sub(eye)
    const sky = mix(vec3(.009,.013,.036),vec3(.62,.75,.91),r.y.mul(2.3).sub(.19).saturate())
    const phase = positionWorld.z.mul(.35).add(positionWorld.x.mul(.28))
    const signGlow = phase.add(r.y.mul(4)).sin().abs().pow(8).mul(r.x.abs().pow(3))
    const vertical = r.x.mul(17).add(r.z.mul(12)).sin().abs()
    const neon = vertical.pow(52).mul(vec3(.35,.17,.24)).add(r.z.mul(19).cos().pow(2).mul(.09))
    result = result.add(sky.add(neon).mul(metal).mul(ndv.oneMinus().pow(3).mul(.57).add(.16)))
    result = result.add(vec3(.12,.62,.73).mul(signGlow).mul(metal))
    const wave = positionLocal.x.mul(.285).sub(time.mul(2.13))
    mat.positionNode = positionLocal.add(vec3(0,wave.sin().mul(1.76),wave.mul(.81).cos().mul(2.2)))
  }
  if(kind==='rock'){
    const surface = positionWorld.xy.add(positionWorld.z.mul(.39))
    const broad = texture(grain(),surface.mul(.015)).b
    const fine = texture(grain(),surface.mul(.23)).b
    const moss = mix(vec3(.16,.31,.34),vec3(.43,.68,.25),normal.y.saturate())
    result = result.mul(broad.mul(.65).add(.71)).mul(mix(vec3(.4,.52,.52),vec3(1.2),fine))
    result = result.add(moss.mul(broad.sub(.53).max(0)).mul(.7))
  }
  mat.colorNode=result
  if(kind==='leaf'){
    const w = positionWorld.x.mul(.48).add(time.mul(1.6)).sin().mul(positionLocal.y).mul(.023)
    mat.positionNode=positionLocal.add(vec3(w,0,w.mul(.4)))
  }
  return mat
}
