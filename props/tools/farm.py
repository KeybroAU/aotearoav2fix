"""Farm, roadside and back yard pieces."""
import math
import random

import art
from kit import Prop, arc, mat
from mats import *  # noqa: F403

PROPS = {}


def prop(fn):
    PROPS[fn.__name__] = fn
    return fn


def wire(p, x0, x1, z, m, sag=0.01, y=0.0, n=6):
    p.tube([(x0 + (x1 - x0) * i / n, y, z - sag * math.sin(math.pi * i / n) + random.uniform(-.004, .004)) for i in range(n + 1)], 0.0042, m, n=4, vs=0.12)


def post(p, x, h, r, m, y=0.0, n=10, **kw):
    """A round post with a sawn, slightly wonky top, set half a metre into the ground."""
    k = random.uniform(-.012, .012)
    p.tube([(x, y, -0.5), (x + k * .4, y, h * .4), (x + k, y, h - .012), (x + k, y, h)], [r * 1.03, r, r * .97, r * .88], m, n=n, **kw)


@prop
def fence_wire():
    p = Prop("", "Number 8 wire fence, 5 m", 1024, 60, "wood", "fence")
    w, t, b, s = steel(rust=0.55), treated(), treated("87816a", "68624e"), steel(rust=0.5, scale=30)
    for x in (-2.5, 0):
        post(p, x, 1.18, 0.072, t, keep=True)
        p.solid((0.16, 0.16, 1.18), (x, 0, 0.59))
    zs = [0.14, 0.28, 0.42, 0.56, 0.72, 0.89, 1.08]
    for z in zs:
        wire(p, -2.5, 2.5, z, w, y=-0.078)
        for x in (-2.5, 0):
            p.tube([(x - .012, -.066, z + .012), (x - .012, -.084, z + .012), (x - .012, -.084, z - .012), (x - .012, -.066, z - .012)], 0.0026, s, n=4, share="staple")
    for x in (-1.9, -1.25, -.62, .62, 1.25, 1.9):
        p.box((0.045, 0.032, 1.06), (x + random.uniform(-.03, .03), -0.078 - .016, 0.62), b, rot=(0, random.uniform(-2, 2), random.uniform(-4, 4)), bevel=.003)
    # barbed top wire
    for i in range(28):
        x = -2.42 + i * .178
        p.tube([(x - .012, -.078 + .014, 1.08 + .012), (x, -.078, 1.08), (x + .012, -.078 - .014, 1.08 + .010)], 0.002, w, n=3, share="barb")
    p.solid((5.0, 0.05, 1.08), (0, -0.06, 0.54), pen="wood")
    return p


@prop
def fence_strainer():
    p = Prop("", "Strainer post with stay", 1024, 120, "wood", "fence")
    t = treated("7f7a62", "625d4b")
    post(p, 0, 1.35, 0.115, t, n=14, keep=True)
    p.tube([(0.07, 0, 0.92), (1.0, 0, .44), (1.9, 0, -.06)], [.06, .062, .06], t, n=10, keep=True)
    p.box((.4, .22, .07), (1.86, 0, .0), t, rot=(0, 27, 0), bevel=.006)
    w = steel(rust=.5)
    for z in (.14, .28, .42, .56, .72, .89, 1.08):
        r = .121
        p.tube([(r * math.cos(a) , r * math.sin(a), z + .006 * math.sin(a * 2)) for a in [i * math.pi / 6 for i in range(12)]], .0032, w, n=4, closed=True, share="tie")
        p.tube([(-.05, -.112, z), (.02, -.13, z + .004), (.10, -.118, z - .003), (.16, -.10, z)], .004, w, n=4, share="tail")
    p.solid((.24, .24, 1.35), (0, 0, .675))
    p.solid((2.05, .13, .13), (.98, 0, .45), rot=(0, 27, 0))
    return p


@prop
def farm_gate():
    """Hinged at the left post. Opens as door Doors1."""
    p = Prop("", "Steel farm gate, 3.6 m", 1024, 120, "iron", "fence")
    g, t, w = steel(rust=.42), treated("7f7a62", "625d4b"), steel(rust=.5, scale=30)
    for x in (-1.95, 1.95):
        post(p, x, 1.4, .11, t, n=12, keep=True)
        p.solid((.23, .23, 1.4), (x, 0, .7), pen="wood")
    p.group = "doors1"
    a, b, lo, hi = -1.78, 1.76, .2, 1.18
    p.tube([(a, 0, lo), (b, 0, lo), (b, 0, hi), (a, 0, hi), (a, 0, lo)], .021, g, n=8, keep=True)
    for z, r in ((.38, .013), (.55, .013), (.74, .013), (.95, .013)):
        p.tube([(a, 0, z), (b, 0, z)], r, g, n=6, vs=.4)
    p.tube([(a, 0, hi), (-.1, 0, lo)], .013, g, n=6)
    p.tube([(-.1, 0, lo), (-.1, 0, hi)], .015, g, n=6)
    for i in range(1, 24):                     # mesh on the lower half
        x = a + (b - a) * i / 24
        p.tube([(x, -.014, lo), (x, -.014, .74)], .0028, w, n=4, share="mesh", vs=.5)
    for z in (.38 + .09, .29, .64):
        p.tube([(a, -.016, z), (b, -.016, z)], .0028, w, n=4, vs=.12)
    for z in (.3, 1.08):                       # gudgeons
        p.tube([(a - .1, 0, z - .03), (a - .1, 0, z + .05)], .014, w, n=6, share="pin")
        p.tube([(a - .1, 0, z), (a, 0, z)], .012, w, n=6, share="eye")
    p.tube([(b, -.02, .98), (b + .06, -.05, .93), (b + .10, -.10, .84), (b + .05, -.11, .80), (b - .02, -.05, .88)], .007, chrome(rust=.5), n=5, smooth=3)
    p.solid((b - a + .1, .05, hi - lo + .04), ((a + b) / 2, 0, (lo + hi) / 2), pen="iron")
    p.group = ""
    for z in (.3, 1.08):
        p.tube([(-1.95, 0, z - .035), (-1.86, 0, z - .035), (-1.86, 0, z + .03)], .013, w, n=6)
    p.doors["doors1"] = ((-1.87, 0, .2), (-1.87, 0, 1.2), (1.6, 0, 1.0))
    return p


@prop
def letterbox_can():
    p = Prop("", "Milk can letterbox", 1024, 25, "iron")
    c, t = steel(rust=.45, scale=5), timber()
    post(p, 0, .92, .065, treated(), keep=True)
    p.box((.30, .20, .035), (0, 0, .935), t, bevel=.004)
    with p.at((0, .04, 1.135), (90, 0, 0)):
        p.lathe([(0, -.30), (.168, -.30), (.168, -.30), (.176, -.285), (.176, -.27), (.170, -.26), (.172, .10), (.178, .11), (.178, .125), (.172, .135), (.150, .20), (.118, .245), (.114, .25),
                 (.114, .30), (.128, .31), (.128, .325), (.118, .33), (.106, .33), (.106, .33), (.104, .10), (.104, .10), (0, .10)], (0, 0, 0), c, n=24, keep=True)
    # lid hangs open from a hinge
    with p.at((0, -.325, 1.005), (62, 0, 0)):
        p.lathe([(0, 0), (.10, 0), (.10, 0), (.125, .012), (.125, .03), (.118, .034), (.118, .034), (.05, .05), (0, .05)], (0, -.1, 0), c, n=20)
        p.tube([(-.035, -.1, .05), (-.035, -.1, .085), (.035, -.1, .085), (.035, -.1, .05)], .008, c, n=6)
    for s in (-1, 1):
        p.tube([(s * .17, .02, 1.16), (s * .225, .02, 1.17), (s * .225, .02, 1.27), (s * .15, .02, 1.25)], .009, c, n=6, smooth=2)
    for x in (-.12, .12):
        p.box((.03, .5, .05), (x, .02, .972), t, bevel=.004)
    p.box((.16, .006, .07), (.0, -.105, .82), picture(art.plate("rd", [("1427", 120)], "#1d1d1b", "#e9e4d2", 384, 176, False)), front=True)
    p.solid((.14, .14, .95), (0, 0, .47), pen="wood")
    p.solid((.36, .66, .36), (0, 0, 1.13))
    return p


