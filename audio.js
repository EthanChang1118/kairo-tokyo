import {world,randomStream,cos,sin,abs,min,max,clamp,hypot} from './world.js'

// One 720-degree engine cycle with six pressure pulses. Slight per-cylinder
// variation keeps the fundamental audible without a recorded engine sample.
export function createAudio(){
 const ctx=new (window.AudioContext||window.webkitAudioContext)(),rnd=randomStream(916)
 const master=ctx.createGain(),limiter=ctx.createDynamicsCompressor()
 master.gain.value=.42;master.connect(limiter);limiter.connect(ctx.destination)
 const low=ctx.createBiquadFilter();low.frequency.value=520;low.connect(master)
 const exhaust=ctx.createGain();exhaust.connect(low);exhaust.gain.value=.25
 const cycle=ctx.createBuffer(1,8192,ctx.sampleRate)
 const values=cycle.getChannelData(0)
 for(let i=0;i<8192;i++){
  const phase=i/8192*6,n=Math.floor(phase),u=phase-n
  values[i]=[1,.66,.88,.79,.91,.72][n]*Math.exp(-4*u)*(sin(u*8)+.36*sin(u*18)+.18*sin(u*35))-.1
 }
 const engine=ctx.createBufferSource();engine.buffer=cycle;engine.loop=true;engine.connect(exhaust);engine.start()
 const noise=ctx.createBuffer(1,ctx.sampleRate*2,ctx.sampleRate),raw=noise.getChannelData(0)
 for(let i=0;i<raw.length;i++)raw[i]=rnd()*2-1
 function layer(hz,Q,type='bandpass'){
  const src=ctx.createBufferSource(),f=ctx.createBiquadFilter(),g=ctx.createGain()
  src.buffer=noise;src.loop=true;f.type=type;f.frequency.value=hz;f.Q.value=Q
  src.connect(f);f.connect(g);g.connect(master);g.gain.value=0;src.start(0,rnd())
  return g.gain
 }
 const water=layer(650,.8),skid=layer(1580,6),tyres=layer(260,.61)
 const impact=layer(124,.5,'lowpass')
 let prev=0,gear=1
 return {
  resume:()=>ctx.resume().catch(()=>{}),
  suspend:()=>ctx.suspend().catch(()=>{}),
  update(s,muted){
   const v=abs(s.v),t=ctx.currentTime,gas=!!s.keys.w,drive=1+Math.floor(v/11)
   const rpm=840+5000*(v%11)/11+min(drive-1,4)*355+(gas?550:0)+min(1270,s.drift*80)
   const set=(param,value,lag=.065)=>param.setTargetAtTime(value,t,lag)
   set(master.gain,muted?0:.4)
   set(engine.playbackRate,rpm/120*cycle.duration,.047)
   set(low.frequency,235+rpm*.17+(gas?320:0))
   if(gear!==drive){exhaust.gain.setValueAtTime(.13,t);gear=drive}
   set(exhaust.gain,gas?.9:.4)
   set(tyres,v*.003)
   set(skid,min(.48,s.drift*.044),.042)
   if(s.impact>prev+.08){
    impact.cancelScheduledValues(t);impact.setValueAtTime(1.8,t);impact.exponentialRampToValueAtTime(.002,t+.42)
   }
   prev=s.impact
   let near=0
   for(const p of world.falls)near=max(near,1-hypot(s.pos.x-p.x,s.pos.z-p.z)/63)
   set(water,near*.22,.25)
  }
 }
}
