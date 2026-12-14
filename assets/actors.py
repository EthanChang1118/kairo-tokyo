"""Kairo • city residents, from parametric sections in metres, facing -Y.
Run from anywhere with Blender 4.3+ in background mode. All geometry is baked.
"""
from collections import defaultdict
from pathlib import Path
from mathutils import Vector, Euler, Quaternion
from math import sin,cos,pi,tau
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
V = Vector
db = bpy.data
palette = {}
parts = {}
origins={"walker":-3.0,"robot":-1.0,"deer":1.0,"heron":3.0}
pivots={"walker":.91,"robot":1.01,"deer":.78,"heron":.08}
def mat(name,hexcode,glow=False,metal=0,rough=.47):
    m=palette[name]=db.materials.new(name)
    m.diffuse_color=tuple((int(hexcode[k:k+2],16)/255)**2.2 for k in [0,2,4])+(1,)
    m.roughness=rough
    m.metallic=metal
    m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=m.diffuse_color
    p.inputs['Metallic'].default_value=metal
    p.inputs['Roughness'].default_value=rough
    if glow:
        m['glow']=1
        p.inputs['Emission Color'].default_value=m.diffuse_color
        p.inputs['Emission Strength'].default_value=2.3
    return name
carbon=mat('Carbon black','151827',False,.37)
rubber=mat('Rubber','262837')
visor=mat('Visor','09141f',False,.35,.13)
silver=mat('Satin titanium','8798a3',False,.83,.22)
teal=mat('Petrol','136871',False,.31)
orange=mat('Safety orange','ff5728',False,.2)
blue=mat('Ion cyan','50ffff',True)
red=mat('Fuchsia','ff305c',True)
gold=mat('Diffuse amber','ffc14a',True)
light=mat('Warm ceramic','efeadb',False,.14)
smoke=mat('Nylon','37334b')
pants=mat('Twill','29283d')
rain=mat('Rain jacket','e54b2f',False,.07,.26)
skin=mat('Ochre','b87961')
hair=mat('Braids','281d28')
canopy=[mat('Dawn','f8756d'),mat('Twilight','cb2957'),mat('Dusk','f44d72')]
ochre=mat('Sika russet','bc6e3d')
roe=mat('Sika chestnut','85492e')
fur=mat('Sika light','d99157')
antler=mat('Antler','764b35')
ivory=mat('Wool','f4daba')
hoof=mat('Hoof','3b2423')
white=mat('Flight','f0f6ff')
shade=mat('Down','a9bdd2')
tip=mat('Barb','617897')
beak=mat('Bill','ff961c')
def change(key):
    global owner,section
    owner=key
    section='core'
def target(name='core'):
    global section
    section=name
def geom(vertices,faces,material,soft=False):
    key=(owner,section,material)
    verts,polys,smooth=parts.setdefault(key,([],[],[]))
    i=len(verts)
    verts.extend(vertices)
    polys.extend([tuple(i+v for v in f) for f in faces])
    smooth.extend([soft]*len(faces))
def loft(rings,m,soft=True,closed=True):
    verts=sum(rings,[])
    n=len(rings[0]); count=len(rings)
    f=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(count-1) for j in range(n)]
    if closed:f.extend([tuple(range(n-1,-1,-1)),tuple(range((count-1)*n,n*count))])
    geom(verts,f,m,soft)
def unit(v):
    return V(v).normalized()
def beam(a,b,r1,r2,m,n=7,soft=True):
    a,b=V(a),V(b)
    q=(b-a).normalized().to_track_quat('Z','Y')
    loft([[p+q@V((r*cos(tau*i/n),r*sin(tau*i/n),0)) for i in range(n)] for p,r in [(a,r1),(b,r2)]],m,soft)
def pipe(pts,r,m,n=6):
    if isinstance(r,(float,int)): r=[r]*len(pts)
    for a,b,ra,rb in zip(pts,pts[1:],r,r[1:]):beam(a,b,ra,rb,m,n)
def ball(pos,rad,m,n=9,l=5,rot=(0,0,0),soft=True):
    q=Euler(rot)
    verts=[]
    for i in range(l-1):
        a=pi*((i+1)/l-.5)
        for j in range(n):
            t=tau*j/n
            verts.append(V(pos)+q.to_matrix()@V((rad[0]*cos(a)*cos(t),rad[1]*cos(a)*sin(t),rad[2]*sin(a))))
    verts.extend([V(pos)+q.to_matrix()@V((0,0,k*rad[2])) for k in (-1,1)])
    f=[(j+i*n,(j+1)%n+i*n,(j+1)%n+(i+1)*n,j+(i+1)*n) for i in range(l-2) for j in range(n)]
    B=n*(l-1)
    for j in range(n):
        f.extend([(B,(j+1)%n,j),(B+1,j+B-n,(j+1)%n+B-n)])
    geom(verts,f,m,soft)