@prop
def trampoline():
    p = Prop("", "Trampoline", 1024, 80, "iron")
    f = steel(rust=.45)
    R, H = 1.8, .88
    n = 32
    p.tube([(R * math.cos(2 * math.pi * i / n), R * math.sin(2 * math.pi * i / n), H) for i in range(n)], .021, f, n=8, closed=True, vs=.5, keep=True)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        d = .62
        pt = lambda s, z: (R * .985 * u[0] + v[0] * s - (1 - math.cos(s / R)) * R * u[0], R * .985 * u[1] + v[1] * s - (1 - math.cos(s / R)) * R * u[1], z)
        p.tube([pt(-d, H), pt(-d, .05), pt(-d + .05, .021), pt(d - .05, .021), pt(d, .05), pt(d, H)], .019, f, n=8, share="leg", keep=True)
        p.solid((.05, 1.3, .9), (R * .97 * u[0], R * .97 * u[1], .45), rot=(0, 0, 45 + 90 * k))
    dip = lambda r: H - .05 * (1 - (r / 1.5) ** 2) + .004
    bed = mat("bed", "1d1d20", "2b2b2c", rough=.7, weave=90, dirt=.35, dirtc="5b5446", dust=.3, bump=.3)
    p.lathe([(0, dip(0) - .006), (.6, dip(.6) - .006), (1.1, dip(1.1) - .006), (1.52, H - .006), (1.52, H - .006), (1.52, H + .002), (1.52, H + .002), (1.1, dip(1.1)), (.6, dip(.6)), (0, dip(0))], (0, 0, 0), bed, n=32, keep=True)
    for i in range(64):
        a = 2 * math.pi * i / 64
        p.tube([(1.5 * math.cos(a), 1.5 * math.sin(a), H), (1.79 * math.cos(a), 1.79 * math.sin(a), H + .006)], .008, f, n=4, share="spring")
    pad = mat("pad", "2a5d8f", "3f76a3", rough=.45, wear=.35, wearc="a8b0b0", dirt=.5, splash=.0, dust=.4, moss=.3, bump=.2)
    # the cover pad has come loose along one side
    A0, A1 = math.radians(-70), math.radians(215)

    def cover(u, v):
        a = A0 + (A1 - A0) * u
        r = 1.50 + .36 * v
        sag = .03 * math.sin(u * 61) * v + .012 * math.sin(u * 23)
        end = max(0, 1 - min(u, 1 - u) * 18) * v
        return (r * math.cos(a), r * math.sin(a), H + .035 + .012 * math.sin(v * math.pi) + sag - (.05 * v * v) - .22 * end)
    p.grid(cover, 52, 3, pad, thick=.012, su=8.4 * .5, sv=.36)
    p.solid((3.5, 1.5, .1), (0, 0, H - .03), pen="plastic"), p.solid((1.5, 3.5, .1), (0, 0, H - .03), pen="plastic")
    p.solid((2.6, 2.6, .1), (0, 0, H - .03), pen="plastic")
    p.floor(-1.25, -1.25, 1.25, 1.25, H + .02, "textile_carpet_int")
    return p


@prop
def sign_aa():
    p = Prop("", "Yellow finger signpost", 1024, 50, "iron")
    wht = painted("d9d5c6", rust=.25, splash=.5, moss=.25)
    p.tube([(0, 0, -.4), (0, 0, 2.95)], .045, wht, n=12, vs=.5, keep=True)
    p.lathe([(0, 0), (.055, 0), (.055, 0), (.055, .03), (.03, .06), (0, .07)], (0, 0, 2.95), wht, n=12)
    k = [("Whangamomona", 42, 2.72, 12, 1), ("Jackson Bay", 118, 2.48, 104, 1), ("Ruatoria", 65, 2.24, -28, -1), ("Dannevirke", 97, 2.00, -98, 1)]
    for t, km, z, yaw, s in k:
        with p.at((0, 0, z), (0, 0, yaw)):
            L, h = 1.05, .18
            out = [(.05, -h / 2), (L - .08, -h / 2), (L, 0), (L - .08, h / 2), (.05, h / 2)]
            p.slab(out, .012, (0, -.03, 0), picture(art.finger(t, km), "b9b8b0", rust=.12, moss=.25, rough=.4), front=True, tint=.5)
            p.slab([(-x, z_) for x, z_ in out][::-1], .004, (0, -.021, 0), picture(art.finger(t, km), "b9b8b0", rust=.12, moss=.25, rough=.4), rot=(0, 0, 180), front=True, tint=.5)
            p.box((.10, .11, .05), (0, 0, 0), steel(), bevel=.005, share="clamp")
    p.solid((.1, .1, 3), (0, 0, 1.5))
    return p


@prop
def cattle_stop():
    """Lies over a shallow pit drawn in black, so it can sit on flat ground or road. Walk and drive over it."""
    p = Prop("", "Cattle stop", 1024, 800, "iron", "road")
    r, c, w = steel(rust=.8, metal=.7), concrete(), painted("dcd8cc", splash=.6, moss=.4)
    L, D = 3.9, 2.2
    p.box((L, D, .01), (0, 0, .008), mat("pit", "0d0c0a", "15130f", rough=1, dirt=0, bump=.3), vs=.3)
    for y in (-D / 2, D / 2):
        p.box((L + .3, .2, .16), (0, y, .0), c, bevel=.015, vs=.5, share="kerb", keep=True)
    for i in range(11):
        y = -D / 2 + .2 + i * (D - .4) / 10
        p.tube([(-L / 2, y, .045), (L / 2, y, .045)], .036, r, n=8, vs=.3, share=f"rail{i % 4}", keep=True)
    for x in (-1.3, 0, 1.3):
        p.box((.09, D - .2, .03), (x, 0, .012), r, share="bearer")
    for s in (-1, 1):                          # white wings
        with p.at((s * (L / 2 + .12), 0, 0)):
            for y in (-D / 2, D / 2):
                p.box((.11, .11, 1.75), (0, y, .375), w, bevel=.006, keep=True, share="wpost")
            for z in (.35, .7, 1.05):
                p.box((.032, D + .1, .12), (-s * .07, 0, z), w, bevel=.004, vs=.6, rot=(random.uniform(-1.5, 1.5), 0, 0), share=f"wrail{z}")
            a = math.degrees(math.atan2(.72, D))
            p.box((.03, math.hypot(D, .72), .10), (s * .07, 0, .7), w, rot=(a, 0, 0), bevel=.004, vs=.6, share="brace")
            p.solid((.2, D + .1, 1.2), (0, 0, .6), pen="wood")
    p.solid((L, D + .2, .1), (0, 0, .03))
    p.floor(-L / 2, -D / 2 - .1, L / 2, D / 2 + .1, .082, "metal_thin_ext")
    return p


@prop
def sheep_yard():
    p = Prop("", "Sheep yard rails, 3 m", 1024, 90, "wood", "fence")
    t, q = timber("89806f", "625a4c"), treated("7f7a62", "625d4b")
    for x in (-1.5, 0):
        post(p, x, 1.15, .07, q, keep=True)
        p.solid((.15, .15, 1.1), (x, 0, .55))
    for i, z in enumerate((.16, .36, .57, .79, 1.0)):
        p.box((3.02, .034, .135), (0, .085, z), t, rot=(random.uniform(-2, 2), random.uniform(-.7, .7), 0), bevel=.004, vs=.7, keep=True)
        for x in (-1.44, 0, 1.44):
            for dz in (-.03, .03):
                p.cyl(.007, .004, (x + random.uniform(-.02, .02), .103, z + dz), steel(rust=.9), rot=(-90, 0, 0), n=6, share="nail")
    p.solid((3.02, .05, 1.07), (0, .085, .55))
    return p


@prop
def sheep_ramp():
    p = Prop("", "Sheep loading ramp", 1024, 300, "wood")
    t, q = timber("89806f", "625a4c"), treated("7f7a62", "625d4b")
    L, H, W = 3.2, 1.05, .95
    a = math.degrees(math.atan2(H, L))
    for s in (-1, 1):
        for x, h in ((-1.5, 1.0), (0, 1.5), (1.5, 2.0)):
            post(p, x, h, .065, q, y=s * W / 2, keep=True)
        for k in range(4):
            p.box((L + .1, .034, .13), (0, s * (W / 2 - .08), .62 + k * .24), t, rot=(0, -a, 0), bevel=.004, vs=.6, keep=True)
        p.box((L, .05, .14), (0, s * .36, H / 2 - .09), t, rot=(0, -a, 0), bevel=.004, vs=.5)
        p.solid((L + .1, .08, 1.0), (0, s * (W / 2 - .05), H / 2 + .42), rot=(0, -a, 0))
    n = 17
    for i in range(n):
        x = -L / 2 + L * (i + .5) / n
        p.box((L / n - .012, W - .14, .032), (x, 0, H * (i + .5) / n), t, rot=(0, -a, 0), bevel=.003, share=f"deck{i % 5}", keep=i % 2 == 0)
        if i % 2:
            p.box((.04, W - .2, .028), (x, 0, H * (i + .5) / n + .03), t, rot=(0, -a, 0), bevel=.003, share="cleat")
    p.solid((L + .05, W - .1, .07), (0, 0, H / 2 - .02), rot=(0, -a, 0))
    return p


