import bpy, shutil, datetime
from pathlib import Path
from mathutils import Vector
path=Path('E:/BlenderModel/FudanCampus/assets/buildings/20.blend')
assert Path(bpy.data.filepath).resolve()==path.resolve()
o=bpy.data.objects['恒隆物理楼.001'];old=o.data
assert not o.get('junction_full_windows'), 'Already applied'
shutil.copy2(path,path.with_name('20.before-junction-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.blend'))
adj=[[] for v in old.vertices]
for e in old.edges:
 a,b=e.vertices;adj[a].append(b);adj[b].append(a)
seen=set();remove=set();move=set();inv=o.matrix_world.inverted()
verts=[v.co.copy() for v in old.vertices]
for i in range(len(verts)):
 if i in seen:continue
 ids=[];todo=[i];seen.add(i)
 while todo:
  k=todo.pop();ids.append(k)
  for j in adj[k]:
   if j not in seen:seen.add(j);todo.append(j)
 co=[o.matrix_world@verts[k] for k in ids]
 lo=[min(v[a] for v in co) for a in range(3)];hi=[max(v[a] for v in co) for a in range(3)]
 cx=(lo[0]+hi[0])/2;cy=(lo[1]+hi[1])/2
 if not (-7.01<lo[1] and hi[1]<-6.79):continue
 w=hi[0]-lo[0];h=hi[2]-lo[2]
 if (abs(abs(cx)-4.9)<.02 and 1.5<w<1.8 and 1.9<h<2.2) or (abs(abs(cx)-6.125)<.02 and .7<w<1 and h>12):
  remove.update(ids)
 elif lo[0]>6.50 and hi[0]<8.20 or lo[0]>-8.20 and hi[0]<-6.50:
  if h>2.2:continue
  for k in ids:
   v=o.matrix_world@verts[k];sgn=1 if v.x>0 else -1
   v.x=sgn*(5.31+(abs(v.x)-6.51)*(8.10-5.31)/1.68)
   verts[k]=inv@v;move.add(k)
assert remove and move
keep=[i for i in range(len(verts)) if i not in remove];mapping={i:n for n,i in enumerate(keep)}
polys=[p for p in old.polygons if not any(i in remove for i in p.vertices)]
data=bpy.data.meshes.new('恒隆20_完整窗衔接')
data.from_pydata([verts[i] for i in keep],[],[tuple(mapping[i] for i in p.vertices) for p in polys])
for m in old.materials:data.materials.append(m)
for p,source in zip(data.polygons,polys):p.material_index=source.material_index
data.update();o.data=data;o['junction_full_windows']=True
assert all(verts[i]==old.vertices[i].co for i in keep if i not in move)
bpy.ops.wm.save_as_mainfile(filepath=str(path))
print({'removed_facade_vertices':len(remove),'adjusted_window_vertices':len(move),'entrance':'unchanged'})
