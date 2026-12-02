"""Field-video courtyard planting: layered crowns, clipped hedges and groundcover.
Positions remain estimates inside the existing photographed planting beds.
Uses a private placement RNG; does not change building or sculpture geometry.
"""
import math
import random
from mathutils import Vector


def refine(H):
    g=H.g;rng=random.Random(20261124)
    for key in list(g.B):
        if key[0].startswith(('vegetation cedar','vegetation palm','shrubs courtyard','shrubs west garden')):
            del g.B[key]
    greens=[H.material('Courtyard leaf tone '+str(i),c,.92) for i,c in enumerate([
        (.025,.070,.018),(.040,.095,.027),(.055,.125,.038),(.075,.155,.050)])]
    bark=H.material('Courtyard fibrous palm bark',(.24,.18,.12),.97)
    needle=[H.material('Courtyard cedar needle '+str(i),c,.95) for i,c in enumerate([
        (.025,.075,.045),(.035,.10,.060),(.045,.125,.075)])]
    old_state=g.R.getstate();g.R.seed(20261124)
    def crown(name,c,r,mat):
        n=10;lat=6;vs=[(c[0],c[1],c[2]+r[2])]
        for j in range(1,lat):
            t=math.pi*j/lat
            for i in range(n):
                a=math.tau*i/n;f=1+.035*math.sin(3*a+j)
                vs.append((c[0]+r[0]*math.sin(t)*math.cos(a)*f,c[1]+r[1]*math.sin(t)*math.sin(a)*f,c[2]+r[2]*math.cos(t)))
        bottom=len(vs);vs.append((c[0],c[1],c[2]-r[2]))
        fs=[(0,1+i,1+(i+1)%n) for i in range(n)]
        for j in range(lat-2):
            for i in range(n):
                a=1+j*n+i;b=1+j*n+(i+1)%n;fs.append((a,a+n,b+n,b))
        fs += [(bottom,1+(lat-2)*n+(i+1)%n,1+(lat-2)*n+i) for i in range(n)]
        H.mesh(name,vs,fs,mat)
    def leaves(name,c,r,count,materials=greens):
        for _ in range(count):
            a=rng.random()*math.tau;z=rng.uniform(-.15,1);q=math.sqrt(1-z*z)
            g.leaf(name,c[0]+r[0]*q*math.cos(a),c[1]+r[1]*q*math.sin(a),c[2]+r[2]*z,rng.uniform(.045,.085),rng.choice(materials),.52)
    def tuft(name,c,r,mat):
        # Small faceted leaf clusters, not large smooth canopy balloons.
        t=(1+math.sqrt(5))/2
        raw=[(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)]
        angle=rng.random()*math.tau;cs=math.cos(angle);sn=math.sin(angle);vs=[]
        for xx,yy,zz in raw:
            scale=1/math.sqrt(1+t*t);u=xx*scale*r[0];v=yy*scale*r[1]
            vs.append((c[0]+u*cs-v*sn,c[1]+u*sn+v*cs,c[2]+zz*scale*r[2]))
        fs=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
        H.mesh(name,vs,fs,mat)
    def foliage_volume(name,c,r,count,materials):
        for _ in range(count):
            az=rng.random()*math.tau;zz=rng.uniform(-1,1);rad=rng.random()**(1/3);q=math.sqrt(1-zz*zz)
            p=(c[0]+r[0]*rad*q*math.cos(az),c[1]+r[1]*rad*q*math.sin(az),c[2]+r[2]*rad*zz)
            rr=rng.uniform(.12,.23)
            tuft(name,p,(rr,rr*.8,rr*.40),rng.choice(materials))
    def shrub(x,y,rx,ry,h):
        c=(x,y,.15+h*.5);rad=(rx,ry,h*.5)
        crown('vegetation courtyard shrub crown',c,(rx*.74,ry*.74,h*.36),greens[0])
        for _ in range(95):
            az=rng.random()*math.tau;zz=rng.uniform(-.1,1);q=math.sqrt(1-zz*zz)
            p=(x+rx*q*math.cos(az),y+ry*q*math.sin(az),c[2]+rad[2]*zz)
            tuft('vegetation courtyard shrub leaves',p,(.16,.13,.10),rng.choice(greens))
    # Central west-bed conifer: tiered branches and coherent needle clusters,
    # rather than large disconnected paper-like leaves.
    x,y,h=-6.3,-19.,11.2
    H.rod('vegetation courtyard cedar trunk',(x,y,.12),(x+.12,y+.06,h),.27,H.M['bark'],.045,n=14)
    for level in range(10):
        z=2.3+level*.85;radius=3.8*(1-level/11)**.85
        foliage_volume('vegetation courtyard cedar leaves',(x,y,z),(radius*.4,radius*.4,.42),35,needle)
        for j in range(7):
            a=j*math.tau/7+level*.43+rng.uniform(-.14,.14);rr=radius*rng.uniform(.85,1.1)
            end=(x+rr*math.cos(a),y+rr*math.sin(a),z-rng.uniform(.18,.40))
            H.rod('vegetation courtyard cedar branches',(x,y,z+.12),end,.055,H.M['bark'],.012,n=7)
            for f in [.52,.90]:
                c=(x+(end[0]-x)*f,y+(end[1]-y)*f,z+.08-.25*f)
                rad=(max(.22,radius*.30),max(.20,radius*.24),.27+.11*(1-level/11))
                foliage_volume('vegetation courtyard cedar leaves',c,rad,42,needle)
    foliage_volume('vegetation courtyard cedar leaves',(x+.12,y,10.6),(.28,.28,.75),50,needle)
    # Five palms observed along the second-building frontage; narrow trunks
    # with coherent segmented fans. Avoid the old floating bark rings.
    for ix,(x,h) in enumerate([(-9.8,6.6),(-4.5,7.1),(1,6.2),(10,7.4),(15,6.8)]):
        y=-27.7;top=Vector((x+.08,y+.05,h))
        H.rod('vegetation courtyard palm trunk',(x,y,.12),top,.16,bark,.105,n=14)
        for k in range(int(h*5)):
            z=.16+k*.19;t=z/h;cx=x+.08*t;cy=y+.05*t;rr=.16-.055*t
            g.ring('vegetation courtyard palm bark',cx,cy,rr+.007,rr+.007,.012,z,.016,bark,n=10)
        for j in range(14):
            a=j*2.399+ix*.31;v=Vector((math.cos(a),math.sin(a),0));u=Vector((-math.sin(a),math.cos(a),0))
            base=top+v*rng.uniform(.28,.52)+Vector((0,0,rng.uniform(-.25,.35)))
            H.rod('vegetation courtyard palm frond stem',top,base,.018,bark,.012,n=6)
            vs=[tuple(base)];n=18;length=rng.uniform(.60,.85)
            for k in range(n+1):
                t=-1.22+2.44*k/n;rad=length*(.93+.07*math.cos(3*t))
                q=base+(v*math.cos(t)+u*math.sin(t))*rad+Vector((0,0,-.16-.14*abs(t)))
                vs.extend([tuple(base+(q-base)*.38+Vector((0,0,.05))),tuple(q)])
            fs=[]
            for k in range(n):
                lo=1+2*k;hi=lo+2
                fs.extend([(0,lo,hi),(lo,lo+1,hi+1,hi)])
            H.mesh('vegetation courtyard palm fan leaves',vs,fs,rng.choice(greens))
    # Low oval hedge around the sculpture, with an open centre. Rounded
    # cross-section gives the clipped mass continuity even at distant LODs.
    section=[(4.85,2.75,.18),(4.9,2.8,.65),(4.7,2.6,.95),(4.35,2.3,1.02),
             (3.75,1.7,1.0),(3.55,1.5,.8),(3.55,1.5,.18)]
    vs=[];n=64
    for i in range(n):
        a=i*math.tau/n
        for rx,ry,z in section:vs.append((6+rx*math.cos(a),-10+ry*math.sin(a),z+.025*math.sin(5*a)))
    fs=[];m=len(section)
    for i in range(n):
        for j in range(m):fs.append((i*m+j,((i+1)%n)*m+j,((i+1)%n)*m+(j+1)%m,i*m+(j+1)%m))
    H.mesh('vegetation courtyard clipped hedge crown',vs,fs,greens[1])
    for i in range(128):
        a=i*math.tau/128
        for rx,ry,z in [(4.8,2.7,.62),(4.65,2.5,.92),(3.65,1.62,.8)]:
            tuft('vegetation courtyard clipped hedge leaves',(6+rx*math.cos(a),-10+ry*math.sin(a),z+rng.uniform(-.06,.06)),(.23,.20,.18),rng.choice(greens))
    for i in range(72):
        a=i*math.tau/72;c=(6+4.45*math.cos(a),-10+2.3*math.sin(a),.90)
        leaves('vegetation courtyard clipped hedge leaves',c,(.48,.42,.22),28)
    shrub(4.5,-9.8,.75,.65,1.25);shrub(7.7,-10.2,.85,.6,1.1)
    # Western island: preserve a visible lawn area between a few larger
    # clipped shrubs, smaller edge planting, and the conifer trunk.
    for p in [(-8.5,-16.2,1.45,1.2,1.5),(-4.5,-17,1.25,.95,1.15),
              (-7.8,-21.5,1.15,.85,.95),(-4.7,-21.8,.95,.8,.8)]:shrub(*p)
    for lo,hi in [(-12.3,3.09),(6.91,26.44)]:
        count=max(1,int((hi-lo)/1.25))
        for j in range(count):shrub(lo+.65+j*(hi-lo-1.3)/max(1,count-1),-27.72,.60,.60,.65+rng.uniform(-.06,.08))
    # Groundcover tufts confined to bed interiors (not planted in walkways).
    for cx,cy,rx,ry in [(6,-10,5.3,3.1),(-6.6,-18.6,4.1,4.6)]:
        for _ in range(95):
            a=rng.random()*math.tau;rad=math.sqrt(rng.random());x=cx+rx*rad*math.cos(a);y=cy+ry*rad*math.sin(a)
            if abs(x-6)<.70 and abs(y+10)<.70:continue
            for j in range(7):
                angle=j*2.399;hh=rng.uniform(.12,.28);u=Vector((math.cos(angle),math.sin(angle),0));v=Vector((-u.y,u.x,0))*.015
                base=Vector((x,y,.15));mid=base+u*.08+Vector((0,0,hh*.7));tip=base+u*.16+Vector((0,0,hh))
                H.mesh('vegetation courtyard groundcover leaves',[tuple(base-v),tuple(base+v),tuple(mid+v*.6),tuple(mid-v*.6),tuple(tip)],[(0,1,2,3),(3,2,4)],rng.choice(greens))
    g.R.setstate(old_state)
