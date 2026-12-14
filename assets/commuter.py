"""Tokyo city traffic pack. +Y is forward. Shared procedural tools from vehicles.py."""
import bpy, bmesh, math, os
from math import pi, sin, cos, sqrt
from mathutils import Vector, Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
def finish(name,hexcolor,metal=0,rough=.35,glow=0):
    m=bpy.data.materials.new(name)
    def linear(x):
        x=int(x,16)/255
        return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
    rgba=tuple(linear(hexcolor[i:i+2]) for i in (0,2,4))+(1.,)
    m.diffuse_color=rgba
    m.metallic=metal
    m.roughness=rough
    m['metal']=metal
    m['glow']=glow
    m.use_nodes=True
    bsdf=m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value=rgba
    bsdf.inputs['Metallic'].default_value=metal
    bsdf.inputs['Roughness'].default_value=rough
    if glow:
        bsdf.inputs['Emission Color'].default_value=rgba
        bsdf.inputs['Emission Strength'].default_value=3.0
    if metal>.25:bsdf.inputs['Coat Weight'].default_value=.52
    return m
paint=finish('Solar lacquer','FF9D05',.39,.22)
bright=finish('Saffron edge','FFC128',.37,.23)
bronze=finish('Oxide gold','BA5609',.66,.26)
carbon=finish('Carbon satin','1C1C29',.48,.31)
rubber=finish('Road rubber','171722',0,.65)
shadow=finish('Vent black','080811',0,.82)
tread=finish('Sidewall','242330',.03,.56)
graphite=finish('Graphite','373748',.72,.28)
rim=finish('Titanium','858596',.76,.23)
steel=finish('Forged alloy','C8CDD6',.83,.19)
piano=finish('Piano black','11131F',.42,.15)
glass=finish('Smoked quartz','263B51',.52,.12)
shade=finish('Dark glazing','162032',.53,.1)
red=finish('Racing caliper','C21831',.37,.29)
lens=finish('Smoked garnet','490D1A',.29,.13)
tail=finish('Ruby LED','FF0A29',.08,.2,1)
cherry=finish('Tail filament','FF6553',.12,.18,1)
head=finish('Cold LED','D5F5FF',.14,.16,1)
amber=finish('Indicator','FF7003',.06,.17,1)
ice=finish('Electric blue','55DFFF',.03,.19,1)
enamel=finish('Plate enamel','F8F2D9',.13,.34)
saloon=finish('City paint','699BAE',.48,.25)
def vehicle(name,x=0):
    global prefix,collection,base
    prefix=name+'_'
    collection=bpy.data.collections.new(name.title())
    scene.collection.children.link(collection)
    base=Vector((x,0,0))
def model(name,m,V,F,smooth=False,bevel=0,closed=True):
    mesh=bpy.data.meshes.new(prefix+name)
    mesh.from_pydata([Vector(v)+base for v in V],[],F)
    mesh.materials.append(m)
    o=bpy.data.objects.new(prefix+name,mesh)
    collection.objects.link(o)
    o['origin']=list(base)
    if closed or bevel:
        bm=bmesh.new();bm.from_mesh(mesh)
        if closed:bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        if bevel:
            bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bevel,segments=1,affect='EDGES',clamp_overlap=True)
        bm.to_mesh(mesh);bm.free()
    if smooth:
        for p in mesh.polygons:p.use_smooth=True
    mesh.update()
    return o
def strip(name,m,rows,cap=True,loop=True,smooth=True,flip=False):
    n=len(rows[0]);F=[]
    for i in range(1,len(rows)):
        for j in range(n if loop else n-1):
            a=i*n+j;b=i*n+(j+1)%n
            F.append((a-n,b-n,b,a))
    if cap:
        F+=[tuple(range(n)),tuple(range(len(rows)*n-1,(len(rows)-1)*n-1,-1))]
    if flip:F=[f[::-1] for f in F]
    return model(name,m,[v for row in rows for v in row],F,smooth,closed=loop and cap)
def prism(name,m,verts,offset,bevel=0):
    n=len(verts)
    return model(name,m,list(verts)+[Vector(v)+Vector(offset) for v in verts],
                 [list(range(n)),list(range(2*n-1,n-1,-1))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],bevel=bevel)
