"""Rebuild only the eight existing material groups in the standalone 14.blend."""
import bpy, sys, json
from mathutils import Vector
from pathlib import Path

root=Path('E:/BlenderModel/FudanCampus')
assert Path(bpy.data.filepath).resolve()==(root/'assets/buildings/14.blend').resolve()
targets=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert len(targets)==8 and all(o.get('building_id')=='14' for o in targets)
sys.path.insert(0,str(root/'scripts'))
import importlib, yifu_science_geometry
importlib.reload(yifu_science_geometry)
groups={}
colors={}
def mat(name,color,*args):
    colors[name]=color
    groups.setdefault(name,[[],[]])
    return name
def mesh(name,vs,fs,material):
    verts,faces=groups[material]
    n=len(verts);verts.extend(vs)
    faces.extend([tuple(n+i for i in f) for f in fs])
    return {}
def box(name,x,y,z,w,d,h,material):
    vs=[(x+a*w/2,y+b*d/2,z+c*h/2) for a,b,c in
        [(-1,-1,-1),(-1,-1,1),(-1,1,-1),(-1,1,1),(1,-1,-1),(1,-1,1),(1,1,-1),(1,1,1)]]
    return mesh(name,vs,[(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)],material)
yifu_science_geometry.build_yifu_science(0,0,box,mat,mesh,None,bpy)
for name,(vs,fs) in groups.items():
    obj=next(o for o in targets if name in o.name)
    data=bpy.data.meshes.new('14_'+name+'_simplified')
    inv=obj.matrix_world.inverted()
    data.from_pydata([inv@Vector(v) for v in vs],[],fs)
    data.update()
    material=bpy.data.materials.new('14_'+name+'_flat')
    material.diffuse_color=(*colors[name],1)
    material.use_nodes=False
    data.materials.append(material)
    obj.data=data
    obj['source']='user photograph; simple masses and flat colors; unseen rear simplified'
    obj['generator']='scripts/refine_14_standalone.py'
bpy.context.view_layer.update()
assert all(o.get('building_id')=='14' for o in bpy.context.scene.objects)
assert all(len(o.data.uv_layers)==0 for o in targets)
import math
label=bpy.data.objects.get('逸夫科技楼 · 楼名')
if label is None:
    curve=bpy.data.curves.new('14_楼名','FONT')
    label=bpy.data.objects.new('逸夫科技楼 · 楼名',curve)
    bpy.context.scene.collection.objects.link(label)
curve=label.data
curve.body='逸夫科技楼'
curve.font=bpy.data.fonts.load('C:/Windows/Fonts/simkai.ttf',check_existing=True)
curve.font.pack()
curve.size=.65
curve.extrude=.008
curve.resolution_u=4
curve.align_x='CENTER'
curve.materials.clear()
curve.materials.append(next(o for o in targets if 'Science deep window recess' in o.name).data.materials[0])
label.location=(-.04,-3.10,4.65)
label.rotation_euler=(math.pi/2,0,math.pi/2)
label['building_id']='14'
label['font_note']='KaiTi fallback: supplied fudan symbol font has no matching Chinese codepoints'
print(json.dumps({'objects':len(bpy.context.scene.objects),'faces':sum(len(o.data.polygons) for o in targets),'file':bpy.data.filepath}))
