"""Build the Kairo K-86 track coupe, one reusable wheel and a city saloon.
Run Blender 4.3 in background mode with -P assets/vehicles.py. Units are metres.
All geometry is original. The vehicle forward direction is positive Y.
"""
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
def sample(points,t):
    # Shape-preserving Hermite interpolation at stamped body stations.
    for i in range(len(points)-1):
        a,*v=points[i];b,*w=points[i+1]
        if t<=b+1e-5:
            u=max(0,min(1,(t-a)/(b-a)))
            out=[]
            for j,(p,q) in enumerate(zip(v,w)):
                def deriv(line):
                    if line==0 or line==len(points)-1:return 0
                    x0=points[line-1][0];x1=points[line][0];x2=points[line+1][0]
                    s0=(points[line][j+1]-points[line-1][j+1])/(x1-x0)
                    s1=(points[line+1][j+1]-points[line][j+1])/(x2-x1)
                    return 0 if s0*s1<=0 else 2*s0*s1/(s0+s1)
                out.append(p+(q-p)*u*u*(3-2*u)+(b-a)*u*(1-u)*((1-u)*deriv(i)-u*deriv(i+1)))
            return out
    return points[-1][1:]
def both(points):
    return points+[(-x,y,z) for x,y,z in points[-2:0:-1]]
vehicle('coupe')
# Width, centre height, shoulder crown, lower body. Baseline is the ground plane.
sections=[
 (-2.235,.883,.914,.909,.27),(-2.195,.975,.94,.94,.213),
 (-2.06,1.01,.956,.977,.176),(-1.77,1.056,.924,1.008,.161),
 (-1.39,1.081,.894,1.002,.16),(-.96,1.044,.871,.957,.155),
 (-.53,.973,.837,.891,.16),(.28,.95,.807,.824,.157),
 (.93,.995,.776,.813,.15),(1.39,1.028,.741,.862,.144),
 (1.77,1.007,.712,.798,.146),(2.08,.967,.685,.693,.165),
 (2.20,.903,.621,.642,.178),(2.245,.728,.594,.586,.204)]
axles=(-1.39,1.39)
def cross(y,bottom=None):
    w,z,h,b=sample(sections,y)
    if bottom is not None:b=bottom
    t=h-.082-b
    return [(0,y,z),(.38*w,y,z-.006),(.59*w,y,z-.014),(.705*w,y,z*.6+h*.4-.008),(.783*w,y,h-.01),(.858*w,y,h),(.919*w,y,h-.013),(.958*w,y,h-.038),(.983*w,y,h-.082),(.997*w,y,b+t*.78),(w,y,b+t*.55),(.994*w,y,b+t*.51),(.986*w,y,b+t*.45),(.957*w,y,b+t*.15),(.95*w,y,b)]
def opening(cy):
    return [(cy+.402*cos(pi*k/20),.354+.402*sin(pi*k/20)) for k in range(20,-1,-1)]
stations=[]
def segment(lo,hi):
    ys=sorted(set([lo,hi]+[r[0] for r in sections if lo<r[0]<hi]+[lo+(hi-lo)*k/6 for k in range(1,6)]))
    stations.extend((y,None) for y in ys)
segment(-2.235,-1.792);stations+=opening(-1.39);segment(-.988,.988);stations+=opening(1.39);segment(1.792,2.245)
# Winding runs from left rocker up across the roofline and down to the right.
rows=[]
for y,b in stations:
    row=cross(y,b)
    rows.append([(-x,y,z) for x,y,z in row[:0:-1]]+row)
strip('Stamped panels',paint,rows,False,False,True)
for idx in [0,-1]:
    row=rows[idx]
    plate('Bumper foundation',paint,row[0][1],[(x,z) for x,y,z in row],.06 if idx==0 else -.06)