@prop
def letterbox_microwave():
    p = Prop("", "Microwave letterbox", 1024, 25, "iron")
    b, k, t = enamel("d9d5c8", rust=.42), plastic("26272a"), timber()
    p.box((.11, .11, 1.45), (0, 0, .225), t, rot=(1.5, -2, 0), bevel=.006, keep=True, vs=.7)
    p.box((.46, .34, .035), (0, 0, .965), t, bevel=.004)
    with p.at((0, 0, .985), (0, 0, 2)):
        W, D, H, q = .50, .36, .29, .012
        p.box((W, D, q), (0, 0, q / 2), b), p.box((W, D, q), (0, 0, H - q / 2), b, bevel=.004)
        p.box((q, D, H), (-W / 2, 0, H / 2), b), p.box((q, D, H), (W / 2, 0, H / 2), b), p.box((W, q, H), (0, D / 2, H / 2), b)
        p.box((.12, .05, H - .01), (W / 2 - .065, -D / 2 + .02, H / 2), k, bevel=.004)
        p.box((q, D - .04, H - .02), (W / 2 - .13, 0, H / 2), b)
        for i in range(4):
            for j in range(3):
                p.box((.022, .006, .014), (W / 2 - .095 + j * .029, -D / 2 - .007, .07 + i * .026), plastic("8c8a82"), bevel=.002, share="key")
        p.box((.085, .006, .032), (W / 2 - .065, -D / 2 - .006, .222), glass("16241c"))
        with p.at((-W / 2 + .004, -D / 2, 0), (0, 0, -68)):      # door ajar
            p.box((.365, .035, H - .01), (.19, -.01, H / 2), k, bevel=.006)
            p.box((.27, .004, .18), (.18, -.029, H / 2), glass("1c2022"))
            p.tube([(.345, -.03, .07), (.345, -.055, .08), (.345, -.055, .21), (.345, -.03, .22)], .007, plastic("3a3a3a"), n=6)
        p.box((.19, .13, .004), (-.06, -.02, .016), picture(art.label("bill", "Rates notice", "#ece8dc", "#3a4a6a", sub="Overdue")), rot=(0, 0, 14))
        p.box((.22, .11, .003), (-.08, -.05, .021), paper(), rot=(0, 0, -10))
        p.slab([(-.11, -.055), (.11, -.055), (.11, .055), (-.11, .055)], .003, (-.055, D / 2 + .004, .15), picture(art.brushed("nojunk", [("NO", 90), ("JUNK", 90)], "#d9d5c8", "#a02a22", 384, 192)), rot=(0, 0, 180), front=True)
    p.box((.10, .006, .16), (0, -.06, .80), picture(art.plate("88", [("88", 150)], "#a8231f", "#f0ead8", 200, 320, False)), front=True)
    p.solid((.12, .12, .96), (0, 0, .48), pen="wood"), p.solid((.52, .40, .33), (0, 0, 1.12))
    return p


def paper():
    return mat("paper", "ddd8c8", "c6bfa8", rough=.9, dirt=.5, bump=.05)


@prop
def letterbox_row():
    p = Prop("", "Row of rural letterboxes", 1024, 60, "wood")
    t, q = timber("89806f", "625a4c"), treated("7f7a62", "625d4b")
    for x in (-.95, .95):
        post(p, x, 1.0, .06, q, keep=True)
        p.solid((.13, .13, 1), (x, 0, .5))
    for y in (-.12, .12):
        p.box((2.5, .10, .045), (0, y, 1.0), t, bevel=.004, vs=.6, keep=True)
    kinds = [("9fb0a0", "gable"), ("a8352a", "round"), ("2e4a6a", "gable"), ("c9b98a", "flat"), ("6d7376", "drum")]
    for i, (c, kind) in enumerate(kinds):
        x = -.98 + i * .49
        m = painted(c, rust=.34, metal=.1, wear=.45, wearc="8a8a86")
        with p.at((x, random.uniform(-.02, .02), 1.025), (0, 0, random.uniform(-7, 7))):
            if kind in ("gable", "flat"):
                h = .22
                out = [(-.13, 0), (.13, 0), (.13, h), (0, h + .09), (-.13, h)] if kind == "gable" else [(-.15, 0), (.15, 0), (.15, h), (-.15, h)]
                p.slab(out, .38, (0, 0, 0), m, bevel=.005, keep=True)
                if kind == "gable":
                    for s in (-1, 1):
                        p.box((.175, .43, .014), (s * .072, -.005, h + .052), steel(rust=.5), rot=(0, s * 34.5, 0), bevel=.002, share="roof")
                else:
                    p.box((.34, .44, .016), (0, -.01, h + .01), timber(), rot=(-4, 0, 0), bevel=.003)
                p.box((.17, .012, .035), (0, -.19, h - .035), plastic("0f0f0e", wear=0))
                p.box((.18, .01, .012), (0, -.20, h - .010), m, rot=(35, 0, 0))
            else:
                R = .125
                with p.at((0, 0, R + .005), (90, 0, 0)):
                    p.lathe([(0, -.2), (R - .01, -.2), (R - .01, -.2), (R, -.19), (R, .15), (R - .004, .15), (R - .004, .15), (R - .004, -.1), (R - .004, -.1), (0, -.1)] if kind == "drum" else
                            [(0, -.2), (R - .01, -.2), (R - .01, -.2), (R, -.19), (R, .19), (R - .01, .2), (R - .01, .2), (0, .2)], (0, 0, 0), m, n=18, keep=True)
                if kind == "round":
                    p.box((.15, .012, .03), (0, -.2, R + .05), plastic("0f0f0e", wear=0))
            num = ("318", "320", "322", "R D 4", "326")[i]
            if kind != "drum":
                p.box((.11, .006, .055), (0, -.203 if kind == "round" else -.193, .09), picture(art.plate(num, [(num, 110)], "#20201e", "#eae4d0", 320, 160, False)), front=True)
    p.solid((2.5, .44, .36), (0, 0, 1.16), pen="iron")
    return p


