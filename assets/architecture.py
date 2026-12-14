"""KAIRO Bay District / city kit. Run with blender -b -P assets/architecture.py
Metric units. Street frontage faces -Y, Z up. Each object can be instanced separately.
"""
import bpy
import os
from random import Random
from math import pi, sin, cos, tau
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.render.engine='CYCLES'
scene.cycles.samples=16
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Twilight')
scene.world.color=(.34,.43,.57)
scene.view_settings.view_transform='AgX'
seed=Random(935)
pick=seed.choice
matlist=[]
def mat(name,hexstr,metal=0,rough=.55,emission=0):
    v=[int(hexstr[j:j+2],16)/255 for j in (0,2,4)]
    rgba=[((c+.055)/1.055)**2.4 if c>.04045 else c/12.92 for c in v]+[1]
    m=bpy.data.materials.new(name)
    m.diffuse_color=rgba
    m.metallic=metal
    m.roughness=rough
    m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF').inputs
    p['Base Color'].default_value=rgba
    p['Roughness'].default_value=rough
    p['Metallic'].default_value=metal
    if emission:
        p['Emission Color'].default_value=rgba
        p['Emission Strength'].default_value=emission
        m['glow']=1
    matlist.append(m)
    return len(matlist)-1
carbon=mat('Blackened steel','181929',.71,.31)
shadow=mat('Recess','090f1e')
glass=mat('Low E violet mirror','293455',.62,.15)
glint=mat('Blue prism','456583',.64,.12)
verdigris=mat('Oxidised copper','42787c',.35)
tarnish=mat('Copper trim','b37748',.77,.33)
patina=mat('Moisture stain','574957',.14)
porcelain=mat('Ceramic tiles','c3c3c4',.06,.36)
bone=mat('Limestone','958e93')
slate=mat('Blue steel','364265',.4,.24)
steel=mat('Galvanised edges','7d8eae',.68,.29)
basalt=mat('Basalt','343241')
white=mat('Lunar paint','dadfea',.19,.23)
scarlet=mat('Vermilion lacquer','bf2338',.31,.15)
teal=mat('Teal lacquer','067898',.45,.25)
cedar=mat('Cedar shutters','794731')
lacquer=mat('Blackwood','452a33')
candy=mat('Neon red tubing','ff3f56',emission=3)
lemon=mat('Lamp phosphor','fff4cf',emission=2.2)
juice=mat('Old light bulb','ffb45d',emission=2)
electric=mat('Arc light','39ffff',emission=2.5)
blue=mat('Calibration light','3c8bff',emission=1.8)
purple=mat('UV gasket','b27af8',emission=1.8)
rose=mat('Rose light','f247a2',emission=1.8)
signal=mat('Beacon','ff4025',emission=4)
deepamber=mat('Rice paper','ce7550',emission=.52)
silk=mat('Shop interior','ffe19c',emission=.85)
aqua=mat('Street display','0f9bb4',emission=.8)
ruby=mat('Karaoke light box','c71c4d',emission=.65)
indigo=mat('Video wall','353186',emission=.68)
office=mat('Office daylight','94d6f7',emission=.96)
sleep=mat('Residential light','9d8071',emission=.42)
neonWindows=[glass,glass,glint,glint,glass,office,office,deepamber,silk,sleep]
def begin(prefix,offset):
    global verts,faces,ids,name,location
    verts=[];faces=[];ids=[];name=prefix;location=offset
def face(m,*points):
    s=len(verts);verts.extend(points)
    faces.append(tuple(s+i for i in range(len(points))))
    ids.append(m)
def solid(m,base,top):
    # Counterclockwise perimeter viewed from outside the top.
    n=len(base);a=len(verts);b=a+n
    verts.extend(base);verts.extend(top)
    faces.extend([tuple(reversed(range(a,b))),tuple(range(b,b+n))]);ids.extend([m,m])
    for i in range(n):
        j=(i+1)%n
        faces.append((a+i,a+j,b+j,b+i));ids.append(m)
def shape(w,d,c):
    x,y=w*.5,d*.5
    if c:
        return [(-x+c,-y),(x-c,-y),(x,-y+c),(x,y-c),(x-c,y),(-x+c,y),(-x,y-c),(-x,-y+c)]
    return [(-x,-y),(x,-y),(x,y),(-x,y)]