def shell(rows,m,n=10,chamfer=None,soft=True):
    if chamfer is None:
        coords=[(cos(i*tau/n),sin(i*tau/n)) for i in range(n)]
    else:
        c=1-chamfer
        coords=[(1,c),(c,1),(-c,1),(-1,c),(-1,-c),(-c,-1),(c,-1),(1,-c)]
    loft([[(x+a*s,y+b*t,z) for s,t in coords] for x,y,z,a,b in rows],m,soft)
def panel(x,y,z,w,d,h,m,c=.23):
    shell([(x,y,z-h/2,w/2,d/2),(x,y,z+h/2,w/2,d/2)],m,chamfer=c,soft=False)
def capsule(a,b,r,m,n=9):
    a,b=V(a),V(b)
    q=(b-a).to_track_quat('Z','Y')
    rings=[]
    for t,s in [(0,.7),(.12,1),(.8,.92),(1,.66)]:
        rings.append([a.lerp(b,t)+q@V((r*s*cos(i*tau/n),r*s*sin(i*tau/n),0)) for i in range(n)])
    loft(rings,m)
# 01 Alley courier. Layered cropped rain parka and articulated cargo trousers.
change('walker')
for s,side in [(1,'L'),(-1,'R')]:
    target('leg'+side)
    x=.107*s
    shell([(x,-.025,.095,.045,.055),(x,.0,.21,.055,.057),(x,.012,.26,.072,.067),(x,-.012,.42,.08,.079),(x,-.035,.495,.067,.079),(x,-.02,.52,.091,.102),(x,.017,.85,.1,.125),(x,.017,.965,.095,.097)],pants)
    shell([(x,.0,.258,.077,.074),(x,.0,.28,.076,.072)],teal)
    panel(x+s*.084,.0,.65,.065,.155,.172,smoke)
    panel(x+s*.089,-.002,.7,.071,.157,.05,rubber)
    panel(x+s*.124,.0,.65,.004,.095,.016,orange)
    shell([(x,-.041,.015,.068,.14),(x,-.042,.052,.07,.143)],rubber,chamfer=.36)
    shell([(x,-.042,.052,.068,.139),(x,-.038,.088,.07,.13),(x,.005,.13,.059,.078),(x,.005,.187,.053,.072)],carbon,chamfer=.43)
    panel(x,.07,.107,.088,.025,.056,orange)
    for i in range(3):panel(x,-.115+.016*i,.103+.01*i,.082,.011,.008,light)
target()
shell([(0,.01,.79,.234,.149),(0,.02,.868,.214,.128),(0,0,1.21,.2,.127),(0,0,1.4,.244,.133),(0,.004,1.472,.131,.105)],carbon,14)
shell([(0,0,.98,.203,.14),(0,0,1.025,.224,.153),(0,0,1.21,.211,.152),(0,0,1.386,.254,.151),(0,.0,1.456,.177,.121),(0,0,1.485,.121,.107)],rain,14)
shell([(0,0,.97,.213,.144),(0,0,1.024,.225,.155)],smoke,14)
beam((0,-.15,1.01),(0,-.155,1.427),.009,.009,carbon)
beam((.18,-.067,1.4),(-.15,-.158,1.045),.022,.02,rubber)
panel(-.093,-.152,1.097,.202,.072,.124,carbon)
panel(-.092,-.19,1.11,.108,.006,.022,blue)
panel(0,.186,1.265,.32,.172,.356,smoke)
panel(0,.27,1.29,.27,.06,.268,carbon)
panel(0,.302,1.29,.06,.01,.156,red)
# Face, half respirator, wraparound visor, hood, hair.
ball((0,.028,1.61),(.151,.155,.196),rain,12,7)
ball((0,-.063,1.604),(.125,.119,.155),carbon,12)
ball((0,-.083,1.603),(.091,.103,.13),skin,12)
ball((0,-.14,1.551),(.089,.056,.067),rubber)
ball((0,-.154,1.628),(.113,.055,.039),visor)
beam((.088,-.187,1.633),(-.088,-.187,1.633),.006,.006,blue)
ball((0,-.087,1.71),(.128,.147,.034),carbon)
for s in [-1,1]:
    pipe([(s*.1,-.097,1.661),(s*.099,-.133,1.547),(s*.082,-.118,1.423)], [.019,.01,.004],hair)
    pipe([(s*.122,-.079,1.57),(s*.141,-.122,1.42),(s*.141,-.13,1.29)],.006,light)
    elbow=(s*.294,-.014,1.09)
    wrist=(.174,-.234,1.322) if s>0 else (-.286,-.123,.864)
    capsule((s*.197,.007,1.381),elbow,.103,rain)
    ball(elbow,(.083,.083,.081),carbon)
    capsule(elbow,wrist,.086,smoke)
    beam(V(elbow).lerp(V(wrist),.69),V(elbow).lerp(V(wrist),.76),.079,.078,teal)
    ball(wrist,(.061,.06,.073),rubber)
