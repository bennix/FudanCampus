"""Mirrored five-storey brick end elevations with shared existing brick material."""
import bpy, datetime
from pathlib import Path
from mathutils import Vector
path=Path('E:/BlenderModel/FudanCampus/assets/buildings/20.blend')
assert Path(bpy.data.filepath).resolve()==path.resolve()
o=bpy.context.scene.objects['恒隆物理楼.001']
assert not o.get('end_walls_20261020')
bpy.ops.wm.save_as_mainfile(filepath=str(path.with_name('20.before-end-walls-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.blend')),copy=True)
old=o.data;world=o.matrix_world.copy();inv=world.inverted()
v=[p.co.copy() for p in old.vertices];f=[tuple(p.vertices) for p in old.polygons];m=[p.material_index for p in old.polygons]
start=len(v);face_start=len(f)
def box(x0,x1,y0,y1,z0,z1,mat):
 n=len(v)
 v.extend(inv@Vector(p) for p in [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)])
 for face in [(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]:
  f.append(tuple(n+k for k in face));m.append(mat)
centres=[-3.7,0,3.7];width=1.85;levels=[2.05,5.31,8.57,11.83,15.09];height=2.05
# Continuous brick, interrupted only by actual inset window openings.
z=.25
for c in levels:
 lo=c-height/2;hi=c+height/2
 box(46.401,46.57,-6.8,6.8,z,lo,1)
 y=-6.8
 for cy in centres:
  a=cy-width/2;b=cy+width/2
  box(46.401,46.57,y,a,lo,hi,1);y=b
  box(46.405,46.44,a,b,lo,hi,5)
  # Two columns, small upper transom and larger lower lights.
  for l,r in [(a+.055,cy-.026),(cy+.026,b-.055)]:
   for bottom,top in [(lo+.055,hi-.66),(hi-.60,hi-.055)]:
    box(46.441,46.445,l,r,bottom,top,7)
  box(46.40,46.62,a-.065,b+.065,hi,hi+.09,2)
  box(46.40,46.60,a-.035,b+.035,lo-.055,lo,2)
 box(46.401,46.57,y,6.8,lo,hi,1);z=hi
box(46.401,46.57,-6.8,6.8,z,16.551,1)
end=len(v)
for k in range(start,end):
 p=world@v[k];p.x=-p.x;v.append(inv@p)
for face,mat in list(zip(f[face_start:],m[face_start:])):
 f.append(tuple(end+k-start for k in reversed(face)));m.append(mat)
mesh=bpy.data.meshes.new('恒隆20_对称砖墙侧立面')
mesh.from_pydata(v,[],f)
for mat in old.materials:mesh.materials.append(mat)
for p,mat in zip(mesh.polygons,m):p.material_index=mat
mesh.update();assert not mesh.validate()
assert all(v[i]==old.vertices[i].co for i in range(len(old.vertices)))
o.data=mesh
# A single datablock, NOT copies: front piers, tower red strips and both end walls.
brick=mesh.materials[1];brick.name='恒隆物理楼_红砖_统一共享'
o['end_walls_20261020']=True
o['brick_material_note']='All red brick faces share slot 1 / 恒隆物理楼_红砖_统一共享'
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(path))
print({'windows_each_end':15,'shared_brick':brick.name,'existing_geometry_preserved':len(old.vertices),'new_faces':len(f)-face_start})