box('Floorpan',shadow,(0,0,.233),(1.51,4.27,.164),.035)
for s in (-1,1):
    # Arches and wheel wells have an actual cutout. The high lip covers the fender gap.
    for cy in axles:
        arch=[(cy-.402,.161)]+opening(cy)+[(cy+.402,.161)]
        lip=[];liner=[]
        for y,z in arch:
            w=sample(sections,y)[0];u=(y-cy)/.402;v=max(0,(z-.354)/.402)
            r=1.087 if cy<0 else 1.069
            lip.append([(s*.936*w,y,z+.002),(s*(r-.03),y,z),(s*r,y,z+.009),(s*(r-.004),y+.021*u,z+.024*v+.008),(s*(w*.986),y+.048*u,z+.044*v+.014),(s*(w*.945),y+.072*u,z+.069*v+.022)])
            liner.append([(s*.719,y,z),(s*(r-.015),y,z-.012)])
        strip('Sculpted flare',paint,lip,False,False,True,flip=s==1)
        strip('Radial liner',shadow,liner,False,False,True,flip=s==1)
        side('Inside wheel well',shadow,s*.71,arch,s*.05)
        for j in (2,5,9,13,17,20):
            _,y,z=lip[j][3]
            cylinder('Fender screw',graphite,(s*(r-.003),y,z),'X',.008,.01,7)
    side('Rocker skirt',carbon,s*.848,[(-.958,.17),(-.882,.255),(-.703,.211),(.873,.204),(.965,.135),(.804,.109),(-.859,.109)],s*.184,.009)
    side('Skirt lip',bright,s*1.027,[(-.884,.128),(.866,.128),(.732,.143),(-.853,.148)],s*.012)
    def flank(y,z,delta=0):return (s*(sample(sections,y)[0]*.998+delta),y,z)
    # Door channel, split blade handle and rear side duct.
    line('Door reveal',carbon,[flank(y,z) for y,z in [(-.59,.84),(-.544,.722),(-.485,.564),(-.449,.31),(-.34,.243),(.575,.24),(.678,.3),(.764,.58),(.807,.758)]],.008)
    side('Side cooling duct',piano,s*.998,[(-.943,.364),(-.793,.661),(-.623,.697),(-.706,.431),(-.853,.29)],s*.023,.007)
    for j in range(4):
        side('Duct strake',graphite,s*1.019,[(-.881+j*.038,.408+j*.064),(-.747+j*.023,.428+j*.064),(-.752+j*.023,.44+j*.064),(-.886+j*.038,.428+j*.064)],s*.007)
    box('Flush handle',carbon,(s*.971,-.355,.707),(.022,.213,.037),.007)
    box('Handle light',steel,(s*.984,-.353,.711),(.008,.147,.009))
    # Mirror, stem and integrated indicator.
    beam('Mirror stem',carbon,(s*.793,.635,.91),(s*1.006,.572,.952),.047)
    box('Mirror shell',paint,(s*1.042,.581,.968),(.215,.136,.101),.032)
    box('Mirror lens',shade,(s*1.045,.513,.963),(.168,.012,.057),.005)
    box('Mirror signal',amber,(s*1.069,.649,.959),(.119,.011,.012),.004)
# Wraparound cabin, glass divided at the A and C pillars.
cabin=[(-1.64,.88,.899,.819),(-1.39,.88,1.006,.825),(-1.11,.865,1.141,.824),(-.756,.839,1.309,.82),(-.51,.821,1.376,.813),(-.225,.82,1.395,.799),(.125,.841,1.374,.791),(.313,.85,1.306,.772),(.758,.867,1.016,.749),(1.09,.84,.77,.727)]
def cabinrow(y):
    w,h,b=sample(cabin,y);dz=h-b
    return [(w*x,y,h-dz*t) for x,t in [(0,0),(.37,.012),(.63,.038),(.748,.069),(.814,.119),(.846,.173),(.908,.46),(.983,.902),(1,1)]]
