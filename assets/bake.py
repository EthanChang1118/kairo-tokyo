"""Render view atlases straight from the Blender mesh buffers for the compatibility mode."""
from PIL import Image,ImageFilter,ImageDraw,ImageFont
import ctypes as C, numpy as np,sys,os,json,base64,io
os.chdir(os.path.dirname(os.path.abspath(__file__)))
out='cache/'
lib=C.CDLL('cache/raster.so')
def ptr(arr):return C.c_void_p(arr.ctypes.data)
def load(name,m):
 b=open(out+name+'.bin','rb').read()
 n=m['v']
 def read(dtype,k,offset):return np.frombuffer(b,dtype,count=n*k,offset=offset*n).reshape(k,-1).T
 xyz=read('<u2',3,0)/65535*m['span']+m['min']
 norm=read('i1',3,6)/127
 mat=read('u1',5,9)/255
 return np.column_stack((xyz,norm,mat)).astype('f'),np.frombuffer(b,'<u4' if n>65535 else '<u2',offset=14*n).astype('i')
def rot(theta,phi=0):
 a,b=np.sin(theta),np.cos(theta);c,d=np.sin(phi),np.cos(phi)
 return np.array([[b,0,a],[a*c,d,-b*c],[-a*d,c,b*d]],dtype='f').T
def combine(items):
 verts=[];ids=[];base=0
 for p,i in items:
  verts.append(p);ids.append(i+base);base+=len(p)
 return np.concatenate(verts),np.concatenate(ids)
def render(p,idx,angle,tilt,width,area=None,perspective=0,ss=2):
 m=rot(angle,tilt);p=p.copy()
 p[:,:3]=p[:,:3]@m;p[:,3:6]=p[:,3:6]@m
 if perspective:p[:,:2]*=perspective/(perspective-p[:,2:3])
 if area is None:
  xl,yl=p[:,:2].min(0);xr,yr=p[:,:2].max(0)
  margin=(xr-xl)*.016;xl-=margin;xr+=margin;yl-=margin;yr+=margin
 else:xl,yl,xr,yr=area
 w=int(width*ss);h=int(round(w*(yr-yl)/(xr-xl)/ss)*ss)
 p[:,0]=(p[:,0]-xl)*w/(xr-xl);p[:,1]=(yr-p[:,1])*h/(yr-yl)
 g=np.zeros((h,w,10),dtype='f')
 lib.render(ptr(p),len(p),ptr(idx),len(idx),w,h,ptr(g))
 nx,ny,nz,r,green,b,emit,metal,alpha,z=(g[:,:,i] for i in range(10))
 ao=np.ones((h,w),dtype='f')
 for dy,dx in ((-1,0),(0,-1),(1,0),(0,1),(1,1),(-1,-1)):
  for v in (3,11):
   diff=(np.roll(z,(dy*v,dx*v),axis=(0,1))-z)*w/(xr-xl)
   ao-=.052*((diff>v*.5)&(diff<v*14))
 diffuse=np.clip(-.46*nx+.74*ny+.35*nz,0,1)
 rim=np.clip(.65*nx+.45*ny-.55*nz,0,1)**2
 spec=np.clip(-.32*nx+.435*ny+.841*nz,0,1)**25
 fresnel=(1-np.clip(abs(nz),0,1))**3
 reflection=(np.maximum(0,ny)*.67+fresnel*.32+.12)*metal
 image=np.empty((h,w,4),dtype='uint8')
 for i,k in enumerate([r,green,b]):
  key=[1,.91,.82][i]*diffuse*.75
  ambient=[.5,.62,.78][i]+ny*.17
  srgb=(ambient+key+.12)*k*ao+[.91,.33,.25][i]*spec*.14+spec*(.34+metal)*.6+rim*[.78,.44,.21][i]+reflection*[.26,.35,.51][i]
  srgb=srgb*(1-emit)+emit*k*1.8
  image[:,:,i]=np.clip(srgb*255,0,255).astype('uint8')
 image[:,:,3]=(alpha*255).astype('uint8')
 img=Image.fromarray(image).resize((w//ss,h//ss),Image.Resampling.LANCZOS)
 return img,[round(float(k),4) for k in [xl,yl,xr,yr]]
def save(key,mesh,angle=0,tilt=0,width=256,**kw):
 img,rect=render(*mesh,angle,tilt,width,**kw)
 img.save(out+key+'.webp',quality=91,method=4)
 sizes[key]=rect
for cat in sys.argv[1:]:
 sizes={};desc=json.load(open(out+cat+'.json'));models={k:load(k,m) for k,m in desc.items()}
 print(cat,list(models),flush=True)
 if cat=='nature':
  for k,m in models.items():save(k,m,width={'karst':820,'garden':384,'vine':288}.get(k,672))
 elif cat in ['architecture','district','rail','tokyo']:
  for k,m in models.items():
   save(k,m,width={'office':672,'retail':768,'tenement':672,'arcade':768,'tower':576,'lamp':168,'kiosk':256,'shrine':768,'gardenhub':672,'train':896,'track':512,'pier':256}.get(k,200))
   if k in ('arcade','tower','shrine','gardenhub','office','retail','tenement'):save(k+'Side',m,1.570796,width=320)
 elif cat=='vehicles':
  if 'coupe' in models:
   items=[models['coupe']]
   for x in [-.935,.935]:
    for z in [-1.39,1.39]:
     p,i=models['wheel'];p=p.copy()
     if x<0:p[:,[0,3]]*=-1
     p[:,:3]+=[x,.354,z];items.append((p,i))
   car=combine(items)
   for n in range(8):save('car'+str(n),car,n*.045,.246,1152,area=(-2.25,-1.09,2.25,2.12),perspective=6.94)
  if 'sedan' in models:
   for n in range(13):save('npc'+str(n),models['sedan'],n*np.pi/12,.12,392)
 elif cat=='commuter':
  for k in ['taxi','van']:
   for n in range(13):save(k+str(n),models[k],n*np.pi/12,.12,324)
 elif cat in ['actors','pedestrians']:
  for k in desc:
   if '_' in k:continue
   for n in range(5):
    items=[models[k]]
    for name,(p,i) in models.items():
     if not name.startswith(k+'_'):continue
     p=p.copy();sign=1 if name.endswith('L') else -1
     phi=(n-2)/2*sign
     if 'wing' in name:
      center=[sign*.066,.08,0];a=phi*.72;c=np.cos(a);s=np.sin(a)
      m=np.array([[c,s,0],[-s,c,0],[0,0,1]])
     else:
      m=rot(0,phi*.43);center=[0,{'clerk':.91,'local':.91,'walker':.91,'robot':1.01,'deer':.78}[k],0]
     p[:,:3]=(p[:,:3]-center)@m+center;p[:,3:6]=p[:,3:6]@m
     items.append((p,i))
    save(k+str(n),combine(items),1.16 if k!='robot' else .49,0,162)
 elif cat=='dragon':save('dragon',models['dragon'],0,-.18,1900)
 json.dump(sizes,open(out+cat+'-views.json','w'))
