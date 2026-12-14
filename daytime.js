// Cylindrical panorama. The level horizon is row 580 of 896. Longitude zero
// is the canvas centre, looking north; positive longitudes face east.
export function makeDaySky(){
 const W=3072,H=896,horizon=580
 const {PI,sin,cos,atan2,hypot,max,min,floor,sqrt}=Math
 const sunX=W*(.5+atan2(-.366,.702)/(2*PI))
 const sunY=horizon-.611/hypot(.366,.702)*H*743/1360
 let seed=123931
 const random=()=>((seed=Math.imul(seed,1664525)+1013904223 | 0)>>>0)/4294967296
 const sat=a=>max(0,min(a,1)),ease=a=>a*a*(3-2*a)
 function sheet(w,h){const c=document.createElement('canvas');c.width=w;c.height=h;return c}
 // Keep the atmosphere economical and use double density for thin antennae,
 // outlines, glazing and the landmarks' exposed steel trusses.
 const sky=sheet(2*W,2*H),ctx=sky.getContext('2d',{alpha:false})
 ctx.scale(2,2)
 function box(x,y,w,h,col){ctx.fillStyle=col;ctx.fillRect(x,y,w,h)}
 function shape(points,col,width){
  ctx.beginPath();ctx.moveTo(points[0],points[1])
  for(let i=2;i<points.length;i+=2)ctx.lineTo(points[i],points[i+1])
  if(width){ctx.lineWidth=width;ctx.strokeStyle=col;ctx.stroke()}
  else{ctx.closePath();ctx.fillStyle=col;ctx.fill()}
 }
 function ramp(x,y,x2,y2,stops){
  const g=ctx.createLinearGradient(x,y,x2,y2)
  for(const [stop,col] of stops)g.addColorStop(stop,col)
  return g
 }
 const field=Float32Array.from({length:256*256},random)
 function noise(x,y,mask=255){
  const a=floor(x),b=floor(y),u=ease(x-a),v=ease(y-b)
  const l=a&mask,r=(a+1)&mask,t=(b&255)<<8,d=((b+1)&255)<<8
  return ((1-u)*field[t+l]+u*field[t+r])*(1-v)+((1-u)*field[d+l]+u*field[d+r])*v
 }
 box(0,0,W,H,ramp(0,0,0,horizon,[
  [0,'#1350a6'],[.35,'#1e71c8'],[.56,'#408fda'],[.7,'#67ade6'],
  [.84,'#9dcff2'],[.94,'#c6e2f4'],[1,'#e8f1f6']
 ]))
 function aureole(x,y,r,stops){
  const g=ctx.createRadialGradient(x,y,0,x,y,r)
  for(const [k,c] of stops)g.addColorStop(k,c)
  box(x-r,y-r,2*r,2*r,g)
 }
 aureole(sunX,sunY,890,[[0,'#fffdfec8'],[.18,'#e7f4ff7a'],[.49,'#def8ff30'],[1,'#eaf7ff00']])
 // Cumulus turrets have a common condensation level within each bank.
 // Different angular widths place their bases at different apparent depths.
 const CW=2048,CH=390,layer=sheet(CW,CH),lc=layer.getContext('2d')
 const density=new Float32Array(CW*CH),cloudPixels=lc.createImageData(CW,CH)
 function bank(x,y,w,h){
  const lobes=[]
  for(let i=0;i<24;i++){
   const u=random()*2-1
   const outer=sqrt(1-u*u)
   lobes.push([u,.145+random()*.244,outer*(.26+random()*.67)])
  }
  for(let px=floor((x-w)*CW/W);px<(x+w)*CW/W;px++){
   const xx=(px*W/CW-x)/w
   let height=0
   for(const [center,width,amplitude] of lobes){
    const dx=(xx-center)/width
    if(dx*dx<1)height=max(height,amplitude*sqrt(1-dx*dx))
   }
   const ramp=sat((1-xx*xx)*2.7),span=h*height*ramp
   const base=y+.042*h*cos(xx*4.4)
   const idx=(px+CW)%CW
   for(let py=max(0,floor((base-span-.3*h)*CH/horizon));py<min(CH,(base+.3*h)*CH/horizon);py++){
    const d=base-py*horizon/CH
    const k=idx+py*CW
    density[k]=max(density[k],min((span-d)/h,1.6*(d/h+.08*ramp))+.2)
   }
  }
 }
 for(let i=0;i<26;i++)bank(i*W/26+random()*70,520+random()*46,54+random()*119,24+random()*39)
 for(const x of [88,305,564,845,953,1143,1401,1873,1990,2180,2420,2720,2960]){
  bank(x,375+random()*134,125+random()*82,66+random()*67)
 }
 bank(1271,383,242,124);bank(1831,422,166,121)
 for(let i=0;i<8;i++)bank((i*374+635+random()*174)%W,94+random()*209,137+random()*182,64+random()*108)
 bank(640,328,198,113);bank(2736,332,103,56)
 const volume=density.slice()
 for(let y=0;y<CH;y++){
  const v=4+y*.022+y*y*.000016
  for(let x=0;x<CW;x++){
   const k=x+y*CW
   let u=x*32/CW
   const warp=noise(u,v,31)-.5
   const swirl=noise(u+38,v+17,31)-.5
   const scale=.39+.61*sat((360-y)/142)
   const px=x+scale*(warp*62+(noise(4*u,4*v,127)-.5)*10)
   const py=max(0,min(CH-1.01,y+scale*(swirl*22+(noise(4*u+8,4*v+7,127)-.5)*14)))
   const ix=floor(px),iy=floor(py),a1=px-ix,b1=py-iy
   const l=(ix+CW)%CW,r=(ix+1+CW)%CW,i0=iy*CW,i1=i0+CW
   const body=(volume[i0+l]*(1-a1)+volume[i0+r]*a1)*(1-b1)+(volume[i1+l]*(1-a1)+volume[i1+r]*a1)*b1
   if(body===0){
    // Wisps of high cirrus, stretched across the upper sky.
    density[k]=max(0,(noise(u*.5,v*2.6+sin(u*PI/4)+swirl*.61,15)+noise(u,v*6,31)*.42-1)*.17)*sat(1-y/330)
    continue
   }
   const a=u+warp*.61,b=v+warp*.36
   const detail=(noise(a,b,31)-.5)*.39+(noise(2*a,2*b,63)-.5)*.225+
    (noise(4*a,4*b,127)-.5)*.136+(noise(a*8,b*8)-.5)*.083+(noise(a*16,b*16)-.5)*.046
   density[k]=max(0,body-.21+detail)
  }
 }
 const pixels=cloudPixels.data
 for(let y=0;y<CH;y++){
  const distance=ease(sat((y-255)/133))
  for(let x=0;x<CW;x++){
   const i=x+CW*y,d=density[i]
   if(d<=0)continue
   const dx=x*W/CW-sunX,step=sin(dx*PI*2/W)
   const a=floor(step*4),b=floor(step*11)
   const d1=y<4?0:density[(y-4)*CW+((x-a+CW)%CW)]
   const d2=y<13?0:density[(y-13)*CW+((x-b+CW)%CW)]
   const shadow=sat((d1*.46+d2*.54)*1.45+.11+(d1-d)*1.6)
   const pearl=sat(1-3.1*d)*sat(1-4*d1)
   const s=shadow*(1-distance*.48),light=pearl*18
   pixels[i*4]=258-76*s+light
   pixels[i*4+1]=256-55*s+light
   pixels[i*4+2]=251-24*s+light
   pixels[i*4+3]=sat(d*8.3)*(254-99*distance)
  }
 }
 lc.putImageData(cloudPixels,0,0)
 ctx.drawImage(layer,0,0,W,horizon)
 aureole(sunX,sunY,240,[[0,'#fffef9'],[.08,'#fffbeacd'],[.22,'#fffef594'],[.5,'#fffeff3a'],[1,'#fffffe00']])
 // Distance haze and a low arc of mountains west of the Kanto plain.
 for(let i=0;i<2;i++){
  const points=[0,H]
  for(let x=0;x<=W;x+=2){
   const u=16*x/W
   const ridge=noise(u,11+i,15)*.65+noise(4*u,32+i,63)*.26+noise(u*16,i+5)*.1
   points.push(x,555+13*i-ridge*39)
  }
  shape([...points,W,H],i?'#aabfd1':'#bccfe1')
 }
 // Fuji's broad concave profile with snow caught in the upper gullies.
 const west=807
 const ridge=[]
 for(let x=-174;x<=174;x++){
  const r=max(0,(Math.abs(x)-11)/163)
  ridge.push(west+x,557-79*(1-r)**1.68+2.4*noise(x*.18,5)+1.12*noise(x*.72,25))
 }
 shape([...ridge,west+174,575,west-174,575],'#a1b9d2')
 const snow=ridge.slice((174-51)*2,(174+51)*2)
 for(let x=51;x>=-51;x--)snow.push(west+x,494+33*noise(x*.11,42)+8*noise(x*.58,6)+15*(x/51)**2)
 shape(snow,'#e6eff7')
 // Blue-grey facades. Roof plant, service cores, sunlit corners and glass.
 function office(x,y,w,layer,style=0){
  const height=608-y
  const back=['#acbfd1','#94acc0','#8099af'][layer]
  const face=['#c3d1de','#b7c9d6','#a8bdcd'][layer]
  const light=['#dae2e8','#d5dadd','#c3d3df'][layer]
  const edge=x+w*(.27+random()*.28)
  box(x,y,w,height,back)
  box(x,y,edge-x,height,face)
  if(style===2){
   for(let i=x+1;i<x+w;i+=2)box(i,y,.55,height,light)
  }else{
   for(let j=y+2;j<579;j+=style===1?2.28:3.06){
    box(x,j,w,style===1?.83:1.4,style===1?light:back)
    if(random()<.51)box(edge,j,w*.27,.8,'#e5f2ff59')
   }
   if(w>13)for(let i=x+2;i<x+w;i+=w/6)box(i,y,.4,height,face)
  }
  box(x,y,.81,height,light)
  box(x,y,w,.66,light)
  const cap=w*random()*.54
  box(x+w*.18,y-cap*.34,w*.6,cap*.34,back)
  box(x+w*.18,y-cap*.34,w*.26,cap*.34,face)
  if(random()<.31)box(x+w*.5,y-cap*.34-4,.51,5,back)
 }
 function skytree(x,y){
  ctx.save();ctx.translate(x,y)
  const bright='#f4f8fa',steel='#8da6ba',dark='#557690',glass='#476883'
  // Height scale 634 metres to 157 panorama pixels.
  const mast=[[.39,0],[.73,7],[.94,21],[1.19,29],[1.28,36],[2.09,39],[2.09,57],[3.24,74],[4.49,113],[8.32,156]]
  for(let i=1;i<mast.length;i++){
   const [r,t]=mast[i-1],[s,b]=mast[i]
   shape([-r,t,r,t,s,b,-s,b],r>2?'#bcd0e3':steel)
   shape([-.28*r,t,r,t,s,b,-.28*s,b],steel)
   for(let q of [-1,0,1])shape([q*r,t,q*s,b],q===1?dark:bright,.49)
   const n=Math.ceil((b-t)/4)
   for(let j=0;j<n;j++){
    const u=t+(b-t)*j/n,v=t+(b-t)*(j+1)/n
    const a=r+(s-r)*j/n,c=r+(s-r)*(j+1)/n
    if(t>31){
     shape([-a,u,0,v,a,u,-a,u],bright,.37)
     shape([-c,v,0,u,c,v],dark,.24)
    }else box(-a,u,2*a,.43,bright)
   }
  }
  function deck(y,w,h){
   const coat=ramp(-w,0,w,0,[[0,steel],[.18,bright],[.45,'#dae9f2'],[.66,steel],[1,dark]])
   shape([-w,y,w,y,w*.93,y+h*.53,w*.56,y+h,-w*.56,y+h,-w*.93,y+h*.53],coat)
   box(-w,y,2*w,1,bright)
   box(-w,y+1,2*w,h*.32,glass)
   box(-w,y+h*.5,2*w,.63,dark)
   for(let j=-w+1;j<w;j++)box(j,y+1,.25,h*.32,steel)
  }
  deck(44.5,3.81,6.5)
  shape([-3.85,49.3,3.78,46.4],bright,1.09)
  deck(69.1,6.54,8.34)
  box(-4.09,77,8.18,.85,glass)
  ctx.restore()
 }
 function broadcast(x,y){
  ctx.save();ctx.translate(x,y)
  const paint='#ce635a',white='#faf4e9'
  let last=0
  for(let i=1;i<=22;i++){
   const t=(i-1)*5,z=i*5,r=.52+1.15*i/22+12*(i/22)**4.1
   const col=i<10?(i%2?paint:white):i===13?white:paint
   for(const side of [-1,1]){
    shape([last*side,t,r*side,z],col,i<8?.93:1.34)
    shape([last*side,t,0,z,r*side,z,0,t],col,.55)
   }
   last=r
  }
  for(let [h,w] of [[25,3.11],[57,6.4]]){
   box(-w,h,w*2,4,white);box(-w,h+1,w*2,1.8,'#667e98');box(-w,h+4,w*2,1.22,paint)
  }
  ctx.restore()
 }
 for(let i=0;i<3;i++){
  if(i===1){skytree(1573,426);broadcast(2238,474)}
  let x=0
  while(x<W){
   const w=4+random()*11+i*1.58
   const h=(2-i)*8+6+random()**2*(i===0?54:i===1?42:31)
   office(x,580-h,w,i,floor(3*random()))
   x+=w+random()*2.3-.8
  }
 }
 for(const x of [202,501,711,983,1229,1424,1746,1899,2103,2375,2638,2812,2990]){
  const y=485+random()*36
  office(x,y,16+random()*12,1,floor(random()*3))
  office(x+16+random()*14,y-36*random()+15,18+random()*9,2,floor(random()*3))
  office(x+36,y+23,17,2,0)
 }
 // Twin crowns of the metropolitan offices and an elliptical lattice tower.
 for(const x of [1085,1107]){
  office(x,472,20,2,2)
  office(x+1.2,459,17.6,2,0)
  office(x+2.6,452,14.8,2,2)
 }
 office(1093,496,25,2,0)
 ctx.save()
 ctx.beginPath();ctx.ellipse(1171,526,14.7,59,0,0,2*PI);ctx.clip()
 box(1154,465,36,122,'#7998b2')
 for(let x=1093;x<1250;x+=7){
  shape([x,465,x+68,588],'#ccdae7',.77)
  shape([x,465,x-68,588],'#ccdae7',.77)
 }
 ctx.restore()
 box(0,503,W,H-503,ramp(0,503,0,606,[[0,'#d2e8ff00'],[.6,'#d6e9f440'],[1,'#8aaec7']]))
 return sky
}
