"""Library courts/perimeter from November user photos. Native Z-up metres.
Visible topology is evidence-led; dimensions, exact plant counts are estimates.
"""
import math,random
import numpy as np
import bpy
from mathutils import Vector
import photo_scene_common as g
from teaching_perimeter_landscape import outline

BEDS=[
 ('west-island',(-16.8,15.2,-6.4,27.0),.75),
 ('east-island',(7.2,15.2,16.8,27.0),.85),
 ('west-wing-strip',(-18.9,13.0,-18.05,20.8),.16),
 ('west-wing-strip-n',(-18.9,25.2,-18.05,31.0),.16),
 ('east-wing-strip',(18.05,13.0,18.9,20.8),.16),
 ('east-wing-strip-n',(18.05,25.2,18.9,31.0),.16),
 ('west-north-strip',(-11.6,27.6,-4.1,28.35),.12),
 ('east-north-strip',(6.3,27.6,11.6,28.35),.12),
 ('south-west',(-25.5,-4.8,-9.8,-.7),.5),
 ('south-east',(13.8,-4.8,25.5,-.7),.5),
 ('west-south',(-29.1,.7,-26.4,20.3),.4),
 ('west-north',(-29.1,25.4,-26.4,33.0),.4),
 ('east-south',(26.4,.7,29.1,20.3),.4),
 ('east-north',(26.4,25.4,29.1,33.0),.4),
 ('north-back',(-11.3,39.6,11.3,41.3),.3),
]
TREES=[
 ('west-island',-7.3,18.1,7.4,1.4),('west-island',-8.6,25.0,8.1,1.65),
 ('west-island',-13.9,22.0,4.4,1.65),('east-island',8.5,17.4,7.5,1.5),
 ('east-island',8.8,25.1,7.8,1.6),('east-island',13.5,21.2,4.7,1.8),
 ('south-west',-22,-2.8,5.2,1.3),('south-west',-13,-2.7,4.0,1.2),
 ('south-east',17,-2.7,4.6,1.3),('south-east',23,-2.8,5.4,1.4),
 ('west-south',-27.6,5,5.0,1.15),('west-south',-27.6,16.2,5.0,1.2),
 ('west-north',-27.6,29.5,4.9,1.2),('east-south',27.6,5.5,5.5,1.2),
 ('east-south',27.6,16.2,5.3,1.2),('east-north',27.6,29.6,4.8,1.2),
]

