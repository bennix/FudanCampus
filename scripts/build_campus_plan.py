"""Fit the Handan street network to our preserved buildings. Units are scene metres."""
import json
import math
from pathlib import Path
from shapely import geometry as geo, union_all

pub = Path(__file__).resolve().parents[1] / 'web/public'
south = json.loads((pub/'south-map.json').read_text())
north = json.loads((pub/'north-map.json').read_text())
interiors = json.loads((pub/'walk-interiors.json').read_text())
shells = [geo.Polygon(p['rings'][0], p['rings'][1:]) for p in interiors if -340 < p['bounds'][1] < 0]
shells.extend(geo.Polygon(b['ring']) for b in north['buildings'])
shells.extend([geo.Polygon(north["gym"]["ring"]),geo.box(-375.2,-533.2,-327.2,-493.6),geo.box(-510,-492,-501,-482),geo.box(-320,-460,-307,-444)])
plan = {'credit': south['credit'], 'source': south['source'], 'surface': [], 'trees': [], 'lamps': []}

def rings(g):
    return [[[round(x, 2), round(z, 2)] for x, z in r.coords[:-1]] for r in [g.exterior, *g.interiors]]

def polygons(g):
    return [rings(p) for p in getattr(g, 'geoms', [g]) if p.area > .15]

# Same network topology as the avenue survey. Bend and split at local junctions,
# leaving the gate apron, existing gardens and the 46/51 frontage intact.
streets = [
 ('光华大道',7.5,[(-133,-120),(-56,-120),(-20,-120),(56,-120),(126,-116),(192,-117),(257,-119)]),
 ('日月路',9.4,[(-40,-12),(-40,-53)]),
 ('日月西路',6.6,[(-56,-53),(-56,-120),(-56,-187)]),
 ('日月东路',6.6,[(-20,-53),(-20,-120),(-20,-187)]),
 ('望道路',6.55,[(-132,-53),(-53,-53),(-26,-53),(-12,-53),(16,-55),(56,-56),(191,-58),(257,-58)]),
 ('相伯路',5.6,[(-214,-185),(-137,-187),(-56,-187),(-20,-187),(54,-186)]),
 ('理图南路',4.8,[(-132,-77),(-56,-77)]),
 ('教学区东路',5.6,[(56,-12),(56,-120),(55,-185),(54,-263)]),
 ('宿舍区西路',4.8,[(126,-116),(126,-58)]),
 ('宿舍区东路',5.6,[(191,-15),(191,-58),(192,-117),(192,-184)]),
 ('本部东路',5.6,[(257,-15),(257,-119),(257,-184),(255,-264)]),
 ('东区北路',5.6,[(282,-257),(370,-256),(477,-256)]),
 ('东区中路',5.6,[(282,-169),(374,-167),(476,-167)]),
 ('东区南北路',5.6,[(375,-256),(374,-167),(375,-18)]),
 ('北区通道',5.6,[(-394,-285),(-392,-340),(-394,-385)]),

]
roads = [(name, width, geo.LineString(points)) for name,width,points in streets]
roads += [('北区支路',3.6,geo.LineString(r)) for r in north['roads']]
# Keep the service road beneath the canteen stairs out of the paved forecourt.
mask = union_all([*shells,geo.box(-375,-494,-327,-485.5)]).buffer(.45)
def union_width(extra):
    return union_all([line.buffer(width/2+extra,quad_segs=4) for name,width,line in roads]).difference(mask).simplify(.075)

asphalt = union_width(0)
curb = union_width(.18)
sidewalk = union_width(1.9)
for key,g in [('shoulder',union_width(2.3)), ('walkway',sidewalk.difference(curb)), ('curb',curb.difference(asphalt)), ('asphalt',asphalt)]:
    plan['surface'] += [[key,*r] for r in polygons(g)]

# Grass verges and the two long medians. Preserve entrances, sculpture podium,
# paths to the lawns and the photo-modelled eastern garden.
verges = union_all([geo.box(-64,-184,-12,-53),geo.box(-131,-133,53,-109),geo.box(-78,-53,-8,-12)])
# The front planting bed is flanked by two paths. Both lead to the same stone plaza.
plaza = geo.box(-48.8,-70,-31.2,-62.6)
entrances = [geo.box(x-1.6,-62.6,x+1.6,-58.15) for x in (-47.2,-32.8)]
approach = union_all([plaza,*entrances])
plan['surface'] += [['statueWalk',*r] for r in polygons(approach)]
paths = union_all([geo.box(-64,-166,-55,-155),geo.box(-43,-189,-36,-70),
                   approach,geo.box(-64,-123,55,-117)])
