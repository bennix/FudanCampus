"""Replace front window geometry by linked instances, including 1+3+1 tower."""
import bpy,datetime
from pathlib import Path
from mathutils import Vector
path=Path('E:/BlenderModel/FudanCampus/assets/buildings/20.blend')
assert Path(bpy.data.filepath).resolve()==path.resolve()
o=bpy.context.scene.objects['恒隆物理楼.001'];old=o.data
assert not o.get('linked_front_windows')
bpy.ops.wm.save_as_mainfile(filepath=str(path.with_name('20.before-linked-windows-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.blend')),copy=True)
world=o.matrix_world.copy();adj=[[] for _ in old.vertices];vm={}
for p in old.polygons:
 for k in p.vertices:vm[k]=p.material_index
for e in old.edges:
 a,b=e.vertices;adj[a].append(b);adj[b].append(a)
seen=set();remove=set();placements=[];tower=0
for i in range(len(adj)):
 if i in seen:continue
 ids=[];q=[i];seen.add(i)
 while q:
  k=q.pop();ids.append(k)
  for j in adj[k]:
   if j not in seen:seen.add(j);q.append(j)
 co=[world@old.vertices[k].co for k in ids]
 lo=Vector([min(p[a] for p in co) for a in range(3)]);hi=Vector([max(p[a] for p in co) for a in range(3)])
 c=(lo+hi)/2;s=hi-lo;mat=vm[ids[0]]
 wing=abs(c.x)>5.3 and lo.y>-7.02 and hi.y<-6.78 and s.z<2.2 and mat in [2,5,7]
 central=mat==3 and abs(c.x)<.01 and abs(s.x-6.95)<.02 and abs(c.y+7.25)<.02 and c.z>7
 if wing:
  remove.update(ids)
  if mat==5 and abs(s.z-2.05)<.02:placements.append((c.x,-6.90,c.z,s.x,2.05))
 if central:remove.update(ids);tower+=1
assert len(placements)==174,(len(placements),tower)
assert tower==4
verts=[];faces=[];mids=[];lookup={}
for p in old.vertices:
 if p.index not in remove:lookup[p.index]=len(verts);verts.append(p.co.copy())
for p in old.polygons:
 if all(k not in remove for k in p.vertices):faces.append(tuple(lookup[k] for k in p.vertices));mids.append(p.material_index)
mesh=bpy.data.meshes.new('恒隆20_墙体与入口_独立于联动窗户');mesh.from_pydata(verts,[],faces)
for mat in old.materials:mesh.materials.append(mat)
for p,mat in zip(mesh.polygons,mids):p.material_index=mat
mesh.update();o.data=mesh
# One normalized single-window mesh; instance transforms fit each opening.
v=[];f=[];mi=[]
def box(x0,x1,y0,y1,z0,z1,mat):
 n=len(v);v.extend([(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)])
 for face in [(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]:f.append(tuple(n+k for k in face));mi.append(mat)
box(-.5,.5,0,.105,-.5,.5,0)
for a,b in [(-.472,-.016),(.016,.472)]:
 for low,high in [(-.473,-.312),(-.288,.307),(.332,.473)]:box(a,b,-.012,-.006,low,high,1)
box(-.515,.515,-.06,.11,-.527,-.5,2)
master=bpy.data.meshes.new('恒隆物理楼_标准单窗_共享网格');master.from_pydata(v,[],f)
for mat in [old.materials[5],old.materials[7],old.materials[2]]:master.materials.append(mat)
for p,mat in zip(master.polygons,mi):p.material_index=mat
master.update()
for z in [8.57,11.83,15.09,18.35]:
 for a,b in [(-3.475,-2.21),(-1.89,-.63),(-.63,.63),(.63,1.89),(2.21,3.475)]:placements.append(((a+b)/2,-7.30,z,b-a,1.95))
collection=bpy.data.collections.new('恒隆20_联动窗户_编辑任意一扇同步');bpy.context.scene.collection.children.link(collection)
for i,(x,y,z,w,h) in enumerate(placements):
 obj=bpy.data.objects.new('恒隆20_标准窗_%03d'%i,master);collection.objects.link(obj)
 obj.location=(x,y,z);obj.scale=(w,1,h)
 obj['building_id']='20';obj['editing_note']='Edit Mode mesh edits propagate to every standard front window. Object transforms remain independent.'
assert master.users==194
o['linked_front_windows']=True
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(path))
print({'linked_windows':master.users,'tower_rows':4,'tower_layout':'1+white pier+3+white pier+1','shared_mesh':master.name})
