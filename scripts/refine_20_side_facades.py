"""Photo-counted mirrored front wings; preserve tower and main entrance."""
import bpy, datetime
from pathlib import Path
from mathutils import Vector

path=Path('E:/BlenderModel/FudanCampus/assets/buildings/20.blend')
assert Path(bpy.data.filepath).resolve()==path.resolve()
o=bpy.context.scene.objects.get('恒隆物理楼.001')
assert o and not o.get('side_facades_20261020')
backup=path.with_name('20.before-side-facades-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True)
old=o.data;world=o.matrix_world.copy();inv=world.inverted()
adj=[[] for v in old.vertices]
for e in old.edges:
 a,b=e.vertices;adj[a].append(b);adj[b].append(a)
seen=set();parts=[]
for i in range(len(adj)):
 if i in seen:continue
 ids=[];q=[i];seen.add(i)
 while q:
  k=q.pop();ids.append(k)
  for j in adj[k]:
   if j not in seen:seen.add(j);q.append(j)
 co=[world@old.vertices[k].co for k in ids]
 lo=Vector([min(v[a] for v in co) for a in range(3)])
 hi=Vector([max(v[a] for v in co) for a in range(3)])
 parts.append((ids,lo,hi))
remove=set()
for idx,(ids,lo,hi) in enumerate(parts):
 c=(lo+hi)/2;s=hi-lo
 # Original shell slabs, plinth, old recessed side doors, front wing trim/windows.
 shell=idx in [0,1,2,3,4,5,6,8]
 wing=lo.y>-7.05 and hi.y<-6.75 and abs(c.x)>5.35
 remnant=lo.y>-7.05 and hi.y<-6.75 and 4.0<abs(c.x)<5.35 and s.z<2.2
 door=abs(c.x)>20 and abs(c.x)<29 and lo.y>-7.2 and hi.y<-5.4 and hi.z<3.2
 if shell or wing or remnant or door:remove.update(ids)
v=[];f=[];mi=[];mapping={}
for vert in old.vertices:
 if vert.index not in remove:mapping[vert.index]=len(v);v.append(vert.co.copy())
for p in old.polygons:
 if all(k not in remove for k in p.vertices):f.append(tuple(mapping[k] for k in p.vertices));mi.append(p.material_index)
preserved=len(v)
mats=list(old.materials)
glass=bpy.data.materials.new('恒隆20_侧翼灰蓝玻璃')
glass.diffuse_color=(.25,.34,.36,1);glass.use_nodes=True
n=next(n for n in glass.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
n.inputs['Base Color'].default_value=glass.diffuse_color
n.inputs['Roughness'].default_value=.65
g=len(mats);mats.append(glass)
def box(x0,x1,y0,y1,z0,z1,mat):
 assert x1>x0 and y1>y0 and z1>z0
 start=len(v)
 v.extend(inv@Vector(p) for p in [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)])
 for face in [(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]:
  f.append(tuple(start+k for k in face));mi.append(mat)
def pane(x0,x1,y,z0,z1):
 start=len(v);v.extend(inv@Vector(p) for p in [(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)])
 f.append(tuple(range(start,start+4)));mi.append(g)

# From outer end toward centre: thick pier, three narrow bays/dividers,
# three joined units above entrance, divider, twelve bays/eleven dividers.
edge=46.4;inner=5.3;thick=1.6;thin=.72
w=(edge-inner-thick-15*thin)/18
cursor=edge-thick
outer=[];piers=[]
for _ in range(3):
 outer.append((cursor-w,cursor));cursor-=w
 piers.append((cursor-thin,cursor));cursor-=thin
door_right=cursor;door_left=cursor-3*w;cursor=door_left
piers.append((cursor-thin,cursor));cursor-=thin
inner_bays=[]
for j in range(12):
 inner_bays.append((cursor-w,cursor));cursor-=w
 if j<11:piers.append((cursor-thin,cursor));cursor-=thin
assert abs(cursor-inner)<1e-6
# Replace shell with identical outer bounds and two actual recessed openings.
openings=[(-door_right,-door_left),(door_left,door_right)]
cursor=-edge
for left,right in openings:
 box(cursor,left,-6.8,6.8,.25,16.551,0)
 box(left,right,-5.8,6.8,.25,16.551,0)
 box(left,right,-6.8,-5.8,3.6,16.551,0)
 box(cursor,left,-6.85,6.85,.25,.65,0)
 cursor=right
box(cursor,edge,-6.8,6.8,.25,16.551,0)
box(cursor,edge,-6.85,6.85,.25,.65,0)

wing_start=len(v);wing_face_start=len(f)
def window(a,b,z):
 h=2.05
 box(a,b,-6.9,-6.795,z-h/2,z+h/2,5)
 for k in range(2):
  l=a+(b-a)*k/2+.045;r=a+(b-a)*(k+1)/2-.025
  for low,high in [(-h/2+.055,-.64),(-.59,.63),(.68,h/2-.055)]:pane(l,r,-6.912,z+low,z+high)
 box(a-.025,b+.025,-6.96,-6.79,z-h/2-.055,z-h/2,2)
for a,b in outer+inner_bays:
 for z in [2.05,5.31,8.57,11.83,15.09]:window(a,b,z)
for k in range(3):
 for z in [5.31,8.57,11.83,15.09]:window(door_left+k*w,door_left+(k+1)*w,z)
for a,b in piers+[(edge-thick,edge)]:box(a,b,-7.0,-6.795,.65,16.551,1)
# Recess surfaces, header, landing, four doors with sidelights/transom.
a=door_left;b=door_right
box(a,a+.12,-6.81,-5.78,.65,3.6,0)
box(b-.12,b,-6.81,-5.78,.65,3.6,0)
box(a,b,-6.81,-5.78,3.43,3.6,0)
box(a,b,-7.08,-5.78,.25,.92,2)
dl=a+.19;dr=b-.19;bottom=.94;top=3.35;fy=-5.86
box(dl,dr,fy-.07,fy+.03,bottom,top,5)
pane(dl+.05,dr-.05,fy-.081,bottom+.05,top-.05)
doorwidth=(dr-dl)*.78;left=(dl+dr-doorwidth)/2;right=left+doorwidth
for x in [dl,left,left+doorwidth/4,left+doorwidth/2,left+3*doorwidth/4,right,dr]:box(x-.032,x+.032,fy-.105,fy-.075,bottom,top,5)
for z in [bottom,2.98,top,1.82]:box(dl,dr,fy-.105,fy-.075,z-.028,z+.028,5)
for x in [left+doorwidth/4-.09,left+doorwidth/4+.09,left+3*doorwidth/4-.09,left+3*doorwidth/4+.09]:box(x-.018,x+.018,fy-.17,fy-.11,1.57,1.98,2)
# Steps rise toward the recessed landing, no plants or free-standing signs.
for j in range(4):
 front=-8.52+j*.36
 box(a-.35,b+.35,front,-7.07,.25,.25+(j+1)*.1675,2)
for x0,x1 in [(a-.55,a-.35),(b+.35,b+.55)]:box(x0,x1,-8.52,-6.8,.25,.94,0)
# Exact geometric mirror: right wing -> left wing, winding corrected.
end=len(v);original_faces=list(zip(f[wing_face_start:],mi[wing_face_start:]))
for k in range(wing_start,end):
 p=world@v[k];p.x=-p.x;v.append(inv@p)
for face,mat in original_faces:
 f.append(tuple(end+k-wing_start for k in reversed(face)));mi.append(mat)
mesh=bpy.data.meshes.new('恒隆20_侧门与对称窗墙_20261020')
mesh.from_pydata(v,[],f)
for mat in mats:mesh.materials.append(mat)
for p,mat in zip(mesh.polygons,mi):p.material_index=mat
mesh.update();assert not mesh.validate()
o.data=mesh;o['side_facades_20261020']=True
o['facade_layout']='each wing: outer 3 bays / entrance 3 joined units / inner 12 bays'
bpy.context.view_layer.update()
print({'preserved_vertices':preserved,'removed_vertices':len(remove),'side_door_center':(a+b)/2,'unit_width':w,'outer_bays':3,'inner_bays':12,'wide_units':3,'faces':len(f),'backup':str(backup)})
bpy.ops.wm.save_as_mainfile(filepath=str(path))
