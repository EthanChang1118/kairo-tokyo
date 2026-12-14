"""Kairo transit. Build with blender -b -P assets/rail.py.
The vehicle and guideway are assembled in place 11m over the ground.
Each object stores a relative origin in metres for runtime instancing.
"""
import bpy,bmesh,math,sys,os
from mathutils import Vector as V
from math import cos,sin,pi
bpy.ops.wm.read_factory_settings(use_empty=True)
folder=os.path.dirname(os.path.abspath(__file__))
scene=bpy.context.scene
mat=[]
def finish(name,col,metal=.5,rough=.35,em=0.):
    m=bpy.data.materials.new(name);m.use_nodes=True
    m.diffuse_color=(*col,1)
    m.metallic=metal;m.roughness=rough
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*col,1)
    p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    if em:
        p.inputs['Emission Color'].default_value=(*col,1);p.inputs['Emission Strength'].default_value=em*2.5
        m['glow']=em
    mat.append(m)
    return len(mat)-1
shell=finish('Ceramic silver',(.758,.821,.9),.42,.28)
edge=finish('Titanium',(.37,.478,.55),.67,.22)
teal=finish('Sea lacquer',(.008,.424,.464),.59,.19)
steel=finish('Tool steel',(.065,.101,.143),.69,.375)
rubber=finish('Weather strip',(.007,.012,.022),.16,.49)
glass=finish('Solar screen',(.016,.048,.097),.67,.13)
slate=finish('Cerulean',(.046,.132,.194),.46,.15)
concrete=finish('Limestone',(.261,.302,.368),.02,.67)
shadow=finish('Raw concrete',(.139,.179,.231),.03,.62)
gold=finish('Safety stripe',(.99,.364,.036),.38,.22)
warm=finish('Cabin F',(.978,.526,.137),.1,.32,.86)
amber=finish('Cabin R',(.975,.328,.079),.1,.32,.68)
blue=finish('Guide LEDs',(.005,.972,.995),.02,.28,.98)
white=finish('Headlamps',(.706,.9,1),.02,.29,1.)
red=finish('Obstruction beacon',(1,.027,.034),.02,.2,.95)
verts=[];polys=[];tones=[]
def face(v,m):
    polys.append(v);tones.append(m)
def loft(rows,m,caps=True):
    n=len(rows[0]);a=len(verts)
    for i,ring in enumerate(rows):
        verts.extend(ring)
        if not i:continue
        b=a+n*i
        for k in range(n):
            j=(k+1)%n
            face((b-n+k,b-n+j,b+j,b+k),m if type(m)==int else m[k])
    if caps:
        face(tuple(reversed(range(a,a+n))),m if type(m)==int else m[0])
        face(tuple(range(b,b+n)),m if type(m)==int else m[0])
def box(x,y,z,w,d,h,m):
    loft([[(x+u*w*.5,y+v*d*.5,z+t*h*.5) for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))] for t in (-1,1)],m)
def line(p,q,w,d,m,n=4):
    p=V(p);q=V(q);t=(q-p).normalized()
    u=t.orthogonal().normalized();v=t.cross(u).normalized()
    if n==4:offset=[w*.5*u*a+d*.5*v*b for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]
    else:offset=[w*.5*u*cos(2*pi*j/n)+d*.5*v*sin(2*pi*j/n) for j in range(n)]
    loft([[x+a for a in offset] for x in [p,q]],m)
def plate(y,points,m):
    a=len(verts);verts.extend((x,y,z) for x,z in points)
    idx=list(range(a,a+len(points)))
    if y>0:idx.reverse()
    face(idx,m)
def bake(name,z):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],polys)
    for m in mat:mesh.materials.append(m)
    for f,i in zip(mesh.polygons,tones):f.material_index=i
    bm=bmesh.new();bm.from_mesh(mesh)
    # Closed engineering sections. Single-sided inlays use a fixed outward normal.
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    for f in bm.faces:
        if all(e.is_boundary for e in f.edges) and f.normal.y*f.calc_center_median().y<0:f.normal_flip()
    bm.to_mesh(mesh);bm.free()
    mesh.update()
    obj=bpy.data.objects.new(name,mesh);scene.collection.objects.link(obj)
    obj.location.z=z;obj['origin']=(0,0,z)
    print(name,sum(len(p.vertices)-2 for p in mesh.polygons),'triangles')
    verts.clear();tones.clear();polys.clear()
