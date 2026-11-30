
"""Utilities for the two standalone course buildings, in local Blender coordinates."""
import bpy

BOX_CORNERS = ((-1,-1,-1),(-1,-1,1),(-1,1,-1),(-1,1,1),
               (1,-1,-1),(1,-1,1),(1,1,-1),(1,1,1))
# Outward winding: the top face supports the downward walk ray.
BOX_FACES = ((2,6,4,0),(5,7,3,1),(4,5,1,0),(3,7,6,2),(1,3,2,0),(6,7,5,4))


def material(name, color, roughness=.75):
    result = bpy.data.materials.new(name)
    result.diffuse_color = (*color, 1)
    result.use_nodes = True
    shader = result.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    return result


def mesh(name, vertices, faces, material):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.materials.append(material)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def box(name, x, y, z, width, depth, height, material):
    vertices = [(x + a * width / 2, y + b * depth / 2, z + c * height / 2)
                for a, b, c in BOX_CORNERS]
    return mesh(name, vertices, BOX_FACES, material)


def batch_details(building, name):
    """Combine like materials and evidence while keeping the editable source components."""
    scene = bpy.context.scene
    groups = {}
    for obj in list(scene.objects):
        if obj.type != "MESH" or str(obj.get("building_id")) != building:
            continue
        if not obj.get("batch_detail") or len(obj.data.materials) != 1 or obj.data.uv_layers:
            continue
        mat = obj.data.materials[0]
        evidence = obj.get("evidence", "INFERRED")
        source = obj.get("source", "Parameterized visual reconstruction")
        vertices, faces, objects = groups.setdefault((mat, evidence, source), ([], [], []))
        offset = len(vertices)
        vertices.extend(tuple(obj.matrix_world @ vertex.co) for vertex in obj.data.vertices)
        faces.extend(tuple(offset + index for index in face.vertices) for face in obj.data.polygons)
        objects.append(obj)
    for (mat, evidence, source), (vertices, faces, objects) in groups.items():
        if len(objects) < 2:
            continue
        result = mesh(f"{name} / {mat.name} / {evidence}", vertices, faces, mat)
        result["building_id"] = building
        result["building_name"] = name
        result["evidence"] = evidence
        result["source"] = source
        result["component_count"] = len(objects)
        for obj in objects:
            bpy.data.objects.remove(obj, do_unlink=True)
    bpy.context.view_layer.update()
