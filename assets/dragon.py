"""Ame-no-Hagane, the cloud shepherd. Generate using Blender 4.3+ in background mode.
blender -b -t 3 -P assets/dragon.py -- render
Distances are in metres, origin at the brow, +X towards the nose.
"""
import bpy, bmesh, math, os, sys
from math import sin,cos,pi
from mathutils import Vector as V, Matrix
folder=os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
materials=[]
def paint(name,c,metal=0.75,rough=.29,glow=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    m.diffuse_color=(*c,1)
    m.metallic=metal;m.roughness=rough
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Metallic'].default_value=metal
    bs.inputs['Roughness'].default_value=rough
    if glow:
        bs.inputs['Emission Color'].default_value=m.diffuse_color
        bs.inputs['Emission Strength'].default_value=glow
        m['glow']=1
    materials.append(m)
    return len(materials)-1
carbon=paint('Oxidised joints',(.012,.018,.027),.26,.55)
steel=paint('Gunmetal',(.072,.123,.157),.84,.27)
silver=paint('Nickel',(.32,.48,.56))
teal=paint('Abalone',(.024,.23,.285),.65,.255)
jade=paint('Celadon',(.037,.445,.456),.72,.24)
indigo=paint('Midnight blue',(.014,.056,.107),.43,.29)
gold=paint('Gold leaf',(1,.508,.094),.69,.245)
brass=paint('Burnished bronze',(.548,.174,.027),.72,.38)
green=paint('Jade luminous',(.006,1.,.88),.04,.2,3.1)
blue=paint('Aurora',(.05,.33,1.),.04,.21,1.8)
ember=paint('Amber',(1,.22,.026),.13,.31,3.4)
white=paint('Beryllium',(.72,1.,1.),.05,.3,6.1)
cermet=paint('Porcelain',(.95,.785,.48),.31,.29)
red=paint('Mouth interior',(.104,.009,.018),.21,.51)
verts=[];faces=[];ids=[];smooth=[];total=0
def start():
    return len(verts)
def face(points,m,s=False):
    faces.append(points);ids.append(m);smooth.append(s)
def commit(label):
    global total
    mesh=bpy.data.meshes.new(label)
    mesh.from_pydata(verts,[],faces)
    for m in materials:mesh.materials.append(m)
    for f,i,s in zip(mesh.polygons,ids,smooth):
        f.material_index=i;f.use_smooth=s
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(mesh);bm.free();mesh.update()
    obj=bpy.data.objects.new('dragon_'+label,mesh);scene.collection.objects.link(obj)
    total+=sum(len(p.vertices)-2 for p in mesh.polygons)
    verts.clear();faces.clear();ids.clear();smooth.clear()
    return obj
def shell(rings,m,smooth=False,cap=True):
    a=start();n=len(rings[0])
    for i,r in enumerate(rings):
        verts.extend(r)
        if i:
            b=a+i*n
            for k in range(n):
                j=(k+1)%n
                face((b-n+k,b-n+j,b+j,b+k),m if type(m)==int else m[i-1],smooth)
    if cap:
        face(tuple(reversed(range(a,a+n))),m if type(m)==int else m[0])
        face(tuple(range(b,b+n)),m if type(m)==int else m[-1])
def tube(points,r,m,n=8,s=False):
    p=list(map(V,points));rings=[]
    up=None
    for i,q in enumerate(p):
        t=(p[min(i+1,len(p)-1)]-p[max(0,i-1)]).normalized()
        if up is None:up=t.orthogonal().normalized()
        u=t.cross(up).normalized()
        up=u.cross(t).normalized()
        R=r if isinstance(r,(float,int)) else r[i]
        rings.append([q+R*(cos(k*2*pi/n)*up+sin(k*2*pi/n)*u) for k in range(n)])
    shell(rings,m,s)
def blade(p,m,depth=.2,out=(0,-1,0),contrast=None):
    # Recessed edge and raised angular ridge folded through the centre.
    a=start();p=list(map(V,p));n=len(p)
    mid=sum(p,V())/n;v=V(out).normalized()*depth
    verts.extend(p+[mid+v,mid-v*.55])
    for k in range(n):
        j=(k+1)%n
        face((a+k,a+j,a+n),m if k%2 or contrast is None else contrast)
        face((a+j,a+k,a+n+1),m)
def ball(x,y,z,rx,ry,rz,m,n=10):
    rings=[]
    for a in (-1.47,-.78,0,.78,1.47):
        rings.append([(x+rx*cos(a)*cos(2*pi*k/n),y+ry*cos(a)*sin(2*pi*k/n),z+rz*sin(a)) for k in range(n)])
    shell(rings,m,True)
def lathe(stations,m,n=12):
    # Stations are X, half-width, lower/upper Z. Variable-loft alloy stamping.
    rings=[]
    for x,r,b,t in stations:
        rings.append([(x,r*cos(2*pi*k/n),.5*(t+b+(t-b)*sin(2*pi*k/n))) for k in range(n)])
    shell(rings,m)
def side(points,h):
    return [(x,h*y,z) for x,y,z in points]
def core(s):
    return V((-s,1.36*sin(s*.173),2.3*(cos(s*.19)-1)+1.2*sin(s*.33)))
def basis(s):
    f=(core(s+.01)-core(s-.01)).normalized(); right=f.cross(V((0,0,1))).normalized()
    up=right.cross(f).normalized()
    return right,up
def skin(s,r,a):
    y,z=basis(s)
    return core(s)+r*(y*sin(a)+z*cos(a))
def big(s):return max(.18,1.88-.023*max(0,s-24)-.043*max(0,s-39))
# Individual interlocking vertebrae, smaller scale plates on the belly.
for i in range(34):
    s=2.05+i*1.65
    R=big(s)
    rings=[]
    for ds,rr in [(-1,.71),(-.65,.78),(-.53,.89),(.28,.89),(.61,.77),(1,.7)]:
        rings.append([skin(s+ds,R*rr,j*pi/7) for j in range(14)])
    shell(rings,[carbon,brass,steel,indigo,carbon])
    shell([[skin(s+ds,R*rr,j*pi/7) for j in range(14)] for ds,rr in [(-.87,.82),(-.75,.845),(-.64,.82)]],[green if i%3==0 else gold,brass])
    for j in range(8):
        a=j*pi/4
        def Q(ds,da,rr):return skin(s+ds,R*rr,a+da)
        normal=Q(0,0,1)-core(s)
        pts=[Q(-.91,0,.93),Q(-.56,-.417,.923),Q(.44,-.43,.99),Q(1.33,0,1.017),Q(.44,.43,.99),Q(-.56,.417,.923)]
        shade=(teal,teal,indigo,steel,steel,steel,indigo,teal)[j]
        blade(pts,shade,R*.155,normal,jade if j in (0,1,7) else None)
        if j in (1,2,6,7):
            blade([Q(-.48,.052,1.065),Q(.18,.109,1.095),Q(1.16,0,1.053),Q(.11,-.064,1.1)],green if j in (2,6) else gold,.022,normal)
        if j in (3,4,5):
            # Each belly scute carries a separate ridged ceramic tile.
            blade([Q(-.53,0,1.06),Q(-.34,-.273,1.035),Q(.19,-.28,1.046),Q(.95,0,1.092),Q(.19,.28,1.046),Q(-.34,.273,1.035)],teal if j!=4 else brass,R*.108,normal,silver if j==4 else steel)
            detail=gold if (i%4==1 or j==4) else jade
            tube([Q(.14,-.27,1.069),Q(.82,0,1.14),Q(.14,.27,1.069)],[.031*R,.058*R,.031*R],detail,4)
        if j in (2,6):
            # Chevron accents and exposed side gills.
            b=1 if j==2 else -1
            for u in range(3):
                t=.05+u*.235
                blade([Q(t,b*.283,1.054),Q(t+.12,b*.17,1.097),Q(t+.24,b*.16,1.099),Q(t+.12,b*.287,1.045)],indigo,.042*R,normal,brass if u==0 else gold)
            tube([Q(-.78,0,1.027),Q(-.5,b*.29,1.03),Q(.22,b*.397,1.027)],[.064*R,.038*R,.017*R],gold if i%3==0 else silver,5)
        if j in (1,7):
            b=1 if j==1 else -1
            tube([Q(-.25,b*.187,1.058),Q(.31,b*.24,1.045),Q(1.,b*.058,1.049)],[.042*R,.036*R,.012*R],jade,5)
    y,up=basis(s)
    k=.75 if i%2 else 1
    def A(ds,lateral,height):
        return core(s)+V((-ds,0,0))+R*(height*up+lateral*y)
    for h in (-1,1):
        blade([A(-.36,h*.75,.42),A(.49,h*1.12,.31),A(2.62,h*1.38,.81),A(.5,h*.82,.78)],teal,R*.089,h*y,jade)
        tube([A(.36,h*.94,.68),A(2.62,h*1.38,.81)],[.046*R,.008],gold,4)
    crest=[A(-.48,0,.88),A(.14,0,1.32*k),A(2.61,0,1.93*k),A(1.25,0,1.16*k),A(.62,0,.84)]
    blade(crest,teal,R*.13,y,indigo)
    tube(crest[:3],[.081*R,.074*R,.009],[gold,green],5)
    if i%3==0:
        # Dorsal actuator and its electro-luminescent seam.
        tube([A(-.14,0,1.06),A(.13,0,1.28),A(.65,0,1.38)],[.26*R,.19*R,.07*R],[brass,gold],8)
        for h in (-1,1):
            tube([A(-.33,h*.24,.99),A(.36,h*.35,1.027),A(1,h*.24,.94)],[.043*R,.054*R,.028*R],green,6)
    commit('spine_%02d'%i)
# Forked arrow tail
for h in (-1,1):
    pts=[(-55.3,0,-3.2),(-58.5,.51*h,-2.9),(-62.6,2*h,-1.5),(-60.4,.51*h,-3.5),(-57,0,-4.1)]
    shift=core(56)-V((-56,0,-3.5))
    pts=[V(p)+shift for p in pts]
    blade(pts,teal,.29,(0,h,0),jade)
    tube(pts[:3],[.18,.1,.008],[gold,green],6)
tail=core(56)
def T(x,z):return tail+V((-x,0,z))
tube([T(-.6,0),T(1,0),T(2,.24),T(4,.84),T(8,1.51)],[.33,.57,.48,.25,.005],[brass,gold,teal,green],9)
blade([T(.8,0),T(1.8,.84),T(6.6,3.74),T(4.3,.86),T(1.5,-.23)],jade,.46,(0,1,0),teal)
tube([T(.8,.15),T(1.9,.86),T(6.6,3.74)],[.13,.09,.005],[gold,green],6)
for h in (-1,1):
    a=V((0,h,0))
    blade([T(.9,.21),T(2,-.02)+.43*a,T(5.2,-.83)+2.38*a,T(3.36,.46)+1.19*a,T(1.33,.51)+.36*a],indigo,.28,a,teal)
    tube([T(1.44,.03)+.32*a,T(2.5,.05)+.89*a,T(5.2,-.83)+2.38*a],[.132,.083,.007],[gold,green],7)
    tube([T(1.6,.95)+.3*a,T(2.21,1.34)+.31*a,T(4.92,2.63)+.29*a],[.108,.088,.004],[gold,green],7)
commit('tail')
# Forehead, shut plating over the snout, lower jaw and throat.
lathe([(-2.91,1.31,-1.24,1.58),(-2.16,2.04,-1.7,2.02),(-.56,2.27,-1.53,2.33),(.56,2.04,-1.18,2.1),(1.48,1.46,-.43,1.3),(2.66,1.12,-.07,1.09),(3.91,1.37,.05,1.45),(4.81,.84,.18,1.2)],[steel,teal,indigo,teal,jade,teal,gold])
lathe([(-.91,1.71,-1.53,-.32),(.39,1.48,-1.82,-.79),(2.33,1.18,-2.07,-1.34),(3.64,1.22,-2.35,-1.44),(4.28,.85,-2.01,-1.28)],[carbon,teal,steel,gold])
lathe([(-.25,1.51,-1.3,.12),(.8,1.32,-1.29,.07),(1.52,1.25,-1.42,-.25)],red)
# Tongue of plasma
tube([(.62,0,-.94),(2.13,0,-1.34),(3.69,0,-1.55)],[.69,.49,.089],ember,8)
for h in (-1,1):
    def S(points):return side(points,h)
    def B(points,m,d=.2,co=None):blade(S(points),m,d,(0,h,0),co)
    def C(points,r,m,n=8):tube(S(points),r,m,n)
    # Five separate staves form the sweeping mane behind each cheek.
    for j in range(5):
        z=1.72-j*.71; slope=2.1-j*1.06
        x=-5.1-.81*sin(j*1.26);r=2.6+.4*sin(j*1.26)
        B([(-1.35,1.62,z+.47),(-2.84,2.26,z+.36),(x,r,z+slope),(-3,2.5,z-.68),(-.53,1.94,z-.44)],indigo,.4,teal if j%2 else jade)
        C([(-1.31,2.02,z+.07),(-2.82,2.64,z-.16),(x,r,z+slope)],[.18,.125,.009],[gold,green if j%2 else gold],5)
    # Splayed, branching antler with ceramic ridges.
    C([(-.77,1.07,1.51),(-1.51,1.55,2.71),(-2.95,2.02,3.51),(-4.1,2.59,4.88),(-6.43,3.14,5.72)],[.72,.61,.41,.25,.014],[brass,gold,gold,cermet],9)
    C([(-2.82,2.03,3.37),(-2.35,2.24,4.47),(-2.88,2.44,5.86)],[.31,.22,.012],[gold,cermet],8)
    C([(-3.63,2.43,4.31),(-5.08,2.85,4.41),(-6.32,2.94,4.09)],[.29,.19,.01],[brass,gold],7)
    C([(-1.03,1.24,1.9),(-1.12,1.32,2.13),(-1.26,1.45,2.33)],[.77,.79,.71],[green,steel],10)
    # Recessed ocular lens framed with pointed, raised eyebrow.
    B([(-1.45,1.91,.53),(-.9,2.04,1.49),(.94,1.87,1.19),(1.66,1.52,.54),(1.09,1.69,.05),(.28,2.16,.11)],carbon,.37)
    B([(-.78,2.29,1.15),(.53,2.29,1.01),(1.37,1.98,.52),(.36,2.31,.34)],ember,.19)
    ball(.35,2.456*h,.726,.31,.135,.302,white,9)
    B([(.24,2.61,.8),(.33,2.62,1.023),(.439,2.61,.74),(.39,2.61,.462)],carbon,.028)
    B([(-2.59,1.98,2.53),(-.51,2.2,2.01),(.55,2.06,1.67),(1.68,1.72,.67),(.61,2.29,1.05),(-1.03,2.36,1.33)],gold,.35,cermet)
    B([(-2.39,2.01,.92),(-.33,2.19,.53),(.73,1.91,-.36),(-1.68,2.02,-1.72),(-2.81,2.35,-1.56)],teal,.55,jade)
    C([(-1.41,2.24,-.52),(-1.41,2.73,-.52),(-1.41,2.84,-.52)],[.77,.76,.61],[steel,gold],14)
    C([(-1.41,2.84,-.52),(-1.41,2.89,-.52),(-1.41,2.97,-.52)],[.49,.47,.37],[green,indigo],14)
    C([(-1.41,2.97,-.52),(-1.41,3.01,-.52)],.18,green,8)
    # Nasal flares, gumline, chin, fangs.
    ball(3.97,h*.81,1.02,.84,.68,.62,teal)
    C([(4,.96,1.22),(4.25,1.38,1.37),(4.35,1.47,1.41)],[.42,.43,.33],[gold,carbon],10)
    C([(4.35,1.47,1.41),(4.37,1.53,1.42)],.18,ember,9)
    C([(-.77,1.85,-.95),(.71,1.56,-.44),(1.61,1.34,-.15),(3.77,1.21,.27),(4.61,.7,.43)],[.28,.27,.19,.21,.13],[gold,brass,gold,gold],6)
    C([(-.41,1.61,-1.31),(1.65,1.33,-1.57),(3.75,1.18,-1.91),(4.14,.82,-1.59)],[.29,.18,.24,.26],[steel,gold,brass],6)
    for j in range(7):
        x=1.05+j*.47;z=-.27+j*.077;w=1.24-j*.028
        C([(x,w,z+.13),(x,w+.02,z-.22),(x-.19,w+.059,z-(1.08 if j in (0,6) else .54))],[.201,.157,.015],cermet,6)
        z=-1.12-j*.055
        C([(x+.18,w,z-.17),(x+.13,w,z+.11),(x-.02,w,z+(.76 if j==5 else .37))],[.17,.13,.019],cermet,6)
    for j in range(6):
        a=j*pi/3
        x,z=-1.41+.561*cos(a),-.52+.561*sin(a)
        C([(x,2.81,z),(x,2.911,z)],[.085,.074],cermet,6)
    C([(-2.68,2.46,-1.28),(-1.44,2.54,-1.66),(-.68,2.45,-1.21),(.36,2.28,-.34)],[.036,.067,.062,.031],green,5)
    # Braided whisker, segmented nerve light, and underside beard.
    whisk=[(3.68,1.25,.62),(4.42,2.13,.43),(4.84,3.52,-.18),(4.41,4.25,-1.29),(3.26,4.75,-2.69),(.44,4.84,-3.79),(-2.94,4.56,-3.99),(-5.62,4.02,-3.36),(-7.89,3.62,-3.56),(-9.18,3.36,-4.77)]
    C(whisk,[.22,.17,.12,.112,.098,.092,.082,.066,.059,.018],[gold,gold,gold,gold,gold,gold,green,green,green],7)
    C([(2.61,1.16,.31),(3.52,2.38,.55),(3.11,3.45,.018),(1.63,4.91,-.54),(-1.86,5.26,-.48),(-4.96,5.53,-1.14),(-6.66,5.81,-2.24)],[.15,.104,.077,.073,.057,.036,.01],[brass,gold,gold,gold,gold,green],7)
    for j in range(3):
        x=3.46-j*.83
        B([(x,1.03,-1.77),(x-.1,.98,-2.98),(x-1.72-j*.5,.82,-4.36+j*.39),(x-.7,1.04,-2.59),(x-.86,.89,-1.92)],gold,.18,brass)
    B([(1.27,1.28,.83),(2.75,.83,1.15),(1.42,.57,1.49),(-.86,.53,2.88),(-.1,1.38,1.46)],jade,.16,teal)
blade([(2.21,0,1.11),(.72,0,2.38),(-1.98,0,4.05),(-1.5,0,2.53),(-1.17,0,1.3)],gold,.43,(0,1,0),brass)
tube([(2.08,0,1.11),(.72,0,2.4),(-1.98,0,4.05)],[.13,.16,.01],green,6)
commit('crown')
# Paired servos and grasping talons, each limb in its own rigid island.
for i,s in enumerate((9,36)):
    for h in (-1,1):
        anchor=core(s-h*.34)
        def limb(x,y,z):return anchor+V((x,y*h,z))
        def servo(p,size):
            y=V((0,h,0))
            tube([p-y*.57*size,p+y*.45*size,p+y*.68*size,p+y*.73*size],[size,size,.82*size,.6*size],[steel,teal,gold],12)
            tube([p+y*.73*size,p+y*.8*size,p+y*.86*size],[.59*size,.5*size,.38*size],[green,indigo],12)
        a=limb(0,1.39,-.71)
        b=limb((-1.69 if not i else 1.36)+h*.26,2.83,-2.51+.46*h)
        d=limb((.21 if not i else -1.29)+h*.93,3.41,-4.62+.47*h)
        for p,q,r in [(a,b,.72),(b,d,.53)]:
            tube([p,p.lerp(q,.29),p.lerp(q,.45),p.lerp(q,.78),q],[r*.55,r,r*.95,r*.74,r*.52],[carbon,jade,teal,silver],9)
            bias=V((0,h*r,0))
            tube([p+bias*.8,p.lerp(q,.3)+bias,q+bias*.59],[.177,.16,.094],[gold,brass],6)
            for dx in (-.45,.45):
                u=V((dx,h*.21,0))
                tube([p+u,p.lerp(q,.29)+u*1.2,p.lerp(q,.42)+u*1.2,p.lerp(q,.6)+u*1.2,q+u],[.168,.186,.194,.111,.123],[indigo,green,steel,silver],7)
            blade([p,p.lerp(q,.49),q,q+V((-1.85,0,.73))],indigo,r*.38,(0,h,0),teal)
            tube([p.lerp(q,.62),q+V((-1.85,0,.73))],[.131,.015],green,5)
        servo(a,1.06);servo(b,.8);servo(d,.57)
        ball(d.x,d.y,d.z-.57,.72,.61,.64,steel,9)
        for j in (-1,0,1):
            t=d+V((.24,j*.36,-.71))
            q=t+V((.7-j*j*.21,j*.27,-.21))
            f=q+V((.23,j*.18,-.52))
            tube([t,q,f],[.23,.206,.159],[gold,teal],7)
            tube([f,f+V((-.039,0,-.39)),f+V((-.59,0,-.91))],[.164,.148,.011],[gold,cermet],7)
        t=d+V((-.39,0,-.57))
        tube([t,t+V((-.51,0,-.3)),t+V((-.59,0,-1)),t+V((-.14,0,-1.62))],[.32,.23,.17,.01],[teal,gold,cermet],7)
        commit('claw_%d_%d'%(i,h))
print('Dragon triangles:',total)
# Neutral studio lights for the transparent preview. Complementary edge light
# comes from above and behind, leaving the underbelly in a cool penumbra.
scene.world=bpy.data.worlds.new('Cloud haze')
scene.world.color=(.16,.19,.29)
def light(label,target,energy,color,angle):
    d=bpy.data.lights.new(label,type='SUN')
    d.energy=energy;d.color=color;d.angle=angle
    o=bpy.data.objects.new(label,d);scene.collection.objects.link(o)
    o.rotation_euler=V(target).to_track_quat('-Z','Y').to_euler()
light('Amber key',(-.7,1,-1.2),3.1,(1,.78,.61),.26)
light('Rim',(.06,-1,-.7),5.1,(.32,.88,1),.15)
light('City bounce',(-.45,1,.73),2.,(.5,.72,1),.47)
cam_data=bpy.data.cameras.new('Plate');cam_data.type='ORTHO';cam_data.ortho_scale=71
cam=bpy.data.objects.new('Presentation',cam_data);scene.collection.objects.link(cam)
cam.location=(5,-84,-14)
cam.rotation_euler=(V((-29,0,-1.48))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.camera=cam
scene.render.engine='CYCLES';scene.cycles.device='CPU'
scene.cycles.samples=48;scene.cycles.max_bounces=2;scene.cycles.use_denoising=False
scene.render.resolution_x=1536;scene.render.resolution_y=480
scene.render.resolution_percentage=100
scene.render.film_transparent=True
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
scene.render.filepath=os.path.join(folder,'dragon.png')
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder,'dragon.blend'))
if 'render' in sys.argv:
    bpy.ops.render.render(write_still=True)