ys=sorted(set([a[0] for a in cabin]+[-1.64+2.73*i/25 for i in range(26)]))
def pane(name,m,lo,hi,first,last,offset):
    for s in (-1,1):
        lines=[]
        for y in sorted(set([lo,hi]+[v for v in ys if lo<v<hi])):
            lines.append([(s*(x+offset*(x/.82)),y,z+offset) for x,y,z in cabinrow(y)[first:last]])
        strip(name,m,lines,False,False,True,flip=s<0)
pane('Glasshouse',glass,-1.64,1.09,0,9,0)
pane('Roof',paint,-.681,.242,0,6,.011)
pane('Dark sunstrip',shade,.245,.299,0,5,.006)
pane('A pillar',carbon,.209,1.078,4,6,.009)
pane('Roof rail',carbon,-.68,.238,4,6,.014)
pane('Quarter glass',shade,-1.386,-.316,5,9,.004)
pane('B pillar',piano,-.369,-.309,5,9,.011)
pane('Flying buttress',paint,-1.605,-.662,4,7,.014)
pane('C pillar',paint,-1.467,-1.091,6,9,.014)
pane('Rear edging',piano,-1.571,-1.495,0,6,.007)
for s in (-1,1):
    line('Window seal',piano,[(s*(sample(cabin,y)[0]*.968),y,sample(sections,y)[2]-.006) for y in [-1.055,-.751,-.48,-.082,.326,.726,.918]],.019)
for j in range(7):
    y=-1.425+j*.084
    pts=cabinrow(y)[:5]
    line('Rear defogger',graphite,[(-x,y,z+.004) for x,y,z in pts[:0:-1]]+[(x,y,z+.004) for x,y,z in pts],.004)
# Rear fascia. The ruby rings are modelled as beveled annular lenses.
def ring(name,m,pos,axis,inner,outer,thick,n=36):
    h=thick/2
    lathe(name,m,pos,axis,[(h,inner),(-h,inner),(-h,outer),(h,outer)],n,True,False)
def halfplate(name,m,y,pts,d=.012,bevel=0):
    plate(name,m,y,pts+[(-x,z) for x,z in reversed(pts)],d,bevel)
halfplate('Tail ledge',paint,-2.252,[(.674,.958),(.856,.952),(.942,.907),(.929,.784),(.791,.713),(.626,.725)],.137,.012)
halfplate('Lens surround',carbon,-2.256,[(.256,.866),(.802,.881),(.924,.839),(.974,.765),(.959,.587),(.9,.529),(.354,.521),(.261,.582)],.118,.012)
halfplate('Dark tail panel',piano,-2.265,[(.241,.846),(.805,.864),(.907,.828),(.949,.772),(.94,.6),(.883,.55),(.365,.55),(.26,.613)],.016,.004)
halfplate('Hot deck edge',bright,-2.254,[(.31,.93),(.845,.933),(.89,.921),(.341,.917)],.011)
halfplate('Centre light recess',carbon,-2.257,[(.342,.927),(.3,.863),(.245,.856)],.01)
box('Stop bar',tail,(0,-2.267,.903),(.607,.018,.024),.007)
box('Stop core',cherry,(0,-2.277,.903),(.545,.004,.006))
for s in (-1,1):
    for x in (.464,.795):
        # Blackened chrome, red lens, inner ruby glass and split eyelid.
        center=(x*s,-2.267,.697)
        cylinder('Optic cup',lens,center,'Y',.145,.012,36)
        ring('Optic bezel',graphite,(x*s,-2.272,.697),'Y',.132,.147,.009)
        ring('Tail corona',tail,(x*s,-2.274,.697),'Y',.088,.128,.021)
        ring('Light guide',cherry,(x*s,-2.286,.697),'Y',.117,.123,.008)
        ring('Optic return',red,(x*s,-2.278,.697),'Y',.069,.083,.009)
        cylinder('Optic centre',lens,(x*s,-2.277,.697),'Y',.067,.009,24)
        box('Reverse light',red,(x*s,-2.285,.697),(.105,.009,.015))
    # Outer lamps turn onto quarter panels.
    beam('Side marker',tail,(s*.942,-2.25,.789),(s*1.017,-2.076,.782),.021)
    # A coloured accent on the bumper and the side extraction louvres.
    plate('Bumper cheek',paint,-2.236,[(s*x,z) for x,z in [(.258,.547),(.939,.564),(.973,.533),(.974,.389),(.929,.329),(.385,.342),(.26,.38)]],.117,.009)
    plate('Rear bumper cut',carbon,-2.245,[(s*x,z) for x,z in [(.736,.524),(.932,.535),(.893,.394),(.799,.401)]],.016,.004)
    for k in range(3):box('Bumper louver',graphite,(s*(.842-.005*k),-2.254,.427+.036*k),(.098+.022*k,.013,.012))
    box('Rear marker',red,(s*.523,-2.249,.425),(.274,.015,.021),.006)
    box('Corner reflector',tail,(s*.508,-2.259,.426),(.213,.005,.007))
    plate('Badge wing',bright,-2.284,[(s*x,z) for x,z in [(0,.667),(.18,.742),(.142,.692),(0,.63)]],.013,.005)
    plate('Badge slash',bronze,-2.282,[(s*x,z) for x,z in [(.036,.687),(.108,.757),(.126,.757),(.097,.715)]],.018)