@prop
def clothesline():
    p = Prop("", "Rotary clothesline", 1024, 60, "iron")
    g, w = steel(rust=.45), steel(rust=.2, scale=30)
    p.tube([(0, 0, -.3), (0, 0, 1.25)], .034, painted("3d6b4c", rust=.4), n=10, keep=True, vs=.6)
    p.tube([(0, 0, 1.2), (0, 0, 2.3)], .024, g, n=10, keep=True)
    p.lathe([(0, 0), (.055, 0), (.055, 0), (.055, .09), (.03, .11), (0, .11)], (0, 0, 1.19), iron(), n=12)
    p.tube([(.05, 0, 1.25), (.16, 0, 1.25), (.16, 0, 1.34)], .009, iron(), n=6)
    p.box((.11, .11, .05), (0, 0, 1.78), iron(), bevel=.01)
    R = 1.75
    tips = [(R * math.cos(math.radians(a)), R * math.sin(math.radians(a)), 2.16) for a in (40, 130, 220, 310)]
    for x, y, z in tips:
        p.tube([(0, 0, 1.78), (x * .5, y * .5, 2.0), (x, y, z)], .0135, g, n=6, keep=True, share="arm", vs=.7)
        p.tube([(0, 0, 2.28), (x * .5, y * .5, 2.0)], .009, g, n=6, share="strut")
    for f in (.34, .5, .67, .84, .99):
        for i in range(4):
            a, b = tips[i], tips[(i + 1) % 4]
            za = 1.78 + (.38 if f > .5 else .44) * f
            p.tube([(a[0] * f + (b[0] - a[0]) * f * t, a[1] * f + (b[1] - a[1]) * f * t, za - .05 * f * math.sin(math.pi * t)) for t in (0, .25, .5, .75, 1)], .0032, w, n=4, vs=.15, share=f"line{f}")
    # washing left out: a towel, a black singlet and a tea towel
    def hang(i, f, t0, wd, ht, m, seed, shape=None, **k):
        a, b = Vector(tips[i]) * f, Vector(tips[(i + 1) % 4]) * f
        L = (b - a).length
        d = (b - a) / L
        nrm = Vector((-d.y, d.x, 0))

        def at(t):
            return 1.78 + (.38 if f > .5 else .44) * f - .05 * f * math.sin(math.pi * t)

        def fn(u, v):
            half = 1.0 if not shape else shape(v)
            s = t0 * L + wd * (.5 + (u - .5) * half)
            q = a + d * s
            z = at(s / L) + .004 - (1 - v) * ht
            sw = .05 * math.sin(u * 9 + seed) * (1 - v) + .10 * math.sin(v * 2.4 + seed) * (1 - v)
            return (q.x + nrm.x * sw, q.y + nrm.y * sw, z)
        p.grid(fn, 10, 10, m, thick=.005, su=wd, sv=ht, **k)
    from mathutils import Vector
    hang(0, .99, .16, .72, 1.15, cloth("b8502f", tile=(art.stripes("towel", ["#c9683a", "#e0b04a", "#e6dcc2", "#7a4a2a"]), .5), moss=.15), 1)
    hang(0, .99, .56, .50, .72, cloth("1f2124", "2c2e31", moss=.15), 2.2, lambda v: 1 if v < .62 else 1 - .62 * min(1, (v - .62) * 5) * (1 if v < .99 else .9))
    hang(3, .84, .3, .48, .72, picture(art.tea_towel(), rough=.95, moss=.1), .5)
    p.solid((.09, .09, 2.3), (0, 0, 1.15))
    return p


@prop
def tin_boat():
    p = Prop("", "Tinny on a trailer", 2048, 350, "iron")
    al, g = steel(rust=.05, rough=.42, scale=9, dirt=.6, moss=.2), steel(rust=.5)
    L = 3.7

    def hull(u, v):
        """u: bow to stern, v: gunwale, chine, keel, chine, gunwale"""
        t = u
        beam = .74 * (1 - (1 - t) ** 2.6) ** .75 + .015
        keel = .16 * max(0, 1 - t / .38) ** 2.0 * 1.9
        sheer = .56 + .15 * (1 - t) ** 2
        s = (v - .5) * 2
        a = abs(s)
        if a < .55:
            q = a / .55
            y, z = beam * .78 * q, keel + (.13 * (1 - t) ** 1.2 + .05) * q
        else:
            q = (a - .55) / .45
            y = beam * (.78 + .22 * q)
            z0 = keel + .13 * (1 - t) ** 1.2 + .05
            z = z0 + (sheer - z0) * q
        return (-L / 2 + L * (t - .12 * (1 - t) ** 3 * (z / .6)), math.copysign(y, s), z)
    with p.at((0, 0, .50), (0, 1.5, 0)):
        p.grid(lambda u, v: hull(u, 1 - v), 18, 20, al, thick=.012, su=L * .8, sv=2.1, keep=True)
        tr = [hull(1, .0), hull(1, .1), hull(1, .225), hull(1, .5), hull(1, .775), hull(1, .9), hull(1, 1)]
        p.slab([(y, z) for _, y, z in tr], .03, (L / 2 - .005, 0, 0), al, rot=(0, 0, 90), keep=True, smooth=False)
        for s in (0, 1):
            p.tube([tuple(hull(i / 14, s)) for i in range(15)], .019, al, n=6, vs=.5, share="gun", keep=True)
        for v in (.34, .66):
            p.tube([(lambda q: (q[0], q[1], q[2] - .006))(hull(.16 + i * .084, v)) for i in range(11)], .011, al, n=4, vs=.4, share="strake")
        for x, wd in ((-.75, .30), (.25, .34), (1.35, .42)):
            b = .70 * (1 - (1 - (x + L / 2) / L) ** 2.6) ** .75
            p.box((wd, b * 2 - .05, .03), (x, 0, .40), al, bevel=.006, keep=True)
            p.box((wd - .04, b * 2 - .3, .30), (x, 0, .235), al, bevel=.006)
        p.box((1.5, .50, .02), (.55, 0, .125), timber("7f6a4d", "5f4d36", moss=.5), bevel=.003)
        # outboard
        dk, wh = plastic("2b2d31", wear=.3), plastic("d8d6cf", wear=.25)
        with p.at((L / 2 + .09, .0, .48), (0, 24, 0)):
            p.cushion((.34, .24, .32), (.06, 0, .28), dk, puff=.1, cuts=3, lump=0, round_=.3, keep=True)
            p.box((.33, .245, .035), (.06, 0, .245), wh, bevel=.008)
            p.box((.14, .10, .34), (.05, 0, -.02), dk, bevel=.02, keep=True), p.box((.13, .07, .42), (.07, 0, -.34), dk, bevel=.02, keep=True)
            p.box((.30, .18, .014), (.10, 0, -.42), dk, bevel=.005)
            with p.at((.10, 0, -.54), (0, 90, 0)):
                p.lathe([(0, -.16), (.03, -.11), (.04, -.02), (.035, .10), (.02, .13), (0, .13)], (0, 0, 0), dk, n=10)
                for k in range(3):
                    p.box((.11, .05, .008), (.07 * math.cos(k * 2.094), .07 * math.sin(k * 2.094), .11), steel(), rot=(28, 0, k * 120), bevel=.003, share="prop")
            p.slab([(-.05, 0), (.05, 0), (.02, -.14), (-.03, -.12)], .014, (.08, 0, -.56), dk)
            p.tube([(-.08, 0, .15), (-.35, .02, .18), (-.48, .03, .19)], [.016, .014, .020], dk, n=8)
            p.box((.06, .22, .2), (-.07, 0, .0), iron(), bevel=.008)
        # gear left in the bottom
        p.lathe([(0, 0), (.13, 0), (.13, 0), (.15, .28), (.155, .28), (.155, .28), (.14, .28), (.12, .02), (.12, .02), (0, .02)], (.78, .18, .135), plastic("c9472a", wear=.2), n=14)
        for s in (-1, 1):
            p.tube([(-1.0, s * .30, .46), (.5, s * .36, .44)], .017, timber("a08050", "7d6138", moss=.1, splash=0), n=6, share="oar")
            p.box((.42, .12, .016), (.68, s * .367, .437), timber("a08050", "7d6138", moss=.1, splash=0), bevel=.005, share="blade")
    # trailer
    for s in (-1, 1):
        p.tube([(1.75, s * .5, .40), (-.5, s * .5, .40), (-2.0, s * .07, .40)], .030, g, n=4, keep=True, share="frame", vs=.6)
        with p.at((.55, s * .88, .27), (90, 0, 0)):
            tyre(p, .27, .15)
        p.grid(lambda u, v, s=s: (.55 + .37 * math.cos(math.pi * u), s * (.78 + .2 * v), .30 + .36 * math.sin(math.pi * u)), 10, 1, g, thick=.006, su=1.2, sv=.2, share="guard")
        p.box((2.1, .09, .05), (.55, s * .30, .535), rubber(), bevel=.01, share="bunk")
    for x in (1.6, .55, -.4):
        p.box((.06, 1.04 if x > 0 else 1.0, .06), (x, 0, .40), g, bevel=.004, share="cross")
    p.tube([(.55, -.85, .27), (.55, .85, .27)], .022, g, n=6)
    p.box((1.0, .07, .07), (-2.35, 0, .40), g, bevel=.005, keep=True)
    p.lathe([(0, 0), (.045, 0), (.05, .03), (.04, .07), (0, .08)], (-2.84, 0, .385), iron(), n=10)
    p.tube([(-2.2, .08, .02), (-2.2, .08, .62)], .022, g, n=8), p.cyl(.05, .02, (-2.2, .08, 0), g)
    p.box((.06, .08, .55), (-1.98, 0, .68), g, bevel=.004), p.cyl(.05, .09, (-1.93, -.045, .93), rubber(), rot=(-90, 0, 0))
    p.box((.30, .01, .12), (1.80, -.35, .42), picture(art.plate("plate", [("KBR088", 90)], "#e8e6dc", "#1a1a1a", 400, 160)), rot=(0, 0, 90), front=True)
    for s in (-1, 1):
        p.box((.04, .14, .09), (1.80, s * .6, .42), plastic("8c1c18"), bevel=.006, share="tail")
    p.solid((3.2, 1.45, .55), (.22, 0, .84)), p.solid((1.0, .8, .45), (-1.75, 0, .9))
    p.solid((3.0, 1.0, .2), (.2, 0, .42)), p.solid((1.3, .2, .2), (-2.2, 0, .4))
    for s in (-1, 1):
        p.solid((.6, .2, .6), (.55, s * .88, .3), pen="plastic")
    p.solid((.45, .3, 1.0), (2.05, 0, .95))
    p.spot((.3, 0, .66), .3, .4, "floor"), p.spot((.25, 0, .95), .25), p.spot((1.3, .1, .95), .25)
    return p