def b(m,x,y,z,w,d,h,c=0):
    s=shape(w,d,c)
    solid(m,[(x+i,y+j,z-h*.5) for i,j in s],[(x+i,y+j,z+h*.5) for i,j in s])
def panel(m,x,y,z,w,d,h,c=0):
    s=shape(w,h,c)
    solid(m,[(x+i,y+d*.5,z+j) for i,j in s],[(x+i,y-d*.5,z+j) for i,j in s])
def tile(m,x,y,z,w,h):
    a,d=w/2,h/2
    face(m,(x-a,y,z-d),(x+a,y,z-d),(x+a,y,z+d),(x-a,y,z+d))
def beam(m,p,q,r,sides=6,endr=None):
    p,q=Vector(p),Vector(q)
    axis=(q-p).normalized()
    t=axis.orthogonal().normalized()
    u=axis.cross(t)
    s=[cos(tau*i/sides)*t+sin(tau*i/sides)*u for i in range(sides)]
    solid(m,[tuple(p+r*a) for a in s],[tuple(q+(endr if endr!=None else r)*a) for a in s])
def ring(m,x,y,z,r,w,n=12):
    for i in range(n):
        a,b=tau*i/n,tau*(i+1)/n
        face(m,*[(x+cos(t)*d,y,z+sin(t)*d) for t,d in [(a,r-w),(a,r),(b,r),(b,r-w)]])
def finish():
    me=bpy.data.meshes.new(name)
    me.from_pydata(verts,[],faces)
    assert not me.validate()
    me.update()
    used=sorted(set(ids))
    for i in used:me.materials.append(matlist[i])
    me.polygons.foreach_set('material_index',[used.index(i) for i in ids])
    obj=bpy.data.objects.new(name,me)
    scene.collection.objects.link(obj)
    obj.location=location;obj['origin']=location
    me.calc_loop_triangles()
    print(name, len(me.loop_triangles),'triangles',len(used),'materials',flush=True)
    return obj

def sideglass(w,y,z,h,n,cx=0):
    for sign in [-1,1]:
        x=cx+sign*w*.5
        for i in range(n):
            a=(i-n/2)*9/n+y+.08
            d=a+9/n-.15
            t=[(x,a,z-h/2),(x,d,z-h/2),(x,d,z+h/2),(x,a,z+h/2)]
            face(pick(neonWindows),*(t if sign>0 else t[::-1]))
def street_returns(x,width,cy,tone):
    # Side walls are visible down the side streets. Roll-up shutter,
    # paired display windows, recessed delivery door and continuous strip lighting.
    for sign in [-1,1]:
        def decal(m,y,z,w,h,depth=.011):
            xx=sign*(x+depth)
            y0,y1=cy+y-.5*w,cy+y+.5*w
            z0,z1=z-.5*h,z+.5*h
            q=[(xx,y0,z0),(xx,y1,z0),(xx,y1,z1),(xx,y0,z1)]
            face(m,*(q if sign>0 else q[::-1]))
        for i in range(6):
            y=-4.11+i*.99
            decal(glint if tone==electric else deepamber,y,1.81,.932,2.55)
            decal(glass if tone==electric else silk,y,2.45,.903,1.09,.023)
            decal(carbon,y,1.93,.962,.076,.038)
            decal(lemon,y,2.86,.852,.063,.039)
            decal(slate,y,.76,.932,.56,.024)
        for i in range(4):
            b(steel,x*sign,cy-4.618+1.98*i,1.75,.14,.104,3.44)
        b(slate,sign*(x-.1),cy-1.654,3.32,.51,6.17,.45,.04)
        b(tone,sign*(x+.16),cy-1.654,3.27,.056,6.03,.093)
        decal(shadow,3.01,1.43,2.683,2.86)
        for i in range(15):decal(patina,3.01,.112+.174*i,2.57,.144,.021)
        for i in [-1,1]:
            b(slate,sign*x,cy+3.01+i*1.377,1.4,.158,.125,2.8)
        b(steel,sign*x,cy+3.01,2.897,.254,2.897,.245)
        decal(juice,3.01,3.42,1.02,.15)
        b(carbon,sign*x,cy,3.92,.121,width,.594)
        for k in range(16):decal(tone,k*.495-4.22,3.92,.309,.117,.077)