# License housing, lamps, window for the procedural plate.
halfplate('Deck recess',carbon,-2.261,[(.252,.603),(.34,.527),(.3,.339),(.269,.313)],.045,.008)
box('Tail number surround',piano,(0,-2.268,.46),(.511,.027,.257),.011)
box('Plate',(enamel),(0,-2.279,.46),(.464,.01,.216),.004)
for s in (-1,1):
    box('Plate illumination',head,(s*.173,-2.284,.583),(.062,.011,.008))
    cylinder('Plate screw',graphite,(s*.194,-2.286,.538),'Y',.007,.007,8)
# Aerodynamic underside. Fins terminate at the exposed quad tips.
halfplate('Rear apron',carbon,-2.254,[(.27,.384),(.672,.37),(.937,.369),(.987,.322),(.945,.208),(.737,.144),(.483,.126)],.394,.017)
halfplate('Rear valance',shadow,-2.266,[(.273,.319),(.551,.284),(.931,.339),(.921,.203),(.718,.172),(.556,.212),(.454,.196)],.024,.007)
halfplate('Venturi ramp',graphite,-2.278,[(.276,.285),(.431,.257),(.54,.179),(.527,.144),(.378,.203),(.274,.227)],.034,.005)
for s in (-1,1):
    for d in (.16,.314,.49,.571):
        side('Air fence',carbon,s*d,[(-2.298,.261),(-2.053,.288),(-1.733,.141),(-2.199,.087),(-2.298,.107)],s*.016,.003)
        box('Fence tip',rim,(s*(d+.008),-2.301,.192),(.009,.004,.095))
    for x in (.689,.861):
        cylinder('Exhaust well',shadow,(s*x,-2.258,.262),'Y',.088,.03,24)
        lathe('Heat stained tip',rim,(s*x,-2.275,.262),'Y',[(.026,.066),(-.054,.066),(-.054,.077),(-.046,.082),(.026,.082)],24,True)
        cylinder('Deep exhaust',shadow,(s*x,-2.311,.262),'Y',.067,.022,24)
        ring('Chrome edge',steel,(s*x,-2.331,.262),'Y',.068,.073,.004,24)