# Umbrella on angled shaft with scalloped edge and exposed ribs.
pipe([(.174,-.225,1.2),(.174,-.225,1.35),(.026,-.03,2.187)],.011,silver)
u=V((.026,-.03,2.146))
for i in range(12):
    a=tau*i/12;b=tau*(i+1)/12
    unitA=V((cos(a),sin(a),0))
    def point(t,r):
        return u+V((r*cos(t),r*sin(t),-.3*r*r-.095*r))
    verts=[]
    for k in range(4):
        r=[.008,.32,.562,.758][k]
        verts.extend([point(a,r),point((a+b)/2,r)+V((0,0,.014*k)),point(b,r)])
    faces=[(j,j+3,j+4,j+1) for row in range(3) for j in range(3*row,3*row+2)]
    geom(verts,faces+list(map(lambda f:tuple(reversed(f)),faces)),canopy[i%3])
    pipe([point(a,r) for r in [.0,.32,.562,.76]],.006,light,4)
    beam(point(a,.756),point(b,.756),.007,.007,red,4)
    if i%2==0:beam((.067,-.085,1.915),point(a,.404),.005,.005,silver,4)
# 02 Urban street-maintenance automaton, face display, LIDAR, pack and utility arms.
change('robot')
for s,side in [(1,'L'),(-1,'R')]:
    target('leg'+side)
    x=s*.141
    shell([(x,-.038,.009,.112,.207),(x,-.047,.064,.111,.2)],rubber,chamfer=.42)
    shell([(x,-.046,.065,.11,.193),(x,-.058,.117,.099,.173),(x,-.02,.17,.088,.126)],light,chamfer=.42)
    panel(x,-.24,.076,.097,.012,.023,blue)
    ankle=(x,0,.185);knee=(s*.159,-.073,.58);hip=(x,0,1.018)
    for p,r in [(ankle,.078),(knee,.096),(hip,.108)]:
        beam(V(p)-V((r,0,0)),V(p)+V((r,0,0)),r,r,carbon,12)
        beam(V(p)+V((s*r,0,0)),V(p)+V((s*(r+.012),0,0)),r*.73,r*.65,silver,10)
    beam(ankle,knee,.058,.075,silver)
    shell([(x,.0,.24,.08,.067),(x,-.027,.38,.084,.091),(x,-.052,.497,.108,.12),(x,-.056,.55,.09,.103)],teal,chamfer=.31,soft=False)
    beam((x,-.085,.284),(x,-.183,.508),.011,.011,blue)
    capsule(knee,hip,.113,carbon)
    shell([(x,-.055,.661,.099,.117),(x,-.019,.831,.124,.13),(x,-.001,.927,.118,.128)],light,chamfer=.48)
    panel(x+s*.118,-.031,.834,.022,.102,.111,orange)