def rail(x,y,z,w,n):
    b(steel,x,y,z+1.06,w,.065,.08)
    for i in range(n+1):b(carbon,x+(i/n-.5)*w,y,z+.52,.065,.058,1.04)
    b(glint,x,y+.04,z+.47,w,.035,.8)
    tile(verdigris,x,y+.019,z+.32,w,.48)
def potrack(x,y,z,w):
    b(carbon,x,y,z+.27,w,1.32,.54,.13)
    b(patina,x,y,z+.508,w+.08,1.39,.115,.19)
    b(shadow,x,y,z+.57,w-.26,1.15,.04,.14)
    b(tarnish,x,y-.669,z+.21,w-.31,.046,.036)
def radio(x,y,z,h):
    b(slate,x,y,z+.6,1.2,1.2,1.2,.19)
    beam(steel,(x,y,z+1.2),(x,y,z+h),.125,7,.039)
    for i in [-1,1]:
        beam(carbon,(x+i*.74,y,z),(x,y,z+h*.65),.042,5)
    for i in [.57,.72,.82]:
        b(steel,x,y,z+h*i,2.1,.07,.08)
    beam(signal,(x,y,z+h-.17),(x,y,z+h+.08),.087)
def vent(x,y,z,w,h):
    b(steel,x,y+.32,z,w,.64,h,.08)
    tile(carbon,x,y-.005,z,w-.14,h-.16)
    for k in range(9):tile(steel,x,y-.01,z+(.12*k-.48)*(h-.25),w-.18,.034)
def fan(x,y,z):
    b(bone,x,y+.36,z,1.62,.72,1.08,.1)
    tile(carbon,x-.23,y-.01,z,1,1)
    ring(shadow,x-.23,y-.025,z,.49,.48,16)
    for i in range(6):
        a=tau*i/6
        face(slate,*[(x-.23+r*cos(a+t),y-.032,z+r*sin(a+t)) for t,r in [(0,.07),(.21,.43),(.61,.423),(.86,.11)]])
    ring(steel,x-.23,y-.036,z,.451,.04,18)
    for i in range(8):
        tile(patina,x+.52,y-.023,z+i*.08-.28,.35,.04)
    tile(candy,x+.52,y-.014,z+.394,.14,.033)
def lantern(x,y,z,r):
    beam(carbon,(x,y,z+.35),(x,y,z+.59),.036,5)
    for a,d,r0,r1,m in [(-.46,-.36,.15,.15,carbon),(-.36,-.21,.135,r,candy),(-.21,.21,r,r,candy),(.21,.36,r,.135,candy),(.36,.46,.15,.15,carbon)]:
        beam(m,(x,y,z+a),(x,y,z+d),r0,8,r1)
    for k in [-.18,0,.18]:tile(silk,x,y-r-.013,z+k,.12,.069)
def canopy(x,y,z,w,d,m,em):
    b(carbon,x,y,z,w,d,.22,.09)
    b(m,x,y-d*.5,z,w,.08,.136)
    b(em,x,y-d*.5-.047,z-.045,w-.12,.032,.039)
    for a in [x-w*.43,x+w*.43]:
        beam(tarnish,(a,y+d*.46,z+.62),(a,y-d*.45,z+.053),.034,5)
def shop(x,y,w,m):
    b(lacquer,x,y+.31,1.66,w,.65,3.32)
    for i in range(8):
        a=x+(i-3.5)*w/8
        tile(m,a,y-.02,1.88,w/8-.054,2.61)
        tile(pick([silk,juice,deepamber]),a,y-.023,2.8,w/8-.07,.59)
        if i in [3,4]:continue
        for k in range(3):
            for j in range(3):
                tile(pick([cedar,scarlet,teal,tarnish,glass,verdigris,porcelain]),a+(j-1)*w/28,y-.034,.93+.49*k,w/36,seed.uniform(.18,.39))
    for i in range(9):
        b(cedar,x+w*(i/8-.5),y-.061,1.65,.067,.102,3.3)
    for k in range(3):
        for a in [-1,1]:
            b(lacquer,x+a*.309*w,y-.062,.71+.48*k,w*.367,.07,.074)
    for i in [-1,1]:
        b(tarnish,x+i*.125,y-.143,1.22,.044,.05,.59)
    b(lacquer,x,y-.083,2.56,w,.08,.12)
    b(lemon,x,y-.123,3.06,w-.13,.056,.07)
    b(basalt,x,y-.14,.086,w,.37,.17)