# Split racing pylon, endplates and swept aerofoil.
for s in (-1,1):
    box('Wing shoe',graphite,(s*.67,-1.907,.95),(.137,.29,.043),.014)
    side('Pylon leading',carbon,s*.654,[(-2.064,.952),(-2.004,.954),(-1.818,1.192),(-1.897,1.201)],s*.029,.006)
    side('Pylon trailing',carbon,s*.654,[(-1.867,.952),(-1.786,.962),(-1.82,1.213),(-1.859,1.203)],s*.028,.005)
    for y in (-1.998,-1.81):cylinder('Wing fastener',rim,(s*.691,y,.991),'X',.009,.008,8)
    endplate=[(-2.153,1.104),(-2.162,1.291),(-2.047,1.302),(-1.774,1.257),(-1.714,1.172),(-1.773,1.129),(-1.942,1.132)]
    side('Wing endplate',carbon,s*1.015,endplate,s*.025,.005)
    side('Wing graphic',bright,s*1.041,[(-2.134,1.268),(-2.013,1.269),(-1.798,1.242),(-2.014,1.254),(-2.134,1.247)],s*.002)
    side('Wing accent',bronze,s*1.041,[(-2.125,1.225),(-1.984,1.24),(-2.122,1.215)],s*.002)
    # Deck ventilation blades
    for i in range(4):
        y=-1.728+i*.045
        z=sample(sections,y)[2]
        box('Rear deck slash',carbon,(s*.874,y,z+.006),(.127,.026,.013),.003)
airfoil=[]
for t in (-1.025,-.957,-.691,-.455,0,.455,.691,.957,1.025):
    z=1.179+.031*t*t;y=-1.913-.05*t*t
    airfoil.append([(t,y+dy,z+dz) for dy,dz in [(-.172,.062),(-.15,.069),(.091,.04),(.149,.02),(.154,.009),(.112,-.009),(-.115,.021),(-.169,.034)]])
strip('Airfoil',carbon,airfoil)
for a,b in zip(airfoil,airfoil[1:]):beam('Wing gurney',graphite,a[0],b[0],.013)
# Nose, angular daytime running lights and recessed intakes.
halfplate('Nose wedge',paint,2.178,[(.716,.651),(.887,.626),(.943,.547),(.908,.234),(.822,.186),(.514,.205),(.362,.323)],.067,.014)
halfplate('Cooling opening',shadow,2.241,[(.489,.477),(.568,.237),(.512,.178)],.015,.005)
for j in range(4):
    box('Radiator bar',graphite,(0,2.258,.271+.048*j),(1.016-.035*j,.016,.012))
for j in range(-6,7):box('Radiator fin',carbon,(j*.067,2.251,.358),(.011,.011,.189))
for s in (-1,1):
    plate('Nose duct',piano,2.231,[(s*x,z) for x,z in [(.628,.462),(.887,.494),(.881,.276),(.629,.228),(.589,.256)]],.024,.006)
    for j in range(3):
        plate('Duct blade',graphite,2.257,[(s*x,z+.052*j) for x,z in [(.625,.28),(.87,.323),(.87,.337),(.625,.295)]],.016)
    plate('Headlamp visor',piano,2.211,[(s*x,z) for x,z in [(.285,.595),(.857,.629),(.937,.568),(.87,.515),(.488,.481)]],.049,.01)
    line('LED eyebrow',head,[(s*.336,2.265,.591),(s*.842,2.265,.616),(s*.9,2.263,.572)],.021)
    line('LED low beam',head,[(s*.457,2.265,.539),(s*.694,2.265,.562)],.013)
    for k in (0,1,2):
        box('Projector',ice,(s*(.766+k*.038),2.267,.561),(.02,.012,.043),rot=(-s*.26,'Y'))
    beam('Turn lamp',amber,(s*.914,2.251,.571),(s*.964,2.1,.62),.019)
    side('Nose canard',carbon,s*.907,[(1.897,.176),(2.174,.194),(2.208,.297),(2.099,.269)],s*.081,.007)
    for j in (0,1):
        x=s*(.384+.038*j)
        l=[(x,y,sample(sections,y)[1]+.002) for y in [1.101,1.346,1.588,1.782,1.981,2.094]]
        line('Bonnet crease',bright if j==0 else bronze,l,.009)
    for k in range(5):
        y=1.183+k*.065
        p=cross(y)
        beam('Fender slot',carbon,(s*p[4][0],y,p[4][2]+.012),(s*p[6][0],y,p[6][2]-.006),.029)
    # Recessed heat extractor.
    for j in range(4):
        y=1.35+.088*j
        box('Hood extractor',carbon,(.237*s,y,sample(sections,y)[1]+.011),(.21,.067,.018),.006,rot=(-.131,'X'))
