import assert from 'node:assert/strict'
import {test} from 'node:test'
import {step} from './physics.cjs'
import {resolveCollisions, updateTraffic, trafficLight} from './traffic.js'

const dt = 1/120
const {abs, sin, cos, PI} = Math
const vehicle = (x,z,dir=0,speed=0) => ({
  p: {position: {x,z}, rotation: {y:dir}, visible: true}, index:0, dir, speed
})
const driver = (x,z,yaw=0,cars=[]) => ({
  pos:{x,z}, yaw, cars, wheel:[], bounce:0, roll:0, vertical:0, pitch:0, drift:0, distance:0, wet:.95, v:0, lateral:0, impact:0, dt, steer:0,
  racing:false, count:0, aiFinish:0, route:[], elapsed:0
})

// Exercise many successive contacts with the game's drive equations.
function run(s, seconds, throttle=0, turn=0) {
  const keys={w:throttle>0, s:throttle<0, a:turn>0, d:turn<0}
  for (let i=0; i<seconds/dt; i++) {
    step(s,keys,dt)
    s.elapsed+=dt
    for (const v of [s.pos.x,s.pos.z,s.v,s.yaw,s.lateral]) assert.ok(Number.isFinite(v))
  }
}

test('Traffic approaching a parked driver stops in front, behind or across the lane',()=>{
  for (const angle of [0,PI/2,PI,-PI/2]) {
    const car=vehicle(20*sin(angle),20*cos(angle),angle,13)
    const s=driver(0,0,0,[car])
    run(s,6)
    assert.deepEqual(s.pos,{x:0,z:0})
    assert.ok(Math.hypot(car.p.position.x,car.p.position.z)>4.47)
    assert.equal(s.v,0)
  }
})

test('Head-on and rear-end contact allow immediate reverse',()=>{
  for (const dir of [0,PI]) {
    const car=vehicle(0,15,dir,dir===0?0:10)
    const s=driver(0,26,0,[car])
    s.v=39
    run(s,1,1)
    assert.ok(s.pos.z>=car.p.position.z+4.4699)
    assert.ok(abs(s.v)<.01)
    const start=s.pos.z
    run(s,1,-1)
    assert.ok(s.pos.z>start+2 && s.v<-3)
  }
})

test('A driver can steer around a stopped vehicle from rest',()=>{
  for (const turn of [1,-1]) {
    const s=driver(0,34.47,0,[vehicle(0,30)])
    run(s,1,1)
    run(s,2,1,turn)
    assert.ok(abs(s.pos.x)>2 && abs(s.yaw)>.5)
  }
})

test('Rear-ending moving traffic matches its speed, without trapping the player',()=>{
  const car=vehicle(0,20,0,11)
  const s=driver(0,28,0,[car])
  s.v=35
  run(s,.5,1)
  assert.ok(abs(s.v-11)<.01 && s.pos.z>=car.p.position.z+4.4699)
  run(s,1,-1)
  assert.ok(s.v<0 && s.pos.z>car.p.position.z+9)
})

test('A side swipe removes inward slip and preserves forward speed',()=>{
  const s=driver(1.9,25,0,[vehicle(0,25)])
  s.v=22
  s.lateral=-8
  resolveCollisions(s)
  assert.ok(s.pos.x>=2.019 && abs(s.lateral)<1e-8 && s.v===22)
  assert.ok(s.impact>0)
})

test('Impact at a curb permits turning under power or backing out',()=>{
  for (const direction of [1,-1]) {
    const s=driver(7.73,35,-PI/2)
    run(s,.4,1)
    assert.ok(s.pos.x<=7.731)
    run(s,2,1,direction)
    assert.ok(abs(s.pos.z-35)>2 && abs(s.yaw+PI/2)>.4)
  }
  const s=driver(-7.73,40,PI/2)
  run(s,.5,1)
  run(s,1,-1)
  assert.ok(s.pos.x>-6)
})

test('World boundaries contain the whole vehicle and allow reversing',()=>{
  for (const yaw of [0,PI/2,PI,-PI/2]) {
    const s=driver(-407*sin(yaw),-407*cos(yaw),yaw)
    s.v=64
    run(s,1,1)
    assert.ok(Math.hypot(s.pos.x,s.pos.z)<=407.74)
    run(s,1,-1)
    assert.ok(Math.hypot(s.pos.x,s.pos.z)<406)
  }
})

test('An overlap by the curb never puts the driver into a building',()=>{
  const car=vehicle(7.5,36)
  const s=driver(8.94,36,0,[car])
  resolveCollisions(s)
  assert.ok(s.pos.x<=8.94 && s.pos.x-car.p.position.x>=2.019)
  run(s,1,-1)
  assert.ok(s.pos.z>38)
})