def tyre(p, R, W, rim="c9c6bb", **k):
    """Lying on its axle along z, middle at the origin."""
    r0 = R * .56
    w = W / 2
    p.lathe([(r0, -w * .8), (R * .78, -w), (R * .93, -w * .92), (R, -w * .7), (R, -w * .7), (R, w * .7), (R, w * .7), (R * .93, w * .92), (R * .78, w), (r0, w * .8), (r0, w * .8), (r0, -w * .8), (r0, -w * .8)][:-1] , (0, 0, 0), rubber(), n=24, share=f"tyre{R}", keep=True, **k)
    m = painted(rim, rust=.5, wear=.3)
    p.lathe([(0, -w * .25), (r0 * .4, -w * .25), (r0 * .5, -w * .1), (r0 * .85, -w * .15), (r0 * .98, -w * .85), (r0 * 1.03, -w * .85), (r0 * 1.03, -w * .85), (r0 * 1.0, w * .85), (r0 * 1.0, w * .85), (r0 * .92, w * .85), (r0 * .85, w * .25),
             (r0 * .5, w * .3), (r0 * .4, w * .45), (0, w * .45)], (0, 0, 0), m, n=18, share=f"rim{R}{rim}")
    for i in range(5):
        a = i * 2 * math.pi / 5
        for s in (-1, 1):
            p.cyl(.008, .012, (r0 * .62 * math.cos(a), r0 * .62 * math.sin(a), s * w * .3 - .006), iron(), n=6, share="nut")


@prop
def kayak_rack():
    p = Prop("", "Kayak rack", 2048, 120, "plastic")
    t = treated("7f7a62", "625d4b")
    for x in (-1.0, 1.0):
        for y in (-.42, .42):
            p.box((.09, .09, 2.15), (x, y, .675), t, bevel=.005, keep=True, vs=.7, share="p%s" % (x > 0))
            p.solid((.1, .1, 1.75), (x, y, .87), pen="wood")
        for z in (.35, .95, 1.55):
            p.box((.045, 1.1, .09), (x - .065, 0, z), t, bevel=.004, share="arm%s" % z)
            p.box((.06, .9, .02), (x - .065, 0, z + .055), rubber("33302b"), share="pad")
    for y in (-.42, .42):
        p.box((2.3, .04, .09), (0, y, .18), t, bevel=.004, vs=.6, share="low")

    def boat(z, c, c2, L, y, yaw):
        m = plastic(c, c2=c2, vary=.3, moss=.25, wear=.3, wearc="d2cdbf", rough=.5, dust=.3)

        def fn(u, v):
            a = 2 * math.pi * v
            w = max(0.0, math.sin(math.pi * u)) ** .62
            rock = .10 * (2 * u - 1) ** 4
            ca, sa = math.cos(a), math.sin(a)
            return ((u - .5) * L, .30 * w * ca, rock + .155 * w ** .55 * (sa if sa > 0 else sa * .85) + (.02 if sa > 0 else 0) * w)
        with p.at((0, y, z), (0, 0, yaw)):
            p.grid(lambda u, v: fn(.004 + u * .992, 1 - v), 22, 14, m, su=L * .8, sv=1.3, keep=True)
            rim = [(.0 + .40 * math.cos(q) - .03, .205 * math.sin(q), .165 + .018 * math.cos(q)) for q in [i * 2 * math.pi / 18 for i in range(18)]]
            p.tube(rim, .014, plastic("1c1c1c"), n=5, closed=True, vs=.6)
            p.lathe([(0, 0), (.37, .0), (.37, .0), (.39, .022), (0, .022)], (-.03, 0, .135), plastic("0e0e0e", wear=0), n=18, squash=(1, .51))
            p.cushion((.06, .30, .20), (.22, 0, .20), plastic("202124"), rot=(0, 14, 0), puff=.1, cuts=2)
            for s in (-1, 1):
                p.cyl(.10, .02, (s * 1.0, 0, .135 + .01), plastic("1c1c1c"), n=12, share="hatch")
                p.tube([(s * L * .47, 0, .15), (s * (L * .47 + .03), 0, .19), (s * (L * .47 + .05), 0, .15)], .006, rubber(), n=4, share="loop")
    boat(.55, "c25a1c", "b0481a", 3.7, 0, 1)
    boat(1.14, "d0a51e", "bd9120", 4.1, .02, -1.5)
    boat(1.74, "2c6f86", "265f78", 3.3, -.02, 2)
    for i, c in enumerate(("2b2b2b", "b9b6ab")):        # paddles leaning on the end
        with p.at((-1.18, -.2 + i * .35, 0), (0, 7, 0)):
            p.tube([(0, 0, .1), (0, 0, 2.05)], .015, plastic(c), n=6, vs=.6)
            for z in (.16, 1.98):
                p.cushion((.02, .17, .42), (0, 0, z), plastic("c25a1c"), puff=.0, cuts=3, round_=.5, lump=0, share="blade")
    for z in (.55, 1.14, 1.74):
        p.solid((2.8, .55, .30), (0, 0, z + .02)), p.solid((3.5, .2, .2), (0, 0, z + .08))
    return p


@prop
def sign_doc():
    p = Prop("", "Green track sign", 1024, 60, "wood")
    t = timber("6a5138", "4a3826", moss=.5)
    for x in (-.55, .55):
        p.box((.11, .11, 2.1), (x, .05, .55), t, bevel=.008, keep=True, vs=.7)
        p.solid((.12, .12, 1.6), (x, .05, .8))
    p.box((1.35, .04, .84), (0, -.025, 1.12), picture(art.doc_sign(), "2a4a31", moss=.45, wear=.15, wearc="b0a58a", rough=.65), front=True, bevel=.006, keep=True)
    for x in (-.55, .55):
        for z in (.80, 1.44):
            p.cyl(.013, .008, (x, -.045, z), steel(), rot=(90, 0, 0), n=6, share="bolt")
    p.solid((1.35, .06, .84), (0, -.02, 1.12))
    return p


def pole_sign(title, img, w, h, diamond, sub=None, back="a9aaa6"):
    p = Prop("", title, 1024, 40, "iron")
    wh = painted("d9d5c6", rust=.3, splash=.6, moss=.3)
    p.tube([(0, 0, -.4), (0, 0, 2.72)], .038, wh, n=10, vs=.5, keep=True)
    m = picture(img, back, rust=.10, moss=.3, rough=.4, wear=.1)
    if diamond:
        r = w * .7071
        k = .08
        p.slab([(k, -r + k), (r - k, -k), (r - k, k), (k, r - k), (-k, r - k), (-r + k, k), (-r + k, -k), (-k, -r + k)], .006, (0, -.05, 2.2), m, front=True, keep=True, tint=.5)
    else:
        p.box((w, .006, h), (0, -.05, 2.3), m, front=True, keep=True, tint=.5)
    if sub:
        p.box((.62, .006, .22), (0, -.05, 2.2 - w * .7071 - .15), picture(sub, back, rust=.1, moss=.3, rough=.4), front=True, tint=.5)
    for z in (1.98, 2.42):
        p.box((.30, .018, .035), (0, -.038, z), steel(), share="strap")
    p.solid((.08, .08, 2.7), (0, 0, 1.35)), p.solid((w, .03, h), (0, -.045, 2.25))
    return p


@prop
def sign_kiwi():
    return pole_sign("Kiwi crossing sign", art.keep("kiwi_diamond", kiwi_diamond), .78, .78, True, art.plate("next5", [("NEXT 5 km", 96)], "#f0b517", "#111111", 620, 220))


