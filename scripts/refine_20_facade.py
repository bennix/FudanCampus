"""Local facade-only correction; preserve entrance vertices and existing asset identity."""
import bpy, shutil, datetime
from pathlib import Path
from mathutils import Vector
path=Path('E:/BlenderModel/FudanCampus/assets/buildings/20.blend')
assert Path(bpy.data.filepath).resolve()==path.resolve()
obj=bpy.data.objects.get('恒隆物理楼.001')
assert obj and obj in list(bpy.context.scene.objects)
assert not obj.get('facade_photo_20261013'), 'Already applied'
shutil.copy2(path,path.with_name('20.before-facade-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.blend'))
old=obj.data
verts=[v.co.copy() for v in old.vertices];faces=[tuple(p.vertices) for p in old.polygons];mids=[p.material_index for p in old.polygons]
world=obj.matrix_world;inv=world.inverted()
adj=[[] for v in verts]
for e in old.edges:
 a,b=e.vertices;adj[a].append(b);adj[b].append(a)
seen=set();parts=[]
for i in range(len(verts)):
 if i in seen:continue
 ids=[];todo=[i];seen.add(i)
 while todo:
  k=todo.pop();ids.append(k)
  for j in adj[k]:
   if j not in seen:seen.add(j);todo.append(j)
 co=[world@verts[k] for k in ids]
 lo=Vector([min(v[a] for v in co) for a in range(3)]);hi=Vector([max(v[a] for v in co) for a in range(3)])
 idsset=set(ids);mi=next(p.material_index for p in old.polygons if p.vertices[0] in idsset)
 parts.append((ids,lo,hi,mi))
glass=bpy.data.materials.new('恒隆20_简化灰蓝窗面')
glass.diffuse_color=(.25,.34,.36,1);glass.use_nodes=True
node=next(n for n in glass.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
node.inputs['Base Color'].default_value=glass.diffuse_color
node.inputs['Roughness'].default_value=.85
gidx=len(old.materials)
def pane(cx,fy,cz,w,h):
 n=len(verts)
 verts.extend([inv@Vector((cx+dx*w/2,fy,cz+dz*h/2)) for dx,dz in [(-1,-1),(1,-1),(1,1),(-1,1)]])
 faces.append((n,n+1,n+2,n+3));mids.append(gidx)
changed=set();count=0
for ids,lo,hi,mi in parts:
 c=(lo+hi)/2;size=hi-lo
 wing=mi==3 and abs(c.y+6.84)<.03 and abs(size.x-1.6)<.03 and abs(size.z-2.05)<.03
 central=mi==3 and abs(c.y+7.25)<.03 and abs(size.x-6.95)<.03 and c.z>7
 brick=mi==1 and abs(c.y+6.89)<.03 and abs(size.x-.78)<.03 and abs(c.x)>5.4
 if brick:
  for k in ids:
   v=world@verts[k];v.x=c.x+(v.x-c.x)*.9/.78;verts[k]=inv@v;changed.add(k)
 if not (wing or central):continue
 # Do not modify the existing entrance or the lowest central strip behind canopy.
 if wing and abs(c.x)<5.4:continue
 width=1.68 if wing else 6.95
 z=c.z if wing else c.z+.30
 for k in ids:
  v=world@verts[k];v.x=c.x+(v.x-c.x)*width/size.x;v.z+=z-c.z;verts[k]=inv@v;changed.add(k)
 y=lo.y-.012;h=size.z
 ranges=[(c.x-width/2,c.x+width/2,2)] if wing else [(-3.475,-2.23,2),(-1.87,1.87,6),(2.23,3.475,2)]
 for left,right,cols in ranges:
  for col in range(cols):
   pw=(right-left)/cols
   for bottom,top in [(-h/2+.055,-h*.29),(-h*.29+.055,h*.29),(h*.29+.055,h/2-.055)]:
    pane(left+(col+.5)*pw,y,z+(bottom+top)/2,pw-.055,top-bottom)
 count+=1
assert count>100
assert all(verts[i]==old.vertices[i].co for i in range(len(old.vertices)) if i not in changed)
data=bpy.data.meshes.new('恒隆20_墙窗布局_20261013');data.from_pydata(verts,[],faces)
for m in old.materials:data.materials.append(m)
data.materials.append(glass)
for p,mi in zip(data.polygons,mids):p.material_index=mi
data.update()
# Update only this object's mesh; no other asset or entrance object is rebuilt.
obj.data=data;obj['facade_photo_20261013']=True
bpy.context.view_layer.update()
print({'window_groups':count,'preserved_original_vertices':len(old.vertices)-len(changed),'object':obj.name})
bpy.ops.wm.save_as_mainfile(filepath=str(path))
