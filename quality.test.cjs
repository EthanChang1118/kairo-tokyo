const assert=require('node:assert/strict')
const {settings,presets,presetFor,adaptiveScale}=require('./quality.cjs')
for(const [i,[width,height]] of [[1280,720],[1920,1080],[2560,1440],[3840,2160]].entries()){
 const {id}=presets[i+1]
 for(const light of [false,true]){
  assert.deepEqual(settings(id,1280,720,1,light,.55),{width,height,level:i})
  assert.deepEqual(settings(id,720,1280,3,light),{width:height,height:width,level:i})
  for(const [w,h] of [[390,844],[3000,800],[1024,768],[320,320]]){
   const x=settings(id,w,h,1.5,light)
   assert(Math.abs(x.width*h/w-x.height)<2)
   assert(x.width*x.height<=width*height)
  }
 }
}
assert.equal(presetFor('toString').id,'auto')
const scale=adaptiveScale()
for(let i=0;i<20;i++)scale.sample(20,true)
assert.equal(scale.value,.55)
for(let i=0;i<4;i++)scale.sample(60,true)
assert.equal(scale.value,.55)
for(let i=0;i<32;i++)scale.sample(59.9,true)
assert.equal(scale.value,1)
for(let i=0;i<32;i++)scale.sample(60,false)
assert.equal(scale.value,4/3)
assert.equal(settings('auto',1920,1080,2,false,scale.value).width,2560)
assert.equal(settings('auto',3840,2160,2,true,1).width,1440)
console.log('Quality presets, viewport fit and 60 Hz recovery passed')
