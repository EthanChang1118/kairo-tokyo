"""Bake evaluated Blender mesh geometry. Positions in Web coordinates, local origin per asset."""
import bpy, sys, os, json, struct, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from collections import defaultdict

# A cosine-weighted hemisphere integral on the original triangles. Baking it here
# avoids per-frame AO passes and preserves recesses on the WebGL fallback.
def occlusion(model, points, tri):
 radius={'karst':13., 'dragon':1.6, 'shrine':2, 'arcade':2, 'tower':2.3,
         'office':2,'tenement':2,'retail':2,'gardenhub':2, 'tree':1.7, 'sakura':1.4}.get(model,.39)
 eps=max(.001,radius*.003)
 rays=20 if model in ('coupe','sedan','dragon','karst') else 12
 verts=[Vector(v) for v in points[:,:3]/10000]
 tree=BVHTree.FromPolygons(verts,np.asarray(tri).reshape(-1,3).tolist(),all_triangles=True)
 probes=[]
 for j in range(rays):
  u=(j+.5)/rays; a=2.399963*j
  probes.append((math.sqrt(u)*math.cos(a),math.sqrt(u)*math.sin(a),math.sqrt(1-u)))
 for index,p in enumerate(verts):
  if points[index,9]>170:continue
  n=Vector(points[index,3:6]).normalized()
  if n.length<.7:continue
  t=n.orthogonal().normalized();b=n.cross(t);origin=p+n*eps
  shadow=0.
  for x,y,z in probes:
   d=tree.ray_cast(origin,t*x+b*y+n*z,radius)[3]
   if d is not None:shadow+=1-d/radius
  points[index,6:9]*=max(.52,1.-shadow*.62/rays)
root=os.path.dirname(os.path.abspath(__file__))
os.makedirs(root+'/cache',exist_ok=True)
for source in sys.argv[sys.argv.index('--')+1:]:
 bpy.ops.wm.open_mainfile(filepath=root+'/'+source+'.blend',load_ui=False)
 bpy.context.scene.render.engine='BLENDER_EEVEE_NEXT'
 for col in bpy.data.collections: col.hide_viewport=False
 for o in bpy.context.scene.objects:
  o.hide_viewport=False
  try:o.hide_set(False)
  except RuntimeError:pass
 bpy.context.view_layer.update()
 deps=bpy.context.evaluated_depsgraph_get()
 assets=defaultdict(lambda:[{},[],[]])
 def rgb(x):return max(0,min(255,round(x*255)))
 for ob in bpy.context.scene.objects:
  if ob.type not in ('MESH','CURVE','FONT','SURFACE'):continue
  obj=ob.evaluated_get(deps); mesh=obj.to_mesh()
  name=ob.name.split('_')[0]
  if len(ob.name.split('_'))>=2 and ob.name.split('_')[1] in ('legL','legR','wingL','wingR'):name+='_'+ob.name.split('_')[1]
  if not len(mesh.polygons):obj.to_mesh_clear();continue
  verts,points,tri=assets[name]
  M=obj.matrix_world.copy()
  M.translation-=Vector(ob.get('origin',(0,0,0)))
  mesh.transform(M)
  if M.determinant()<0:mesh.flip_normals()
  mesh.calc_loop_triangles()
  normals=mesh.corner_normals
  xyz=[tuple(round(v*10000) for v in (p.co.x,p.co.z,-p.co.y)) for p in mesh.vertices]
  colors=[]
  for mat in mesh.materials:
   if mat is None:colors.append((120,120,120,0,0));continue
   colors.append(tuple(rgb(max(0,x)**(1/2.2)) for x in mat.diffuse_color[:3])+(rgb(mat.get('glow',0)),rgb(mat.get('metal',mat.metallic))))
  if not colors:colors=[(120,120,120,0,0)]
  for t in mesh.loop_triangles:
   col=colors[t.material_index]
   for loop,idx in zip(t.loops,t.vertices):
    n=normals[loop].vector
    key=xyz[idx]+(round(n.x*127),round(n.z*127),round(-n.y*127))+col
    if key not in verts:verts[key]=len(points);points.append(key)
    tri.append(verts[key])
  obj.to_mesh_clear()
 description={}
 for name,(_,points,tri) in assets.items():
  a=np.array(points,dtype='float64')
  occlusion(name,a,tri)
  lo=a[:,:3].min(0);hi=a[:,:3].max(0);scale=np.maximum(hi-lo,1)
  pos=np.rint((a[:,:3]-lo)*65535/scale).astype('<u2')
  info={'min':(lo/10000).tolist(),'span':(scale/10000).tolist(),'v':len(points),'n':len(tri)}
  stream=pos.T.tobytes()+a[:,3:6].astype('i1').T.tobytes()+a[:,6:].astype('u1').T.tobytes()+np.array(tri,dtype='<u4' if len(points)>65535 else '<u2').tobytes()
  with open(root+'/cache/'+name+'.bin','wb') as f:f.write(stream)
  description[name]=info
  print(name,info)
 json.dump(description,open(root+'/cache/'+source+'.json','w'))
