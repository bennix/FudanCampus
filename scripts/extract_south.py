"""Extract the Handan precincts from Fudan World's ODbL GIS snapshot (Shapely 2)."""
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
    if oid == '296012278':
        north['gym'] = dict(osm=oid,ring=coords(orient(north_shape(f)).exterior))
    elif oid in names:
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

# Register each matching footprint to its plot on the older campus illustration.
# Some plots have since changed occupants. Keep the map-era names and numbers.
matches = {
    '8':302089574, '9':302897745, '11':302897782, '12':1423491902, '13':1423491903,
    '15':302928384, '18':302928378, '19':302928379, '21':302928375, '22':100234317,
    '23':100234258, '24':302928371, '25':302928376, '5E':301674317, '6M':1423491897,
    '30':302897755, '31':302897767, '32':1423491905, '39':302897765,
    '44':302897780, '45':302897772, '47':302897742, '48':302897776, '50':1423500403,
    '52':302214182, '53':302214195, '59':301674319, '61':52519809,
    '63':302532394, '66':302532395, '70':52519929, '71':52519932, '72':52519928,
    '73':52519921, '74':301674311, '77':301674308, '78':301674309, '79':301674305,
    '80B':301674315, '81':52519858, '82':301674303, '83':301674310, '84':301674318,
    '87A':496440256, '87B':496440254, '87C':496440257, '87D':496440255,
    '87E':496441474, '87F':19482186, '87G':19482187,
    '89':369194005, '6E':369193842, '91':496441476,
    '93':369193921, '94':369193956, '95':369193891, '96':1423500431,
    'A01':302897786, 'A03':302897740, 'A04':302897784, 'A06':302928387,
    'A12':496439918, 'A13':369193999, 'A14':496439920
}
# Clear the photo-aligned buildings, sidewalks, basketball court and neighbours.
plots = {
 'A06':(105,-260,9,12), '6E':(417,-242,18,10), 'A01':(-332,-285,33,10), 'A04':(-345,-245,22,10),
 '9':(-300,-253,58,25), '10':(-236,-254,54,29), '11':(-270,-224,31,12),
 '18':(-99,-287,39,12), '21':(19,-287,41,12),
 '36':(-371,-121,12,44), '37':(-363,-83,17,17), '38':(-314,-51,21,16),
 '40':(-281,-36,19,24), '44':(-211,-150,23,12), '45':(-175,-159,38,13),
 '47':(-245,-71,31,26), '48':(-233,-49,20,13), '50':(-202,-79,17,14),
 '52':(-141,-39,14,10), '53':(-139,-23,14,10), '59':(19,-159,61,32),
 '61':(18,-69,58,10), '64':(-72,-15,16,8), '66':(-10,-15,16,8),
 '70':(94,-101,49,12), '71':(158,-101,49,12), '72':(94,-73,49,12), '73':(158,-73,49,12),
 '77':(226,-178,45,11), '78':(266,-155,9,44), '79':(226,-138,45,11),
 '80B':(238,-100,23,11), '81':(226,-72,46,12), '83':(274,-40,14,18),
 '84':(273,-19,27,8), '85':(398,-281,44,20), '85W':(312,-281,27,23),
 '86':(467,-283,25,31), '87F':(390,-193,26,13), '88':(392,-229,26,18),
 '90':(326,-137,22,43), '91':(355,-137,26,39), '92':(410,-104,43,13),
 '93':(462,-105,32,15), '94':(402,-80,25,13), '95':(430,-80,24,13),
 'A12':(354,-270,18,9), 'A13':(436,-274,24,10), 'A14':(354,-293,21,10)
}
records = json.loads((out.parents[2]/'references/buildings.json').read_text())
ways = {f['id'].split('/')[1]: f for f in features if f['geometry']['type'] in ('Polygon','MultiPolygon')}
main = dict(credit=data['credit'],source=data['source'],buildings=[])
for b in records:
    i = b['id']
    if i.startswith('N') or i in '1 2 3 5 6N 7 14 16 17 20 27 29 42 43 46 51 55 56 60 75 A05'.split():
        continue
    x,z,w,d = plots.get(i,((b['x']-1200)*.8,(b['y']-1000)*.8,b['w']*.8,b['d']*.8))
    oid = str(matches[i]) if i in matches else None
    if oid:
        g = max(parts(project(ways[oid])),key=lambda part: part.area).simplify(.25)
        # Align the grid to the local plot, keeping the stepped returns and wings.
        edge = list(g.minimum_rotated_rectangle.exterior.coords)
        a,c = max(zip(edge,edge[1:]),key=lambda p:math.dist(*p))
        angle = math.degrees(math.atan2(c[1]-a[1],c[0]-a[0]))
        turn = ((90 if d>w else 0) - angle + 90) % 180 - 90
        g = affinity.rotate(g, turn, origin='center')
        l,t,r,s = g.bounds
        g = affinity.affine_transform(g,[w/(r-l),0,0,d/(s-t),x-w/2-l*w/(r-l),z-d/2-t*d/(s-t)])
    else:
        g = geometry.box(x-w/2,z-d/2,x+w/2,z+d/2)
        if b['form'] in ('H','U'):
            g = g.difference(geometry.box(x-w*.28,z-d,x+w*.28,z-d*.14))
            if b['form']=='H':
                g = g.difference(geometry.box(x-w*.28,z+d*.14,x+w*.28,z+d))
    assert g.is_valid and g.area>1
    point = geometry.Point(x,z) if g.contains(geometry.Point(x,z)) else g.representative_point()
    main['buildings'].append(dict(id=i,osm=oid,ring=coords(orient(g).exterior),
                                  anchor=[round(point.x,2),round(point.y,2)],floors=b['floors'],hip=b['form']=='hip'))
# Fudan Yuan A, west of Halls 100-300. Retain the old map in references.
# Distinct east entrance bay and a setback by the southwest playing field.
main['buildings'] = [b for b in main['buildings'] if b['id'] not in ('34','35','49')]
main['buildings'].append(dict(id='H01',osm=None,anchor=[-345.5,-118.5],floors=3,hip=False,
    ring=[[-362,-143],[-343,-143],[-343,-122],[-344,-122],[-344,-106],[-343,-106],
          [-343,-78],[-354,-78],[-354,-94],[-362,-94],[-362,-106],[-358,-106],[-358,-118],[-362,-118]]))
out.with_name('main-map.json').write_text(json.dumps(main,ensure_ascii=False,separators=(',',':'))+'\n')
