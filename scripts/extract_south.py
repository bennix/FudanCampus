"""Extract the south precincts from Fudan World's ODbL GIS snapshot (Shapely 2)."""
import csv
import json
import math
import random
import sys
from pathlib import Path

from shapely import affinity, geometry, union_all
from shapely.geometry.polygon import orient

gis = Path(sys.argv[1]) / 'gis'
out = Path(__file__).resolve().parents[1] / 'web/public/south-map.json'
data = {
    'credit': '© OpenStreetMap contributors · https://www.openstreetmap.org/copyright · ODbL 1.0',
    'source': 'https://github.com/realhansguo-ai/fudan-world/tree/def48a4ff7f7b3ecd2bfad98c16e91c82d34e0b9/gis',
    'buildings': [], 'ground': [], 'trees': [], 'lamps': [],
}
# Match the existing tower midpoint and south gate with one similarity transform.
def local(lon, lat):
    return complex((lon - 121.50085277) * 95204, (31.30196511 - lat) * 110878)

features = json.loads((gis / 'handan.geojson').read_text())['features']
gate = next(f for f in features if f['id'] == 'node/3067824433')
tower = complex(131.2, -224.8)
rotation = (complex(-40, -6.4) - tower) / local(*gate['geometry']['coordinates'])
scale = abs(rotation)
data['scale'] = scale

def project(f):
    g = geometry.shape(f['geometry'])
    g = affinity.translate(g, -121.50085277, -31.30196511)
    g = affinity.scale(g, 95204, -110878, origin=(0, 0))
    return affinity.affine_transform(g, [rotation.real, -rotation.imag, rotation.imag, rotation.real, tower.real, tower.imag])

def parts(g):
    return g.geoms if hasattr(g, 'geoms') else [g]

def coords(ring):
    return [[round(x, 3), round(z, 3)] for x, z in ring.coords[:-1]]

def ground(g, surface):
    for part in parts(g):
        if part.area > .1:
            data['ground'].append([surface, coords(part.exterior), *map(coords, part.interiors)])

dorms = {row[1]: row[0] for row in csv.reader((gis / 'dorms.csv').open(encoding='utf-8-sig'))
         if row[0].startswith('南区')}
footprints, roads, blocks, sports, paths, unnamed = [], [], [], [], [], []
for f in features:
    props = f['properties']
    layer = props['layer_id']
    oid = f['id'].split('/')[1]
    g = project(f)
    if layer == 'campus':
        blocks = [p for p in parts(g) if p.bounds[1] > 15]
    elif g.centroid.y > 25:
        if layer == 'building':
            name = dorms.get(oid, props.get('name'))
            if oid == '14884525':
                name = '文科楼与五教连廊'
            if oid == '72259335':
                name = '南区露天游泳池'
            footprints.append(g)
            if not name:
                unnamed.append(dict(osm=oid,name='南侧未命名建筑 '+str(len(unnamed)+1),ring=coords(orient(g).exterior)))
                continue
            data['buildings'].append(dict(osm=oid, name=name, ring=coords(orient(g).exterior)))
        elif layer == 'sport' and oid != '1548060213':
            sports.append(g)
        elif layer == 'road':
            roads.extend(parts(g))

# The shop is a separate estimate, south of the library, facing Guonian Road.
shop = geometry.box(15, 103, 26, 122)
footprints.append(shop)
data['buildings'].append(dict(osm=None, name='经世书局', ring=coords(orient(shop).exterior)))
data['buildings'].extend(unnamed)
clip = geometry.box(-569, 13.6, 243, 549).intersection(union_all(blocks).buffer(21))
data['context'] = []
extent = geometry.box(-760,-750,710,650)
for f in json.loads((gis / 'context.geojson').read_text())['features']:
    props = f['properties']
    if props['layer_id'] != 'street':
        continue
    for part in parts(project(f).intersection(extent)):
        if part.length > 10:
            data['context'].append([[round(x,1),round(z,1)] for x,z in part.simplify(.8).coords])
    if props.get('name') in {
        '国年路', '国权路', '政肃路', '政修路', '国顺路', '松花江路', '国福路', '国权后路'
    }:
        roads.extend(p for p in parts(project(f).intersection(clip)) if p.length > 1)

# Paving is illustrative. Keep the through passage and the public forecourts open.
paving = [p.buffer(2.4, join_style='mitre') for p in footprints]
paving += [geometry.box(-85, 84, -5, 164), geometry.box(10, 101, 30, 126),
           geometry.box(-48, 13.6, -32, 81), geometry.box(-389, 262, -330, 302)]
