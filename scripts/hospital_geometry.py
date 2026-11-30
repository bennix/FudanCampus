
"""Hospital 38 from IMG_5797–5806; dimensions are approximate local meters."""
from pathlib import Path
import math

import bpy
from course_geometry import box, material, mesh

NAME = "校医院"
MAIN = {"x": 0, "y": 4.2, "width": 17.2, "depth": 9.0, "stories": 5, "pitch": 2.8}
WING = {"x": -6.0, "y": -4.8, "width": 5.2, "depth": 9.0, "stories": 3, "pitch": 2.8}
TOWER = {"x": 7, "y": -1.6, "width": 2.7, "depth": 4.0, "height": 14.9}
ENTRANCE = {"x": 2.55, "y": -1.3, "width": 7.1}
TEXTURE = Path(__file__).resolve().parents[1] / "references/course-project/38_hospital/plaque.jpg"


def build_hospital():
    plaster = material("Hospital white grey panels", (.69, .71, .71))
    trim = material("Hospital pale coping", (.78, .79, .77))
    seam = material("Hospital panel reveals", (.37, .40, .40))
    glass = material("Hospital blue glazing", (.065, .12, .17), .24)
    lobby_glass = material("Hospital lobby glazing", (.12, .20, .23), .32)
    frame = material("Hospital anodized frames", (.53, .57, .56), .47)
    charcoal = material("Hospital canopy fascia", (.065, .08, .085))
    paving = material("Hospital courtyard stone", (.49, .49, .45))
    joint = material("Hospital paving joints", (.34, .38, .33))
    concrete = material("Hospital steps and plinth", (.29, .31, .29))
    roof = material("Hospital roof membrane", (.37, .39, .39))
    vent = material("Hospital condenser grilles", (.34, .35, .32))
    red = material("Hospital red medical mark", (.52, .036, .035))

    def tag(obj, evidence, source, batch=False):
        obj["building_id"] = "38"
        obj["building_name"] = NAME
        obj["evidence"] = evidence
        obj["source"] = source
        obj["batch_detail"] = batch
        return obj

    def add(label, x, y, z, w, d, h, mat, source="IMG_5803", evidence="OBSERVED", batch=False):
        return tag(box(label, x, y, z, w, d, h, mat), evidence, source, batch)

    def block(label, spec, sources):
        x, y, w, d, stories, pitch = spec.values()
        h = stories * pitch
        add(label, x, y, h / 2, w, d, h, plaster, sources)
        add(label + " coping", x, y, h + .07, w + .38, d + .38, .18, trim, sources)
        add(label + " roof", x, y, h + .17, w - .25, d - .25, .06, roof,
            "Flat roof silhouette; roof surface concealed", "INFERRED")
        add(label + " plinth", x, y, .12, w + .11, d + .11, .24, concrete, sources)
        for level in range(1, stories):
            z = level * pitch + .22
            for side in (-1, 1):
                add("Panel reveal", x, y + side * (d / 2 + .014), z, w, .025, .026, seam, sources, batch=True)
                add("Panel reveal", x + side * (w / 2 + .014), y, z, .025, d, .026, seam, sources, batch=True)

    def facing(label, axis, along, face, z, span, depth, height, mat, sign, offset, source, evidence):
        args = (along, face + sign * offset, span, depth) if axis == "y" else (
            face + sign * offset, along, depth, span)
        x, y, w, d = args
        return add(label, x, y, z, w, d, height, mat, source, evidence, True)

    def window(axis, along, face, z, sign, source, width=1.35, evidence="OBSERVED"):
        def part(label, u, height_z, span, thick, height, mat, offset):
            facing(label, axis, u, face, height_z, span, thick, height, mat, sign, offset, source, evidence)
        part("Window frame", along, z, width + .12, .11, 1.22, frame, .055)
        part("Window glazing", along, z, width, .02, 1.09, glass, .117)
        part("Window mullion", along, z, .035, .018, 1.10, frame, .14)
        part("Window transom", along, z + .31, width, .018, .037, frame, .14)
        part("Window sill", along, z - .62, width + .20, .19, .08, trim, .10)

    def condenser(axis, along, face, z, sign, source):
        facing("Condenser box", axis, along, face, z, .51, .27, .36, trim, sign, .20, source, "OBSERVED")
        facing("Condenser grille", axis, along, face, z, .27, .027, .23, vent, sign, .35, source, "OBSERVED")
        for u in (-.16, .16):
            facing("Condenser mount", axis, along + u, face, z - .23, .035, .25, .22,
                   frame, sign, .16, source, "OBSERVED")

    block("Five-storey main block", MAIN, "IMG_5801; IMG_5803")
    block("Three-storey west wing", WING, "IMG_5797–5799; IMG_5804–5805")
    front = MAIN["y"] - MAIN["depth"] / 2
    west = -MAIN["width"] / 2
    for floor in range(MAIN["stories"]):
        z = 1.63 + floor * MAIN["pitch"]
        for i, x in enumerate((-7.20, -4.8, -2.4, .0, 2.4, 4.8, 7.2)):
            if floor or x < -2.4:
                window("y", x, front, z, -1, "IMG_5803", 1.65 if 2 <= i <= 5 else 1.35)
                if (i, floor) in {(1, 1), (1, 2), (1, 3), (1, 4), (2, 2), (2, 4)}:
                    condenser("y", x + .35, front, z - .94, -1, "IMG_5803")
            window("y", x, 8.7, z, 1, "Repeat of observed bay spacing; rear unseen",
                   evidence="INFERRED")
        for i, y in enumerate((.7, 2.6, 4.5, 6.4, 8.0)):
            window("x", y, west, z, -1, "IMG_5800–5801", 1.25)
            window("x", y, 8.6, z, 1, "East facade largely masked", evidence="INFERRED")
            if (i + floor) % 3 != 0:
                condenser("x", y + .36, west, z - .86, -1, "IMG_5800–5801")

    for floor in range(WING["stories"]):
        z = 1.52 + floor * WING["pitch"]
        for i, y in enumerate((-8.0, -5.2, -2.45)):
            window("x", y, -8.6, z, -1, "IMG_5799", 1.60)
            window("x", y, -3.4, z, 1, "IMG_5804–5805", 1.56)
            if (floor + i) % 4 != 0:
                condenser("x", y + .53, -3.4, z - .86, 1, "IMG_5804–5805")
                condenser("x", y + .53, -8.6, z - .86, -1, "IMG_5799")
        if floor:
            window("y", -5.36, -9.3, z, -1, "IMG_5797–5798", .88)
    add("Raised wing side entry", -5.36, -9.33, 1.48, .95, .09, 2.12, charcoal, "IMG_5797–5798")
    for i in range(3):
        add("Wing side stair", -5.36, -9.55 - .22 * i, (.45 - .13 * i) / 2,
            1.55, .38, .45 - .13 * i, concrete, "IMG_5798")
    for x in (-6.06, -4.65):
        for y, h in ((-9.5, 1.18), (-10.06, .91)):
            add("Wing stair baluster", x, y, h / 2, .04, .04, h, frame, "IMG_5798", batch=True)
        rail = add("Wing stair railing", x, -9.78, 1.045, .04, .64, .04, frame, "IMG_5798", batch=True)
        rail.rotation_euler.x = math.atan2(.27, .56)
        rail.location = (0, 0, 0)
        # Rotate vertices about the center because helper meshes carry local positions.
        for vertex in rail.data.vertices:
            y, z = vertex.co.y + 9.78, vertex.co.z - 1.045
            a = rail.rotation_euler.x
            vertex.co.y, vertex.co.z = -9.78 + y * math.cos(a) - z * math.sin(a), 1.045 + y * math.sin(a) + z * math.cos(a)
        rail.rotation_euler.x = 0
    for dx, dz in ((-.27, 0), (.27, 0), (0, -.27), (0, .27)):
        add("Wing red emblems", -5.36 + dx, -9.34, 5.94 + dz, .27, .044, .27, red,
            "IMG_5797–5798", batch=True)

    for x in (-7.82, -3.02, 4.29):
        add("Courtyard rainwater downpipe", x, front - .085, 6.95, .071, .10, 13.5, trim,
            "IMG_5803", batch=True)
    for y in (-7.13, -1.73, 1.24, 5.40, 8.48):
        h = 8.3 if y < 0 else 13.7
        add("Street rainwater downpipe", west - .086, y, h / 2, .104, .074, h, trim,
            "IMG_5799–5801", batch=True)
    add("Street service door", -8.66, -1.2, 1.13, .11, .98, 2.22, frame, "IMG_5800")
    for y in (-9.25, -.35):
        add("Wing roof rail", -6, y, 8.78, 5.3, .037, .044, frame, "IMG_5798", batch=True)
        for x in (-8.55, -6.1, -3.45):
            add("Wing roof rail post", x, y, 8.63, .034, .034, .29, frame, "IMG_5798", batch=True)

    x, y, width, depth, height = TOWER.values()
    add("Glazed stair tower core", x, y, height / 2, width, depth, height, glass,
        "IMG_5797; IMG_5803; IMG_5806")
    add("Glazed tower roof cap", x, y, height + .11, width + .26, depth + .26, .24, trim,
        "IMG_5797; IMG_5806")
    for x0 in (x - width / 2, x, x + width / 2):
        add("Tower vertical mullion", x0, y - depth / 2 - .062, height / 2, .06, .058, height, frame,
            "IMG_5803; IMG_5806", batch=True)
    for y0 in (y - depth / 2, y, y + depth / 2):
        add("Tower vertical mullion", x - width / 2 - .035, y0, height / 2, .057, .06, height, frame,
            "IMG_5803; IMG_5806", batch=True)
    for i in range(1, 11):
        z = i * height / 11
        add("Tower horizontal transom", x, y - depth / 2 - .065, z, width, .065, .048, frame,
            "IMG_5803; IMG_5806", batch=True)
        add("Tower horizontal transom", x - width / 2 - .065, y, z, .065, depth, .048, frame,
            "IMG_5803; IMG_5806", batch=True)

    # The courtyard opens south between the wing and tower. Keep the paving
    # at the existing outdoor grade and within the building contribution.
    add("Outpatient paved approach", 1.17, -5.65, -.03, 8.73, 10.20, .14, paving,
        "IMG_5803–5806")
    for i in range(1, 20):
        add("Pavement joint", 1.17, -.55 - i * .50, .041, 8.72, .019, .004, joint,
            "IMG_5803", batch=True)
    for i in range(1, 17):
        add("Pavement joint", -3.195 + i * .50, -5.65, .041, .019, 10.14, .004, joint,
            "IMG_5803", batch=True)
    x, y, width = ENTRANCE.values()
    for i in range(3):
        top = .45 - .15 * i
        add("Outpatient entry steps", x, y - .93 - i * .26, top / 2, width + .55, .48, top, concrete)
    add("Outpatient entry canopy", x, y - .15, 3.35, width + .35, 2.05, .18, charcoal)
    add("Outpatient glazing", x, y - .9, 1.895, width, .10, 2.88, lobby_glass)
    add("Outpatient sliding door", x, y - .975, 1.58, 2.25, .065, 2.15, glass)
    for dx in (-3.5, -2.35, -1.13, 0, 1.13, 2.35, 3.5):
        add("Outpatient lobby mullion", x + dx, y - 1, 1.9, .052, .062, 2.9, charcoal, batch=True)
    add("Outpatient lobby transom", x, y - 1, 1.35, width, .062, .052, frame, batch=True)
    for dx in (-.45, .45):
        add("Door pull", x + dx, y - 1.065, 1.41, .034, .05, .34, frame, batch=True)

    plaque = material("Hospital plaque photo", (.58, .52, .33))
    image_node = plaque.node_tree.nodes.new("ShaderNodeTexImage")
    image_node.image = bpy.data.images.load(str(TEXTURE), check_existing=True)
    image_node.image.pack()
    shader = plaque.node_tree.nodes.get("Principled BSDF")
    plaque.node_tree.links.new(image_node.outputs["Color"], shader.inputs["Base Color"])
    sign = mesh("校医院 plaque", [(x-2.05,front-.027,5.32),(x+2.05,front-.027,5.32),
                                (x+2.05,front-.027,6.12),(x-2.05,front-.027,6.12)],
                [(0,1,2,3)], plaque)
    uv = sign.data.uv_layers.new()
    for loop, coordinate in zip(uv.data, ((0,0),(1,0),(1,1),(0,1))):
        loop.uv = coordinate
    tag(sign, "OBSERVED", "IMG_5803; rectified plaque crop")
