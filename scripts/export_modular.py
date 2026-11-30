"""Export modular building scenes and shared district GLBs from the master scene."""
import bpy
import json
import hashlib
from pathlib import Path
from mathutils import Vector
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from asset_protection import assert_export_allowed

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'web/public'
IDS = ['3', '5', '7', '14', '16', '17', '20', '27', '51', '55', '56', '65']
TARGET_IDS = IDS + ['38']


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def export_modular(only_bid=None, *, local_scene=False, source=None):
    assert_export_allowed(only_bid)
    records = {r['id']: r for r in json.loads((ROOT / 'references/buildings.json').read_text(encoding='utf-8-sig'))}
    labels = {r['id']: r for r in json.loads((PUBLIC / 'buildings.json').read_text(encoding='utf-8-sig'))['buildings']}
    original = bpy.context.scene
    manifest = {'version': 1, 'coordinates': 'Three.js Y-up; south +Z', 'shared': [], 'buildings': []}
    meshes = [o for o in original.objects if o.type == 'MESH']
    def identity(o):
        return str(o.get('building_id', o.get('landmark_id', '')))
    def save(objects, relative, origin=(0,0,0), blend=None):
        scene = bpy.data.scenes.new('Asset export')
        bpy.context.window.scene = scene
        copies = []
        for obj in objects:
            copy = obj.copy(); copy.data = obj.data.copy()
            scene.collection.objects.link(copy)
            copy.matrix_world = obj.matrix_world.copy()
            copy.location -= Vector(origin)
            copies.append(copy)
        bpy.context.window.scene = scene
        bpy.context.view_layer.update()
        path = PUBLIC / relative; path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_active_scene=True,
                                  export_cameras=False, export_lights=False, export_extras=True)
        if blend:
            blend.parent.mkdir(parents=True, exist_ok=True)
            bpy.data.libraries.write(str(blend), {scene}, path_remap='RELATIVE', fake_user=True)
        bpy.context.window.scene = original
        for obj in copies:
            data = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.meshes.remove(data)
        bpy.data.scenes.remove(scene)
        return {'url': relative, 'revision': hashlib.sha256(path.read_bytes()).hexdigest()[:12], 'bytes': path.stat().st_size}
    if only_bid:
        manifest = json.loads((PUBLIC / 'campus-manifest.json').read_text(encoding='utf-8-sig'))
    for bid in ([only_bid] if only_bid else IDS):
        objects = [o for o in meshes if identity(o) == bid]
        if not objects: raise RuntimeError('Missing building ' + bid)
        r = records.get(bid, {'x':1150,'y':992})
        x,y = (r['x']-1200)*.8, (1000-r['y'])*.8
        prior = next((entry for entry in manifest['buildings'] if entry['id'] == bid), {})
        position = prior.get('position', [x, 0, -y])
        origin = (0, 0, 0) if local_scene else (x, y, 0)
        # Keep the published predecessor used by the Guanghua baseline validator.
        url = 'models/buildings/16-course.glb' if bid == '16' and local_scene else f'models/buildings/{bid}.glb'
        asset = save(objects, url, origin,
                     None if only_bid else ROOT / f'assets/buildings/{bid}.blend')
        corners = [o.matrix_world @ Vector(c) - Vector(origin) for o in objects for c in o.bound_box]
        low = [min(v[i] for v in corners) for i in range(3)]
        high = [max(v[i] for v in corners) for i in range(3)]
        # These material batches contain many disconnected boxes and thin surfaces.
        # A global collapse ratio destroys walls/roofs, even if bounds still match.
        # Reuse intact geometry until a separately reviewed LOD is available.
        overview = dict(asset)
        label = prior.get('labelPosition', labels[bid]['position'])
        if source:
            label = [position[0], round(position[1] + high[2] + 1, 2), position[2]]
        updated = {**prior, 'id': bid, 'name': labels[bid]['name'], **asset,
                   'overview': overview, 'overviewMode': 'full', 'position': position,
                   'rotation': [0, 0, 0], 'orientationBaked': True,
                   'bounds': {'min': [low[0], low[2], -high[1]], 'max': [high[0], high[2], -low[1]]},
                   'labelPosition': label, 'loadDistance': prior.get('loadDistance', 240)}
        if source:
            updated['source'] = source
        if prior:
            manifest['buildings'][manifest['buildings'].index(prior)] = updated
        else:
            manifest['buildings'].append(updated)
    if not only_bid:
        statue = [o for o in meshes if identity(o) == '58']
        if statue:
            manifest['shared'].append({'id':'58','name':'毛主席像', **save(statue,'models/shared/58.glb')})
    for collection in ([] if only_bid else original.collection.children):
        objects = [o for o in collection.all_objects if o.type == 'MESH' and identity(o) not in IDS + ['58']]
        if objects:
            key = collection.name[:2]
            manifest['shared'].append({'id':key,'name':collection.name, **save(objects,f'models/shared/{key}.glb')})
    if not only_bid:
        manifest['buildings'].sort(key=lambda entry: int(entry['id']))
    (PUBLIC / 'campus-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n', encoding='utf-8')
    print('MODULAR_EXPORT_COMPLETE',len(manifest['buildings']),len(manifest['shared']))

if __name__ == '__main__':
    import sys
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if args:
        if len(args) != 2 or args[0] != '--building' or args[1] not in TARGET_IDS:
            raise ValueError('Expected -- --building ID (' + ','.join(TARGET_IDS) + ')')
        bid = args[1]
        assert_export_allowed(bid)
        for obj in bpy.context.scene.objects:
            if obj.type == 'MESH':
                obj['building_id'] = bid
        if bid in {'16', '38'}:
            from course_geometry import batch_details
            batch_details(bid, '逸夫楼' if bid == '16' else '校医院')
        bpy.context.view_layer.update()
        export_modular(bid, local_scene=True)
    else:
        export_modular()