box('Splitter',carbon,(0,2.139,.163),(1.952,.292,.064),.022)
box('Splitter accent',bright,(0,2.282,.179),(1.801,.009,.009))
# Forged directional wheels. The centring reference and wheel axis are neutral.
vehicle('wheel')
lathe('Tire',rubber,(0,0,0),'X',[(-.119,.269),(-.141,.288),(-.145,.318),(-.131,.344),(-.103,.354),(.103,.354),(.131,.344),(.145,.318),(.141,.288),(.119,.269)],40,True)
ring('Sidewall bead',tread,(.145,0,0),'X',.308,.314,.002,36)
lathe('Rim',graphite,(0,0,0),'X',[(-.126,.246),(-.12,.278),(.139,.278),(.151,.271),(.147,.253),(.128,.25)],36,True)
ring('Rim highlight',steel,(.151,0,0),'X',.257,.266,.005,36)
cylinder('Brake rotor',rim,(.035,0,0),'X',.227,.024,28)
cylinder('Hub disc',graphite,(.059,0,0),'X',.107,.044,20)
box('Caliper',red,(.075,.166,0),(.042,.087,.208),.016)
for k in range(10):
    angle=2*pi*k/10
    def radial(x,r,a=0):
        return x,r*cos(angle+a),r*sin(angle+a)
    verts=[radial(.092,.05,-.31),radial(.126,.262,-.053),radial(.128,.266,.085),radial(.099,.064,.204)]
    prism('Swept spoke',graphite,verts,(.015,0,0))
    bead=[radial(.108,.06,-.27),radial(.143,.26,-.053),radial(.144,.26,.012),radial(.112,.063,-.17)]
    prism('Diamond cut edge',steel,bead,(.003,0,0))
    for j in (0,1):
        cylinder('Rotor drilling',shadow,radial(.048,.19-.032*j,.214+j*.118),'X',.012,.003,5)
    if k%2==0:cylinder('Wheel bolt',steel,radial(.129,.045),'X',.011,.018,6)
cylinder('Hub',graphite,(.108,0,0),'X',.067,.027,18)
cylinder('Centre lock',bronze,(.127,0,0),'X',.029,.021,8)

# Utility saloon. The shorter greenhouse angles, uncluttered roof and flared
# rear shoulder intentionally read as a distinct long-wheelbase platform.
vehicle('sedan',4)
profile=[
 (-2.319,.763,.807,.863),(-2.27,.904,.881,.938),(-2.072,.949,.952,.985),(-1.742,.958,.968,1.002),
 (-1.411,.962,.946,.988),(-.886,.939,.913,.961),(-.345,.921,.867,.925),
 (.421,.926,.829,.897),(.975,.934,.803,.879),(1.414,.957,.784,.87),
 (1.917,.943,.738,.801),(2.172,.892,.712,.735),(2.271,.831,.678,.684),(2.31,.701,.635,.627)]
def s_cross(y,low):
    w,h,e=sample(profile,y)
    half=[(0,y,h),(.643*w,y,h+.004),(.813*w,y,e),(.94*w,y,e-.017),(.99*w,y,e-.065),(w,y,(e+low)*.5),(.946*w,y,low)]
    return [(-x,y,z) for x,y,z in half[:0:-1]]+half