def kiwi_diamond():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (640, 640), "#f0b517")
    d = ImageDraw.Draw(im)
    d.polygon([(320, 26), (614, 320), (320, 614), (26, 320)], outline="#111111", width=15)
    art.kiwi(d, 346, 312, 250, "#111111")
    return im


@prop
def sign_onelane():
    return pole_sign("One lane bridge sign", art.keep("onelane", onelane), 1.0, .95, False)


def onelane():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (800, 760), "#1f5fa0")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([12, 12, 787, 747], 30, outline="#f0eee6", width=10)
    d.polygon([(250, 110), (380, 300), (305, 300), (305, 640), (195, 640), (195, 300), (120, 300)], fill="#f0eee6")
    d.polygon([(570, 640), (650, 520), (605, 520), (605, 330), (535, 330), (535, 520), (490, 520)], fill="#c4281f")
    return im


@prop
def long_drop():
    """A DOC-style dunny. The door opens as Doors1."""
    p = Prop("", "Long drop toilet", 2048, 400, "wood")
    c, t, fe = painted("3f5a3c", wear=.3, splash=.6, moss=.4, grain=.3), timber(), steel(rust=.55)
    W, D, H = 1.25, 1.45, 2.2
    fl = .12
    p.box((W + .05, D + .05, .10), (0, 0, fl - .05), t, bevel=.006)
    for s in (-1, 1):
        for y in (-.5, .5):
            p.box((.12, .12, .5), (s * .5, y, -.18), t)
    n = 9

    def wall(x0, y0, x1, y1, hb0, hb1, inner):
        L = math.hypot(x1 - x0, y1 - y0)
        k = max(2, round(L / .15))
        yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
        for i in range(k):
            f = (i + .5) / k
            h = hb0 + (hb1 - hb0) * f
            p.box((L / k - .004, .022, h), (x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, fl + h / 2), c, rot=(0, 0, yaw), keep=True, vs=.6)
    hf, hb = H, H - .28
    wall(-W / 2, D / 2, W / 2, D / 2, hb, hb, 0)
    wall(-W / 2, -D / 2, -W / 2, D / 2, hf, hb, 0), wall(W / 2, -D / 2, W / 2, D / 2, hf, hb, 0)
    for s in (-1, 1):
        p.box((.22, .022, hf), (s * (W / 2 - .11), -D / 2, fl + hf / 2), c, keep=True, vs=.6)
    p.box((.82, .022, .22), (0, -D / 2, fl + hf - .11), c, keep=True)
    for sx in (-1, 1):
        for y in (-D / 2 + .05, D / 2 - .05):
            h = hf if y < 0 else hb
            p.box((.07, .07, h), (sx * (W / 2 - .05), y, fl + h / 2), t, share="corner")
    a = math.degrees(math.atan2(.28, D))

    def roof(u, v):
        return ((u - .5) * (W + .3), (v - .5) * (D + .5), .014 * math.sin(u * 2 * math.pi * 19))
    p.grid(roof, 76, 1, steel(rust=.6, moss=.35), thick=.004, su=1.6, sv=1.9, loc=(0, -.05, fl + H - .10), rot=(-a, 0, 0), keep=True)
    # seat box
    p.box((W - .06, .50, .42), (0, D / 2 - .27, fl + .21), t, bevel=.005, keep=True)
    p.lathe([(.11, 0), (.21, 0), (.21, 0), (.215, .012), (.205, .026), (.12, .026), (.11, .018), (.11, .018), (.11, 0)], (0, D / 2 - .29, fl + .42), plastic("d8d4c6"), n=20, squash=(.9, 1.1))
    p.cyl(.105, .004, (0, D / 2 - .29, fl + .421), mat("hole", "060505", rough=1, dirt=0), n=16)
    with p.at((0, D / 2 - .06, fl + .45), (-78, 0, 0)):
        p.lathe([(0, 0), (.20, 0), (.20, 0), (.205, .01), (.195, .018), (0, .02)], (0, -.22, 0), plastic("d8d4c6"), n=20, squash=(.9, 1.1))
    p.cyl(.052, .10, (-.42, D / 2 - .30, fl + .42), paper(), n=14), p.cyl(.052, .10, (-.44, D / 2 - .20, fl + .42), paper(), n=14)
    p.tube([(.45, D / 2 + .06, .1), (.45, D / 2 + .06, 2.75)], .055, plastic("8f8f8a", moss=.3), n=10, vs=.5, keep=True)
    p.lathe([(0, .10), (.09, .05), (.09, .05), (.09, .04), (0, .04)], (.45, D / 2 + .06, 2.76), plastic("8f8f8a"), n=10)
    p.box((.20, .012, .14), (.52, -D / 2 - .016, 1.62), picture(art.plate("toilet", [("TOILET", 90)], "#24452c", "#f3d34a", 420, 260)), front=True)
    p.group = "doors1"
    for i in range(5):
        p.box((.158, .024, 1.90), (-.32 + .16 * i, -D / 2 - .002, fl + .02 + .95), c, keep=True, vs=.6)
    for z in (.45, 1.65):
        p.box((.78, .03, .10), (0, -D / 2 + .026, fl + z), t, bevel=.004, share="ledge")
    p.box((.95, .03, .09), (0, -D / 2 + .028, fl + 1.05), t, rot=(0, -50, 0), bevel=.004)
    p.tube([(.32, -D / 2 - .015, fl + .98), (.32, -D / 2 - .05, fl + 1.0), (.32, -D / 2 - .05, fl + 1.12), (.32, -D / 2 - .015, fl + 1.14)], .008, fe, n=6)
    p.solid((.80, .05, 1.92), (0, -D / 2, fl + .98))
    p.group = ""
    for z in (.45, 1.65):
        p.box((.30, .006, .035), (-.33, -D / 2 - .019, fl + z), fe, share="hinge")
    p.solid((W + .05, D + .05, .1), (0, 0, fl - .05)), p.solid((W, .05, hb), (0, D / 2, fl + hb / 2))
    for s in (-1, 1):
        p.solid((.05, D, hb), (s * W / 2, 0, fl + hb / 2)), p.solid((.22, .05, hf), (s * (W / 2 - .11), -D / 2, fl + hf / 2))
    p.solid((W + .3, D + .5, .05), (0, -.05, fl + H - .10), rot=(-a, 0, 0), pen="iron"), p.solid((W - .06, .5, .44), (0, D / 2 - .27, fl + .22))
    p.floor(-W / 2, -D / 2, W / 2, D / 2 - .5, fl + .002, "wood_planks_int")
    p.doors["doors1"] = ((-.41, -D / 2, fl + .1), (-.41, -D / 2, fl + 1.8), (.3, -D / 2, fl + 1.05))
    p.spot((.3, D / 2 - .25, fl + .43), .12, .4), p.spot((0, -.25, fl + .01), .25, .6, "floor")
    return p


@prop
def water_tank():
    p = Prop("", "Farm water tank", 1024, 3000, "plastic")
    m = plastic("3d5a45", c2="48654f", vary=.4, moss=.35, splash=.5, scale=3, wear=.05, dust=.3)
    R, H = 1.45, 2.05
    prof = [(0, 0), (R, 0), (R, 0), (R, .1)]
    for i in range(9):
        z = .14 + i * .205
        prof += [(R, z), (R + .028, z + .03), (R + .028, z + .085), (R, z + .115)]
    prof += [(R, H), (R - .06, H + .09), (R * .6, H + .30), (.34, H + .42), (.34, H + .42), (.34, H + .50), (.34, H + .50), (.30, H + .54), (0, H + .56)]
    p.lathe(prof, (0, 0, 0), m, n=40, vs=.9, keep=True)
    for i in range(10):
        with p.at((0, 0, 0), (0, 0, i * 36)):
            p.tube([(R - .03, 0, H + .07), (R * .6, 0, H + .315), (.36, 0, H + .435)], .022, m, n=5, share="rib")
    p.lathe([(0, 0), (.05, 0), (.05, 0), (.05, .05), (.028, .05), (.028, .05), (.028, .16), (0, .16)], (0, -R, .17), iron("8a6a35"), rot=(90, 0, 0), n=10)
    p.tube([(0, -R - .12, .17), (0, -R - .12, .24), (.09, -R - .12, .245)], .010, iron("a02a20"), n=6)
    p.tube([(0, -R - .15, .17), (.02, -R - .22, .05), (.5, -R - .35, .016), (1.3, -R - .2, .016), (1.9, -R + .3, .014)], .016, plastic("1d1f1d"), n=6, smooth=3, vs=.4)
    p.tube([(.9, .9, 3.0), (.9, .9, 2.48), (.72, .72, 2.35)], .045, plastic("d5d2c8", moss=.3), n=8)
    for k in range(4):
        p.solid((2.72, 1.12, H + .15), (0, 0, (H + .15) / 2), rot=(0, 0, k * 45))
    p.solid((1.5, 1.5, .4), (0, 0, H + .28))
    return p


