"""Build Kairo-Tokyo.blend, the stand-alone art review scene.
Run from Blender 4.3 with blender -b -P assets/tokyo_showcase.py
Only the six local Kairo .blend kits are used. No linked libraries or images.
"""
import bpy, random, math, sys
from pathlib import Path
from math import sin,cos,pi,radians
from mathutils import Vector, Matrix, Euler
from collections import defaultdict, Counter

here=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
db=bpy.data
S=bpy.context.scene
S.name='KAIRO  /  Kanda in daylight'
S.unit_settings.system='METRIC'
S.render.engine='CYCLES'
S.cycles.device='CPU'
S.cycles.samples=96
S.cycles.use_denoising=False  # also works on builds without OpenImageDenoise
S.cycles.max_bounces=4
S.cycles.diffuse_bounces=2
S.cycles.glossy_bounces=3
S.cycles.sample_clamp_indirect=8
S.cycles.use_adaptive_sampling=True
S.cycles.adaptive_threshold=.028
S.render.resolution_x=1920
S.render.resolution_y=1200
S.render.resolution_percentage=100
S.render.image_settings.file_format='PNG'
S.render.filepath='//Kairo-Tokyo.png'
S.view_settings.view_transform='AgX'
S.view_settings.look='AgX - Medium High Contrast'
S.view_settings.exposure=-.36
rand=random.Random(385)
def collection(label,parent=None):
    col=db.collections.new(label)
    (parent or S.collection).children.link(col)
    return col
def add(col,label,datum=None):
    obj=db.objects.new(label,datum)
    col.objects.link(obj)
    return obj
road=collection('01  /  Chuo avenue')
chassis=collection('02  /  K-86 coupe')
res=collection('03  /  People and traffic')
build=collection('04  /  Storefronts and towers')
nature=collection('05  /  Street trees and planters')
signs=collection('06  /  Traffic signals and guides')
lighting=collection('07  /  Daylight')
cameras=collection('08  /  Street, architecture and aerial cameras')
# Append objects. Keep the first occurrence editable, then instance shared mesh data.
# Curated source kits contain engineering, modelling or preview offsets in 'origin'.
parts=defaultdict(list)
wanted={'architecture':['lamp','kiosk'],'nature':['tree','sakura','garden'],
        'tokyo':['office','tenement','retail'],'pedestrians':['clerk','local'],
        'commuter':['van','taxi'],'vehicles':['coupe','sedan','wheel']}
for kit,types in wanted.items():
    with db.libraries.load(str(here/(kit+'.blend')),link=False) as (src,dst):
        dst.objects=[n for n in src.objects if n.split('_')[0] in types and 'Rolling chassis' not in n]
    for ob in dst.objects:
        if ob is None:continue
        if ob.type!='MESH':
            db.objects.remove(ob,do_unlink=True)
            continue
        anchor=Vector(ob.get('origin',(0,0,0)))
        parts[ob.name.split('_')[0]].append((ob,ob.location.copy()-anchor))
# Strip Blender's append provenance too. Copies share the same in-file
# data across instances, but even the optional weak source paths are gone.
local_mesh={m:m.copy() for m in list(db.meshes)}
local_mat={m:m.copy() for m in list(db.materials)}
for old,new in local_mesh.items():
    for j,m in enumerate(old.materials):
        if m: new.materials[j]=local_mat[m]
for ob in list(db.objects):
    if ob.type=='MESH':ob.data=local_mesh[ob.data]
for old,new in [*local_mesh.items(),*local_mat.items()]:
    prior=old.name;old.name='Source • '+prior;new.name=prior
counts=Counter()
def place(k,col,x,y,z=0,a=0,size=1,rot=None,pose=0):
    assert k in parts,k
    cnt=counts[k]
    group=add(col,k.capitalize()+'  /  %02d'%(cnt+1))
    group.empty_display_type='PLAIN_AXES';group.empty_display_size=.25
    group.location=x,y,z;group.rotation_euler=rot or (0,0,a)
    group.scale=(size,size,size) if isinstance(size,(int,float)) else size
    for ref,off in parts[k]:
        child=ref.copy() if cnt else ref
        child.parent=group
        child.location=off
        if pose and (('_leg' in child.name) or ('_wing' in child.name)):
            center=Vector(ref.get('pivot',(0,0,0)))
            angle=pose*(1 if 'L_' in child.name else -1)
            r=Matrix.Rotation(angle,3,'Y' if '_wing' in child.name else 'X')
            child.rotation_euler=r.to_euler()
            child.location+=center-r@center
        col.objects.link(child)
    counts[k]+=1
    return group
