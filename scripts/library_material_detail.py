"""Library-only embedded PBR finishes; never changes accepted mesh geometry.
Procedural maps approximate photographed material families, not rectified photos.
"""
import bpy,math
import numpy as np
from teaching2_detail import image_node
VERSION='library-materials-20261127'

def apply(objects=None):
 objects=list(objects or [o for o in bpy.context.scene.objects if o.type=='MESH'])
 rng=np.random.default_rng(271127);cache={}
 def noise(shape,nx,ny):
  grid=rng.normal(0,1,(ny+1,nx+1)).astype(np.float32);grid[-1]=grid[0];grid[:,-1]=grid[:,0]
  yy,xx=np.mgrid[:shape[0],:shape[1]];fx=xx*nx/shape[1];fy=yy*ny/shape[0];ix=fx.astype(int);iy=fy.astype(int);u=fx-ix;v=fy-iy;u=u*u*(3-2*u);v=v*v*(3-2*v)
  return ((grid[iy,ix]*(1-u)+grid[iy,ix+1]*u)*(1-v)+(grid[iy+1,ix]*(1-u)+grid[iy+1,ix+1]*u)*v).astype(np.float32)
 def pbr(name,rgb,height,rough,metres,metal=0,alpha=1,reflection=None):
  m=bpy.data.materials.new('LIB27 '+name);m.use_nodes=True;m['uv_scale']=1.;m['uv_metres']=list(metres);m['libraryFinish']=VERSION
  p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Metallic'].default_value=metal;p.inputs['Alpha'].default_value=alpha
  if reflection:m['libraryReflection']=reflection
  if alpha<1:m.surface_render_method='DITHERED'
  m.diffuse_color=(*tuple(float(c) for c in np.mean(rgb,axis=(0,1))),alpha)
  c=image_node(m,m.name+' albedo',rgb);m.node_tree.links.new(c.outputs['Color'],p.inputs['Base Color'])
  dx=(np.roll(height,-1,1)-np.roll(height,1,1))/(2*metres[0]/height.shape[1]);dy=(np.roll(height,-1,0)-np.roll(height,1,0))/(2*metres[1]/height.shape[0])
  normal=np.stack([-dx,-dy,np.ones_like(dx)],axis=2);normal/=np.linalg.norm(normal,axis=2,keepdims=True)
  t=image_node(m,m.name+' normal',normal*.5+.5,True);n=m.node_tree.nodes.new('ShaderNodeNormalMap');m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']);m.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
  t=image_node(m,m.name+' roughness',np.repeat(np.clip(rough,0,1)[:,:,None],3,2),True);m.node_tree.links.new(t.outputs['Color'],p.inputs['Roughness'])
  return m
 def granular(name,col,rough=.86,shape=(512,512),scale=(1.2,1.2),relief=.00012,metal=0):
  grain=rng.normal(0,1,shape).astype(np.float32);soft=noise(shape,14,17);large=noise(shape,5,3)
  rgb=np.array(col)[None,None,:]+(grain*.011+soft*.013+large*.008)[:,:,None]
  return pbr(name,rgb,grain*relief+soft*relief*2,rough+soft*.045+grain*.018,scale,metal=metal,reflection='metal' if metal else None)
 def make(key):
  if key in cache:return cache[key]
  if key=='brick':
   shape=(1024,2048);yy,xx=np.mgrid[:shape[0],:shape[1]];row=yy//64;sx=(xx+(row%2)*128)%256;sy=yy%64;col=((xx+(row%2)*128)//256)%8
   # Recessed 5-6 mm mortar and softened arrises on thin red clay courses.
   dist=np.minimum.reduce([sx-6,255-sx,sy-5,63-sy]);joint=dist<0;edge=np.clip(dist/5,0,1)
   variation=rng.uniform(.94,1.065,(16,8))[row,col];grain=rng.normal(0,.005,shape);weather=noise(shape,18,13)*.012+noise(shape,5,3)*.010
   rgb=np.array([.555,.325,.268])[None,None,:]*variation[:,:,None]+(grain+weather)[:,:,None]
   rgb[joint]=np.array([.46,.425,.37])+grain[joint,None]*.8
   pores=np.maximum(0,-noise(shape,210,120)-1.0)*.00023
   height=edge*.0018+grain*.008-pores*(~joint)
   m=pbr('fine terracotta 240x63',rgb,height,np.where(joint,.94,.80)+weather*.8+grain*2,(1.92,1.008))
  elif key in ['plaster','plinth']:
   shape=(512,512);yy,xx=np.mgrid[:512,:512];grain=rng.normal(0,.006,shape);streak=noise(shape,35,4)*.010+noise(shape,7,5)*.008
   damp=(.055*np.exp(-yy/512*5)*(1+noise(shape,12,3)*.2)) if key=='plinth' else 0
   rgb=np.array([.71,.715,.66])[None,None,:]+(grain+streak-damp)[:,:,None]
   m=pbr('mineral render '+key,rgb,grain*.02+streak*.008,.90+grain*2,(1.8,1.4))
  elif key=='granite':
   shape=(512,512);grain=rng.normal(0,1,shape);crystal=noise(shape,110,98);rgb=np.array([.47,.485,.455])[None,None,:]+(grain*.022+crystal*.045)[:,:,None]
   m=pbr('fine dressed granite',rgb,crystal*.00025+grain*.00004,.78+crystal*.07,(.72,.72))
  elif key=='coping':m=granular('chalky stone trim',(.74,.75,.71),.85,scale=(1.0,1.0))
  elif key in ['pavers','slabs']:
   shape=(1024,1024);yy,xx=np.mgrid[:1024,:1024];nx,ny=(12,24) if key=='pavers' else (4,8);metres=(2.88,2.88) if key=='pavers' else (2.4,2.4)
   fy=yy/1024*ny;row=np.floor(fy).astype(int);fx=xx/1024*nx+(row%2)*.5;col=np.floor(fx).astype(int)%nx;u=fx%1;v=fy%1
   jx,jy=(.024,.046) if key=='pavers' else (.009,.018);dist=np.minimum.reduce([u-jx,1-u,v-jy,1-v]);joint=dist<0
   grain=rng.normal(0,.007,shape);weather=noise(shape,20,14)*.013;factor=rng.uniform(.94,1.06,(ny,nx))[row,col]
   rgb=np.array([.53,.54,.50])[None,None,:]*factor[:,:,None]+(grain+weather)[:,:,None];rgb[joint]=[.33,.34,.30]
   m=pbr('grey paving '+('240x120' if key=='pavers' else '600x300 rainwalk'),rgb,np.clip(dist/.025,0,1)*.0015+grain*.008,.90+weather+grain,metres)
  elif key in ['metal','frame','paint','blue']:
   col={'metal':(.50,.54,.52),'frame':(.115,.14,.13),'paint':(.055,.065,.060),'blue':(.075,.20,.235)}[key]
   shape=(512,512);grain=rng.normal(0,.005,shape);streak=noise(shape,190,3)*.005;rgb=np.array(col)[None,None,:]+(grain+streak)[:,:,None]
   m=pbr('brushed '+key,rgb,streak*.001,np.full(shape,.32 if key=='metal' else .45)+grain*2,(.5,1.2),metal=.78 if key=='metal' else .30,reflection='metal')
  elif key in ['glass','gallery','opal']:
   shape=(512,512);cloud=noise(shape,7,5);wipe=noise(shape,35,3);grain=rng.normal(0,.002,shape)
   col={'glass':(.20,.28,.30),'gallery':(.56,.65,.64),'opal':(.74,.78,.75)}[key]
   rgb=np.array(col)[None,None,:]+(cloud*.012+wipe*.004+grain)[:,:,None]
   m=pbr('glazing '+key,rgb,wipe*.000006,np.full(shape,.38 if key=='opal' else .18)+wipe*.018,(2.4,2.4),alpha={'glass':1,'gallery':.20,'opal':.72}[key],reflection='glass')
   m.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value=1.46
  elif key=='bark':
   shape=(1024,512);yy,xx=np.mgrid[:1024,:512];groove=noise(shape,62,8);mottle=noise(shape,13,19);grain=rng.normal(0,.008,shape)
   rgb=np.array([.33,.31,.25])[None,None,:]+(groove*.028+mottle*.033+grain)[:,:,None]
   m=pbr('weathered bark',rgb,groove*.0008+mottle*.0003,.91+grain,(.55,1.6))
  elif key=='lawn':
   shape=(1024,1024);patch=noise(shape,15,17);fine=noise(shape,170,180);grain=rng.normal(0,.006,shape)
   rgb=np.array([.18,.29,.085])[None,None,:]+(patch*.015+fine*.017+grain)[:,:,None]
   m=pbr('mixed low groundcover',rgb,fine*.0003,.97+grain,(1.8,1.8))
  elif key=='curb':m=granular('weathered curb stone',(.47,.48,.42),.89,scale=(.8,.8),relief=.00016)
  elif key=='rock':m=granular('garden stone',(.36,.37,.32),.93,scale=(.65,.65),relief=.00045)
  else:raise ValueError(key)
  cache[key]=m;return m
 names={'Handan field fine brick 240x63mm':'brick','Handan mineral plaster':'plaster','Handan weathered granite':'granite','Handan pale stone coping':'coping','Handan exterior grey 240x120mm pavers':'pavers','Stainless steel':'metal','Oxidized bronze window frame':'frame','Painted black steel':'paint','Library garden blue steel door hood':'blue','Library garden opal rainwalk roof':'opal','Library garden gallery clear glazing':'gallery','Library garden clover and moss':'lawn','Library garden mottled bark':'bark','Library garden weathered rocks':'rock'}
 count=0
 for ob in objects:
  if ob.type!='MESH':continue
  changed=False
  for i,old in enumerate(list(ob.data.materials)):
   if not old:continue
   key=names.get(old.name)
   if old.name.startswith('Blue grey glass'):key='glass'
   if old.name.startswith('Library garden curb '):key='curb'
   if key=='plaster' and 'plinth' in ob.name:key='plinth'
   if ob.name=='Library west covered walk paving':key='slabs'
   if key:ob.data.materials[i]=make(key);changed=True
  if changed:
   uv=ob.data.uv_layers.active or ob.data.uv_layers.new(name='material metres')
   for poly in ob.data.polygons:
    mat=ob.data.materials[poly.material_index];scale=mat.get('uv_metres')
    if not scale:continue
    axis=max(range(3),key=lambda i:abs(poly.normal[i]));axes=[i for i in range(3) if i!=axis]
    for li in poly.loop_indices:
     co=ob.data.vertices[ob.data.loops[li].vertex_index].co;uv.data[li].uv=(co[axes[0]]/scale[0],co[axes[1]]/scale[1])
   ob['materialRevision']=VERSION;count+=1
 return {'version':VERSION,'updated_mesh_materials':count,'materials':[m.name for m in cache.values()],'geometry_changed':False}
