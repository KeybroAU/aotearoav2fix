"""Write a finished prop as a DayZ model with its pictures, and render previews from those same baked pictures."""
import math
import os
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image

import kit
import p3d

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "KeybroNZProps"
PRE = "KeybroNZProps\\data\\"
PEN = "dz\\data\\data\\penetration\\%s.rvmat"
ROADWAY = "dz\\surfaces\\data\\roadway\\%s.paa"


def game(v):
    """Blender (front -y, z up) to DayZ (front +z, y up)."""
    v = np.asarray(v, float)
    return np.stack([-v[..., 0], v[..., 2], -v[..., 1]], -1)


def smooth_image(a, size):
    im = Image.fromarray(np.uint8(np.clip(a, 0, 1) * 255 + 0.5))
    return im if im.width == size else im.resize((size, size), Image.LANCZOS)


def save_maps(prop, co, no, pr):
    d = MOD / "data"
    d.mkdir(parents=True, exist_ok=True)
    half = prop.tex // 2
    smooth_image(co, prop.tex).save(d / f"{prop.name}_co.jpg", quality=92, subsampling=0)
    # DayZ reads green the other way up from Blender, like the animal mods' normal maps
    n = no.copy()
    n[..., 1] = 1 - n[..., 1]
    smooth_image(n, half).save(d / f"{prop.name}_nohq.jpg", quality=94, subsampling=0)
    metal, rough, _ = pr[..., 0], pr[..., 1], pr[..., 2]
    spec = np.stack([np.ones_like(metal), 0.10 + 0.62 * metal + 0.18 * (1 - rough) * (1 - metal), (1 - rough) ** 1.25 * 0.9], -1)
    smooth_image(spec, half).save(d / f"{prop.name}_smdi.jpg", quality=92, subsampling=0)
    stage = 'class Stage%d\n{\n\ttexture="%s";\n\tuvSource="tex";\n\tclass uvTransform\n\t{\n\t\taside[]={1,0,0};\n\t\tup[]={0,1,0};\n\t\tdir[]={0,0,0};\n\t\tpos[]={0,0,0};\n\t};\n};\n'
    body = ("ambient[]={1,1,1,1};\ndiffuse[]={1,1,1,1};\nforcedDiffuse[]={0,0,0,0};\nemmisive[]={0,0,0,1};\nspecular[]={0.5,0.5,0.5,1};\n"
            "specularPower=80;\nPixelShaderID=\"Super\";\nVertexShaderID=\"Super\";\n")
    body += stage % (1, PRE + prop.name + "_nohq.paa") + stage % (2, "#(argb,8,8,3)color(0.5,0.5,0.5,1,DT)") + stage % (3, "#(argb,8,8,3)color(0,0,0,0,MC)")
    body += stage % (4, "#(argb,8,8,3)color(1,1,1,1,AS)") + stage % (5, PRE + prop.name + "_smdi.paa")
    body += 'class Stage6\n{\n\ttexture="#(ai,64,64,1)fresnel(1.3,0.7)";\n\tuvSource="none";\n};\n'
    body += 'class Stage7\n{\n\ttexture="dz\\data\\data\\env_land_co.paa";\n\tuseWorldEnvMap="true";\n\tuvSource="tex";\n\tclass uvTransform\n\t{\n\t\taside[]={1,0,0};\n\t\tup[]={0,1,0};\n\t\tdir[]={0,0,0};\n\t\tpos[]={0,0,0};\n\t};\n};\n'
    (d / f"{prop.name}.rvmat").write_text(body, newline="\n")


def visual(ob, prop, res, shadow=False):
    co, faces, no, uv, vi, vg = kit.arrays(ob)
    L = p3d.Lod(res)
    L.points = [tuple(p) for p in game(co)]
    gn = -game(no)
    key, uniq, remap = {}, [], np.empty(len(no), int)
    for i, t in enumerate(map(tuple, np.round(gn, 3))):
        if t not in key:
            key[t] = len(uniq)
            uniq.append(tuple(gn[i]))
        remap[i] = key[t]
    L.normals = uniq
    tex, rv = ("", "") if shadow else (PRE + prop.name + "_co.paa", PRE + prop.name + ".rvmat")
    for f in faces:
        L.faces.append(([(int(vi[c]), int(remap[c]), float(uv[c][0]), float(1 - uv[c][1])) for c in f], tex, rv))
    names = set(vg) - {"static"}
    for name in names:
        pts = [i for i, g in enumerate(vg) if g == name]
        L.sel_points[name] = {i: 1.0 for i in pts}
        L.sel_faces[name] = {j for j, f in enumerate(faces) if all(vg[vi[c]] == name for c in f)}
    return L