@prop
def trough():
    p = Prop("", "Concrete water trough", 1024, 900, "wood")
    c = concrete(moss=.6)
    R = .82
    p.lathe([(0, 0), (R - .05, 0), (R - .05, 0), (R, .52), (R, .52), (R - .07, .53), (R - .07, .53), (R - .11, .09), (0, .08)], (0, 0, 0), c, n=32, keep=True)
    p.cyl(.72, .004, (0, 0, .40), mat("water", "2a3324", "3a452a", rough=.06, dirt=.5, dirtc="5b6a2c", bump=.02, scale=3), n=32)
    al = steel(rust=.4)
    p.tube([(R - .02, .15, 0), (R + .03, .15, .30), (R + .0, .15, .57), (R - .16, .15, .57), (R - .2, .15, .48)], .017, plastic("1c1e1c"), n=6, smooth=2)
    p.tube([(R - .2, .15, .47), (.30, .08, .43)], .006, al, n=5)
    p.lathe([(0, -.08), (.07, -.05), (.085, 0), (.07, .05), (0, .08)], (.25, .07, .41), plastic("b8502a"), n=12)
    for k in range(3):
        p.solid((1.5, .78, .52), (0, 0, .26), rot=(0, 0, k * 60))
    return p


def bale(p, loc, c, yaw=0, lie=False):
    m = plastic(c, vary=.25, rough=.28, dust=.25, splash=.4, moss=.18, bump=.35, scale=9, wear=.06, wearc="6b7a4a")
    ph = random.random() * 6
    R, H = .62, 1.2

    def fn(u, v):
        a = 2 * math.pi * u
        # bulging drum with stretch-wrap creases
        t = (v - .5) * 2
        q = abs(t)
        if q < .6:
            r, z = R * (1 + .025 * (1 - q / .6)), q / .6 * (H / 2 - .07)
        elif q < .75:
            b = (q - .6) / .15 * math.pi / 2
            r, z = R - .09 + .09 * math.cos(b), H / 2 - .07 + .07 * math.sin(b)
        else:
            r, z = (R - .09) * (1 - (q - .75) / .25), H / 2 + .012 * math.sin(a * 5 + ph) * (1 - q)
        r *= 1 + .010 * math.sin(a * 7 + z * 9 + ph) + .007 * math.sin(a * 13 - z * 17)
        r *= 1 + (.035 * max(0, math.cos(a - math.pi * 1.5)) * (-1) if lie else 0)
        return (r * math.cos(a), r * math.sin(a), math.copysign(z, t))
    with p.at(loc, (0, 90, yaw) if lie else (0, 0, yaw)):
        p.grid(fn, 26, 22, m, su=3.4, sv=2.4, share="bale" + c, keep=True)
        p.solid((1.12, 1.12, H), (0, 0, 0)), p.solid((1.12, 1.12, H), (0, 0, 0), rot=(0, 0, 45))


@prop
def silage_bales():
    p = Prop("", "Wrapped silage bales", 1024, 1500, "wood")
    bale(p, (-.66, 0, .6), "8fae9a", 10), bale(p, (.66, .05, .6), "8fae9a", 130), bale(p, (.02, 1.12, .6), "26272a", 250)
    bale(p, (.02, .36, 1.8), "8fae9a", 70)
    bale(p, (2.2, .1, .6), "8fae9a", 62, True)
    return p


@prop
def honesty_stall():
    p = Prop("", "Roadside honesty stall", 2048, 180, "wood")
    t, c = timber("89806f", "625a4c"), painted("a9bba6", splash=.5, moss=.35, grain=.3)
    W, D = 1.7, .75
    for x in (-W / 2, W / 2):
        for y, h in ((-D / 2, 2.05), (D / 2, 1.8)):
            p.box((.075, .075, h), (x, y, h / 2), t, bevel=.004, keep=True, vs=.7, share=f"leg{h}")
    for i in range(6):
        p.box((W, .018, .145), (0, D / 2 - .03, .78 + i * .15), c, rot=(random.uniform(-1, 1), 0, 0), keep=True, vs=.8)
    for s in (-1, 1):
        for i in range(4):
            p.box((.018, D, .145), (s * (W / 2 - .02), 0, .78 + i * .15), c, keep=True, share=f"side{i}")
    for z, n in ((.78, 5), (1.18, 3), (.30, 5)):
        d = D if n == 5 else .42
        for i in range(n):
            p.box((W - .03, d / n - .008, .022), (0, D / 2 - .03 - d + d / n * (i + .5), z), t, bevel=.002, vs=.7, share=f"shelf{i}", keep=True)
    a = math.degrees(math.atan2(.25, D))
    p.grid(lambda u, v: ((u - .5) * 2.05, (v - .5) * 1.25, .014 * math.sin(u * 2 * math.pi * 26)), 104, 1, steel(rust=.55, moss=.3), thick=.004, su=1.9, sv=1.25, loc=(0, -.05, 1.99), rot=(-a, 0, 0), keep=True)
    p.box((1.5, .02, .30), (0, -D / 2 - .05, 1.79), picture(art.brushed("fresh", [("FRESH VEGE & EGGS", 78)], "#ded8c4", "#2f5a3a", 1000, 200), "ded8c4", wear=.25, moss=.2), rot=(6, 0, 0), front=True, bevel=.003, keep=True)
    p.box((.62, .016, .50), (-.45, -D / 2 - .01, .52), picture(art.brushed("prices", [("EGGS $6", 78), ("SPUDS $5", 78), ("FEIJOAS $2", 72), ("bag", 50)], "#20221f", "#e9e4d2", 620, 500), "20221f", wear=.15), rot=(-5, 0, 0), front=True, bevel=.003)
    # honesty box
    red = painted("a8352a", rust=.3)
    p.box((.17, .14, .22), (.64, -.22, .90), red, bevel=.006), p.box((.19, .16, .018), (.64, -.22, 1.018), red, bevel=.003), p.box((.08, .012, .008), (.64, -.22, 1.028), plastic("0c0c0c"))
    p.box((.15, .005, .10), (.64, -.293, .91), picture(art.brushed("honest", [("HONESTY", 62), ("BOX", 62)], "#e8e0c8", "#7a1f18", 384, 256)), front=True)
    # egg cartons
    pulp = mat("pulp", "8f8a80", "7c776e", rough=.95, bump=.5, dirt=.4)
    for i, (x, y, r) in enumerate(((-.62, .02, 4), (-.60, .01, -3), (-.28, .05, 12))):
        z = .825 + (.07 if i == 1 else 0)
        p.box((.30, .105, .066), (x, y, z), pulp, rot=(0, 0, r), bevel=.012, share="carton")
        p.box((.30, .11, .006), (x, y, z), mat("lip", "7a756b", rough=.95), rot=(0, 0, r), share="lip")
    egg = mat("egg", "b98a63", "c59a75", rough=.5, dirt=.2, bump=.05)
    with p.at((.08, -.05, .792), (0, 0, -8)):
        p.box((.30, .105, .035), (0, 0, .018), pulp, bevel=.008)
        for i in range(6):
            for j in range(2):
                if (i, j) not in ((2, 0), (5, 1)):
                    p.lathe([(0, -.028), (.014, -.024), (.021, -.006), (.018, .014), (.009, .026), (0, .029)], (-.122 + i * .049, -.025 + j * .05, .052), egg, n=8, share="egg")
    # a crate of potatoes and a box of feijoas
    spud, fj = mat("spud", "a08355", "836840", rough=.9, bump=.6, dirt=.6, scale=20), mat("feijoa", "54682f", "6f8340", rough=.7, bump=.3, scale=25)
    for cx, m, r, k in ((-.45, spud, .042, 34), (.32, fj, .027, 48)):
        with p.at((cx, .0, .312)):
            w, d, h = .58, .38, .20
            for s in (-1, 1):
                for z in (.045, .145):
                    p.box((w, .012, .075), (0, s * d / 2, z), t, share="cr1")
                    p.box((.012, d, .075), (s * w / 2, 0, z), t, share="cr2")
            p.box((w, d, .012), (0, 0, .006), t)
            p.box((w - .02, d - .02, .01), (0, 0, .125), m)
            for i in range(k):
                x, y = random.uniform(-w / 2 + r, w / 2 - r), random.uniform(-d / 2 + r, d / 2 - r)
                p.lathe([(0, -r * 1.3), (r * .75, -r * .8), (r, 0), (r * .8, r * .8), (0, r * 1.3)], (x, y, .14 + random.uniform(0, .04)), m, rot=(random.uniform(60, 120), 0, random.uniform(0, 360)), n=7, share=f"veg{r}{i % 3}")
    for i in range(4):          # jars of honey on the top shelf
        p.lathe([(0, 0), (.038, 0), (.038, 0), (.040, .008), (.040, .075), (.032, .088), (.032, .09), (.035, .09), (.035, .108), (.035, .108), (0, .109)], (-.55 + i * .115, .18, 1.192), mat("honey", "9a5a12", "7a4209", rough=.15, dirt=.4), n=12, share="jar")
        p.box((.05, .002, .036), (-.55 + i * .115, .18 - .0405, 1.235), picture(art.label("honey", "Honey", "#efe3bd", "#5a3a14", sub="Manuka")), front=True, share="jarlab")
    p.solid((W, .06, 1.1), (0, D / 2 - .03, 1.1)), p.solid((W, D, .05), (0, 0, .78)), p.solid((W, D, .05), (0, 0, .30)), p.solid((W, .42, .05), (0, .13, 1.18))
    for s in (-1, 1):
        p.solid((.07, D, 1.9), (s * W / 2, 0, .95))
    p.solid((2.05, 1.25, .06), (0, -.05, 1.99), rot=(-a, 0, 0), pen="iron")
    p.spot((.33, -.1, .80), .15), p.spot((.25, .2, 1.20), .18, .5), p.spot((-.02, .0, .32), .1)
    return p