# Fine-aggregate asphalt with broad graphite patches and fine-scale grit.
def surface(title,rgb,rough=.45,metal=.1,emit=0):
    m=db.materials.new(title)
    m.use_nodes=True;m.diffuse_color=(*rgb,1);m.metallic=metal;m.roughness=rough
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=m.diffuse_color
    p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    if emit:
        p.inputs['Emission Color'].default_value=m.diffuse_color
        p.inputs['Emission Strength'].default_value=emit
    return m
tarmac=surface('Asphalt aggregate',(.091,.097,.104),.84,0)
n=tarmac.node_tree.nodes;l=tarmac.node_tree.links
p=n.get('Principled BSDF');p.location=(650,120);n.get('Material Output').location=(1000,120)
tex=n.new('ShaderNodeTexCoord');tex.location=(-740,180)
def noise(scale,h):
    q=n.new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=scale
    q.inputs['Detail'].default_value=4;q.location=(-480,h)
    l.new(tex.outputs['Object'],q.inputs['Vector'])
    return q.outputs['Fac']
wave=noise(.63,440);grain=noise(61,-23)
rough=n.new('ShaderNodeValToRGB');rough.location=(-131,439)
for item,pos,v in zip(rough.color_ramp.elements,(.36,.643),(.068,.168)):
    item.position=pos;item.color=(v,v,v,1)
l.new(wave,rough.inputs[0]);l.new(rough.outputs[0],p.inputs['Base Color'])
bump=n.new('ShaderNodeBump');bump.location=(260,45)
bump.inputs['Distance'].default_value=.004
bump.inputs['Strength'].default_value=.275
l.new(grain,bump.inputs['Height']);l.new(bump.outputs[0],p.inputs['Normal'])
walk=surface('Sidewalk • blue granite',(.312,.321,.334),.738)
edge=surface('Curb • honed quartz',(.39,.426,.468),.736)
stripe=surface('Reflective thermoplastic',(.797,.838,.862),.63,.035)
ochre=surface('Chrome yellow',(.975,.461,.044),.66,.024)
lamp=surface('Printed jade',(.005,.317,.283),.567,.03)
champagne=surface('Painted ivory',(.994,.926,.762),.485,.05)
ink=surface('Enamel blue-black',(.007,.014,.041),.546,.06)
# Batch roadway solids by material.
geo=defaultdict(lambda:[[],[]])
def box(m,x,y,z,w,d,h):
    v,f=geo[m];o=len(v)
    v.extend((x+i*w/2,y+j*d/2,z+k*h/2) for k in [-1,1] for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)])
    for t in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
        f.append(tuple(i+o for i in t))
def publish():
    for m,(v,f) in geo.items():
        me=db.meshes.new(m.name)
        me.from_pydata(v,[],f);me.update();me.materials.append(m)
        add(road,m.name,me)
box(tarmac,0,57,-.073,137,178,.146)
for side in [-1,1]:
    for y,d in [(6,49),(96,96)]:
        box(walk,side*17,y,.083,18,d,.166)
        box(edge,side*8.051,y,.132,.164,d,.264)
        box(ochre,side*8.64,y,.171,.229,d,.013)
        box(stripe,side*7.556,y,.002,.126,d,.004)
        box(ochre,side*.107,y,.002,.122,d,.004)
    for y in range(-16,140,7):
        if 20<y<57:continue
        box(stripe,side*4,y,.002,.134,3.34,.004)
    for y in (29.73,49.04):
        for k in range(16):
            box(stripe,side*(.344+k*.48),y,.002,.256,2.432,.004)
        box(stripe,side*3.82,y+(-2.096 if y<40 else 2.096),.002,7.45,.407,.004)
    for y in (15,67,91):
        box(stripe,side*2.1,y,.003,.189,2.32,.004)
        for k in range(10):
            box(stripe,side*2.1,y-side*(.968+.115*k),.003,1.132-.101*k,.122,.004)
