// Panoramic dusk. The texture repeats in longitude, with a level horizon at row 580.
export function makeSky(){
 const W=3072,H=896,Y=580,sun=1610
 const {abs,min,max,sin,cos,floor,exp,PI}=Math
 const clamp=v=>min(1,max(0,v))
 const ease=t=>t*t*(3-2*t)
 let seed=140211
 const rand=()=>((seed=Math.imul(seed,1664525)+1013904223|0)>>>0)/4294967296
 const sheet=(w,h)=>{
   const s=document.createElement('canvas');s.width=w;s.height=h;return s
 }
 const sky=sheet(W,H),c=sky.getContext('2d',{alpha:false})
 const colorRamp=(y0,y1,stops)=>{
   const g=c.createLinearGradient(0,y0,0,y1)
   stops.forEach(([t,v])=>g.addColorStop(t,v));return g
 }
 const rect=(x,y,w,h,fill)=>{c.fillStyle=fill;c.fillRect(x,y,w,h)}
 const halo=(x,y,w,h,color)=>{
   c.save();c.translate(x,y);c.scale(w,h)
   const g=c.createRadialGradient(0,0,0,0,0,1)
   g.addColorStop(0,color);g.addColorStop(1,'rgba(0,0,0,0)')
   rect(-1,-1,2,2,g);c.restore()
 }
 rect(0,0,W,H,colorRamp(0,Y,[[0,'#071733'],[.34,'#103957'],[.54,'#247084'],[.67,'#6591aa'],[.78,'#c192b5'],[.87,'#ed9c9b'],[.96,'#ffc684'],[1,'#ed9382']]))
 c.globalCompositeOperation='screen'
 halo(sun,538,790,311,'#ff702bcf')
 halo(sun,538,287,127,'#ffca69df')
 for(let i=0;i<1660;i++){
   let x=rand()*W,y=50+rand()*366,r=.35+rand()**5*1.15
   c.globalAlpha=rand()*clamp((401-y)/164)
   rect(x,y,r,r,'#c5fbff')
 }
 c.globalAlpha=1
 halo(642,342,83,83,'#a8edff42')
 c.beginPath();c.arc(642,342,17,0,2*PI);c.arc(647,339,14.5,0,2*PI,true)
 c.fillStyle='#ddfcffb0';c.fill('evenodd')
 halo(sun,534,58,56,'#ffe890ee')
 c.beginPath();c.arc(sun,534,21,0,2*PI);c.fillStyle='#fffac9';c.fill()
 c.globalCompositeOperation='source-over'

 // Tileable, warped cloud density with short sunward samples for edge lighting.
 const lut=Float32Array.from({length:65536},rand)
 function noise(x,y,mask=255){
   let i=floor(x),j=floor(y),u=ease(x-i),v=ease(y-j)
   let l=i&mask,r=(i+1)&mask,a=(j&255)<<8,b=((j+1)&255)<<8
   return (lut[a+l]*(1-u)+lut[a+r]*u)*(1-v)+(lut[b+l]*(1-u)+lut[b+r]*u)*v
 }
 const sw=W>>1,sh=290,fog=sheet(sw,sh),ctx=fog.getContext('2d')
 const cloud=new Float32Array(sw*sh),pix=ctx.createImageData(sw,sh)
 for(let y=0;y<sh;y++){
   const h=y/sh,dy=h*h*6+h*1.2+Math.pow(h,12)*3
   for(let x=0;x<sw;x++){
     let u=x/sw*16,v=dy+8
     let wiggle=noise(u,v,15)-.5
     let xx=u+wiggle*.5+h*.4,yy=v+wiggle*.41
     let raw=noise(xx,yy,15)*.48+noise(2*xx,2*yy,31)*.24+noise(4*xx,4*yy,63)*.14+
       noise(8*xx,8*yy,127)*.08+noise(16*xx,16*yy)*.04+noise(32*xx,32*yy)*.02
     let window=clamp(1-abs(2*x-sun)/350)*clamp(1-abs(2*y-462)/170)
     cloud[y*sw+x]=raw-.448-.115*window-.18*clamp((h-.927)*17)
   }
 }
 for(let y=0;y<sh;y++){
   let low=ease(clamp((y-157)/120)),alt=clamp((y-94)/145)
   for(let x=0;x<sw;x++){
     const k=x+y*sw,d=cloud[k]
     if(d<=0)continue
     let az=1-abs(2*x-sun)/1536,warm=low*(.35+.65*az*az)
     let dx=x*2>sun?-3:3
     let diff=d-(cloud[k+sw+dx]||0)
     let lit=clamp(.23+diff*4.5-d*1.7)
     let rim=clamp((.12-d)*13)*clamp(.3+diff*11)*alt*alt
     let aureole=clamp((d-(cloud[k+sw*4+dx]||0)) * 9)*clamp(1-d*6.5)*alt*alt*az
     let billow=clamp(.51-1.7*d+3.6*diff)*alt
     let light=lit*49+billow*42
     const p=4*k
     pix.data[p]=17+alt*39+warm*91+light+rim*199+aureole*268
     pix.data[p+1]=35+alt*20+warm*20+light*.85+rim*98+aureole*126
     pix.data[p+2]=67+alt*26+warm*6+light*.93+rim*43+aureole*19
     pix.data[p+3]=clamp(d*20)*(214+18*alt-58*warm)
   }
 }
 ctx.putImageData(pix,0,0)
 c.drawImage(fog,0,0,W,Y)
 c.globalCompositeOperation='screen'
 halo(sun,534,345,108,'#ff9b4a99')
 halo(sun,534,82,42,'#ffda6099')
 c.globalCompositeOperation='source-over'
 for(let j=0;j<3;j++){
   c.fillStyle=['#91668b63','#75567c9f','#514766cc'][j]
   c.beginPath();c.moveTo(0,H)
   for(let x=0;x<=W;x++){
     let t=x/W,n=noise(t*16,j+55,15)+.43*noise(t*64,j+4,63)+.22*noise(t*128,2*j,127)+.093*noise(t*256,j+13)
     let pass=clamp(abs(x-sun)/344)
     c.lineTo(x,573+12*j-(n-.26)*(21+46*pass))
   }
   c.lineTo(W,H);c.closePath();c.fill()
 }
 // Faintly lit silhouettes recede into the sunset. Antennae, skybridges and
 // spires are authored in panorama space so they remain inexpensive to draw.
 function spire(x,y,w,layer){
   let side=x<sun?1:-1,base=['#765677','#473c61','#242944'][layer],
   trim=['#c67d8c','#955c81','#633f63'][layer],edge=x+side*(w/2-1)
   const tallest=w>17
   rect(x-w/2,y,w,610-y,base)
   rect(edge,y,1,606-y,trim)
   if(tallest){
     const form=floor(x/50)%3
     if(form===0){
      c.fillStyle=base
      c.beginPath();c.moveTo(x-w/2,y+3);c.lineTo(x+w/5,y-61);c.lineTo(x+w/2,y+3);c.closePath();c.fill()
      rect(x+w/5-1,y-64,2,3,'#f77672')
     }else if(form===1){
      rect(x-w/2,y-32,w/4,34,base)
      rect(x+w/4,y-32,w/4,34,base)
      rect(x-w/2,y-25,w,3,base)
     }
     rect(x-.4*w,y-11,.8*w,12,base)
     rect(x-.25*w,y-18,.5*w,12,base)
     rect(x-1,y-46,2,32,base)
     rect(x-.3*w,y-31,1,28,base)
     rect(x+.23*w,y-33,1,27,base)
     for(let i=0;i<1+form;i++)rect(x-.64*w,y+9+i*6,1.28*w,2,base)
     rect(edge-side*3,y-7,1.7,45,rand()<.5?'#61fcff':'#ff5689')
     rect(x-.55*w,y+12,w*1.1,1.1,'#fbba94')
     rect(x-1,y-47,2,2,'#ff5163')
     halo(x,y-46,5,5,'#ff3e5255')
   }else{
     let mast=5+rand()*12
     rect(x-.26*w,y-4,.48*w,5,base)
     rect(x,y-mast,.7,mast,base)
   }
   const tint=rand()<.44?'#78f9ff97':'#ffcb8d9c'
   for(let r=y+5;r<573;r+=4){
     if(rand()<.41)continue
     for(let j=x-w/2+2;j<x+w/2-1;j+=4){
       if(rand()<.35)rect(j,r,1.7,.94,tint)
     }
   }
 }
 for(let i=0;i<3;i++){
   let x=0
   while(x<W){
     let w=4+rand()**2*12+2*i;x+=w/2+rand()*10
     let span=clamp((abs(x-sun)-13)/260)
     let h=rand()**2*(15+98*span)+(2-i)*11
     if(x+w/2<W)spire(x,Y-h,w,i)
     x+=w/2
   }
 }
 for(let x of [151,405,772,1120,1280,1440,1695,1978,2118,2387,2726,2971]){
   let h=abs(x-sun)<230?74+rand()*21:133+rand()*70
   let y=Y-h
   spire(x+17,y+38,13,1)
   spire(x,y,27,2)
   rect(x+7,y+55,42,4,'#34304a')
   spire(x+42,y+37,16,2)
 }
 rect(0,501,W,H-501,colorRamp(501,627,[[0,'#e589a100'],[.4,'#f5a59b4c'],[.73,'#9d6f89'],[1,'#3e3852']]))
 c.globalCompositeOperation='screen'
 halo(sun,542,233,111,'#ff802e99')
 c.globalCompositeOperation='source-over'
 return sky
}
