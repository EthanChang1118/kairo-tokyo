"""KAIRO Sky District / city kit. Run with blender -b -P assets/district.py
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
seed=Random(2785)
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

gold=mat('Gilt copper','f4bd63',.74,.23)
lacquerRed=mat('Shu vermilion','dc472e',.36,.22)
shoji=mat('Washi','ffbd71',emission=.67)
clay=mat('Slate blue tile','2b405a',.47,.29)
shimmer=mat('Wet slate','57627d',.35,.24)
farm=mat('Verdant composite','124147',.22,.3)
leaves=[mat('Koke','166d51'),mat('Fir','264859'),mat('Grass','61b343'),mat('Jade','319b59'),mat('Canopy','7bc651')]
algae=mat('Bioluminescence','1ac9a9',emission=.95)
tulip=mat('Fuchsia','d82377',emission=1)
def bloom(x,y,z,r,leaf,n=6):
    p=(x,y,z+r*.82)
    b=(x,y,z-r*.6)
    t=[]
    for j in range(n):
        a=tau*(j/n)
        d=seed.uniform(.75,1.15)*r
        t.append((x+cos(a)*d,y+sin(a)*d,z+seed.uniform(-.24,.24)*r))
    for i in range(n):
        face(leaf,t[i-1],t[i],p)
        face(leaves[1] if leaf in leaves else leaf,t[i],t[i-1],b)
def lantern(x,y,z,r):
    beam(lacquer,(x,y,z+.52*r),(x,y,z+2.45*r),.035,5)
    for lo,hi,d,e,m in [(-1.6,-1.26,.59,.59,tarnish),(-1.26,-.78,.51,1,candy),(-.78,.78,1,1,candy),(.78,1.26,1,.51,candy),(1.26,1.6,.58,.58,tarnish)]:
        beam(m,(x,y,z+lo*r),(x,y,z+hi*r),d*r,7,e*r)
    ring(silk,x,y-r-.008,z,r*.57,r*.139,8)
    tile(gold,x,y-r-.01,z,r*.21,r*.66)
def roof(w,d,z,lift,last=False):
    # Four curved irimoya roof panels. The horn-like ends are raised by the
    # windward corners. Each tile course carries a contrasting glazed lip.
    for side in range(4):
        c,s=cos(side*pi/2),sin(side*pi/2)
        wide=side%2==0
        rx,ry=(w*.5,d*.5) if wide else (d*.5,w*.5)
        n=int(rx*2.14)*2
        def r(x,u,dz=0):
            a=rx-u*ry*.83
            b=ry*(1-u*.83)
            if not wide:
                a,b=rx*(1-u*.83),ry-u*rx*.83
            t=x*a
            return (c*t+s*b,s*t-c*b,z+lift*(u**1.65)+.61*(abs(x)**4)*(1-u)+dz)
        for i in range(n):
            x=-1+2*i/n;u=-1+2*(i+1)/n
            for j in range(3):
                a=j/3;k=(j+1)/3
                face([clay,clay,slate,shimmer][i%4],r(x,a),r(u,a),r(u,k),r(x,k))
            face(gold,r(x,0,-.09),r(u,0,-.09),r(u,0),r(x,0))
            face(cedar,r(x,0,-.29),r(u,0,-.29),r(u,0,-.09),r(x,0,-.09))
            face(juice,r(x,0,-.31),r(u,0,-.31),r(u,0,-.29),r(x,0,-.29))
            face(lacquer,r(x,0,-.31),r(x,.63,-.94),r(u,.63,-.94),r(u,0,-.31))
            if i%3==0:
                face(shimmer,r(x+.003,0,.015),r(u,.003,.016),r(u,.086,.016),r(x,.086,.016))
        for i in range(3):
            beam(tarnish,r(-1,i/3,.076),r(-1,(i+1)/3,.076),.11,5)
        end=r(-1,0,.06)
        beam(gold,end,(end[0],end[1],end[2]+.48),.116,6,.028)
    cap=w-d*.83
    b(clay,0,0,z+lift-.09,cap,d*.18,.21)
    b(tarnish,0,0,z+lift+.025,cap+.41,.288,.16)
    if last:
        for sign in [-1,1]:
            p=(sign*cap*.49,0,z+lift)
            q=(sign*(cap*.5+.21),0,z+lift+.46)
            beam(gold,p,q,.19,6,.119)
            beam(gold,q,(q[0]-.23*sign,0,q[2]+.45),.153,6,.024)
def eaves(w,d,z,h,level):
    # Slatted windows over an unlit timber core.
    b(lacquer,0,0,z+h/2,w,d,h)
    for side in range(4):
        if side==2: continue
        a=side*pi/2;c=cos(a);s=sin(a)
        length=(w if side==0 else d)
        y=(d if side==0 else w)*.5
        def board(m,x,dist,zz,wd,ht):
            def pt(t,b):return (c*t+s*(y+dist),s*t-c*(y+dist),z+b)
            face(m,pt(x-wd*.5,zz-ht*.5),pt(x+wd*.5,zz-ht*.5),
                   pt(x+wd*.5,zz+ht*.5),pt(x-wd*.5,zz+ht*.5))
        for k in range(12):
            x=(k-5.5)*length/12
            board(pick((shoji,deepamber,shoji,silk)),x,.016,h*.48,length/12-.083,h*.72)
            for j in [-1,1]:board(cedar,x+length*j/35,.036,h*.48,.03,h*.73)
        for j in [.32,.525,.73]:board(cedar,0,.054,h*j,length,.035)
        for j in [.12,.775]:board(tarnish,0,.061,h*j,length,.084)
        for k in range(5 if side==0 else 3):
            x=(k/(4 if side==0 else 2)-.5)*(length-.16)
            p=(c*x+s*(y+.152),s*x-c*(y+.152))
            b(lacquerRed,*p,z+h*.5,.213,.223,h)
            b(gold,*p,z+h*.84,.26,.263,.096)
            if side==0:
                b(lacquerRed,p[0],p[1]-.21,z+h-.3,.78,.41,.168)
                b(gold,p[0],p[1]-.45,z+h-.23,.153,.132,.144)
        if level!=0:
            def bar(m,dist,zz,wid,thick,height):
                b(m,s*(y+dist),-c*(y+dist),z+zz,wid if side==0 else thick,thick if side==0 else wid,height)
            bar(tarnish,.764,.27,length+1.5,.14,.093)
            bar(lacquerRed,.764,.89,length+1.5,.13,.12)
            for k in range(13):
                x=(k/12-.5)*(length+1.45)
                b(lacquerRed,c*x+s*(y+.76),s*x-c*(y+.76),z+.57,.077,.076,.77)
    b(lacquerRed,0,0,z-.093,w+1.72,d+1.73,.243)
    b(tarnish,0,0,z-.19,w+1.76,d+1.76,.072)
begin('shrine_Akatsuki',(-11,0,0))
b(basalt,0,.1,.274,17.61,10.19,.548,.24)
b(patina,0,.1,.613,17.49,10.24,.13,.16)
for i in range(4):b(bone,0,-5.94+i*.411,.071*(i+1),5.39,.432,.142*(i+1))
for floor,(w,d,z,h,wide,depth,rise) in enumerate([(15.07,8.49,.727,3.97,17.93,12,1.62),(11.61,7.14,5.82,3.09,15.33,10.74,1.67),(8.54,5.24,10.09,2.82,12.25,9.23,2.48)]):
    eaves(w,d,z,h,floor)
    roof(wide,depth,z+h+.2,rise,floor==2)
    for sign in (-1,1):
        for i in (range(4) if floor==0 else range(2)):
            a=sign*(wide*.5-1.13-i*.973);d=-depth*.5+.28
            lantern(a,d,z+h-.613,.29 if floor==0 else .241)
            beam(carbon,(a,d,z+h-.189),(a,d,z+h+.17+.61*(2*a/wide)**4),.031,4)
# Gilded sliding-door portico, brass studs and bell.
b(lacquer,0,-4.661,2.61,5.39,.22,3.76)
for side in [-1,1]:
    b(lacquerRed,side*2.58,-4.914,2.61,.32,.464,3.75)
    b(gold,side*2.58,-4.91,.95,.42,.557,.48)
    b(cedar,side*.948,-4.799,2.113,1.874,.16,2.696)
    ring(gold,side*.28,-4.9,2.11,.18,.061)
    for k in range(5):
        tile(tarnish,side*(.582+k*.263),-4.891,2.12,.047,2.676)
    b(carbon,side*3.24,-5.19,1.5,.363,.36,1.768)
    b(juice,side*3.24,-5.19,2.69,.771,.773,.834)
    for j in [-1,1]:
        b(lacquer,side*3.24,-5.19,2.69+j*.444,.91,.91,.093)
    beam(clay,(side*3.24,-5.19,3.172),(side*3.24,-5.19,3.58),.88,4,.126)
b(tarnish,0,-5.019,4.19,5.56,.338,.161)
b(lacquerRed,0,-5.019,4.35,6.19,.344,.207)
ring(gold,0,-5.22,3.849,.358,.058,14)
for i in range(6):
    a=i*pi/3
    ring(gold,.158*cos(a),-5.234,3.849+.158*sin(a),.114,.041,7)
# Lightning finial / stacked spire umbrella.
beam(gold,(0,0,15.54),(0,0,19.6),.17,8,.048)
for j in range(7):
    t=15.97+j*.403
    beam(tarnish,(0,0,t),(0,0,t+.24),.832-j*.078,8,.129)
beam(juice,(0,0,19.49),(0,0,19.89),.22,7,.021)
verts=[(x*.99,y*.975,z) for x,y,z in verts]
finish()
# Shiosai algae exchange. A bundle of hydroponic bioreactors under a
# double helix, with offset cultivated floors and tall weather equipment.
begin('gardenhub_Shiosai',(11,0,0))
b(farm,0,.15,2.27,17.21,10.89,4.54,.91)
b(carbon,0,.02,.171,17.41,11.12,.342,.91)
for s in [-1,1]:
    for j in range(5):
        x=s*(2.17+j*1.12)
        b(glint,x,-5.352,2.023,1.012,.155,3.37)
        tile(office,x,-5.454,2.989,.971,1.19)
        tile(electric,x,-5.467,1.61,1.02,.09)
        tile(teal,x,-5.463,.73,.993,.633)
    b(steel,s*1.63,-5.58,2.1,.203,.86,4.13)
    b(algae,s*1.63,-6.02,2.4,.096,.04,3.24)
    b(glass,s*.762,-5.39,1.79,1.47,.29,3.32)
    b(gold,s*.15,-5.579,1.62,.048,.05,.75)
    for j in range(9):
        y=-3.8+j*.974
        b(glint,s*8.615,y,2.077,.073,.863,3.32)
        b(aqua,s*8.668,y,3.174,.083,.816,.78)
b(carbon,0,-5.452,3.949,14.69,1.69,.365,.45)
b(electric,0,-6.307,3.936,13.88,.04,.116)
def ellipse(z,theta,rx,ry,offset=0):
    return (cos(theta)*rx+offset,sin(theta)*ry,z)
def wheel(z,rx,ry,offset,h,mt,segments=20,taper=.0):
    solid(mt,[ellipse(z-h*.5,i*tau/segments,rx-taper,ry-taper,offset) for i in range(segments)],
          [ellipse(z+h*.5,i*tau/segments,rx,ry,offset) for i in range(segments)])
for level in range(9):
    base=4.21+3.964*level
    shift=sin(level*.917)*1.341
    rx=8.68-abs(shift)-.41*max(0,level-5)
    ry=5.91-.43*max(0,level-5)
    wheel(base,rx,ry,shift,.686,white,24,.422)
    wheel(base+.236,rx+.044,ry+.044,shift,.066,electric if level%2==0 else tulip,24)
    wheel(base+.361,rx-.05,ry-.05,shift,.151,farm)
    # Dynamic windows. Separate banding emphasizes curved floors.
    rx-=1.256;ry-=1.091
    for j in range(22):
        a=j*tau/22
        k=(j+1)*tau/22
        def pt(t,h,d=0):return ellipse(base+h,t,rx+d,ry+d,shift)
        face(pick([glass,glass,glint,verdigris,teal,slate]),pt(a,.421),pt(k,.421),pt(k,3.829),pt(a,3.829))
        for h,d in [(1.69,.83),(2.65,.62)]:
            face(pick([office,algae,aqua,silk,glint,blue]),pt(a+.016,h,.036),pt(k-.016,h,.036),pt(k-.016,h+d,.036),pt(a+.016,h+d,.036))
        face(steel,pt(a,.45,.069),pt(a+.012,.45,.069),pt(a+.012,3.716,.069),pt(a,3.716,.069))
    # Creepers and edge shrubs form irregular clusters on alternate decks.
    for j in range(18):
        a=(j+.5)*tau/18
        if (j+level*4)%9<3:continue
        x,y,z=ellipse(base+.687,a,rx+.85,ry+.76,shift)
        bloom(x,y,z,seed.uniform(.561,1.094),pick(leaves),5)
        if j%3==0:
            for k in range(3):
                bloom(x+.45*cos(a),y+.58*sin(a),z-.44*k-.406,.54-.1*k,pick(leaves),5)
            if j%2==0:
                bloom(x-.12,y-.38,z+.49,.175,pick([rose,juice,algae]),6)
                bloom(x+.27,y-.24,z+.47,.112,pick([tulip,lemon]),5)
    # Tech framing. Tubes follow two opposite helical paths.
    if level<8:
        for d in [0,pi*.5,pi,pi*1.5]:
            angle=level*.499+d
            nshift=sin((level+1)*.917)*1.341
            p=ellipse(base,angle,rx+1.25,ry+1.136,shift)
            q=ellipse(base+3.964,angle+.499,8.68-abs(nshift)-.41*max(0,level-4),5.91-.43*max(0,level-4),nshift)
            beam(steel,p,q,.294,6)
            beam(purple if d<pi else electric,(p[0]+.27*cos(angle),p[1]+.27*sin(angle),p[2]),(q[0]+.27*cos(angle+.499),q[1]+.27*sin(angle+.499),q[2]),.081,5)
    if level%2==0:
        # One illuminated halo and three vertical pillars around a greenhouse
        # projecting over the pavement on the ring's forward edge.
        a=4.71+.59*sin(level)
        x,y,z=ellipse(base+2.306,a,rx+.566,ry+.671,shift)
        beam(algae,(x,y,base+.34),(x,y,base+3.625),.473,9)
        for j in range(4):
            h=base+.56+j*.951
            beam(tarnish,(x,y,h),(x,y,h+.138),.546,9)
# Flight control beacon and antennae rising out of the crown.
wheel(39.895,6.098,4.734,1.174,.621,porcelain,22,.84)
wheel(40.284,6.098,4.734,1.174,.122,rose)
wheel(40.672,5.994,4.731,1.174,.62,glint,18,-.1)
for i in range(3):
    a=i*tau/3
    x=1.17+3.115*cos(a);y=2.516*sin(a);h=[45.38,48.548,44.12][i]
    beam(teal,(x,y,40.98),(x,y,h),.782,7,.138)
    beam(steel,(x,y,h-.32),(x,y,h+1.17),.133,6,.035)
    beam(candy,(x,y,h+1.17),(x,y,h+1.38),.064)
    for k in range(3):
        z=h-1.09+.51*k
        beam(electric,(x,y,z),(x,y,z+.08),.37-.05*k,7)
    for k in range(7):
        bloom(x+1.041*cos(k*tau/7),y+1.041*sin(k*tau/7),41.29,.72,pick(leaves),6)
verts=[(x*.973,y*.91,z) for x,y,z in verts]
finish()
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        v=area.spaces.active
        v.region_3d.view_distance=55
        v.region_3d.view_location=(0,0,20)
        v.region_3d.view_rotation=Vector((-.29,1,-.19)).to_track_quat('-Z','Y')
        v.shading.color_type='MATERIAL'
        v.shading.show_cavity=True
        v.shading.cavity_type='BOTH'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)),'district.blend'))
