"""Courtyard geometry from 二三教之间.mp4, 7–65s; metric locations estimated.
All in teaching3 local Blender coordinates. Building2 north face maps to y=-29.
The north staircase is part of teaching2, never duplicated here.
"""
import math
import bpy


def build(H):
    g,M,box,rod=H.g,H.M,H.box,H.rod
    # Fine joints come from an embedded metre-scaled map, not enormous paving blocks.
    box('Terrain paving exterior grey',4.32,-1,-.035,82,56,.10,M.get('walk_paving',M['paving']))
    box('Terrain paving court red grid',2.32,-14.9,.019,47.84,28.2,.008,M.get('court_paving',M['paving']))
    def outline(cx,cy,rx,ry,phase=0):
        return [(cx+rx*(1+.10*math.sin(3*a+phase))*math.cos(a),cy+ry*(1+.08*math.cos(2*a+phase))*math.sin(a)) for a in [i*math.tau/96 for i in range(96)]]
    def island(name,points,stone_edge=False):
        H.footprint_slab('Terrain '+name+' soil',points,.10,.12,M['lawn'])
        for i,(a,b) in enumerate(zip(points,points[1:]+points[:1])):
            if stone_edge:
                if i%2==0:g.rock('Terrain sculpture irregular border stones',(a[0]+b[0])/2,(a[1]+b[1])/2,.20,(.32,.24,.23),M['stone'])
            else:
                length=math.dist(a,b);angle=math.atan2(b[1]-a[1],b[0]-a[0])
                box('Terrain curved garden brick curb',(a[0]+b[0])/2,(a[1]+b[1])/2,.17,length+.015,.20,.24,M['pink'],angle)
                box('Terrain curved garden coping',(a[0]+b[0])/2,(a[1]+b[1])/2,.30,length+.02,.24,.045,M['pink'],angle)
    island('sculpture island',outline(6,-10,5.9,3.7,.3),True)
    island('west cedar garden',outline(-12,-20,5.15,6.0,1.2))
    box('Sculpture granite pedestal',6,-10,.82,.86,.82,1.45,M['stone'])
    box('Sculpture pedestal foot',6,-10,.16,1.15,1.1,.25,M['stone'])
    # The old complete sphere omitted the fruit opening and internal kernels.
    from shuoguo_sculpture import build as build_shuoguo
    build_shuoguo()
    def shrub(x,y,rx,ry,h,greens,n):
        # Fine leaves on the outer shell; old 32cm leaves looked like paper shards.
        for i in range(int(n*1.7)):
            a=g.R.random()*math.tau;t=g.R.random();rad=math.sqrt(1-t*t)
            g.leaf('shrubs courtyard fine leaves',x+rx*rad*math.cos(a),y+ry*rad*math.sin(a),.12+h*t,g.R.uniform(.045,.075),g.R.choice(greens))
    # Dense low hedge around a higher central planting, as seen at 32.95s.
    for i in range(17):
        a=i*math.tau/17;x=6+4.15*math.cos(a);y=-10+2.25*math.sin(a)
        g.rock('shrubs courtyard hedge core',x,y,.50,(.76,.50,.35),M['greens'][1])
        shrub(x,y,1.03,.72,1.10,M['greens'],850)
    for x,y in [(4.3,-10),(7.8,-10.3)]:shrub(x,y,.9,.7,1.25,M['greens'],300)
    for x,y,rx,ry,hh in [(-13,-16,2.0,1.8,1.65),(-10.0,-21,2.2,1.5,1.15),(-13.5,-24,1.5,1.1,.8)]:
        g.rock('shrubs west garden core',x,y,hh*.43,(rx*.72,ry*.72,hh*.33),M['greens'][0]);shrub(x,y,rx,ry,hh,M['greens'],600)
    g.tree(-11.7,-20.4,10.5,'cedar',M['bark'],M['greens'])
    # Narrow planted edge against building2; leave a gap at its courtyard door.
    for lo,hi in [(-12.3,3.09),(6.91,26.44)]:
        box('Terrain second north planted strip',(lo+hi)/2,-27.8,.10,hi-lo,1.85,.14,M['lawn'])
        box('Terrain second north strip curb',(lo+hi)/2,-26.83,.17,hi-lo,.18,.22,M['pink'])
    for x in [-9.8,-4.5,1,10,15]:g.tree(x,-27.7,6.1,'palm',M['bark'],M['greens'])
    # North door x=5.4 in teaching2 -> x=5.0 here; approximate registered approach.
    box('Terrain second north entry path',5.0,-28.55,.085,3.82,2.1,.07,M.get('walk_paving',M['paving']))
    H.mesh('Terrain second north entry path slope',[(x,y,z) for y,z in [(-27.5,.12),(-25.6,.023),(-27.5,.01),(-25.6,-.04)] for x in [3.09,6.91]],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],M.get('walk_paving',M['paving']))
    # Yellow lines mark parking edges. No line cuts through an island.
    for x,y,w,d in [(-2.5,-17,.075,21),(14,-8,.075,13),(5,-25.7,28,.075),(-12,-2.5,15,.075)]:
        box('Terrain yellow parking limit',x,y,.023,w,d,.009,M['yellow'])
    # Small service kiosk at east end of the western annex: camera passes its
    # green awning at 32–42s. Exact extent remains an estimate; no invented signage.
    H.wall_with_openings('Courtyard kiosk east wall',-2.45,2.45,0,2.9,0,.16,[(.1,1.83,3.30,1.42)],M['ivory'])
    H.transform_buffers('Courtyard kiosk east wall',lambda v:(-2.10-v[1],-7.7+v[0],v[2]))
    box('Courtyard kiosk west wall',-4.95,-7.7,1.45,.16,5.0,2.9,M['ivory'])
    box('Courtyard kiosk north wall',-3.5,-5.2,1.45,2.9,.16,2.9,M['ivory'])
    box('Courtyard kiosk south wall',-3.5,-10.2,1.45,2.9,.16,2.9,M['ivory'])
    box('Courtyard kiosk roof',-3.5,-7.7,2.98,3.15,5.2,.20,M['white'])
    # Recessed counter and service shutters on east face.
    box('Courtyard kiosk counter',-1.78,-7.6,.94,.65,3.25,.12,M['stone'])
    box('Courtyard kiosk service dark reveal',-2.25,-7.6,1.83,.06,3.30,1.42,M['dark'])
    for y in [-9.25,-7.6,-5.95]:box('Courtyard kiosk service mullion',-1.94,y,1.83,.10,.06,1.45,M['frame'])
    green=H.material('Courtyard faded green canvas',(.07,.20,.14),.95)
    H.mesh('Courtyard kiosk sloping awning',[(-2.2,-10.1,2.82),(-.40,-10.1,2.38),(-.40,-5.3,2.38),(-2.2,-5.3,2.82)],[(0,1,2,3)],green)
    box('Courtyard kiosk awning valance',-.40,-7.7,2.28,.035,4.8,.22,green)
    for y in [-9.95,-7.7,-5.45]:rod('Courtyard kiosk awning bracket',(-2.05,y,2.0),(-.45,y,2.39),.018,M['metal'])
    # Low movable service furniture represented without people or package decals.
    for y in [-9.6,-6.2]:
        box('Courtyard kiosk service cabinet',-1.30,y,.55,.68,.60,1.05,M['white'])
        for z in [.24,.52,.80]:box('Courtyard kiosk shelf',-.94,y,z,.06,.56,.035,M['stone'])
    # Sparse parked bikes preserve the walking corridor; count is contextual.
    for x in [-19,-17.7,-16.4,-15.1,-13.8,-12.5,-11.2,-1.5,0,1.5]:H.bike(x,-2.05,.55)
    for i in range(6):H.bike(12.8,-4.0-i*1.3,1.5)
    for i in range(8):
        if i not in (4,5,6):H.bike(-15+i*1.5,-25.8,.8)
    for x in [-17,14]:H.plane_tree(x,15.5,11)

    # 20261123: estimated west garden registration follows the wider low wing.
    # Translate the whole garden coherently; original relative planting stays.
    for key,(verts,faces) in list(H.g.B.items()):
        name=key[0]
        whole=name.startswith(('Terrain west cedar garden','Terrain curved garden','shrubs west garden','vegetation cedar'))
        leaves=name=='shrubs courtyard fine leaves'
        if whole or leaves:
            H.g.B[key]=([(x+5.4,y+1.4,z) if whole or x<0 else (x,y,z) for x,y,z in verts],faces)

    # Video 30–40s puts the shop west of the third-building gallery entrance.
    # Estimated registration: leave a passage behind it to the west-wing door.
    H.transform_buffers('Courtyard kiosk',lambda v:(v[0]-7.5,v[1],v[2]))

    from courtyard_planting_detail import refine
    refine(H)

    from east_courtyard_bed import build as build_east_bed
    build_east_bed(H)