target()
panel(0,.016,1.031,.473,.312,.187,teal)
for i in range(4):beam((0,.0,1.097+i*.044),(0,.0,1.141+i*.044),.157,.146,silver if i%2 else carbon,12)
shell([(0,0,1.192,.164,.134),(0,.012,1.273,.262,.187),(0,-.015,1.577,.31,.227),(0,0,1.68,.226,.16)],light,chamfer=.38,soft=False)
panel(0,-.205,1.479,.344,.12,.175,carbon)
panel(0,-.268,1.503,.244,.018,.044,blue)
for i in range(3):panel(0,-.19,1.277+i*.035,.208,.039,.017,teal)
panel(0,.253,1.471,.383,.185,.428,orange)
for i in range(5):panel(0,.345,1.347+i*.052,.315,.038,.032,carbon)
beam((0,0,1.612),(0,0,1.812),.13,.128,carbon,12)
shell([(0,-.034,1.747,.182,.15),(0,-.058,1.812,.24,.185),(0,-.069,2.02,.251,.194),(0,-.067,2.09,.203,.156)],teal,chamfer=.32)
shell([(0,-.067,2.003,.253,.195),(0,-.067,2.093,.208,.159),(0,-.067,2.111,.182,.144)],light,chamfer=.38)
panel(0,-.246,1.928,.409,.121,.186,visor)
panel(0,-.306,1.879,.097,.019,.012,blue)
beam((0,-.047,2.11),(0,-.047,2.163),.105,.105,carbon,16)
beam((0,-.047,2.163),(0,-.047,2.182),.097,.098,gold,16)
for s in [-1,1]:
    panel(s*.092,-.31,1.949,.059,.022,.083,blue)
    beam((s*.203,-.061,1.927),(s*.281,-.061,1.927),.103,.109,carbon,14)
    beam((s*.28,-.061,1.927),(s*.295,-.061,1.927),.075,.076,orange,14)
    joint=(s*.341,.0,1.564)
    elbow=(s*.401,.036,1.238)
    wrist=(s*.412,-.203,1.036)
    ball(joint,(.123,.126,.129),carbon)
    capsule(joint,elbow,.112,teal)
    ball(V(joint)+V((s*.043,0,.026)),(.123,.139,.137),light,10)
    panel(s*.5,0,1.584,.02,.129,.046,orange)
    beam(V(elbow)-V((.13,0,0)),V(elbow)+V((.13,0,0)),.081,.082,carbon,14)
    beam(elbow,wrist,.073,.065,silver)
    capsule(V(elbow).lerp(V(wrist),.15),V(elbow).lerp(V(wrist),.91),.116,light)
    beam(V(elbow).lerp(V(wrist),.75),V(elbow).lerp(V(wrist),.86),.11,.1,orange)
    ball(wrist,(.075,.074,.066),carbon)
    for j in [-1,0,1]:
        pipe([(s*.406+j*.047,-.22,1.023),(s*.406+j*.047,-.256,.934),(s*.406+j*.047,-.301,.919)],[.019,.019,.012],silver)
# 03 Sika stag. White belly, paired sockets, forked antlers and double rows of spots.
change('deer')
ball((0,.01,.812),(.238,.587,.255),ochre,17,9)
ball((0,.045,.709),(.202,.444,.164),ivory,12)
ball((0,.383,.838),(.234,.268,.257),ochre,13)
ball((0,-.345,.811),(.201,.241,.252),ochre,13)
ball((0,.548,.859),(.177,.122,.166),ivory,10)
ball((0,.652,.965),(.071,.127,.078),roe,9,4,(-.41,0,0))
ball((0,-.486,1.055),(.141,.159,.383),roe,13,7,(.51,0,0))
ball((0,-.637,1.189),(.088,.092,.196),fur,10,5,(.522,0,0))
ball((0,-.669,1.357),(.127,.174,.139),ochre,13,7)
ball((0,-.793,1.288),(.084,.167,.077),fur,11,6,(.373,0,0))
ball((0,-.819,1.251),(.073,.142,.053),ivory,10,5,(.36,0,0))
ball((0,-.933,1.259),(.064,.048,.047),hoof,9)
for s in [-1,1]:
    ball((s*.109,-.75,1.379),(.024,.024,.024),visor)
    ball((s*.094,-.749,1.407),(.025,.053,.012),ivory,7,4,(.36,0,.36*s))
    ball((s*.158,-.61,1.433),(.114,.048,.054),ochre,9,5,(0,-.528*s,.099*s))
    ball((s*.167,-.645,1.443),(.078,.018,.032),ivory,8,4,(0,-.528*s,.099*s))
    pipe([(s*.068,-.653,1.432),(s*.084,-.636,1.548),(s*.136,-.54,1.644),(s*.21,-.51,1.782),(s*.19,-.567,1.954)],[.023,.021,.019,.016,.002],antler)
    pipe([(s*.081,-.642,1.518),(s*.139,-.765,1.645),(s*.128,-.787,1.722)],[.018,.015,.002],antler)
    pipe([(s*.126,-.551,1.632),(s*.141,-.443,1.744),(s*.137,-.423,1.85)],[.016,.01,.002],antler)
    pipe([(s*.21,-.51,1.78),(s*.27,-.656,1.892)],[.014,.002],antler)
    for row in range(3):
        for j in range(10):
            y=-.331+.083*j+.027*row
            z=.813+.068*row+.014*sin(1.7*j)
            x=.238*max(.04,1-((y-.01)/.587)**2-((z-.812)/.255)**2)**.5
            if y>.11:x=max(x,.234*max(.03,1-((y-.383)/.268)**2-((z-.838)/.257)**2)**.5)
            ball((s*x,y,z),(.014,.021,.015),ivory,5,3)
    for front in [True,False]:
        target('legL' if (s>0)==front else 'legR')
        x=s*.117
        y=-.373 if front else .402
        hip=(x,y,.784)
        knee=(x,y+.033,.411) if front else (x,y-.085,.52)
        ankle=(x,y+.012,.117)
        hock=(x,y+.114,.328)
        ball((x,y,.701),(.087,.12 if front else .141,.203),ochre,11,5,(0 if front else -.214,0,0))
        beam(hip,knee,.08 if front else .101,.043 if front else .058,ochre,9)
        ball(knee,(.046,.047,.058),roe)
        if front:beam(knee,ankle,.036,.026,fur)
        else:
            beam(knee,hock,.055,.034,ochre)
            ball(hock,(.031,.042,.039),roe)
            beam(hock,ankle,.03,.022,fur)
        ball(ankle,(.037,.036,.032),roe)
        beam(ankle,(x,y-.025,.048),.026,.031,roe)
        for k in [-1,1]:
            shell([(x+k*.017,y-.04,.006,.019,.048),(x+k*.016,y-.041,.039,.019,.045),(x+k*.013,y-.021,.064,.015,.028)],hoof,7)
        target()
