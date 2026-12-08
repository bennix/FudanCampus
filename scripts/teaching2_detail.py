"""Second teaching building only: November field-photo geometry and native PBR.

No photographs are painted onto walls. Sizes remain estimated; source feature
references are written with the model so uncertain placement stays explicit.
"""
import math
import json
import bpy
import numpy as np


def image_node(mat, name, rgb, noncolor=False):
    height,width=rgb.shape[:2]
    rgba=np.ones((height,width,4),dtype=np.float32);rgba[:,:,:3]=np.clip(rgb,0,1)
    im=bpy.data.images.new(name,width=width,height=height)
    im.colorspace_settings.name='Non-Color' if noncolor else 'sRGB'
    im.pixels.foreach_set(rgba.ravel());im.pack()
    node=mat.node_tree.nodes.new('ShaderNodeTexImage');node.image=im
    node.interpolation='Linear';node.extension='REPEAT'
    return node


def textured(name, rgb, height, roughness, metres):
    mat=H.material(name,tuple(float(x) for x in rgb.mean(axis=(0,1))))
    mat['uv_scale']=1.;mat['uv_metres']=list(metres)
    nodes=mat.node_tree.nodes;links=mat.node_tree.links;p=nodes.get('Principled BSDF')
    color=image_node(mat,name+' color',rgb);links.new(color.outputs['Color'],p.inputs['Base Color'])
    # Physical tangent-space normal map, embedded in GLB (not a Blender-only bump).
    dx=(np.roll(height,-1,axis=1)-np.roll(height,1,axis=1))/(2*metres[0]/height.shape[1])
    dy=(np.roll(height,-1,axis=0)-np.roll(height,1,axis=0))/(2*metres[1]/height.shape[0])
    normal=np.stack([-dx,-dy,np.ones_like(dx)],axis=2)
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    nt=image_node(mat,name+' normal',normal*.5+.5,True)
    nm=nodes.new('ShaderNodeNormalMap');links.new(nt.outputs['Color'],nm.inputs['Color']);links.new(nm.outputs['Normal'],p.inputs['Normal'])
    rt=image_node(mat,name+' roughness',np.repeat(roughness[:,:,None],3,axis=2),True)
    links.new(rt.outputs['Color'],p.inputs['Roughness'])
    return mat