# All artwork on the retail fascias is editable geometry with the built-in font.
def lettering(parent,label,loc,h,m,angle=0):
    d=db.curves.new('Marquee',type='FONT')
    d.body=label;d.align_x='CENTER';d.align_y='CENTER';d.size=h;d.space_line=.986
    d.extrude=.008;d.resolution_u=5;d.materials.append(m)
    ob=add(signs,'Fascia lettering',d);ob.parent=parent;ob.location=loc
    ob.rotation_euler=(pi*.5,angle,0)
def light(label,kind,place,c,watts,direction=(0,0,-1),width=1):
    d=db.lights.new(label,kind);d.energy=watts;d.color=c
    if kind=='AREA':d.shape='DISK';d.size=width
    if kind=='SUN':d.angle=width
    if kind=='POINT':d.shadow_soft_size=width
    o=add(lighting,label,d);o.location=place
    o.rotation_euler=Vector(direction).to_track_quat('-Z','Y').to_euler()
    return o
# Corner plots. Bevels, shutters, shop merchandise, office blinds and external
# escape stairs are all zoomable details of the authored Tokyo kit.
for side,kits in [(-1,['tenement','retail','office','tenement','retail','office']),
                  (1,['retail','office','tenement','retail','office','tenement'])]:
    a=-side*pi/2
    for k,y in zip(kits,[3.32,21.45,57.2,75.5,93.8,112.05]):
        ob=place(k,build,side*18.01,y,.166,a)
        if k=='retail':
            lettering(ob,'K A N D A   M A R T',(-4.6,-6.004,3.4),.671,lamp)
            lettering(ob,'M A R U   S U S H I',(4.45,-6.004,3.67),.67,champagne)
            lettering(ob,'S\nU\nS\nH\nI',(7.55,-6.004,9.45),1.518,ink)
        if k=='office':
            lettering(ob,'N I H O N B A S H I    B A N K',(0,-6.004,4.12),.468,ink)
        if k=='tenement':
            lettering(ob,'K I S S A T E N    M I D O R I',(-3.4,-6.004,3.48),.52,champagne)
            lettering(ob,'C\nA\nF\nE',(2.9,-6.004,8.55),1.427,champagne)
        if k!='retail' and y<80:place('kiosk',build,side*11.36,y+side*7.14,.166,a)
    for y in (1.5,19.61,52.86,76.16,93.41):place('lamp',build,side*8.374,y,.166,a)
    for i,y in enumerate([3.42,15.78,24.14,57.83,67.57,81.68,98.61,113.66]):
        place('sakura' if i in (2,5) else 'tree',nature,side*8.912,y,.166,rand.uniform(-2,2),rand.uniform(.61,.821))
        for j in [-1,1]:place('garden',nature,side*8.899,y+1.151*j,.166,a,.49)
    for j,y in enumerate([6.39,8.37,13.272,21.67,27.78,29.61,51.46,56.22,61.51,66.13]):
        k='clerk' if (j*3+side)%5<2 else 'local'
        place(k,res,side*(9.22+rand.random()*1.166),y+.841*side,.166,
              a=(0 if j%3 else pi)+rand.uniform(-.237,.274),pose=rand.uniform(-.257,.238))
    for y in list(range(-5,28,3))+list(range(51,120,3)):
        box(ink,side*8.168,y,.591,.081,.081,.852)
        box(stripe,side*8.168,y,.958,.084,.084,.089)
    for y,d in [(10,30),(84,66)]:
        for h in [.476,.945]:box(ink,side*8.168,y,h,.058,d,.066)
# Transverse roads, one northbound delivery van and a taxi coming the other way.
hero=place('coupe',chassis,-2.21,.0)
lettering(hero,'K A I R O   330',(0,-2.285,.528),.045,ink)
lettering(hero,'86-07',(0,-2.286,.432),.151,ink)
for s in [-1,1]:
    for y in [-1.39,1.39]:
        place('wheel',chassis,-2.21+s*.935,y,.354,pi if s<0 else 0)
for kind,x,y in [('taxi',2.17,12.36),('van',-6.023,18.486),('sedan',6.072,25.62),
                 ('taxi',-2.261,48.22),('van',6.41,68.646),('sedan',-5.98,74.7)]:
    place(kind,res,x,y,0,pi if x>0 else 0)
