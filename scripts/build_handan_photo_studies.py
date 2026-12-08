"""Independent November photo studies; never writes campus runtime assets.

blender -b -t 8 --python scripts/build_handan_photo_studies.py -- --model all
Use --draft for quicker review renders, --no-render for geometry/export only.
All dimensions are estimated. Source photos are references, not texture maps.
"""
import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_scene_common as g

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'field-review/handan-photo-study-2026-11-03'
R = random.Random(1103)
M = {}
box, rod, mesh = g.box, g.rod, g.mesh
VIEWS = {
    'library': [('front', (3, -38, 8), (0, 0, 4.4), 43),
                ('street', (-35, -29, 12), (0, 0, 4), 42),
                ('detail', (9, -19, 5), (1, 0, 4.2), 42),
                ('courtyard', (58, 70, 57), (0, 19, 4), 42)],
    'teaching2': [('front', (-26, -42, 12), (3, 0, 4.8), 40),
                  ('entry', (-45, 14, 7), (-21.6, 7.5, 4.8), 44),
                  ('overview', (50, 58, 44), (1, 12, 5), 43),
                  ('east-stair', (49.2, 16, 8), (29.2, 4.7, 4.1), 45),
                  ('west-stair', (-4, 43, 7), (-16.2, 32, 2.9), 43),
                  ('south-entry', (15.2, -15, 4.1), (12.6, 0, 2.3), 48),
                  ('north-entry', (9, 24, 4.0), (5.4, 9.45, 2.5), 46),
                  ('brick-detail', (7.3, -3, 4.6), (7.2, 0, 4.5), 52)],
    'teaching3': [('courtyard', (-31, -43, 19), (1, -1, 5), 39),
                  ('gallery', (-30, -8, 5), (-6, 0, 6.7), 35),
                  ('street', (21, 39, 10), (1, 10, 5.2), 43),
                  ('sculpture', (10, -18, 4.5), (6, -10, 1.8), 47)]
}


def material(name, color, rough=.72, metallic=0):
    m = g.mat(name, color, rough)
    m.node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value = metallic
    return m


