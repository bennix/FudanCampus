import bpy, datetime, math
from pathlib import Path
from mathutils import Vector
path=Path('E:/BlenderModel/FudanCampus/assets/buildings/20.blend')
assert Path(bpy.data.filepath).resolve()==path.resolve()
o=bpy.context.scene.objects['恒隆物理楼.001'];old=o.data
assert not o.get('rear_20261020')
bpy.ops.wm.save_as_mainfile(filepath=str(path.with_name('20.before-rear-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.blend')),copy=True)
world=o.matrix_world.copy();inv=world.inverted()
v=[p.co.copy() for p in old.vertices];f=[tuple(p.vertices) for p in old.polygons];mi=[p.material_index for p in old.polygons]
adj=[[] for _ in v]
for e in old.edges:
 a,b=e.vertices;adj[a].append(b);adj[b].append(a)
seen=set();copyids=set();tower=0;roof=0;headers=[]
for i in range(len(v)):
 if i in seen:continue
 ids=[];q=[i];seen.add(i)
 while q:
  k=q.pop();ids.append(k)
  for j in adj[k]:
   if j not in seen:seen.add(j);q.append(j)
 co=[world@v[k] for k in ids]
 lo=Vector([min(p[a] for p in co) for a in range(3)]);hi=Vector([max(p[a] for p in co) for a in range(3)])
 c=(lo+hi)/2;s=hi-lo
 if abs(s.x-10.6)<.01 and abs(lo.y+7.2)<.01 and abs(hi.y+3.5)<.01 and s.z>19:
  for k in ids:
   p=world@v[k]
   if abs(p.y-hi.y)<.01:p.y=9.9;v[k]=inv@p
  tower+=1
 if abs(s.x-11.8)<.01 and lo.z>19.6:
  for k in ids:
   p=world@v[k]
   if abs(p.y-hi.y)<.01:p.y=10.95;v[k]=inv@p
  roof+=1
 if abs(c.x)>5.35 and lo.y>-8.6 and hi.y<-5.7:
  copyids.update(ids)
 # Existing recessed front side-door shell: also recess the rear door.
 if abs(c.x)>30 and abs(lo.y+5.8)<.01 and abs(hi.y-6.8)<.01 and s.z>16:
  for k in ids:
   p=world@v[k]
   if abs(p.y-6.8)<.01:p.y=5.8;v[k]=inv@p
  headers.append((lo.x,hi.x))
assert tower==1 and roof==1 and len(headers)==2,(tower,roof,headers)
mapping={}
for k in sorted(copyids):
 p=world@v[k];p.y=-p.y;mapping[k]=len(v);v.append(inv@p)
for p in old.polygons:
 if all(k in copyids for k in p.vertices):f.append(tuple(mapping[k] for k in reversed(p.vertices)));mi.append(p.material_index)
def box(a,b,c,d,e,h,mat):
 n=len(v);v.extend(inv@Vector(p) for p in [(a,c,e),(b,c,e),(b,d,e),(a,d,e),(a,c,h),(b,c,h),(b,d,h),(a,d,h)])
 for face in [(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]:f.append(tuple(n+k for k in face));mi.append(mat)
for a,b in headers:box(a,b,5.8,6.8,3.6,16.551,0)
# Rear tower: broad brick cheeks, inset white centre and recessed glass door.
for a,b in [(-5.3,-2.4),(2.4,5.3)]:box(a,b,9.89,10.3,.25,19.65,1)
box(-2.4,2.4,9.89,10.13,3.65,19.65,0)
for a,b in [(-2.4,-2.26),(2.26,2.4)]:box(a,b,9.89,10.3,.25,3.65,0)
box(-2.4,2.4,9.89,10.3,3.5,3.65,0)
box(-2.26,2.26,9.91,9.97,.93,3.48,5)
box(-2.2,2.2,9.971,9.98,.99,3.42,7)
for x in [-2.26,-1.13,0,1.13,2.26]:box(x-.035,x+.035,9.98,10.04,.93,3.48,5)
for z in [.96,1.85,3.0,3.45]:box(-2.26,2.26,9.98,10.04,z-.03,z+.03,5)
for x in [-1.22,-1.04,1.04,1.22]:box(x-.02,x+.02,10.04,10.10,1.6,2.0,2)
box(-2.75,2.75,9.89,10.95,.25,.93,2)
for j in range(4):box(-2.85,2.85,10.95,12.39-j*.36,.25,.25+(j+1)*.17,2)
# Exposed return walls with eight short stairwell windows, same brick datablock.
for sign in [-1,1]:
 a,b=sorted([sign*5.3,sign*5.43])
 z=.25
 for cz in [2.0,4.3,6.6,8.9,11.2,13.5,15.8,18.1]:
  low=cz-.55;high=cz+.55
  box(a,b,6.8,10.3,z,low,1)
  box(a,b,6.8,7.45,low,high,1);box(a,b,9.25,10.3,low,high,1)
  z=high
 box(a,b,6.8,10.3,z,19.65,1)
mesh=bpy.data.meshes.new('恒隆20_贯通高楼及背立面');mesh.from_pydata(v,[],f)
for mat in old.materials:mesh.materials.append(mat)
for p,mat in zip(mesh.polygons,mi):p.material_index=mat
mesh.update();assert not mesh.validate();o.data=mesh
collection=bpy.data.collections.new('恒隆20_背立面联动窗户');bpy.context.scene.collection.children.link(collection)
front=[x for x in bpy.context.scene.objects if x.name.startswith('恒隆20_标准窗_') and abs(x.location.x)>5.3]
assert len(front)==174
for src in front:
 obj=bpy.data.objects.new(src.name.replace('标准窗','背面窗'),src.data);collection.objects.link(obj)
 obj.location=(src.location.x,-src.location.y,src.location.z);obj.scale=src.scale.copy();obj.rotation_euler.z=math.pi
 obj['building_id']='20'
master=bpy.data.meshes['恒隆物理楼_标准单窗_共享网格']
def win(name,loc,scale,angle):
 obj=bpy.data.objects.new(name,master);collection.objects.link(obj);obj.location=loc;obj.scale=scale;obj.rotation_euler.z=angle;obj['building_id']='20'
for j,z in enumerate([5.31,8.57,11.83,15.09,18.35]):
 for k,x in enumerate([-1.6,0,1.6]):win('恒隆20_背塔连窗_%s_%s'%(j,k),(x,10.14,z),(1.6,1,1.95),math.pi)
for sign in [-1,1]:
 for j,z in enumerate([2.0,4.3,6.6,8.9,11.2,13.5,15.8,18.1]):win('恒隆20_背塔侧窗_%s_%s'%(sign,j),(sign*5.31,8.35,z),(1.8,1,1.1),sign*math.pi/2)
o['rear_20261020']=True;o['rear_projection_approx_m']=3.5
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(path))
print({'rear_wing_windows':len(front),'rear_tower_windows':15,'return_windows':16,'tower_rear_y':10.3,'wing_rear_y':6.8,'shared_window_users':master.users})
