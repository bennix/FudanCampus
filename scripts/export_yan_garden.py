"""Blender 5.1: export the film's named objects in campus metres for web/pack-yan-garden.mjs."""
import sys
from pathlib import Path
import bpy
import numpy as np

bpy.context.scene.frame_set(340)
graph = bpy.context.evaluated_depsgraph_get()
out = Path(sys.argv[-1])
out.mkdir(exist_ok=True, parents=True)
groups = {
    '日本研究中心 / 南立面与玄关': 'study',
    '燕园  /  乌木弧栏与石拱': 'rail',
    '燕园  /  花墙园门': 'gate',
    '燕园  /  荷风 · 精修': 'pond',
    '燕园  /  木拱桥与湖石': 'bank',
}

def category(key, name):
    if key == 'study':
        if '绿植' in name: return
        if '浮雕' in name: return 'inscription'
        if '玻璃' in name: return 'studyGlass'
        if '室内' in name: return 'interior'
        if any(x in name for x in ['执手','细边']): return 'brass'
        if any(x in name for x in ['收边','上枋','斗拱','柱础']): return 'stucco'
        if any(x in name for x in ['台阶','窗台','帘影']): return 'sill'
        return 'joinery'
    if key == 'rail':
        if '搭头' in name: return 'arch'
        if name.startswith('墨桥'): return 'rail'
    if key == 'gate':
        if '沿阶草' in name or '墙根草' in name: return
        if '藤叶' in name: return 'foliage'
        if '藤' in name or '蔓' in name or '竹竿' in name or '叶柄' in name: return 'vine'
        if '瓦' in name or '压脊' in name: return 'tiles'
        if '小径' in name: return 'path'
        if '题石' in name or '印痕' in name: return 'lettering'
        if '粉墙' in name or '门楣' in name or '檐下线' in name: return 'wall'
        if '题心' in name: return 'tablet'
        return 'trim'
    if key == 'pond':
        if '石拱' in name or '压檐' in name: return 'arch'
        if '横铺面板' in name: return 'deck'
        if '叶盘' in name: return 'pads'
        if '瓣' in name: return 'petal'
        if name.startswith('荷心') and '蕊丝' not in name: return 'pollen'
        if '茎' in name or '叶柄' in name or '荷梗' in name: return 'stem'
        if name.startswith('燕园 |'): return 'shore'
    if key == 'bank':
        if '苔石' in name: return 'shore'
        if '花冠' in name: return 'petal'

def write_mesh(o, part, stream):
    if not part or o.hide_render or o.type not in ('MESH', 'CURVE', 'FONT'): return
    # Ignore offline micro-bevels. Keep the silhouette, openings and raised lettering.
    evaluated = o.evaluated_get(graph)
    m = o.data if o.type == 'MESH' else evaluated.to_mesh()
    m.calc_loop_triangles()
    p = np.empty(len(m.vertices)*3, dtype='<f4')
    ix = np.empty(len(m.loop_triangles)*3, dtype='<u4')
    m.vertices.foreach_get('co', p)
    m.loop_triangles.foreach_get('vertices', ix)
    transform = np.array(evaluated.matrix_world)
    xyz = p.reshape(-1,3) @ transform[:3,:3].T + transform[:3,3]
    xyz = xyz[:,[0,2,1]]
    xyz[:,2] *= -1
    if np.linalg.det(transform[:3,:3]) < 0:
        ix = ix.reshape(-1,3)[:,::-1].copy()
    stream.write(f'{part} {p.size} {ix.size}\n'.encode())
    stream.write(xyz.astype('<f4').tobytes())
    stream.write(ix.tobytes())
    if o.type != 'MESH': evaluated.to_mesh_clear()

with (out/'film-meshes.bin').open('wb') as stream:
    for collection,key in groups.items():
        for obj in sorted(bpy.data.collections[collection].objects, key=lambda o:o.name):
            write_mesh(obj,category(key,obj.name),stream)
    for i in range(6):
        write_mesh(bpy.data.objects['Taihu · '+str(i)],'taihu',stream)
print('GARDEN EXPORTED')
