"""Parts, materials and baking for the NZ props. Runs in Python with the bpy package (Blender as a module).

Draw in metres, z up, the front facing -y, the floor at z = 0. Every prop ends up as one mesh with one baked picture.
"""
import math
import random
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector

ART = Path(__file__).resolve().parent / "art_cache"


def reset(seed=1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(seed)
    np.random.seed(seed)
    MATS.clear()
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.view_settings.view_transform = "Standard"


MATS = {}


# --- materials -------------------------------------------------------------------------------
def srgb(c):
    if isinstance(c, str):
        c = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


def mat(key, c, c2=None, *, grain=0.0, scale=6.0, vary=0.5, rough=0.6, rough2=None, metal=0.0, wear=0.0, wearc="8a8378", wearm=0.0,
        rust=0.0, dirt=0.5, dirtc="2e261c", splash=0.0, moss=0.0, bump=0.15, fine=0.0, weave=0.0, img=None, tile=None, tint=0.1,
        edge=0.006, dust=0.0):
    """One procedural surface.  c, c2: main and second colour. grain: streaks along the part's length (wood).
    wear: paint gone from edges and in chips, showing wearc. rust: rust patches. dirt: in corners. splash: mud near the ground.
    moss: green on top and in the damp. img: picture on the front face. tile: (picture, width in metres) repeated cloth."""
    if key in MATS:
        return key
    m = bpy.data.materials.new(key)
    MATS[key] = m
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    N.clear()

    def node(kind, **kw):
        n = N.new("ShaderNode" + kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def put(sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            L.new(v, sock)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and sock.type == "RGBA":
            sock.default_value = (*v, 1)
        else:
            sock.default_value = v

    def math_(op, a, b=0.0, c_=None, clamp=False):
        n = node("Math", operation=op, use_clamp=clamp)
        put(n.inputs[0], a), put(n.inputs[1], b)
        if c_ is not None:
            put(n.inputs[2], c_)
        return n.outputs[0]

    def mix(a, b, f, mode="MIX"):
        n = node("Mix", data_type="RGBA", blend_type=mode, clamp_factor=True)
        put(n.inputs[0], f), put(n.inputs[6], a), put(n.inputs[7], b)
        return n.outputs[2]

    def ramp(v, lo, hi):
        n = node("MapRange", clamp=True, interpolation_type="SMOOTHSTEP")
        put(n.inputs[0], v), put(n.inputs[1], lo), put(n.inputs[2], hi)
        return n.outputs[0]

    pc = node("Attribute", attribute_name="pc").outputs["Vector"]
    wp = node("Attribute", attribute_name="wp").outputs["Vector"]
    tn = node("Attribute", attribute_name="tint").outputs["Fac"]
    geo = node("NewGeometry")

    def noise(vec, sc, detail=5, rgh=0.6, stretch=None):
        if stretch:
            mp = node("Mapping")
            put(mp.inputs["Vector"], vec)
            mp.inputs["Scale"].default_value = stretch
            vec = mp.outputs[0]
        n = node("TexNoise")
        put(n.inputs["Vector"], vec)
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = sc, detail, rgh
        return n.outputs[0]

    c, c2 = srgb(c), srgb(c2 or c)
    big = noise(pc, scale)
    small = noise(pc, scale * 7, 4, 0.7)
    col = mix(c, c2, ramp(big, 0.5 - 0.35 * vary - 0.02, 0.5 + 0.35 * vary + 0.02)) if c2 != c else mix(c, tuple(x * 0.8 for x in c), ramp(big, 0.3, 0.7))
    h = math_("MULTIPLY", small, 0.25)
    if grain:
        g1 = noise(pc, 9, 6, 0.65, (0.35, 7, 7))
        g2 = noise(pc, 40, 3, 0.6, (0.12, 6, 6))
        g = math_("ADD", math_("MULTIPLY", g1, 0.6), math_("MULTIPLY", g2, 0.4))
        col = mix(col, tuple(x * 0.35 for x in c2), math_("MULTIPLY", ramp(g, 0.47, 0.68), grain))
        col = mix(col, tuple(min(1, x * 1.5) for x in c), math_("MULTIPLY", ramp(g, 0.5, 0.3), grain * 0.5))
        h = math_("ADD", h, math_("MULTIPLY", g, grain * 1.2))
    if tile:
        im = node("TexImage", image=bpy.data.images.load(str(tile[0]), check_existing=True))
        uv = node("UVMap", uv_map="pat")
        mp = node("Mapping")
        L.new(uv.outputs[0], mp.inputs["Vector"])
        mp.inputs["Scale"].default_value = (1 / tile[1],) * 3
        L.new(mp.outputs[0], im.inputs[0])
        col = mix(im.outputs[0], col, 0.12)
        col = mix(col, tuple(x * 0.6 for x in c), math_("MULTIPLY", ramp(big, 0.52, 0.75), 0.35))
    if img:
        im = node("TexImage", image=bpy.data.images.load(str(img), check_existing=True), extension="EXTEND")
        L.new(node("UVMap", uv_map="src").outputs[0], im.inputs[0])
        front = ramp(node("Attribute", attribute_name="face").outputs["Fac"], 0.4, 0.6)
        col = mix(col, im.outputs[0], math_("MULTIPLY", front, im.outputs[1]))
    if weave:
        wv = []
        for ax in (0, 1):
            w = node("TexWave", wave_type="BANDS", bands_direction="XY"[ax])
            uv = node("UVMap", uv_map="pat")
            L.new(uv.outputs[0], w.inputs["Vector"])
            w.inputs["Scale"].default_value = weave
            wv.append(w.outputs[1])
        ww = math_("MULTIPLY", wv[0], wv[1])
        h = math_("ADD", h, math_("MULTIPLY", ww, 0.6))
        col = mix(col, (0, 0, 0), math_("MULTIPLY", math_("SUBTRACT", 1.0, ww), 0.14))
    # each part a little lighter or darker than the next
    hsv = node("HueSaturation")
    put(hsv.inputs["Color"], col)
    hsv.inputs["Saturation"].default_value = 0.8       # nothing left out in the weather stays bright
    put(hsv.inputs["Value"], math_("ADD", 1 - tint, math_("MULTIPLY", tn, 2 * tint)))
    col = hsv.outputs[0]
    r = math_("ADD", rough, math_("MULTIPLY", math_("SUBTRACT", small, 0.5), 0.35))
    me = metal
    bev = node("Bevel", samples=6)
    bev.inputs["Radius"].default_value = edge
    d = node("VectorMath", operation="DOT_PRODUCT")
    L.new(bev.outputs[0], d.inputs[0]), L.new(geo.outputs["Normal"], d.inputs[1])
    edgy = ramp(math_("SUBTRACT", 1.0, d.outputs["Value"]), 0.01, 0.16)
    if wear:
        chips = noise(pc, 22, 6, 0.7)
        wm = math_("ADD", math_("MULTIPLY", edgy, 0.9), math_("SUBTRACT", noise(pc, 3.1, 3), 0.5))
        wmask = math_("MULTIPLY", ramp(math_("ADD", wm, math_("MULTIPLY", math_("SUBTRACT", chips, 0.5), 1.3)), 0.62 - 0.45 * wear, 0.68 - 0.45 * wear), min(1, wear * 3), clamp=True)
        col = mix(col, mix(srgb(wearc), tuple(x * 0.55 for x in srgb(wearc)), ramp(small, 0.35, 0.65)), wmask)
        h = math_("SUBTRACT", h, math_("MULTIPLY", wmask, 0.5))
        r = math_("ADD", r, math_("MULTIPLY", wmask, 0.2))
        if wearm != metal:
            me = math_("ADD", metal, math_("MULTIPLY", wmask, wearm - metal))
    if rust:
        rn = math_("ADD", math_("MULTIPLY", noise(pc, 5, 7, 0.68), 0.75), math_("MULTIPLY", noise(wp, 9, 4, 0.6, (1, 1, 0.12)), 0.25))
        rn = math_("ADD", rn, math_("MULTIPLY", edgy, 0.12))
        rm = ramp(rn, 0.72 - 0.4 * rust, 0.80 - 0.4 * rust)
        col = mix(col, mix(srgb("62361f"), srgb("352217"), ramp(small, 0.35, 0.65)), rm)
        r = math_("ADD", r, math_("MULTIPLY", rm, 0.5))
        h = math_("ADD", h, math_("MULTIPLY", math_("MULTIPLY", rm, small), 0.9))
        me = math_("MULTIPLY", me, math_("SUBTRACT", 1.0, math_("MULTIPLY", rm, 0.9)))
    ao = node("AmbientOcclusion", samples=6)
    ao.inputs["Distance"].default_value = 0.22
    a = ao.outputs["AO"]
    if dirt:
        dm = math_("MULTIPLY", ramp(math_("ADD", math_("SUBTRACT", 1.0, a), math_("MULTIPLY", math_("SUBTRACT", noise(wp, 4, 5), 0.5), 0.9)), 0.25, 1.0), dirt)
        col = mix(col, srgb(dirtc), dm)
        r = math_("ADD", r, math_("MULTIPLY", dm, 0.3))
        # old grime all over, in clouds
        col = mix(col, srgb(dirtc), math_("MULTIPLY", ramp(noise(wp, 2.3, 7, 0.7), 0.48, 0.8), dirt * 0.45))
    sep = node("SeparateXYZ")
    L.new(wp, sep.inputs[0])
    if splash:
        sm = math_("SUBTRACT", math_("ADD", 0.34, math_("MULTIPLY", noise(wp, 7, 6, 0.7), 0.45)), math_("MULTIPLY", sep.outputs[2], 1.1))
        col = mix(col, srgb("5b4a33"), math_("MULTIPLY", ramp(sm, 0.15, 0.62), splash))
        r = math_("ADD", r, math_("MULTIPLY", ramp(sm, 0.15, 0.62), splash * 0.3))
    ns = node("SeparateXYZ")
    L.new(geo.outputs["Normal"], ns.inputs[0])
    if moss:
        up = ramp(ns.outputs[2], -0.3, 0.9)
        mm = math_("ADD", noise(wp, 8, 7, 0.72), math_("MULTIPLY", up, 0.12))
        mk = math_("MULTIPLY", ramp(mm, 0.74 - 0.3 * moss, 0.86 - 0.3 * moss), 0.85)
        col = mix(col, mix(srgb("56602f"), srgb("8f9478"), ramp(noise(wp, 30, 3), 0.45, 0.62)), mk)
        r = math_("ADD", r, math_("MULTIPLY", mk, 0.4))
        h = math_("ADD", h, math_("MULTIPLY", mk, 0.3))
    if dust:
        col = mix(col, srgb("9c9282"), math_("MULTIPLY", math_("MULTIPLY", ramp(ns.outputs[2], 0.5, 1), ramp(noise(wp, 6, 5), 0.25, 0.75)), dust))
        r = math_("ADD", r, math_("MULTIPLY", ramp(ns.outputs[2], 0.5, 1), dust * 0.4))
    shade = math_("ADD", 0.32, math_("MULTIPLY", a, 0.68))
    col = mix((0, 0, 0), col, shade)
    r = math_("MAXIMUM", math_("MINIMUM", r, 0.98), 0.05)
    # outputs, one per baking pass
    bmp = node("Bump")
    bmp.inputs["Strength"].default_value = min(1, bump * 2)
    bmp.inputs["Distance"].default_value = 0.004
    L.new(h, bmp.inputs["Height"]), L.new(bev.outputs[0], bmp.inputs["Normal"])
    dif = node("BsdfDiffuse")
    L.new(bmp.outputs[0], dif.inputs["Normal"])
    e1, e2 = node("Emission"), node("Emission")
    dm_ = math_("SUBTRACT", 1.0, math_("MULTIPLY", me, 0.28))     # metal is darker in this kind of shader, its shine does the rest
    put(e1.inputs[0], mix((0, 0, 0), col, dm_))
    cb = node("CombineColor")
    put(cb.inputs[0], me), put(cb.inputs[1], r), put(cb.inputs[2], a)
    put(e2.inputs[0], cb.outputs[0])
    out = node("OutputMaterial")
    m["passes"] = [e1.name, dif.name, e2.name, out.name]
    N.new("ShaderNodeTexImage").name = "TARGET"
    return key


# --- parts -----------------------------------------------------------------------------------
class Prop:
    def __init__(self, name, title, tex=1024, mass=40, pen="wood", kind="", ground=True):
        self.name, self.title, self.tex, self.mass, self.pen, self.kind, self.ground = name, title, tex, mass, pen, kind, ground
        self.parts, self.solids, self.loot, self.shapes, self.walk = [], [], [], 0, []
        self.stack = [Matrix()]
        self.group = ""       # parts added now belong to this moving piece
        self.doors = {}

    # placing: with p.at(loc, rot): ... moves everything inside
    def at(self, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
        prop = self

        class _C:
            def __enter__(s):
                prop.stack.append(prop.stack[-1] @ xf(loc, rot) @ Matrix.Scale(scale, 4))

            def __exit__(s, *a):
                prop.stack.pop()
        return _C()

    def add(self, bm, m, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True, uv=None, vs=1.0, share=None, front=None, keep=False, tint=None):
        """Finish a part: uv None = flat projection from six sides, else a dict of face loops. share: parts with the same key share paint."""
        me = bpy.data.meshes.new("part")
        bm.normal_update()
        bm.to_mesh(me)
        bm.free()
        n = len(me.vertices)
        co = np.empty(n * 3, np.float32)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        ln = len(me.loops)
        vi = np.empty(ln, np.int32)
        me.loops.foreach_get("vertex_index", vi)
        size = co.max(0) - co.min(0)
        if share is None:
            self.shapes += 1
            share = self.shapes
        slot = zlib.crc32(str(share).encode()) % 100000 if not isinstance(share, int) else share
        off = np.array([slot % 97 * 120.0, slot // 97 * 120.0])
        fuv = np.zeros((ln, 2), np.float32)
        src = np.zeros((ln, 2), np.float32)
        fattr = np.zeros(len(me.polygons), np.float32)
        lo = co.min(0)
        long = int(np.argmax(size))
        for poly in me.polygons:
            nn = poly.normal
            ax = max(range(3), key=lambda i: abs(nn[i]) + (0.001 if i == 2 else 0))
            idx = list(poly.loop_indices)
            p = co[vi[idx]]
            if uv is None:
                sgn = 1 if nn[ax] > 0 else -1
                a, b = [(1, 2), (0, 2), (0, 1)][ax]
                q = np.stack([p[:, a], p[:, b]], 1).copy()
                if long == a:
                    q[:, 0] *= vs
                if long == b:
                    q[:, 1] *= vs
                flip = sgn if ax in (0, 2) else -sgn
                q[:, 0] *= flip
                fuv[idx] = q + off + [(ax * 2 + (sgn > 0)) * 6.5, 0]
            s = np.maximum(size, 1e-6)
            src[idx] = np.stack([(p[:, 0] - lo[0]) / s[0], (p[:, 2] - lo[2]) / s[2]], 1)
            fattr[poly.index] = 1.0 if (front is not None and nn[1] < -0.5) else 0.0
            poly.use_smooth = smooth
        if uv is not None:
            fuv = np.asarray(uv, np.float32)[:, :2] + off
        for nm, data in (("atlas", fuv), ("pat", fuv), ("src", src)):
            lay = me.uv_layers.new(name=nm)
            lay.data.foreach_set("uv", data.astype(np.float32).ravel())
        w = self.stack[-1] @ xf(loc, rot)
        jit = np.array([random.random() * 20 for _ in range(3)])
        # wood grain and streaks run along x in "pc", so put the longest side there
        order = [long] + [i for i in range(3) if i != long]
        a = me.attributes.new("pc", "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", (co[:, order] + jit).astype(np.float32).ravel())
        world = np.array([(w @ Vector(c))[:] for c in co], np.float32)
        a = me.attributes.new("wp", "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", world.ravel())
        t = random.random() if tint is None else tint
        a = me.attributes.new("tint", "FLOAT", "POINT")
        a.data.foreach_set("value", np.full(n, t, np.float32))
        a = me.attributes.new("face", "FLOAT", "FACE")
        a.data.foreach_set("value", fattr)
        a = me.attributes.new("psize", "FLOAT", "FACE")
        ps = float(np.sort(size)[1] * 0.75 + np.sort(size)[2] * 0.25) if not keep else 99.0
        a.data.foreach_set("value", np.full(len(me.polygons), ps, np.float32))
        me.materials.append(MATS[m])
        ob = bpy.data.objects.new("part", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.matrix_world = w
        vg = ob.vertex_groups.new(name=self.group or "static")
        vg.add(range(n), 1.0, "REPLACE")
        self.parts.append(ob)
        return ob

    def box(self, size, loc, m, rot=(0, 0, 0), bevel=0.0, seg=1, **kw):
        """A box with its middle at loc."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        if bevel:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(size) * 0.45), segments=seg, profile=0.5, affect="EDGES")
        return self.add(bm, m, loc, rot, smooth=bevel > 0, **kw)

    def cushion(self, size, loc, m, rot=(0, 0, 0), puff=0.25, cuts=6, round_=0.35, lump=0.012, **kw):
        """A soft block: rounded, fuller in the middle, slightly uneven."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
        s = Vector(size)
        r = min(s) * round_
        ph = [random.random() * 6 for _ in range(3)]
        for v in bm.verts:
            p = Vector((v.co.x * s.x, v.co.y * s.y, v.co.z * s.z))
            core = Vector([max(-s[i] / 2 + r, min(s[i] / 2 - r, p[i])) for i in range(3)])
            d = p - core
            if d.length > 1e-6:
                # square-edged near the middle, round at the rim
                p = core + d.normalized() * min(r, max(abs(x) for x in d))
            f = 1.0
            ux, uy, uz = (abs(v.co.x) * 2, abs(v.co.y) * 2, abs(v.co.z) * 2)
            th = min(range(3), key=lambda i: s[i])
            o = [(1 - u ** 2.4) for u in (ux, uy, uz)]
            o[th] = 1
            p[th] *= 1 - puff * 0.5 + puff * o[0] * o[1] * o[2]
            p += p.normalized() * lump * (math.sin(p.x * 17 + ph[0]) + math.sin(p.y * 19 + ph[1]) + math.sin(p.z * 23 + ph[2])) / 3
            v.co = p
        return self.add(bm, m, loc, rot, **kw)

    def lathe(self, prof, loc, m, rot=(0, 0, 0), n=16, arc=1.0, vs=1.0, sm=True, squash=(1, 1), **kw):
        """Spin (radius, height) points round z. Repeat a point for a crisp edge."""
        bm = bmesh.new()
        rings = []
        for r, z in prof:
            if r < 1e-5:
                rings.append([bm.verts.new((0, 0, z))])
            else:
                rings.append([bm.verts.new((r * math.cos(2 * math.pi * arc * i / n) * squash[0], r * math.sin(2 * math.pi * arc * i / n) * squash[1], z))
                              for i in range(n if arc >= 1 else n + 1)])
        run = [0]
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            run.append(run[-1] + math.hypot(r1 - r0, z1 - z0))
        rm = max(r for r, _ in prof)
        uvs, faces = {}, []
        col = 0.0
        for j in range(len(rings) - 1):
            A, B = rings[j], rings[j + 1]
            if prof[j] == prof[j + 1]:
                continue
            (r0, z0), (r1, z1) = prof[j], prof[j + 1]
            flat = abs(z1 - z0) < 0.35 * abs(r1 - r0)
            col += 0.02 if j and flat != wasflat else 0
            wasflat = flat
            for i in range(n):
                k = (i + 1) % n if arc >= 1 else i + 1
                q = [(A[i % len(A)], r0, i, 0), (A[k % len(A)], r0, i + 1, 0), (B[k % len(B)], r1, i + 1, 1), (B[i % len(B)], r1, i, 1)]
                seen, qq = set(), []
                for t in q:
                    if t[0] not in seen:
                        seen.add(t[0]), qq.append(t)
                if len(qq) < 3:
                    continue
                try:
                    f = bm.faces.new([t[0] for t in qq])
                except ValueError:
                    continue
                if flat:       # discs are laid out as discs
                    uvs[f] = {t[0]: (t[1] * math.cos(2 * math.pi * arc * t[2] / n) + 5 + (3 * rm + 0.1) * (1 + j), t[1] * math.sin(2 * math.pi * arc * t[2] / n)) for t in qq}
                else:
                    uvs[f] = {t[0]: (rm * 2 * math.pi * arc * t[2] / n, (run[j + t[3]] + col) * vs) for t in qq}
        bm.faces.index_update()
        bm.verts.index_update()
        if arc >= 1 and (prof[0] == prof[-1] or prof[0][0] < 1e-5 > prof[-1][0]) and bm.calc_volume(signed=True) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
            bm.faces.ensure_lookup_table()
        loops = [uvs[f][l.vert] for f in bm.faces for l in f.loops]
        ob = self.add(bm, m, loc, rot, uv=loops, smooth=sm, **kw)
        return ob

    def cyl(self, r, h, loc, m, rot=(0, 0, 0), n=12, r2=None, bevel=0.0, **kw):
        """An upright closed cylinder standing on loc."""
        r2 = r if r2 is None else r2
        b = bevel
        prof = [(0, 0), (r - b, 0), (r - b, 0), (r, b), (r2, h - b), (r2 - b, h), (r2 - b, h), (0, h)] if b else [(0, 0), (r, 0), (r, 0), (r2, h), (r2, h), (0, h)]
        return self.lathe(prof, loc, m, rot, n, **kw)

    def tube(self, pts, r, m, n=8, closed=False, vs=1.0, smooth=0, cap=True, **kw):
        """A pipe through the points. smooth: how many extra points to round the corners with."""
        P = [Vector(p) for p in pts]
        if smooth:
            P = spline(P, smooth, closed)
        k = len(P)
        bm = bmesh.new()
        rings, run, up = [], [0.0], None
        for i, p in enumerate(P):
            a = P[i - 1] if i or closed else p
            b = P[(i + 1) % k] if i < k - 1 or closed else p
            t = (b - a).normalized()
            if up is None:
                up = t.orthogonal().normalized()
            else:
                up = (up - t * up.dot(t))
                up = up.normalized() if up.length > 1e-6 else t.orthogonal().normalized()
            s = t.cross(up)
            miter = 1.0
            if 0 < i < k - 1:
                c = (p - P[i - 1]).normalized().dot((P[i + 1] - p).normalized())
                miter = min(1.4, 1 / max(0.5, math.sqrt((1 + c) / 2)))
            rr = r[i] if isinstance(r, (list, tuple)) else r
            rings.append([bm.verts.new(p + (up * math.cos(2 * math.pi * j / n) + s * math.sin(2 * math.pi * j / n)) * rr * miter) for j in range(n)])
            if i:
                run.append(run[-1] + (p - P[i - 1]).length)
        r0 = max(r) if isinstance(r, (list, tuple)) else r
        uvs = {}
        last = k if closed else k - 1
        for i in range(last):
            A, B = rings[i], rings[(i + 1) % k]
            v1 = run[i + 1] if i + 1 < k else run[i] + (P[0] - P[i]).length
            for j in range(n):
                f = bm.faces.new([A[j], A[(j + 1) % n], B[(j + 1) % n], B[j]])
                w = 2 * math.pi * r0 / n
                uvs[f] = {A[j]: (j * w, run[i] * vs), A[(j + 1) % n]: ((j + 1) * w, run[i] * vs), B[(j + 1) % n]: ((j + 1) * w, v1 * vs), B[j]: (j * w, v1 * vs)}
        if cap and not closed:
            for ring, o in ((rings[0][::-1], 3.0), (rings[-1], 3.5)):
                f = bm.faces.new(ring)
                uvs[f] = {v: (o + r0 * math.cos(2 * math.pi * j / n), r0 * math.sin(2 * math.pi * j / n)) for j, v in enumerate(ring)}
        bm.faces.index_update()
        bm.faces.ensure_lookup_table()
        loops = [uvs[f][l.vert] for f in bm.faces for l in f.loops]
        return self.add(bm, m, uv=loops, **kw)

    def slab(self, outline, thick, loc, m, rot=(0, 0, 0), bevel=0.0, **kw):
        """A flat shape: outline of (x, z) points, thick along y."""
        bm = bmesh.new()
        a = [bm.verts.new((x, -thick / 2, z)) for x, z in outline]
        b = [bm.verts.new((x, thick / 2, z)) for x, z in outline]
        bm.faces.new(a)
        bm.faces.new(b[::-1])
        for i in range(len(a)):
            k = (i + 1) % len(a)
            bm.faces.new([a[k], a[i], b[i], b[k]])
        if bm.calc_volume(signed=True) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        if bevel:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, profile=0.5, affect="EDGES")
        return self.add(bm, m, loc, rot, smooth=kw.pop("smooth", bevel > 0), **kw)

    def grid(self, fn, nu, nv, m, thick=0.0, su=1.0, sv=1.0, **kw):
        """A sheet: fn(u, v) gives a point for u, v in 0..1. thick makes it solid."""
        bm = bmesh.new()
        V = [[bm.verts.new(fn(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
        uvs = {}
        for j in range(nv):
            for i in range(nu):
                f = bm.faces.new([V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]])
                uvs[f] = {V[j + b][i + a]: ((i + a) / nu * su, (j + b) / nv * sv) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))}
        if thick:
            bm.normal_update()
            W = [[bm.verts.new(v.co - v.normal * thick) for v in row] for row in V]
            for j in range(nv):
                for i in range(nu):
                    f = bm.faces.new([W[j][i], W[j + 1][i], W[j + 1][i + 1], W[j][i + 1]])
                    uvs[f] = {W[j + b][i + a]: (-(i + a) / nu * su - 0.05, (j + b) / nv * sv) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))}
            rim = [(V[0], W[0], 1)] + [(V[nv], W[nv], -1)] + [([r[0] for r in V], [r[0] for r in W], -1)] + [([r[nu] for r in V], [r[nu] for r in W], 1)]
            for q, (A, B, s) in enumerate(rim):
                for i in range(len(A) - 1):
                    quad = [A[i], B[i], B[i + 1], A[i + 1]]
                    f = bm.faces.new(quad if s > 0 else quad[::-1])
                    L = su if q < 2 else sv
                    uvs[f] = {A[i]: (i / (len(A) - 1) * L, sv + .05 + q * (thick + .02)), B[i]: (i / (len(A) - 1) * L, sv + .05 + thick + q * (thick + .02)),
                              B[i + 1]: ((i + 1) / (len(A) - 1) * L, sv + .05 + thick + q * (thick + .02)), A[i + 1]: ((i + 1) / (len(A) - 1) * L, sv + .05 + q * (thick + .02))}
        bm.faces.index_update()
        bm.faces.ensure_lookup_table()
        loops = [uvs[f][l.vert] for f in bm.faces for l in f.loops]
        return self.add(bm, m, uv=loops, **kw)

    def solid(self, size, loc, rot=(0, 0, 0), pen=None, keep=False):
        """Something to bump into: a box in world space. Nothing is solid unless it is listed here."""
        w = self.stack[-1] @ xf(loc, rot)
        c = [w @ Vector((x * size[0] / 2, y * size[1] / 2, z * size[2] / 2)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        self.solids.append((np.array([v[:] for v in c]), pen or self.pen, self.group))

    def spot(self, loc, r=0.25, h=0.4, kind="shelves"):
        """Somewhere loot can lie."""
        self.loot.append((tuple((self.stack[-1] @ Vector(loc))[:]), r, h, kind))

    def floor(self, x0, y0, x1, y1, z, kind="wood"):
        self.walk.append((x0, y0, x1, y1, z, kind))


import zlib  # noqa: E402


def xf(loc, rot):
    return Matrix.Translation(Vector(loc)) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()


def spline(P, k, closed=False):
    out, n = [], len(P)
    rng = range(n if closed else n - 1)
    for i in rng:
        p0 = P[(i - 1) % n] if closed or i else P[i] * 2 - P[i + 1]
        p1, p2 = P[i], P[(i + 1) % n]
        p3 = P[(i + 2) % n] if closed or i + 2 < n else p2 * 2 - p1
        for s in range(k + 1):
            t = s / (k + 1)
            out.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    if not closed:
        out.append(P[-1])
    return out


def arc(cx, cz, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


# --- joining, baking, light versions ------------------------------------------------------------
def active(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def join(prop):
    bpy.ops.object.select_all(action="DESELECT")
    for o in prop.parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = prop.parts[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = prop.name
    # hard corners stay hard, curves stay smooth
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38))
    me = ob.data
    me.uv_layers.active = me.uv_layers["atlas"]
    me.uv_layers["atlas"].active_render = True
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", scale=True, merge_overlap=True, margin_method="FRACTION", margin=2.5 / prop.tex, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def bake(prop, ob, samples=12):
    s = bpy.context.scene
    s.cycles.samples = samples
    s.render.bake.margin = 6
    s.render.bake.use_clear = True
    floor = None
    if prop.ground:
        me = bpy.data.meshes.new("ground")
        me.from_pydata([(-20, -20, -0.004), (20, -20, -0.004), (20, 20, -0.004), (-20, 20, -0.004)], [], [(0, 1, 2, 3)])
        floor = bpy.data.objects.new("ground", me)
        s.collection.objects.link(floor)
    active(ob)
    res = {}
    for k, kind in enumerate(("EMIT", "NORMAL", "EMIT")):
        im = bpy.data.images.new(f"bake{k}", prop.tex, prop.tex, float_buffer=True, is_data=k != 0)
        for m in ob.data.materials:
            nt = m.node_tree
            names = m["passes"]
            nt.links.new(nt.nodes[names[k]].outputs[0], nt.nodes[names[3]].inputs[0])
            t = nt.nodes["TARGET"]
            t.image = im
            nt.nodes.active = t
        bpy.ops.object.bake(type=kind, normal_space="TANGENT") if kind == "NORMAL" else bpy.ops.object.bake(type=kind)
        a = np.empty(prop.tex * prop.tex * 4, np.float32)
        im.pixels.foreach_get(a)
        res[k] = a.reshape(prop.tex, prop.tex, 4)[::-1, :, :3].copy()
    if floor:
        bpy.data.objects.remove(floor)
    c = np.clip(res[0], 0, 1)
    co = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)
    return co, np.clip(res[1], 0, 1), np.clip(res[2], 0, 1)


def tris(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def light(ob, drop, target):
    """A lighter copy: parts smaller than drop go, the rest is thinned to about target triangles."""
    new = ob.copy()
    new.data = ob.data.copy()
    bpy.context.scene.collection.objects.link(new)
    bm = bmesh.new()
    bm.from_mesh(new.data)
    ps = bm.faces.layers.float["psize"]
    gone = [f for f in bm.faces if f[ps] < drop]
    if len(gone) < len(bm.faces):
        bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(new.data)
    bm.free()
    active(new)
    for lim in (4, 12, 25):
        t = tris(new.data)
        if t <= target:
            break
        if lim == 4 or t > target * 2:
            pass
        md = new.modifiers.new("d", "DECIMATE")
        md.ratio = max(0.02, target / t)
        md.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier="d")
    return new


def arrays(ob):
    """points, faces, corner normals, corner uvs, corner group names"""
    me = ob.data
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    nl = len(me.loops)
    no = np.empty(nl * 3, np.float32)
    me.corner_normals.foreach_get("vector", no)
    uv = np.empty(nl * 2, np.float32)
    me.uv_layers["atlas"].data.foreach_get("uv", uv)
    vi = np.empty(nl, np.int32)
    me.loops.foreach_get("vertex_index", vi)
    faces = []
    for p in me.polygons:
        idx = list(p.loop_indices)
        if len(idx) <= 4:
            faces.append(idx)
        else:
            faces += [[idx[0], idx[i], idx[i + 1]] for i in range(1, len(idx) - 1)]
    names = [g.name for g in ob.vertex_groups]
    vg = [names[v.groups[0].group] if v.groups else "static" for v in me.vertices]
    return co.reshape(-1, 3), faces, no.reshape(-1, 3), uv.reshape(-1, 2), vi, vg
