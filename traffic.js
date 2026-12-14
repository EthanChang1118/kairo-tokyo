// Coordinates are metres. Local -Z is forward and local +X points right.
const { abs, atan2, cos, hypot, max, min, round, sign, sin } = Math
const playerWidth = 1.06, playerLength = 2.27 // half extents
const npcWidth = .96, npcLength = 2.2
const roadOffset = n => n - round(n / 100) * 100

// Test the four separating axes of the two oriented vehicle rectangles.
// The contact normal points from the other vehicle towards the player.
function contact(state, p) {
  const x = state.pos.x - p.position.x, z = state.pos.z - p.position.z
  if (abs(x) > 5 || abs(z) > 5) return null
  const s = sin(state.yaw), c = cos(state.yaw), t = sin(p.rotation.y), d = cos(p.rotation.y)
  const parallel = abs(c*d + s*t), cross = abs(s*d - c*t)
  let depth = Infinity, nx, nz
  function overlap(ax, az, radius) {
    const distance = x*ax + z*az
    const amount = radius - abs(distance)
    if (amount <= 1e-8) return false
    if (amount < depth) {
      depth = amount
      const direction = distance < 0 ? -1 : 1
      nx = ax * direction
      nz = az * direction
    }
    return true
  }
  if (!overlap(c, -s, playerWidth + npcWidth*parallel + npcLength*cross) ||
      !overlap(s, c, playerLength + npcLength*parallel + npcWidth*cross) ||
      !overlap(d, -t, npcWidth + playerWidth*parallel + playerLength*cross) ||
      !overlap(t, d, npcLength + playerLength*parallel + playerWidth*cross)) return null
  return {depth, nx, nz}
}

// An NPC may brake or pull aside but never tow the player along its path.
function advanceRival(car, state, dt, heading, speed) {
  const p = car.p, q = p.position, s = sin(heading), c = cos(heading)
  const dx = state.pos.x - q.x, dz = state.pos.z - q.z
  let step = speed * dt, shift = 0
  if (abs(dx) < 35 && abs(dz) < 35) {
    const ahead = -s*dx - c*dz, side = c*dx - s*dz
    const parallel = abs(cos(state.yaw - heading)), cross = abs(sin(state.yaw - heading))
    const clearance = playerWidth*parallel + playerLength*cross + npcWidth
    if (ahead > 0 && ahead < 28 && abs(side) < clearance + .35) {
      const gap = ahead - npcLength - playerLength*parallel - playerWidth*cross
      step = min(step, max(0, gap - 1.5) * 1.8 * dt)
      // Racers can pass a stationary driver. Lane traffic waits at a safe gap.
      if (gap < 11) {
        // Only the road's transverse axis measures distance to the kerb.
        // Using both would reverse the passing side at block midpoints.
        const lane = abs(c) >= abs(s) ? roadOffset(q.x)*sign(c) : -roadOffset(q.z)*sign(s)
        const obstacle = lane + side
        const direction = abs(obstacle) + clearance + .5 > 7
          ? -sign(obstacle) : side > 0 ? -1 : 1
        if (gap < 0 && side*direction > 0) {
          // A reset can leave a racer squeezed against the outer kerb.
          // Back up before trying to cross to the free side of the lane.
          step = -3 * dt
        } else {
          shift = direction * min(5 * dt, max(0,7 - direction*lane))
        }
      }
    }
  }
  q.x += -s*step + c*shift
  q.z += -c*step - s*shift
  car.vx = (-s*step + c*shift) / dt
  car.vz = (-c*step - s*shift) / dt
  // An overlap can occur at a reset, when turning, or near a wrap point.
  const hit = contact(state, p)
  if (hit) {
    q.x -= hit.nx*(hit.depth + .001)
    q.z -= hit.nz*(hit.depth + .001)
  }
}

// Green 9 s, amber 2 s and an all-red clearance interval of 3 s.
// Renderers use this same clock for the pair of opposing signal heads.
function trafficLight(clock, horizontal=false) {
  const phase=(clock+(horizontal ? 14 : 0))%28
  return phase<9 ? 'green' : phase<11 ? 'amber' : 'red'
}

