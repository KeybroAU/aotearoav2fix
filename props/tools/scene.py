"""Pictures of the props together, read back from the finished .p3d files.

    python scene.py NAME...    lounge, kitchen, bedroom, "bathroom and laundry", "back porch", farm, roadside, yard
"""
import math
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix

import kit
import look
import out
import sets

PICS = out.ROOT / "pictures"


def load(name, lod=0, cache={}):
    key = (name, lod)
    if key not in cache:
        L = look.read(out.MOD / "data" / f"nz_prop_{name}.p3d")
        vis = [x for x in L if x[0] < 1000]
        _, P, N, F, _, _ = vis[lod]
        me = bpy.data.meshes.new(name)
        me.from_pydata(np.stack([-P[:, 0], -P[:, 2], P[:, 1]], 1).tolist(), [], [[v[0] for v in f] for f in F])
        uv = me.uv_layers.new(name="atlas")
        uv.data.foreach_set("uv", np.array([(v[2], 1 - v[3]) for f in F for v in f], np.float32).ravel())
        n = -N[[v[1] for f in F for v in f]]
        me.polygons.foreach_set("use_smooth", [True] * len(F))
        me.normals_split_custom_set(np.stack([-n[:, 0], -n[:, 2], n[:, 1]], 1).tolist())
        me.materials.append(out.painted("nz_prop_" + name))
        cache[key] = me
    return cache[key]


def put(name, x, y, z=0.0, yaw=0.0, lod=0):
    o = bpy.data.objects.new(name, load(name, lod))
    o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    bpy.context.scene.collection.objects.link(o)
    return o


def plain(name, c, rough=.85, c2=None, scale=(1, 1, 1), bump=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Roughness"].default_value = rough
    tc, mp, n, r = (nt.nodes.new("ShaderNode" + k) for k in ("TexCoord", "Mapping", "TexNoise", "ValToRGB"))
    mp.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 8
    nt.links.new(tc.outputs["Object"], mp.inputs[0]), nt.links.new(mp.outputs[0], n.inputs[0]), nt.links.new(n.outputs[0], r.inputs[0]), nt.links.new(r.outputs[0], bs.inputs["Base Color"])
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .35, .65
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*kit.srgb(c), 1), (*kit.srgb(c2 or c), 1)
    return m


def block(size, loc, m):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    me = bpy.data.meshes.new("b")
    bm.to_mesh(me)
    me.materials.append(m)
    o = bpy.data.objects.new("b", me)
    o.location = loc
    bpy.context.scene.collection.objects.link(o)


WALL = {"lounge": ("8f9a80", "a3ac92"), "kitchen": ("c9b98e", "d6c9a4"), "bedroom": ("a8a7a0", "b9b7ae"), "bathroom and laundry": ("a9bcb9", "bccbc7"), "back porch": ("8a6a48", "9c7b56")}


def room(name):
    (W, D), things = sets.SETS[name]
    c = WALL[name]
    wall, trim = plain("wall", c[0], .8, c[1], (.5, .5, .3)), plain("trim", "cfc9b8", .5, "d8d2c2")
    H = 2.5
    block((W, .08, H), (0, D / 2 + .04, H / 2), wall), block((.08, D, H), (-W / 2 - .04, 0, H / 2), wall), block((.08, D, H), (W / 2 + .04, 0, H / 2), wall)
    block((W + .2, D + .6, .1), (0, -.3, H + .05), plain('ceil', 'c9c5b9', .9)), block((W + 1, D + 1, .02), (0, 0, -.03), plain('under', '2a1d14'))
    block((W, .02, .14), (0, D / 2 - .008, .07), trim)
    for s in (-1, 1):
        block((.016, D, .14), (s * (W / 2 - .008), 0, .07), trim)
    n = int(W / .11)
    tones = [plain(f"fl{i}", a, .45, b, (22, 1.2, 1)) for i, (a, b) in enumerate((("6b4428", "7d5232"), ("5f3c23", "70492c"), ("754c2d", "875a37")))]
    random.seed(4)
    if "bath" in name or name == "kitchen":
        a, b = plain("li1", "b8b09a", .35, "a89f88"), plain("li2", "5f6f62", .35, "55645a")
        k = .30
        for i in range(-10, 10):
            for j in range(-10, 10):
                if abs((i + .5) * k) < W / 2 + k and abs((j + .5) * k) < D / 2 + k:
                    block((k - .002, k - .002, .02), ((i + .5) * k, (j + .5) * k, -.01), (a, b)[(i + j) % 2])
    else:
        for i in range(n + 1):
            block((W / n - .003, D + 1, .02), (-W / 2 + (i + .5) * W / n, 0, -.01), random.choice(tones))
    for t, x, y, z, yaw in things:
        put(t, x, y, z, yaw)
    s = bpy.context.scene
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    bg = next(q for q in w.node_tree.nodes if q.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.72, .78, .88, 1), .55
    for loc, rot, size, e, col in (((-W * .25, -D * .95, 2.3), (64, 0, -18), 2.0, 130, (1, .95, .87)), ((W * .15, -.2, 2.42), (0, 0, 0), .7, 22, (1, .84, .62))):
        li = bpy.data.lights.new("a", "AREA")
        li.energy, li.size, li.color = e, size, col
        o = bpy.data.objects.new("a", li)
        o.location, o.rotation_euler = loc, [math.radians(q) for q in rot]
        s.collection.objects.link(o)
    s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure = "AgX", "AgX - Medium High Contrast", .35
    out.shoot(PICS / f"{name.replace(' ', '_')}.png", (.2, -D / 2 - 1.75, 1.6), (0, .35, .86), 1500, 900, 25, 48)