def solids(prop, res):
    L = p3d.Lod(res)
    for i, (pts, pen, group) in enumerate(prop.solids, 1):
        v, f = p3d.hull(game(pts))
        sel = ("Component%02d" % i,) + ((group,) if group else ())
        L.add(v, f, mat=PEN % pen, select=sel)
    if res == p3d.GEOMETRY:
        L.mass = prop.mass
        L.props.update({"autocenter": "0", "class": prop.kind or "house", "map": "fence" if prop.kind == "fence" else "hide", "prefershadowvolume": "0", "damage": "no"})
    return L


def write(prop, ob):
    full = kit.tris(ob.data)
    small = max(o for o in ob.dimensions)
    step = [(1.0, ob)]
    t2 = light(ob, 0.018, full * 0.42, 2500)
    t3 = light(ob, 0.05, full * 0.14, 700)
    t4 = light(ob, min(0.16, small * 0.12), full * 0.04, 180)
    step += [(2.0, t2), (3.0, t3), (4.0, t4)]
    if small > 2.5:       # big things are seen from far away
        step.append((6.0, light(ob, min(0.25, small * 0.1), full * 0.015, 60)))
    lods = [visual(o, prop, r) for r, o in step]
    lods.append(visual(t3, prop, p3d.SHADOW, shadow=True))
    lods += [solids(prop, r) for r in (p3d.GEOMETRY, p3d.VIEW, p3d.FIRE)]
    if prop.walk:
        w = p3d.Lod(3e15)
        for x0, y0, x1, y1, z, kind in prop.walk:
            v = game([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)])
            w.add(v, [(3, 2, 1, 0)], tex=ROADWAY % kind)
        lods.append(w)
    m = p3d.Lod(p3d.MEMORY)
    allp = game(kit.arrays(ob)[0])
    lo, hi = allp.min(0), allp.max(0)
    m.point("ce_center", (lo + hi) / 2 * [1, 0, 1])
    m.point("ce_radius", (hi[0], 0, hi[2]))
    m.point("boundingbox_min", lo)
    m.point("boundingbox_max", hi)
    for name, (a, b, hand) in prop.doors.items():
        m.add(game([a, b]), [], select=(name + "_axis",))
        m.point(name + "_action", game(hand))
    lods.append(m)
    c = p3d.Lod(p3d.LANDCONTACT)
    c.add([(lo[0], 0, lo[2]), (hi[0], 0, lo[2]), (hi[0], 0, hi[2]), (lo[0], 0, hi[2])], [])
    lods.append(c)
    MOD.joinpath("data").mkdir(parents=True, exist_ok=True)
    p3d.write(MOD / "data" / f"{prop.name}.p3d", lods)
    info = {"name": prop.name, "title": prop.title, "triangles": [kit.tris(o.data) for _, o in step], "size": [round(float(x), 2) for x in hi - lo],
            "min": [round(float(x), 3) for x in lo], "max": [round(float(x), 3) for x in hi], "solids": len(prop.solids), "tex": prop.tex,
            "doors": list(prop.doors), "fence": prop.kind == "fence",
            "loot": [[[round(float(x), 3) for x in game(p)], r, h, k] for p, r, h, k in prop.loot]}
    return info, [o for _, o in step]


def light(ob, drop, target, cap):
    return kit.light(ob, drop, max(30, min(target, cap)))