def brick_material():
    """Original baked running bond: 8 x 8 bricks / 2.08 x .68 metres."""
    m = material('Handan warm weathered red brick', (.48, .22, .145))
    m['uv_scale'] = 1.0
    m['brick_metres'] = [2.08, .68]
    rng = np.random.default_rng(1103)
    w, h = 1024, 512
    yy, xx = np.mgrid[:h, :w]
    row = yy // 64
    sx = (xx + (row % 2) * 64) % 128
    sy = yy % 64
    joint = (sx < 5) | (sy < 5)
    colors = rng.uniform(.85, 1.12, (8, 9))
    factor = colors[row, (xx + (row % 2) * 64) // 128]
    noise = rng.normal(0, .015, (h, w))
    rgb = np.array([.61, .355, .265])[None, None, :] * factor[:, :, None]
    rgb += noise[:, :, None]
    rgb[joint] = np.array([.40, .365, .31]) + noise[joint, None]
    pixels = np.ones((h, w, 4), dtype=np.float32)
    pixels[:, :, :3] = np.clip(rgb, 0, 1)
    im = bpy.data.images.new('Original running bond 2080x680mm', width=w, height=h)
    im.pixels.foreach_set(pixels.ravel()); im.pack()
    tex = m.node_tree.nodes.new('ShaderNodeTexImage'); tex.image = im
    p = m.node_tree.nodes.get('Principled BSDF')
    m.node_tree.links.new(tex.outputs['Color'], p.inputs['Base Color'])
    bump = m.node_tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .28
    bump.inputs['Distance'].default_value = .025
    m.node_tree.links.new(tex.outputs['Color'], bump.inputs['Height'])
    m.node_tree.links.new(bump.outputs['Normal'], p.inputs['Normal'])
    return m


def palette():
    M.clear()
    M.update(brick=brick_material(), ivory=material('Warm ivory plaster', (.66, .66, .57)),
             white=material('Pale stone lintels', (.72, .73, .68)),
             stone=material('Grey granite', (.36, .39, .37)),
             dark=material('Recess shadow', (.026, .035, .034)),
             frame=material('Oxidized bronze window frame', (.105, .12, .105), .35, .45),
             bronze=material('Entrance brushed brass', (.36, .27, .125), .32, .75),
             gold=material('Raised gold lettering', (.64, .43, .13), .28, .72),
             metal=material('Stainless steel', (.52, .56, .54), .25, .8),
             black=material('Painted black steel', (.035, .04, .036), .45),
             roof=material('Roof waterproofing', (.25, .28, .27)),
             mortar=material('Paving joints', (.18, .20, .17)),
             paving=material('Warm grey paving', (.50, .51, .43)),
             pink=material('Red courtyard paving', (.43, .27, .22)),
             lawn=material('Lawn', (.19, .255, .09)),
             bark=material('Plane tree bark', (.22, .20, .14)),
             road=material('Asphalt', (.16, .18, .18)),
             yellow=material('Pedestrian guide paint', (.62, .44, .10)))
    M['glass'] = [material('Blue grey glass '+str(i), c, .16, .50) for i, c in enumerate([
        (.035, .075, .09), (.055, .11, .14), (.08, .13, .16), (.025, .05, .065)])]
    M['curtain'] = material('Pale blue curtains', (.39, .49, .48), .95)
    M['greens'] = [material('Foliage '+str(i), c) for i, c in enumerate([
        (.08, .17, .035), (.13, .235, .055), (.20, .29, .08), (.09, .20, .10)])]
    M['autumn'] = [material('Ginkgo leaves '+str(i), c) for i, c in enumerate([
        (.54, .37, .045), (.67, .50, .08), (.36, .31, .05), (.42, .40, .075)])]


def text(body, pos, size=.5, mat=None, angle=0, spaced=False):
    cu = bpy.data.curves.new('Raised building name', 'FONT')
    cu.body = ' '.join(body) if spaced else body
    # TTC CJK em includes generous ascender space: calibrate actual visible glyph height.
    cu.size = size * 1.65; cu.align_x = 'CENTER'; cu.extrude = .012; cu.bevel_depth = .002
    candidates = ['/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc',
                  '/System/Library/Fonts/Supplemental/Songti.ttc',
                  'C:/Windows/Fonts/simsun.ttc']
    path = next((p for p in candidates if Path(p).exists()), None)
    if path is None:
        raise RuntimeError('A CJK font is required; refusing to export missing-glyph signs')
    cu.font = bpy.data.fonts.load(path)
    ob = bpy.data.objects.new('Sign '+body, cu); bpy.context.collection.objects.link(ob)
    ob.location = pos; ob.rotation_euler = (math.pi/2, 0, angle)
    cu.materials.append(mat or M['gold'])
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.convert(target='MESH')
    ob.select_set(False)
    return ob


def window(x, y, z, w, h, cols=3, transom=.7, frame=None, curtains=False, name='Window', open_pane=None, sill=True):
    """Faces -Y; real reveal, individually colored panes and recessed frame."""
    frame = frame or M['frame']
    box(name+' dark inner reveal', x, y+.18, z, w+.12, .08, h+.12, M['dark'])
    if sill:box(name+' sill', x, y-.07, z-h/2-.06, w+.28, .45, .12, M['white'])
    for i in range(cols):
        cx = x-w/2+(i+.5)*w/cols
        # Smaller upper lights keep facade proportions legible at a distance.
        for j, (lo, hi) in enumerate([(-h/2, h/2-transom), (h/2-transom, h/2)]):
            if i == open_pane and j == 0:
                continue
            box(name+' glass', cx, y+.055, z+(lo+hi)/2, w/cols-.055, .045, hi-lo-.045,
                M['glass'][(i+int(abs(x)*3)+j)%4])
        if curtains and i%3 != 1:
            for k in range(8):
                box(name+' curtain pleats', cx-w/cols*.34+k*w/cols*.085, y+.022,
                    z-.4, w/cols*.08, .015, h*.55, M['curtain'])
    for i in range(cols+1):
        box(name+' vertical frames', x-w/2+i*w/cols, y-.02, z, .065, .13, h+.1, frame)
    for zz in [z-h/2, z+h/2-transom, z+h/2]:
        box(name+' transoms', x, y-.024, zz, w+.10, .14, .065, frame)


def bay(x, y, z, pitch, floor_h, w, h, wall=None, curtains=False, name='Facade'):
    wall = wall or M['brick']
    # The aperture is absent from the masonry, rather than glass pasted onto a solid wall.
    for s in [-1, 1]:
        box(name+' jamb', x+s*(pitch+w)/4, y+.18, z, (pitch-w)/2, .5, floor_h, wall)
    lower = (floor_h-h)/2
    for s in [-1, 1]:
        box(name+' sill and lintel wall', x, y+.18, z+s*(floor_h+h)/4, w, .5, lower, wall)
    window(x, y-.04, z, w, h, curtains=curtains, name=name+' window')


def wall_with_openings(name, x0, x1, z0, z1, y, depth, openings, mat):
    """Build actual masonry around rectangular apertures in a local -Y facade.

    Each opening is (center_x, center_z, width, height). The same split geometry
    supports windows and ground-level doors without painting glass over a wall.
    """
    xs=sorted({x0,x1,*[max(x0,min(x1,x+s*w/2)) for x,z,w,h in openings for s in [-1,1]]})
    zs=sorted({z0,z1,*[max(z0,min(z1,z+s*h/2)) for x,z,w,h in openings for s in [-1,1]]})
    for a,b in zip(xs,xs[1:]):
        for c,d in zip(zs,zs[1:]):
            x,z=(a+b)/2,(c+d)/2
            if any(abs(x-cx)<w/2 and abs(z-cz)<h/2 for cx,cz,w,h in openings):continue
            if b-a>1e-6 and d-c>1e-6:box(name,x,y,z,b-a,depth,d-c,mat)


def footprint_slab(name, outline, z, thickness, mat):
    n=len(outline)
    verts=[(x,y,zz) for zz in [z-thickness/2,z+thickness/2] for x,y in outline]
    faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    mesh(name,verts,faces,mat)


def footprint_roof(name, outline, z):
    footprint_slab(name+' roof slab',outline,z,.22,M['white'])
    footprint_slab(name+' roof membrane',outline,z+.12,.025,M['stone'])
    for a,b in zip(outline,outline[1:]+outline[:1]):
        length=math.hypot(b[0]-a[0],b[1]-a[1]);angle=math.atan2(b[1]-a[1],b[0]-a[0])
        x,y=(a[0]+b[0])/2,(a[1]+b[1])/2
        box(name+' perimeter parapet',x,y,z+.26,length,.16,.30,M['brick'],angle)
        box(name+' perimeter coping',x,y,z+.43,length+.04,.24,.06,M['white'],angle)


def downpipe(x, y, h):
    rod('Architecture rainwater pipe', (x,y,.3), (x,y,h), .047, M['white'], n=10)
    for z in np.arange(.8,h,2.3):
        box('Architecture pipe clip',x,y-.02,float(z),.14,.11,.045,M['metal'])


def aircon(x, y, z):
    box('Furniture air conditioner', x,y,z,.90,.42,.63,M['ivory'])
    for i in range(7):
        box('Furniture condenser louvers',x-.25,y-.225,z-.23+i*.075,.25,.035,.02,M['stone'])
    for i in range(40):
        a=i*math.tau/40;b=(i+1)*math.tau/40
        rod('Furniture fan ring',(x+.16+.23*math.cos(a),y-.24,z+.23*math.sin(a)),
            (x+.16+.23*math.cos(b),y-.24,z+.23*math.sin(b)),.014,M['stone'],n=5)
    for t in np.arange(-.20,.21,.055):
        hh=math.sqrt(.23**2-t*t)
        rod('Furniture fan grille',(x+.16+t,y-.255,z-hh),(x+.16+t,y-.255,z+hh),.008,M['stone'],n=4)
    for dx in [-.32,.32]:box('Furniture condenser bracket',x+dx,y+.03,z-.39,.035,.65,.045,M['metal'])


def plane_tree(x, y, h=11, autumn=False):
    """Visible forked trunk/branches with clusters of individual leaves."""
    greens=M['autumn'] if autumn else M['greens']
    rod('Vegetation trunk',(x,y,0),(x+.25,y,h*.43),.30,M['bark'],.19,n=12)
    for i in range(6):
        a=i*2.399+.4
        p=Vector((x+.25,y,h*.39))
        q=Vector((x+2.7*math.cos(a),y+2.7*math.sin(a),h*R.uniform(.72,.90)))
        rod('Vegetation main branches',p,q,.16,M['bark'],.065,n=9)
        for j in range(4):
            a2=a+(j-1.5)*.5
            t=q+Vector((1.6*math.cos(a2),1.6*math.sin(a2),R.uniform(.4,1.7)))
            rod('Vegetation fine branches',q,t,.055,M['bark'],.014,n=6)
            for k in range(130):
                az=R.random()*math.tau; r=R.random()**.5*1.45
                g.leaf('Vegetation leaves',t.x+r*math.cos(az),t.y+r*math.sin(az),
                       t.z+R.uniform(-.7,.7),R.uniform(.12,.25),R.choice(greens),.55)
    # Shallow tree grate at pavement level.
    for i in range(12):
        a=i*math.tau/12
        rod('Furniture tree grate',(x+.36*math.cos(a),y+.36*math.sin(a),.07),
            (x+.75*math.cos(a),y+.75*math.sin(a),.07),.012,M['black'],n=4)


def bike(x,y,angle=0):
    def p(a,b,c):return (x+a*math.cos(angle)-b*math.sin(angle),y+a*math.sin(angle)+b*math.cos(angle),c)
    for wx in [-.62,.62]:
        for i in range(28):
            a=i*math.tau/28;b=(i+1)*math.tau/28
            rod('Furniture bicycle tyres',p(wx+.33*math.cos(a),0,.36+.33*math.sin(a)),
                p(wx+.33*math.cos(b),0,.36+.33*math.sin(b)),.023,M['black'],n=5)
        for i in range(10):
            a=i*math.tau/10
            rod('Furniture bicycle spokes',p(wx,0,.36),p(wx+.31*math.cos(a),0,.36+.31*math.sin(a)),.004,M['metal'],n=3)
    pts=[(-.62,0,.36),(-.22,0,.84),(0,0,.37),(.40,0,.88),(.62,0,.36)]
    for i,j in [(0,1),(1,2),(2,0),(1,3),(3,2),(3,4)]:rod('Furniture bicycle frame',p(*pts[i]),p(*pts[j]),.018,M['metal'],n=6)
    rod('Furniture bicycle saddle post',p(-.22,0,.84),p(-.24,0,1.02),.02,M['metal'])
    box('Furniture bicycle saddle',*p(-.24,0,1.04),.25,.13,.05,M['black'],angle)
    rod('Furniture bicycle handle stem',p(.40,0,.88),p(.37,0,1.12),.02,M['metal'])
    rod('Furniture bicycle handlebar',p(.37,-.21,1.12),p(.37,.21,1.12),.018,M['black'])


def paved_ground(width=66, depth=38, y=-10, courtyard=False):
    box('Terrain foundation',0,y,-.16,width,depth,.28,M['mortar'])
    step=.55 if courtyard else .8
    for i in range(int(width/step)):
        for j in range(int(depth/step)):
            x=-width/2+(i+.5)*step; yy=y-depth/2+(j+.5)*step
            c=M['pink'] if courtyard and (i%8==0 or j%8==0) else M['paving']
            half=(step-.012)/2
            mesh('Terrain paving',[(x-half,yy-half,.0185),(x+half,yy-half,.0185),
                                  (x+half,yy+half,.0185),(x-half,yy+half,.0185)],[(0,1,2,3)],c)


def flat_roof(w,d,cx=0,cy=5,h=14):
    box('Architecture roof slab',cx,cy,h,w+.55,d+.55,.22,M['white'])
    box('Architecture roof membrane',cx,cy,h+.16,w,d,.08,M['roof'])
    for yy in [cy-d/2,cy+d/2]:box('Architecture parapet',cx,yy,h+.39,w,.20,.48,M['brick'])
    for xx in [cx-w/2,cx+w/2]:box('Architecture parapet',xx,cy,h+.39,.20,d,.48,M['brick'])
    for yy in [cy-d/2,cy+d/2]:box('Architecture coping',cx,yy,h+.65,w+.12,.30,.065,M['white'])


def library():
    # Straight two-storey south frontage; E-plan wings and stacks extend behind it.
    w=52; height=10.2; y=0
    bays=[(-22,3.1),(-17.2,3.1),(-12.4,3.1),(-1.8,3.25),(2.0,3.25),(5.8,3.25),
          (15.2,3.1),(20.4,3.1)]
    cursor=-w/2
    for x,ww in bays:
        lo=x-ww/2;hi=x+ww/2
        box('Library deep brick pier',(cursor+lo)/2,.22,height/2,lo-cursor,.68,height,M['brick'])
        cursor=hi
        box('Library brick parapet',x,.22,9.65,ww,.68,1.1,M['brick'])
        box('Library pale window apron',x,.17,4.0,ww,.45,1.28,M['ivory'])
        box('Library apron lower moulding',x,-.10,3.33,ww+.10,.18,.09,M['stone'])
        window(x,.12,6.72,ww,4.08,cols=4,transom=1.36,curtains=True,name='Library high window')
        if -2<x<6:
            window(x,.12,1.91,ww,2.82,cols=2,transom=.62,frame=M['bronze'],name='Library bronze door',open_pane=1 if x==2 else None)
            box('Library shallow entry hood',x,-.18,3.43,ww+.20,.9,.14,M['white'])
            for dx in [-.12,.12]:rod('Library door pull',(x+dx,-.15,1.12),(x+dx,-.15,1.66),.018,M['bronze'])
        else:
            box('Library limestone plinth',x,.10,.42,ww,.55,.84,M['ivory'])
            window(x,.12,2.05,ww,2.40,cols=4,transom=.7,name='Library lower window')
    box('Library end pier',(cursor+w/2)/2,.22,height/2,w/2-cursor,.68,height,M['brick'])
    # East/west south-end photos show tall upper openings and lower windows.
    # These walls were previously solid despite visible evidence on both sides.
    for side in [-1,1]:
        prefix='Library main '+('east' if side>0 else 'west')+' field end'
        openings=[]
        for u in [-4,0,4]:
            for z,ww,hh in [(2.05,2.75,2.40),(6.72,2.75,4.08)]:
                openings.append((u,z,ww,hh))
                window(u,-.04,z,ww,hh,cols=4,transom=.7 if z<3 else 1.36,name=prefix+' window')
            box(prefix+' pale apron',u,-.10,4.0,2.75,.16,1.28,M['ivory'])
        wall_with_openings(prefix+' perforated masonry',-6,6,0,height,.18,.38,openings,M['brick'])
        box(prefix+' pale plinth',0,-.10,.42,12,.15,.84,M['ivory'])
        box(prefix+' projecting lintel',0,-.20,8.96,12,.65,.16,M['white'])
        transform_buffers(prefix,lambda v,s=side:(s*(26-v[1]),6+s*v[0],v[2]))

    # Only the two court-facing spans are exterior walls. The former solid
    # 52 m rear wall sealed all three wing connections and sat behind windows.
    prefix='Library main court face'
    for lo,hi in [(-19,-4),(4,19)]:
        openings=[]
        for x in [lo+2.5,lo+7.5,lo+12.5]:
            for row in [0,1]:
                # Positive local x becomes the WEST court, whose rainwalk
                # follows this SOUTH wall (user orientation correction 2026-11-27).
                door=row==0 and lo<0 and abs(x)==11.5
                z,ww,hh=(1.72,2.1,3.0) if door else ((1.8,3.1,1.55) if row==0 and lo>0 else (2.4+row*4.4,3.1,2.6))
                openings.append((x,z,ww,hh))
                window(x,-12.2,z,ww,hh,cols=2 if door else 3,transom=.6,name=prefix+(' courtyard entrance' if door else ' window'),sill=not door)
        wall_with_openings(prefix+' perforated masonry',lo,hi,0,height,-11.9,.35,openings,M['brick'])
        wall_with_openings(prefix+' court plinth',lo,hi,0,.80,-12.15,.12,openings,M['ivory'])
    transform_buffers(prefix,lambda v:(-v[0],-v[1],v[2]))
    for z in [.1,4.5]:box('Library main connected floor',0,6,z,w,12,.20,M['stone'])
    flat_roof(w,12,0,6,10.2)
    # Fudan university newspaper 2015-09-23, page 6 explicitly calls this an E plan.
    # The campus map shows west/east returns plus a central stem to the north stacks.
    def library_block(name,cx,cy,bw,bd,bh,levels):
        for side,angle,length,front_y in [('south',0,bw,-bd/2),('north',math.pi,bw,-bd/2),
                                         ('west',-math.pi/2,bd,-bw/2),('east',math.pi/2,bd,-bw/2)]:
            prefix='Library '+name+' '+side
            stacks=name=='north book stacks'
            # Attached wings are open to the main bar, and the neck is open
            # at both ends. Do not cap these connections with exterior walls.
            if side=='south' and name in ['west reading wing','east reading wing','central stem']:continue
            if name=='north connector' and side in ['south','north']:continue
            count=max(2,round(length/(2.8 if stacks else 4.0)));pitch=length/count;fh=bh/levels
            if name=='central stem' and side=='north':
                wall_with_openings(prefix+' connector shoulders',-4,4,0,bh,front_y+.18,.5,[(0,bh/2,4.2,bh)],M['brick'])
                transform_buffers(prefix,lambda v,a=angle:(cx+v[0]*math.cos(a)-v[1]*math.sin(a),cy+v[0]*math.sin(a)+v[1]*math.cos(a),v[2]))
                continue
            if name=='central stem' and side in ['west','east']:
                # The low, wide ground windows leave space for the covered
                # passage. Generic full-height windows crossed its roof line.
                openings=[]
                for u in [-4,0,4]:
                    for z,ww,hh in [(1.80,2.8,1.55),(6.75,2.8,2.65)]:
                        openings.append((u,z,ww,hh));window(u,front_y-.04,z,ww,hh,cols=3,name=prefix+' field window')
                wall_with_openings(prefix+' field masonry',-length/2,length/2,0,bh,front_y+.18,.50,openings,M['brick'])
                box(prefix+' field plinth',0,front_y-.08,.35,length,.14,.70,M['ivory'])
                transform_buffers(prefix,lambda v,a=angle:(cx+v[0]*math.cos(a)-v[1]*math.sin(a),cy+v[0]*math.sin(a)+v[1]*math.cos(a),v[2]))
                continue
            if stacks:
                openings=[];short_end=side in ['east','west']
                # Four short-window rows are visible at the ends; they are
                # openings, not evidence of four full occupied storeys.
                for row in range(4 if short_end else levels):
                    for col in range(count):
                        x=-length/2+(col+.5)*pitch
                        if side=='west' and col==0:continue
                        if side=='south' and abs(x)<2.1:continue
                        ww,hh=(.95,.75) if short_end else (pitch*.48,2.4 if row==0 else fh*.77)
                        z=1.8+row*2.7 if short_end else (2.3 if row==0 else (row+.5)*fh)
                        openings.append((x,z,ww,hh));window(x,front_y-.04,z,ww,hh,name=prefix+' opening')
                if side=='south':openings.append((0,4.5,4.2,9.0))
                if side=='west':
                    for row in range(3):
                        z=.1+row*fh+1.25;u=-length/2+pitch/2
                        openings.append((u,z,1.1,2.5))
                        window(u,front_y-.04,z,1.1,2.5,cols=1,transom=.5,name=prefix+' access door',sill=False)
                wall_with_openings(prefix+' continuous masonry',-length/2,length/2,0,bh,front_y+.18,.5,openings,M['brick'])
                wall_with_openings(prefix+' raised plinth',-length/2,length/2,0,1.0,front_y-.08,.14,openings,M['ivory'])
                transform_buffers(prefix,lambda v,a=angle:(cx+v[0]*math.cos(a)-v[1]*math.sin(a),cy+v[0]*math.sin(a)+v[1]*math.cos(a),v[2]))
                continue
            if name=='north connector' and side=='east':
                opening=[(0,1.85,1.45,2.62),(0,6.7,1.6,2.2)]
                wall_with_openings(prefix+' recessed door masonry',-length/2,length/2,0,bh,front_y+.18,.50,opening,M['brick'])
                wall_with_openings(prefix+' recessed door plinth',-length/2,length/2,0,.70,front_y-.08,.12,opening,M['ivory'])
                box(prefix+' recessed door leaf',0,front_y+.08,1.83,1.32,.08,2.58,M['bronze'])
                for dx in [-.82,.82]:box(prefix+' recessed pale jamb',dx,front_y-.10,1.85,.18,.18,2.8,M['ivory'])
                box(prefix+' recessed pale head',0,front_y-.10,3.22,1.82,.18,.16,M['ivory'])
                window(0,front_y-.04,6.7,1.6,2.2,cols=2,name=prefix+' upper window')
                transform_buffers(prefix,lambda v,a=angle:(cx+v[0]*math.cos(a)-v[1]*math.sin(a),cy+v[0]*math.sin(a)+v[1]*math.cos(a),v[2]))
                continue
            if name=='west reading wing' and side=='east':
                udoor=13.15-cy
                openings=[(udoor,1.85,1.20,2.60)]
                for u in [-8.8,-4.4,0,4.4,8.8]:
                    for row in [0,1]:
                        if u==-8.8 and row==0:continue
                        z=2.2+row*4.45;openings.append((u,z,2.8,2.6))
                        window(u,front_y-.04,z,2.8,2.6,cols=3,name=prefix+' court window')
                wall_with_openings(prefix+' entrance masonry',-length/2,length/2,0,bh,front_y+.18,.50,openings,M['brick'])
                wall_with_openings(prefix+' entrance plinth',-length/2,length/2,0,.70,front_y-.08,.12,openings,M['ivory'])
                box(prefix+' passage recessed door',udoor,front_y+.22,1.85,1.08,.07,2.56,M['dark'])
                for dx in [-.69,.69]:box(prefix+' passage pale jamb',udoor+dx,front_y-.20,1.89,.16,.25,2.82,M['white'])
                box(prefix+' passage pale head',udoor,front_y-.20,3.21,1.55,.25,.16,M['white'])
                box(prefix+' passage transom',udoor,front_y+.14,2.94,1.06,.08,.32,M['glass'][1])
                rod(prefix+' passage pull',(udoor-.50,front_y+.12,1.25),(udoor-.50,front_y+.12,1.75),.018,M['metal'])
                transform_buffers(prefix,lambda v,a=angle:(cx+v[0]*math.cos(a)-v[1]*math.sin(a),cy+v[0]*math.sin(a)+v[1]*math.cos(a),v[2]))
                continue
            if name in ['west reading wing','east reading wing'] and side in ['east','west']:
                openings=[(0,1.94,1.85,2.64)]
                for u in [-8.8,-4.4,0,4.4,8.8]:
                    for row in [0,1]:
                        if u==0 and row==0:continue
                        z=2.2+row*4.45;openings.append((u,z,2.8,2.6))
                        window(u,front_y-.04,z,2.8,2.6,cols=3,name=prefix+' court window')
                wall_with_openings(prefix+' entrance masonry',-length/2,length/2,0,bh,front_y+.18,.50,openings,M['brick'])
                wall_with_openings(prefix+' entrance plinth',-length/2,length/2,0,.70,front_y-.08,.12,openings,M['ivory'])
                window(0,front_y-.08,1.94,1.85,2.64,cols=2,frame=M['frame'],name=prefix+' court door',sill=False)
                # Half-round inner hood; outer photos show a shallow flat head.
                inner=(name=='west reading wing' and side=='east') or (name=='east reading wing' and side=='west')
                if not inner:box(prefix+' flat door hood',0,front_y-.22,3.45,2.25,.75,.14,M['stone'])
                for j in range(20 if inner else 0):
                    u0=-1.12+j*2.24/20;u1=-1.12+(j+1)*2.24/20
                    z0=3.45+.38*math.sqrt(max(0,1-(u0/1.12)**2));z1=3.45+.38*math.sqrt(max(0,1-(u1/1.12)**2))
                    rod(prefix+' arched hood',(u0,front_y-.30,z0),(u1,front_y-.30,z1),.028,M['frame'])
                transform_buffers(prefix,lambda v,a=angle:(cx+v[0]*math.cos(a)-v[1]*math.sin(a),cy+v[0]*math.sin(a)+v[1]*math.cos(a),v[2]))
                continue
            for row in range(levels):
                for col in range(count):
                    # November north walk: narrow bays on long walls, small
                    # horizontal openings at the end; heights remain estimated.
                    ww=pitch*.48 if stacks else pitch*.70
                    wh=fh*.77 if stacks else fh*.61
                    if stacks and side in ['east','west']:ww=.95;wh=.75
                    bay(-length/2+(col+.5)*pitch,front_y,(row+.5)*fh,pitch,fh,
                        ww,wh,M['brick'],name=prefix)
            plinth_openings=[]
            wall_with_openings(prefix+' continuous plinth',-length/2,length/2,0,.70,front_y-.08,.12,plinth_openings,M['ivory'])
            transform_buffers(prefix,lambda v,a=angle:(cx+v[0]*math.cos(a)-v[1]*math.sin(a),
                                                       cy+v[0]*math.sin(a)+v[1]*math.cos(a),v[2]))
        for row in range(levels):box('Library '+name+' floor',cx,cy,.1+row*bh/levels,bw,bd,.20,M['stone'])
        if name not in ['central stem','north connector']:flat_roof(bw,bd,cx,cy,bh)
    library_block('west reading wing',-22.5,23,7,22,9.0,2)
    library_block('east reading wing',22.5,23,7,22,9.0,2)
    library_block('central stem',0,18,8,12,9.0,2)
    library_block('north connector',0,26.25,4.2,4.5,9.0,2)
    library_block('north book stacks',0,33.5,24,10,11.4,3)
    footprint_roof('Library stem and narrow connector',[(-4,12),(4,12),(4,24),(2.1,24),(2.1,28.5),(-2.1,28.5),(-2.1,24),(-4,24)],9)
    # Video 17.05/18.5 s: two projecting access platforms on the west stack end.
    for z in [3.9,7.7]:
        box('Library book stacks west access platform',-12.75,37.25,z-.11,1.50,1.65,.22,M['stone'])
        for ya,yb in [(36.45,38.05)]:
            for zz in [.55,1.05]:rod('Library west balcony front rail',(-13.5,ya,z+zz),(-13.5,yb,z+zz),.025,M['metal'])
            for y in [ya,yb]:
                rod('Library west balcony side rail',(-13.5,y,z+1.05),(-12,y,z+1.05),.025,M['metal'])
                rod('Library west balcony post',(-13.5,y,z),(-13.5,y,z+1.05),.025,M['metal'])
    # Gates close the gaps between stack ends and side wings without inventing
    # an extra roofed building across either courtyard (north walking video).
    for side in [-1,1]:
        for x in [side*12,side*19]:box('Library courtyard north gate pier',x,32,.95,.12,.12,1.9,M['black'])
        for z in [.16,1.25,2.05]:rod('Library courtyard north gate rail',(side*12,32,z),(side*19,32,z),.025,M['black'])
        for k in range(29):
            x=side*(12+k*.25);rod('Library courtyard north gate upright',(x,32,.1),(x,32,2.12),.015,M['black'])
    import library_court_detail
    library_court_detail.build(sys.modules[__name__])
    box('Library continuous projecting stone lintel',0,-.28,8.96,w+.22,.96,.16,M['white'])
    for ch,z in zip('图书馆',[7.2,6.0,4.8]):text(ch,(-7.1,-.16,z),.78)
    for xx in [-24.2,-14.8,9.0,23.0]:downpipe(xx,-.24,8.85)
    for xx in [-19.5,-16.9,22.7]:aircon(xx,-.55,1.0)
    for x in [-3.78,.1,3.9,7.7]:
        box('Library wall lantern',x,-.25,2.90,.16,.27,.36,M['frame'])
        box('Library lantern diffuser',x,-.40,2.92,.11,.025,.24,M['ivory'])
    # Six stone treads, landing and two curved lateral access ramps.
    for i in range(6):
        z=(i+1)*.10
        box('Library broad granite steps',2,-3.5+i*.43,z/2,15.4-i*.15,.47,z,M['stone'])
        box('Library step nosing',2,-3.72+i*.43,z+.008,15.45-i*.15,.06,.025,M['white'])
    box('Library entry landing',2,-.65,.31,14.5,1.15,.62,M['stone'])
    for side in [-1,1]:
        for i in range(28):
            def cross(t):
                return (2+side*(7.7+2.4*(1-t)**2),-4.7+4.2*t,.04+.58*t)
            a,ay,az=cross(i/28);b,by,bz=cross((i+1)/28)
            mesh('Library curved accessible ramp',[(a-.62,ay,az),(a+.62,ay,az),(b+.62,by,bz),(b-.62,by,bz)],[(0,1,2,3)],M['stone'])
            rod('Library ramp low curb',(a+side*.66,ay,az+.08),(b+side*.66,by,bz+.08),.065,M['white'])
        box('Library low planter wall',2+side*10,-1.1,.50,4.0,.25,.80,M['white'])
        for dx in [-1.3,0,1.3]:g.shrub(2+side*10+dx,-.35,.65,.4,.7,M['greens'],140)
    paved_ground(70,70,14)
    box('Terrain library road',0,-11,-.005,70,6,.04,M['road'])
    for x in range(-32,33,5):box('Terrain road dashes',x,-11,.023,1.1,.07,.01,M['yellow'])
    for x in [-21,-11,13,24]:plane_tree(x,-6.0,11)
    for x in [-22,-20.7,-19.3,19,20.3]:bike(x,-4.4,.8)


def transform_buffers(prefix, fn):
    for (name,mat),(verts,faces) in g.B.items():
        if name.startswith(prefix):verts[:]=[fn(v) for v in verts]


def teaching2():
    import teaching2_detail
    teaching2_detail.build(sys.modules[__name__])


def teaching3():
    # Court front verified by existing photo-11: readable 第三教学楼 plaque.
    w=51.84;fh=3.35;h=13.4;pitch=4.32
    extension=8.64  # two bays; approximate length review, not surveyed
    # Structural group t3-east. The aerial confirms a north setback before
    # the L return; the SE photo confirms a broad glazed SOUTH end, while
    # the EAST wall is mainly masonry with stair/entry strips. Metric sizes
    # remain estimates. A single footprint keeps roofs and floors connected.
    wing_inner,wing_outer,wing_south=26.24,37.04,-16.8
    shoulder_x,link_north=21.6,5.0
    outline=[(-21.6,-.8),(wing_inner,-.8),(wing_inner,wing_south),
             (wing_outer,wing_south),(wing_outer,link_north),
             (shoulder_x,link_north),(shoulder_x,10.5),(-21.6,10.5)]
    for row in range(4):
        base=.18+row*fh
        box('Teaching3 open gallery slab',2.32,.85,base,47.84,2.75,.22,M['white'])
        box('Teaching3 dark gallery ceiling',2.32,.85,base+3.15,47.84,2.75,.10,M['dark'])
        footprint_slab('Teaching3 connected L floor',outline,base,.20,M['stone'])
        for i in range(11):
            x=-19.44+i*pitch
            entry = row==0 and i==3
            if not entry:
                bay(x,2.22,base+1.62,pitch,3.24,3.45,2.2,M['ivory'],name='Teaching3 gallery classroom')
            if row>0 or not entry:
                box('Teaching3 solid white balustrade',x,-.54,base+.56,pitch-.40,.24,1.02,M['ivory'])
                # Recessed rectangular plaster panels and a thin raised top rail.
                for zz in [base+.25,base+.86]:box('Teaching3 balustrade panel trim',x,-.68,zz,pitch-.70,.035,.04,M['white'])
                rod('Teaching3 gallery handrail',(x-pitch/2+.2,-.55,base+1.23),(x+pitch/2-.2,-.55,base+1.23),.025,M['metal'])
                for k in range(9):rod('Teaching3 gallery rail posts',(x-1.85+k*.46,-.55,base+1.07),(x-1.85+k*.46,-.55,base+1.23),.014,M['metal'],n=6)
            for k in range(11):box('Teaching3 ceiling slats',x-1.9+k*.38,.85,base+3.08,.025,2.6,.055,M['frame'])
            box('Teaching3 ceiling light',x,.70,base+3.02,.26,.26,.035,M['white'])
    for i in range(12):
        x=-21.6+i*pitch
        box('Teaching3 continuous brick columns',x,-.51,h/2,.42,.58,h+.2,M['brick'])
        if i%2==0:downpipe(x+.29,-.86,h-.1)
    # Video 27.5s shows a shallow threshold and flat vestibule, NOT a long
    # exterior flight across the open gallery. Hidden interior stairs unknown.
    entry=-6.48
    for k in range(2):box('Teaching3 recessed entrance stair',entry,-1.08+k*.23,.07+k*.07,4.0,.25,.14+k*.14,M['stone'])
    box('Teaching3 entrance vestibule floor',entry,2.35,.18,4.0,5.4,.22,M['stone'])
    for x in [entry-2.02,entry+2.02]:box('Teaching3 entrance vestibule jamb',x,3.40,1.72,.18,2.45,3.1,M['ivory'])
    box('Teaching3 entrance vestibule lintel',entry,3.4,3.07,4.2,2.45,.30,M['ivory'])
    box('Teaching3 recessed entrance interior',entry,4.60,1.65,3.8,.08,2.7,M['dark'])
    box('Teaching3 entry name panel',entry,-.69,4.11,3.90,.09,.85,M['ivory'])
    text('第三教学楼',(entry,-.76,3.9),.55,M['bronze'],spaced=True)
    # Outside facade: pale infill, brick piers and the photographed projecting entrance canopy.
    for row in range(4):
        for i in range(10):
            x=-19.44+i*pitch
            if -x>shoulder_x:continue
            if row==0 and i in [4,5]:continue
            bay(x,-10.5,.18+row*fh+1.62,pitch,fh,3.72,2.08,M['ivory'],name='Teaching3 street facade')
    for i in range(11):
        x=-21.6+i*pitch
        if -x<=shoulder_x:
            bottom=3.53 if abs(x)<.01 else 0
            box('Teaching3 street facade brick pier',x,-10.52,(h+bottom)/2,.38,.62,h-bottom,M['brick'])
    # 北面-2: three recessed door openings under one porch. The old centre
    # facade pier continued through a doorway and two large windows stood in
    # for the entire entrance; rebuild the ground wall with real apertures.
    prefix='Teaching3 street facade'
    openings=[(0,1.86,4.5,2.72),(-3.55,1.73,1.12,2.20),(3.55,1.73,1.12,2.20)]
    wall_with_openings(prefix+' entrance wall',-4.32,4.32,0,3.53,-10.30,.38,openings,M['ivory'])
    for x in [-3.55,3.55]:window(x,-10.54,1.73,1.12,2.20,cols=2,name=prefix+' entrance side window')
    for x in [-2.40,2.40]:box(prefix+' entrance brick surround',x,-10.52,1.93,.30,.50,2.86,M['brick'])
    box(prefix+' entrance brick head',0,-10.52,3.25,5.10,.50,.45,M['brick'])
    for x in [-2.25,2.25]:box(prefix+' entrance recess return',x,-10.12,1.86,.12,.88,2.72,M['ivory'])
    for x in [-.75,.75]:box(prefix+' portal divider',x,-10.05,1.82,.18,.30,2.64,M['brick'])
    for i,x in enumerate([-1.50,0,1.50]):
        box(prefix+' portal '+str(i)+' door',x,-10.02,1.67,1.28,.065,2.30,M['glass'][2] if i!=1 else M['frame'])
        for dx in [-.66,.66]:box(prefix+' portal jamb',x+dx,-10.09,1.84,.07,.13,2.65,M['frame'])
        box(prefix+' portal transom',x,-10.04,2.98,1.25,.06,.32,M['glass'][1])
        for z in [.53,2.80,3.17]:box(prefix+' portal cross rail',x,-10.10,z,1.39,.12,.07,M['frame'])
        if i!=1:
            box(prefix+' portal leaf stile',x,-10.10,1.67,.055,.10,2.30,M['frame'])
            box(prefix+' portal safety rail',x,-10.10,1.50,1.28,.10,.045,M['frame'])
        for dx in [-.12,.12]:rod(prefix+' portal pull',(x+dx,-10.16,1.20),(x+dx,-10.16,1.76),.016,M['metal'])
    box(prefix+' vestibule threshold',0,-10.65,.40,4.5,2.1,.20,M['stone'])
    for x in [-2.75,2.75]:box(prefix+' porch pier',x,-12.6,1.68,.42,.48,3.36,M['brick'])
    box(prefix+' canopy',0,-11.7,3.45,6.90,3.4,.32,M['brick'])
    box(prefix+' canopy soffit',0,-11.7,3.26,6.7,3.2,.06,M['ivory'])
    for x in [-1.8,1.8]:g.ellipse(prefix+' porch downlight',x,-12.0,.12,.12,3.22,M['white'],n=16)
    transform_buffers('Teaching3 street facade',lambda v:(-v[0],-v[1],v[2]))
    text('第三教学楼',(0,10.79,3.03),.30,M['gold'],math.pi,spaced=True)
    # Auto group t3-west: west and NW photos show a half-landing light strip,
    # plus short horizontal windows on its SOUTH side, not a solid brick panel.
    # Ground horizontal opening is obscured; do not invent a fourth one.
    prefix='Teaching3 west gable field'
    wide=[(2.95,.18+row*fh+1.95,2.55,1.03) for row in [1,2,3]]
    slit=[(0,2.55+i*fh/2,.88,.78) for i in range(7)]
    wall_with_openings(prefix+' north blank brick',-5.35,-.65,0,h,.18,.38,[],M['brick'])
    wall_with_openings(prefix+' south perforated brick',.65,5.95,0,h,.18,.38,wide,M['brick'])
    wall_with_openings(prefix+' pale stair strip',-.65,.65,0,h,.18,.38,slit,M['ivory'])
    for x,z,ww,hh in wide:
        window(x,-.04,z,ww,hh,cols=4,transom=.22,name=prefix+' horizontal window')
        # Pale panels separate two pairs of sashes in the real horizontal band.
        for dx in [-.32,.32]:box(prefix+' horizontal opaque infill',x+dx,-.09,z,.25,.05,hh-.06,M['ivory'])
    for x,z,ww,hh in slit:
        window(x,-.04,z,ww,hh,cols=2,transom=.16,name=prefix+' half landing light',sill=False)
    transform_buffers(prefix,lambda v:(-21.6+v[1],5.15-v[0],v[2]))
    for row in range(4):
        box('Teaching3 west gable pale band',-21.84,5.25,row*fh+.22,.08,10.5,.16,M['ivory'])
    box('Teaching3 north recessed shoulder',shoulder_x,7.75,h/2,.38,5.5,h,M['brick'])
    # The recessed north link closes the entire L junction; no floating roof
    # or full-height wall sealing the interior connection between wings.
    prefix='Teaching3 north recessed link'
    for row in range(4):
        for j in range(4):
            x=shoulder_x+(j+.5)*(wing_outer-shoulder_x)/4
            bay(-x,-link_north,.18+row*fh+1.62,(wing_outer-shoulder_x)/4,fh,2.5,2.08,M['ivory'],name=prefix)
    transform_buffers(prefix,lambda v:(-v[0],-v[1],v[2]))
    for j in range(5):
        x=shoulder_x+j*(wing_outer-shoulder_x)/4
        box('Teaching3 north link continuous brick pier',x,link_north+.02,h/2,.40,.62,h,M['brick'])
    # Three shallow steps meet a level landing; a solid side ramp meets its
    # west edge without passing through the porch pier or floating above it.
    box('Teaching3 street access landing',0,11.8,.25,6.3,2.6,.50,M['stone'])
    for k in range(3):box('Teaching3 street access steps',0,14.03-k*.38,(k+1)*.08,6.3,.40,(k+1)*.16,M['stone'])
    mesh('Teaching3 street access ramp',[(-9.8,10.6,.04),(-9.8,12.5,.04),(-3.15,10.6,.5),(-3.15,12.5,.5),(-3.15,10.6,.04),(-3.15,12.5,.04)],[(0,2,3,1),(0,4,2),(1,3,5),(2,4,5,3),(0,1,5,4)],M['stone'])
    for yy in [10.65,12.45]:
        for height in [.3,.65,1.0]:rod('Teaching3 street access ramp handrail',(-9.8,yy,.04+height),(-3.15,yy,.50+height),.025,M['metal'])
        for k in range(7):
            x=-9.8+k*6.65/6;z=.04+k*.46/6
            rod('Teaching3 street access ramp post',(x,yy,z),(x,yy,z+1),.025,M['metal'])
    # Inner court face stops at the L corner, rather than continuing through
    # the main building or overshooting the southern roof edge.
    for row in range(4):
        for i in range(5):bay(-15.2+i*3.2,0,.18+row*fh+1.62,3.2,fh,2.55,2.05,M['ivory'],name='Teaching3 return wing windows')
        box('Teaching3 return wing brick band',-8.8,0,.18+row*fh+.28,16,.6,.56,M['brick'])
    transform_buffers('Teaching3 return wing',lambda v:(wing_inner+v[1],v[0],v[2]))
    # South end: three full-height window bays, visible in the SE corner photo.
    for row in range(4):
        for j in range(3):bay(wing_inner+(j+.5)*3.6,wing_south,.18+row*fh+1.62,3.6,fh,3.0,2.08,M['ivory'],name='Teaching3 south return end')
    for x in [26.24,29.84,33.44,37.04]:box('Teaching3 south return end brick pier',x,wing_south-.04,h/2,.38,.55,h,M['brick'])
    # East face: two light/door strips between large continuous brick panels.
    prefix='Teaching3 east stair end'
    openings=[]
    for u in [-9.4,-1.5]:
        for row in range(4):
            z=.18+row*fh+1.62;ww=2.2;hh=2.08
            if u==-9.4 and row==0:z=1.8;hh=2.65
            openings.append((u,z,ww,hh))
            if u==-9.4 and row==0:
                box(prefix+' recessed door',u,.16,z,ww,.08,hh,M['glass'][2])
                for dx in [-1.1,0,1.1]:box(prefix+' door jamb',u+dx,-.03,z,.07,.24,hh+.14,M['frame'])
                box(prefix+' door lintel',u,-.04,z+hh/2,ww+.16,.24,.10,M['frame'])
            else:window(u,-.04,z,ww,hh,cols=2,transom=.55,name=prefix+' window strip')
            if row<3:box(prefix+' pale infill',u,-.09,(row+1)*fh+.18,ww,.12,1.13,M['ivory'])
    # Ground recess between the two stair/light strips is visible below the
    # foliage in 东面.jpg. It is not a third full-height glazed bay.
    openings += [(-6.35,1.98,1.38,1.72),(-4.35,1.83,1.6,2.7)]
    window(-6.35,-.04,1.98,1.38,1.72,cols=2,transom=.40,name=prefix+' ground side light')
    box(prefix+' recessed central door',-4.35,.50,1.83,1.6,.08,2.7,M['glass'][2])
    for u in [-5.20,-3.50]:box(prefix+' recessed central door return',u,.25,1.83,.10,.65,2.85,M['ivory'])
    box(prefix+' recessed central door head',-4.35,.25,3.22,1.8,.65,.12,M['ivory'])
    box(prefix+' recessed central door threshold',-4.35,.15,.46,1.8,1,.14,M['stone'])
    wall_with_openings(prefix+' solid brick panels',wing_south,link_north,0,h,.18,.38,openings,M['brick'])
    wall_with_openings(prefix+' continuous plinth',wing_south,link_north,0,.48,-.04,.12,openings,M['ivory'])
    transform_buffers(prefix,lambda v:(wing_outer-v[1],v[0],v[2]))
    box('Teaching3 east door landing',37.64,-9.4,.26,1.3,2.55,.52,M['stone'])
    for k in range(5):box('Teaching3 east entrance step',38.39+(4-k)*.26,-9.4,(k+1)*.052,.28,2.55,(k+1)*.104,M['stone'])
    box('Teaching3 east entrance canopy',37.67,-9.4,3.27,1.65,2.8,.16,M['stone'])
    footprint_roof('Teaching3 connected stepped L',outline,h+.15)
    # Light cycle shelter on the photographed eastern side, dimensions estimated.
    shelter=material('Cycle shelter translucent roof',(.47,.53,.47),.35,.2)
    # SE and east photos place the shelter to the SOUTH of the entrance.
    # The earlier 12 m shelter incorrectly ran across both entrance approaches.
    for y in [-16,-13.5,-11]:
        for x in [29.3,32.2]:box('Teaching3 cycle shelter post',x,y,1.35,.07,.07,2.7,M['metal'])
        box('Teaching3 cycle shelter crossbeam',30.75,y,2.7,3.15,.07,.09,M['metal'])
    for x in [29.2,32.3]:box('Teaching3 cycle shelter beam',x,-13.5,2.7,.07,5.4,.09,M['metal'])
    for k in range(4):box('Teaching3 cycle shelter roof',30.75,-15.5+k*1.3,2.77,3.25,1.27,.045,shelter)
    transform_buffers('Teaching3 cycle shelter',lambda v:(v[0]+extension,v[1],v[2]))
    import teaching_court_detail
    teaching_court_detail.build(sys.modules[__name__])


def finalize(key, args):
    out=OUT/key;out.mkdir(parents=True,exist_ok=True)
    objects=g.flush()
    for ob in objects:
        ob['basis']='Photo-derived study. Estimated metres; unobserved surfaces inferred.'
        if 'inferred' in ob.name:ob['confidence']='inferred'
        else:ob['confidence']='visual approximation'
        if 'hedge core' in ob.name or 'garden core' in ob.name or ('vegetation courtyard' in ob.name and 'crown' in ob.name):
            for face in ob.data.polygons:face.use_smooth=True
        mat=ob.data.materials[0]
        if mat.get('brick_metres') or mat.get('uv_metres'):
            uv=ob.data.uv_layers.active
            for p in ob.data.polygons:
                axis=max(range(3),key=lambda i:abs(p.normal[i]));axes=[i for i in range(3) if i!=axis]
                for li in p.loop_indices:
                    co=ob.data.vertices[ob.data.loops[li].vertex_index].co
                    scale=mat.get('uv_metres',mat.get('brick_metres'))
                    uv.data[li].uv=(co[axes[0]]/scale[0],co[axes[1]]/scale[1])
    # Recalculate closed mesh orientation and discard degenerate font triangles.
    for ob in list(bpy.context.scene.objects):
        if ob.type!='MESH':continue
        bm=bmesh.new();bm.from_mesh(ob.data);bm.faces.ensure_lookup_table()
        # Blender's polygon tessellator can collapse a font face that BMesh still
        # reports as tiny but nonzero. Check both representations before export.
        bad=[f for f in bm.faces if f.calc_area()<1e-9 or ob.data.polygons[f.index].area<=1e-12]
        if bad:bmesh.ops.delete(bm,geom=bad,context='FACES_ONLY')
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(ob.data);bm.free();ob.data.update()
    if key=='library':
        import library_material_detail
        library_material_detail.apply([o for o in bpy.context.scene.objects if o.type=='MESH'])
    scene=bpy.context.scene
    if scene.world is None:scene.world=bpy.data.worlds.new('Handan daylight')
    scene.world.use_nodes=True
    nt=scene.world.node_tree;nt.nodes.clear()
    outnode=nt.nodes.new('ShaderNodeOutputWorld');bg=nt.nodes.new('ShaderNodeBackground')
    sky=nt.nodes.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_elevation=math.radians(38)
    sky.sun_rotation=math.radians(220);sky.sun_size=math.radians(3);sky.altitude=.1;sky.air_density=1.2
    bg.inputs['Strength'].default_value=.04
    nt.links.new(sky.outputs['Color'],bg.inputs['Color']);nt.links.new(bg.outputs[0],outnode.inputs['Surface'])
    light=bpy.data.lights.new('Soft afternoon sunlight','SUN');light.energy=2.3;light.angle=.10
    sun=bpy.data.objects.new(light.name,light);scene.collection.objects.link(sun);sun.rotation_euler=(.5,-.4,-.6)
    camera=bpy.data.objects.new('Review camera',bpy.data.cameras.new('Review camera'));scene.collection.objects.link(camera);scene.camera=camera
    scene.render.engine='CYCLES';scene.cycles.samples=16 if args.draft else 48
    scene.cycles.use_denoising=True;scene.cycles.max_bounces=6
    scene.render.resolution_x=1200 if args.draft else 1800
    scene.render.resolution_y=800 if args.draft else 1200;scene.render.resolution_percentage=100
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.render.image_settings.file_format='PNG'
    scene.render.film_transparent=False
    def view(v):
        _,pos,target,lens=v
        camera.location=pos;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()
        camera.data.lens=lens;camera.data.clip_end=500
    view(VIEWS[key][0])
    bpy.ops.object.select_all(action='DESELECT')
    meshes=[o for o in scene.objects if o.type=='MESH']
    for o in meshes:o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(out/(key+'.glb')),export_format='GLB',use_selection=True,export_extras=True)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(key+'.blend')),compress=True)
    report={'model':key,'triangles':sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes),
            'meshes':len(meshes),'metres':'estimated','axes':'Blender Z up; exported glTF Y up',
            'views':[dict(name=v[0],eye=v[1],target=v[2],lens=v[3]) for v in VIEWS[key]],
            'glb_bytes':(out/(key+'.glb')).stat().st_size,
            'glb_sha256':hashlib.sha256((out/(key+'.glb')).read_bytes()).hexdigest()}
    (out/'geometry-report.json').write_text(json.dumps(report,indent=2)+'\n')
    if not args.no_render:
        for v in VIEWS[key]:
            if args.views and v[0] not in args.views.split(','):continue
            view(v);scene.render.filepath=str(out/(v[0]+'.png'));bpy.ops.render.render(write_still=True)
    print('STUDY_FINISHED',key,report['triangles'],flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--model',choices=['all','library','teaching2','teaching3'],default='all')
    parser.add_argument('--draft',action='store_true');parser.add_argument('--no-render',action='store_true')
    parser.add_argument('--views',help='Comma-separated view names to render; other outputs are retained')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    for key in (list(VIEWS) if args.model=='all' else [args.model]):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        g.B.clear();R.seed(1103);g.R.seed(1103)
        palette()
        if key in ['teaching3','library']:
            import handan_surface_detail
            handan_surface_detail.apply(sys.modules[__name__])
        globals()[key]();finalize(key,args)


if __name__=='__main__':main()
