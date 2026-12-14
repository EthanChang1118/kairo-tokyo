"""Generate KAIRO's botanical and geological kit in Blender 4.3+.
    blender -b -t 2 -P assets/nature.py
All coordinates local, in metres. The top root of the hanging ivy faces -Y.
The gallery layout offsets are retained on each object's origin property.
"""
import bpy
import math
import os
import random
from math import cos, sin, pi, tau
from mathutils import Vector as V

bpy.ops.wm.read_factory_settings(use_empty=True)
rand = random.Random(8093)
R, F, choice = rand.uniform, rand.random, rand.choice
X, Y, Z = V((1,0,0)), V((0,1,0)), V((0,0,1))
def section(offset):
    # Independent positions in the original gallery seed preserve unchanged
    # assets when other specimens gain or lose new detail.
    rand.seed(8093)
    if offset:rand.getrandbits(offset*32)
def radial(t):
    return V((cos(t),sin(t),0))
def jitter(x,y,z):
    return V((R(-x,x),R(-y,y),R(-z,z)))
def srgb(col):
    return [((int(col[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4)]
def palette(name,hexes,glow=False,rough=.69):
    out=[]
    for i,code in enumerate(hexes.split()):
        c=srgb(code)
        mat=bpy.data.materials.new(name+' '+str(i+1))
        mat.diffuse_color=(*c,1)
        mat.roughness=rough
        if glow:
            mat['glow']=1
            mat.use_nodes=True
            shader=mat.node_tree.nodes.get('Principled BSDF')
            shader.inputs['Base Color'].default_value=(*c,1)
            shader.inputs['Emission Color'].default_value=(*c,1)
            shader.inputs['Emission Strength'].default_value=1.75
        out.append(mat)
    return out

class Mesh:
    def __init__(self,name,origin):
        self.name,self.origin=name,origin
        self.vertices,self.faces,self.colours=[],[],[]
        self.mats={}
    def ring(self,points):
        start=len(self.vertices)
        self.vertices.extend(points)
        return list(range(start,len(self.vertices)))
    def poly(self,ids,mat):
        self.faces.append(tuple(ids))
        if mat not in self.mats:self.mats[mat]=len(self.mats)
        self.colours.append(self.mats[mat])
    def strip(self,a,b,mats):
        for i in range(len(a)):
            j=(i+1)%len(a)
            self.poly((a[i],a[j],b[j],b[i]),mats[i])
    def fit(self,dimensions):
        # Retain the dimensions and anchor expected by the district generator.
        lo=[min(p[k] for p in self.vertices) for k in range(3)]
        hi=[max(p[k] for p in self.vertices) for k in range(3)]
        self.vertices=[V([p[k]*dimensions[k]/(hi[k]-lo[k]) for k in range(3)]) for p in self.vertices]
    def commit(self,height=None):
        geo=bpy.data.meshes.new(self.name)
        if height:
            factor=height/max(p.z for p in self.vertices)
            self.vertices=[(p.x,p.y,p.z*factor) for p in self.vertices]
        geo.from_pydata(self.vertices,[],self.faces)
        for m in self.mats:geo.materials.append(m)
        geo.polygons.foreach_set('material_index',self.colours)
        if self.name.startswith(('tree_','sakura_','garden_','vine_')):
            for poly in geo.polygons:poly.use_smooth=True
        geo.update()
        if geo.validate(verbose=True):raise ValueError(self.name+' invalid geometry')
        geo.calc_loop_triangles()
        ob=bpy.data.objects.new(self.name,geo)
        bpy.context.collection.objects.link(ob)
        ob.location=self.origin
        ob['origin']=list(self.origin)
        print(self.name,len(geo.vertices),'vertices',len(geo.loop_triangles),'triangles',*[round(a,2) for a in ob.dimensions])
        return ob
    def stem(self,points,radii,n,pal):
        # Parallel transport the radial frame along the bending stem.
        for i,p in enumerate(points):
            direction=(points[min(len(points)-1,i+1)]-points[max(0,i-1)]).normalized()
            if i==0:
                a=direction.orthogonal().normalized()
                sides=[choice(pal) for j in range(n)]
                phases=[1+R(-.15,.15) for j in range(n)]
            b=direction.cross(a).normalized()
            a=b.cross(direction)
            ring=self.ring([p+(cos(j*tau/n)*a+sin(j*tau/n)*b)*radii[i]*phases[j] for j in range(n)])
            if i:self.strip(prev,ring,sides)
            prev=ring
        if radii[-1]>.04:self.poly(prev,pal[0])
    def leaf(self,base,axis,width,sag,mat1,mat2=None):
        # Fold along the vein, so both sides reflect with different normals.
        right=axis.cross(Z).normalized()*width
        mid=base+.46*axis
        peak=mid+Z*sag
        a,b,c,d,e=self.ring((base,peak-right,peak+.35*width*Z,peak+right,base+axis))
        self.poly([a,d,c],mat1)
        self.poly([d,e,c],mat1)
        self.poly([a,c,b],mat2 or mat1)
        self.poly([c,e,b],mat2 or mat1)
    def blade(self,base,axis,width,arch,pal):
        # Thin curved blades with an upright midrib and narrowing tip.
        d=axis.cross(Z).normalized()
        a=self.ring([base])[0]
        b=self.ring([base+axis])[0]
        for i,(t,w) in enumerate(((.31,1.),(.72,.68))):
            q=base+t*axis+Z*arch*sin(pi*t)
            c,e,f=self.ring([q-width*w*d,q+Z*.42*width,q+width*w*d])
            if i:
                self.poly([l,u,e,c],pal[0])
                self.poly([u,r,f,e],pal[1])
                self.poly([c,e,b],pal[0])
                self.poly([e,f,b],pal[1])
            else:
                self.poly([a,e,c],pal[0])
                self.poly([a,f,e],pal[1])
            l,u,r=c,e,f
    def rosette(self,p,size,normal,tones,core):
        # Five cupped, overlapping petals around a raised pollen centre.
        n=normal.normalized()
        a=n.orthogonal().normalized()
        b=n.cross(a)
        center=self.ring([p])[0]
        angle=R(0,tau)
        for i in range(5):
            theta=angle+i*tau/5
            d=(a*cos(theta)+b*sin(theta))*size*R(.84,1.05)
            v=n.cross(d)*.48
            u,w,e=self.ring([p+.69*d-v+n*.22*size,p+d+n*R(.18,.44)*size,p+.72*d+v+n*.27*size])
            col=choice(tones)
            self.poly([center,u,w],col)
            self.poly([center,w,e],col)
        self.poly(self.ring([p+size*(.13*n+.22*(cos(t)*a+sin(t)*b)) for t in (0,2.0944,4.1888)]),core)
    def bloom(self,p,size,pal):
        angle=R(0,tau)
        base=self.ring([p])[0]
        for i in range(5):
            d=radial(angle+tau*i/5)
            side=Z.cross(d)*.46
            x,y=self.ring([p+(d-side+Z*.23)*size,p+(d+side+Z*.38)*size])
            self.poly((base,x,y),choice(pal))
    def mass(self,p,width,depth,height,pal,sides=7,tiers=3,rough=.22):
        ang=R(0,tau)
        top,bot=self.ring((p+height*Z,p-height*Z))
        bands=[]
        for i in range(tiers):
            y=pi*((i+1)/(tiers+1))
            band=[]
            for j in range(sides):
                a=ang+tau*(j+(i%2)*.38)/sides
                r=sin(y)*R(1-rough,1+rough)
                band.append(p+V((width*r*cos(a),depth*r*sin(a),height*(cos(y)+R(-.13,.13)))))
            bands.append(self.ring(band))
        for j in range(sides):
            k=(j+1)%sides
            self.poly([top,bands[0][j],bands[0][k]],choice(pal[-2:]))
            self.poly([bot,bands[-1][k],bands[-1][j]],choice(pal[:2]))
            for i in range(tiers-1):
                a,b=bands[i:i+2]
                self.poly((b[j],b[k],a[k]),choice(pal if i==0 else pal[:-1]))
                self.poly((b[j],a[k],a[j]),choice(pal[1:] if i==0 else pal[:-1]))

bark=palette('Rain-dark cedar','231f29 382f32 493837 392d31 62463d 513a37',rough=.52)
twigs=palette('Aged boughs','291f2d 403237 554143')
moss=palette('Lichen','28382d 35563c 5b7134')
green=palette('Zelkova shade','0a372d 11503c 146141 1a6e45 26794a 37844b 489346 5e9f48 79b24e 8fbc50 b3d36a')
pink=palette('Sakura shade','782e48 95395b b24966 c85a76 d96782 e57c97 f791aa f8a2b7 fbb5c4 ffc4ce ffd4d6')
petals=palette('Petal tips','db688b ed7d9b f98fad ffaec0 ffbac9 ffced5 ffe0dd fff0df')
sepals=palette('Bronze buds','652d3c 87474b a4534b c97f60')
pollen=palette('Pollen','fec85a ffd68c fff3af')
def canopy(m,p,r,cherry,k):
    tint=pink if cherry else green
    # A small dark, rounded core is recessed within the outer sprays.
    m.mass(p,r*.64,r*.58,r*.4,tint[:4],6,2,.19)
    phase=R(0,tau)
    for j in range(10):
        # Loose phyllotactic distribution across the crown, including the underside.
        d=radial(phase+j*2.39996)
        z=R(-.5,-.22) if j<3 else R(.3,.54) if j>=8 else R(-.28,.25)
        u=d*R(.58,.81)*(1-abs(z)*.47)+Z*z
        q=p+u*r
        strength=max(0,min(5,int(2+z*4+k*.18+R(-.85,.85))))
        col=tint[strength:strength+4]
        m.mass(q,r*.37,r*.32,r*.275,col,5,1,.28)
        if cherry:
            # Pearl pink clusters face out from stems, with darkening under the canopy.
            for i in range(3):
                a=radial(phase+2.39996*j+2.094*i+R(-.28,.28))
                norm=(a+u*.69+Z*R(-.68,1.07)).normalized()
                base=q+r*(norm*.249+u*.066)
                tone=petals[max(0,strength-1):strength+3]
                m.rosette(base,r*R(.172,.28),norm,tone,choice(pollen))
            m.leaf(q,(d+Z*R(-.72,.55))*.45*r,.073,.06,choice(sepals),choice(sepals))
        else:
            for i in range(9):
                a=radial(phase+j*1.7+i*2.39996)
                stem=q+r*(a*R(.13,.22)+Z*R(-.16,.16))
                axis=r*(a*R(.23,.42)+Z*R(-.35,.23))
                m.leaf(stem,axis,r*R(.066,.128),r*R(.029,.105),choice(tint[strength+1:strength+5]),choice(tint[strength+2:strength+6]))
def shoot(m,p,d,cherry):
    # Arc out of the underside so blossom clusters are visible from street level.
    bend=p+d*.52-Z*.21
    tip=bend+Z*R(-1.15,-.61)+d*.29
    m.stem([p,bend,tip],[.027,.015,.004],3,twigs)
    for i in range(10):
        t=i/10
        q=bend.lerp(tip,t)
        r=radial(i*2.4)
        if cherry and i%2==0:
            m.rosette(q,.135,(r-Z*.72),petals[2:],choice(pollen))
        else:
            m.leaf(q,r*.26-Z*.18,.069,.07,choice(sepals if cherry else green[3:]))
def specimen(cherry):
    m=Mesh('sakura_Yamazakura' if cherry else 'tree_Zelkova',(9,0,0) if cherry else (0,0,0))
    trunk=[V((0,0,-.06)),V((0,0,.24)),V((.09,.02,.62)),V((.16,.15,1.13)),V((.07,.12,1.75)),V((-.14,.04,2.4)),V((-.34,.12,2.93)),V((-.41,.05,3.54)),V((-.28,.06,4.35)),V((-.08,-.1,5.12)),V((.35,.05,6.1))]
    m.stem(trunk,[.54,.38,.3,.26,.246,.254,.23,.19,.143,.112,.06],10,bark)
    for k in range(8):
        d=radial(tau*k/8+R(-.19,.19))
        m.stem([.5*Z+d*.14,.19*Z+d*.36,d*R(.48,.9)+.05*Z,d*R(.92,1.25)-.035*Z],[.13,.15,.095,.009],5,bark)
    # Individually grown branches, opening out further toward the lower crown.
    for k in range(10):
        a=k*2.4+R(-.16,.16)
        d=radial(a)
        b=Z.cross(d)
        start=trunk[4+int(.68*k)]
        radius=R(2.19,2.76)*(1-.75*(k/10)**2)
        up=R(1.4,2.32)+k*.04
        end=start+radius*d+Z*up
        mid=start+d*radius*.4+Z*up*.72+b*R(-.36,.36)
        m.stem([start,start+.25*(mid-start)+Z*.17,mid,.35*mid+.65*end+jitter(.16,.16,.17),end],[.155,.144,.107,.07,.037],6,bark)
        for h in [-1,1]:
            fork=mid if h<0 else end
            twig=fork+d*R(.15,.44)+b*h*R(.43,.88)+Z*R(.32,1.04)
            m.stem([fork,.62*fork+.38*twig+jitter(.12,.12,.08),twig],[.084,.055,.027],5,twigs)
            for i in [-1,1]:
                p=twig+.58*i*d+b*R(-.47,.47)+Z*R(.27,.99)
                m.stem([twig,.5*(twig+p)+jitter(.15,.15,.16),p],[.041,.037,.009],4,twigs)
                r=R(.68,1.05)
                canopy(m,p,r,cherry,k)
                if i>0 and k<8:shoot(m,p,d,cherry)
    m.fit((9.2946,8.4387,7.1414) if cherry else (9.6952,8.1207,9.1509))
    m.commit()
specimen(False)
section(24244)
specimen(True)

ivy=palette('Hedera','0f392d 195c37 2a7346 479337 73ae3b a4cd5b')
jade=palette('Rain fern','063f3f 05634a 0b865a 1c9f64 50bd7a b4d97a')
fluor=palette('Bio-luminescent anther','33fff0 78ffdc b7ffd1',True)
wisteria=palette('Fuji flower','653297 a656cb dc8af7 f2bcff')
def garland():
    m=Mesh('vine_Wisteria',(18,0,5))
    for i in range(13):
        x=3.62*(i/12-.5)+R(-.12,.12)
        length=R(1.35,2.35) if i%3 else R(2.85,3.89)
        y=R(-.27,-.06)
        p=V((x,y,0))
        path=[p]
        n=round(length*2.4)
        for j in range(n):
            t=(j+1)/n
            path.append(V((x+.12*sin(i+t*9)+.086*sin(t*23-i),y-.092*sin(t*8+i),-t*length)))
        m.stem(path,[.025*(1-.80*i/n) for i in range(n+1)],3,ivy[:2])
        m.mass(p-Z*.14,.38,.28,.26,ivy,5,2)
        for j in range(n*2):
            t=j*.5
            root=path[j//2].lerp(path[j//2+1],t%1)
            size=.36*(1-j/(n*3))*R(.87,1.21)
            tip=V(((-1)**j*.76,R(-.64,-.21),R(-1,-.39)))*size
            col=choice(ivy[2:] if j<3 else ivy)
            m.leaf(root,tip,size*.48,size*.13,col,choice(ivy[1:]))
        if i%3==0:
            p=path[len(path)//2]-.21*Y
            for k in range(9):
                r=.13-.011*k
                m.bloom(p-Z*.087*k+radial(k*2.4)*r*.38,r, wisteria[k//4:])
    for j in range(92):
        x=R(-1.97,1.97)
        p=V((x,R(-.47,-.25),R(-.28,-.04)))
        m.leaf(p,V((R(-.19,.19),-.17,R(-.26,.14))),.086,.035,choice(ivy[1:]),choice(ivy[2:]))
    m.fit((4.5569,.7709,3.3153))
    m.commit()
section(48759)
garland()

def border():
    m=Mesh('garden_Paradise',(18,0,0))
    # Rosettes of boat-shaped leaves.
    for center,scale in [(V((.03,.06,.14)),1),(V((-.87,.09,.07)),.81),(V((.96,-.04,.09)),.73)]:
        for j in range(18):
            k=j/18
            d=radial(j*2.4+center.x)
            v=scale*(d*(1-k)*R(.55,.94)+Z*R(.88,1.38)*k)
            m.blade(center,v,scale*R(.10,.16),scale*.17,[choice(jade[1:]),choice(jade)])
        for j in range(4):
            v=radial(j*2.4)
            p=center+v*R(.22,.36)+Z*R(.67,1.52)*scale
            m.stem([center,center.lerp(p,.48)+v*.08,p],[.022,.014,.008],3,ivy)
            m.rosette(p,.125,v+Z*.81,fluor,choice(pollen))
            for k in range(4):
                m.leaf(p,radial(k*2.4)*.14+Z*R(.11,.21),.046,.02,choice(wisteria),choice(petals))
    for j in range(10):
        p=V((R(-1.13,1.13),R(-.47,.5),.065))
        d=radial(j*2.4)
        b=Z.cross(d)
        tip=R(.46,.85)
        arc=[p+tip*(d*t+(1.65*t-1.21*t*t)*Z) for t in (0,.25,.5,.75,1)]
        m.stem(arc,[.015,.013,.01,.009,.008],3,jade)
        for k in range(1,10):
            u=k*.4
            q=arc[int(u)].lerp(arc[int(u)+1],u%1)
            for sign in [-1,1]:
                axis=(d*(.14+.008*k)+(.3-.025*k)*sign*b-Z*.057)
                l=.063*(1-k*.045)
                m.leaf(q,axis,l,l*.9,choice(ivy[2:]),choice(ivy[3:]))
    for j in range(64):
        p=V((R(-1.4,1.4),R(-.61,.51),-.018))
        a,b,c=m.ring([p,p+.045*X,p+jitter(.14,.13,.075)+Z*R(.21,.56)])
        m.poly([a,b,c],choice(jade))
    m.fit((3.0444,1.4741,1.7208))
    m.commit()
section(51782)
border()
stone=palette('Rhyolite','16242d 1d3037 2c3c44 37454c 45505c 53646d 5c6e79',rough=.78)
jade_rocks=palette('Moss and stone','1d3631 263d3d 3e5a47 496549 5c7454 72964b')
forest=palette('Dwarf pine','0a292c 0b3936 13503b 246445 427a45 659b43')

def tor():
    m=Mesh('karst_Iwatake',(-90,95,0))
    def scrub(p,scale):
        # Wind-cut silhouette, dense crown at the top of individual outcrops.
        m.mass(p,scale,scale*.9,scale*.74,forest,6,2,.42)
        m.mass(p+Z*scale*.47,scale*.79,scale*.76,scale*.54,forest,5,1,.32)
    def column(p,h,width,sides):
        tilt=radial(R(0,tau))*R(.12,.4)*width
        levels=[(-.055,1.2),(.18,1),(.36,.91),(.38,.80),(.49,.78),(.64,.93),(.66,.76),(.73,.74),(.84,.81),(.90,.72),(.966,.56),(1,.39)]
        rim=[R(.7,1.06)+((i+1)%2)*.16 for i in range(sides)]
        shades=[rand.randint(0,4) if rim[i]<1 else rand.randint(2,6) for i in range(sides)]
        start_angle=R(0,tau)
        for level,(t,scale) in enumerate(levels):
            band=[]
            for j in range(sides):
                angle=start_angle+tau*j/sides+R(-.042,.042)
                r=scale*width*rim[j]*R(.93,1.06)
                z=h*(t+R(-.011,.011))
                band.append(p+r*radial(angle)+Z*z+tilt*t+X*.05*width*sin(t*13))
            ring=m.ring(band)
            if level:
                for j in range(sides):
                    k=(j+1)%sides
                    idx=shades[j]
                    shelf=level in [3,6,10,11]
                    col=choice(jade_rocks) if shelf else stone[max(0,min(idx+rand.randint(-1,1),6))]
                    m.poly((prev[j],prev[k],ring[k]),col)
                    m.poly((ring[k],ring[j],prev[j]),choice(jade_rocks) if shelf else stone[idx])
                    if shelf and F()<.11:
                        scrub(band[j],R(.09,.26)*width)
                    if shelf and F()<.18:
                        # Curtains of ferns descending over the drip line.
                        a,b=m.vertices[prev[j]],m.vertices[prev[k]]
                        s=(a-p-Z*a.z).normalized()*1.35
                        c,d=a.lerp(b,.15)+s,a.lerp(b,.82)+s
                        e=c.lerp(d,R(.2,.8))+s-R(.05,.19)*h*Z
                        m.poly(m.ring([c,d,e]),choice(jade_rocks[:3]))
            prev=ring
        summit=p+tilt+Z*h*1.022
        center=m.ring([summit])[0]
        for j in range(sides):
            m.poly((ring[j],ring[(j+1)%sides],center),choice(jade_rocks[2:]))
        for j in range(5):
            scrub(summit+radial(j*2.4)*R(.12,.42)*width,R(.135,.29)*width)
    column(V((0,0,0)),133,31,20)
    for i in range(6):
        d=radial(i*tau/6)
        column(d*R(19,28),[74,94,125,88,102,59][i],R(14,21),13)
    for i in range(7):
        d=radial((i+.36)*tau/7)
        column(d*R(34,44),R(15,48),R(10,14),9)
    for j in range(24):
        p=radial(tau*j/24)*R(35,49)
        w=R(3.5,8)
        m.mass(p,w,w*R(.67,1.26),w*R(.9,1.78),stone,5,2,.34)
        if j%2:scrub(p+Z*w,w*.68)
    m.commit(140)
section(54157)
tor()

# One object per asset, origins on the ground (vine anchored to its upper ledge).
bpy.context.scene.unit_settings.system='METRIC'
bpy.context.preferences.filepaths.save_version=0
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.shading.color_type='MATERIAL'
            space.shading.show_cavity=True
            space.overlay.show_floor=False
            space.region_3d.view_distance=23
            space.region_3d.view_location=(7,0,4.4)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.realpath(__file__)),'nature.blend'),compress=True)