lawn = verges.difference(union_all([sidewalk,mask,paths])).simplify(.08)
plan['surface'] += [['lawn',*r] for r in polygons(lawn)]
# The surveyed library apron sits at +0.45 m. Fit its driveway between the
# existing curved ramps and the through lane without burying the lower steps.
forecourt = geo.box(-131,-87,-64,-58.5).difference(mask)
# Shared setting-out lines for the library mesh, walk surfaces and SVG map.
# The first stair edge is the front of the landing. Each ramp ring follows
# the inner kerb downhill and returns along the outer kerb.
def library_edge(side, t, offset=0):
    return [round(-88.5 + side*(6.35 + offset + 2.25*t*t), 4), round(-87.4 + 5.65*t, 4)]

plan['libraryEntry'] = {
    'landing': rings(geo.box(-97.65, -89.4, -79.35, -87.4))[0],
    'stairs': [[library_edge(side, i*.5/5.65) for side in (-1,1)] for i in range(5)],
    'ramps': [[library_edge(side, i/32) for i in range(33)] +
              [library_edge(side, i/32, 2.8) for i in reversed(range(33))] for side in (-1,1)]
}
# Carry the planted verge along the outer curves, then round the two
# pavement corners where the apron opens onto the through lane.
west,east = [r[len(r)//2:] for r in plan['libraryEntry']['ramps']]
def corner(start, side):
    x,z = start
    radius = -79.4-z
    return [(x+side*radius*(1-math.cos(i*math.pi/24)),z+radius*math.sin(i*math.pi/24))
            for i in range(1,13)]
drive = geo.Polygon(west+east[::-1]+corner(east[0],1)+corner(west[0],-1)[::-1]).intersection(forecourt)
walk = sidewalk.intersection(forecourt).difference(drive.union(asphalt))
verge = geo.box(-130,-87,-65,-81.6).difference(drive)
# Quantizing the full avenue mesh can collapse millimetre-level offsets.
# Partition the apron rather than drawing a second paved face under the drive.
plaza_paving = forecourt.difference(union_all([sidewalk, drive, verge]))
for kind,g in [('plaza',plaza_paving),('verge',verge),
               ('libraryWalk',walk),('libraryRoad',asphalt.intersection(forecourt).union(drive))]:
    plan['surface'] += [[kind,*r] for r in polygons(g)]

# Align paired plane trees to the footways, leaving junctions and doors clear.
plan['planes'] = []
for name,width,line in roads:
    if name not in ('光华大道','日月西路','日月东路'):
        continue
    for i in range(5 if name=='光华大道' else 10, int(line.length)-5, 8):
        a,b=line.interpolate(i),line.interpolate(i+.2)
        angle=math.atan2(b.y-a.y,b.x-a.x)
        for side in [-1,1]:
            r=side*(width/2+1.08)
            x,z=round(a.x-r*math.sin(angle),2),round(a.y+r*math.cos(angle),2)
            pt=geo.Point(x,z)
            if pt.distance(asphalt)<.92 or pt.distance(mask)<1.72 or (-64<x<-50 and -167<z<-154):
                continue
            if any(math.hypot(x-p,z-q)<5 for p,q,*_ in plan['planes']):
                continue
            plan['planes'].append([x,z,round(11.25+math.sin(i+x+side)*1.03,2)])

for name,width,line in roads:
    if name=='日月路':
        plan['surface'].append(['gateLine',*rings(geo.box(-40.06,-49,-39.94,-8.7))])
        continue
    for i in range(2,int(line.length)-2,6):
        dash = geo.LineString([line.interpolate(i),line.interpolate(i+2)])
        if asphalt.contains(dash):
            mark = 'libraryMark' if name=='理图南路' and dash.centroid.x< -64 else 'dash'
            plan['surface'] += [[mark,*r] for r in polygons(dash.buffer(.055,cap_style='flat'))]
    if name in ['理图南路','北区通道']:
        continue
    start, spacing = (9,24) if name=='光华大道' else (10,12)
    for i in range(start,int(line.length)-6,spacing):
        a,b = line.interpolate(i),line.interpolate(i+.5)
        angle = math.atan2(b.y-a.y,b.x-a.x)
        for s in [-1,1]:
            radius = s*(width/2+2.5)
            x,z = round(a.x-math.sin(angle)*radius,2),round(a.y+math.cos(angle)*radius,2)
            pt = geo.Point(x,z)
            if -50 < x < -30 and -72 < z < -39:
                continue
            if name in ('日月西路','日月东路') and i>=30 and i//12%2==0:
                continue
            if (-134<x<-60 and -181<z<-78 and name!='光华大道') or (x>62 and x<194 and z<-116):
                continue
            if (58<x<88 and -53<z< -10) or (-376<x< -326 and -495<z< -485):
                continue
            if pt.distance(asphalt)<2 or pt.distance(mask)<2.3:
                continue
            if any(math.hypot(x-a,z-b)<6 for a,b,*_ in plan['trees']+plan['lamps']):
                continue
            if any(math.hypot(x-p,z-q)<2.1 for p,q,*_ in plan['planes']):
                continue
            if name in ('日月西路','日月东路','光华大道') or (i//12+s)%3==0:
                plan['lamps'].append([x,z])
            else:
                plan['trees'].append([x,z,round(6.6+math.sin(i+x),2)])

# Use the same roof profiles and aligned south polygons in the interactive plan.
land = [geo.box(-398,-340,281,0),geo.box(281,-307,490,-13),
        geo.Polygon([(-534,-541),(-453,-669),(-361,-658),(-218,-536),(-253,-351),(-286,-329),(-393,-325)]),
        geo.box(-449,-11,505,14),geo.box(-49,12,-31,80)]
for kind,r,*holes in south['ground']:
    if kind in ['lawn','plaza','road']:
        land.append(geo.Polygon(r,holes))
land.extend(p.buffer(4) for p in shells if p.centroid.y< -340)
land.append(asphalt.buffer(4))
for x,z,angle in [(-56,-111,0),(-56,-129,0),(-20,-111,0),(-20,-129,0),(-47,-120,1),(-28,-120,1),(48,-120,1)]:
    for offset in range(-3,4):
        dx,dz = (0,offset*.78) if angle else (offset*.78,0)
        w,h = (1.3,.215) if angle else (.215,1.3)
        plan['surface'] += [['dash',*r] for r in polygons(geo.box(x+dx-w,z+dz-h,x+dx+w,z+dz+h).intersection(asphalt))]
plan['context'] = south['context']
plan['land'] = polygons(union_all(land).buffer(3).simplify(1))
plan['buildings'] = [rings(p.simplify(.3)) for p in shells if p.area>6] + [[b['ring']] for b in south['buildings']]
# Associate each clickable roof with the same destination as its 3D label.
places = json.loads((pub/'buildings.json').read_text())['buildings']
points = [(b['id'],geo.Point(b['position'][::2])) for b in places if b['category']=='building']
plan['buildingIds'] = []
for ring,*holes in plan['buildings']:
    shape = geo.Polygon(ring,holes)
    dist,identity = min((shape.distance(point),name) for name,point in points)
    plan['buildingIds'].append(identity if dist<7 else None)
plan['roads'] = polygons(asphalt.union(drive)) + [[r,*holes] for kind,r,*holes in south['ground'] if kind=='road']
plan['roads'] += polygons(approach)
plan['roads'] += [[list(geo.box(-449,-5,505,13).exterior.coords)]]
plan['green'] = [[r,*holes] for kind,r,*holes in south['ground'] if kind in ['court','field']]
plan['green'] += polygons(lawn.simplify(.45)) + polygons(verge)
for bounds in [(-319,-160,-285,-97),(-304,-93.6,-276,-73),(-278,-127,-227,-96),(65,-203,189,-126),(-8,-51,49,-12)]:
    plan['green'].append(rings(geo.box(*bounds)))
# The water narrows at the footbridge. Use the same contours in WebGL and SVG.
pond = geo.Polygon([(-218,-35),(-215,-36.8),(-210,-36),(-208,-33),(-211,-30),
                    (-211,-28),(-208,-26),(-207,-23),(-211,-20.5),(-216,-21),
                    (-219,-23),(-219.3,-25),(-217,-28),(-217,-30),(-220,-32)])
garden = geo.box(-249,-42.45,-194,-12)
lanes = [
    (1.9,[(-249,-31),(-241,-34),(-233,-34),(-229,-35),(-224,-33),(-220,-29),(-218,-29)]),
    (1.9,[(-210,-29),(-206,-29),(-201,-25),(-194,-25)]),
    (1.8,[(-229,-35),(-228,-39),(-228,-42.5)]),
    (1.6,[(-241,-34),(-237,-25),(-230,-22),(-222,-22),(-219,-19),(-211,-18),
          (-204,-19),(-201,-25)]),
    (1.6,[(-224,-33),(-223,-26),(-222,-22)]),
    (1.7,[(-224,-33),(-220,-38.5),(-214,-39),(-207,-38),(-201,-35),(-201,-25)])]
walks = union_all([geo.LineString(line).buffer(w/2,quad_segs=3) for w,line in lanes])
access = union_all([geo.box(-264,-51,-254,-6),geo.LineString([(-259,-30),(-254,-29),(-249,-31)]).buffer(2)])
# An asphalt lane serves the new museum. The old museum faces the lawn
# across a transverse path, with no paved north-south cut through the grass.
court = union_all([geo.box(-342.2,-137,-337.12,-78),geo.box(-344,-119.81,-337.12,-108.19)])
museum = union_all([geo.box(-343.5,-149,-338,-75),
                    geo.box(-341,-74,-303,-70),geo.box(-342,-80,-337,-72),
                    geo.box(-303,-73,-277,-68.32)]).difference(court)
alumni_lawn = geo.box(-304,-93.6,-276,-73)
plan['garden'] = dict(pond=rings(pond)[0],grass=rings(garden.difference(pond)),
                      walks=polygons(walks),access=polygons(access),museum=polygons(museum),
                      court=polygons(court),alumniLawn=polygons(alumni_lawn))
plan['green'] += [rings(garden)]
plan['water'] = [rings(pond)]
# In the original plan the smaller pool is northwest of the larger one.
# Cut the low basin against the high rim so the water surfaces never overlap.
moon = geo.Point(-42.08,-242.7).buffer(2.81,quad_segs=16)
sun = geo.Point(-38.78,-240.18).buffer(3.64,quad_segs=20)
basins = [moon.difference(sun),sun]
waters = [moon.buffer(-.34).difference(sun),sun.buffer(-.4)]
court = moon.union(sun).buffer(1.48,quad_segs=6)
approach = geo.box(-41.75,-238,-38.25,-217)
lane = union_all([geo.box(-50.8,-251,-48.2,-216),geo.box(-31.8,-251,-29.2,-216),
                  geo.box(-78,-251,-1,-247.6),geo.box(-78,-218,-1,-215),
                  geo.box(-49,-243.6,-31,-241.1),court,approach])
lawn = geo.box(-78,-251,-1,-215).difference(lane)
plan['sundial'] = dict(centre=[-40,-235.9],lawn=polygons(lawn),paths=polygons(lane.difference(moon.union(sun))),
                       basins=[rings(p)[0] for p in basins],water=[rings(p)[0] for p in waters])
plan['green'] += polygons(lawn)
plan['roads'] += plan['sundial']['paths']
# East-gate lawn between the Guanghua podium and the front of Danyuan.
dining = union_all([geo.box(206,-268,251,-260.8),geo.box(202,-261,256,-255.6),
                    geo.box(202,-256,205.8,-196),geo.box(205,-199.2,256,-196)])
plan['dining'] = dict(paths=polygons(dining),lawn=polygons(geo.box(205.8,-255.6,251,-199.2)))
plan['roads'] += plan['dining']['paths']
plan['green'] += plan['dining']['lawn']

plan['roads'] += polygons(walks) + polygons(access) + polygons(museum.union(court)) + [rings(geo.box(-218,-30,-210,-28))]
plan['buildings'].append(rings(geo.box(-264.7,-42.55,-253.7,-40.65)))
plan['buildingIds'].append('41')
(pub/'campus-plan.json').write_text(json.dumps(plan,ensure_ascii=False,separators=(',',':'))+'\n')
print(len(plan['buildings']),'map polygons,',len(plan['trees']),'trees,',len(plan['planes']),'plane trees,',len(plan['lamps']),'lamps')