# Car body. Section dimensions from the traction skirt up to the roof ridge.
hull=[(0,1.46,.28,2.89),(6.58,1.46,.28,2.89),(7.81,1.436,.28,2.86),(8.46,1.384,.29,2.72),(9.12,1.301,.32,2.37),(9.83,1.19,.36,1.94),(10.53,1.004,.43,1.59),(11.13,.741,.58,1.431),(11.47,.434,.74,1.216),(11.58,.152,.82,1.12)]
def outline(x,r,base,top):
    h=top-base
    half=[(0,0),(.72,0),(.92,.075),(1,.192),(1,.82),(.957,.913),(.808,.987),(.547,1)]
    whole=half+[(0,1)]+[(-a,b) for a,b in half[:0:-1]]
    return [(x,r*a,base+h*b) for a,b in whole]
rows=[outline(-x,w,b,t) for x,w,b,t in hull[:0:-1]]+[outline(*v) for v in hull]
loft(rows,[rubber,steel,teal,shell,shell,shell,shell,shell,shell,shell,shell,shell,shell,teal,steel,rubber])
# Continuous solar roof, dampers, cooling modules.
box(0,0,2.89,14.3,1.16,.051,steel)
for y in (-.72,.72):box(0,y,2.897,13,.145,.072,teal)
for s in (-1,1):
    box(s*2.76,0,2.953,3.91,.975,.118,edge)
    box(s*2.76,0,3.01,3.47,.861,.035,steel)
    for k in range(13):box(s*(1.24+k*.246),0,3.043,.114,.79,.066,edge)
    box(s*5.84,0,2.948,1.58,1.01,.104,shell)
    # Wraparound windshield over a tapered nose.
    canopy=[]
    for x,r,a,b in [(7.95,1.431,1.385,2.878),(8.47,1.402,1.38,2.746),(9.12,1.333,1.36,2.416),(9.84,1.212,1.379,1.986),(10.47,1.055,1.421,1.658)]:
        canopy.append([(x*s,r*y,a+(b-a)*z) for y,z in [(-1,0),(-1,.51),(-.96,.816),(-.817,.969),(-.55,1),(0,1),(.55,1),(.817,.969),(.96,.816),(1,.51),(1,0)]])
    loft(canopy,[glass,slate,glass,glass,glass,glass,glass,glass,slate,glass,rubber])
    for a,b in zip(canopy,canopy[1:]):
        line(a[5],b[5],.065,.044,edge)
        for k in (0,-1):line(a[k],b[k],.078,.067,teal)
    for h in (-1,1):
        line((s*10.16,h*1.127,1.08),(s*11.13,h*.776,1.027),.186,.135,rubber)
        line((s*10.21,h*1.173,1.101),(s*11.13,h*.831,1.039),.085,.086,white)
        line((s*11.12,h*.791,1.024),(s*11.52,h*.361,.983),.084,.071,blue)
        line((s*8.11,h*1.44,1.161),(s*9.99,h*1.184,.984),.122,.124,teal)
        for j in range(3):line((s*(9.21+j*.174),h*(1.31-j*.029),1.014),(s*(9.35+j*.174),h*(1.286-j*.03),.81),.056,.051,steel)
    # Magnetic suspension bogies, service modules and inboard thruster ducts.
    box(s*6.51,0,.212,2.684,1.798,.39,steel)
    box(s*6.51,0,.154,2.514,2.224,.21,rubber)
    for h in (-1,1):
        box(s*6.51,h*1.118,.18,2.281,.051,.092,blue)
        for x in (-.881,.881):
            line((s*6.51+x,h*1.09,.227),(s*6.51+x,h*1.223,.227),.39,.39,steel,10)
            line((s*6.51+x,h*1.223,.227),(s*6.51+x,h*1.245,.227),.217,.217,edge,8)
    for i in range(4):
        box(s*(.711+i*1.25),0,.232,1.1,1.64,.22,steel)
        box(s*(.711+i*1.25),0,.113,.9,1.48,.049,edge)