test('Visibility comes back after wrapping at the world edge',()=>{
  const car=vehicle(0,-413.99,0,12)
  const s=driver(0,367,0,[car])
  car.p.visible=false
  updateTraffic(dt,s)
  assert.ok(car.p.visible && car.p.position.z>413 && car.p.position.z<=414)
})

test('AI waits for countdown, passes a stationary driver and finishes',()=>{
  const rival={...vehicle(-7,49),rival:true}
  const s=driver(0,-43,0,[rival])
  Object.assign(s,{racing:true,count:1,route:[[0,-100],[200,-100],[200,100],[-100,100],[-100,0],[0,0],[0,-100]]})
  run(s,.5)
  assert.equal(rival.p.position.z,49)
  s.count=0
  run(s,80)
  assert.deepEqual(s.pos,{x:0,z:-43})
  assert.ok(s.aiFinish>30 && s.aiFinish<80)
  assert.equal(rival.index,s.route.length)
  assert.equal(rival.p.visible,false)
})

test('Traffic lights alternate axes with amber and all-red clearance',()=>{
  const pair=t=>[trafficLight(t,false),trafficLight(t,true)]
  assert.deepEqual(pair(0),['green','red'])
  assert.deepEqual(pair(9),['amber','red'])
  assert.deepEqual(pair(11),['red','red'])
  assert.deepEqual(pair(14),['red','green'])
  assert.deepEqual(pair(23),['red','amber'])
  assert.deepEqual(pair(25),['red','red'])
  assert.deepEqual(pair(28),pair(0))
})

test('Faster cars brake into an ordered queue, then accelerate away together',()=>{
  const front=vehicle(-7,55,0,13), middle=vehicle(-7,74,0,14), back=vehicle(-7,94,0,15)
  const s=driver(-7,20,0,[middle,back,front])
  for (let i=0; i<12/dt; i++) {
    s.clock=i*dt
    const speeds=s.cars.map(c=>c.speed)
    updateTraffic(dt,s)
    for (let k=0;k<3;k++) {
      assert.ok(speeds[k]-s.cars[k].speed<=.07)
      assert.ok(s.cars[k].speed>=0)
    }
    assert.ok(back.p.position.z-middle.p.position.z>=4.59)
    assert.ok(middle.p.position.z-front.p.position.z>=4.59)
    assert.ok(front.p.position.z>=25)
  }
  assert.ok(s.cars.every(c=>c.speed<.02))
  s.pos.x=7
  for (let i=0;i<7/dt;i++) {
    s.clock=28+i*dt
    updateTraffic(dt,s)
  }
  assert.ok(s.cars.every(c=>c.speed>4))
})

test('Crossing streams take turns without clipping into one another',()=>{
  const north=vehicle(-7,45,0,11), east=vehicle(-45,-7,-PI/2,11)
  const s=driver(300,300,0,[north,east])
  for (let i=0;i<24/dt;i++) {
    s.clock=i*dt
    updateTraffic(dt,s)
    assert.ok(abs(north.p.position.z+7)>3.16 || abs(east.p.position.x+7)>3.16)
    if (s.clock<14) assert.ok(east.p.position.x<=-13.49)
    if (s.clock===8) assert.ok(north.p.position.z<-15)
  }
  assert.ok(east.p.position.x>10)
})

test('A car waiting within the intersection holds cross traffic on green',()=>{
  const stalled=vehicle(-7,0,0,0), east=vehicle(-42,-7,-PI/2,13)
  const s=driver(300,300,0,[stalled,east])
  for (let i=0;i<7/dt;i++) {
    s.clock=14+i*dt
    updateTraffic(dt,s)
  }
  assert.ok(east.p.position.x<=-13.49 && east.speed<.01)
})

test('Queue spacing is maintained across the city boundary',()=>{
  const front=vehicle(-7,407,0,0), back=vehicle(-7,-387,0,14)
  const s=driver(0,0,0,[front,back])
  for (let i=0;i<8/dt;i++) {
    updateTraffic(dt,s)
    const gap=(back.p.position.z-front.p.position.z+828)%828
    assert.ok(gap>4.59)
  }
  assert.ok(back.speed<.01)
})

test('Race starts have priority over ambient traffic and follow the race clock',()=>{
  const rival={...vehicle(-7,71),rival:true}, rear=vehicle(-7,100,0,12)
  const s=driver(-2.5,71,0,[rear,rival])
  Object.assign(s,{racing:true,count:3,route:[[0,-100],[200,-100],[200,100],[-100,100],[-100,0],[0,0],[0,-100]]})
  for (let i=0;i<75/dt&&!s.aiFinish;i++) {
    s.clock=i*dt
    s.count=Math.max(0,3-s.clock)
    s.elapsed=Math.max(0,s.clock-3)
    updateTraffic(dt,s)
    if (s.clock<3) assert.ok(rear.p.position.z>=77)
  }
  assert.ok(s.aiFinish>35 && s.aiFinish<60)
})