for side in [-1,1]:
    for y in [37.41,41.6]:
        box(ochre,side*30,y,.002,40,.126,.004)
# Signal masts and an overhead wayfinding gantry.
highway=surface('Direction blue',(.009,.084,.295),.582,.079)
steel=surface('Galvanized steel',(.398,.439,.481),.476,.48)
green=surface('Signal green',(.018,.897,.441),.21,.087,.96)
red=surface('Signal red',(.47,.012,.023),.27,.07)
for side in [-1,1]:
    y=29.13 if side==-1 else 50.08
    box(steel,side*8.611,y,3.301,.218,.218,6.602)
    box(steel,side*6.25,y,6.326,4.89,.12,.142)
    box(ink,side*4.32,y,5.947,1.693,.289,.631)
    for k in (-1,0,1):
        mesh=db.meshes.new('Signal lens')
        pts=[(side*4.32+k*.537+.181*cos(i*pi/10),y-.161,5.947+.181*sin(i*pi/10)) for i in range(20)]
        mesh.from_pydata(pts,[],[list(range(20))])
        mesh.materials.append(green if k==-1 else red if k==1 else ink)
        add(signs,'Traffic signal',mesh)
    box(steel,side*8.321,63.463,4.41,.23,.23,8.82)
for h in [6.734,8.602]:box(steel,0,63.463,h,16.781,.198,.141)
for j in range(18):box(steel,j*.956-8.125,63.463,7.668,.074,.074,1.849)
for x,text in [(-4.43,'<   KANDA'),(0,'TOKYO'),(4.43,'ASAKUSA   >')]:
    box(stripe,x,63.213,7.688,4.286,.212,2.744)
    box(highway,x,63.098,7.688,4.177,.064,2.638)
    lettering(None,text,(x,63.038,7.687),.473,stripe)
publish()
# Clear daylight sky with a low-contrast atmospheric perspective.
S.world=db.worlds.new('Afternoon sky')
S.world.use_nodes=True
n=S.world.node_tree.nodes;l=S.world.node_tree.links
bg=n.get('Background');bg.inputs['Strength'].default_value=.331
sk=n.new('ShaderNodeTexSky');sk.sky_type='NISHITA'
sk.sun_disc=False;sk.sun_elevation=radians(55);sk.sun_rotation=radians(118)
sk.air_density=1.16;sk.dust_density=.58;sk.ozone_density=1.274
sk.location=(-336,0)
l.new(sk.outputs['Color'],bg.inputs[0])
light('Afternoon sun','SUN',(-18,-6,57),(1,.927,.817),5.65,(.384,.752,-1.49),.034)
def cam(name,pos,point,lens):
    d=db.cameras.new(name)
    d.lens=lens;d.clip_end=500
    ob=add(cameras,name,d);ob.location=pos;ob.rotation_euler=(Vector(point)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    return ob
S.camera=cam('01  /  Chuo avenue',(-1.01,-6.61,1.539),(-1.831,10,2.557),22)
cam('02  /  Commercial frontage',(-6.572,4.66,4.36),(12.8,2.41,5.421),22)
cam('03  /  The crossing',(-7.14,34.61,2.12),(8.33,22.41,6.241),23)
cam('04  /  The K-86',(-6.71,-5.4,1.17),(-2.41,0,.772),43)
cam('05  /  Kanda skyline',(14,-63,57),(0,41,8),31)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        v=area.spaces.active
        v.region_3d.view_perspective='CAMERA'
        v.region_3d.view_camera_zoom=8
        v.overlay.show_overlays=False
        v.shading.type='SOLID';v.shading.color_type='MATERIAL'
        v.shading.show_cavity=True;v.shading.cavity_type='BOTH'
bpy.context.preferences.filepaths.save_version=0
bpy.context.view_layer.update()
assert set(counts)==set(parts)
db.orphans_purge(do_recursive=True)
print('Asset count',counts)
assert not any(d.library for d in db.user_map())
# Unused records left by libraries.load are not dependencies. Remove them too.
db.batch_remove(ids=list(db.libraries))
assert not len(db.libraries)
assert not bpy.utils.blend_paths(absolute=True)
bpy.ops.wm.save_as_mainfile(filepath=str(here.parent/'Kairo-Tokyo.blend'),compress=True)