s_rows=[]
for a,b in [(-2.319,-1.823),(-1.077,1.077),(1.823,2.31)]:
    s_rows.extend(s_cross(y,.177) for y in [a]+[v[0] for v in profile if a<v[0]<b]+[b])
    if b<1.4:
        for k in range(11):
            a0=pi*(1-k/10)
            s_rows.append(s_cross((1.45 if b>0 else -1.45)+.373*cos(a0),.342+.373*sin(a0)))
strip('Body',saloon,s_rows,False,False)
for row in [s_rows[0],s_rows[-1]]:
    plate('Outer skin',saloon,row[0][1],[(x,z) for x,y,z in row],.019 if row[0][1]<0 else -.019)
box('Floor',shadow,(0,0,.245),(1.54,4.416,.134))
glass_sections=[(-1.927,.82,.955,.897),(-1.603,.834,1.146,.891),(-1.108,.836,1.385,.888),(-.72,.821,1.475,.887),(-.274,.821,1.514,.857),(.26,.831,1.498,.832),(.48,.838,1.435,.828),(.803,.846,1.217,.807),(1.269,.854,.799,.771)]
def canopy(y,offset=0):
    w,h,b=sample(glass_sections,y)
    points=[(x*(w+offset),y,h-q*(h-b)+offset) for x,q in [(0,0),(.66,.022),(.814,.086),(.852,.137),(1,1)]]
    return [(-x,y,z) for x,y,z in points[:0:-1]]+points
strip('Anthracite canopy',glass,[canopy(y) for y,w,h,b in glass_sections],False,False)
strip('Moon roof',saloon,[canopy(y,.012)[1:-1] for y in (-.997,-.72,-.274,.26,.444)],False,False)
for s in (-1,1):
    for lo,hi,m in [(-1.804,-1.32,saloon),(-.448,-.345,piano),(.927,1.132,graphite)]:
        strip('Pillar',m,[[(s*x,y,z) for x,y,z in canopy(y,.013)[-3:]] for y in (lo,(lo+hi)*.5,hi)],False,False,flip=s<0)
    segment=[(-1.723,-.993),(-.993,.444),(.444,1.138)]
    line('Window edge',rim,[(s*x,y,z) for x,y,z in [canopy(y,.017)[-2] for y in [-1.821,-1.48,-1.1,-.745,-.251,.257,.479,.802,1.16]]],.018)
    for y in (-.921,-.281,.961):
        p=sample(profile,y)
        beam('Inset seam',(carbon),(s*p[0],y,.318),(s*p[0],y+.034,p[2]-.072),.009)
    for y in (-.755,-.107):box('Door pull',steel,(s*(sample(profile,y)[0]-.006),y,.778),(.021,.164,.024))
    box('Mirror',saloon,(s*.936,.82,.959),(.227,.126,.097),.021)
    box('Lens',shade,(s*.94,.757,.954),(.164,.012,.063))
    box('Mirror turn',amber,(s*.97,.886,.961),(.115,.007,.013))
    box('Sill',carbon,(s*.899,.004,.181),(.105,2.035,.082))
    box('Sill trim',rim,(s*.954,.013,.217),(.015,1.935,.019))
    for y in [-1.45,1.45]:
        # Low tessellation radial treads and seven turbine spokes.
        wheel_yz=(s*.835,y,.34)
        cylinder('Tire',rubber,wheel_yz,'X',.34,.241,24)
        cylinder('Rim',rim,(s*.956,y,.34),'X',.25,.018,18)
        cylinder('Inner',graphite,(s*.967,y,.34),'X',.227,.016,18)
        cylinder('Hub',rim,(s*.981,y,.34),'X',.077,.021,9)
        for j in range(7):
            a=j*2*pi/7
            side('Rotor',steel,s*.973,[(y+r*cos(a+b),.34+r*sin(a+b)) for r,b in [(.052,-.48),(.231,.035),(.234,.393),(.073,.23)]],s*.009)
        arch=[]
        for k in range(11):
            a=pi*k/10
            arch.append([(s*(.98-.076*j),y+r*cos(a),.342+r*sin(a)) for j,r in ((1,.367),(0,.367),(0,.382),(1,.391))])
        strip('Arch trim',graphite,arch,False,False,flip=s==1)
