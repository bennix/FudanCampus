"""Export just the three November studies in campus coordinates; stage metadata.

Does not regenerate any other building or write runtime manifests.
Follow with node web/integrate-handan-study.mjs and collision generation.
"""
import bpy,bmesh,json,hashlib,struct,sys,math,argparse
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[1];P=R/'web/public';O=R/'field-review/handan-campus-integration'
sys.path.insert(0,str(R/'scripts'))
from handan_registration import CONFIG,fit_x,placements
S=R/'field-review/handan-photo-study-2026-11-03';D=P/'models/handan-study'
O.mkdir(exist_ok=True);D.mkdir(exist_ok=True,parents=True)
before=json.loads((O/'campus-manifest-before.json').read_text())
parser=argparse.ArgumentParser();parser.add_argument('--model',choices=['all','court','teaching2','teaching3','library'],default='all')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
proposal={'buildings':[],'shared':[],'lod':[],'placements':[]}
proposal['registration']=CONFIG
proposal['scope']=['56','61','photo-teaching3'] if args.model=='all' else ['61','photo-teaching3'] if args.model=='court' else [{'library':'56','teaching2':'61','teaching3':'photo-teaching3'}[args.model]]

def bounds(objects):
    pts=[o.matrix_world@Vector(p) for o in objects for p in o.bound_box]
    lo=[min(v[i] for v in pts) for i in range(3)];hi=[max(v[i] for v in pts) for i in range(3)]
    return {'min':[lo[0],lo[2],-hi[1]],'max':[hi[0],hi[2],-lo[1]]}

