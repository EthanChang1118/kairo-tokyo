const assert = require('node:assert/strict')
const {test} = require('node:test')
const {step,safeReset} = require('./physics.cjs')
const {abs,PI,sin,cos,hypot} = Math

function vehicle(x,z,dir=0,speed=0) {
  return {p:{visible:true,position:{x,z},rotation:{y:dir}},dir,speed,index:0}
}

function state(x=-2.5,z=49,yaw=0) {
  const wheel=[-1.41,1.43].flatMap(z=>[-1,1].map(s=>({s,z,travel:0,velocity:0})))
  return {
    pos:{x,y:0,z},cars:[],yaw,steer:0,v:0,lateral:0,roll:0,pitch:0,bounce:0,vertical:0,
    impact:0,drift:0,aiFinish:0,count:0,elapsed:0,route:[],racing:false,wheel,distance:0
  }
}

function drive(s,keys,seconds,fps=60) {
  for(let i=0;i<Math.round(seconds*fps);i++) step(s,keys,1/fps)
}

test('Full throttle accelerates the car consistently at 10, 30 and 120 FPS',()=>{
  const results=[10,30,120].map(fps=>{
    const s=state()
    drive(s,{w:true},3,fps)
    assert.ok(s.v>23 && s.v<31)
    assert.ok(s.distance>37 && abs(s.pos.z+s.distance-49)<1e-6)
    assert.ok(s.wheel.every(w=>abs(w.travel)>0 && abs(w.travel)<.04))
    return s.distance
  })
  assert.ok(Math.max(...results)-Math.min(...results)<.001)
})

test('Braking transitions to reverse, then accelerates forward',()=>{
  const s=state()
  drive(s,{w:true},1)
  drive(s,{s:true},2)
  assert.ok(s.v<-5)
  drive(s,{w:true},2)
  assert.ok(s.v>5)
})

test('Steering and handbrake produce signed drift without unbounded suspension',()=>{
  const s=state()
  drive(s,{w:true},3)
  drive(s,{a:true,' ':true},.23,120)
  assert.ok(s.drift>4 && s.yaw>0 && s.roll<0)
  assert.ok(abs(s.bounce)<.04 && s.wheel.every(w=>abs(w.travel)<.04))
})

test('Head-on impacts stop forward motion and leave reverse usable',()=>{
  const s=state()
  s.cars.push(vehicle(-2.5,20,PI,11))
  drive(s,{w:true},3)
  assert.ok(abs(s.v)<.01 && s.pos.z>=s.cars[0].p.position.z+4.469)
  const stopped=s.pos.z
  drive(s,{s:true},1)
  assert.ok(s.pos.z>stopped+2 && s.v<-3)
})

test('Power and steering can free the car after hitting a wall',()=>{
  const s=state(0,50,-PI/2)
  drive(s,{w:true},2)
  assert.ok(abs(s.v)<.01 && s.pos.x<=7.731)
  drive(s,{w:true,d:true},2)
  assert.ok(s.pos.z>52 && abs(s.yaw+PI/2)>.5)
})

test('Countdown holds player and rival, leaving race clocks to the caller',()=>{
  const s=state()
  s.racing=true
  s.count=1
  s.route=[[0,-100]]
  const rival={...vehicle(-7,49),rival:true}, ambient=vehicle(7,-40,PI,11)
  s.cars=[rival,ambient]
  drive(s,{w:true},1)
  assert.equal(s.pos.z,49)
  assert.equal(s.v,0)
  assert.equal(rival.p.position.z,49)
  assert.ok(ambient.p.position.z>-30)
  assert.equal(s.count,1)
  assert.equal(s.elapsed,0)
  s.count=0
  drive(s,{w:true},1)
  assert.ok(s.pos.z<45 && rival.p.position.z<47)
})

test('Reset finds a free travel lane, clears dynamics and leaves race state alone',()=>{
  const s=state(-2.5,49)
  s.cars=[vehicle(-2.5,49),vehicle(-7,49),vehicle(2.5,49)]
  Object.assign(s,{v:25,lateral:10,impact:.2,steer:1,elapsed:12,racing:true})
  s.wheel[0].travel=.2
  const original=s.pos
  assert.ok(safeReset(s))
  assert.equal(s.pos,original)
  assert.ok(s.cars.every(({p})=>hypot(s.pos.x-p.position.x,s.pos.z-p.position.z)>5))
  assert.ok([s.v,s.steer,s.impact,s.lateral,s.wheel[0].travel].every(v=>v===0))
  assert.ok(s.racing && s.elapsed===12)
  drive(s,{w:true},1)
  assert.ok(s.v>8)
})

test('Edge and corner resets point toward at least 50 m of drivable street',()=>{
  for(const x of [-408,0,408]) for(const z of [-408,0,408]) {
    const s=state(x,z,Math.atan2(-x,-z))
    assert.ok(safeReset(s))
    assert.ok(abs(s.pos.x-50*sin(s.yaw))<=408 && abs(s.pos.z-50*cos(s.yaw))<=408)
    drive(s,{w:true},3)
    assert.ok(s.v>23)
  }
})