# 04 Egret in sweeping glide. Each primary and cover feather individually lofted.
change('heron')
ball((0,.005,.05),(.088,.28,.092),shade,11,7)
ball((0,-.061,.065),(.082,.21,.088),white,12,6)
pipe([(0,-.167,.075),(0,-.293,.041),(0,-.311,.12),(0,-.241,.153),(0,-.277,.203),(0,-.421,.224)],[.069,.046,.038,.037,.033,.037],white,9)
ball((0,-.415,.212),(.043,.085,.047),white)
beam((0,-.456,.206),(0,-.708,.198),.026,.001,beak,8)
for s in [-1,1]:
    ball((s*.039,-.432,.228),(.01,.012,.011),carbon,6,4)
    beam((s*.011,-.38,.244),(s*.013,-.202,.285),.011,.001,white)
    pipe([(s*.036,.135,.03),(s*.033,.34,.018),(s*.042,.569,.014)], [.017,.009,.006],carbon)
    for i in [-1,0,1]:beam((s*.042,.56,.015),(s*.04+i*.025,.661,.009),.006,.001,carbon,5)
for i in range(-4,5):
    ball((i*.012,.245,.077),(.021,.161,.023),white,6,4,(.092,0,-i*.045))
for s in [-1,1]:
    target('wingL' if s>0 else 'wingR')
    # Leading edge zigzag follows humerus, ulna and hand.
    path=[(.066,-.061,.08),(.261,.031,.147),(.546,-.129,.178),(.721,-.09,.145)]
    pipe([(s*x,y,z) for x,y,z in path],[.065,.05,.04,.02],white,9)
    for layer in range(3):
        for j in range(19):
            t=j/18
            lower=t*3
            i=min(2,int(lower))
            pt=V(path[i]).lerp(V(path[i+1]),lower-i)
            length=(.332+.062*t)*(1-.29*layer)
            v=V((.03+.24*t**4,length,-.065+.065*t))
            side=V((1,-v.x/length,0)).normalized()
            rings=[]
            for a,w,zoff in [(0,.019,0),(.26,.051,.027),(.73,.037,.016),(.939,.023,.008),(1,.001,0)]:
                ctr=pt+v*a+V((0,0,zoff+layer*.015))
                rings.append([(s*p.x,p.y,p.z) for p in [ctr+side*w,ctr+V((0,0,-.008)),ctr-side*w,ctr+V((0,0,.009))]][::s])
            loft(rings,tip if layer==0 and t>.61 else (shade if layer==1 else white))
# One mesh per animation channel and material, with pivots stored in source.
for (actor,group,material),(v,f,smooth) in parts.items():
    name=actor+'_'+group+'_'+material
    mesh=db.meshes.new(name)
    mesh.from_pydata(v,[],f)
    mesh.update()
    for poly,flag in zip(mesh.polygons,smooth):
        poly.use_smooth=flag
    obj=db.objects.new(name,mesh)
    mesh.materials.append(palette[material])
    obj['origin']=[origins[actor],0.,0.]
    obj['pivot']=[0.,0.,pivots[actor]]
    obj.location.x=origins[actor]
    bpy.context.collection.objects.link(obj)
for actor in origins:
    print(actor,sum(len(o.data.loop_triangles) for o in db.objects if o.name.startswith(actor)))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).with_suffix('.blend').resolve()))