@prop
def beehives():
    p = Prop("", "Manuka honey hives", 1024, 150, "wood")
    pal = timber()
    for y in (-.5, 0, .5):
        p.box((2.3, .09, .09), (0, y, .05), pal, vs=.5, share="bearer")
    for i in range(9):
        p.box((.14, 1.15, .02), (-1.05 + i * .262, 0, .105), pal, share=f"slat{i % 3}")
    cols = ["d8d4c4", "9db4bd", "c9b36a", "a9bba0", "d8d4c4", "b9785a", "d0cdbb"]
    k = 0
    for x, n, yaw in ((-.78, 3, 3), (0, 4, -2), (.78, 2, 5)):
        with p.at((x, 0, .115), (0, 0, yaw)):
            p.box((.42, .56, .05), (0, -.03, .025), painted("7c7a6c", splash=0), bevel=.003, share="base")
            z = .05
            p.box((.34, .012, .018), (0, -.262, .060), plastic("0b0b0a", wear=0))
            for b in range(n):
                h = .245 if b < 2 else .168
                m = painted(cols[k % 7], wear=.38, moss=.25, grain=.25)
                k += 1
                with p.at((random.uniform(-.006, .006), random.uniform(-.006, .006), z), (0, 0, random.uniform(-1.5, 1.5))):
                    p.box((.41, .51, h - .004), (0, 0, h / 2), m, bevel=.004, keep=True)
                    for s in (-1, 1):
                        p.box((.10, .006, .025), (0, s * .2555, h * .68), plastic("1a1916", wear=0), share="grip")
                z += h
            p.box((.44, .54, .055), (0, 0, z + .025), steel(rust=.3, moss=.2), bevel=.005, keep=True)
            if n != 3:
                p.lathe([(0, 0), (.09, .0), (.10, .03), (.07, .06), (0, .07)], (.03, .02, z + .05), concrete(), n=8, squash=(1.2, .9))
            p.solid((.44, .56, z + .05), (0, 0, (z + .05) / 2))
    p.solid((2.3, 1.15, .12), (0, 0, .06))
    return p


@prop
def picnic_table():
    p = Prop("", "Campsite picnic table", 1024, 150, "wood")
    t = timber("84796a", "5d5447", moss=.45)
    for i in range(5):
        p.box((1.9, .142, .042), (random.uniform(-.008, .008), -.30 + i * .15, .74), t, bevel=.005, vs=.8, keep=True)
    for s in (-1, 1):
        for k in (0, 1):
            p.box((1.9, .135, .042), (0, s * (.66 + k * .145), .44), t, bevel=.005, vs=.8, keep=True)
        x = s * .68
        p.box((.045, 1.62, .095), (x, 0, .37), t, bevel=.004, share="bar")
        p.box((.045, .72, .09), (x, 0, .675), t, bevel=.004, share="cleat")
        for q in (-1, 1):
            p.box((.045, .10, .86), (x + .045 * s, q * .42, .355), t, rot=(q * 30, 0, 0), bevel=.004, share="leg")
        p.box((.04, .09, .70), (s * .36, 0, .52), t, rot=(0, -s * 52, 0), bevel=.004, share="brace")
    p.solid((1.9, .78, .06), (0, 0, .735)), p.solid((1.45, .7, .7), (0, 0, .36))
    for s in (-1, 1):
        p.solid((1.9, .30, .06), (0, s * .73, .435)), p.solid((1.4, .1, .4), (0, s * .6, .2))
    p.spot((-.5, 0, .765), .25), p.spot((.5, 0, .765), .25)
    return p


@prop
def woodpile():
    p = Prop("", "Stacked firewood", 2048, 400, "wood")
    q = treated("7f7a62", "625d4b")
    for x in (-1.15, 1.15):
        p.box((.08, .08, 1.5), (x, .0, .55), q, bevel=.005, keep=True)
    for y in (-.12, .12):
        p.box((2.4, .09, .07), (0, y, .035), timber())
    bark = mat("bark", "4a3a2c", "6a5644", rough=.95, grain=.6, bump=1, scale=12, moss=.35)
    face = mat("logend", "b08d5e", "8d6a40", rough=.9, bump=.5, scale=9, dirt=.4)
    z = .07
    row = 0
    while z < 1.02:
        h = random.uniform(.10, .125)
        x = -1.09
        while x < 1.0:
            w = random.uniform(.11, .17)
            out = []
            kind = random.random()
            if kind < .55:            # split quarters with a round bark side
                a0 = random.choice((0, 90, 180, 270)) + random.uniform(-12, 12)
                out = [(0, 0)] + [(math.cos(math.radians(a0 + t)), math.sin(math.radians(a0 + t))) for t in (0, 24, 47, 70, 92)]
            elif kind < .8:           # small rounds
                out = [(math.cos(math.radians(t)), math.sin(math.radians(t))) for t in range(10, 370, 40)]
            else:                     # squarish splits
                out = [(random.uniform(-.15, .1), 0), (1, random.uniform(-.1, .1)), (random.uniform(.85, 1.1), .9), (.4, 1.05), (0, .8)]
            lx, hx, lz, hz = min(q[0] for q in out), max(q[0] for q in out), min(q[1] for q in out), max(q[1] for q in out)
            out = [(((q[0] - lx) / (hx - lx) - .5) * w, ((q[1] - lz) / (hz - lz) - .5) * h * 1.04) for q in out]
            d = random.uniform(.33, .38)
            p.slab(out, d, (x + w / 2, random.uniform(-.02, .02), z + h / 2), bark if random.random() < .3 else face, smooth=False, keep=True)
            x += w + .004
        z += h * .97
        row += 1
    p.grid(lambda u, v: ((u - .5) * 2.35 + .03 * math.sin(v * 5), (v - .5) * .72, .013 * math.sin(v * 2 * math.pi * 9)), 1, 36, steel(rust=.65, moss=.4), thick=.004, su=2.2, sv=.8, loc=(0, 0, z + .03), rot=(2, .6, 0), keep=True)
    for x in (-.6, .5):
        p.lathe([(0, 0), (.10, 0), (.12, .04), (.09, .09), (0, .10)], (x, .03, z + .045), concrete(), n=8, squash=(1.3, .8), share="rock")
    p.solid((2.4, .42, z), (0, 0, z / 2)), p.solid((2.35, .72, .05), (0, 0, z + .03), pen="iron")
    return p