# --- pictures ------------------------------------------------------------------------------------
def painted(name):
    """The baked pictures as a Blender material, read back from the files the game will use."""
    if "b_" + name in bpy.data.materials:
        return bpy.data.materials["b_" + name]
    m = bpy.data.materials.new("b_" + name)
    m.use_nodes = True
    nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    def im(suffix, data):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(MOD / "data" / f"{name}_{suffix}.jpg"), check_existing=True)
        if data:
            n.image.colorspace_settings.name = "Non-Color"
        return n
    nt.links.new(im("co", False).outputs[0], bs.inputs["Base Color"])
    s = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(im("smdi", True).outputs[0], s.inputs[0])

    def calc(op, a, b, clamp=True):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp
        nt.links.new(a, n.inputs[0])
        n.inputs[1].default_value = b
        return n.outputs[0]
    nt.links.new(calc("MULTIPLY", calc("SUBTRACT", s.outputs[1], 0.28), 2.0), bs.inputs["Metallic"])
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = "SUBTRACT"
    n.inputs[0].default_value = 1
    nt.links.new(calc("POWER", calc("DIVIDE", s.outputs[2], 0.9), 0.8), n.inputs[1])
    nt.links.new(n.outputs[0], bs.inputs["Roughness"])
    c = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(im("nohq", True).outputs[0], c.inputs[0])
    j = nt.nodes.new("ShaderNodeCombineColor")
    g = nt.nodes.new("ShaderNodeMath")
    g.operation = "SUBTRACT"
    g.inputs[0].default_value = 1
    nt.links.new(c.outputs[1], g.inputs[1])
    nt.links.new(c.outputs[0], j.inputs[0]), nt.links.new(g.outputs[0], j.inputs[1]), nt.links.new(c.outputs[2], j.inputs[2])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(j.outputs[0], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], bs.inputs["Normal"])
    return m


def paint_over(ob, name):
    ob.data.materials.clear()
    ob.data.materials.append(painted(name))
    for p in ob.data.polygons:
        p.material_index = 0
    me = ob.data
    for lay in [l.name for l in me.uv_layers if l.name != "atlas"]:
        me.uv_layers.remove(me.uv_layers[lay])


def stage(outdoor=True, strength=1.0, az=-38, el=42):
    s = bpy.context.scene
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.50, 0.60, 0.72, 1)
    bg.inputs[1].default_value = 0.75 * strength
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.angle, sun.color = 3.6 * strength, 0.02, (1, 0.95, 0.86)
    so = bpy.data.objects.new("sun", sun)
    so.rotation_euler = (math.radians(90 - el), 0, math.radians(az))
    s.collection.objects.link(so)
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = 0.25


def ground(kind="grass", size=60, z=0.0):
    me = bpy.data.meshes.new("g")
    a = size / 2
    me.from_pydata([(-a, -a, z), (a, -a, z), (a, a, z), (-a, a, z)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new("g", me)
    bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new("g")
    m.use_nodes = True
    nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Roughness"].default_value = 0.95
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1, n2 = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value = 1.1, 8
    n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = 45, 4
    r = nt.nodes.new("ShaderNodeValToRGB")
    mx = nt.nodes.new("ShaderNodeMath")
    mx.operation = "MULTIPLY_ADD"
    mx.inputs[1].default_value, mx.inputs[2].default_value = 0.5, 0
    for n in (n1, n2):
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    nt.links.new(n1.outputs[0], mx.inputs[0])
    md = nt.nodes.new("ShaderNodeMath")
    md.operation = "MULTIPLY"
    md.inputs[1].default_value = 0.5
    nt.links.new(n2.outputs[0], md.inputs[0]), nt.links.new(md.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], r.inputs[0])
    c = {"grass": ("47512c", "5f673b"), "gravel": ("5d5a53", "8c877c"), "boards": ("77716a", "857f76")}[kind]
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.38, 0.62
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*kit.srgb(c[0]), 1), (*kit.srgb(c[1]), 1)
    nt.links.new(r.outputs[0], bs.inputs["Base Color"])
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Distance"].default_value = 0.03
    nt.links.new(n2.outputs[0], b.inputs["Height"]), nt.links.new(b.outputs[0], bs.inputs["Normal"])
    me.materials.append(m)
    return o


def shoot(path, eye, look, w=960, h=640, lens=45, samples=40):
    s = bpy.context.scene
    cam = bpy.data.cameras.new("c")
    cam.lens = lens
    o = bpy.data.objects.new("c", cam)
    s.collection.objects.link(o)
    o.location = eye
    o.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    s.camera = o
    if os.environ.get("DRAFT") and w > 900:
        w, h, samples = w // 2, h // 2, 8
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 5
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.filepath = str(path)
    s.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


def portrait(path, ob, kind, w=960, h=640, yaw=-32, samples=32):
    for o in bpy.data.objects:
        o.hide_render = o is not ob
    stage()
    ground(kind)
    c = [Vector(v) for v in ob.bound_box]
    lo, hi = Vector([min(v[i] for v in c) for i in range(3)]), Vector([max(v[i] for v in c) for i in range(3)])
    lo.z = max(lo.z, 0)
    mid, rad = (lo + hi) / 2, (hi - lo).length / 2
    d = Vector((math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), 0.42)).normalized()
    shoot(path, mid + d * rad * 3.45, mid, w, h, 48, samples)