def materials():
    rng=np.random.default_rng(20261105)
    def soft_noise(shape,nx,ny):
        grid=rng.normal(0,1,(ny+1,nx+1));grid[-1]=grid[0];grid[:,-1]=grid[:,0]
        fy,fx=np.meshgrid(np.arange(shape[0])*ny/shape[0],np.arange(shape[1])*nx/shape[1],indexing='ij')
        iy=fy.astype(int);ix=fx.astype(int);dy=fy-iy;dx=fx-ix
        return (grid[iy,ix]*(1-dx)+grid[iy,ix+1]*dx)*(1-dy)+(grid[iy+1,ix]*(1-dx)+grid[iy+1,ix+1]*dx)*dy
    yy,xx=np.mgrid[:1024,:2048];row=yy//64
    sx=(xx+(row%2)*128)%256;sy=yy%64;col=((xx+(row%2)*128)//256)%8
    mortar=(sx<6)|(sy<6)
    factor=rng.uniform(.975,1.025,(16,8))[row,col]
    grain=rng.normal(0,.004,xx.shape)
    # Thin terracotta courses, light recessed mortar: 240 x 63 mm incl. joint.
    weather=soft_noise(xx.shape,14,6)*.004
    rgb=np.array([.57,.345,.30])[None,None,:]*factor[:,:,None]+(grain+weather)[:,:,None]
    rgb[mortar]=np.array([.51,.46,.41])+grain[mortar,None]*.5
    bevel=np.clip(np.minimum.reduce([sx-6,255-sx,sy-6,63-sy])/4,0,1)
    height=bevel*.0012+rng.normal(0,.000045,xx.shape)*(~mortar)
    rough=np.where(mortar,.95,.78)+rng.normal(0,.018,xx.shape)
    M['brick']=textured('T2 field terracotta 240x63mm',rgb,height,rough,(1.92,1.008))
    for key,title,color,roughness in [('ivory','T2 aged cream plaster',(.73,.73,.68),.88),('stone','T2 worn concrete',(.46,.48,.46),.92),('plinth','T2 damp base render',(.55,.56,.51),.95)]:
        yy,xx=np.mgrid[:512,:512];noise=rng.normal(0,.009,xx.shape)
        streak=soft_noise(xx.shape,23,3)*.007+soft_noise(xx.shape,4,5)*.008
        if key=='plinth':streak-=.09*(1-yy/512)**2
        rgb=np.array(color)[None,None,:]+(noise+streak)[:,:,None]
        M[key]=textured(title,rgb,rng.normal(0,.00010,xx.shape),np.clip(roughness+noise,0,1),(1.6,1.6))
    M['white']=M['ivory']
    M['frame']=H.material('T2 dark anodized aluminium',(.105,.125,.12),.33,.62)
    M['metal']=H.material('T2 brushed stainless handrail',(.56,.59,.58),.31,.82)
    M['glass']=[H.material('T2 tinted reflective glass '+str(i),c,.19,.18) for i,c in enumerate([(.12,.21,.23),(.16,.25,.26),(.10,.18,.20),(.20,.27,.27)])]
    # Soft reflected-sky/foliage variation; window geometry still provides frames,
    # sash handles and interior curtains. This is not a photograph decal.
    yy,xx=np.mgrid[:512,:512];cloud=soft_noise(xx.shape,7,5);canopy=soft_noise(xx.shape,18,12)
    tint=np.array([.16,.24,.25])[None,None,:]+(cloud*.025+canopy*.012+yy/512*.035)[:,:,None]
    first=image_node(M['glass'][0],'T2 subdued environmental glass variation',tint)
    for i,mat in enumerate(M['glass']):
        tex=first if i==0 else mat.node_tree.nodes.new('ShaderNodeTexImage')
        tex.image=first.image;mat['uv_scale']=1.;mat['uv_metres']=[3.2,3.4]
        mat.node_tree.links.new(tex.outputs['Color'],mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
    M['curtain']=H.material('T2 faded blue curtains',(.39,.48,.47),.98)
    M['interior']=H.material('T2 recessed vestibule plaster',(.42,.46,.44),.94)
    M['light']=H.material('T2 ceiling luminaire',(.86,.89,.81),.7)
    p=M['light'].node_tree.nodes.get('Principled BSDF');p.inputs['Emission Color'].default_value=(.55,.62,.49,1);p.inputs['Emission Strength'].default_value=.35


def rail(name,a,b,height=.98):
    for z in [.28,.61,height]:rod(name+' horizontal bar',(a[0],a[1],a[2]+z),(b[0],b[1],b[2]+z),.018 if z<height else .027,M['metal'],n=10)
    length=math.hypot(b[0]-a[0],b[1]-a[1]);n=max(1,math.ceil(length/1.1))
    for i in range(n+1):
        t=i/n;p=tuple(a[j]*(1-t)+b[j]*t for j in range(3))
        rod(name+' post',p,(p[0],p[1],p[2]+height),.023,M['metal'],n=10)
        box(name+' foot plate',p[0],p[1],p[2]+.018,.12,.12,.035,M['metal'])


def flight(name,a,b,width,steps,handrails=True):
    finish=M['ivory'] if 'east stair' in name else M['stone']
    a=np.array(a,dtype=float);b=np.array(b,dtype=float);d=b-a;run=np.linalg.norm(d[:2]);u=d[:2]/run
    angle=math.atan2(u[1],u[0]);side=np.array([-u[1],u[0]])
    # Discrete tread/riser geometry with a continuous inclined concrete waist.
    for i in range(steps):
        p=a+(b-a)*(i+.5)/steps;top=a[2]+(i+1)*d[2]/steps
        box(name+' tread and riser',p[0],p[1],top-(d[2]/steps+.18)/2,run/steps+.003,width,d[2]/steps+.18,finish,angle)
        box(name+' worn tread nosing',p[0]+u[0]*run/steps*.46,p[1]+u[1]*run/steps*.46,top+.006,.035,width,.012,M['ivory'],angle)
        for offset in [.045,.085]:
            box(name+' anti slip groove',p[0]+u[0]*(run/steps*.46-offset),p[1]+u[1]*(run/steps*.46-offset),top+.013,.012,width-.12,.008,M['dark'],angle)
    vs=[]
    for p in [a,b]:
        for z in [-.23,-.08]:
            for sign in [-1,1]:vs.append((p[0]+sign*side[0]*width/2,p[1]+sign*side[1]*width/2,p[2]+z))
    mesh(name+' structural waist',vs,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],finish)
    for sign in ([-1,1] if handrails else []):
        off=side*(width/2-.04)*sign
        rail(name+' rail',tuple(a+np.array([off[0],off[1],0])),tuple(b+np.array([off[0],off[1],0])))


def doorway(name,x,y,z,w=2.15,h=2.6,angle=0,opened=True):
    # Build facing south, then rotate once. The opening remains recessed, with
    # an actual leaf angle, threshold, frame depth and a small visible vestibule.
    prefix='Teaching2 '+name
    box(prefix+' vestibule floor',0,1.0,z+.03,w,2.3,.10,M['stone'])
    box(prefix+' vestibule back',0,2.15,z+h/2,w,.12,h,M['interior'])
    for s in [-1,1]:
        box(prefix+' inner side',s*w/2,1.0,z+h/2,.10,2.2,h,M['ivory'])
        box(prefix+' outer jamb',s*(w/2+.055),0,z+h/2,.10,.22,h+.12,M['frame'])
    box(prefix+' lintel',0,0,z+h,w+.20,.24,.10,M['frame'])
    box(prefix+' threshold',0,-.12,z+.04,w+.25,.45,.08,M['stone'])
    box(prefix+' door transom glass',0,.02,z+h-.23,w,.045,.38,M['glass'][2])
    box(prefix+' transom rail',0,-.04,z+h-.44,w,.09,.045,M['frame'])
    for side in [-1,1]:
        leafw=w/2-.04;theta=math.radians(62 if opened and side==-1 else 0)
        # Left leaf swings inward; right remains shut. Handles are geometrical.
        pivot=-w/2 if side==-1 else .02
        def pt(u,v,zz):return (pivot+u*math.cos(theta)-v*math.sin(theta),u*math.sin(theta)+v*math.cos(theta),zz)
        cx,cy,cz=pt(leafw/2,0,z+(h-.48)/2)
        box(prefix+' glazed door leaf',cx,cy,cz,leafw,.035,h-.53,M['glass'][1],theta)
        for u in [0,leafw]:
            q=pt(u,-.025,z+(h-.48)/2);box(prefix+' leaf stile',*q,.055,.09,h-.48,M['frame'],theta)
        for zz in [z+.05,z+1.05,z+h-.48]:
            q=pt(leafw/2,-.025,zz);box(prefix+' leaf cross rail',*q,leafw,.09,.055,M['frame'],theta)
        rod(prefix+' pull handle',pt(leafw-.12,-.10,z+.85),pt(leafw-.12,-.10,z+1.35),.018,M['metal'],n=10)
    box(prefix+' ceiling light',0,.8,z+h-.12,.25,.8,.045,M['light'])
    H.transform_buffers(prefix,lambda v:(x+v[0]*math.cos(angle)-v[1]*math.sin(angle),y+v[0]*math.sin(angle)+v[1]*math.cos(angle),v[2]))


def facade(name,centres,y,pitch,entry=None,aprons=(),angle=0,origin=(0,0),field_south=False):
    prefix='Teaching2 '+name
    for i,x in enumerate(centres):
        door=(i==entry)
        for row in range(3):
            base=row*3.4
            # Explicit wall panels around apertures, with lower plinth and deep reveals.
            width=2.35 if not door else 2.15
            lo=(.62 if row==0 else .92) if field_south else (.45 if row==0 else .38)
            hi=3.10 if row==2 else 2.85
            if door and row==0:lo=.10;hi=2.8
            for s in [-1,1]:box(prefix+' brick pier',x+s*(pitch+width)/4,y+.20,base+1.7,(pitch-width)/2,.50,3.4,M['brick'])
            box(prefix+' window head masonry',x,y+.20,base+(hi+3.4)/2,width,.50,3.4-hi,M['ivory'] if field_south and i in aprons and row<2 else M['brick'])
            if lo>0:box(prefix+' apron',x,y+.18,base+lo/2,width,.48,lo,M['ivory'] if i in aprons and row else M['brick'])
            if door and row==0:continue
            H.window(x,y-.06,base+(lo+hi)/2,width,hi-lo,cols=2,transom=.62,curtains=(i+row)%3!=0,name=prefix+' framed window')
            # Projecting apron, distinct from repeated window glass.
            if i in aprons and row<2:
                # Full inter-storey infill, flush with deep window reveals; no glass overlap.
                low=base+hi+.06;high=base+3.4+(.92 if field_south else .38)-.06
                box(prefix+' pale vertical bay apron',x,y-.045,(low+high)/2,width,.10,high-low,M['ivory'])
            # Slim secondary frames and actual lower sash pulls.
            for dx in [-.09,.09]:rod(prefix+' sash handle',(x+dx,y-.17,base+1.45),(x+dx,y-.17,base+1.61),.009,M['metal'],n=6)
            if (i+row)%4==1:
                box(prefix+' interior light',x,y+.10,base+2.50,.72,.025,.055,M['light'])
        if not door:box(prefix+' weathered base',x,y-.075,.22,pitch,.10,.44,M['plinth'])
    H.transform_buffers(prefix,lambda v:(origin[0]+v[0]*math.cos(angle)-v[1]*math.sin(angle),origin[1]+v[0]*math.sin(angle)+v[1]*math.cos(angle),v[2]))


def pipe(x,y,top=9.8):
    # Visible stepped AC service lines and clamps, separate from rainwater leaders.
    pts=[(x,y,.35),(x,y,3.55),(x+.20,y,3.55),(x+.20,y,4.05),(x,y,4.05),(x,y,top)]
    for a,b in zip(pts,pts[1:]):rod('Teaching2 cream service conduit',a,b,.022,M['ivory'],n=8)
    for z in [1,2.8,4.6,6.5,8.5]:box('Teaching2 conduit clamp',x,y,z,.09,.075,.035,M['metal'])


def east_stair():
    # User-confirmed order across east opening:
    # sidewall / landing / column / inclined flights / column / landing / sidewall.
    # Narrower than the classroom bar; dimensions remain estimated from photos.
    height=9.85
    wall_start,wall_end=22.4,25.6
    south,north,thick=2.,8.,.34
    for side,y,inside in [('south',south,1),('north',north,-1)]:
        box('Teaching2 east stair '+side+' full sidewall',24.0,y,height/2,3.2,thick,height,M['brick'])
        box('Teaching2 east stair '+side+' inner plaster',24.0,y+inside*.182,height/2,3.12,.024,height-.04,M['ivory'])
        box('Teaching2 east stair '+side+' wall base',24.0,y-inside*.19,.20,3.2,.04,.40,M['plinth'])
    for side,lo,hi in [('south',0,2.75),('north',7.25,10)]:
        box('Teaching2 east main '+side+' shoulder',21.4,(lo+hi)/2,5.1,.36,hi-lo,10.2,M['brick'])
    for side,y in [('south',2.75),('north',7.25)]:
        box('Teaching2 east recessed neck '+side,21.9,y,height/2,1.0,.26,height,M['brick'])
    # Access door lies within the southern full-floor landing, behind the stairs.
    door_y,door_width=3.45,1.10
    for lo,hi in [(2.75,door_y-door_width/2),(door_y+door_width/2,7.25)]:
        if hi-lo>.001:box('Teaching2 east stair inner wall',21.4,(lo+hi)/2,5.1,.32,hi-lo,10.2,M['ivory'])
    # TWO white facade columns, flanking the diagonal flight bay, not one central post.
    for side,y in [('south',3.45),('north',6.55)]:
        box('Teaching2 east open gallery '+side+' column',25.54,y,height/2,.30,.30,height,M['ivory'])
    for level in range(3):
        z=.12+level*3.4
        box('Teaching2 east stair doorway head',21.4,door_y,z+2.93,.32,door_width,.74,M['ivory'])
        # Door connector may reach 3.9 behind the inner flight; keep notch unfilled.
        box('Teaching2 east stair neck landing',21.99,3.45,z-.12,1.18,1.20,.24,M['ivory'])
        box('Teaching2 east stair full landing',23.99,2.90,z-.12,2.82,1.40,.24,M['ivory'])
        box('Teaching2 east landing rear connection',22.59,3.82,z-.12,.38,.44,.24,M['ivory'])
        doorway('east stair level '+str(level)+' entrance',21.64,door_y,z,door_width,2.55,math.pi/2,opened=False)
        if level<2:
            flight('Teaching2 east stair outward flight '+str(level),(23.25,3.6,z),(23.25,6.4,z+1.7),1.15,10)
            box('Teaching2 east stair half landing',23.99,7.10,z+1.58,2.82,1.40,.24,M['ivory'])
            flight('Teaching2 east stair return flight '+str(level),(24.78,6.4,z+1.7),(24.78,3.6,z+3.4),1.15,10)
            rail('Teaching2 east stair half landing guard',(22.64,7.74,z+1.7),(25.3,7.74,z+1.7))
            for x in [22.64,25.3]:rail('Teaching2 east stair half landing side guard',(x,6.4,z+1.7),(x,7.74,z+1.7))
            box('Teaching2 east half landing fascia',25.38,7.10,z+1.54,.30,1.40,.32,M['ivory'])
        if level:
            box('Teaching2 east gallery floor fascia',25.38,2.90,z-.16,.30,1.40,.32,M['ivory'])
            rail('Teaching2 east open gallery landing guard',(25.3,2.26,z),(25.3,3.60,z))
            rail('Teaching2 east landing well guard',(23.825,3.60,z),(24.205,3.60,z))
    # Continuous opaque roof on BOTH main volume and stair attachment. Narrower eaves.
    box('Teaching2 east stair roof soffit',24.01,5,height,3.5,6.70,.24,M['ivory'])
    box('Teaching2 east stair roof weathering',24.01,5,height+.15,3.3,6.48,.08,M['roof'])
    for y in [1.65,8.35]:box('Teaching2 east stair eave lip',24.01,y,height+.15,3.5,.12,.25,M['ivory'])
    for x in [22.26,25.76]:box('Teaching2 east stair eave lip',x,5,height+.15,.12,6.70,.25,M['ivory'])
    box('Teaching2 east neck roof soffit',21.9,5,height,1.0,4.50,.24,M['ivory'])
    box('Teaching2 east neck roof weathering',21.9,5,height+.15,1.0,4.50,.08,M['roof'])
    box('Teaching2 east stair entrance pavement',26.2,2.9,.035,1.8,2.8,.07,M['stone'])
    # No pipe on the stair's south sidewall. Only the photographed recessed-joint leader.
    x,y=21.63,2.48
    rod('Teaching2 east recess rain leader',(x,y,.30),(x,y,9.65),.055,M['stone'],n=12)
    for z in [.7,2.3,3.2,5.9,7.7,9.3]:box('Teaching2 east recess pipe collar',x,y,z,.15,.14,.055,M['metal'])
    rod('Teaching2 east recess pipe outlet',(x,y,.30),(x,y-.28,.15),.055,M['stone'],n=12)


def west_stair():
    # User correction 2026-11-15 r2: the exterior straight stair is on the
    # NORTH wall. Facing south from the court, low door is left/east and
    # upper door right/west. Move openings, platforms and canopy together.
    # Keep the photographed paved stair approach north of the existing planted
    # island; the hall still joins the west return over y=27..29.
    x0,x1,y0,y1=-14.4,-3.,27.,32.
    # North end of the continuous low wing; remove the unsupported transverse
    # box and its internal south wall. Author observed stair assembly below,
    # then fit the whole wall/doors/flights to the end of the low wing.
    fixed=set(H.g.B)
    # Author locally then rotate ONLY the door/stair assembly to the north.
    # South facade split around two real openings, not glass pasted onto masonry.
    doors=[(-12.8,.72,1.5,2.55),(-4.6,3.52,1.6,2.55)]
    boundaries=[x0]+sorted([x-w/2 for x,z,w,h in doors]+[x+w/2 for x,z,w,h in doors])+[x1]
    for lo,hi in zip(boundaries,boundaries[1:]):
        mid=(lo+hi)/2;opening=next((a for a in doors if abs(mid-a[0])<a[2]/2),None)
        if opening:
            x,z,w,h=opening
            if z>.01:box('Teaching2 west hall south lower masonry',mid,y0+.15,z/2,hi-lo,.40,z,M['brick'])
            box('Teaching2 west hall south upper masonry',mid,y0+.15,(z+h+6.8)/2,hi-lo,.40,6.8-z-h,M['brick'])
        else:box('Teaching2 west hall south blank brick',mid,y0+.15,3.4,hi-lo,.40,6.8,M['brick'])
    doorway('west hall lower entrance',-12.8,y0-.05,.72,1.5,2.55)
    doorway('west hall upper entrance',-4.6,y0-.05,3.52,1.6,2.55)
    box('Teaching2 west stair upper door canopy',-4.6,y0-.55,6.22,2.10,1.35,.16,M['stone'])
    box('Teaching2 west stair lower door canopy',-12.8,y0-.45,3.52,2.05,1.2,.15,M['stone'])
    for x in [-13.65,-11.95]:rod('Teaching2 west canopy bracket',(x,y0-.08,3.0),(x,y0-.95,3.45),.022,M['metal'])
    # Video 11, 15 and 16 s shows two collinear flights separated by a
    # horizontal rest, and a raised lower-door landing. Not one slope.
    box('Teaching2 west stair lower landing',-12.85,y0-.85,.62,1.9,1.35,.20,M['stone'])
    box('Teaching2 west stair lower landing support',-12.85,y0-.85,.26,1.85,1.28,.52,M['ivory'])
    flight('Teaching2 west south straight stair lower',(-11.9,y0-.85,.72),(-9.85,y0-.85,1.74),1.35,6)
    box('Teaching2 west stair intermediate landing',-9.30,y0-.85,1.64,1.1,1.35,.20,M['stone'])
    for y in [y0-1.485,y0-.215]:rail('Teaching2 west intermediate landing guard',(-9.85,y,1.74),(-8.75,y,1.74))
    flight('Teaching2 west south straight stair upper',(-8.75,y0-.85,1.74),(-5.6,y0-.85,3.52),1.35,10)
    # Short ground approach, direction/step count inferred where parked bikes
    # obscure the foot; kept separate from the observed two-flight topology.
    # User group d537b55, 19.8s: short access steps enter from the EAST end,
    # parallel to the brick wall; the landing has a continuous front guard.
    flight('Teaching2 west lower landing ground approach',(-14.925,y0-.85,.04),(-13.8,y0-.85,.72),1.25,4,handrails=False)
    rail('Teaching2 west lower landing front guard',(-13.80,y0-1.485,.72),(-11.90,y0-1.485,.72))
    box('Teaching2 west south stair top landing',-4.65,y0-.85,3.42,1.9,1.35,.20,M['stone'])
    rail('Teaching2 west stair top guard',(-5.6,y0-1.55,3.52),(-3.7,y0-1.55,3.52))
    rail('Teaching2 west stair end guard',(-3.7,y0-1.55,3.52),(-3.7,y0-.20,3.52))
    for lo,hi in [(x0,-13.55),(-12.05,x1)]:box('Teaching2 west hall weathered base',(lo+hi)/2,y0-.10,.23,hi-lo,.12,.46,M['ivory'])
    for key in list(H.g.B):
        if key in fixed:continue
        verts,faces=H.g.B.pop(key)
        name=key[0].replace('west south','west north').replace('hall south','hall north')
        H.g.B[(name,key[1])]=([(x0+x1-x,y0+y1-y,z) for x,y,z in verts],faces)
    box('Teaching2 north stair approach pavement',-8.7,33.7,.04,11.4,3.4,.08,M['stone'])
    for key in list(H.g.B):
        if key in fixed:continue
        verts,faces=H.g.B[key]
        H.g.B[key]=([(-21.6+(x+14.4)*10.8/11.4,y,z) for x,y,z in verts],faces)



def north_court_structure():
    """Court video 51–65s: projecting room bays beside a recessed stair entrance.

    Video sequence has several recessed bays EAST of the projection.
    Reposition the old, unverified entrance anchor; depths remain estimates.
    The alternating brick piers and recessed infill are full wall geometry.
    """
    for i,x in enumerate([-12.6+j*3.6 for j in range(11)]):
        if i==0:continue  # connected west wing occupies this former facade bay
        if i==1:
            box('Teaching2 north west wing junction masonry',-8.25,9.5,3.4,2.1,.4,6.8,M['brick'])
            prefix='Teaching2 north west upper corner window'
            H.bay(9,-9.7,8.5,3.6,3.4,2.35,2.35,name=prefix)
            H.transform_buffers(prefix,lambda v:(-v[0],-v[1],v[2]))
            continue
        projected=i in (6,7)  # two room bays east of the entrance
        front=11.15 if projected else 9.7
        left,right=x-1.8,x+1.8
        if i==5:
            # Landing lights are vertically different from classroom windows;
            # the image does not establish the hidden internal stair geometry.
            y=9.45
            openings=[(x,1.40,2.15,2.6),(x,4.13,2.35,1.10),
                      (x,5.66,2.35,1.10),(x,7.87,2.35,1.55),
                      (x,9.35,2.35,.70)]
            H.wall_with_openings('Teaching2 north entry recessed infill',left,right,0,10.2,y-.20,.40,openings,M['brick'])
            doorway('north court entrance',x,y,.12,2.15,2.6,math.pi)
            for j,(cx,cz,w,h) in enumerate(openings[1:]):
                prefix='Teaching2 north stair landing light '+str(j)
                H.window(-cx,-y,cz,w,h,cols=2,transom=.30,name=prefix)
                H.transform_buffers(prefix,lambda v:(-v[0],-v[1],v[2]))
            for z,h in [(3.12,.82),(4.90,.38),(6.80,1.05),(8.82,.27)]:
                box('Teaching2 north stair pale spandrel',x,y+.035,z,2.35,.12,h,M['ivory'])
            # Solid jamb returns, floor and soffit make the recess a space.
            for xx in [left+.20,right-.20]:
                box('Teaching2 north entry deep return',xx,10.30,5.1,.40,1.70,10.2,M['brick'])
            box('Teaching2 north entry threshold landing',x,10.38,.06,3.2,1.92,.12,M['stone'])
            box('Teaching2 north entry recess soffit',x,10.20,2.99,3.2,1.50,.16,M['ivory'])
            continue
        openings=[(x,row*3.4+1.65,2.35,2.35) for row in range(3)]
        H.wall_with_openings('Teaching2 north '+('projecting room wall' if projected else 'recessed room wall'),left,right,0,10.2,front-.20,.40,openings,M['brick'])
        for row in range(3):
            prefix='Teaching2 north court room window '+str(i)+' '+str(row)
            H.window(-x,-front,row*3.4+1.65,2.35,2.35,cols=2,transom=.62,curtains=(i+row)%3!=0,name=prefix)
            H.transform_buffers(prefix,lambda v:(-v[0],-v[1],v[2]))
            if not projected and row<2:
                box('Teaching2 north recessed pale spandrel',x,front+.035,row*3.4+3.35,2.35,.12,1.04,M['ivory'])
        box('Teaching2 north stepped plinth',x,front+.035,.22,3.6,.12,.44,M['plinth'])
    # Deep vertical brick piers frame recessed bays; not pasted-on color strips.
    for x in [-7.2,-3.6,0,3.6,18,21.6,25.2]:
        box('Teaching2 north continuous brick pier',x,10.05,5.1,.46,.90,10.2,M['brick'])
        box('Teaching2 north pier stone foot',x,10.08,.22,.50,.96,.44,M['plinth'])
    box('Teaching2 north projection east return',14.4,10.425,5.1,.40,1.45,10.2,M['brick'])
    for z in [0,3.4,6.8]:
        # Extend only into the projecting rooms. The entry is a recess, not
        # stacked exterior balconies; terminate slab edges inside brickwork.
        box('Teaching2 north projection connected floor',10.8,10.475,z,7.2,.95,.20,M['stone'])
    # Overhanging head band visible over the recessed portions.
    for lo,hi in [(-9.3,3.6),(14.4,25.2)]:
        box('Teaching2 north recessed header soffit',(lo+hi)/2,10.05,9.87,hi-lo,.90,.22,M['stone'])


def build(host):
    global H,M,box,rod,mesh
    H=host;M=H.M;box=H.box;rod=H.rod;mesh=H.mesh
    materials()
    centres=[-19.8+i*3.6 for i in range(14)]
    facade('red brick frontage',centres[:-1],0,3.6,entry=9,aprons=[3,9,10,11,12],field_south=True)
    # Preserve the last window/AC anchor; add actual blank masonry before the corner.
    box('Teaching2 east tower frontage joint',26.9,.18,5.1,3.4,.40,10.2,M['brick'])
    box('Teaching2 east north end extension',26.9,9.82,5.1,3.4,.40,10.2,M['brick'])
    box('Teaching2 east frontage base extension',26.9,-.075,.22,3.4,.10,.44,M['plinth'])
    doorway('south garden entrance',12.6,-.08,.12,2.15,2.6)
    box('Teaching2 south entrance approach',12.6,-2.9,.06,2.5,5.4,.12,M['stone'])
    for x in [11.3,13.9]:box('Teaching2 south approach brick edging',x,-2.9,.10,.14,5.4,.20,M['brick'])
    # North garden-facing classroom wall and its separate ground entrance.
    north_court_structure()
    box('Teaching2 floor slab',3.5,5,0,50.2,10,.20,M['stone'])
    for row in [1,2]:
        H.footprint_slab('Teaching2 floor slab',[(-21.6,0),(28.6,0),(28.6,10),(7.2,10),(7.2,9.25),(3.6,9.25),(3.6,10),(-21.6,10)],row*3.4,.20,M['stone'])
    # Roofs are generated after the return, using two coherent height zones.
    # West return. Stair hall windows are not counted as extra occupied floors.
    # User group 7d92e484: preserve high/low volumes, correct the western
    # entrance bay's masonry margins and the independent landing lights.
    entry_y=7.5
    prefix='Teaching2 L wing west facade'
    for row in range(3):
        for yy in [1.4,4.2]:
            hh=[2.10,1.80,1.50][row];z=row*3.4+1.7
            H.wall_with_openings(prefix+' high wall',yy-1.4,yy+1.4,row*3.4,(row+1)*3.4,.18,.50,[(yy,z,1.90,hh)],M['brick'])
            H.window(yy,-.04,z,1.90,hh,cols=2,transom=.38,name=prefix+' high window')
    for row in range(2):
        for i in range(6):
            yy=12.0166667+i*(21.8/6);hh=2.60 if row==0 else 2.40;z=row*3.4+(1.78 if row==0 else 1.70)
            H.wall_with_openings(prefix+' low wall',yy-21.8/12,yy+21.8/12,row*3.4,(row+1)*3.4,.18,.50,[(yy,z,2.25,hh)],M['brick'])
            H.window(yy,-.04,z,2.25,hh,cols=2,transom=.55,name=prefix+' low window')
    H.transform_buffers(prefix,lambda v:(-21.6+v[1],v[0],v[2]))
    prefix='Teaching2 west entrance field wall'
    openings=[(entry_y,1.345,2.65,2.45),(entry_y,4.325,2.65,1.35),
              (entry_y,7.19,2.45,1.18),(entry_y,8.56,2.45,1.18)]
    H.wall_with_openings(prefix,5.6,10.2,0,10.2,.15,.45,openings,M['brick'])
    H.transform_buffers(prefix,lambda v:(-21.6+v[1],v[0],v[2]))
    doorway('west named entrance',-21.84,entry_y,.12,2.65,2.45,-math.pi/2)
    for zz,ww,hh in [(4.325,2.65,1.35),(7.19,2.45,1.18),(8.56,2.45,1.18)]:
        prefix='Teaching2 west entrance landing window '+str(zz)
        # Four vertical panes, without an invented horizontal mid-bar.
        H.window(0,0,zz,ww,hh,cols=4,transom=hh-.09,name=prefix)
        H.transform_buffers(prefix,lambda v:(-21.8+v[1],entry_y-v[0],v[2]))
    box('Teaching2 west entrance pale door head',-21.86,entry_y,3.11,.12,2.88,1.08,M['ivory'])
    for yy in [entry_y-1.385,entry_y+1.385]:box('Teaching2 west entrance pale door jamb',-21.86,yy,1.345,.12,.12,2.45,M['ivory'])
    box('Teaching2 west entrance upper window white separator',-21.86,entry_y,7.875,.12,2.57,.19,M['ivory'])
    box('Teaching2 west entrance upper window pale head',-21.86,entry_y,9.18,.12,2.57,.06,M['ivory'])
    H.text('第二教学楼',(-21.98,entry_y,5.58),.82,angle=-math.pi/2,spaced=True)
    box('Teaching2 west entrance granite threshold',-22.25,entry_y,.08,1.2,3.05,.16,M['stone'])
    # The light plinth continues between the windows in both field photos.
    for lo,hi in [(0,entry_y-1.525),(entry_y+1.525,32)]:
        box('Teaching2 west facade continuous plinth',-21.73,(lo+hi)/2,.23,.12,hi-lo,.46,M['plinth'])
    # One connected low wing, six western bays; no transverse hall hook.
    for row in range(2):
        box('Teaching2 L wing floor',-16.2,21,row*3.4,10.8,22,.20,M['stone'])
    # Small high-zone closure at the original main bar/low wing junction.
    box('Teaching2 L wing high floor closure',-16.2,10.1,6.8,10.8,.2,.20,M['stone'])
    # User group 7cec808: the wider wall continues all the way SOUTH to
    # the main bar. There is one step at y=25.7, not a detached bump.
    for lo,hi,count,front in [(10.2,21,3,-9.3),(21,25.7,2,-9.3),(25.7,32,2,-10.8)]:
        prefix='Teaching2 L wing east windows '+str(lo)
        for row in range(2):
            for j in range(count):
                yy=lo+(j+.5)*(hi-lo)/count
                if lo==25.7 and row==0 and j==0:
                    H.wall_with_openings(prefix+' door wall',lo,lo+(hi-lo)/count,0,3.4,.18,.50,[(yy,1.42,1.65,2.60)],M['brick'])
                else:H.bay(yy,0,row*3.4+1.7,(hi-lo)/count,3.4,1.70 if lo==21 else 2.35,2.18,name=prefix)
        H.transform_buffers(prefix,lambda v,fx=front:(fx-v[1],v[0],v[2]))
        box('Teaching2 inner north pale belt',front+.08,(lo+hi)/2,3.4,.14,hi-lo,.72,M['ivory'])
        if lo==25.7:
            for aa,bb in [(25.7,26.45),(28.1,32)]:box('Teaching2 inner north pale base',front+.08,(aa+bb)/2,.27,.14,bb-aa,.54,M['plinth'])
        else:box('Teaching2 inner north pale base',front+.08,(lo+hi)/2,.27,.14,hi-lo,.54,M['plinth'])
    doorway('west court side entrance',-10.60,27.275,.12,1.65,2.60,math.pi/2)
    box('Teaching2 west court side approach',-10.05,27.275,.06,1.2,1.95,.12,M['stone'])
    for row in range(2):box('Teaching2 inner projection floor',-10.05,17.85,row*3.4,1.5,15.7,.20,M['stone'])
    box('Teaching2 inner projection side return',-10.05,25.7,3.4,1.5,.30,6.8,M['brick'])
    box('Teaching2 inner projection return belt',-10.05,25.7,3.4,1.5,.34,.72,M['ivory'])
    box('Teaching2 west height transition wall',-15.45,10.2,8.5,12.3,.30,3.4,M['brick'])
    box('Teaching2 west upper junction closure',-9.3,10.35,8.5,.30,.30,3.4,M['brick'])
    fixed=set(H.g.B)
    east_stair()
    # Rigid translation preserves the already-corrected cheek walls, two
    # columns, landings and end-wall proportions while the main bar grows.
    for key in list(H.g.B):
        if key not in fixed:
            verts,faces=H.g.B[key];H.g.B[key]=([(x+7.2,y,z) for x,y,z in verts],faces)
    west_stair()
    def stepped_roof(outline,z,skip=()):
        expanded=[]
        for i,p in enumerate(outline):
            a=outline[i-1];b=outline[(i+1)%len(outline)]
            u=np.array(p)-a;v=np.array(b)-p;u=u/np.linalg.norm(u);v=v/np.linalg.norm(v)
            off=np.array([u[1]+v[1],-u[0]-v[0]])*.275
            expanded.append(tuple(np.array(p)+off))
        H.footprint_slab('Architecture roof slab',expanded,z,.22,M['white'])
        H.footprint_slab('Architecture roof membrane',outline,z+.16,.08,M['roof'])
        for i,(a,b) in enumerate(zip(outline,outline[1:]+outline[:1])):
            if i in skip:continue
            length=math.hypot(b[0]-a[0],b[1]-a[1]);angle=math.atan2(b[1]-a[1],b[0]-a[0]);x,y=(a[0]+b[0])/2,(a[1]+b[1])/2
            box('Architecture parapet',x,y,z+.39,length,.20,.48,M['brick'],angle)
            box('Architecture coping',x,y,z+.65,length+.12,.30,.065,M['white'],angle)
    stepped_roof([(-21.6,0),(28.6,0),(28.6,10),(25.2,10),(25.2,10.5),(14.4,10.5),(14.4,11.15),(3.6,11.15),(3.6,10.5),(-9.3,10.5),(-9.3,10.2),(-21.6,10.2)],10.2)
    stepped_roof([(-21.6,10.2),(-9.3,10.2),(-9.3,25.7),(-10.8,25.7),(-10.8,32),(-21.6,32)],6.8,skip=(0,))
    # AC brackets/fans, visible cream service conduits, rain leaders and wall lamps.
    for i,x in enumerate(centres[:-1]):
        if i%2==0:pipe(25.65 if i==12 else x+1.48,-.32)
        rows=([2] if i==12 else ([1] if i==11 else ([] if i==10 else [1,2])))
        for row in rows:
            if i>=10 or (i+row)%3!=1:
                H.aircon(x+.65,-.56,row*3.4+.30)
                # Bent insulated line from each external unit into its service riser.
                pts=[(x+1.08,-.62,row*3.4+.30),(x+1.38,-.48,row*3.4+.22),
                     (25.65 if i==12 else x+1.48,-.32,row*3.4+.48),(25.65 if i==12 else x+1.48,-.32,row*3.4+1.15)]
                for a,b in zip(pts,pts[1:]):rod('Teaching2 AC insulated connection',a,b,.024,M['ivory'],n=8)
    for x in [-21.25,-7.1,28.30]:H.downpipe(x,-.30,9.9)
    for x in [11.2,14.1]:
        rod('Teaching2 entrance lamp arm',(x,-.25,3.3),(x,-.75,3.3),.022,M['metal'])
        H.g.ellipse('Teaching2 entrance lamp shade',x,-.74,.17,.17,3.35,M['ivory'],n=24)
        box('Teaching2 entrance lamp diffuser',x,-.74,3.27,.22,.22,.055,M['light'])
    # Standalone context is intentionally sparse, so it cannot conceal details.
    H.paved_ground(82,62,6)
    for x in [-15,15]:H.bike(x,-3.5,.9)
    features={
      'scope':'Second teaching building structure; courtyard garden registration recorded separately; other architectural meshes preserved',
      'entrances':[{'name':'west named entrance','source':'二教西面-2.jpg'},
        {'name':'south garden entrance','source':'二教南面偏东.jpg'},
        {'name':'north court entrance','source':'二三教之间.mp4 56–64s'},
        {'name':'east stair ground and floor access','source':'二教东侧.jpg; ground partly obscured'},
        {'name':'west hall lower and upper doors','source':'二三教之间.mp4 10–20s'}],
      'stairs':{'east':'2 storey rises, 4 half flights, 10 risers per half-flight; dimensions inferred',
        'west':'Two collinear exterior flights (estimated 6 + 10 risers), intermediate rest and raised lower doorway platform; video 11/15/16s. Ground approach direction inferred.'},
      'materials':'Embedded 2048x1024 brick base/normal/roughness; 240x63mm courses at campus scale; plaster/concrete maps; separate aluminium, glass and steel',
      'review_group':'995300eeac9e446cb37ad1ea24fb2edc',
      'revision':'20261124 west entrance proportions and independent four-pane lights; previous manual groups: side-entry first steps, continuous west projection/door, longer main bar and eastward north entrance',
      'north_court_structure':{'source':'二三教之间.mp4 51/54/56/59/61/64s','projecting_room_bays_x':[9,12.6],'projecting_front_y':11.15,'recessed_room_front_y':9.7,'entry_x':5.4,'entry_y':9.45,'status':'Visible depth hierarchy; alignment inferred from multi-bay east continuation; depths and hidden internal stair layout not surveyed'},
      'auto_review_groups':['t2-west','t2-west-stair','t2-inner-wing'],
      'inner_projection':{'x':-9.3,'rear_x':-10.8,'y_extent':[10.2,25.7],'topology':'User confirms wider wall connects directly to main bar; door before the north step','levels':2,'source':'二三教之间.mp4 39/41/43s','dimensions':'estimated; stepped shape visible'},
      'north_stair_correction':{'source':'User explicitly corrected straight stair to north side, 2026-11-15','wall_y':32,'lower_door_x':-12.3157894737,'upper_door_x':-20.0842105263,'preserved':'East double-column stair unchanged','metric_status':'estimated'},
      'west_structure':{'step_y':10.2,'low_west_bays':6,'low_wing_width':10.8,'low_wing_north_end':32,'west_entry_y':7.5,'high_roof':10.2,'low_roof':6.8,'lower_door_platform':.72,'intermediate_platform':1.74,'upper_platform':3.52,'flight_risers':[6,10],'basis':'西面两张照片 + 二三教之间 11/15/16 s；结构关系可见，尺寸/步数及地面接入方向估计'},
      'east_stair_plan':{'main_bar_width':10.0,'wall_centerlines':[2.,8.],'wall_thickness':.34,'wall_x_extent':[29.6,32.8],'neck_x_extent':[28.6,29.6],'neck_sidewalls':[2.75,7.25],'white_column_centers_y':[3.45,6.55],'white_column_width':.30,'flight_y_extent':[3.6,6.4],'full_landing_y_extent':[2.2,3.6],'half_landing_y_extent':[6.4,7.8],'topology':'Two white columns bound the flight bay; platforms beyond columns; no south stair-wall pipe; estimated metres'},
      'main_span_extension':{'added_bays':2,'added_length':7.2,'old_east_corner':21.4,'new_east_corner':28.6,'basis':'User group c1a169 requests longer main bar; amount estimated; east stair rigidly translated'},
      'west_entrance_proportions':{'user_group':'7d92e484e0de47aa9d41be7596350e0c','entry_y':7.5,'door_width':2.65,'upper_window_width':2.45,'upper_lights':[7.19,8.56],'low_window_width':2.25,'confidence':'photo ratios; volumes and six low bays preserved; metric estimates'},
      'east_proportions':{'last_window_center_x':23.4,'last_window_width':2.35,'last_ac_center_x':24.05,'main_corner_x':28.6,'blank_wall_from_window_edge':4.025,'previous_blank_wall':1.025,'stair_wall_depth':3.2,'previous_stair_wall_depth':4.1,'metres':'estimated; last window and AC preserved; main roof and floors extended'},
      'limits':'Not a measured survey. Door count describes modeled access groups, not a certified complete building entrance inventory.'}
    (H.ROOT/'field-review/teaching2-detail-20261105/features.json').write_text(json.dumps(features,ensure_ascii=False,indent=2)+'\n')