halfplate('Rear mask',piano,-2.337,[(.779,.859),(.887,.827),(.923,.733),(.78,.619),(.235,.651)],.118,.01)
halfplate('Rear accent',tail,-2.346,[(.754,.815),(.877,.766),(.85,.742),(.727,.775)],.016)
halfplate('Rear diffuser',carbon,-2.3,[(.774,.356),(.907,.331),(.871,.199),(.658,.153)],.23,.011)
box('Rear plate',(enamel),(0,-2.337,.494),(.424,.019,.194))
box('Sensor array',carbon,(0,-2.352,.767),(.172,.022,.086))
box('Rear badge',ice,(0,-2.368,.769),(.083,.01,.013))
box('Lower lamps',tail,(0,-2.322,.282),(.783,.014,.011))
halfplate('Front grille',piano,2.22,[(.775,.668),(.876,.62),(.888,.519),(.781,.455),(.467,.442),(.294,.522)],.094,.014)
halfplate('Lower inlet',carbon,2.224,[(.74,.437),(.888,.374),(.851,.209),(.657,.177)],.097,.007)
for s in (-1,1):
    for k in range(3):
        plate('Tail strips',tail,-2.348,[(s*x,z) for x,z in [(.591+.092*k,.669),(.653+.092*k,.669),(.69+.092*k,.749),(.638+.092*k,.749)]],.019)
    beam('Tail corner',tail,(s*.877,-2.327,.753),(s*.95,-2.108,.721),.031)
    box('Tail reflector',red,(s*.681,-2.318,.299),(.229,.015,.043))
    line('Headlight ribbon',head,[(s*.108,2.324,.611),(s*.548,2.324,.606),(s*.832,2.32,.628),(s*.93,2.106,.608)],.028)
    box('Beam',head,(s*.662,2.328,.547),(.294,.022,.054))
    box('Turn light',amber,(s*.839,2.322,.546),(.047,.019,.04))
    plate('Split intake',shadow,2.318,[(s*x,z) for x,z in [(.525,.257),(.745,.259),(.837,.397),(.584,.39)]],.019)
    beam('Fog lamp',head,(s*.787,2.344,.383),(s*.699,2.344,.283),.023)
    line('Bonnet roll',saloon,[(s*.547,y,sample(profile,y)[1]+.013) for y in [1.339,1.776,2.153]],.019)
box('Front number',enamel,(0,2.336,.338),(.43,.018,.184))
for j in range(3):
    box('Intake',graphite,(0,2.339,.265+j*.062),(.975,.017,.015))
box('Front emblem',steel,(0,2.324,.569),(.099,.019,.067))
# Hide only the reusable wheel in the authoring view. Empty object instances
# are for viewing the complete car in Blender; the web build uses its own poses.
wheel=bpy.data.collections['Wheel']
for s in (-1,1):
    for y in (-1.39,1.39):
        obj=bpy.data.objects.new('coupe_Rolling chassis',None)
        obj.instance_type='COLLECTION'
        obj.instance_collection=wheel
        obj.location=(s*.935,y,.354)
        obj.rotation_euler.z=pi if s<0 else 0
        bpy.data.collections['Coupe'].objects.link(obj)
bpy.context.view_layer.layer_collection.children['Wheel'].exclude=True
for c in bpy.data.collections:
    print(c.name,sum(len(p.vertices)-2 for o in c.objects if o.type=='MESH' for p in o.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)),'vehicles.blend'))