def sign(x,y,z,w,h,m,trim):
    panel(carbon,x,y+.164,z,w+.26,.32,h+.27,.12)
    panel(trim,x,y+.035,z,w+.105,.076,h+.114,.046)
    tile(m,x,y-.006,z,w,h)
    for s in [-1,1]:
        tile(carbon,x+(w*.5+.086)*s,y-.015,z,.089,h*.58)

# Izakaya and stacked retail / residential.
begin('arcade_Kasumi',(-11,0,0))
b(basalt,0,.31,2.24,17.93,11.32,4.48,.13)
street_returns(8.965,10.5,.31,juice)
shop(-4.5,-5.89,8.15,deepamber)
shop(4.42,-5.89,8.35,silk)
for x in [-8.68,-.1,8.68]:
    b(lacquer,x,-5.68,1.69,.47,1.08,3.38,.051)
    b(tarnish,x,-6.229,1.68,.057,.04,3.16)
# Tokonoma light boards and noren.
for j in range(5):
    x=-7.76+j*.67
    b(verdigris,x,-6.273,2.77,.642,.03,.72)
    ring(silk,x,-6.291,2.77,.165,.027,10)
    tile(silk,x,-6.295,2.77,.124,.04)
for j in range(4):lantern(5.82+j*.75,-6.34,2.83,.22)
for s in [-1,1]:
    canopy(s*4.47,-5.994,3.224,8.92,1.32,tarnish,lemon)
    canopy(s*4.47,-5.89,4.402,8.91,1.58,slate,juice)
b(lacquer,0,-5.93,3.79,17.91,1.03,1)
sign(1.05,-6.58,3.78,8.10,.96,silk,tarnish)
for i in range(17):b(cedar,-8.67+i*.32,-6.48,3.79,.144,.19,.93)
for i in range(12):b(cedar,5.54+i*.277,-6.48,3.79,.14,.18,.87)
# Top floor different construction, service stacks down the right.
b(slate,0,.63,14.6,17.88,10.72,20.3,.25)
for j in range(6):
    z=4.49+j*3.35
    sideglass(17.91,.62,z+1.62,2.29,8)
    b(verdigris if j%2==0 else basalt,0,.335,z+.09,17.96,11.32,.23,.15)
    b(porcelain,0,-5.285,z+.1,17.69,.19,.14)
    for i in range(13):
        x=-8.08+i*1.114
        m=pick(neonWindows)
        tile(m,x,-4.75,z+1.71,1.02,2.42)
        tile(glint if m==glass else m,x,-4.766,z+2.67,1.02,.34)
        tile(carbon,x,-4.79,z+2.46,1.04,.084)
        if m in (silk,office,deepamber):tile(lemon,x,-4.788,z+2.74,.79,.063)
    for k in range(4):
        b(patina,-8.71+k*4.48,-4.837,z+1.69,.16,.34,3.26)
    if j in (0,2,4):
        b(slate,-1.37,-5.46,z+.055,14.92,1.73,.24)
        rail(-1.37,-6.24,z+.17,14.81,12)
        b(electric,-1.37,-6.33,z+.063,14.83,.03,.05)
        potrack(-2.79 if j!=2 else 2.1,-5.77,z+.175,4.65)
    else:
        for k in [0,2]:
            b(patina,-6.3+k*4.83,-5.23,z+.1,4.54,1.22,.29)
            b(steel,-6.3+k*4.83,-5.86,z+.21,4.55,.082,.06)
        fan(7.23,-5.572,z+1.35)
        vent(7.23,-5.33,z+2.57,1.61,.75)
b(verdigris,7.49,-4.896,14.69,2.99,.25,20.4)
for x in [6.17,8.34,8.58]:
    beam(tarnish,(x,-5.63,4.55),(x,-5.63,24.79),.089,8)
    for j in range(6):
        b(steel,x,-5.38,j*3.35+4.8,.237,.81,.104)
