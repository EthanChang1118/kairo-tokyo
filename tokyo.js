// Original street grid drawing on Nihonbashi shopfronts and Kanda's railway
// district. Local u is along the left-hand traffic lane. v points into the road.
export function buildTokyo(rand){
 const city={tokyo:true,blocks:[],props:[],houses:[],actors:[],falls:[],rails:[],signs:[],paint:[]}
 const {blocks,props,houses,actors,rails,signs,paint}=city
 const {sin,cos,PI}=Math
 for(let X=-350;X<400;X+=100)for(let Z=-350;Z<400;Z+=100){
  blocks.push({x:X,z:Z,wild:false})
  for(let i=0;i<4;i++){
   const a=i*PI/2,c=cos(a),b=sin(a)
   function pt(u,v,y=.17){return {x:X+c*u+b*v,z:Z-b*u+c*v,a,y}}
   const item=(type,u,v,scale,y=.17)=>props.push({...pt(u,v,y),type,scale,sy:scale,sz:scale})
   const rail=pt(0,39.94);rails.push(rail)
   const railSide=Z===-50&&i===2
   const commercial=Z>0&&X<100
   const front=(i===1&&X===-50||i===3&&X===50)&&Z===50
   const positions=i%2?[-18,0,18]:[-27,-9,9,27]
   for(const u of positions){
    const chance=rand()
    let type=chance<.32?'office':chance<(commercial?.84:.6)?'retail':'tenement'
    if(front)type=(i===1?['retail','office','tenement']:['office','retail','tenement'])[u/18+1]
    const seed=Math.floor(rand()*12)
    const label=front?(i===1?[4,0,3]:[6,11,7])[u/18+1]:seed
    const sy=.84+rand()*.32
    houses.push({...pt(u,railSide?27:30),type,scale:1,sz:1,sy,label})
    if(railSide)continue
    if(rand()<.24)item('kiosk',u-5,36.8,.94)
    const count=rand()<(commercial?.62:.25)?2:1
    for(let j=0;j<count;j++){
     const start=u-5+10*rand()
     actors.push({...pt(start,36.93+rand()*1.12),a:a+PI/2,type:rand()>.5?'clerk':'local',travel:3+rand()*4,phase:rand()*6.28})
    }
    if(rand()<.73||front)item('tree',u+3,38.52,.62+rand()*.23)
   }
   if(!railSide)for(const u of [-27,13])item('lamp',u,39.45,.96)
   if(Math.abs(rail.x)<398&&Math.abs(rail.z)<398){
    // Separate through/turn arrows at each stop line.
    for(const u of [6,26])for(const v of [3.48,7.68])paint.push({...pt(u,39.94+v,.026),turn:v<5?-1:1})
    const major=Math.abs(rail.x)<12||Math.abs(rail.z)<12
    if((major&&(i!==3||Z!==50))||(!major&&rand()<.17))signs.push({...pt(2,39.94+4.12,6.48),type:'guide',variant:(i+3)%4,w:5.85,h:2.28})
    if(rand()<.51||front)signs.push({...pt(-6,39.69,3.31),type:'limit',variant:0,w:.76,h:1.79})
    signs.push({...pt(35,39.94+3.48,5.73),type:'block',variant:(i+Math.round((X+350)/100))%4,w:2.31,h:.61})
   }
  }
 }
 // Elevated commuter line crosses the route just north of the first signal.
 for(let x=-437.5;x<450;x+=25)props.push({type:'track',x,y:10.6,z:-87,a:0,scale:1,sy:1,sz:1})
 for(let x=-350;x<400;x+=100)for(const dx of [-25,25])props.push({type:'pier',x:x+dx,y:0,z:-87,a:0,scale:1,sy:.96,sz:1})
 return city
}

export const panels={
 office:[[0,4.12,6.03,8.1,.92,false]],
 tenement:[[-3.4,3.48,6.03,8.3,.91,false],[2.9,8.55,6.03,1.45,7.3,true]],
 retail:[[-4.6,3.4,6.03,7.84,.98,false],[7.55,9.45,6.03,1.69,9.3,true],[4.45,3.67,6.03,7.65,1.05,false,5]],
 arcade:[[-6.55,10.2,6.72,2.05,8.2,true],[1.05,3.78,6.73,8.1,.96,false]],
 tower:[[4.9,15,6.79,5.4,10.6,true],[-3.1,4,6.79,9,1.02,false]]
}
export function trafficModel(s,car){
 if(!s.tokyo||car.rival)return 'sedan'
 return car.color===3?'taxi':car.color===2?'van':'sedan'
}
export function laneArrow(turn){
 // Local points in metres. Each arrow points along the positive u axis.
 return [[[-2.45,-.085],[1.05,-.085],[.93,-.32],[2.6,0],[.93,.32],[1.05,.085],[-2.45,.085]],
 [[-1.16,0],[-.41,turn*.71],[-.79,turn*.77],[.26,turn*.94],[-.15,turn*.37],[-.18,turn*.58],[-.87,0]]]
}
