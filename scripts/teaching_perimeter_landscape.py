"""Photo-derived perimeter planting, in the registered campus Z-up frame.
Additive site layer: never edits the approved native building/courtyard models.
Bed outlines/tree spacing are estimates, while planting types come from photos.
"""
import math,random,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
import photo_scene_common as g

PREFIX='TP26 '
# Keep all entrances/steps and the east through-route open.
BEDS=[
 ('t2-south-west',(-7.0,57.7,24.5,61.7),.55),
 ('t2-south-east',(29.8,57.7,43.4,61.7),.55),
 ('t2-southeast',(45.4,58.2,50.5,61.4),.60),
 ('t2-west-south',(-15.5,60.0,-10.3,68.0),.60),
 ('t2-west-north',(-15.5,75.0,-10.3,94.7),.65),
 ('t3-northwest',(-14.7,104.6,-9.1,115.0),1.1),
 ('t3-north-west',(-2.7,118.6,11.0,124.2),.70),
 ('t3-north-east',(19.8,118.6,46.7,124.2),.70),
 ('t3-east',(49.7,102.2,51.0,112.7),.40),
]
TREES=[
 # id, x, northing, height, crown radius, kind
 ('t2-south-west',-3,59.8,9.8,1.9,'plane'),('t2-south-west',7.2,59.8,10.8,2.05,'plane'),
 ('t2-south-west',17.2,59.8,9.4,1.85,'plane'),('t2-south-east',33,59.8,10.2,1.95,'plane'),
 ('t2-south-east',40.1,59.8,8.8,1.80,'evergreen'),
 ('t2-south-west',2.2,60.2,6.5,.95,'palm'),('t2-south-west',13,60.2,6.9,.95,'palm'),
 ('t2-south-east',36.8,60.2,6.4,.95,'palm'),
 ('t2-west-south',-12.9,63.1,9.4,2.05,'plane'),
 ('t2-west-north',-12.9,79,10.2,2.1,'plane'),('t2-west-north',-12.9,89.7,10.7,2.1,'plane'),
 ('t3-northwest',-12.0,108.4,9.3,2.4,'plane'),('t3-northwest',-11.6,112.2,5.1,1.4,'evergreen'),
 ('t3-north-west',1.5,121.3,10.4,2.3,'plane'),('t3-north-west',7.3,121.5,9.5,2.15,'plane'),
 ('t3-north-east',23.3,121.5,10.7,2.25,'plane'),('t3-north-east',32.7,121.3,11.2,2.3,'plane'),
 ('t3-north-east',42.4,121.5,10.1,2.3,'plane'),
 ('t3-east',50.35,106.0,3.4,.50,'evergreen'),('t3-east',50.35,111.0,3.1,.50,'evergreen'),
]

def outline(bounds,r):
 x0,y0,x1,y1=bounds;pts=[]
 for cx,cy,start in [(x1-r,y1-r,0),(x0+r,y1-r,90),(x0+r,y0+r,180),(x1-r,y0+r,270)]:
  for i in range(7):
   a=math.radians(start+90*i/6);pts.append((cx+r*math.cos(a),cy+r*math.sin(a)))
 return pts