def build(a):
 M=a.M;box,rod,mesh=g.box,g.rod,g.mesh;rng=random.Random(261127)
 def mat(n,c,rough=.85):return a.material('Library garden '+n,c,rough)
 greens=[mat('leaf '+str(i),c) for i,c in enumerate([(.035,.10,.035),(.07,.17,.05),(.12,.22,.07),(.19,.28,.09)])]
 soil=mat('clover and moss',(.12,.22,.06));bark=mat('mottled bark',(.30,.28,.22));rock=mat('weathered rocks',(.30,.32,.28))
 stone=[mat('curb '+str(i),c) for i,c in enumerate([(.40,.41,.36),(.48,.48,.42),(.45,.46,.39)])]
 lawn=np.random.default_rng(127)
 for m,base,scale in [(soil,(.20,.32,.10),(.65,.65)),(bark,(.45,.43,.35),(.5,1.1))]+[(s,(.50,.51,.45),(.65,.65)) for s in stone]:
  yy,xx=np.mgrid[:256,:256];v=.70+.35*lawn.random((256,256))
  if m==soil:
   v+=.13*np.sin(xx*.047+np.cos(yy*.031)*2)*np.cos(yy*.075+np.sin(xx*.033))
  pix=np.ones((256,256,4),dtype=np.float32);pix[:,:,:3]=np.clip(np.array(base)*v[:,:,None],0,1)
  im=bpy.data.images.new(m.name+' embedded',width=256,height=256);im.pixels.foreach_set(pix.ravel());im.pack()
  t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=im;m.node_tree.links.new(t.outputs['Color'],m.node_tree.nodes.get('Principled BSDF').inputs['Base Color']);m['uv_scale']=1;m['uv_metres']=scale
 def leafcloud(n,c,r,count=380,size=.14):
  for i in range(count):
   u=rng.uniform(-1,1);ang=rng.random()*math.tau;rad=rng.uniform(.7,1)**(1/3);q=math.sqrt(1-u*u)
   g.leaf('Library courtyard Vegetation '+n+' leaves',c[0]+r[0]*q*math.cos(ang)*rad,c[1]+r[1]*q*math.sin(ang)*rad,c[2]+r[2]*u*rad,size*rng.uniform(.8,1.2),rng.choice(greens))
 def tree(zone,x,y,h,r):
  n='Library courtyard Vegetation '+zone
  base=Vector((x,y,.12));fork=Vector((x+.08,y-.08,h*.43));rod(n+' trunk',base,fork,.14,bark,.085,10)
  for j in range(5):
   angle=j*2.399;end=Vector((x+r*.52*math.cos(angle),y+r*.52*math.sin(angle),h*(.70+.035*j)))
   rod(n+' branches',fork,end,.075,bark,.022,7)
   for k in range(2):
    t=angle+(k-.5)*.8;q=end+Vector((r*.34*math.cos(t),r*.34*math.sin(t),.15+.25*k))
    rod(n+' twigs',end,q,.023,bark,.007,6);leafcloud(zone,tuple(q),(r*.53,r*.53,h*.16),240,.16)
  leafcloud(zone,(x,y,h*.90),(r*.6,r*.6,h*.11),350,.16)
 def shrub(zone,x,y,rx=.40,ry=.40,h=.65):
  leafcloud(zone+' hedge',(x,y,.14+h*.65),(rx,ry,h*.55),160,.11)
 def path(n,x,y,w,d):box('Library '+n,x,y,.07,w,d,.14,M['walk_paving'])
 # Continuous perimeter paths; NOT a cross cutting either central lawn.
 for side in [-1,1]:
  path(('west' if side<0 else 'east')+' courtyard ground',side*11.5,20.2,15,16.4)
  path(('west' if side<0 else 'east')+' north gate approach',side*15.4,30.1,6.6,5.6)
 # West: author a reusable corridor, then orient it along the SOUTH wall.
 # User 2026-11-27: video starts at the EAST side of the west court.
 # The measured values below are estimates, not tape measurements.
 canopy=mat('opal rainwalk roof',(.58,.63,.59),.30)
 shader=canopy.node_tree.nodes.get('Principled BSDF');shader.inputs['Transmission Weight'].default_value=.55
 box('Library west covered walk paving',-5.02,18.1,.082,1.92,12.2,.14,M['walk_paving'])
 for y in [12.25,14.55,16.85,19.15,21.45,23.75]:
  box('Library west covered walk post',-6.02,y,1.67,.085,.085,3.12,M['metal'])
  box('Library west covered walk post foot',-6.02,y,.15,.21,.21,.10,M['stone'])
  box('Library west covered walk rafter',-5.02,y,3.25,2.08,.07,.10,M['metal'])
 for x in [-6.05,-4.02]:box('Library west covered walk beam',x,18.0,3.25,.07,12.1,.12,M['metal'])
 for i in range(15):
  yy=12.38+i*.79;box('Library west covered walk roof panel',-5.03,yy,3.32,2.06,.77,.045,canopy)
  box('Library west covered walk roof glazing bar',-5.03,yy+.39,3.34,2.1,.035,.045,M['metal'])
 box('Library west covered walk drainage channel',-6.17,18.05,.13,.17,12.1,.06,M['dark'])
 for yy in np.arange(12.1,24.1,.14):box('Library west covered walk drainage grate',-6.17,yy,.17,.17,.025,.025,M['black'])
 for i in range(4):
  top=.14+(i+1)*.105;box('Library west passage entrance steps',-5.05,13.50-i*.30,(top+.12)/2,1.45,.32,top-.12,M['stone'])
 box('Library west passage threshold platform',-5.05,12.1,.34,1.45,.70,.44,M['stone'])
 box('Library west passage inside landing',-5.05,11.55,.34,1.4,.5,.44,M['stone'])
 # Arched fanlight/rainhood visible over the west passage door (not a triangle).
 arc=[]
 for i in range(21):
  u=-.78+1.56*i/20;z=3.10+.40*math.sqrt(max(0,1-(u/.78)**2));arc.append((-5.05+u,12.27,z))
 for p,q in zip(arc,arc[1:]):rod('Library west passage arched hood',p,q,.025,M['frame'])
 for p in arc[::4]:rod('Library west passage fan ribs',(-5.05,12.27,3.1),p,.016,M['frame'])
 rod('Library west passage arch base',(-5.83,12.27,3.10),(-4.27,12.27,3.10),.025,M['frame'])
 # Final close-up audit: fanlight crest 3.50 must remain BELOW the roof.
 for (name,material),(vs,fs) in g.B.items():
  if name.startswith('Library west covered walk'):
   if any(t in name for t in ['roof','beam','rafter']):vs[:]=[(x,y,z+.42) for x,y,z in vs]
   elif name=='Library west covered walk post':vs[:]=[(x,y,z+.42 if z>2 else z) for x,y,z in vs]
 # Rotate the corridor as one connected assembly: old longitudinal y -> x,
 # wall edge now y=12, external post row north, door at west wing x=-19.
 # Extend only the longitudinal coordinate to meet the east wall at x=-4.
 for (name,material),(vs,fs) in g.B.items():
  if name.startswith(('Library west covered walk','Library west passage')):
   vs[:]=[(-19+(y-12)*15/12.2,13.15-(x+5.05),z) for x,y,z in vs]
 # Close the eastern roof end against the courtyard's east wall.
 box('Library west covered walk roof panel',-4.22,13.13,3.74,.50,2.06,.045,canopy)
 # East: a glazed enclosure along the projecting stem; separate blue hood
 # over the recessed connector doorway, beyond the stem's NORTH shoulder.
 glass=mat('gallery clear glazing',(.42,.52,.49),.12)
 p=glass.node_tree.nodes.get('Principled BSDF');p.inputs['Alpha'].default_value=.18;p.inputs['Metallic'].default_value=.10
 glass.diffuse_color=(.42,.52,.49,.18);glass.surface_render_method='DITHERED'
 dark=M['frame'];path('east glazed gallery floor',5.05,18.1,2.1,12.2)
 for y in [12.1,14.05,16.0,17.95,19.9,21.85,23.8]:
  box('Library east glazed gallery post',6.10,y,1.76,.075,.075,3.32,dark)
  box('Library east glazed gallery roof crossbeam',5.05,y,3.45,2.18,.065,.08,dark)
 for z in [.18,2.35,3.42]:box('Library east glazed gallery front rail',6.10,17.95,z,.075,11.9,.07,dark)
 for x in [4.02,6.1]:box('Library east glazed gallery roof beam',x,17.95,3.45,.08,12.0,.12,dark)
 for i in range(6):
  yy=13.075+i*1.95
  # Third opening is the full-height glazed sliding entrance.
  if i!=2:box('Library east glazed gallery lower glazing',6.105,yy,1.25,.016,1.86,2.10,glass)
  else:
   for dy in [-.46,.46]:box('Library east glazed gallery door leaf',6.11,yy+dy,1.25,.02,.89,2.10,glass)
   box('Library east glazed gallery door stile',6.14,yy,1.25,.05,.045,2.10,dark)
   rod('Library east glazed gallery handle',(6.2,yy,1.1),(6.2,yy,1.55),.02,M['metal'])
  box('Library east glazed gallery transom',6.105,yy,2.88,.016,1.86,.98,glass)
  box('Library east glazed gallery roof panel',5.05,yy,3.50,2.18,1.91,.04,canopy)
 for yy in [12.08,23.83]:
  box('Library east glazed gallery end glazing',5.08,yy,1.77,1.95,.02,3.12,glass)
  box('Library east glazed gallery end rail',5.05,yy,2.35,2.1,.06,.07,dark)
 blue=mat('blue steel door hood',(.06,.19,.23),.35)
 box('Library east recessed door hood',3.32,26.2,3.03,2.50,2.85,.09,blue)
 for yy in [24.8,27.6]:
  box('Library east recessed hood edge',3.32,yy,3.08,2.55,.07,.18,blue)
  rod('Library east recessed hood bracket',(2.12,yy,2.60),(4.48,yy,2.99),.025,M['metal'])
 for x in [2.3,3.0,3.7,4.4]:box('Library east recessed hood rib',x,26.2,3.13,.045,2.8,.06,blue)
 # Threshold/ramp is at the recessed connector, not at mid-stem y=18.
 mesh('Library east recessed door ramp',[(2.09,25.3,.54),(2.09,27.1,.54),(6.05,27.1,.14),(6.05,25.3,.14)],[(0,1,2,3)],M['walk_paving'])
 for yy in [25.2,27.2]:rod('Library east recessed ramp low curb',(2.15,yy,.61),(6.0,yy,.23),.06,M['stone'])
 # Court-facing wing entrances and outer side entrances meet existing plinth.
 for side in [-1,1]:
  for face in ['inner','outer']:
   if side==-1 and face=='inner':continue  # south-end passage has its own steps
   wall=side*(19 if face=='inner' else 26);direction=-side if face=='inner' else side
   for i in range(4):
    top=.14+(i+1)*.12;xx=wall+direction*(1.30-i*.31)
    box('Library '+face+' side entrance steps',xx,23,top/2,.33,2.3,top,M['stone'])
   box('Library '+face+' side entrance landing',wall+direction*.20,23,.31,.48,2.3,.62,M['stone'])
 # Rounded low stone edging, continuous grass islands, wall strips, exterior beds.
 for zone,b,r in BEDS:
  pts=outline(b,r);n=len(pts);vs=[(x,y,z) for z in [-.15,.20] for x,y in pts]
  mesh('Library garden '+zone+' soil',vs,[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],soil)
  for p,q in zip(pts,pts[1:]+pts[:1]):
   length=math.dist(p,q);cnt=max(1,math.ceil(length/.65));a0=math.atan2(q[1]-p[1],q[0]-p[0])
   for i in range(cnt):
    t=(i+.5)/cnt;box('Library garden '+zone+' curb',p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1]),.20,length/cnt-.009,.11,.17,rng.choice(stone),a0)
  x0,y0,x1,y1=b;area=(x1-x0)*(y1-y0)
  for i in range(int(area*(5 if 'island' in zone else 8))):
   x=rng.uniform(x0+.16,x1-.16);y=rng.uniform(y0+.16,y1-.16)
   if x< x0+r or x>x1-r:
    if y<y0+r or y>y1-r:continue
   if 'island' in zone:
    for j in range(3):g.leaf('Library courtyard Vegetation '+zone+' groundcover leaves',x+rng.uniform(-.06,.06),y+rng.uniform(-.06,.06),.21+rng.random()*.035,.045,rng.choice(greens))
   else:
    for j in range(5):
     ang=j*2.399;u=Vector((math.cos(ang),math.sin(ang),0));v=Vector((-u.y,u.x,0))*.012;v0=Vector((x,y,.21));v1=v0+u*.12+Vector((0,0,.24));v2=v0+u*.28+Vector((0,0,.18))
     mesh('Library courtyard Vegetation '+zone+' mondo leaves',[tuple(v0-v),tuple(v0+v),tuple(v1+v),tuple(v1-v),tuple(v2)],[(0,1,2,3),(3,2,4)],rng.choice(greens))
  if zone.startswith(('south-','west-south','west-north','east-south','east-north')) and 'strip' not in zone:
   horizontal=x1-x0>y1-y0;length=x1-x0 if horizontal else y1-y0
   for i in range(int((length-1)/.7)):
    x,y=(x0+.55+i*.7,y0+.5) if horizontal else ((x0+.55 if zone.startswith('west') else x1-.55),y0+.55+i*.7)
    shrub(zone,x,y,.42,.42,.6)
 for row in TREES:tree(*row)
 # Palm forms and exposed trunks are visible along the reading-wing walls.
 for side in [-1,1]:
  x=side*18.5;y=18.0;h=6.7;n='Library courtyard Vegetation palm'
  rod(n+' trunk',(x,y,.12),(x+.08,y,h),.14,bark,.11,10)
  top=Vector((x+.08,y,h))
  for j in range(14):
   ang=j*2.399;end=top+Vector((math.cos(ang),math.sin(ang),rng.uniform(-.2,.3)))
   rod(n+' stems',top,end,.02,bark,.012,6)
   for k in range(16):
    t=ang+(k-7.5)*.13;q=end+Vector((.8*math.cos(t),.8*math.sin(t),-.25))
    mesh(n+' leaves',[tuple(end),tuple(q),tuple(q+Vector((-.07*math.sin(t),.07*math.cos(t),.03)))],[(0,1,2)],rng.choice(greens))
 # Low feature stones seen in both pans; estimated dimensions and arrangement.
 for side in [-1,1]:
  for x,y,s in [(13.2,24.3,.45),(14.5,20.0,.28),(15.5,17.3,.32)]:g.rock('Library garden island rocks',side*x,y,.22,(s,s*.8,s*.55),rock)
 for x in [-27.7,27.7]:
  for yy in [21.0,25.0]:shrub('side-entry',x,yy,.57,.57,1.0)
 # Keep the west-wing border clear of the relocated south-end door.
 # Refit this one existing strip without reseeding other gardens/trees.
 for (name,material),(vs,fs) in g.B.items():
  if name.startswith(('Library garden west-wing-strip ','Library courtyard Vegetation west-wing-strip ')):
   vs[:]=[(x,15.05+(y-13.0)*(20.8-15.05)/(20.8-13.0),z) for x,y,z in vs]
 # Restore RNG used by the historical facade builder: avoid changing other trees.
 return {'beds':BEDS,'trees':TREES,'dimensions':'estimates','topology':'east glazed passage + recessed blue hood; west SOUTH-wall open rainwalk, west end door; perimeter paths around unsplit lawns'}
