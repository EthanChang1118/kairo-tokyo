"""Build Kairo-City.blend, the stand-alone art review scene.
Run from Blender 4.3 with blender -b -P assets/showcase.py
Only the seven local Kairo .blend kits are used. No linked libraries or images.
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
S.name='KAIRO  /  The rain avenue'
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
S.render.filepath='//Kairo-Avenue.png'
S.view_settings.view_transform='AgX'
S.view_settings.look='AgX - Medium High Contrast'
S.view_settings.exposure=.35
rand=random.Random(385)
def collection(label,parent=None):
    col=db.collections.new(label)
    (parent or S.collection).children.link(col)
    return col
def add(col,label,datum=None):
    obj=db.objects.new(label,datum)
    col.objects.link(obj)
    return obj
road=collection('01  /  Rain avenue')
chassis=collection('02  /  K-86 coupe')
res=collection('03  /  People, wildlife and service vehicles')
build=collection('04  /  Storefronts and towers')
nature=collection('05  /  Rock garden and hanging gardens')
line=collection('06  /  Skyrail')
sky=collection('07  /  Ame-no-Hagane')
lighting=collection('08  /  Studio, sky and street lights')
cameras=collection('09  /  Street, architecture and aerial cameras')
# Append objects. Keep the first occurrence editable, then instance shared mesh data.
# Curated source kits contain engineering, modelling or preview offsets in 'origin'.
parts=defaultdict(list)
for kit in ['architecture','district','nature','actors','vehicles','rail','dragon']:
    with db.libraries.load(str(here/(kit+'.blend')),link=False) as (src,dst):
        dst.objects=[n for n in src.objects if '_' in n and 'Rolling chassis' not in n]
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
# Road and paint use the same rough, wet exposed aggregate. The two noise scales
# describe residual surface ripples and slower changes in puddle thickness.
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
tarmac=surface('Wet basalt asphalt',(.036,.043,.062),.2,.15)
n=tarmac.node_tree.nodes;l=tarmac.node_tree.links
p=n.get('Principled BSDF');p.location=(650,120);n.get('Material Output').location=(1000,120)
p.inputs['Coat Weight'].default_value=.54
p.inputs['Coat Roughness'].default_value=.093
tex=n.new('ShaderNodeTexCoord');tex.location=(-740,180)
def noise(scale,h):
    q=n.new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=scale
    q.inputs['Detail'].default_value=4;q.location=(-480,h)
    l.new(tex.outputs['Object'],q.inputs['Vector'])
    return q.outputs['Fac']
wave=noise(.63,440);grain=noise(61,-23)
rough=n.new('ShaderNodeValToRGB');rough.location=(-131,439)
for item,pos,v in zip(rough.color_ramp.elements,(.36,.643),(.048,.37)):
    item.position=pos;item.color=(v,v,v,1)
l.new(wave,rough.inputs[0]);l.new(rough.outputs[0],p.inputs['Roughness'])
bump=n.new('ShaderNodeBump');bump.location=(260,45)
bump.inputs['Distance'].default_value=.004
bump.inputs['Strength'].default_value=.275
l.new(grain,bump.inputs['Height']);l.new(bump.outputs[0],p.inputs['Normal'])
walk=surface('Sidewalk • blue granite',(.131,.158,.225),.463)
edge=surface('Curb • honed quartz',(.37,.419,.498),.32)
stripe=surface('Reflective thermoplastic',(.744,.813,.925),.239,.27)
ochre=surface('Chrome yellow',(.975,.461,.044),.24,.24)
lamp=surface('Wall tube • cyan',(.013,.941,1),.35,.03,2.95)
champagne=surface('Porcelain gold',(.985,.636,.234),.35,.15,2.6)
ink=surface('Enamel blue-black',(.007,.014,.041),.26,.28)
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
            box(stripe,side*2.1,y+.968+.115*k,.003,1.132-.101*k,.122,.004)
publish()
# All artwork on the illuminated panels is editable geometry with the built-in font.
def lettering(parent,label,loc,h,m,angle=0):
    d=db.curves.new('Marquee',type='FONT')
    d.body=label;d.align_x='CENTER';d.align_y='CENTER';d.size=h;d.space_line=.986
    d.extrude=.008;d.resolution_u=5;d.materials.append(m)
    ob=add(build,'Illuminated sign',d);ob.parent=parent;ob.location=loc
    ob.rotation_euler=(pi*.5,angle,0)
def light(label,kind,place,c,watts,direction=(0,0,-1),width=1):
    d=db.lights.new(label,kind);d.energy=watts;d.color=c
    if kind=='AREA':d.shape='DISK';d.size=width
    if kind=='SUN':d.angle=width
    if kind=='POINT':d.shadow_soft_size=width
    o=add(lighting,label,d);o.location=place
    o.rotation_euler=Vector(direction).to_track_quat('-Z','Y').to_euler()
    return o
for side,kits in [(-1,['arcade','gardenhub','tower','shrine','arcade']),(1,['shrine','tower','arcade','gardenhub','tower'])]:
    a=-side*pi/2
    for k,y in zip(kits,[3.32,21.45,57.2,75.5,93.8]):
        ob=place(k,build,side*18.01,y,.17,a)
        if k=='arcade':
            lettering(ob,'K\nA\nI\nR\nO',(-6.55,-6.617,10.2),1.59,champagne)
            lettering(ob,'K  A  S  U  M  I',(1.05,-6.639,3.78),.76,ink)
            for X,H in [(-2.79,5.25),(2.1,11.95),(-2.79,18.65)]:
                place('garden',nature,side*12.32,y-side*X,H+.15,a,1.19)
                place('vine',nature,side*11.49,y-side*X,H+.09,a,.83)
        if k=='tower':
            lettering(ob,'N\nE\nX\nT',(4.9,-6.46,15),2.48,lamp)
            lettering(ob,'S H I N O N O M E',(-3.1,-6.73,4),.711,ink)
            for X,H in [(-3.38,16.96),(-3.38,37.30),(4.96,27.13),(4.96,47.47)]:
                place('garden',nature,side*12.77,y-side*X,H+.17,a,1.41)
        if y<28:place('kiosk',build,side*10.88,y+3.4,.169,a)
    for y in [-2.1,14.8,27.3,50.3,67.4,82.3]:
        place('lamp',build,side*8.382,y,.186,a)
        if y<29:
            light('Mercury-vapour pool','AREA',(side*6.456,y,7.77),(.65,.82,1),241,width=1.2)
    for i,y in enumerate([.81,10.54,23.34,55.64,72.78,85.46]):
        place('sakura' if i%2 else 'tree',nature,side*8.951,y,.169,rand.uniform(-2,2),rand.uniform(.66,.955))
        for t in [-1,1]:place('garden',nature,side*8.905,y+1.264*t,.172,a,.72)
# A lit K-86 seen over the rear quarter, and one car in each direction.
hero=place('coupe',chassis,-2.21,.0)
lettering(hero,'K A I R O   330',(0,-2.285,.528),.045,ink)
lettering(hero,'86-07',(0,-2.286,.432),.151,ink)
for s in [-1,1]:
    for y in [-1.39,1.39]:
        place('wheel',chassis,-2.21+s*.935,y,.354,pi if s<0 else 0)
    light('Brake reflection','POINT',(-2.21+s*.606,-2.48,.647),(1,.004,.016),11,width=.184)
    light('Low beam','AREA',(-2.21+s*.68,2.368,.548),(.58,.863,1),79,(0,1,-.17),.286)
place('sedan',res,2.57,14,0,pi)
place('sedan',res,-5.514,21.46,0)
for side in [-1,1]:
    place('robot' if side==1 else 'walker',res,side*8.938,6.681,.179,-side*.64,pose=.23)
    place('walker',res,side*9.934,16.82,.169,-side*.75,pose=-.261)
    place('deer',res,side*9.57,26.83,.17,-side*1.44,pose=.135)
    for j in [0,1]:
        place('heron',res,side*(2.72+1.96*j),16.33+j*2.51,6.29+j*.28,side*1.163,pose=(j-.5)*.774)
# The elevated train follows the transverse cross street.
for i in range(-2,3):place('track',line,i*25,40,11)
for x in [-37.5,-12.5,12.5,37.5]: place('pier',line,x,40)
place('train',line,-3.086,40,11)
place('dragon',sky,4.15,39.81,21.16,rot=(0,.094,-.06))
for i,x in enumerate([-124,-72,-14,34,95]):
    place('karst',nature,x,174+24*(i%2),0,rand.uniform(-2,2),(.746,.81,[.85,.5,.334,.654,.81][i]))
# Twilight irradiance with a peach-to-midnight world gradient.
S.world=db.worlds.new('Dusk on the bay');S.world.use_nodes=True
n=S.world.node_tree.nodes;l=S.world.node_tree.links
bg=n.get('Background');bg.inputs['Strength'].default_value=.51
tex=n.new('ShaderNodeTexCoord');tex.location=(-960,15)
xyz=n.new('ShaderNodeSeparateXYZ');xyz.location=(-760,15)
l.new(tex.outputs['Normal'],xyz.inputs[0])
mul=n.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=-1.7;mul.location=(-570,15)
l.new(xyz.outputs['Z'],mul.inputs[0])
skycol=n.new('ShaderNodeValToRGB');skycol.location=(-340,15)
r=skycol.color_ramp
r.elements[0].color=(1.38,.52,.387,1)
r.elements[1].color=(.058,.123,.267,1)
r.elements.new(.26).color=(.807,.387,.635,1)
r.elements.new(.62).color=(.176,.254,.56,1)
l.new(mul.outputs[0],skycol.inputs[0]);l.new(skycol.outputs[0],bg.inputs[0])
light('Last light','SUN',(1,11,34),(1,.75,.48),2.315,(.441,-1,-.76),.169)
light('Cool fill','SUN',(0,22,31),(.41,.597,1),1.847,(-.27,.984,-.735),.426)
light('Sodium window','AREA',(-8,2.96,4.3),(1,.35,.143),630,(1,-.53,-.61),4.26)
light('Turquoise sign','AREA',(7.8,3.11,4.83),(.1,.658,1),917,(-1,-.638,-.592),5.83)
light('Rear rim','AREA',(-3.756,-4.372,4.483),(.536,.739,1),281,(.249,.82,-1),2.82)
light('Dragon fill','AREA',(6.31,28.86,19.38),(.093,.789,1),2870,(-.348,1,.364),8.33)
def cam(name,pos,point,lens):
    d=db.cameras.new(name)
    d.lens=lens;d.clip_end=500
    ob=add(cameras,name,d);ob.location=pos;ob.rotation_euler=(Vector(point)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    return ob
S.camera=cam('01  /  Avenue',(-1.211,-6.91,1.556),(-1.823,10,2.427),20.5)
cam('02  /  The red lanterns',(-5,-3.21,3.26),(12,3.61,8.33),23)
cam('03  /  Train and dragon',(9.25,7.97,13.7),(-4.53,40,18.08),29)
cam('04  /  The K-86',(-6.71,-5.4,1.17),(-2.41,0,.772),43)
cam('05  /  Site plan',(11.6,-54,68),(0,37,5),29)
# Distance haze and a slight bloom around signs.
S.view_layers[0].use_pass_mist=True
mist=S.world.mist_settings;mist.start=11;mist.depth=147;mist.falloff='LINEAR'
S.use_nodes=True
n=S.node_tree.nodes;l=S.node_tree.links
n.clear()
rl=n.new('CompositorNodeRLayers');rl.location=(-720,110)
mix=n.new('CompositorNodeMixRGB');mix.location=(-330,82)
fac=n.new('CompositorNodeMath');fac.operation='MULTIPLY';fac.inputs[1].default_value=.487;fac.location=(-526,-79)
l.new(rl.outputs['Mist'],fac.inputs[0]);l.new(fac.outputs[0],mix.inputs[0])
l.new(rl.outputs['Image'],mix.inputs[1]);mix.inputs[2].default_value=(.46,.277,.469,1)
glow=n.new('CompositorNodeGlare');glow.glare_type='FOG_GLOW';glow.quality='HIGH';glow.threshold=1.64;glow.size=7;glow.mix=-.232
glow.location=(-71,93);l.new(mix.outputs[0],glow.inputs[0])
comp=n.new('CompositorNodeComposite');comp.location=(157,95);l.new(glow.outputs[0],comp.inputs[0])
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
bpy.ops.wm.save_as_mainfile(filepath=str(here.parent/'Kairo-City.blend'),compress=True)