for b in blocks:
    ground(b, 'lawn')
    paths.append(b.exterior.buffer(1.05))
for p in sports:
    pitch = p.area > 3200
    ground(p, 'field' if pitch else 'court')
    center = p.centroid
    ground(p.buffer(-1.5).boundary.buffer(.085), 'mark')
    if pitch:
        edge = list(p.minimum_rotated_rectangle.exterior.coords)
        edges = [geometry.LineString([a,b]) for a,b in zip(edge,edge[1:])]
        mid = [e.centroid for e in sorted(edges,key=lambda e:e.length)[-2:]]
        ground(geometry.LineString(mid).buffer(.08).intersection(p.buffer(-1.5)), 'mark')
        ground(center.buffer(6.8).boundary.buffer(.08), 'mark')
buildings = union_all(footprints).buffer(.6)
street = union_all([line.buffer(3.25) for line in roads]).simplify(.25).difference(buildings)
plaza = union_all(paving).simplify(.12)
ground(plaza, 'plaza')
ground(union_all(paths).difference(plaza).simplify(.12), 'path')
ground(street, 'road')
ground(union_all([line.buffer(.065) for line in roads]).simplify(.025).intersection(street), 'line')

# Fixed positions across tiers. Keep trunks clear of doors, courtyards and roads.
rng = random.Random(20261215)
avoid = union_all([street, plaza, *sports]).buffer(1.1)
for line in roads + [b.exterior for b in blocks]:
    for offset in (-5.3, 5.3):
        for edge in parts(geometry.LineString(line.coords).offset_curve(offset)):
            for j in range(4, int(edge.length), 18):
                p = edge.interpolate(j + rng.uniform(-1, 1))
                if (p.x > -10 and 103 < p.y < 125) or p.y < 19 or avoid.contains(p) or any(math.hypot(x-p.x, z-p.y) < 9 for x,z,h in data['trees']):
                    continue
                data['trees'].append([round(p.x,2), round(p.y,2), round(rng.uniform(5,8),2)])

for line in roads:
    for distance in range(9, int(line.length), 27):
        point = line.interpolate(distance)
        tangent = line.interpolate(distance + .1)
        angle = math.atan2(tangent.y - point.y, tangent.x - point.x)
        x, z = point.x - math.sin(angle)*4.4, point.y + math.cos(angle)*4.4
        if z < 23 or street.contains(geometry.Point(x, z)) or plaza.contains(geometry.Point(x, z)):
            continue
        if any(math.hypot(x-a, z-b) < 4.2 for a,b,h in data['trees']):
            continue
        if all(math.hypot(x-a, z-b) > 14 for a,b in data['lamps']):
            data['lamps'].append([round(x, 2), round(z, 2)])

out.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n')
print(len(footprints), 'footprints,', len(data['trees']), 'trees')

# The original map uses a slightly different scale in the north. Register the
# OSM gym and dining hall to the two independently modelled landmarks.
north = dict(credit=data['credit'],source=data['source'],buildings=[],roads=[])
def north_shape(f):
    point = complex(134, -214)
    angle = math.atan2(14.06,42.84)
    g = geometry.shape(f['geometry'])
    g = affinity.translate(g, -121.50085277, -31.30196511)
    g = affinity.scale(g, 95204, -110878, origin=(0, 0))
    g = affinity.rotate(g, angle, origin=(0,0), use_radians=True)
    return affinity.translate(affinity.scale(g,.715,.80,origin=(0,0)),point.real,point.imag)

names = {row[1]: row[0] for row in csv.reader((gis/'dorms.csv').open(encoding='utf-8-sig'))
         if row[0].startswith('北区')}
names['302226353']='留学生公寓'
for f in features:
    oid = f['id'].split('/')[1]
    if oid in names:
        g = north_shape(f)
        # Local clearances along the gym's west and east walls.
        def clearance(x):
            return max(-3, min(3, (x+462)*.16)) * max(0,min(1,(65-abs(x+462))/33))
        g = geometry.Polygon([(x+clearance(x),z) for x,z in g.exterior.coords])
        north['buildings'].append(dict(osm=oid,name=names[oid],ring=coords(orient(g).exterior)))
    elif f['properties']['layer_id']=='road':
        for line in parts(north_shape(f).intersection(geometry.box(-541,-670,-209,-339))):
            if line.length>5:
                north['roads'].append([[round(x,2),round(z,2)] for x,z in line.simplify(.45).coords])
out.with_name('north-map.json').write_text(json.dumps(north,ensure_ascii=False,separators=(',',':'))+'\n')