# Both sides including doors, glazing gaskets and bright interior partition bars.
for h in (-1,1):
    box(0,1.46*h,1.887,13.26,.02,1.014,rubber)
    box(0,1.464*h,1.291,13.2,.026,.091,teal)
    box(0,1.468*h,.941,13.13,.029,.184,steel)
    box(0,1.486*h,.983,12.88,.024,.039,blue)
    for i in range(12):
        x=(i-5.5)*1.064
        z=1.884;a=.492;b=.399;c=.099
        pts=[(x+u,z+v) for u,v in ((-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),(a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c))]
        plate(h*1.482,pts,amber if i%4==2 else warm)
        box(x,h*1.49,2.18,.954,.021,.062,shell)
        box(x,h*1.49,1.57,.967,.021,.118,amber)
        if i%2:box(x+.21,h*1.505,1.92,.047,.021,.711,steel)
        box(x-.251,h*1.507,1.578,.294,.024,.205,steel)
        box(x-.25,h*1.507,1.716,.255,.022,.122,steel)
        box(x+.251,h*1.507,1.562,.255,.022,.187,steel)
        if i%3==2:
            box(x-.248,h*1.531,1.807,.201,.024,.179,steel)
            box(x-.216,h*1.531,1.957,.159,.022,.171,steel)
    for s in (-1,1):
        y=h*1.465
        box(7.261*s,y,1.579,1.442,.041,1.977,steel)
        for j in (-1,1):
            x=s*7.263+j*.343
            box(x,h*1.491,1.598,.654,.04,1.864,teal)
            box(x,h*1.519,1.91,.496,.04,.952,rubber)
            box(x,h*1.546,1.929,.396,.028,.785,warm)
            box(x,h*1.546,.861,.52,.019,.04,shell)
            box(x+j*.15,h*1.546,1.217,.051,.017,.215,edge)
        box(7.25*s,h*1.413,2.558,1.129,.042,.09,blue)
        for i in range(5):box((4.85+i*.213)*s,h*1.473,1.144,.113,.041,.146,steel)
        for i in range(3):
            x=s*(1.01+i*.197)
            plate(h*1.505,[(x-.081,1.045),(x+.011,1.045),(x+.093,1.224),(x,1.224)],teal)
    box(0,h*1.409,.578,15.471,.078,.106,steel)
    for j in range(11):box((j-5)*1.35,h*1.456,.621,1.175,.074,.071,edge)
bake('train_SeaGlass',11)
# Composite concrete box girder, service lights and recessed power distribution.
def deck(pts,m):loft([[(x,y,z) for y,z in pts] for x in (-12.5,12.5)],m)
deck([(-.721,-1.509),(.721,-1.509),(1.123,-.981),(1.68,-.621),(1.773,-.282),(-1.773,-.282),(-1.68,-.621),(-1.123,-.981)], [shadow,concrete,shadow,concrete,steel,concrete,shadow,concrete])
box(0,0,-1.535,25,.951,.115,steel)
for h in (-1,1):
    box(0,h*.863,-.176,25,.48,.312,steel)
    box(0,h*.862,-.034,25,.357,.068,blue)
    box(0,h*1.68,-.254,25,.297,.319,steel)
    box(0,h*1.833,-.19,25,.053,.052,teal)
    box(0,h*1.819,-.33,25,.068,.087,blue)
    box(0,h*1.13,-.94,25,.211,.253,steel)
    box(0,h*1.238,-.941,25,.066,.044,edge)
    for i in range(10):
        x=-11.25+i*2.5
        line((x,h*.69,-1.525),(x,h*1.66,-.548),.118,.151,shadow)
        box(x,h*1.838,-.31,.202,.11,.217,edge)
        if i%2:box(x,h*1.747,-.486,1.07,.121,.084,warm)
    for j in (-1,1):
        box(j*12.28,h*1.842,-.281,.24,.11,.346,steel)
        box(j*12.28,h*1.905,-.227,.182,.044,.118,red)