// Each street is a 828 m loop. Cache the few cars assigned to each lane so
// finding the next bumper is local, including on either side of the wrap.
const cache=new WeakMap()
function lanePlan(cars) {
  const prior=cache.get(cars)
  if (prior && prior.size===cars.length) return prior
  const lanes=new Map()
  const plan={size:cars.length, occupied:new Uint8Array(81), rival:null}
  for (const car of cars) {
    if (car.rival) {
      plan.rival=car
      continue
    }
    const horizontal=abs(sin(car.dir))>.5
    const direction=sign(horizontal ? -sin(car.dir) : -cos(car.dir))
    const axis=horizontal?'x':'z', side=horizontal?'z':'x'
    const across=car.p.position[side]
    const id=axis+direction+':'+round(across)
    if (!lanes.has(id)) lanes.set(id,{
      axis,side,direction,horizontal,street:round(across/100),cars:[]
    })
    lanes.get(id).cars.push({car,cruise:car.speed,progress:0})
  }
  plan.lanes=Array.from(lanes.values())
  cache.set(cars,plan)
  return plan
}
const byPosition=(a,b)=>a.progress-b.progress
function cell(lane,block) {
  return lane.horizontal ? 40+lane.street*9+block : 40+block*9+lane.street
}

function advanceLane(lane,dt,state,occupied,light,rival) {
  const {cars,horizontal,axis,side,direction}=lane
  const forward=direction*(horizontal ? -sin(state.yaw) : -cos(state.yaw))
  const right=direction*(horizontal ? cos(state.yaw) : -sin(state.yaw))
  const extent=npcLength+playerLength*abs(forward)+playerWidth*abs(right)
  const width=npcWidth+playerWidth*abs(forward)+playerLength*abs(right)
  const playerSpeed=max(0,state.v*forward + state.lateral*right)
  for (let i=0; i<cars.length; i++) {
    const entry=cars[i], car=entry.car, q=car.p.position, u=entry.progress
    const leader=cars[(i+1)%cars.length]
    const spacing=leader.progress-u+(i+1===cars.length?828:0)
    // Braking envelope with 0.65 s of following time and 4 m/s² comfort
    // deceleration. Cap travel separately for abrupt stops and resets.
    let gap=spacing-5.8
    let target=min(entry.cruise, max(0,Math.sqrt(6.76+leader.car.speed**2+8*max(0,gap))-2.6))
    let limit=spacing-4.6
    const ahead=(state.pos[axis]-q[axis])*direction
    if (ahead>0 && ahead<50 && abs(state.pos[side]-q[side])<width+.3) {
      gap=ahead-extent-1.5
      target=min(target,Math.sqrt(playerSpeed**2+8*max(0,gap)))
      limit=min(limit,max(0,gap))
    }
    if (rival && rival.p.visible) {
      const other=rival.p.position
      const distance=(other[axis]-q[axis])*direction
      if (distance>0 && distance<45 && abs(other[side]-q[side])<2.6) {
        const leaving=max(0,direction*(horizontal?rival.vx:rival.vz) || 0)
        gap=max(0,distance-6)
        target=min(target,Math.sqrt(leaving**2+8*gap))
        limit=min(limit,gap)
      }
    }

    // Committed cars clear the intersection. Entrants wait for vehicles
    // already crossing, even when a queue lasted through a light change.
    const junction=u>388 ? 428 : Math.ceil((u+12)/100)*100
    const line=junction-u-13.5
    if (line>=0 && line<45) {
      const block=(junction===428?-4:junction/100)*direction
      const occupiedBy=occupied[cell(lane,block)]
      const mustWait=occupiedBy & (horizontal?6:5)
      const canBrake=car.speed**2<10*line
      if (mustWait || light==='red' || (light==='amber' && canBrake)) {
        target=min(target,Math.sqrt(8*line))
        limit=min(limit,line)
      }
    }
    // Smooth the approach to a queue without braking cars already clear.
    const speed=max(car.speed-6*dt,min(car.speed+3*dt,target))
    const distance=min(speed*dt,limit)
    car.speed=max(0,distance/dt)
    car.vx=horizontal?car.speed*direction:0
    car.vz=horizontal?0:car.speed*direction
    q[axis]+=direction*distance
    if (abs(q[axis])>414) q[axis]-=sign(q[axis])*828
    car.p.visible=(q.x-state.pos.x)**2+(q.z-state.pos.z)**2<155**2
    // Handle a player reset or pivot into an NPC between simulation steps.
    const hit=contact(state,car.p)
    if (hit) {
      q.x-=hit.nx*(hit.depth+.001)
      q.z-=hit.nz*(hit.depth+.001)
    }
  }
}