def export(name,objects):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:o.select_set(True)
    path=D/(name+'.glb')
    bpy.ops.export_scene.gltf(filepath=str(path),use_selection=True,export_apply=True,export_format='GLB',export_extras=True,export_cameras=False,export_lights=False)
    raw=path.read_bytes();doc=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
    triangles=sum(doc['accessors'][p['indices']]['count']//3 for n in doc['nodes'] if 'mesh'in n for p in doc['meshes'][n['mesh']]['primitives'])
    return {'url':str(path.relative_to(P)),'bytes':len(raw),'revision':hashlib.sha256(raw).hexdigest()[:12],'triangles':triangles}

def foliage(o):return any(s in o.name.lower() for s in ['vegetation','shrubs','mondo'])

def thin_leaves(ob,stride):
    # Sample whole disconnected leaves, not arbitrary faces of each leaf.
    if not any(s in ob.name.lower() for s in ['leaves','shrubs','frond','fan']):return
    if ob.get('siteLandscape')=='teaching-perimeter-20261126':
        stride=24 if stride==6 else 4 if stride==2 else 1
    elif ob.get('photoStudy')=='library':
        stride=12 if stride==6 else 3 if stride==2 else 1
    bm=bmesh.new();bm.from_mesh(ob.data);seen=set();remove=[];group=0
    coverage=(ob.get('siteLandscape')=='teaching-perimeter-20261126' or ob.get('photoStudy')=='library') and not any(
        s in ob.name for s in ['groundcover','palm','cycad'])
    lo=[min(v.co[i] for v in bm.verts) for i in range(3)]
    hi=[max(v.co[i] for v in bm.verts) for i in range(3)]
    for v in bm.verts:
        if v in seen:continue
        todo=[v];component=[];seen.add(v)
        while todo:
            a=todo.pop();component.append(a)
            for e in a.link_edges:
                b=e.other_vert(a)
                if b not in seen:seen.add(b);todo.append(b)
        if group%stride:remove.extend(component)
        elif coverage:
            # Keep projected foliage coverage as leaf count falls. Clamp to the
            # original canopy bounds, preserving the model placement envelope.
            center=sum((v.co for v in component),Vector())/len(component)
            factor=min(3.6,math.sqrt(stride)*.85)
            for a in component:
                q=center+(a.co-center)*factor
                a.co=Vector([min(hi[i],max(lo[i],q[i])) for i in range(3)])
        group+=1
    if remove:bmesh.ops.delete(bm,geom=remove,context='VERTS')
    bm.to_mesh(ob.data);bm.free();ob.data.update()

for key,bid,scale,shift,position in placements():
    if args.model=='court' and key=='library':continue
    if args.model not in ['all','court'] and key!=args.model:continue
    bpy.ops.wm.open_mainfile(filepath=str(S/key/(key+'.blend')))
    objs=[]
    for ob in list(bpy.context.scene.objects):
        name=ob.name
        keep=ob.type=='MESH'
        if key=='library':keep=keep and name.startswith(('Library','Architecture','Sign'))
        elif key=='teaching2':keep=keep and (name.startswith(('Teaching2','Architecture','Sign')) or 'condenser' in name or 'air conditioner' in name or 'fan grille' in name or 'fan ring' in name)
        else:keep=keep and not name.startswith(('Terrain foundation','Vegetation','Furniture tree grate'))
        # Standalone-only pavement is replaced by continuous campus courtyard pavers.
        if key=='teaching2' and name=='Teaching2 north stair approach pavement':keep=False
        if not keep:bpy.data.objects.remove(ob,do_unlink=True);continue
        transform=Matrix.Translation(Vector(shift))@Matrix.Diagonal((*scale,1))@ob.matrix_world
        if key=='teaching3' and (ob.get('sculpture_id')=='shuoguo' or name=='Sculpture full sphere'):
            # Correct all fruit parts around ONE common center, preserving packing.
            center=Vector((6*scale[0]+shift[0],-10*scale[1]+shift[1],2.35+shift[2]))
            transform=Matrix.Translation(center)@Matrix.Diagonal((1/scale[0],1,1,1))@Matrix.Translation(-center)@transform
            if name=='Sculpture full sphere':ob.name='metal sphere sculpture'
        elif key=='teaching3' and name.startswith('Sculpture '):
            # Keep the previously reviewed pedestal/foot proportions too.
            center=Vector((6*scale[0]+shift[0],-10*scale[1]+shift[1],2.35+shift[2]))
            transform=Matrix.Translation(center)@Matrix.Diagonal((1.1/scale[0],1,1,1))@Matrix.Translation(-center)@transform
        ob.data.transform(transform);ob.matrix_world=Matrix.Identity(4)
        # Baking campus scale must not stretch the physical brick/grain size.
        ob.data.update()
        if ob.data.uv_layers.active:
            uv=ob.data.uv_layers.active
            for poly in ob.data.polygons:
                mat=ob.data.materials[poly.material_index]
                size=mat.get('uv_metres')
                if not size:continue
                axis=max(range(3),key=lambda i:abs(poly.normal[i]));axes=[i for i in range(3) if i!=axis]
                for li in poly.loop_indices:
                    co=ob.data.vertices[ob.data.loops[li].vertex_index].co
                    uv.data[li].uv=(co[axes[0]]/size[0],co[axes[1]]/size[1])
        # A shared .40m datum lifts both teaching buildings and their courtyard.
        # Do not lift only paving: it would bury the first step and thresholds.
        if key=='teaching3' and name.startswith('Terrain paving'):
            bm=bmesh.new();bm.from_mesh(ob.data)
            for point,normal in [((fit_x(-8.7),0,0),(-1,0,0)),((fit_x(64),0,0),(1,0,0)),((0,76,0),(0,-1,0)),((0,118,0),(0,1,0))]:
                bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),plane_co=point,plane_no=normal,dist=.00001,clear_outer=True,clear_inner=False)
            bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.calc_area()<1e-8],context='FACES_ONLY')
            bm.to_mesh(ob.data);bm.free();ob.data.update()
        if bid:ob['building_id']=bid;ob['building_name']='理科图书馆' if bid=='56' else '第二教学楼'
        ob['photoStudy']=key;ob['campusVegetation']=foliage(ob)
        objs.append(ob)
    if key=='teaching3':
        # Site planting is authored AFTER map registration; don't stretch it again.
        # The reviewed native study and saved local comparison views stay intact.
        landscape=R/'field-review/auto-review-20261126-perimeter/current/perimeter.blend'
        if landscape.exists():
            with bpy.data.libraries.load(str(landscape),link=False) as (src,dst):
                dst.objects=src.objects
            for ob in dst.objects:
                if ob is not None and ob.type=='MESH':
                    bpy.context.scene.collection.objects.link(ob)
                    objs.append(ob)
            proposal['perimeterLandscape']={'source':str(landscape.relative_to(R)),
                'sha256':hashlib.sha256(landscape.read_bytes()).hexdigest()}
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(O/((bid or key)+'.blend')),compress=True)
    source=export(bid or key,objs);source.pop('triangles')
    local_bounds=bounds(objs)
    if bid:
        source.update(id=bid,name='理科图书馆' if bid=='56' else '第二教学楼',position=list(position),rotation=[0,0,0],orientationBaked=True,bounds=local_bounds,
                      labelPosition=[position[0],local_bounds['max'][1]+2,position[2]],loadDistance=240,overviewMode='full',editableSource=str((O/(bid+'.blend')).relative_to(R)))
        source['overview']={k:source[k] for k in ['url','bytes','revision']}
        proposal['buildings'].append(source)
        groups={f'buildings-{bid}':objs};sourceId=f'buildings-{bid}'
        if key=='library':
            groups={'buildings-56':[o for o in objs if not foliage(o)],
                    'landscape-tree-handan-library':[o for o in objs if foliage(o)]}
    else:
        source.update(id='photo-teaching3',name='第三教学楼 · 实景试作',editableSource=str((O/'teaching3.blend').relative_to(R)),source='November photo study; map-registered approximate exterior')
        proposal['shared'].append(source);sourceId='shared-photo-teaching3'
        groups={'handan-teaching3-structure':[],'handan-teaching3-surface':[],'landscape-tree-handan-teaching3':[]}
        for ob in objs:groups['landscape-tree-handan-teaching3' if foliage(ob) else 'handan-teaching3-surface' if ob.name.startswith('Terrain') else 'handan-teaching3-structure'].append(ob)
    for aid,objects in groups.items():
        box=bounds(objects)
        for name in ['min','max']:box[name]=[a+b for a,b in zip(box[name],position)]
        tiers=[]
        original={ob:ob.data for ob in objects}
        for tier,stride in [('far',6),('medium',2),('near',1)]:
            for ob in objects:
                ob.data=original[ob]
                if (not bid or key=='library') and stride>1 and foliage(ob):ob.data=ob.data.copy();thin_leaves(ob,stride)
            # Palm bark rings are centimetre detail; the continuous trunk remains
            # in the far tier and collision mesh. Keep the rings at medium/near.
            visible=[ob for ob in objects if not (tier=='far' and
                ob.get('siteLandscape')=='teaching-perimeter-20261126' and
                'palm bark' in ob.name)]
            tiers.append(export(aid+'-'+tier,visible))
            for ob in objects:
                if ob.data!=original[ob]:temp=ob.data;ob.data=original[ob];bpy.data.meshes.remove(temp)
        proposal['lod'].append(dict(id=aid,sourceId=sourceId,name=source['name'],sourceRevision=source['revision'],position=list(position),rotation=[0,0,0],bounds=box,
                                   labelPosition=source.get('labelPosition'),nearDistance=90,mediumDistance=220,tiers=tiers))
    proposal['placements'].append(dict(key=key,buildingId=bid,scale=scale,translationBlender=shift,positionThree=position,localBounds=local_bounds))
(O/'proposal.json').write_text(json.dumps(proposal,ensure_ascii=False,indent=2)+'\n')
print('HANDAN_EXPORTED',flush=True)