def grass(x0, x1, y0, y1, n, clear=()):
    """Paddock grass for the pictures only."""
    rng = np.random.default_rng(5)
    p = np.stack([rng.uniform(x0, x1, n), rng.uniform(y0, y1, n)], 1)
    for a, b, c, d in clear:
        p = p[~((p[:, 0] > a) & (p[:, 0] < c) & (p[:, 1] > b) & (p[:, 1] < d))]
    n = len(p)
    clump = np.sin(p[:, 0] * 2.1) * np.sin(p[:, 1] * 1.7) * .5 + .5
    h = rng.uniform(.05, .15, n) * (.6 + clump)
    a = rng.uniform(0, 6.28, n)
    w = .006
    d = np.stack([np.cos(a), np.sin(a)], 1)
    lean = rng.normal(0, .05, (n, 2))
    V = np.zeros((n, 3, 3))
    V[:, 0, :2], V[:, 1, :2], V[:, 2, :2] = p - d * w, p + d * w, p + lean
    V[:, 2, 2] = h
    me = bpy.data.meshes.new("grass")
    me.from_pydata(V.reshape(-1, 3).tolist(), [], np.arange(3 * n).reshape(-1, 3).tolist())
    me.materials.append(plain("gr", "4f5c28", .8, "7c8442", (.8, .8, .8)))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("grass", me))


def hills():
    for k, (y, h, c) in enumerate(((60, 9, "59683a"), (130, 26, "6d7d5a"), (260, 60, "84938a"))):
        xs = np.linspace(-320, 320, 90)
        z = h * (.55 + .3 * np.sin(xs / (23 + k * 17) + k * 2) + .15 * np.sin(xs / 9.0 + k))
        V = [(x, y, -2) for x in xs] + [(x, y + h * 1.6, q) for x, q in zip(xs, z)]
        n = len(xs)
        me = bpy.data.meshes.new("hill")
        me.from_pydata(V, [], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)])
        me.polygons.foreach_set("use_smooth", [True] * (n - 1))
        me.materials.append(plain(f"h{k}", c, 1, "%02x%02x%02x" % tuple(int(int(c[i:i + 2], 16) * .82) for i in (0, 2, 4)), (.06, .06, .06)))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("hill", me))


def outside(name):
    out.stage(az=-52, el=34)
    out.ground("grass", 700)
    hills()
    if name == "farm":
        [put("fence_wire", x, 3.2) for x in (-12.1, -7.1, -2.1, 7.1, 12.1)]
        block((4.0, 40, .02), (2.6, 12, 0), plain("track", "6f685b", 1, "8b8474", (5, 5, 5)))
        put("farm_gate", 2.6, 3.2), put("fence_strainer", .42, 3.2, 0, 180)
        put("sheep_ramp", -4.6, 6.6, 0, 20), [put("sheep_yard", -2.0 + i * 3, 7.6) for i in range(3)]
        put("water_tank", 8.6, 8.2, 0, 10), put("trough", 5.6, 5.9), put("silage_bales", -9.5, 7.2, 0, 15), put("beehives", -3.6, 1.2, 0, 10), put("woodpile", 5.6, 1.4, 0, -14)
        grass(-14, 13, -3, 12, 330000, [(.55, -3, 4.65, 12)])
        out.shoot(PICS / "farm.png", (-.9, -5.2, 2.0), (-.5, 4.0, .95), 1600, 900, 23, 40)
    elif name == "roadside":
        m, g = plain("road", "4c4a46", .95, "5c5954", (9, 9, 9)), plain("shoulder", "7d766a", 1, "918a7c", (12, 12, 12))
        block((60, 5.6, .03), (0, -2.6, 0), m), block((60, 1.5, .02), (0, .7, 0), g), block((4.2, 14, .024), (4.6, 7.5, 0), g)
        put("cattle_stop", 4.6, 3.0), put("honesty_stall", -2.3, 2.3, 0, 8), put("letterbox_row", 1.0, 2.1, 0, -4), put("letterbox_can", 7.6, 1.9, 0, 8), put("letterbox_microwave", 8.7, 2.1, 0, -10)
        put("sign_kiwi", -5.1, 1.7, 0, 20), put("sign_aa", 2.3, 3.6, 0, 8), put("sign_onelane", 10.3, 2.3, 0, -12)
        [put("fence_wire", x, 5.0) for x in (-14, -9, -4, -.05, 10.2, 15.2)]
        grass(-13, 14, 1.35, 12, 300000, [(2.4, 1, 6.8, 12)])
        out.shoot(PICS / "roadside.png", (.2, -5.6, 1.9), (1.9, 2.6, 1.25), 1600, 900, 22, 40)
    else:
        put("trampoline", -3.6, 4.9, 0, 20), put("clothesline", .6, 5.6, 0, 15), put("tin_boat", 4.3, 2.3, 0, 24), put("kayak_rack", 5.2, 6.6, 0, -12), put("long_drop", -7.2, 5.6, 0, 22), put("picnic_table", -.5, .9, 0, 12), put("sign_doc", -4.2, 1.2, 0, 24)
        grass(-12, 12, -2, 12, 320000)
        out.shoot(PICS / "yard.png", (-.3, -5.4, 2.1), (-.2, 3.4, .95), 1600, 900, 23, 40)


if __name__ == "__main__":
    for a in sys.argv[1:]:
        kit.reset(3)
        load.__defaults__[1].clear()
        (room if a in sets.SETS else outside)(a)