function moveRival(car,state,dt) {
  const p=car.p, q=p.position
  if (!state.racing || state.aiFinish || car.index>=state.route.length) {
    p.visible=false
    return
  }
  p.visible=true
  if (state.count>0) {
    car.vx=car.vz=0
    return
  }
  const [x,z]=state.route[car.index]
  const distance=hypot(q.x-x,q.z-z)
  const blocked=hypot(state.pos.x-x,state.pos.z-z)<12
  if (distance<=(blocked?12:3)) {
    if (++car.index===state.route.length) {
      state.aiFinish=state.elapsed||dt
      p.visible=false
    }
    return
  }
  // Approach the middle of the road early rather than staying in the
  // starting lane for a whole block alongside stopped commuter traffic.
  const dx=q.x-x, dz=q.z-z
  const heading=abs(dx)<9 && abs(dz)>36
    ? atan2(dx,sign(dz)*36)
    : abs(dz)<9 && abs(dx)>36 ? atan2(sign(dx)*36,dz) : atan2(dx,dz)
  const delta=heading-p.rotation.y
  p.rotation.y+=atan2(sin(delta),cos(delta))*min(1,dt*6)
  car.speed=min(car.speed+dt*7,14+min(14,distance*.42))
  advanceRival(car,state,dt,heading,min(car.speed,distance/dt))
}

function updateTraffic(dt,state) {
  if (dt<=0) return
  const {lanes,occupied,rival}=lanePlan(state.cars)
  occupied.fill(0)
  for (const lane of lanes) {
    for (const entry of lane.cars) {
      const coord=entry.car.p.position[lane.axis]
      entry.progress=coord*lane.direction
      if (abs(roadOffset(coord))<11) {
        occupied[cell(lane,round(coord/100))]|=lane.horizontal?1:2
      }
    }
    lane.cars.sort(byPosition)
  }
  if (rival) {
    moveRival(rival,state,dt)
    if (rival.p.visible) {
      const {x,z}=rival.p.position
      occupied[40+round(x/100)+9*round(z/100)]|=4
    }
  }
  for (const lane of lanes) {
    const light=state.clock===undefined?'green':trafficLight(state.clock,lane.horizontal)
    advanceLane(lane,dt,state,occupied,light,rival)
  }
}

// Remove only the part of the player's velocity directed into a barrier.
// A receding car can be followed, but approaching traffic cannot push us.
function stopInto(state, dt, nx, nz, car) {
  const c = cos(state.yaw), s = sin(state.yaw)
  const forward = -nx*s - nz*c, right = nx*c - nz*s
  const receding = car ? max(0, -(car.vx || 0)*nx - (car.vz || 0)*nz) : 0
  const closing = -forward*state.v - right*state.lateral - receding
  if (closing <= 0) return
  const prior = state.v
  state.v += forward*closing
  state.lateral += right*closing
  if (closing > 1.25) state.impact = max(state.impact, car ? .3 : .17)
  // At a dead stop the normal steering model produces zero yaw. Let the
  // tires scrub while the driver holds the accelerator and steers away.
  if (state.steer && abs(prior) < 2 && abs(forward) > .65 && prior*forward < 0) {
    state.yaw += sign(prior)*state.steer*.95*dt
  }
}

function stayOnRoad(state, dt) {
  const p = state.pos, s = abs(sin(state.yaw)), c = abs(cos(state.yaw))
  const ex = s*playerLength + c*playerWidth, ez = c*playerLength + s*playerWidth
  const x = roadOffset(p.x), z = roadOffset(p.z)
  const ox = abs(x) + ex - 10, oz = abs(z) + ez - 10
  if (ox > 0 && oz > 0) {
    if (ox < oz) {
      p.x -= sign(x)*ox
      if (dt) stopInto(state, dt, -sign(x), 0)
    } else {
      p.z -= sign(z)*oz
      if (dt) stopInto(state, dt, 0, -sign(z))
    }
  }
  const maxX = min(408,410-ex), maxZ = min(408,410-ez)
  if (abs(p.x) > maxX) {
    p.x = sign(p.x)*maxX
    if (dt) stopInto(state, dt, -sign(p.x), 0)
  }
  if (abs(p.z) > maxZ) {
    p.z = sign(p.z)*maxZ
    if (dt) stopInto(state, dt, 0, -sign(p.z))
  }
}

function resolveCollisions(state, dt=state.dt || 1/120) {
  stayOnRoad(state, dt)
  for (const car of state.cars) {
    if (!car.p.visible) continue
    const hit = contact(state, car.p)
    if (!hit) continue
    stopInto(state, dt, hit.nx, hit.nz, car)
    state.pos.x += hit.nx * hit.depth
    state.pos.z += hit.nz * hit.depth
    // When boxed in, yield the remaining space from the other car. The
    // player always stays inside the street, even after steering on contact.
    stayOnRoad(state, 0)
    const remaining = contact(state, car.p)
    if (remaining) {
      car.p.position.x -= remaining.nx*(remaining.depth + .001)
      car.p.position.z -= remaining.nz*(remaining.depth + .001)
    }
  }
}

exports.trafficLight = trafficLight
exports.updateTraffic = updateTraffic
exports.resolveCollisions = resolveCollisions