for j in range(3):
    z=6.6+j*6.7
    vent(7.19,-5.8,z,1.55,2.09)
    tile(signal,7.77,-5.83,z-.84,.24,.078)
sign(-6.55,-6.56,10.2,2.05,8.2,ruby,candy)
sign(4.23,-6.41,15.72,1.08,6.32,aqua,electric)
for k in range(4):
    ring(lemon,4.23,-6.43,13.66+k*1.39,.39,.062)
    tile(lemon,4.23,-6.44,13.36+k*1.39,.46,.04)
b(carbon,0,.1,24.89,17.98,11.76,.35,.22)
b(steel,-1.2,-5.816,24.966,15.28,.14,.141)
rail(-2,-5.64,25.08,13,9)
potrack(2.43,-4.94,25.08,5.55)
b(patina,-3.4,.01,26.52,8.97,7.25,2.92,.24)
vent(-3.96,-3.966,26.52,6.62,2.13)
b(basalt,-3.43,.01,28.03,9.37,7.65,.26,.24)
radio(-6.16,-1.26,28.15,3.42)
for y in [-1.85,2.45]:
    beam(steel,(5.48,y,25.05),(5.48,y,27.24),1.62,11)
    beam(slate,(5.48,y,27.21),(5.48,y,27.75),1.67,11,.63)
    beam(tarnish,(5.48,y,26.65),(5.48,y,26.77),1.65,11)
finish()

# Shinonome, an emergency communications and residential spine.
begin('tower_Shinonome',(11,0,0))
b(basalt,.31,.69,28.9,16.9,10.31,57.8,.44)
b(carbon,0,.06,2.72,17.97,11.86,5.44,.58)
street_returns(8.985,10.4,.06,electric)
# Pavement level guidance lights, sheltered lobby and reinforced lock doors.
for i in range(12):
    x=-8.01+i*1.43
    b(glass,x,-5.94,1.68,1.33,.18,3.23)
    tile(glint,x,-6.04,1.17,1.28,1.65)
    tile(office,x,-6.05,2.89,1.31,.47)
    tile(electric,x,-6.055,1.36,1.3,.06)
for x in [-6.7,-3.9,-1.1,1.7,4.52,7.35]:
    b(slate,x,-6.06,1.71,.38,.47,3.42,.1)
    b(steel,x,-6.299,1.7,.089,.041,3.07)
    b(electric,x,-6.325,.6,.068,.021,.69)
canopy(-3.1,-6.09,3.396,10.71,1.27,slate,electric)
sign(-3.1,-6.64,4,9,1.02,aqua,steel)
b(basalt,0,-5.46,4.89,17.76,1.5,.58)
for i in range(15):b(steel,2.28+i*.431,-6.185,3.985,.071,.45,1.207)
for i in [-7.94,.96,2.78,6.68]:
    beam(carbon,(i,-6.63,0),(i,-6.63,.93),.12)
    beam(lemon,(i,-6.63,.79),(i,-6.63,.883),.125)
# Strong metal fins and glazed side elevations.
for j in range(15):
    z=5.74+3.39*j
    sideglass(16.94,.79,z+1.4,2.18,7,.31)
    for k in [-1,1]:
        b(slate,.31+k*8.47,.66,z,.33,10.05,.23)
for x in [-8.16,-7.37,.54,1.34,8.575]:
    b(slate,x,-4.88,30.63,.59,1.242,50.66,.085)
    b(steel,x,-5.51,30.63,.085,.03,50.57)
for x in [-7.77,1.01]:
    b(electric,x,-5.16,33.48,.104,.064,45.37)
    for i in range(6):b(shadow,x,-5.26,9.5+i*8.46,.174,.322,3.76)
for x in [-7.95,8.58]:
    for y in [-3.99,3.59]:
        b(slate,x,y,32,.78,.78,54,.24)
