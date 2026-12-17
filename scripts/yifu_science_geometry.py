"""Map building 14: facade study from the supplied photograph; rear inferred."""
def build_yifu_science(x,y,box,mat,mesh,current,bpy):
 import math
 white=mat('Science warm stone',(.73,.74,.70));edge=mat('Science pale limestone edges',(.84,.84,.77));brick=mat('Science terracotta brick',(.36,.19,.135));glass=mat('Science pale blue glazing',(.28,.43,.45));frame=mat('Science window aluminium',(.55,.61,.59));dark=mat('Science deep window recess',(.105,.15,.15));base=mat('Science banded sandstone base',(.53,.54,.50));roof=mat('Science roof membrane',(.40,.43,.41))
 def b(name,dx,dy,z,w,d,h,m):
  ob=box('逸夫科技楼 · '+name,x+dx,y+dy,z,w,d,h,m);ob['building_id']='14';ob['building_name']='逸夫科技楼';ob['map_source']='map + user facade photograph';return ob
 b('西侧高塔',-15.2,1,15.7,14.2,14.2,31.4,white)
 b('中部次高塔',-4.5,1.8,14,8.7,14.0,28,white)
 b('高塔红砖竖塔',-15.2,-1,16.7,2.6,14.2,33.4,brick)
 b('次高塔红砖竖塔',-.05,2.0,22.225,2.0,2.4,17.55,brick)
 for z in [4.5,7.8,11.1,14.4,17.7,21,24.3,27.6,30.3]:
  for dx in [-15.8,-14.6]:b('红砖塔窄竖窗',dx,-8.16,z,.32,.12,1.6,dark)
 # Deep projecting stone frames around the tall window bays.
 for dx,height,dy in [(-21.7,31.9,-6.3),(-8.7,31.9,-6.3),(-8.4,28.7,-5.6),(-.5,28.7,-5.6)]:b('竖向石材边框',dx,dy,height/2,1.0,1.0,height,edge)
 def window(dx,dy,z,w,h=1.8,side=False):
  if not side:
   b('窗洞',dx,dy,z,w,.18,h,dark);b('蓝绿玻璃',dx,dy-.12,z,w-.14,.045,h-.12,glass)
   for q in [-.17,.17]:b('窗组分隔',dx+w*q,dy-.16,z,.055,.055,h,frame)
  else:
   b('侧窗洞',dx,dy,z,.18,w,h,dark);b('侧玻璃',dx+.12,dy,z,.045,w-.14,h-.12,glass)
   b('侧窗组分隔',dx+.16,dy,z,.055,.055,h,frame)
 for z in [6.0,9.15,12.3,15.45,18.6,21.75,24.9,28.05]:
  for dx in [-19.3,-11.1]:window(dx,-6.19,z,3.5)
 for z in [9,12.8,16.6,20.4,24.2]:window(-4.5,-5.29,z,5.6,2.35)
 for z in [9,12.8,16.6,20.4,24.2]:
  if z-2.35/2<13.45:continue
  for dy in [-2.3,5.8]:window(-.06,dy,z,4.5,2.35,True)
 for dx in [-19.3,-11.1]:window(dx,-6.2,2.3,2.8,2.8)
 window(-4.5,-5.30,3.55,2.7,6.3)
 for z in [1.5,3.0,4.5,6.0]:b('入口旁竖窗横带',-4.5,-5.48,z,2.7,.06,.07,frame)
 for z in [6,9.15,12.3,15.45,18.6,21.75,24.9,27.4]:
  if z<13.45:continue
  for dy in [1.4,2.6]:b('次塔砖面窄窗',.99,dy,z,.06,.24,1.55,dark)
 for dx,dy,w,d,h in [(-15.2,1,14.2,14.2,31.4),(-4.5,1.8,8.7,14,28)]:
  b('屋面',dx,dy,h+.12,w-.3,d-.3,.2,roof)
  if h>30:
   for yy in [-4,-1,2,5,7]:b('屋顶突出短柱',dx+w/2-.3,yy,h+.65,.55,.7,1.3,edge)
 # Tall transparent entrance hall between tower and brick-clad low auditorium.
 b('门厅内墙',3.3,4.55,6.725,7.2,7.1,13.45,white)
 window(3.5,.80,6.865,7.5,13.29)
 # Close the canopy-to-tower junction with a plain, continuous side wall.
 b('门厅左侧封闭墙',-.20,-2.12,6.725,.30,5.84,13.45,white)
 for z in [3.1,6.2,9.3]:b('门厅玻璃横梁',3.5,.61,z,7.5,.08,.065,frame)
 b('入口深色门组',3.5,.52,1.85,4.8,.12,2.8,dark)
 b('门组上框',3.5,.40,3.3,5.2,.28,.22,frame)
 for dx in [.95,6.05]:b('门组侧框',dx,.40,1.9,.18,.24,2.8,frame)
 b('门前退进平台',3.5,-4.05,.22,8.4,9.5,.44,base)
 # The front wall runs diagonally from the recessed glazing to the outer column.
 # Keep its rear edge in place; the stone plinth and bands follow the same plane.
 def wall_prism(name,footprint,z0,z1,m):
  vs=[(x+xx,y+yy,zz) for zz in [z0,z1] for xx,yy in footprint]
  n=len(footprint)
  fs=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
  ob=mesh('逸夫科技楼 · '+name,vs,fs,m)
  ob['building_id']='14';ob['building_name']='逸夫科技楼'
 # Small corner pocket: both walls nearly wrap the column, not a deep recess.
 a=(7.25,.6);c=(22.45,.6-(22.45-7.25)*8.7/15.75)
 wall_prism('附馆斜向红砖体量',[a,c,(22.45,-7.65),(23.0,-7.65),(23.0,8.5),(7.25,8.5)],0,13.60,brick)
 wall_prism('缺角内返石材',[(22.25,c[1]),(22.45,c[1]),(22.45,-7.65),(22.25,-7.65)],0,3.3,base)
 wall_prism('缺角侧返石材',[(22.25,-7.80),(23.0,-7.80),(23.0,-7.65),(22.25,-7.65)],0,3.3,base)
 wall_prism('斜墙底部石材',[(a[0],a[1]-.20),(c[0],c[1]-.20),
             (c[0],c[1]+.10),(a[0],a[1]+.10)],0,3.3,base)
 for z in [.7,1.4,2.1,2.8]:
  wall_prism('斜墙水平石材带',[(a[0],a[1]-.28),(c[0],c[1]-.28),
              (c[0],c[1]-.16),(a[0],a[1]-.16)],z-.07,z+.07,edge)
 # Large flat overhang and exposed structural beams, the strongest photo feature.
 # Deep front canopy with three actual open skylights and a coarse beam grid.
 # Rounded outer corner: clip slabs and beam grid to the same quarter circle.
 arc=[(21+3*math.cos(-math.pi/2+i*math.pi/24),-7.7+3*math.sin(-math.pi/2+i*math.pi/24)) for i in range(13)]
 def canopy_box(name,dx,dy,z,w,d,h,m):
  poly=[(dx-w/2,dy-d/2),(dx+w/2,dy-d/2),(dx+w/2,dy+d/2),(dx-w/2,dy+d/2)]
  for p,q in zip(arc,arc[1:]):
   def distance(v):return (q[0]-p[0])*(v[1]-p[1])-(q[1]-p[1])*(v[0]-p[0])
   result=[]
   for u,v in zip(poly,poly[1:]+poly[:1]):
    du,dv=distance(u),distance(v)
    if du>=-1e-8:result.append(u)
    if (du<0)!=(dv<0):
     t=du/(du-dv);result.append((u[0]+t*(v[0]-u[0]),u[1]+t*(v[1]-u[1])))
   poly=result
   if len(poly)<3:return
  n=len(poly);vs=[(x+xx,y+yy,zz) for zz in [z-h/2,z+h/2] for xx,yy in poly]
  fs=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
  ob=mesh('逸夫科技楼 · '+name,vs,fs,m);ob['building_id']='14'
 b('挑檐前缘',10.475,-10.55,13.15,21.05,.30,1.45,edge)
 b('挑檐前缘分带',10.475,-10.73,12.72,21.05,.06,.07,base)
 b('挑檐左侧缘',.10,-.2,13.15,.30,21,1.45,edge)
 b('挑檐右侧缘',23.85,1.3,13.15,.30,18,1.45,edge)
 for i in range(12):
  t0=-math.pi/2+i*math.pi/24;t1=t0+math.pi/24
  for name,r0,r1,z0,z1,m in [('弧形挑檐',2.7,3,12.425,13.875,edge),('弧形檐口分带',3,3.06,12.685,12.755,base)]:
   points=[(21+r*math.cos(t),-7.7+r*math.sin(t)) for r,t in [(r0,t0),(r1,t0),(r1,t1),(r0,t1)]]
   wall_prism(name,points,z0,z1,m)
 b('附馆后部屋面',11.975,5.55,13.60,24.05,9.5,.30,roof)
 xs=[-.05,.30,2.5,2.8,5.3,5.6,8.1,24]
 ys=[-10.4,-6.8,-4.8,.8]
 for i in range(len(xs)-1):
  for j in range(len(ys)-1):
   if j==1 and i in [1,3,5]:continue
   a,c=xs[i:i+2];d,e=ys[j:j+2]
   canopy_box('挑檐顶板',(a+c)/2,(d+e)/2,13.60,c-a,e-d,.30,edge)
 for dx in [.07,2.65,5.45,8.25,11.5,15,18.5,22.5]:
  canopy_box('挑檐纵梁',dx,-4.74,12.78,.24,11.08,1.35,edge)
 for dy in [-10.25,-8.8,-6.95,-4.65,-2.0,.68]:
  canopy_box('挑檐横梁',11.975,dy,12.78,24.05,.24,1.35,edge)
 # Cylindrical far-right support column.
 n=12;cx=x+23.1;cy=y-8.4;r=.45;top=12.43
 verts=[(cx+r*math.cos(i*2*math.pi/n),cy+r*math.sin(i*2*math.pi/n),z) for z in [0,top] for i in range(n)]
 faces=[tuple(range(n-1,-1,-1)),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 ob=mesh('逸夫科技楼 · 挑檐圆柱',verts,faces,edge);ob['building_id']='14';ob['building_name']='逸夫科技楼'
 for i in range(3):
  h=.44*(3-i)/3
  b('门厅台阶',3.5,-8.95-i*.38,h/2,8.4,.38,h,base)
