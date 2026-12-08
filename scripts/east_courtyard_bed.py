"""Missing planted bed at teaching3's inner east corner and the east exit.
The aerial establishes the patch; curve, dimensions and planting are estimates.
All coordinates use teaching3's native Blender Z-up frame.
"""
import math
import random
from mathutils import Vector

PREFIX='Terrain east corner garden'
PLANTS='vegetation east corner garden'


def outline():
    # Leave the north gallery approach and the entire south exit corridor open.
    points=[(15.8,-3.2),(24.9,-3.2),(25.65,-4),(25.65,-15.8),
            (26,-17.4),(27.6,-18.4),(27,-20),(24.5,-20.8),
            (21.2,-20.5),(19.4,-18.9),(18.6,-16.5),(16.6,-15.4),
            (15.4,-13.5),(15.6,-11),(14.6,-9.3),(15,-6),(15.2,-4.4)]
    for _ in range(2):
        result=[]
        for a,b in zip(points,points[1:]+points[:1]):
            result += [tuple(.75*a[j]+.25*b[j] for j in range(2)),tuple(.25*a[j]+.75*b[j] for j in range(2))]
        points=result
    # CCW perimeter for the solid slab and consistent side normals.
    return list(reversed(points))


def inside(x,y,margin=0):
    points=outline();hit=False
    for a,b in zip(points,points[1:]+points[:1]):
        if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:hit=not hit
    if not hit:return False
    if margin:
        return all(inside(x+margin*math.cos(t),y+margin*math.sin(t)) for t in [j*math.tau/12 for j in range(12)])
    return True


def build(H):
    rng=random.Random(20261125);g=H.g
    soil=H.material('East corner planted ground',(.10,.16,.055),.98)
    curb=H.material('East corner low stone edging',(.46,.45,.40),.95)
    bark=H.material('East corner tree bark',(.21,.16,.105),.98)
    leaves=[H.material('East corner foliage '+str(i),c,.95) for i,c in enumerate([
        (.025,.070,.018),(.04,.095,.027),(.06,.13,.04),(.085,.16,.05)])]
    needles=[H.material('East corner needle '+str(i),c,.95) for i,c in enumerate([
        (.025,.075,.045),(.035,.10,.06),(.05,.125,.075)])]
    points=outline();H.footprint_slab(PREFIX+' soil',points,.10,.12,soil)
    for a,b in zip(points,points[1:]+points[:1]):
        length=math.dist(a,b);angle=math.atan2(b[1]-a[1],b[0]-a[0])
        H.box(PREFIX+' curb',(a[0]+b[0])/2,(a[1]+b[1])/2,.15,length+.008,.14,.22,curb,angle)
    t=(1+math.sqrt(5))/2
    ico=[(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)]
    faces=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    def tuft(name,c,r,mat):
        a=rng.random()*math.tau;cs,sn=math.cos(a),math.sin(a);vs=[]
        for x,y,z in ico:
            x=x*r[0]/math.sqrt(1+t*t);y=y*r[1]/math.sqrt(1+t*t)
            vs.append((c[0]+x*cs-y*sn,c[1]+x*sn+y*cs,c[2]+z*r[2]/math.sqrt(1+t*t)))
        H.mesh(PLANTS+' '+name,vs,faces,mat)
    def cloud(c,r,n,colors=leaves):
        for _ in range(n):
            a=rng.random()*math.tau;z=rng.uniform(-1,1);u=math.sqrt(1-z*z)*rng.random()**.33
            p=(c[0]+r[0]*u*math.cos(a),c[1]+r[1]*u*math.sin(a),c[2]+r[2]*z*rng.random()**.33)
            rr=rng.uniform(.13,.23);tuft('leaves',p,(rr,rr*.8,rr*.55),rng.choice(colors))
    # Dense inner-corner canopy and a taller layered tree beside the exit end.
    for x,y,h,rad in [(18.0,-6.2,5.4,1.8),(22.6,-10.3,6.7,2.0)]:
        assert inside(x,y,.5)
        H.rod(PLANTS+' trunk',(x,y,.12),(x+.10,y,h),.16,bark,.04,n=12)
        for j in range(8):
            a=j*2.399;c=(x+rad*.52*math.cos(a),y+rad*.52*math.sin(a),h-1.0+rng.uniform(-.4,.4))
            H.rod(PLANTS+' branches',(x,y,h*.55),c,.055,bark,.012,n=7)
            cloud(c,(rad*.62,rad*.62,.9),65)
    x,y,h=22.2,-16.9,10.7
    H.rod(PLANTS+' evergreen trunk',(x,y,.12),(x+.1,y,h),.22,bark,.04,n=12)
    for level in range(9):
        z=2.6+level*.85;rad=2.5*(1-level/10)**.8
        for j in range(6):
            a=j*math.tau/6+level*.43+rng.uniform(-.15,.15)
            c=(x+rad*.72*math.cos(a),y+rad*.72*math.sin(a),z+rng.uniform(-.25,.20))
            H.rod(PLANTS+' evergreen branches',(x,y,z+.15),c,.04,bark,.01,n=6)
            cloud(c,(max(.25,rad*.32),max(.25,rad*.30),.32),36,needles)
    cloud((x+.1,y,10.2),(.3,.3,.65),35,needles)
    # The clipped low edge follows the irregular bed instead of blocking exit paving.
    for i,(px,py) in enumerate(points):
        if i%3:continue
        cx,cy=20.7,-12;dx,dy=cx-px,cy-py;dist=math.hypot(dx,dy)
        q=(px+.6*dx/dist,py+.6*dy/dist)
        if inside(*q,.35):cloud((q[0],q[1],.55),(.48,.48,.40),42)
    for x,y,rx,ry,h in [(16.7,-10.7,1.0,.85,1.2),(20.2,-5.0,.9,.6,.8),
                         (18.1,-13.6,.85,.8,1.0),(23.8,-18.8,1.25,.75,.75),
                         (22.5,-8.0,.8,.7,1.1)]:
        if inside(x,y,.6):cloud((x,y,.15+h*.5),(rx,ry,h*.5),160)
    for x,y,rx,ry,h in [(18.7,-8.7,1.4,1.1,.85),(21,-13.7,1.5,1.1,1.15),
                         (24,-13.5,1.0,1.25,.9),(22.7,-18.8,1.3,.8,.75)]:
        if inside(x,y,.9):cloud((x,y,.15+h*.5),(rx,ry,h*.5),260)
    # Groundcover stays within the boundary; no unsupported flower species added.
    for _ in range(260):
        x=rng.uniform(13.5,27.5);y=rng.uniform(-20.5,-3.2)
        if not inside(x,y,.25):continue
        for j in range(5):
            a=j*2.399;u=Vector((math.cos(a),math.sin(a),0));v=Vector((-u.y,u.x,0))*.018
            base=Vector((x,y,.16));tip=base+u*.15+Vector((0,0,rng.uniform(.15,.3)))
            H.mesh(PLANTS+' groundcover leaves',[tuple(base-v),tuple(base+v),tuple(tip)],[(0,1,2)],rng.choice(leaves))
    return points