# Alternating cantilevered bays. Separate beams divide tall glazed panels.
for j in range(5):
    base=5.52+10.17*j
    for i,x in enumerate([-3.38,4.96]):
        d=(j+i)%2
        y=-5.66+d*.79+(.29 if i==1 and j==1 else 0)
        w=7.19 if not i else 6.28
        b(slate if d else carbon,x,y+.935,base+4.91,w,2.11,9.89,.32)
        b(bone if not d else slate,x,y+.414,base+.34,w+.16,2.22,.67,.22)
        b(carbon,x,y+.26,base+9.79,w+.18,2.16,.41,.17)
        b(blue if i else juice,x,y-.825,base+9.72,w-.44,.04,.083)
        for f in range(3):
            z=base+2.24+f*2.956
            for k in range(6):
                a=x+(k-2.5)*(w-.68)/6
                m=pick(neonWindows)
                tile(m,a,y-.123,z,(w-.68)/6-.065,2.35)
                tile(glass if m in [glint,glass] else m,a,y-.128,z-.75,(w-.68)/6-.069,.75)
                tile(slate,a,y-.13,z+.631,(w-.68)/6-.044,.093)
                if m in [office,deepamber,silk]:
                    tile(lemon,a,y-.131,z+.98,(w-.68)/6-.36,.064)
            b(basalt,x,y-.19,z-1.26,w-.29,.26,.19)
            b(steel,x,y-.337,z-1.31,w-.49,.056,.085)
        for k in [-1,1]:
            b(slate,x+k*(w-.36)*.5,y-.27,base+5.13,.27,.36,8.96)
            b(steel,x+k*(w-.36)*.5,y-.479,base+5.13,.088,.058,8.89)
        if d==1:
            rail(x,y-.69,base+.69,w-.27,6)
            potrack(x,y-.37,base+.69,w*.8)
        else:
            for k in [-1,1]:
                beam(steel,(x+k*w*.45,y-.45,base+1.22),(x+k*w*.25,y-.45,base+4.05),.074,5)
# Information display and exposed lift tubes.
sign(4.9,-6.34,15,5.4,10.6,indigo,purple)
for x in [1.95,7.86]:
    b(carbon,x,-6.24,15,.21,.35,11.1)
    for j in range(8):b(rose,x,-6.439,9.79+1.427*j,.11,.046,.6)
# Crown and plant room.
b(slate,0,.16,57.22,17.82,11.63,2.17,.72)
b(blue,0,.16,57.88,17.88,11.69,.092,.75)
b(carbon,0,.16,58.24,17.8,11.58,.43,.58)
for i in range(2):
    vent(-4.11+i*8.23,-5.925,56.96,7.3,1.04)
b(basalt,-1.49,.44,60.1,12.49,9.25,3.84,.54)
b(steel,-1.49,.47,61.73,12.62,9.38,.13,.53)
b(blue,-1.49,.47,61.53,12.49,9.4,.074,.56)
vent(-1.44,-4.566,60.06,10.6,2.1)
for x in [-5.9,2.59]:
    radio(x,.39,62.02,6.15)
for i in range(3):
    x=6.28
    y=i*2.9-2.9
    beam(steel,(x,y,58.38),(x,y,61.61-i*.84),1.15,8)
    beam(carbon,(x,y,61.61-i*.84),(x,y,61.84-i*.84),1.23,8)
    beam(signal,(x,y,61.83-i*.84),(x,y,61.94-i*.84),1.12,8)
finish()

begin('lamp_Hikari',(-2.5,-8.3,0))
b(basalt,0,0,.094,.564,.573,.188,.086)
for x in [-.175,.175]:
    for y in [-.175,.175]:
        beam(steel,(x,y,.185),(x,y,.235),.042)
beam(slate,(0,0,.173),(0,0,1.17),.226,8,.185)
beam(steel,(0,0,1.17),(0,0,1.3),.185,8,.114)
beam(carbon,(0,0,1.3),(0,0,7.15),.114,8,.084)
for z in [.292,.91,1.051]:
    beam(juice if z==.91 else carbon,(0,0,z),(0,0,z+.058),.222,8)
panel(slate,0,-.134,2.74,.338,.142,.72,.05)
tile(shadow,0,-.208,2.81,.25,.4)
tile(electric,0,-.221,2.95,.145,.03)
ring(steel,0,-.21,2.733,.084,.024,10)
for z in [3.82,6.91]:
    beam(steel,(0,0,z),(0,0,z+.069),.128,7)
