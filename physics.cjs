const { updateTraffic, resolveCollisions } = require('./traffic.js')
const { PI, abs, cos, exp, max, min, round, sign, sin } = Math
const clamp = (n, lo, hi) => min(hi, max(lo, n))
const approach = (from, to, gain, dt) => from + (to-from)*(1-exp(-gain*dt))

function drive(s, keys, dt) {
  s.impact = max(0, s.impact-dt)
  const gas = keys.w ? 1 : 0, brake = keys.s ? 1 : 0
  const slide = keys[' '] && abs(s.v)>6
  s.steer = approach(s.steer, (keys.a?1:0)-(keys.d?1:0), 9, dt)

  const accel = gas*(s.v<0 ? 15 : 10.4) - brake*(s.v>0 ? 17 : 5)
    - s.v*abs(s.v)*.0021 - s.v*.026 - sign(s.v)*(.55+(slide?3:0))
  s.v = clamp(s.v+accel*dt,-11,66)
  if (!gas && !brake && abs(s.v)<.1) s.v=0

  const rate = s.steer*s.v*.182/(1+abs(s.v)*.085)*(slide ? 1.47 : 1)
  s.yaw += rate*dt
  s.lateral = approach(s.lateral,s.v*rate*(slide ? .49 : .044),slide?4:8,dt)
  const {pos} = s
  pos.x += (-sin(s.yaw)*s.v+cos(s.yaw)*s.lateral)*dt
  pos.z += (-cos(s.yaw)*s.v-sin(s.yaw)*s.lateral)*dt
  resolveCollisions(s,dt)
  s.distance += s.v*dt
  s.drift = slide ? abs(s.lateral) : 0

  s.roll = approach(s.roll,clamp(-rate*s.v*.003,-.096,.096),6,dt)
  s.pitch = approach(s.pitch,-accel*.0026,5,dt)
  const ground = sin(pos.x*2+pos.z*3)*.005+sin(pos.z+pos.x)*.006+(s.impact>0?.025:0)
  s.vertical += ((ground-s.bounce)*185-s.vertical*16)*dt
  s.bounce += s.vertical*dt
}

function suspension(s,dt) {
  const c=cos(s.yaw), t=sin(s.yaw)
  for (const spring of s.wheel) {
    const x = s.pos.x+spring.s*c+spring.z*t
    const z = s.pos.z+spring.z*c-spring.s*t
    const target = .008*sin(x*2+z*1.5)+.006*cos(z*3-x)+.013*(abs(z%10)<.12)
    spring.velocity += ((target-spring.travel)*580-30*spring.velocity)*dt
    spring.travel += spring.velocity*dt
  }
}

// Race timing and progression belong to the caller. Integrate at most 1/120 s
// per substep so contacts and springs remain stable on slower displays.
function step(s,keys,dt) {
  while (dt>0) {
    const h=min(dt,1/120)
    updateTraffic(h,s)
    if (s.count>0) {
      s.v=s.lateral=s.drift=0
    } else {
      drive(s,keys,h)
    }
    suspension(s,h)
    dt-=h
  }
}

function safeReset(s) {
  const {pos} = s
  let best, cost=Infinity
  // Search nearby travel lanes on both axes. Leave space to accelerate,
  // keep a clear rear for the chase camera and avoid spawning in a junction.
  for (const horizontal of [false,true]) {
    const along=horizontal?pos.x:pos.z, across=horizontal?pos.z:pos.x
    const road=clamp(round(across/100)*100,-400,400)
    for (const direction of [-1,1]) {
      const yaw=horizontal ? -direction*PI/2 : direction<0 ? 0 : PI
      const turnCost=32*(1-cos(s.yaw-yaw))
      for (const offset of [2.5,7]) {
        const lane=road+offset*direction*(horizontal?-1:1)
        const base=(lane-across)**2+turnCost
        if (base>=cost) continue
        for (let delta=-80;delta<=80;delta++) {
          const score=base+delta*delta
          if (score>=cost) continue
          const coord=along+delta
          if (abs(coord)>386 || coord*direction>355 || abs(coord-round(coord/100)*100)<14) continue
          const x=horizontal?coord:lane, z=horizontal?lane:coord
          const occupied=s.cars.some(car=>{
            if (car.rival && !car.p.visible) return false
            const q=car.p.position
            const forward=direction*(horizontal?q.x-x:q.z-z)
            const side=horizontal?q.z-z:q.x-x
            return abs(side)<3.6 && forward>-7 && forward<13
          })
          if (!occupied) {
            best={x,z,yaw}
            cost=score
          }
        }
      }
    }
  }
  if (!best) return false
  pos.x=best.x
  pos.z=best.z
  pos.y=0
  s.yaw=best.yaw
  s.v=s.steer=s.lateral=s.drift=s.impact=0
  s.pitch=s.roll=s.vertical=s.bounce=0
  for (const spring of s.wheel) spring.travel=spring.velocity=0
  return true
}

exports.step=step
exports.safeReset=safeReset