def build():
 rng=random.Random(261126);g.B.clear();oldrng=g.R.getstate();g.R.seed(261126)
 def mat(name,col,rough=.9):return g.mat(PREFIX+name,col,rough)
 greens=[mat('leaf '+str(i),c) for i,c in enumerate([(.026,.075,.022),(.055,.12,.035),(.085,.18,.05),(.13,.23,.065),(.17,.26,.08)])]
 bark=mat('mottled plane bark',(.44,.41,.32));darkbark=mat('evergreen bark',(.21,.17,.12));white=mat('weathered limewash',(.65,.64,.56))
 stone=[mat('aged curb '+str(i),c) for i,c in enumerate([(.39,.39,.34),(.44,.43,.37),(.47,.46,.40)])]
 soil=mat('soil with living groundcover',(.16,.20,.08));root=mat('root mulch',(.105,.083,.054))
 # Embedded surface textures work in GLB too (not Blender-only Noise nodes).
 def texture(m,base,scale,seed):
  n=256;rr=np.random.default_rng(seed);yy,xx=np.mgrid[:n,:n];a=rr.random((n,n))
  if 'bark' in m.name:
   field=np.sin(xx*.048+np.sin(yy*.035)*2)+np.sin(yy*.065+np.sin(xx*.029)*1.6)
   a=.66+.24*(field>.15)+.10*a
  else:a=.65+.45*a+.10*np.sin(xx*.18)*np.sin(yy*.14)
  pixels=np.ones((n,n,4),dtype=np.float32);pixels[:,:,:3]=np.clip(a[:,:,None]*np.array(base),0,1)
  im=bpy.data.images.new(m.name+' color',width=n,height=n);im.pixels.foreach_set(pixels.ravel());im.pack()
  p=m.node_tree.nodes.get('Principled BSDF');t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=im;m.node_tree.links.new(t.outputs['Color'],p.inputs['Base Color']);m['uv_scale']=1.;m['uv_metres']=scale
 texture(soil,(.21,.29,.10),(1.2,1.2),61);texture(bark,(.61,.59,.48),(.7,1.7),62)
 for i,m in enumerate(stone):texture(m,(.52,.51,.45),(.6,.6),63+i)
 def name(zone,part,plant=False):return PREFIX+zone+' '+('vegetation ' if plant else '')+part
 def oval(n,c,r,m,segments=12,rings=6):
  vs=[]
  for j in range(rings+1):
   t=math.pi*(.015+.97*j/rings)
   for i in range(segments):
    a=math.tau*i/segments;vs.append((c[0]+r[0]*math.sin(t)*math.cos(a),c[1]+r[1]*math.sin(t)*math.sin(a),c[2]+r[2]*math.cos(t)))
  fs=[tuple(range(segments-1,-1,-1)),tuple(range(rings*segments,(rings+1)*segments))]
  fs += [(j*segments+i,j*segments+(i+1)%segments,(j+1)*segments+(i+1)%segments,(j+1)*segments+i) for j in range(rings) for i in range(segments)]
  g.mesh(n,vs,fs,m)
 def leaf(n,p,size,m,angle=None):
  a=rng.random()*math.tau if angle is None else angle
  u=Vector((math.cos(a),math.sin(a),rng.uniform(-.40,.40)))*size;v=Vector((-math.sin(a),math.cos(a),.03))*size*.43;c=Vector(p)
  g.mesh(n,[tuple(c-u),tuple(c-v),tuple(c+u),tuple(c+v),tuple(c+Vector((0,0,size*.12)))],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],m)
 def foliage(zone,c,r,count=100):
  # Small obscured cores sustain LOD density, with leaf silhouettes around them.
  # Leaves define the silhouette; exposed solid balls failed round-one review.
  for i in range(count):
   a=rng.random()*math.tau;z=rng.uniform(-1,1);rad=rng.random()**.25;q=math.sqrt(1-z*z)
   p=(c[0]+r[0]*rad*q*math.cos(a),c[1]+r[1]*rad*q*math.sin(a),c[2]+r[2]*rad*z)
   leaf(name(zone,'leaves',True),p,rng.uniform(.115,.19),rng.choice(greens))
 def shrub(zone,x,y,rx,ry,h):
  z=.55+h*.5;oval(name(zone,'hedge core',True),(x,y,z),(rx*.87,ry*.87,h*.46),greens[1])
  for i in range(130):
   a=rng.random()*math.tau;zz=rng.uniform(-.5,1);q=math.sqrt(1-zz*zz)
   leaf(name(zone,'hedge leaves',True),(x+rx*q*math.cos(a),y+ry*q*math.sin(a),z+h*.5*zz),rng.uniform(.065,.105),rng.choice(greens[:4]))
 def cycad(zone,x,y):
  g.rod(name(zone,'cycad trunk',True),(x,y,.5),(x,y,1.05),.20,darkbark,.12,10)
  for j in range(16):
   a=j*2.399;u=Vector((math.cos(a),math.sin(a),0));v=Vector((-u.y,u.x,0));base=Vector((x,y,1.05));last=base
   for k in range(1,9):
    t=k/8;p=base+u*(1.25*t)+Vector((0,0,.65*math.sin(math.pi*t)-.2*t));g.rod(name(zone,'cycad stems',True),last,p,.014,darkbark,.009,5)
    for side in [-1,1]:
     tip=p+v*side*(.3*(1-t)+.07)+u*.13+Vector((0,0,-.07));g.mesh(name(zone,'cycad leaves',True),[tuple(p-u*.025),tuple(p+u*.025),tuple(tip)],[(0,1,2)],rng.choice(greens))
    last=p
 def tree(zone,x,y,h,r,kind):
  n=lambda part:name(zone,kind+' '+part,True)
  b=bark if kind=='plane' else darkbark
  if kind=='palm':
   top=Vector((x+.08,y,h));g.rod(n('trunk'),(x,y,.48),top,.15,b,.105,12)
   for k in range(int(h*4)):
    t=k/(h*4);g.ring(n('bark'),x+.08*t,y,.15-.045*t,.15-.045*t,.012,.5+k*.24,.045,b,10)
   for j in range(16):
    a=j*2.399;u=Vector((math.cos(a),math.sin(a),0));v=Vector((-u.y,u.x,0));base=top+u*.25+Vector((0,0,rng.uniform(-.25,.25)))
    g.rod(n('frond stems'),top,base,.018,b,.012,6)
    for k in range(20):
     a0=-1.25+2.5*k/20;a1=-1.25+2.5*(k+1)/20
     def pt(a):return base+(u*math.cos(a)+v*math.sin(a))*(r*.7)+Vector((0,0,-.16-.12*abs(a)))
     q0,q1=pt(a0),pt(a1);mid=(q0+q1)*.5+Vector((0,0,.04));g.mesh(n('fan leaves'),[tuple(base),tuple(q0),tuple(mid),tuple(q1)],[(0,1,2),(0,2,3)],rng.choice(greens))
   return
  # Crooked trunk, 5 major forks, then fine side twigs supporting canopy lobes.
  top=Vector((x+.16,y+.10,h*.47));base=Vector((x,y,.48));mid=Vector((x-.10,y+.04,h*.31))
  trunk_r=.24 if kind=='plane' else max(.06,min(.16,r*.10))
  g.rod(n('trunk'),base,mid,trunk_r,b,trunk_r*.75,12);g.rod(n('trunk'),mid,top,trunk_r*.75,b,trunk_r*.36,10)
  if kind=='plane':g.rod(n('trunk limewash'),(x,y,.49),(x-.10*(1.2/(h*.31)),y,1.65),trunk_r+.007,white,trunk_r*.88,12)
  long_x=1.35 if 'south' in zone or 'north-' in zone else 1.0
  long_y=1.32 if zone in ['t2-west-north','t2-west-south','t3-northwest'] else 1.0
  for j in range(5):
   a=j*math.tau/5+rng.uniform(-.25,.25);end=Vector((x+r*long_x*.44*math.cos(a),y+r*long_y*.44*math.sin(a),h*.65+rng.uniform(-.4,.4)))
   g.rod(n('branches'),top,end,trunk_r*.36,b,.035,8)
   for k in range(3):
    a2=a+(k-1)*.72;tip=Vector((x+r*long_x*(.58+.08*k)*math.cos(a2),y+r*long_y*(.58+.08*k)*math.sin(a2),h*(.68+.08*k)+rng.uniform(-.3,.3)))
    g.rod(n('twigs'),end,tip,.035,b,.009,6)
    foliage(zone,tuple(tip),(r*long_x*.46,r*long_y*.46,max(.50,r*.55)),360)
  foliage(zone,(x,y,h*.9),(r*long_x*.5,r*long_y*.5,max(.5,r*.4)),360)
 for zone,bounds,rounding in BEDS:
  pts=outline(bounds,rounding);x0,y0,x1,y1=bounds
  # Soil with low, segmented stone edge: no invented high planter wall.
  vs=[(x,y,z) for z in [-.12,.53] for x,y in pts];n=len(pts)
  fs=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
  g.mesh(name(zone,'soil'),vs,fs,soil)
  for a,b in zip(pts,pts[1:]+pts[:1]):
   length=math.dist(a,b);count=max(1,math.ceil(length/.72));angle=math.atan2(b[1]-a[1],b[0]-a[0])
   for i in range(count):
    t=(i+.5)/count;g.box(name(zone,'curb'),a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),.54,length/count-.012,.14,.19,rng.choice(stone),angle)
  # Shrubs follow the street-facing edge, with intermittent taller clipped forms.
  horizontal=x1-x0>y1-y0
  lo,hi=(x0,x1) if horizontal else (y0,y1)
  for j in range(max(1,int((hi-lo-1.2)/1.0))):
   along=lo+.75+j
   x,y=(along,y0+.75) if horizontal else (x0+.62,along)
   rr=.57 if zone!='t3-east' else .36
   shrub(zone,x,y,rr,rr,.50+rng.uniform(-.05,.12))
  if zone not in ['t3-east','t2-southeast']:
   for j in range(max(1,int((hi-lo)/6))):
    along=lo+2+j*5.8
    if along>hi-1:continue
    x,y=(along,y1-1.1) if horizontal else (x1-1.1,along)
    shrub(zone,x,y,.65,.65,1.0+(j%2)*.25)
  # Tufted groundcover, with bare root discs, uneven height and leaf litter.
  for i in range(int((x1-x0)*(y1-y0)*7.0)):
   x=rng.uniform(x0+.24,x1-.24);y=rng.uniform(y0+.24,y1-.24)
   if any(z==zone and math.hypot(x-tx,y-ty)<.42 for z,tx,ty,*_ in TREES):continue
   if (x<x0+rounding or x>x1-rounding) and (y<y0+rounding or y>y1-rounding):continue
   for j in range(5):
    a=j*2.399+rng.random()*.4;u=Vector((math.cos(a),math.sin(a),0));v=Vector((-u.y,u.x,0))*.018;start=Vector((x,y,.54));mid=start+u*.10+Vector((0,0,.16));tip=start+u*.22+Vector((0,0,rng.uniform(.17,.32)))
    g.mesh(name(zone,'groundcover leaves',True),[tuple(start-v),tuple(start+v),tuple(mid+v*.6),tuple(mid-v*.6),tuple(tip)],[(0,1,2,3),(3,2,4)],rng.choice(greens))
 for row in TREES:
  zone,x,y,h,r,kind=row;g.ellipse(name(zone,'root mulch'),x,y,.38,.38,.545,root,20);tree(*row)
 cycad('t3-northwest',-11.2,106.4);cycad('t2-west-south',-12.0,66.1)
 objects=g.flush();g.R.setstate(oldrng)
 for o in objects:
  # External lawns follow the lower campus ground, not the raised courtyard.
  for v in o.data.vertices:v.co.z-=.25
  o.data.update()
  o['siteLandscape']='teaching-perimeter-20261126';o['campusVegetation']=' vegetation ' in o.name
  o['basis']='User photos, building2/3 perimeter; plant form observed, count/metric spacing inferred'
  o['photoStudy']='teaching3'
  for p in o.data.polygons:
   if any(s in o.name for s in ['trunk','branches','crown core','hedge core']):p.use_smooth=True
  if o.data.uv_layers.active:
   uv=o.data.uv_layers.active;m=o.data.materials[0];size=m.get('uv_metres',[1,1])
   for p in o.data.polygons:
    axis=max(range(3),key=lambda i:abs(p.normal[i]));axes=[i for i in range(3) if i!=axis]
    for li in p.loop_indices:
     c=o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=(c[axes[0]]/size[0],c[axes[1]]/size[1])
 return objects,dict(beds=[dict(id=z,bounds=b,outline=outline(b,r)) for z,b,r in BEDS],trees=[dict(zone=z,x=x,northing=y,height=h,radius=r,kind=k) for z,x,y,h,r,k in TREES],placement='campus Z-up, after shared registration',confidence='forms observed; dimensions and exact counts inferred')