def box(name,m,xyz,size,bevel=0,rot=None):
    rotation=Matrix.Rotation(rot[0],3,rot[1]) if rot else Matrix.Identity(3)
    verts=[Vector(xyz)+rotation @ Vector((i*size[0]/2,j*size[1]/2,k*size[2]/2)) for k in (-1,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    return model(name,m,verts,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],bevel=bevel)
def plate(name,m,y,points,d=.012,bevel=0):
    return prism(name,m,[(x,y,z) for x,z in points],(0,d,0),bevel)
def side(name,m,x,points,d=.012,bevel=0):
    return prism(name,m,[(x,y,z) for y,z in points],(d,0,0),bevel)
def beam(name,m,a,b,w,h=None):
    vec=Vector(b)-Vector(a)
    ortho=vec.normalized().orthogonal().normalized()
    vec2=ortho.cross(vec.normalized())
    if h is None:h=w
    corners=[ortho*(i*w/2)+vec2*(j*h/2) for i,j in ((1,1),(1,-1),(-1,-1),(-1,1))]
    return prism(name,m,[Vector(a)+q for q in corners],vec)
def line(name,m,pts,w):
    for a,b in zip(pts,pts[1:]):beam(name,m,a,b,w)
def lathe(name,m,center,axis,profile,n=36,loop=False,smooth=True):
    rows=[]
    for axial,radius in profile:
        row=[]
        for k in range(n):
            a=2*pi*k/n
            u=radius*cos(a);v=radius*sin(a)
            row.append(Vector(center)+Vector((axial,u,v) if axis=='X' else (u,axial,v)))
        rows.append(row)
    if loop:rows.append(rows[0])
    return strip(name,m,rows,not loop,True,smooth,flip=(axis=='Y'))
def cylinder(name,m,center,axis,r,h,n=20):
    return lathe(name,m,center,axis,[(-h/2,r),(h/2,r)],n,smooth=False)
white=finish('Courier white','F2F5F8',.31,.29)
blue=finish('Sea freight','008ABC',.27)
jade=finish('Taxi plate','006949')
gold=finish('Gilt','F4BF57',.47)
def B(m,x,y,z,w,d,h):box(m.name,m,(x,y,z),(w,d,h))
def body(rows,m):
    rings=[]
    for y,w,b,h in rows:
        q=[(w-.05,b),(w,b+.082),(w,h-.082),(w-.04,h-.022),(w-.132,h)]
        rings.append([(x,y,z) for x,z in q]+[(-x,y,z) for x,z in q[::-1]])
    strip('Shell',m,rings,smooth=False)
def wheels(axle,r,x):
    for s in (-1,1):
        for y in (-axle,axle):
            lathe('Tire',rubber,(s*x,y,r),'X',[(s*d,k) for d,k in ((-.14,r),(.023,r),(.044,r-.019))],16,smooth=False)
            cylinder('Rim',steel,(s*(x+.048),y,r),'X',r*.674,.012,12)
            cylinder('Inset',dark,(s*(x+.056),y,r),'X',r*.526,.006,10)
            for j in range(5):
                a=j*pi*.4
                pts=[(s*(x+.062),y+r*l*cos(a+b),r+r*l*sin(a+b)) for l,b in ((.06,-.58),(.572,-.17),(.572,.15),(.06,.58))]
                model('Spoke',steel,pts,[(0,1,2,3) if s>0 else (3,2,1,0)],closed=False)
            strip('Arch',dark,[[(s*(x+.025),y+rr*cos(a*pi/9),r+rr*sin(a*pi/9)) for rr in (r,r+.031)] for a in range(10)],False,False,False,flip=s>0)
def tag(s,y,z,taxi=False):
    B(jade if taxi else enamel,0,s*y,z,.398,.012,.187)
    for i in range(4):B(enamel if taxi else jade,(i-1.5)*.071,s*(y+.008),z-.024,.031,.006,.078)
dark=carbon
vehicle('van',-1.5)
body([(-2.204,.788,.245,1.816),(-2.136,.869,.205,1.917),(-2.033,.883,.167,1.946),(.776,.883,.167,1.946),(1.157,.882,.167,1.911),(1.524,.879,.167,1.699),(1.87,.867,.174,1.226),(2.111,.829,.2,.95),(2.184,.745,.249,.883)],white)
wheels(1.37,.307,.885)
B(dark,0,2.176,.361,1.567,.126,.219)
B(rubber,0,2.198,.698,.889,.061,.274)
for j in range(3):B(steel,0,2.238,.612+j*.077,.773,.018,.017)
B(dark,0,-2.191,.301,1.649,.125,.186)
B(dark,0,-2.218,1.014,.018,.022,1.337)
B(tail,0,-2.224,1.768,.401,.023,.043)
tag(-1,2.243,.617);tag(1,2.246,.34)
for s in (-1,1):
    B(dark,.644*s,2.173,.696,.361,.078,.21)
    B(head,.602*s,2.213,.699,.224,.016,.141)
    B(amber,.759*s,2.217,.699,.069,.016,.149)
    B(dark,.779*s,-2.199,.683,.145,.065,.542)
    for z,m in ((.507,tail),(.672,head),(.831,tail)):B(m,.779*s,-2.239,z,.119,.022,.112)
    B(dark,.381*s,-2.21,1.319,.653,.022,.617)
    B(glass,.381*s,-2.228,1.304,.583,.017,.529)
    for z in (.904,1.643):B(steel,.689*s,-2.22,z,.092,.045,.081)
    B(dark,.186*s,-2.223,.891,.191,.027,.042)
    side('Door',glass,s*.885,[(.592,.972),(1.863,.972),(1.801,1.282),(1.432,1.725),(.593,1.737)],s*.014)
    B(steel,.885*s,-.768,1.327,.01,2.297,.687);B(white,.891*s,-.769,1.327,.01,2.211,.606)
    for y in (.523,-1.521):B(dark,.892*s,y,1.044,.012,.012,1.321)
    for y in (.262,.742):B(dark,.903*s,y,.909,.034,.223,.059)
    B(blue,.888*s,-.102,.753,.02,3.758,.081)
    B(dark,.891*s,-.473,.34,.015,1.438,.082)
    for i in range(3):
        y=-1.52+i*.188
        side('Express',blue,.897*s,[(y,1.148),(y+.101,1.148),(y+.344,1.5),(y+.243,1.5)],s*.005)
    B(dark,.918*s,1.74,1.092,.143,.13,.197)
    B(steel,.923*s,1.668,1.093,.116,.016,.151)
    B(steel,.664*s,-.536,1.961,.073,2.833,.039)
    beam('Wiper',dark,(s*.626,2.05,1.057),(s*.092,1.968,1.192),.023)
strip('Windshield',glass,[[(-w,y,z),(w,y,z)] for y,z,w in [(1.426,1.785,.732),(1.547,1.714,.76),(1.91,1.227,.789),(2.04,1.063,.787)]],False,False,False,False)
vehicle('taxi',1.5)
body([(-2.303,.766,.229,.846),(-2.206,.868,.181,.971),(-1.901,.899,.165,1.024),(-1.503,.908,.165,1.02),(.525,.908,.165,.929),(1.424,.899,.165,.896),(2.087,.874,.192,.811),(2.254,.765,.221,.773)],piano)
wheels(1.399,.326,.912)
def row(y,w,b,t):
    q=[(w,b),(.884*w,t-.071),(.755*w,t-.013),(.584*w,t)]
    return [(x,y,z) for x,z in q]+[(-x,y,z) for x,z in q[::-1]]
roof=[(-1.855,.792,.984,1.045),(-1.201,.831,.958,1.599),(-.949,.838,.937,1.666),(.392,.847,.895,1.673),(.653,.84,.882,1.568),(1.414,.793,.851,.898)]
strip('Cabin',glass,[row(*v) for v in roof],smooth=False)
strip('Roof',piano,[row(y,w+.012,t-.075,t+.022) for y,w,b,t in roof[1:-1]],smooth=False)
for s in (-1,1):
    for i in (0,4):
        a,b=[row(*v)[0:2] for v in roof[i:i+2]]
        prism('Pillar',piano,[(s*(x+.018),y,z) for x,y,z in [a[0],a[1],b[1],b[0]]],(s*.021,0,0))
    for y in (-.817,-.17,.577):beam('Pillar',piano,(s*.848,y,.982),(s*.749,y,1.629),.061)
    for i in range(5):
        a,b=[row(*v)[1] for v in roof[i:i+2]]
        beam('Window edge',steel,(s*a[0],a[1],a[2]),(s*b[0],b[1],b[2]),.027)
    beam('Chrome',steel,(s*.867,-1.536,.998),(s*.879,1.405,.88),.03)
    for y in (-1.071,-.071,1.042):B(dark,s*.912,y,.666,.012,.014,.466)
    for y in (-.863,.106):B(steel,s*.917,y,.827,.026,.169,.031)
    B(gold,s*.914,-.121,.748,.014,3.209,.035)
    B(steel,s*.913,.015,.31,.016,1.926,.045)
    B(piano,s*.897,1.509,.987,.197,.139,.098)
    B(steel,s*.911,1.434,.987,.129,.017,.061)
    B(piano,s*.884,1.511,.933,.032,.036,.139)
    B(steel,s*.666,2.252,.626,.368,.081,.181)
    B(head,s*.641,2.299,.625,.249,.021,.117)
    B(amber,s*.803,2.302,.624,.052,.019,.114)
    B(dark,s*.624,-2.291,.743,.449,.078,.172)
    for i in range(2):B(tail,s*.658,-2.336,.706+.072*i,.339,.013,.039)
    B(amber,s*.454,-2.336,.737,.043,.017,.078)
    B(tail,s*.758,-2.309,.298,.134,.022,.039)
    B(head,s*.716,2.297,.323,.133,.032,.033)
B(steel,0,2.254,.566,.916,.076,.377)
B(rubber,0,2.299,.559,.849,.013,.329)
for i in range(11):B(steel,(i-5)*.071,2.311,.56,.022,.014,.313)
B(dark,0,2.27,.273,1.172,.057,.087)
B(steel,0,-2.302,.614,1.419,.019,.023)
B(steel,0,-2.301,.746,.121,.025,.076)
tag(1,2.326,.329,True);tag(-1,2.328,.484,True)
B(dark,0,0,1.704,.599,.282,.054)
box('Beacon',amber,(0,0,1.806),(.54,.26,.171),.036)
for s in (-1,1):
    B(enamel,0,s*.134,1.797,.246,.017,.101)
    for i in (-1,0,1):B(jade,i*.059,s*.147,1.798,.039,.009,.073)
for c in bpy.data.collections:
    print(c.name,sum(len(p.vertices)-2 for o in c.objects if o.type=='MESH' for p in o.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)),'commuter.blend'))