for i in range(15):box((i-7)*1.665,0,-.243,.192,3.032,.084,edge)
bake('track_Magnetic',11)
# Main bracket with twin inclined shoulders and hollow centre slit.
def shaft(stations,m):
    loft([[(x*w,y*d+yo,z) for x,y in [(-1,-.65),(-.7,-1),(.7,-1),(1,-.65),(1,.65),(.7,1),(-.7,1),(-1,.65)]] for z,w,d,yo in stations],m)
shaft([(0,1.054,1.131,0),(.521,1.054,1.131,0),(.9,.811,.927,0),(1.329,.669,.788,0),(5.818,.668,.78,0),(6.477,.732,.824,0),(6.981,.681,.6,0)],[concrete,shadow,concrete,concrete,concrete,shadow,concrete,concrete])
for h in (-1,1):
    shaft([(6.142,.711,.525,.285*h),(6.894,.661,.432,.584*h),(8.818,.581,.396,1.469*h),(9.61,.59,.417,1.53*h),(10.116,.543,.358,1.533*h)],concrete)
    box(h*.681,0,3.816,.072,.52,4.899,steel)
    box(h*.726,0,3.916,.068,.069,4.485,blue)
    box(0,h*.795,3.727,.528,.115,4.993,shadow)
    box(0,h*.865,3.916,.094,.053,4.322,teal)
    for s in (-1,1):
        line((s*.705,h*.452,6.481),(s*.601,h*1.52,8.931),.161,.179,steel)
        line((s*.812,h*.452,6.481),(s*.693,h*1.52,8.931),.067,.056,blue)
    box(0,h*1.528,9.415,1.438,.856,.472,steel)
    box(0,h*1.528,9.577,1.512,.911,.18,edge)
    box(0,h*1.55,9.968,1.045,.773,.645,steel)
    box(0,h*1.958,9.985,.76,.077,.104,red)
    for j in range(5):
        box(0,h*.873,1.69+j*.214,.661,.046,.086,gold)
    box(h*.763,0,6.366,.224,1.183,.432,steel)
    box(h*.888,0,6.351,.072,.921,.16,warm)
# Upper cap and side lugs carry the guideway near the outer shoulders.
box(0,0,9.249,1.296,3.667,.335,shadow)
box(0,0,9.121,1.342,2.013,.177,steel)
for h in (-1,1):
    box(0,h*1.865,10.539,.62,.251,.921,steel)
    box(0,h*1.865,10.868,.715,.27,.199,teal)
    box(0,h*2.004,10.868,.51,.053,.093,blue)
bake('pier_Stem',0)
scene.world=bpy.data.worlds.new('Evening');scene.world.color=(.244,.291,.355)
for n,col,energy,direction in [('Sky',(1,.87,.72),3.,(-.65,1,-1.09)),('Back',(.46,.8,1),2.7,(.58,-.91,-.49)),('Fill',(.39,.62,.91),1.41,(0,1,.91))]:
    d=bpy.data.lights.new(n,type='SUN');d.energy=energy;d.color=col;d.angle=.13
    o=bpy.data.objects.new(n,d);scene.collection.objects.link(o)
    o.rotation_euler=V(direction).to_track_quat('-Z','Y').to_euler()
d=bpy.data.cameras.new('Guideway');d.type='ORTHO';d.ortho_scale=27.1
o=bpy.data.objects.new('Guideway',d);scene.collection.objects.link(o);scene.camera=o
o.location=(13.8,-35,4.1);o.rotation_euler=(V((0,0,7.1))-o.location).to_track_quat('-Z','Y').to_euler()
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=5;scene.cycles.max_bounces=2;scene.cycles.use_denoising=False
scene.render.resolution_x=1152;scene.render.resolution_y=659;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder,'rail.blend'))
if 'render' in sys.argv:
    scene.render.filepath='/tmp/rail-preview.png';bpy.ops.render.render(write_still=True)