beam(steel,(0,0,7.13),(0,-.68,8.042),.096,8)
beam(slate,(0,0,6.82),(0,-1.89,7.923),.066,6)
b(slate,0,-1.326,8.063,.177,1.518,.153,.038)
b(carbon,0,-1.914,7.96,.534,.998,.208,.145)
b(steel,0,-1.914,7.897,.557,1.044,.078,.155)
b(lemon,0,-1.914,7.842,.475,.945,.057,.111)
for y in [-1.641,-1.938,-2.227]:b(carbon,0,y,7.816,.44,.026,.026)
b(electric,0,-2.414,7.983,.181,.028,.05)
# Secondary downward light and path finder.
beam(steel,(0,0,4.63),(0,.77,4.908),.077,6)
b(carbon,0,.767,4.857,.261,.533,.134,.068)
b(office,0,.767,4.77,.212,.508,.055,.059)
b(slate,.265,0,3.96,.538,.125,1.91)
b(teal,.302,0,3.96,.53,.145,1.82)
for i in range(3):
    z=3.63+.354*i
    face(electric,(.149,-.074,z),(.294,-.074,z+.105),(.294,-.074,z+.181),(.149,-.074,z+.077))
    face(electric,(.294,-.074,z+.105),(.44,-.074,z),(.44,-.074,z+.077),(.294,-.074,z+.181))
finish()

begin('kiosk_Tsubaki',(2.5,-8.3,0))
for x in [-.49,.49]:
    b(carbon,x,0,.054,.157,.74,.108)
panel(scarlet,0,0,1.013,1.342,.733,1.862,.056)
b(carbon,0,-.002,.161,1.352,.746,.11)
panel(porcelain,0,-.368,1.411,1.252,.053,1.001,.061)
panel(glass,0,-.397,1.403,1.177,.028,.917,.031)
for i in range(3):
    z=1.118+i*.298
    tile(office,0,-.414,z,1.128,.213)
    b(carbon,0,-.424,z-.114,1.153,.058,.063)
    for j in range(8):
        x=(j-3.5)*.14
        m=pick([teal,verdigris,scarlet,scarlet,blue,juice,ruby,candy])
        h=pick([.139,.171,.198])
        # Faceted embossed bottles, label and cap.
        b(m,x,-.439,z-.083+h*.5,.085,.077,h)
        tile(lemon,x,-.48,z-.002,.077,.054)
        tile(m,x,-.481,z-.007,.031,.04)
        tile(porcelain,x,-.472,z-.08+h,.066,.016)
        tile(candy if j in [1,5] else electric,x,-.458,z-.118,.084,.022)
    b(lemon,0,-.421,z+.104,1.148,.034,.011)
panel(slate,.397,-.393,.704,.419,.094,.352,.036)
tile(carbon,.396,-.443,.708,.334,.264)
tile(electric,.384,-.447,.789,.228,.062)
b(tarnish,.477,-.46,.621,.115,.039,.032)
ring(steel,.279,-.451,.648,.043,.018,10)
ring(white,-.24,-.371,.683,.141,.021,16)
for i in range(3):
    tile(silk,-.24,-.374,.629+i*.063,.145-.022*i,.037)
panel(carbon,0,-.384,.372,1.083,.085,.214,.061)
tile(glass,0,-.433,.383,.972,.117)
b(steel,0,-.449,.414,.937,.042,.03)
for i in range(4):tile(carbon,-.565+i*.046,-.372,.675,.018,.189)
b(white,0,-.368,1.91,1.248,.053,.029)
for sign in [-1,1]:
    b(lacquer,.672*sign,.219,.408,.008,.219,.21)
    for i in range(5):b(slate,.678*sign,.219,.32+i*.034,.008,.211,.012)
finish()

scene.cursor.location=(0,0,0)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        v=area.spaces.active
        v.region_3d.view_distance=64
        v.region_3d.view_location=(0,0,27)
        v.region_3d.view_rotation=Vector((-.17,1,-.16)).to_track_quat('-Z','Y')
        v.shading.color_type='MATERIAL'
        v.shading.show_cavity=True
        v.shading.cavity_type='BOTH'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)),'architecture.blend'))
