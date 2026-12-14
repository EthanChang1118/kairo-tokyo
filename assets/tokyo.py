"""KAIRO Kanda daylight district / city kit. Run with blender -b -P assets/tokyo.py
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
scene.world=bpy.data.worlds.new('Soft daylight')
scene.world.color=(.91,.96,1.0)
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
# All colour values are measured in sRGB before conversion for the materials.
stone=mat('Travertine','d6c7ad',.03)
sand=mat('Cream limestone','eee4cd')
joint=mat('Weathered joints','8d8377')
concrete=mat('Warm concrete','a99f8c')
sill=mat('Etched stone','c0b396',.05)
steel=mat('Aluminium','acb4bc',.52,.23)
satin=mat('Platinum','dbe4e6',.42,.21)
lead=mat('Graphite','45515e',.38,.25)
dark=mat('Mullions','243040',.48,.28)
shade=mat('Recess','151e27')
day=mat('Ceiling panel','f1f8f6',.12,.3)
warm=mat('Store lighting','ffdda1',.13,.3)
brass=mat('Bronze fittings','ab8352',.66,.24)
wood=mat('Cedar','9a6646')
redwood=mat('Mahogany','552b21')
brick=mat('Terracotta tile','ac7361',.11)
gap=mat('Grout','764c3e')
buff=mat('Bisque','e1c0a1')
shutter=mat('Taupe coating','9d9385',.17)
cream=mat('Ivory glaze','fff1da',.17,.31)
white=mat('Acrylic opal','f3f6f2',.16,.27)
navy=mat('Dark navy','102953')
orange=mat('Citrus','ff891f',.17)
mint=mat('Spearmint','00a885')
cobalt=mat('Ocean blue','086cac')
wine=mat('Crimson','b31d30')
mustard=mat('Yellow ochre','eebf54')
pink=mat('Raspberry','e13658')
willow=mat('Bamboo','86a394')
cloth=mat('Noren indigo','2b476d')
plant=mat('Juniper','37573c')
leaf=mat('Spring leaf','8cac51')
ceramic=mat('Glazed metal','668484',.41,.2)
sky=[mat('Daylight mirror '+str(i),c,.4,.17) for i,c in enumerate(['364b61','425e76','668498','7497af','99b2be','a6bfcb','436c82'])]
lamps=[day,warm]
# Thin satin bands and colour inserts are genuine inset surfaces rather than extra boxes.
def side(m,x,y,z,d,h):
    pts=[(x,y+u*d*.5,z+v*h*.5) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    face(m,*(pts if x>0 else pts[::-1]))
def placard(m,x,z,w,h,depth=.66):
    b(lead,x,-5.978+depth/2,z,w+.112,depth,h+.112,.03)
    tile(m,x,-5.985,z,w,h)
def landing(m,x,y,w,d,z):
    b(m,x,y,z,w,d,.232)
    b(lead,x,y-d/2-.015,z-.062,w-.12,.063,.071)
def vent(x,y,z,w,h):
    b(steel,x,y+.334,z,w,.668,h,.07)
    tile(shade,x,y-.004,z,w-.12,h-.14)
    for k in range(12):
        tile(lead,x,y-.007,z+(k-5.5)*(h-.19)/12,w-.17,(h-.19)/20)
def condenser(x,y,z):
    b(cream,x,y+.225,z,1.055,.45,.723,.036)
    tile(shade,x-.109,y-.01,z,.643,.627)
    ring(lead,x-.109,y-.015,z,.304,.286,10)
    ring(steel,x-.109,y-.02,z,.269,.017,11)
    for i in range(6):
        tile(steel,x-.109,y-.026,z+(i-2.5)*.073,.48-abs(i-2.5)*.053,.016)
        tile(joint,x+.383,y-.01,z+(i-2.5)*.071,.188,.027)
    tile(cobalt,x+.38,y-.017,z+.253,.159,.063)
def aerial(x,y,z,h):
    b(steel,x,y,z+.18,.67,.67,.36)
    beam(lead,(x,y,z),(x,y,z+h),.062,6,.037)
    for j in range(5):
        w=1.35-j*.12
        b(steel,x,y,z+h-.83+j*.19,w,.053,.039)
    for k in [-1,1]:beam(steel,(x+k*.841,y,z),(x,y,z+h*.56),.013,5)
def roof(x,z,w,style):
    # Parapet, ladder access, rooftop cooling and communications.
    b(joint,x,.37,z-.084,w,10.83,.19)
    for s in [-1,1]:
        b(style,x,s*5.34+.36,z+.28,w,.114,.55)
        b(steel,x,s*5.34+.36,z+.582,w,.144,.066)
        b(style,x+s*(w/2-.054),.36,z+.278,.108,10.626,.56)
    r=w*.429
    b(style,x+w*.185,.884,z+1.539,r,4.877,3.077)
    b(lead,x+w*.185,.884,z+3.132,r+.291,5.112,.157)
    vent(x+w*.185,-1.883,z+1.77,r*.829,1.879)
    for j in range(2):
        y=-1.671+3.614*j;a=x-w*.265
        beam(steel,(a,y,z+.1),(a,y,z+2.245),w*.075,11)
        beam(lead,(a,y,z+2.245),(a,y,z+2.393),w*.08,11)
        beam(dark,(a,y,z+2.393),(a,y,z+2.426),w*.052,11)
        for h in [.37,1.89]:beam(lead,(a,y,z+h),(a,y,z+h+.076),w*.078,11)
    aerial(x+w*.23,1.403,z+3.211,2.24)
def florist(x,y,z,length):
    b(joint,x,y,z+.184,length,.498,.368,.045)
    b(white,x,y,z+.34,length+.04,.522,.059)
    for i in range(9):
        a=x+(i-4)*length/10
        beam(pick((leaf,plant,plant)),(a,y,z+.358),(a+seed.uniform(-.08,.08),y,z+seed.uniform(.64,1.06)),length*.047,5,seed.uniform(.04,.116))
def entrance(x,y,w,h,store=False):
    # A pair of automatic sliding doors and their transoms.
    b(lead,x,y+.067,h*.5,w,.141,h)
    for k in range(6):
        a=x+(k-2.5)*w/6
        tile(pick(sky[:3]),a,y-.015,h*.409,w/6-.062,h*.752)
        tile(pick(sky[2:5]),a,y-.019,h*.875,w/6-.053,h*.163)
        if k not in (2,3):
            tile(sky[3],a,y-.021,h*.556,w/6-.077,h*.459)
            if store:
                for j in range(3):
                    for i in range(4):
                        tile(pick([white,orange,mustard,mint,pink,cobalt,cream,wine,cloth]),a+(i-1.5)*w/28,y-.026,.604+.396*j,w/35,seed.uniform(.166,.32))
                    tile(sand,a,y-.03,.432+.396*j,w/6-.078,.043)
                tile(warm,a,y-.031,h*.702,w/6-.201,.058)
        else:
            tile(sky[5],a,y-.019,h*.627,w/6-.076,h*.302)
            tile(white,a,y-.03,1.083,w/6-.086,.041)
            tile(mustard,a,y-.037,1.535,.192,.096)
        b(steel,a+w/12,y-.055,h*.5,.046,.121,h)
    for j in [-1,1]:
        b(satin,x+j*.151,y-.108,1.204,.036,.066,.648)
    b(steel,x,y-.117,h*.791,w,.144,.099)
    b(concrete,x,y-.125,.052,w+.041,.276,.104)
def lateral(s,x,z,n,w,style):
    for j in range(n):
        base=z+j*w
        for i in range(7):
            a=-3.96+i*1.42
            side(pick(sky[1:5]),s*x,a,base+w*.54,1.307,w*.579)
            side(dark,s*(x+.008),a,base+w*.695,1.326,.056)
        b(style,s*(x-.054),.431,base+w*.026,.15,10.62,.189)
def curtain(x,y,z,w,h,num,tint):
    # Tinted curtain wall. Thin head, sill and vents reveal vertical depth.
    for i in range(num):
        a=x+(i-(num-1)*.5)*w/num
        tint0=max(0,min(5,tint+pick([0,0,0,1,-1])))
        tile(sky[tint0],a,y,z,w/num-.036,h)
        tile(sky[min(5,tint0+1)],a,y-.007,z+.389*h,w/num-.045,h*.21)
        tile(dark,a,y-.011,z+.266*h,w/num-.027,.066)
        if seed.random()<.25:
            dz=seed.uniform(.11,.57)
            tile(pick((satin,shutter,concrete)),a,y-.012,z+h*.209-dz*.5,w/num-.075,dz)
            tile(lead,a,y-.016,z+h*.21-dz,w/num-.076,.027)
        if seed.random()<.16:tile(day,a,y-.019,z+h*.437,w/num-.34,.036)
# Nihonbashi finance house, 9 office floors with a double-height entrance.
begin('office_Horidome',(-21,0,0))
b(joint,0,.412,2.358,17.83,10.877,4.716)
for s in [-1,1]:
    lateral(s,8.927,0,1,4.589,stone)
    entrance(s*5.97,-5.141,5.09,3.36)
    for k in [3.17,8.584]:
        b(stone,s*k,-5.318,2.336,.711,1.017,4.672,.07)
        b(lead,s*k,-5.325,.198,.748,1.06,.396,.061)
    florist(s*5.962,-5.612,0,4.887)
entrance(0,-5.171,5.636,3.417)
b(brass,0,-5.406,3.535,17.81,1.127,.165,.087)
b(stone,0,-5.252,4.126,17.91,1.242,1.056,.087)
placard(sand,0,4.12,8.1,.92)
for s in [-1,1]:
    for i in range(8):b(lead,s*(4.801+i*.521),-5.889,4.073,.082,.13,.853)
b(dark,0,.272,20.392,17.828,11.322,31.382)
for s in (-1,1):
    lateral(s,8.929,4.716,9,3.484,stone)
    for i in range(5):b(stone,8.941*s,-4.95+i*2.711,20.382,.118,.279,31.348)
for k in range(7):
    x=(k-3)*2.882
    b(stone,x,-5.587,20.402,.555,.615,31.376)
    b(sand,x-.191,-5.953,20.402,.059,.082,31.376)
    b(sand,x+.191,-5.953,20.402,.059,.082,31.376)
for j in range(9):
    base=4.716+3.484*j
    for k in range(6):
        x=(k-2.5)*2.882
        curtain(x,-5.41,base+1.967,2.342,2.515,2,min(4,j//3+1))
        b(steel,x,-5.494,base+1.967,.068,.16,2.493)
        b(sill,x,-5.522,base+.151,2.326,.427,.866)
        b(sand,x,-5.613,base+.582,2.327,.422,.093)
        tile(joint,x,-5.746,base+.133,2.326,.021)
        tile(concrete,x,-5.744,base+.211,.027,.698)
        b(lead,x,-5.54,base+.667,2.323,.282,.084)
    tile(joint,0,-5.908,base+.133,17.81,.021)
    for k in range(12):
        x=(k-5.5)*1.384
        face(pick(sky[:4]),(x+.59,5.942,base+.64),(x-.59,5.942,base+.64),(x-.59,5.942,base+3.18),(x+.59,5.942,base+3.18))
b(stone,0,.03,36.108,17.99,11.91,.733)
b(brass,0,.03,36.407,18,11.91,.082)
roof(0,36.49,17.916,stone)
finish()
# Kanda apartment block: tiled cladding, exterior escape stairs and balconies.
begin('tenement_Iwamoto',(0,0,0))
b(gap,0,.31,2.11,17.914,11.126,4.22)
entrance(-3.389,-5.29,8.475,2.918,True)
entrance(5.306,-5.29,5.703,3.691)
for x in [-8.33,1.589,8.538]:
    b(brick,x,-5.419,2.082,.826,1.061,4.167)
    b(shutter,x,-5.458,.177,.892,1.063,.349)
    for i in range(23):tile(gap,x,-5.954,.411+i*.158,.812,.012)
placard(cloth,-3.4,3.48,8.3,.91)
b(wood,-3.4,-5.5,2.913,8.798,.977,.135)
for i in range(10):
    x=-7.286+.859*i
    b(cloth,x,-5.844,2.584,.822,.055,.546)
    ring(cream,x,-5.877,2.584,.153,.019,10)
for s in [-1,1]:
    lateral(s,8.966,0,1,4.214,brick)
b(brick,0,1.117,15.619,17.82,9.68,22.806)
for s in [-1,1]:
    lateral(s,8.941,4.22,7,3.247,buff)
    b(shutter,s*8.934,5.365,15.532,.131,.16,22.824)
for j in range(7):
    z=4.22+j*3.247
    landing(buff,-2.312,-4.739,13.27,2.28,z+.072)
    for i in range(3):
        x=-6.68+4.349*i
        curtain(x,-3.753,z+1.423,3.704,2.348,3,pick((1,3,5)))
        b(shutter,x,-3.941,z+2.677,3.872,.405,.163)
        b(concrete,x+1.998,-4.609,z+1.621,.109,1.975,2.86)
        if (i+j)%2==0:
            condenser(x-1.171,-4.317,z+.616)
        if i==1 or (i+j)%3==0:
            # Laundry poles under the balcony canopy.
            beam(steel,(x-1.53,-4.89,z+2.4),(x+1.53,-4.89,z+2.4),.026,5)
            for s in [-1,1]:
                beam(shutter,(x+1.43*s,-4.89,z+2.37),(x+1.43*s,-4.91,z+3.22),.026,5)
            if j%3:
                for l in range(3):
                    tile(pick((day,cream,willow,satin,sky[1])),x-.744+l*.638,-4.92,z+2.012,.56,.759)
    b(lead,-2.312,-5.782,z+1.296,13.248,.088,.104)
    b(shutter,-2.312,-5.655,z+.731,13.144,.117,.969)
    for k in range(12):
        x=-8.291+k*1.083
        tile(pick((sky[2],sky[3],sky[3],sky[4])),x,-5.732,z+.742,1.013,.916)
        b(satin,x-.513,-5.755,z+.728,.069,.104,1.061)
    for k in range(3):
        b(brick,-8.721+4.311*k,-5.017,z+1.715,.332,1.879,3.11)
        for l in range(16):tile(gap,-8.721+4.311*k,-5.965,z+.272+l*.189,.321,.012)
    # Stepped precast escape flights alternate direction.
    direction=1 if j%2 else -1
    b(shade,6.471,-3.741,z+1.649,4.418,.149,3.21)
    b(lead,6.451+direction*(-1.939),-4.744,z+.065,.968,2.219,.159)
    b(lead,6.467,-3.983,z+.065,4.813,.492,.159)
    for k in range(15):
        x=6.453+direction*(k-7)*.249
        a=z+(k+1)*3.247/16
        b(concrete,x,-4.982,a,.264,1.431,.141)
    for dz in [0,.977]:
        beam(lead,(6.453-1.811*direction,-5.716,z+.098+dz),(6.453+1.811*direction,-5.716,z+3.153+dz),.082 if not dz else .045,5)
    for i in range(8):
        x=6.453+direction*(i-3.5)*.517
        b(steel,x,-5.713,z+.544+i*.436,.047,.052,1.106)
    for x in [4.143,8.757]:
        b(brick,x,-4.859,z+1.627,.399,2.158,3.273)
        b(concrete,x,-5.934,z+.084,.443,.101,.183)
# Sign projects from the central pier.
placard(wine,2.9,8.55,1.45,7.3,.218)
b(brick,0,.031,27.026,17.983,11.933,.328)
roof(0,27.224,17.936,brick)
finish()
# Side-by-side postwar lots. A convenience store with upper offices
# and a ceramic-faced dining and entertainment stack.
begin('retail_Kajicho',(21,0,0))
b(white,-4.544,.413,2.232,8.806,11.083,4.464,.104)
entrance(-4.6,-5.17,8.017,2.764,True)
for x in [-8.79,-.355]:
    b(lead,x,-5.391,1.55,.269,.772,3.108)
    b(mint,x,-5.787,1.34,.27,.03,.393)
    b(steel,x,-5.802,.864,.087,.036,1.305)
b(white,-4.557,-5.437,3.436,8.816,1.058,1.399,.034)
placard(white,-4.6,3.4,7.84,.98)
for h,m,t in [(2.844,cobalt,.103),(3.978,mint,.131),(4.106,orange,.096)]:
    b(m,-4.559,-5.552,h,8.841,.884,t)
    b(m,-8.967,.122,h,.062,11.394,t)
for i in range(7):
    a=-4.638+i*1.45
    side(sky[2],-8.956,a,1.587,1.384,2.343)
    side(sky[4],-8.967,a,2.21,1.353,.564)
    side(lead,-8.974,a,.911,1.347,.093)
    side(mint,-8.981,a,1.383,1.384,.127)
    for j in range(5):side(pick((white,wine,cream,orange,mint)),-8.979,a+(j-2)*.255,.651,.183,.256)
for x in [-7.487,-1.616]:
    b(steel,x,-5.602,.471,1.05,.556,.942,.07)
    tile(white,x,-5.887,.646,.871,.337)
    for j in [-1,1]:tile(shade,x+j*.238,-5.897,.694,.306,.113)
for k,m in [(0,mint),(1,cobalt)]:
    x=-7.831+.527*k
    b(m,x,-5.449,1.821,.047,.342,1.599)
    tile(m,x+.181,-5.647,2.107,.382,1.033)
    for i in range(3):tile(white,x+.184,-5.661,1.848+i*.206,.213,.054)
b(dark,-4.578,.251,11.219,8.717,11.313,13.521)
for j in range(4):
    z=4.464+j*3.37
    curtain(-4.58,-5.446,z+1.872,8.379,2.106,7,1+j)
    b(satin,-4.571,-5.578,z+.216,8.771,.567,.811)
    b(steel,-4.571,-5.612,z+.692,8.753,.611,.145)
    b(lead,-4.571,-5.592,z+3.116,8.755,.377,.238)
    for i in range(8):
        x=-8.724+i*1.188
        b(steel,x,-5.57,z+1.844,.086,.302,2.13)
        tile(lead,x,-5.869,z+.218,.024,.782)
    for i in range(5):
        y=-4.04+2.121*i
        side(sky[pick([2,3,4])],-8.942,y,z+1.779,1.841,1.97)
        side(steel,-8.964,y,z+2.294,1.87,.043)
    b(satin,-8.947,.275,z+.193,.087,10.892,.829)
    b(lead,-8.958,.301,z+.718,.084,10.906,.136)
    if j!=0:condenser(-7.197,-5.949,z+.257)
b(white,-4.55,.054,18.104,8.844,11.727,.283)
roof(-4.55,18.266,8.84,satin)
# Second narrow plot, brickwork, roller shutter, lanterns and timber facade.
b(redwood,4.513,.442,2.182,8.809,10.898,4.364)
entrance(3.23,-5.065,5.166,2.972)
for i in range(14):
    x=.412+i*.142
    b(wood,x,-5.404,1.476,.077,.177,2.934)
b(wood,7.032,-5.312,1.511,1.981,.612,3.022)
for j in range(27):tile(shutter,7.045,-5.631,.076+j*.106,1.742,.086)
b(lead,4.49,-5.333,3.038,8.729,1.297,.172,.053)
placard(wine,4.45,3.67,7.65,1.05)
for j in range(6):
    x=2.434+j*.549
    b(cloth,x,-5.663,2.613,.532,.061,.593)
    ring(day,x,-5.706,2.652,.163,.035,10)
for i,x in enumerate([.663,1.51,5.884,8.468]):
    beam(lead,(x,-5.648,1.94),(x,-5.648,3.032),.071,6)
    for lo,hi,r,s in [(-.439,-.233,.11,.269),(-.233,.235,.269,.269),(.235,.438,.269,.117)]:
        beam(pink,(x,-5.648,2.433+lo),(x,-5.648,2.433+hi),r,8,s)
    ring(white,x,-5.921,2.427,.161,.031,10)
b(brick,4.52,.462,13.813,8.823,10.984,18.902)
for j in range(6):
    z=4.359+j*3.143
    b(gap,4.524,-5.174,z+1.636,8.462,.252,2.973)
    b(buff,4.524,-5.386,z+.185,8.761,.961,.371)
    for k in range(2):
        x=2.074+k*3.409
        curtain(x,-5.329,z+1.842,3.028,2.089,3,pick([1,2,4,3]))
        for d in [-1,1]:b(brass,x+d*.495,-5.416,z+1.837,.083,.147,2.091)
        b(redwood,x,-5.437,z+.647,3.116,.291,.224)
        b(steel,x,-5.439,z+.746,3.159,.36,.067)
        if j%2==1:
            b(lead,x,-5.771,z+1.368,3.046,.066,.065)
            for p in range(9):b(brass,x-1.423+p*.356,-5.765,z+1.051,.03,.039,.607)
    for x in [.337,3.768,7.151,8.646]:
        b(concrete,x,-5.265,z+1.761,.361,.74,2.719)
        for i in range(12):tile(joint,x,-5.646,z+.438+i*.231,.356,.014)
    vent(7.934,-5.604,z+2.154,1.008,1.434)
    for i in range(4):
        a=-3.322+i*2.253
        side(pick(sky[1:4]),8.951,a,z+1.773,1.477,1.879)
        side(lead,8.972,a,z+1.724,1.474,.062)
        side(satin,8.978,a,z+1.724,.043,1.878)
    b(buff,8.941,.419,z+.16,.092,10.613,.251)
for i in range(5):
    a=-3.532+i*1.934
    side(sky[1],8.934,a,1.801,1.837,2.669)
    side(wood,8.951,a,1.31,1.849,.073)
placard(cream,7.55,9.45,1.69,9.3,.61)
for z in [5.07,8.13,11.24,14.31]:b(lead,7.531,-5.331,z,2.185,.423,.141)
b(gap,4.523,.071,23.238,8.933,11.733,.396)
roof(4.523,23.46,8.856,brick)
finish()
scene.cursor.location=(0,0,0)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        v=area.spaces.active
        v.region_3d.view_distance=57
        v.region_3d.view_location=(0,0,18)
        v.region_3d.view_rotation=Vector((-.19,1,-.17)).to_track_quat('-Z','Y')
        v.shading.color_type='MATERIAL'
        v.shading.show_cavity=True
        v.shading.cavity_type='BOTH'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)),'tokyo.blend'))
