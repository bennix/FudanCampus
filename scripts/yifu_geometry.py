"""Multiview refinement of the existing building 16. Front faces south.
The rear remains inferred; all dimensions are approximate campus-scale parameters.
"""
def build_yifu(x,y,box,mat,mesh,current,bpy):
 import math
 from pathlib import Path
 import os
 plaster=mat('Yifu off-white ceramic facade',(.76,.77,.74))
 red=mat('Yifu reddish brown stone',(.38,.18,.125))
 joint=mat('Yifu ceramic joints',(.62,.65,.63))
 metal=mat('Yifu charcoal window frames',(.095,.115,.12))
 glazing=mat('Yifu blue grey glass',(.21,.32,.36),.23)
 pale=mat('Yifu canopy edges',(.85,.86,.82))
 roofmat=mat('Yifu roof membrane',(.46,.48,.45))
 def tag(ob,name):
  ob['building_id']='16';ob['building_name']='逸夫楼'
  ob['evidence']='OBSERVED';ob['source']='IMG_5807–5809; IMG_5813–5817'
  if '推断' in name:
   ob['evidence']='INFERRED';ob['source']='Roof and concealed elevations; repeated spacing derived from visible elevations'
  ob['batch_detail']=not any(item in name for item in ('主楼','西侧楼体','后侧东翼','顶层前挑体量','弧形入口雨棚','圆弧红褐色竖塔','入口台阶','附楼弧形红墙','附楼白色檐口','附楼右侧竖向红墙','西翼前挑'))
  return ob
 def b(name,dx,dy,z,w,d,h,m):
  ob=box('逸夫楼 · '+name,x+dx,y+dy,z,w,d,h,m)
  return tag(ob,name)
 def extrusion(name,outline,bottom,top,material):
  verts=[(x+px,y+py,z) for z in [bottom,top] for px,py in outline];n=len(outline)
  faces=[tuple(range(n-1,-1,-1)),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
  return tag(mesh('逸夫楼 · '+name,verts,faces,material),name)
 # Staggered main tower, western wing, and recessed eastern upper wing.
 b('主楼',-.6,1.0,11.35,13.6,14,22.7,plaster)
 b('西侧楼体',-11.6,2.2,10.95,7.1,15.3,21.9,plaster)
 b('西翼前挑',-11.6,-5.82,20.25,7.15,1.02,3.55,plaster)
 b('西翼基座红墙',-11.6,-5.53,1.57,7.1,.19,3.13,red)
 b('西翼后侧高段（推断）',-10.9,9.4,8.7,5.5,4.8,17.4,plaster)
 b('西翼女儿墙（推断）',-11.6,9.8,22,.18+7.1,.12,.35,plaster)
 b('后侧东翼（推断）',7.4,7.2,9.25,4.5,11,18.5,plaster)
 b('主楼屋面（推断）',-.6,1,22.75,13.4,13.8,.15,roofmat)
 for dx in [-7.4,6.2]:b('女儿墙',dx,1,23.0,.18,14.1,.5,plaster)
 for dy in [-6,8]:b('女儿墙',-.6,dy,23.0,13.7,.18,.5,plaster)
 # Rounded circulation tower and horizontal cladding bands visible in front views.
 outline=[(-7.5+1.15*math.cos(math.pi+i*math.pi/20),-6.0+1.15*math.sin(math.pi+i*math.pi/20)) for i in range(21)]+[(-6.35,6.95),(-8.65,6.95)]
 extrusion('圆弧红褐色竖塔',outline,0,24.2,red)
 # Each bay has dark outlines and thin mullions, instead of repeated white frames.
 def window(dx,dy,z,w=2.3,h=1.55,side=False,outward=None,hidden=False):
  sign=outward if outward is not None else (1 if side else -1)
  suffix='（推断）' if hidden else ''
  def part(label,along,offset,span,depth,height,material,z0):
   if side:
    b(label+suffix,dx+sign*offset,dy+along,z0,depth,span,height,material)
   else:
    b(label+suffix,dx+along,dy+sign*offset,z0,span,depth,height,material)
  part('窗框',0,0,w,.15,h,metal,z)
  part('玻璃',0,.095,w-.15,.055,h-.15,glazing,z)
  for q in (-.25,.25):
   part('竖窗梃',w*q,.14,.04,.04,h,metal,z)
  part('横窗梃',0,.14,w,.04,.042,metal,z+h*.16)
 b('顶层前挑体量',-.6,-6.45,20.1,13.6,.9,5.2,plaster)
 for dx in [-6.6,-3.55,-.45,2.65,5.7]:b('顶层悬挑托梁',dx,-6.45,17.35,.22,.95,.5,pale)
 for dx in [-5.1,-2.0,1.1,4.2]:window(dx,-6.99,20,2.45)
 for z in [5.2,8.8,12.4]:
  for dx in [-5.1,-2.0,1.1,4.2]:window(dx,-6.09,z,2.45)
 # Recessed continuous ribbon on the upper floor with an overhanging white cap.
 b('上层退台暗窗带',-.6,-6.10,16.2,12.1,.12,1.8,metal)
 for dx in [-5.1,-2,1.1,4.2]:window(dx,-6.2,16.2,2.7,1.65)
 b('上层遮阳横板',-.6,-6.6,17.37,13.8,1.25,.35,pale)
 # Six visible storeys on the west block, including the lower glazed band.
 for z in (1.63,5.12,8.69,12.24,15.80,19.75):
  for dx in (-13.38,-9.85):
   face=-6.39 if z>19 else (-5.66 if z<3 else -5.53)
   window(dx,face,z,2.45,1.85 if z<3 else 1.49)
 for z in (5.12,8.69,12.24,15.80,19.75):
  for dy in (-3.65,.15,4.1,7.7):
   window(-15.22,dy,z,1.55,1.45,True,outward=-1)
  for dx in (-13.44,-10.12,-4.9,-1.8,1.3,4.4):
   window(dx,9.9 if dx < -8 else 8.09,z,2.10,1.39,outward=1,hidden=True)
 for level in (4.6,7.7,10.8,13.9,17.0):
  for dy in (4.3,7.6,10.8):
   window(9.73,dy,level,1.7,1.4,True,hidden=True)

 for z in [5.2,8.8,12.4,16.2,20.0]:
  for dy in [-2.8,2.0,6.0]:window(6.29,dy,z,1.7,1.6,True)
 # Thin ceramic-panel seams keep the facade readable at closer viewing distance.
 for z in [3.5,6.7,9.75,12.8,15.85,19.1,22.1]:b('水平面砖接缝',-.6,-6.025,z,13.5,.018,.025,joint)
 for dx in [-6.5,-3.5,-.5,2.5,5.5]:b('竖向面砖接缝',dx,-6.025,12,.02,.018,21.8,joint)
 # Recessed glazed entry and long thin canopy supported by slender columns.
 for dx in [-4.5,-1.5,1.5]:window(dx,-6.12,1.75,2.7,2.9)
 # New close photograph: curved tiled fascia, ribbed soffit, round columns.
 def front(dx):return -9.8-1.5*(1-((dx+5)/9.5)**2)
 edge=[(-14.5+i*19/64,front(-14.5+i*19/64)) for i in range(65)]
 canopy=edge+[(4.5,-5.7),(-14.5,-5.7)]
 extrusion('弧形入口雨棚',canopy,3.45,4.05,pale)
 extrusion('雨棚深色压顶',canopy,4.05,4.11,metal)
 for i in range(44):
  dx=-14.4+i*.43;fy=front(dx)+.12
  b('雨棚底部格栅',dx,(fy-5.7)/2,3.39,.065,-5.7-fy,.12,joint)
 for dx in [-11,-7,-3,1]:
  for dy in [-7,-9]:b('雨棚嵌入灯',dx,dy,3.365,.17,.3,.025,pale)
 for dx in [-12.5,-6,2.2]:
  cy=front(dx)+.75
  ring=[(dx+.32*math.cos(i*math.tau/32),cy+.32*math.sin(i*math.tau/32)) for i in range(32)]
  extrusion('红砖圆柱',ring,.15,3.45,red)
  for j in range(1,7):
   ring2=[(dx+.334*math.cos(i*math.tau/16),cy+.334*math.sin(i*math.tau/16)) for i in range(16)]
   extrusion('圆柱砖缝',ring2,j*.48,j*.48+.014,joint)
 # Retain facade tile rhythm at pixel scale without modeling each grout line.
 for left,right,fy,low,high in [(-7.4,6.2,-6.039,.2,17.45),(-7.4,6.2,-6.925,17.5,22.7),(-15.15,-8.05,-5.467,3.2,19.4)]:
  for i in range(int((high-low)/.55)+1):
   b('面砖横缝',(left+right)/2,fy,low+i*.55,right-left,.009,.008,joint)
 for i in range(0,64,4):
  p,q=edge[i],edge[i+4]
  extrusion('雨棚面砖竖缝',[p,(p[0]+.016,p[1]-.009),(p[0]+.016,p[1]+.009)],3.45,4.05,joint)
  for z in (3.63,3.83):
   extrusion('雨棚面砖横缝',[p,q,(q[0]+.05,q[1]-.014),(p[0]+.05,p[1]-.014)],z,z+.012,joint)
 tower_bands=[(-7.5+(px+7.5)*1.02,1+(py-1)*1.01) for px,py in outline]
 for z in [6,12,18]:extrusion('竖塔浅色腰线',tower_bands,z,z+.10,joint)
 b('竖塔窄窗',-8.25,-6.88,11,.15,.12,19,glazing)
 for dx in [-5.1,-2,1.1,4.2]:
  b('外墙空调',dx,-6.38,4.13,.72,.55,.48,pale)
  b('空调格栅',dx,-6.67,4.13,.55,.02,.32,joint)
 for i in range(3):b('入口台阶',-4,-9.2-i*.7,.12*(3-i),17,3.2,.18,joint)
 # Low east annex: white floating fascia, red panels with horizontal stone bands.
 arc=[(10+5.8*math.cos(math.pi+i*math.pi/32),-3+7.4*math.sin(math.pi+i*math.pi/32)) for i in range(33)]
 extrusion('附楼弧形红墙',arc+[(15.8,3.5),(4.2,3.5)],0,6.4,red)
 b('附楼白色檐口',9.0,-4.6,7.45,13.7,16.1,1.33,plaster)
 b('附楼白色入口左立框',3.58,-11.8,3.54,.76,.43,7.05,plaster)
 b('附楼白色入口横梁',9.2,-12.43,6.83,12.1,.55,1.03,plaster)
 b('附楼凹槽暗顶',9.6,-11.65,6.28,10.9,1.4,.15,metal)
 b('附楼浅色水平翼',12.04,-11.45,3.01,5.72,.52,.78,plaster)
 b('附楼屋面',9.0,-4.0,8.15,13.4,15.1,.14,roofmat)
 for z in [1.8,4.25]:
  for i in range(32):
   p,q=arc[i],arc[i+1];extrusion('弧墙浅色石材横带',[p,q,(q[0]+.05,q[1]-.05),(p[0]+.05,p[1]-.05)],z-.10,z+.10,joint)
 b('附楼右侧竖向红墙',15.1,-8.0,5.35,1.5,6.6,10.7,red)
 b('附楼悬挑红褐色板',14.7,-11.1,6.0,3.0,.65,7.8,red)
 b('附楼入口暗面',4.7,-10.39,2.1,2.3,.15,4.0,metal)
 # Gold-toned building name, modelled text so it remains visible in GLB.
 fontpath=next((p for p in [
  Path('/System/Library/Fonts/Supplemental/Songti.ttc'),
  Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts/simsun.ttc',
  Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'),
 ] if p.is_file()),None)
 try:
  if not fontpath:raise FileNotFoundError('CJK typeface')
  font=bpy.data.fonts.load(str(fontpath))
  text=bpy.data.curves.new('逸夫楼楼名','FONT');text.body='逸 夫 楼';text.font=font;text.size=.65;text.align_x='CENTER';text.extrude=.012
  ob=bpy.data.objects.new('逸夫楼 · 楼名',text);current.objects.link(ob);ob.location=(x-.6,y-7.02,22.12);ob.rotation_euler=(1.57079632679,0,0);text.materials.append(mat('Yifu signage',(.40,.36,.23)))
  bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.convert(target='MESH');ob.select_set(False)
  tag(ob,'楼名')
 except Exception as e:print('Sign font unavailable:',e)
