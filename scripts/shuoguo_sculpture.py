"""Shuoguo: a split metallic fruit, based on the credited 2021 front photograph.

Dimensions and rotation remain estimates. No botanical crown is visible.
Independent random generator preserves every surrounding plant/building mesh.
"""
import math
import random
import bpy
import bmesh
import numpy as np

CENTER = (6, -10, 2.35)
RADIUS = .83
THICKNESS = .032


def material(name, color, roughness, metallic):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = roughness
    p.inputs['Metallic'].default_value = metallic
    # Original procedural weathering, embedded in glTF; no reference photo used
    # as a texture. Broad oxidised patches and fine grain survive browser export.
    yy,xx=np.mgrid[0:128,0:256]
    rng=np.random.default_rng(1711)
    wear=np.zeros((128,256))
    for i in range(12):
        a,b=rng.integers(1,9,2);phase=rng.random()*math.tau
        wear+=np.sin(math.tau*(a*xx/256+b*yy/128)+phase)/(i+2)
    wear/=max(abs(wear.min()),abs(wear.max()))
    wear=wear*.13+rng.normal(0,.018,wear.shape)
    rgba=np.ones((128,256,4),dtype=np.float32)
    rgba[:,:,:3]=np.clip(np.array(color)[None,None,:]*(1+wear[:,:,None]),0,1)
    image=bpy.data.images.new(name+' patina',width=256,height=128)
    image.colorspace_settings.name='Non-Color';image.pixels.foreach_set(rgba.ravel());image.pack()
    tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image
    m.node_tree.links.new(tex.outputs['Color'],p.inputs['Base Color'])
    rgba[:,:,:3]=np.clip(roughness+wear[:,:,None]*.55,.1,.8)
    image=bpy.data.images.new(name+' roughness',width=256,height=128)
    image.colorspace_settings.name='Non-Color';image.pixels.foreach_set(rgba.ravel());image.pack()
    tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image
    m.node_tree.links.new(tex.outputs['Color'],p.inputs['Roughness'])
    return m


def sphere(name, radius, location, segments=96, rings=64):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings,
                                       radius=radius, location=location)
    ob = bpy.context.object
    ob.name = name
    return ob


def difference(target, cutter):
    bpy.context.view_layer.objects.active = target
    mod = target.modifiers.new('Actual shell aperture', 'BOOLEAN')
    mod.operation = 'DIFFERENCE'; mod.solver = 'EXACT'; mod.object = cutter
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def build():
    silver = material('Shuoguo weathered silver bronze', (.48, .465, .39), .40, .86)
    inner = material('Shuoguo darker inner shell', (.18, .155, .105), .48, .75)
    gold = [material('Shuoguo golden kernels ' + str(i),
                     (.48 + i*.026, .32 + i*.018, .125 + i*.009), .43 + i*.018, .83)
            for i in range(5)]
    shell = sphere('Sculpture Shuoguo shell', RADIUS, CENTER)
    shell.data.materials.append(silver)
    shell.data.materials.append(inner)
    core = sphere('temporary hollow shell', RADIUS-THICKNESS, CENTER)
    core.data.materials.append(silver); core.data.materials.append(inner)
    for p in core.data.polygons: p.material_index = 1
    difference(shell, core)

    # Broad mouth in the upper front, not a circular hole or a removed top cap.
    # The remaining rear hemisphere makes the curved upper border in the photo.
    edge = [(-1.1,.25),(-.76,.25),(-.69,.30),(-.60,.28),(-.53,.38),
            (-.44,.36),(-.33,.32),(-.22,.31),(-.13,.34),(-.04,.30),
            (.08,.31),(.20,.29),(.31,.33),(.42,.34),(.51,.29),
            (.61,.33),(.68,.26),(.77,.25),(1.1,.25)]
    profile = edge + [(1.1,1.4),(-1.1,1.4)]
    n = len(profile)
    vertices = [(x,y,z) for y in [-1.3,.065] for x,z in profile]
    faces = [tuple(range(n-1,-1,-1)), tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    mesh = bpy.data.meshes.new('Shuoguo opening tool'); mesh.from_pydata(vertices,[],faces)
    cut = bpy.data.objects.new('temporary fruit opening',mesh)
    bpy.context.collection.objects.link(cut); cut.location=CENTER
    bm=bmesh.new(); bm.from_mesh(mesh); bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces)); bm.to_mesh(mesh); bm.free()
    difference(shell,cut)
    # Keep flat cut edges and smoothly shaded curved fruit skin.
    for p in shell.data.polygons:
        p.use_smooth = p.area < .018
    shell['shell_thickness_metres'] = THICKNESS
    shell['aperture'] = 'upper-front irregular mouth; rear shell retained'

    rng=random.Random(171126)
    kernels=[]
    for row,z in enumerate([.285,.43,.565,.69]):
        for col in range(-5,6):
            x=col*.146 + (row%2)*.073 + rng.uniform(-.015,.015)
            zz=z+rng.uniform(-.018,.018)
            # Stay inside the curved rear rim and retain room for each kernel.
            if x*x+zz*zz > .745**2: continue
            radius=rng.uniform(.068,.078)
            y=-math.sqrt(max(.005,.744**2-x*x-zz*zz))
            ob=sphere('Sculpture Shuoguo kernel %02d' % (len(kernels)+1),radius,
                      (CENTER[0]+x,CENTER[1]+y,CENTER[2]+zz),24,16)
            ob.scale=(rng.uniform(.94,1.04),rng.uniform(.94,1.03),rng.uniform(.94,1.03))
            ob.data.materials.append(gold[rng.randrange(len(gold))])
            for p in ob.data.polygons:p.use_smooth=True
            kernels.append(ob)
    # The oblique audit exposed the first version's single floating layer.
    # Continue the fruit cluster into the shell. Hidden packing is inferred,
    # but kernels must occupy a volume rather than form a camera-facing sheet.
    front=list(kernels)
    for seed in front:
        x=seed.location.x-CENTER[0];z=seed.location.z-CENTER[2]
        first=seed.location.y-CENTER[1]
        limit=math.sqrt(max(0,.744**2-x*x-z*z))
        for depth in range(1,12):
            y=first+depth*.132
            if y>limit:break
            ob=sphere('Sculpture Shuoguo kernel %02d' % (len(kernels)+1),.074,
                      (CENTER[0]+x,CENTER[1]+y,CENTER[2]+z),16,12)
            ob.data.materials.append(gold[(depth+len(kernels))%len(gold)])
            for p in ob.data.polygons:p.use_smooth=True
            ob['packing']='inferred internal continuation; not individually measured'
            kernels.append(ob)
    for ob in [shell]+kernels:
        ob['sculpture_id']='shuoguo'
        ob['sculpture_center']=CENTER
        ob['basis']='2021 front photograph: silver split shell with golden kernels; user correction 2026-11-17'
        ob['confidence']='shape photo-guided; metric dimensions and present rotation estimated'
        ob['campusVegetation']=False
        ob.select_set(False)
    return [shell]+kernels
