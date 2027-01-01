"""Furniture and fittings for the inside of houses. Backs are at +y, so they push up against a wall; wall pieces hang with their back at y = 0."""
import math
import random

import art
from kit import Prop, arc, mat
from mats import *  # noqa: F403

PROPS = {}


def prop(fn):
    PROPS[fn.__name__] = fn
    return fn


AUTUMN = ("autumn", "#7a5a34", ["#c9772e", "#d9a545", "#a8442a", "#e0cfa4"], "#56602f")
ROSE = ("rose", "#d8ccb0", ["#a84a50", "#c98a84", "#7c8f9c"], "#6c7a4e")


def floral(kind=AUTUMN, w=.85, **k):
    return cloth("8a6a42" if kind is AUTUMN else "cfc3a8", tile=(art.flowers(*kind), w), **{"wear": .0, "dust": .15, **k})


def couch(p, seats, m, legs):
    """Rolled arms, loose cushions, a frilled skirt."""
    w = .58 * seats
    D = .86
    p.box((w + .30, D - .10, .22), (0, .02, .25), m, bevel=.03, seg=2, keep=True)
    for i in range(seats):
        x = (i - (seats - 1) / 2) * .58
        p.cushion((.575, .62, .17), (x, -.10, .43 + random.uniform(-.01, .008)), m, puff=.35, lump=.010, rot=(random.uniform(-1, 2), 0, random.uniform(-1, 1)))
        p.cushion((.57, .20, .50), (x, .24, .68), m, rot=(-12 + random.uniform(-2, 2), 0, random.uniform(-2, 2)), puff=.45, lump=.012)
    p.cushion((w + .22, .20, .62), (0, .345, .60), m, rot=(-9, 0, 0), puff=.05, round_=.45, keep=True)
    for s in (-1, 1):
        x = s * (w / 2 + .105)
        p.box((.15, D - .12, .36), (x, 0, .37), m, bevel=.03, seg=2, keep=True)
        p.tube([(x, -D / 2 + .05, .575), (x, -.1, .58), (x, D / 2 - .10, .60)], [.098, .10, .098], m, n=14, keep=True)
        p.lathe([(0, 0), (.088, 0), (.097, .012), (.097, .012), (0, .012)], (x, -D / 2 + .052, .575), m, rot=(90, 0, 0), n=14, share="roll")
        for y in (-.33, .34):
            p.cyl(.022, .15, (s * (w / 2 + .05), y, 0), legs, n=8, r2=.03, share="leg")
    p.solid((w + .36, D, .5), (0, 0, .28), pen="wood"), p.solid((w + .30, .24, .5), (0, .33, .68))
    for s in (-1, 1):
        p.solid((.22, D, .68), (s * (w / 2 + .10), 0, .34))


@prop
def sofa_floral():
    p = Prop("", "Floral sofa", 1024, 60)
    couch(p, 3, floral(), varnish("4a2c18", "341e10"))
    # crochet throw over the back
    th = cloth("6a4a30", tile=(art.crochet(), .62), weave=0, bump=.3)

    def throw(u, v):
        x = -.72 + .62 * u + .015 * math.sin(v * 7)
        pts = [(-.02, .53), (.06, .80), (.17, .985), (.30, 1.005), (.40, .96), (.475, .70), (.50, .45)]
        f = v * (len(pts) - 1)
        i = min(int(f), len(pts) - 2)
        t = f - i
        y, z = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
        return (x, y - .03 + .012 * math.sin(u * 11) * (1 - v), z + .012 + .008 * math.sin(u * 9 + v * 4))
    p.grid(throw, 12, 18, th, thick=.008, su=.62, sv=1.24)
    p.cushion((.42, .15, .40), (.62, .07, .70), cloth("7f8a3c", "6d7733", weave=35), rot=(-16, 12, -14), puff=.8, lump=.01)
    p.spot((.0, -.12, .53), .3, .45), p.spot((-.55, -.15, .53), .2, .45)
    return p


@prop
def armchair_floral():
    p = Prop("", "Floral armchair", 1024, 30)
    couch(p, 1, floral(), varnish("4a2c18", "341e10"))
    lace = cloth("d9d0b8", weave=45, dirt=.35)
    from kit import spline
    from mathutils import Vector
    line = spline([Vector((0, y, z)) for y, z in ((.005, .80), (.075, .925), (.16, .992), (.30, 1.0), (.40, .955), (.46, .86))], 3)

    def cover(u, v):
        q = line[round(v * (len(line) - 1))]
        return (-.17 + .34 * u, q.y, q.z + .004 + .004 * math.sin(u * 9 + v * 3))
    p.grid(cover, 8, len(line) - 1, lace, thick=.004, su=.34, sv=.5)
    p.spot((0, -.12, .53), .2, .45)
    return p


@prop
def formica_table():
    p = Prop("", "Formica kitchen table", 1024, 30)
    top = mat("ftop", "c9b46a", tile=(art.formica("yellow", "#d3bd6c", ["#e9dcae", "#b39a48", "#f3ecd2"]), .5), rough=.22, wear=.08, wearc="6a4a2e", dirt=.35, bump=.03)
    c = chrome()
    L, W = 1.2, .76
    out = []
    for sx, sy, a in ((1, -1, 270), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        out += arc(sx * (L / 2 - .09), sy * (W / 2 - .09), .09, a, a + 90, 5)
    p.slab(out, .028, (0, 0, .745), top, rot=(-90, 0, 0), keep=True, smooth=True)
    ring = lambda k, z: [(x * k, -y * k, z) for x, y in out]
    for z in (.737, .745, .753):
        p.tube(ring(1.004, z), .0042, c, n=5, closed=True, vs=.5, share="band")
    p.box((L - .2, W - .2, .07), (0, 0, .695), painted("8d8a80"), bevel=.004)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (L / 2 - .12), sy * (W / 2 - .12)
            p.tube([(x, y, .73), (x + sx * .03, y + sy * .02, .35), (x + sx * .055, y + sy * .035, .02)], .017, c, n=10, keep=True, share="leg")
            p.cyl(.021, .03, (x + sx * .055, y + sy * .035, 0), rubber(), n=10, share="foot")
    p.solid((L, W, .09), (0, 0, .715))
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.solid((.05, .05, .7), (sx * .505, sy * .285, .35), pen="iron")
    p.spot((-.3, 0, .76), .2), p.spot((.3, .05, .76), .2)
    return p


@prop
def kitchen_chair():
    p = Prop("", "Chrome and vinyl kitchen chair", 1024, 8, "iron")
    c = chrome()
    v = mat("vinyl", "9c3a2c", "84301f", rough=.32, wear=.3, wearc="d8ceb4", dirt=.45, dust=.2, bump=.12, scale=9)
    for s in (-1, 1):
        x = s * .18
        p.tube([(x, -.20, .012), (x, -.19, .43), (x, .16, .44), (x * .98, .215, .55), (x * .95, .285, .86)], .0115, c, n=8, smooth=3, keep=True, share="front")
        p.tube([(x, -.06, .43), (x, .10, .30), (x, .24, .012)], .0115, c, n=8, smooth=3, keep=True, share="back")
        for y in (-.20, .24):
            p.cyl(.015, .025, (x, y, 0), rubber(), n=8, share="foot")
    p.tube([(-.18, -.19, .40), (.18, -.19, .40)], .009, c, n=6), p.tube([(-.18, .18, .13), (.18, .18, .13)], .009, c, n=6)
    p.cushion((.41, .41, .065), (0, -.02, .465), v, puff=.5, lump=.003, round_=.45, keep=True)
    p.cushion((.40, .045, .25), (0, .262, .77), v, rot=(-13, 0, 0), puff=.4, lump=.003, round_=.45, keep=True)
    p.solid((.41, .43, .48), (0, 0, .24)), p.solid((.40, .06, .42), (0, .25, .69), rot=(-12, 0, 0))
    p.spot((0, -.02, .505), .12)
    return p


def cupboard_door(p, x, z, w, h, m, knob, y, side=1, ajar=0.0, pull="knob"):
    with p.at((x - side * w / 2, y, z), (0, 0, -side * ajar)):
        p.box((w - .006, .019, h - .006), (side * w / 2, -.0095, 0), m, bevel=.0025)
        if pull == "knob":
            p.lathe([(0, 0), (.006, 0), (.006, .012), (.016, .018), (.017, .026), (.010, .031), (0, .032)], (side * (w - .045), -.019, h * .32), knob, rot=(90, 0, 0), n=10, share="knob")
        else:
            p.tube([(side * w / 2 - .05, -.018, 0), (side * w / 2 - .045, -.042, 0), (side * w / 2 + .045, -.042, 0), (side * w / 2 + .05, -.018, 0)], .005, knob, n=6, share="pull")


@prop
def kitchen_bench():
    p = Prop("", "Kitchen bench with sink, 1.8 m", 2048, 90)
    b, c, st = painted("9fb39a", wear=.35), chrome(), steel(metal=1.0, rough=.28, rust=.05, dirt=.55)
    lam = mat("benchtop", "b9ae92", tile=(art.formica("cream", "#c9bd9c", ["#a5987a", "#e2d9c0", "#8e8468"]), .5), rough=.25, wear=.12, wearc="6a4f34", dirt=.4, bump=.03)
    L, D, H = 1.8, .58, .88
    p.box((L - .02, D - .12, .10), (0, .05, .05), painted("2c2a26"), share="kick")
    for x in (-L / 2 + .009, -.2, .3, L / 2 - .009):
        p.box((.018, D - .02, H - .13), (x, .01, .10 + (H - .13) / 2), b, keep=abs(x) > .5)
    p.box((L - .02, .012, H - .13), (0, D / 2 - .008, .47), b), p.box((L - .02, D - .03, .016), (0, .01, .108), b), p.box((L - .04, D - .1, .014), (0, .03, .45), b)
    y = -D / 2 + .008
    for z, h in ((.845, .03), (.11, .025)):
        p.box((L, .02, h), (0, y + .01, z), b)
    cupboard_door(p, -.75, .476, .30, .71, b, c, y, 1), cupboard_door(p, -.45, .476, .30, .71, b, c, y, -1)
    cupboard_door(p, -.15, .476, .30, .71, b, c, y, 1), cupboard_door(p, .15, .476, .30, .71, b, c, y, -1, 24)
    for i in range(4):
        out_ = (.0, .07, 0, .015)[i]
        p.box((.594, .019, .172), (.6, y - .0095 - out_, .755 - i * .178), b, bevel=.0025, share=f"dr{i}")
        p.tube([(.55, y - .018 - out_, .775 - i * .178), (.555, y - .045 - out_, .775 - i * .178), (.645, y - .045 - out_, .775 - i * .178), (.65, y - .018 - out_, .775 - i * .178)], .005, c, n=6, share="pull")
        if out_ > .05:
            for s in (-1, 1):
                p.box((.012, .1, .12), (.6 + s * .28, y + .03, .745 - i * .178), b)
    # top with a sink let in
    sx, sw, sd = -.45, .42, .36
    p.box((sx - sw / 2 + L / 2, D + .03, .035), ((sx - sw / 2 - L / 2) / 2, -.01, H - .018), lam, bevel=.004, keep=True)
    p.box((L / 2 - sx - sw / 2, D + .03, .035), ((sx + sw / 2 + L / 2) / 2, -.01, H - .018), lam, bevel=.004, keep=True)
    p.box((sw, (D - sd) / 2 + .02, .035), (sx, -D / 2 - .005 + (D - sd) / 4 - .005, H - .018), lam, keep=True), p.box((sw, (D - sd) / 2 - .01, .035), (sx, D / 2 - (D - sd) / 4 + .0, H - .018), lam, keep=True)
    p.box((L, .018, .09), (0, D / 2 - .004, H + .045), lam, bevel=.003)
    for s in (-1, 1):
        p.box((.008, sd + .02, .17), (sx + s * sw / 2, 0, H - .085), st, share="sx"), p.box((sw, .008, .17), (sx, s * (sd / 2 + .005), H - .085), st, share="sy")
    p.box((sw, sd + .02, .008), (sx, 0, H - .17), st)
    p.cyl(.03, .006, (sx, 0, H - .167), iron(), n=12)
    for q in ((sx - sw / 2 - .012, 0, .03, sd + .05), (sx + sw / 2 + .012, 0, .03, sd + .05), (sx, -sd / 2 - .016, sw, .03), (sx, sd / 2 + .016, sw, .03)):
        p.box((q[2], q[3], .006), (q[0], q[1], H + .002), st)
    p.box((.50, sd + .05, .006), (sx + sw / 2 + .27, 0, H + .003), st)
    for i in range(8):
        p.box((.46, .012, .005), (sx + sw / 2 + .27, -.16 + i * .046, H + .007), st, bevel=.002, share="rib")
    p.tube([(sx, .225, H), (sx, .225, H + .20), (sx, .19, H + .25), (sx, .08, H + .235), (sx, .07, H + .205)], .011, c, n=8, smooth=3)
    for s, col in ((-1, "a02a24"), (1, "2a4a8c")):
        p.lathe([(0, 0), (.02, 0), (.014, .03), (.014, .045), (0, .045)], (sx + s * .11, .225, H), c, n=10, share="tap")
        for r in (0, 90):
            p.box((.065, .012, .012), (sx + s * .11, .225, H + .052), c, rot=(0, 0, r + 20), bevel=.003, share="handle")
        p.cyl(.008, .004, (sx + s * .11, .225, H + .058), plastic(col), n=8)
    p.tube([(-.85, -D / 2 - .01, .775), (-.85, -D / 2 - .045, .775), (-.35, -D / 2 - .045, .775), (-.35, -D / 2 - .01, .775)], .005, c, n=6)
    p.grid(lambda u, v: (-.80 + .3 * u, -D / 2 - .052 - .006 * math.sin(u * 14) * (1 - v), .775 - .42 * (1 - v) + .006), 8, 6, picture(art.tea_towel(), rough=.95), thick=.004, su=.3, sv=.45, front=True)
    p.solid((L, D, H), (0, 0, H / 2))
    p.spot((.25, 0, H + .01), .18), p.spot((.7, 0, H + .005), .16), p.spot((-.78, 0, H + .005), .1)
    return p


@prop
def kitchen_wall_cupboard():
    """Hangs on the wall: its bottom is 1.45 m above the floor."""
    p = Prop("", "Kitchen wall cupboards, 1.2 m", 1024, 25, ground=False)
    b, c = painted("9fb39a", wear=.35), chrome()
    L, D, H, z = 1.2, .31, .62, 1.45
    for x in (-L / 2 + .009, 0, L / 2 - .009):
        p.box((.018, D, H), (x, -D / 2, z + H / 2), b, keep=x != 0)
    for q in (.009, H / 2, H - .009):
        p.box((L - .03, D - .01, .016), (0, -D / 2, z + q), b, keep=q != H / 2)
    p.box((L, .008, H), (0, -.005, z + H / 2), b, keep=True)
    for i, (sd, aj) in enumerate(((1, 0), (-1, 0), (1, 78), (-1, 6))):
        cupboard_door(p, -.45 + i * .3, z + H / 2, .3, H, b, c, -D, sd, aj)
    for i in range(3):
        p.lathe([(0, 0), (.032, 0), (.036, .07), (.036, .07), (.033, .07), (.03, .006), (0, .006)], (.10 + i * .09, -.14, z + .018), enamel(("d9d2bd", "7f9aa0", "c9a24a")[i]), n=12, share=f"mug{i}")
        p.tube([(.134 + i * .09, -.14, z + .03), (.157 + i * .09, -.14, z + .04), (.157 + i * .09, -.14, z + .07), (.136 + i * .09, -.14, z + .078)], .004, enamel("d9d2bd"), n=5, share="ear")
    for i in range(6):
        p.lathe([(0, 0), (.05, 0), (.105, .014), (.105, .014), (.05, .006), (0, .006)], (.16, -.15, z + H / 2 + .009 + i * .008), enamel("e2ddcc", rust=0), n=18, share="plate")
    p.solid((L, D, H), (0, -D / 2, z + H / 2))
    p.spot((.42, -.14, z + .02), .08, .25), p.spot((.0, -.15, z + H + .01), .25, .3)
    return p


@prop
def stove():
    p = Prop("", "Old electric stove", 1024, 60, "iron")
    e, k, c = enamel(), plastic("1d1d1f"), chrome()
    W, D, H = .60, .60, .90
    p.box((W, D - .03, H - .07), (0, .015, .07 + (H - .07) / 2), e, bevel=.006, keep=True)
    p.box((W - .05, D - .1, .07), (0, .02, .035), k)
    p.box((W + .01, D, .018), (0, 0, H), e, bevel=.007, seg=2, keep=True)
    for x, y, r in ((-.145, -.14, .098), (.145, -.14, .078), (-.145, .11, .078), (.145, .11, .098)):
        p.lathe([(r + .02, 0), (r + .02, .008), (r + .006, .012), (r + .004, .003), (0, .001)], (x, y, H + .008), c, n=20, share=f"bowl{r}")
        n = 44
        p.tube([(x + (.018 + (r - .018) * t / n) * math.cos(t * 2 * math.pi / 11), y + (.018 + (r - .018) * t / n) * math.sin(t * 2 * math.pi / 11), H + .022) for t in range(n + 1)], .0058, iron("232222", rust=.45), n=5, share=f"coil{r}")
    p.box((W, .07, .24), (0, D / 2 - .035, H + .12), e, bevel=.012, seg=2, keep=True)
    p.box((W - .06, .006, .13), (0, D / 2 - .072, H + .135), plastic("2b2a28", wear=.2), bevel=.002)
    for i in range(6):
        with p.at((-.22 + i * .075 + (.05 if i > 3 else 0), D / 2 - .075, H + .135), (90, 0, 0)):
            p.lathe([(0, 0), (.022, 0), (.020, .018), (.018, .02), (0, .02)], (0, 0, 0), e, n=14, share="dial")
            p.box((.008, .034, .012), (0, 0, .024), e, rot=(0, 0, random.choice((0, 0, 40, 90))), bevel=.002, share="grip")
    y = -D / 2 + .03
    with p.at((0, y, .30), (8, 0, 0)):        # oven door hangs a little open
        p.box((W - .02, .032, .46), (0, -.018, .235), e, bevel=.006, keep=True)
        p.box((W - .2, .004, .20), (0, -.036, .25), glass("15140f"))
        for s in (-1, 1):
            p.cyl(.008, .035, (s * .2, -.034, .415), c, rot=(90, 0, 0), n=8, share="stand")
        p.tube([(-.24, -.066, .415), (.24, -.066, .415)], .010, c, n=8)
    p.box((W - .02, .025, .19), (0, y - .012, .185), e, bevel=.005), p.box((.2, .018, .018), (0, y - .03, .23), c, bevel=.004)
    p.lathe([(0, 0), (.088, 0), (.095, .012), (.095, .11), (.095, .11), (.102, .113), (.102, .118), (.092, .118), (.09, .01), (.09, .01), (0, .008)], (-.145, -.14, H + .028), enamel("3f6a73", wear=.3), n=20)
    for s in (-1, 1):
        p.tube([(-.145 + s * .095, -.165, H + .12), (-.145 + s * .13, -.16, H + .125), (-.145 + s * .13, -.12, H + .125), (-.145 + s * .095, -.115, H + .12)], .006, plastic("1d1d1f"), n=6, share="ear")
    p.solid((W, D, H), (0, 0, H / 2)), p.solid((W, .08, .24), (0, D / 2 - .035, H + .12))
    p.spot((.14, -.1, H + .03), .12)
    return p


@prop
def fridge():
    p = Prop("", "Old round-shouldered fridge", 1024, 80, "iron")
    e, c = enamel("e3dec9", rust=.3, wear=.1), chrome()
    W, D, H = .62, .60, 1.45
    p.box((W, D - .1, H - .08), (0, .05, .08 + (H - .08) / 2), e, bevel=.055, seg=3, keep=True)
    p.box((W - .06, D - .14, .1), (0, .04, .05), plastic("2a2927"))
    door = lambda a, b, img=None: p.box((W, .085, b - a), (0, -D / 2 + .0425, (a + b) / 2), picture(img, "e3dec9", rough=.25, rust=.3) if img else e, bevel=.038, seg=3, keep=True, front=True if img else None, tint=.5)
    door(.115, 1.02, art.fridge_door()), door(1.03, H)
    for z, h in ((.86, .17), (1.10, .13)):
        p.cyl(.012, .03, (-.25, -D / 2, z), c, rot=(90, 0, 0), n=8, share="st"), p.cyl(.012, .03, (-.25, -D / 2, z + (-h if z < 1 else h)), c, rot=(90, 0, 0), n=8, share="st")
        q = z + (-h / 2 if z < 1 else h / 2)
        p.box((.024, .016, h + .05), (-.25, -D / 2 - .035, q), c, bevel=.007, share="handle%s" % h)
    p.box((.14, .006, .03), (.17, -D / 2 - .002, 1.36), c, bevel=.002)
    for z in (.10, 1.025, H - .01):
        p.box((.05, .05, .012), (W / 2 - .05, -D / 2 + .05, z), c, share="hinge")
    for s in (-1, 1):
        p.cyl(.02, .03, (s * .24, -.2, 0), rubber(), n=8, share="foot")
    # bread bin and cereal box left on top
    p.box((.34, .22, .17), (.08, .06, H + .085), enamel("7f9aa0", wear=.3), bevel=.03, seg=2)
    p.box((.17, .004, .07), (.08, -.052, H + .09), picture(art.label("bread", "BREAD", "#7f9aa0", "#ece5cf", 340, 140)), front=True)
    p.box((.19, .06, .27), (-.18, .08, H + .135), picture(art.label("oats", "ROLLED OATS", "#c99a3c", "#5a2a18", 380, 540, 62, "wholegrain"), "c99a3c", rough=.8), rot=(0, 0, 8), front=True)
    p.solid((W, D, H), (0, 0, H / 2))
    p.spot((-.1, -.13, H + .005), .1, .35)
    return p


@prop
def log_burner():
    p = Prop("", "Log burner on a hearth", 2048, 250, "iron")
    i, b = iron(), mat("hearth", "8a4a34", "6f3b2a", rough=.85, bump=.5, dirt=.6, scale=8, tint=.12)
    for r in range(7):
        for q in range(5):
            p.box((.145, .195, .05), (-.465 + r * .155, -.41 + q * .205, .025), b, bevel=.004, share=f"tile{(r * 3 + q) % 9}", tint=random.random())
    p.box((1.09, 1.03, .04), (0, 0, .02), mat("grout", "77716a", rough=1, bump=.4), keep=True)
    W, D, y = .62, .46, .12
    for s in (-1, 1):
        for t in (-1, 1):
            p.tube([(s * .24, y + t * .16, .16), (s * .27, y + t * .19, .05)], .020, i, n=8, share="leg")
    p.box((W, D, .52), (0, y, .42), i, bevel=.012, keep=True), p.box((W + .06, D + .06, .022), (0, y, .69), i, bevel=.006, keep=True)
    f = y - D / 2
    p.box((.46, .028, .36), (0, f - .012, .42), i, bevel=.008)
    p.box((.35, .008, .22), (0, f - .028, .44), glass("120f0c", dirt=.9, dirtc="2a211a"))
    p.tube([(.20, f - .03, .40), (.20, f - .06, .40), (.20, f - .065, .31)], .010, steel(), n=8, smooth=2), p.tube([(.2, f - .065, .33), (.2, f - .065, .24)], .014, varnish("4a2c18", "341e10"), n=8)
    p.tube([(-.10, f - .0, .215), (-.10, f - .05, .215)], .008, steel(), n=6), p.lathe([(0, 0), (.016, .0), (.016, .02), (0, .024)], (-.10, f - .05, .215), steel(), rot=(90, 0, 0), n=8)
    p.tube([(0, y + .06, .70), (0, y + .06, 2.5)], .078, steel(rust=.3, metal=.7, rough=.35), n=18, keep=True, vs=.6)
    for z in (1.15, 1.9):
        p.tube([(0, y + .06, z - .012), (0, y + .06, z + .012)], .083, steel(), n=18, share="join")
    # kettle, poker and a box of split wood
    en = enamel("8c2a22", wear=.3)
    with p.at((-.17, y - .04, .702), (0, 0, -40)):
        p.lathe([(0, 0), (.095, 0), (.105, .02), (.095, .09), (.05, .135), (.04, .14), (.02, .15), (.014, .165), (0, .17)], (0, 0, 0), en, n=20)
        p.tube([(.085, 0, .05), (.14, 0, .09), (.165, 0, .13)], [.02, .014, .010], en, n=8)
        p.tube([(-.07, 0, .12), (-.06, 0, .22), (.0, 0, .245), (.06, 0, .22), (.07, 0, .12)], .006, iron(), n=6, smooth=2)
    wd, br = mat("split", "b08d5e", "8d6a40", grain=.6, rough=.9, bump=.6, dirt=.35), varnish("7a5a38", "5f432a", rough=.8)
    with p.at((.43, -.22, .05), (0, 0, 6)):
        for s in (-1, 1):
            p.box((.30, .016, .22), (0, s * .20, .11), br, bevel=.002, share="cr"), p.box((.016, .40, .22), (s * .14, 0, .11), br, bevel=.002, share="cr2")
        for k in range(9):
            a = random.uniform(0, 90)
            p.slab([(-.045, -.03), (.045, -.035), (.0, .045)], .34, (-.09 + (k % 3) * .09, 0, .06 + k // 3 * .085), wd, rot=(random.uniform(-3, 3), a, random.uniform(-4, 4)), bevel=.003, smooth=False, share=f"split{k % 4}")
    p.tube([(-.42, .30, .05), (-.44, .40, .72)], .006, iron(), n=6), p.tube([(-.44, .40, .72), (-.446, .42, .82)], .012, varnish(), n=8)
    p.solid((1.09, 1.03, .05), (0, 0, .025), pen="wood"), p.solid((W, D + .03, .66), (0, y, .37)), p.solid((.17, .17, 1.8), (0, y + .06, 1.6)), p.solid((.3, .42, .3), (.43, -.22, .2), pen="wood")
    p.floor(-.54, -.51, .54, .51, .051, "tiles_int")
    p.spot((.17, y - .05, .705), .1)
    return p


def bed_blanket(p, L, W, z, m, drop, seed, turn=.55, under=.012):
    """A blanket over a mattress, head at +y."""
    def fn(u, v):
        s = (u - .5) * (W + 2 * drop + .08)
        y = -L / 2 - .03 + (L - turn) * v
        a = abs(s)
        half = W / 2 + .02
        if a < half:
            x, zz = s, z + under + .010 * math.sin(s * 9 + seed + v * 5) + .008 * math.sin(v * 17 + s * 4)
        else:
            d = a - half
            x = math.copysign(half + .02 + .012 * math.sin(v * 22 + seed), s)
            zz = z + under - d
        foot = max(0, .05 - v) / .05
        return (x, y, zz - foot * .05)
    p.grid(fn, 22, 18, m, thick=.014, su=W + 2 * drop, sv=L - turn, keep=True)


@prop
def bunk_bed():
    p = Prop("", "Hut bunks", 2048, 90)
    w = timber("a07c52", "80603c", splash=0, moss=0, rough=.7, dust=.2)
    L, W = 1.96, .84
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.box((.085, .085, 1.72), (sx * W / 2, sy * L / 2, .86), w, bevel=.006, keep=True, share="post")
    tick = cloth("c9c3ae", tile=(art.stripes("tick", ["#cfc8b2", "#cfc8b2", "#cfc8b2", "#5a6f86"]), .07), weave=80)
    for z, bl in ((.34, 0), (1.18, 1)):
        for s in (-1, 1):
            p.box((.035, L, .14), (s * (W / 2 - .01), 0, z), w, bevel=.004, keep=True, share=f"rail{s}")
            p.box((W, .035, .14), (0, s * (L / 2 - .01), z), w, bevel=.004, keep=True, share="end")
        for i in range(9):
            p.box((W - .05, .085, .02), (0, -L / 2 + .14 + i * .212, z + .02), w, share=f"slat{i % 3}")
        p.cushion((W - .06, L - .07, .12), (0, 0, z + .10), tick, puff=.15, cuts=7, lump=.006, keep=True)
        p.cushion((.58, .36, .12), (random.uniform(-.05, .05), L / 2 - .27, z + .205), tick, rot=(6, 0, random.uniform(-9, 9)), puff=.9, lump=.012)
        if bl:
            m = cloth("7a2a26", tile=(art.tartan("red", "#8c2f29", [(.0, .22, "#1f2c24"), (.3, .05, "#d9c26a"), (.5, .22, "#1f2c24"), (.8, .05, "#d9d2bd")]), .42))
            bed_blanket(p, L - .06, W - .08, z + .185, m, .07, 1)
        else:          # sleeping bag thrown open
            sb = mat("sbag", "35563f", "2c4836", rough=.55, bump=.3, dirt=.45, scale=8)
            p.cushion((.66, 1.25, .11), (.02, -.28, z + .205), sb, rot=(0, 0, 4), puff=.5, lump=.02, cuts=8)
            p.grid(lambda u, v: (-.30 + .66 * u, .06 + .46 * v - .1 * u, z + .25 + .035 * math.sin(u * 5) * v + .03 * math.sin(v * 8 + u * 3) - .05 * v), 8, 8, cloth("b06a2c", "98581f"), thick=.02, su=.66, sv=.46)
    for s in (-1, 1):
        p.box((.03, L + .08, .09), (s * (W / 2 + .057), 0, 1.47), w, bevel=.004, share="guard") if s > 0 else None
    for k in range(4):
        p.box((.03, .42, .07), (-W / 2 - .05, -L / 2 + .36, .30 + k * .28), w, bevel=.004, share="rung")
    for y in (-L / 2 + .16, -L / 2 + .56):
        p.box((.035, .07, 1.30), (-W / 2 - .06, y, .65), w, bevel=.004, share="stile", keep=True)
    for z in (.34, 1.18):
        p.solid((W, L, .22), (0, 0, z + .06))
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.solid((.09, .09, 1.72), (sx * W / 2, sy * L / 2, .86))
    p.spot((0, -.3, .60), .25, .5), p.spot((0, -.2, 1.38), .25, .5)
    return p


@prop
def double_bed():
    p = Prop("", "Double bed with crochet blanket", 2048, 80)
    w = varnish("6a3d20", "4a2814")
    L, W = 1.92, 1.38
    p.slab([(-W / 2 - .03, 0), (W / 2 + .03, 0), (W / 2 + .03, .88), (W / 2 - .12, .98), (.25, 1.05), (-.25, 1.05), (-W / 2 + .12, .98), (-W / 2 - .03, .88)], .035, (0, L / 2 + .02, .0), w, bevel=.006, keep=True)
    for s in (-1, 1):
        p.slab([(-.26, -.17), (.26, -.17), (.26, .15), (.1, .19), (-.1, .19), (-.26, .15)], .012, (s * .34, L / 2 - .002, .76), varnish("8a5530", "6a3d20"), bevel=.004, share="panel")
    p.slab([(-W / 2 - .03, 0), (W / 2 + .03, 0), (W / 2 + .03, .46), (.2, .56), (-.2, .56), (-W / 2 - .03, .46)], .035, (0, -L / 2 - .05, 0), w, bevel=.006, keep=True)
    for s in (-1, 1):
        p.box((.025, L + .03, .16), (s * (W / 2 - .01), 0, .30), w, bevel=.003, keep=True, share="rail")
    tick = cloth("cfc8b4", weave=80)
    p.box((W - .05, L - .02, .12), (0, 0, .30), cloth("8a8270"), bevel=.01)
    p.cushion((W - .02, L - .03, .22), (0, 0, .46), tick, puff=.08, cuts=8, lump=.004, round_=.28, keep=True)
    bed_blanket(p, L - .04, W, .575, cloth("cdbf9e", "bfb08e", weave=40), .24, 3, turn=.30)
    bed_blanket(p, L - .04, W, .590, cloth("6a4a30", tile=(art.crochet(), .80), weave=0, bump=.3), .20, 3, turn=.62)
    p.grid(lambda u, v: ((u - .5) * (W + .07), L / 2 - .64 + .30 * v, .618 + .008 * math.sin(u * 15)), 14, 3, cloth("ded7c4", weave=90), thick=.01, su=W, sv=.3)
    for s in (-1, 1):
        p.cushion((.62, .40, .15), (s * .33, L / 2 - .22, .66), cloth("ded7c4", tile=(art.flowers(*ROSE), .5) if s < 0 else None, weave=90), rot=(14, 0, s * 4), puff=.9, lump=.014)
    p.solid((W + .06, L + .1, .60), (0, 0, .30)), p.solid((W + .06, .06, 1.02), (0, L / 2 + .02, .51))
    p.spot((-.3, -.3, .63), .25, .5), p.spot((.35, -.1, .63), .25, .5), p.spot((0, .0, .01), .3, .2, "floor")
    return p


@prop
def bath():
    p = Prop("", "Avocado bath", 1024, 90, "iron")
    e, c = enamel("8f9a63", rust=.16, wear=.08, dirtc="3a3424"), chrome()
    L, W, H = 1.68, .74, .50
    n = 40

    def ring(a, b, z, k=3.2, dx=0.0):
        pts = []
        for i in range(n):
            t = 2 * math.pi * i / n
            ct, st = math.cos(t), math.sin(t)
            pts.append((dx + a * math.copysign(abs(ct) ** (2 / k), ct), b * math.copysign(abs(st) ** (2 / k), st), z))
        return pts
    R = [ring(L / 2, W / 2, .0, 30), ring(L / 2, W / 2, H - .03, 30), ring(L / 2, W / 2, H, 30), ring(L / 2 - .05, W / 2 - .06, H + .008, 7), ring(L / 2 - .085, W / 2 - .085, H - .02, 4.5),
         ring(L / 2 - .15, W / 2 - .12, H - .25, 4, .02), ring(L / 2 - .24, W / 2 - .16, .125, 3.4, .03), ring(L / 2 - .34, W / 2 - .22, .10, 3, .03), ring(.02, .02, .095, 2, .03)]
    run = [0, .5, .53, .62, .67, .9, 1.06, 1.18, 1.6]

    def fn(u, v):
        j = round(v * (len(R) - 1))
        return R[j][round(u * n) % n]
    p.grid(fn, n, len(R) - 1, e, su=3.2, sv=1.6, keep=True)
    p.cyl(.028, .005, (-.52, 0, .100), c, n=14)
    p.cyl(.03, .008, (-L / 2 + .135, 0, .36), c, rot=(0, 78, 0), n=14)
    for s in (-1, 1):
        x, y = -L / 2 + .045, s * .09
        p.lathe([(0, 0), (.022, 0), (.015, .03), (.015, .05), (0, .05)], (x, y, H), c, n=10, share="tap")
        p.tube([(x, y, H + .035), (x + .08, y * .8, H + .05), (x + .11, y * .7, H + .03)], .010, c, n=8, smooth=2, share="spout")
        for r in (0, 90):
            p.box((.06, .011, .011), (x, y, H + .06), c, rot=(0, 0, r + 15), bevel=.003, share="handle")
    p.cushion((.085, .055, .03), (.3, W / 2 - .05, H + .022), mat("soap", "c98a9a", rough=.5, dirt=.3, bump=.05), puff=.2, cuts=2, lump=0)
    ducky = plastic("d9a81e", rough=.35)
    with p.at((.62, W / 2 - .06, H + .01), (0, 0, 50)):
        p.cushion((.085, .06, .045), (0, 0, .024), ducky, puff=.3, cuts=3, lump=0, round_=.5), p.lathe([(0, -.022), (.019, -.012), (.022, .003), (.014, .02), (0, .024)], (-.022, 0, .062), ducky, n=10)
        p.box((.02, .018, .007), (-.047, 0, .058), plastic("c4501c"), bevel=.003)
    p.solid((L, .11, H), (0, W / 2 - .055, H / 2)), p.solid((L, .11, H), (0, -W / 2 + .055, H / 2)), p.solid((.13, W, H), (-L / 2 + .065, 0, H / 2)), p.solid((.13, W, H), (L / 2 - .065, 0, H / 2)), p.solid((L, W, .12), (0, 0, .06))
    p.spot((.1, 0, .125), .18, .4)
    return p


@prop
def toilet():
    p = Prop("", "Toilet", 1024, 30, "iron")
    e, s_ = enamel("e4e1d8", rust=.02, wear=0, dirt=.6, dirtc="6b5a34"), plastic("2b2420", rough=.3)
    p.grid(lambda u, v: (lambda t, j: (([.105, .10, .115, .165, .185, .19, .165, .13, .06, .002][j]) * math.cos(t), -.10 + [.19, .18, .18, .215, .235, .24, .205, .16, .07, .002][j] * math.sin(t) + [.05, .05, .03, .0, 0, 0, 0, .02, .03, .03][j],
                                       [0, .05, .20, .33, .375, .40, .398, .30, .22, .21][j]))(2 * math.pi * u, round(v * 9)), 28, 9, e, su=1.1, sv=1.0, keep=True)
    p.box((.16, .24, .36), (0, .16, .18), e, bevel=.03, seg=2)
    n = 26
    seat = lambda r, z: [(r * .195 * math.cos(2 * math.pi * i / n), -.10 + r * .245 * math.sin(2 * math.pi * i / n), z) for i in range(n)]
    p.tube(seat(.86, .414), .022, s_, n=6, closed=True, keep=True)
    with p.at((0, .148, .43), (-88, 0, 0)):
        p.lathe([(0, 0), (.19, 0), (.20, .008), (.19, .02), (0, .024)], (0, -.225, 0), s_, n=26, squash=(1, 1.2), keep=True)
    p.box((.40, .17, .33), (0, .275, .60), e, bevel=.02, seg=2, keep=True), p.box((.43, .195, .035), (0, .272, .78), e, bevel=.012, seg=2, keep=True)
    p.tube([(-.16, .185, .70), (-.16, .16, .70), (-.10, .155, .69)], .008, chrome(), n=6)
    p.tube([(.17, .30, .45), (.17, .30, .12), (.17, .36, .11)], .008, chrome(), n=6)
    p.cyl(.053, .10, (.09, .27, .797), paper(), n=16), p.cyl(.053, .10, (-.07, .27, .797), paper(), n=16)
    for x in (.09, -.07):
        p.cyl(.02, .002, (x, .27, .8965), mat("core", "6a5238"), n=10, share="core")
    p.solid((.38, .5, .42), (0, -.08, .21)), p.solid((.42, .2, .8), (0, .27, .4))
    p.spot((0, .26, .80), .08, .3)
    return p


def paper():
    return mat("paper", "ddd8c8", "c6bfa8", rough=.9, dirt=.4, bump=.05)


@prop
def vanity():
    p = Prop("", "Bathroom vanity and mirror cabinet", 1024, 45)
    b, e, c = painted("c9a8a0", wear=.3), enamel("d9b3ac", rust=.1), chrome()
    W, D, H = .76, .46, .80
    p.box((W, D - .02, H - .1), (0, .01, .1 + (H - .1) / 2), b, bevel=.003, keep=True), p.box((W - .04, D - .1, .1), (0, .03, .05), painted("2c2a26"))
    cupboard_door(p, -.19, .42, .36, .58, b, c, -D / 2, 1), cupboard_door(p, .19, .42, .36, .58, b, c, -D / 2, -1, 12)
    for q in ((-.28, 0, .22, D + .02), (.28, 0, .22, D + .02), (0, -.1825, .34, .115), (0, .1625, .34, .155)):
        p.box((q[2], q[3], .035), (q[0], q[1] if q[2] > .3 else 0, H + .0175), e, keep=True)
    p.box((W + .02, .012, .035), (0, -D / 2 - .016, H + .0175), e, bevel=.005, keep=True)
    p.lathe([(.252, .034), (.25, .044), (.235, .050), (.222, .048), (.158, .036), (.150, .0), (.12, -.07), (.06, -.105), (0, -.11)], (0, -.02, H), e, n=28, squash=(1, .66), keep=True)
    p.cyl(.02, .004, (0, -.02, H - .109), c, n=12)
    for s in (-1, 1):
        x, y = s * .11, D / 2 - .05
        p.lathe([(0, 0), (.02, 0), (.014, .028), (.014, .045), (0, .045)], (x, y, H + .035), c, n=10, share="tap"), p.tube([(x, y, H + .065), (x * .9, y - .07, H + .08), (x * .85, y - .095, H + .06)], .009, c, n=8, smooth=2, share="spout")
        p.box((.055, .011, .011), (x, y, H + .088), c, rot=(0, 0, 25), bevel=.003, share="handle")
    # mirror cabinet on the wall behind, and the usual bits
    z = 1.28
    p.box((.62, .12, .46), (0, D / 2 - .06, z + .23), painted("d9d5c8", wear=.25), bevel=.004, keep=True)
    for s in (-1, 1):
        p.box((.30, .008, .44), (s * .153, D / 2 - .125, z + .23), mat("mirror", "b4bcbc", rough=.05, metal=.9, dirt=.5, rust=.12, bump=0), bevel=.002, keep=True)
    p.lathe([(0, 0), (.032, 0), (.036, .09), (.036, .09), (.032, .09), (.03, .006), (0, .006)], (.28, .05, H + .036), enamel("7f9aa0"), n=12)
    for k, col in ((-1, "a8352a"), (1, "2a5a8c")):
        p.tube([(.28 + k * .012, .05, H + .045), (.28 + k * .032, .05 + k * .01, H + .185)], .0045, plastic(col), n=5), p.box((.011, .016, .028), (.28 + k * .034, .05 + k * .012, H + .195), plastic("e6e2d6"), rot=(0, k * 8, 0), bevel=.002)
    p.cushion((.08, .05, .026), (-.27, .0, H + .05), mat("soap", "c9b98a", rough=.5, dirt=.3, bump=.05), puff=.2, cuts=2, lump=0)
    p.solid((W, D, H + .03), (0, 0, (H + .03) / 2)), p.solid((.62, .13, .46), (0, D / 2 - .065, z + .23))
    p.spot((-.25, .12, H + .04), .07, .3), p.spot((.0, D / 2 - .06, z + .465), .1, .3)
    return p


@prop
def water_cylinder():
    p = Prop("", "Copper hot water cylinder", 1024, 90, "iron")
    cu = mat("copper", "a5623c", "7d452b", metal=.9, rough=.35, vary=.6, scale=5, dirt=.5, wear=.25, wearc="5f8f7c", bump=.08, dust=.3)
    pipe = mat("cupipe", "9a5a38", "74422b", metal=.9, rough=.4, wear=.2, wearc="5f8f7c", dirt=.4)
    p.box((.62, .62, .12), (0, 0, .06), timber(splash=0, moss=0), bevel=.004, keep=True)
    R = .235
    prof = [(0, .12), (R - .02, .12), (R, .14)]
    for z in (.45, .80, 1.12):
        prof += [(R, z - .015), (R + .007, z), (R, z + .015)]
    prof += [(R, 1.36), (R - .03, 1.42), (R * .55, 1.47), (0, 1.49)]
    p.lathe(prof, (0, 0, 0), cu, n=32, keep=True, vs=.9)
    p.tube([(0, 0, 1.48), (0, 0, 1.75), (.12, .1, 1.85), (.12, .1, 2.4)], .0125, pipe, n=8, smooth=3, vs=.5)
    p.tube([(-R, 0, .22), (-.33, 0, .22), (-.35, .05, .28), (-.35, .18, .5), (-.35, .18, 2.4)], .0125, pipe, n=8, smooth=3, vs=.5)
    p.tube([(-.33, 0, .22), (-.33, -.12, .22), (-.33, -.16, .18), (-.33, -.16, .125)], .011, pipe, n=8, smooth=2)
    p.lathe([(0, 0), (.02, 0), (.02, .02), (.035, .02), (.035, .032), (0, .032)], (-.33, -.10, .235), iron("8c2a22"), n=10)
    p.box((.12, .05, .19), (0, -R - .018, .36), plastic("c9c2ac"), bevel=.006), p.tube([(0, -R - .04, .27), (.05, -R - .05, .16), (.24, -.25, .13), (.29, .1, .2), (.30, .28, .9)], .007, plastic("d5d0c2"), n=6, smooth=3)
    for z in (.62, 1.2):
        p.tube([(R * 1.01 * math.cos(a), R * 1.01 * math.sin(a), z) for a in [i * math.pi / 12 for i in range(24)]], .004, steel(), n=4, closed=True, share="strap")
    # towels airing on the shelf above
    p.box((.9, .5, .022), (0, .05, 1.80), timber(splash=0, moss=0), bevel=.002)
    for i, col in enumerate(("7f9aa0", "c9a24a", "b9785a", "d8cdb2")):
        p.cushion((.36, .30, .055), (-.24, .04, 1.84 + i * .048), cloth(col, weave=35), rot=(0, 0, random.uniform(-4, 4)), puff=.15, cuts=3, round_=.45, lump=.004, share=f"towel{i}")
    p.solid((.62, .62, .12), (0, 0, .06), pen="wood"), p.solid((.46, .46, 1.36), (0, 0, .80)), p.solid((.9, .5, .03), (0, .05, 1.80), pen="wood")
    p.spot((.27, .03, 1.815), .12, .35)
    return p


@prop
def washing_machine():
    p = Prop("", "Top-loading washing machine", 1024, 60, "iron")
    e = enamel("dfdcd0", rust=.3)
    W, D, H = .60, .58, .90
    p.box((W, D, H - .05), (0, 0, .05 + (H - .05) / 2), e, bevel=.014, seg=2, keep=True)
    for x in (-.24, .24):
        for y in (-.22, .22):
            p.cyl(.02, .06, (x, y, 0), rubber(), n=8, share="foot")
    p.box((W, .12, .15), (0, D / 2 - .06, H + .07), e, rot=(0, 0, 0), bevel=.02, seg=2, keep=True)
    p.box((W - .05, .005, .09), (0, D / 2 - .122, H + .085), plastic("3c5a68", wear=.2), bevel=.001)
    for x, r in ((-.2, .022), (-.1, .022), (.18, .034)):
        with p.at((x, D / 2 - .124, H + .085), (90, 0, 0)):
            p.lathe([(0, 0), (r, 0), (r * .92, .02), (0, .022)], (0, 0, 0), plastic("d6d2c4"), n=16)
            p.box((.007, r * 1.7, .01), (0, 0, .026), plastic("d6d2c4"), rot=(0, 0, 30 * x * 10), bevel=.002)
    with p.at((0, D / 2 - .13, H + .004), (-14, 0, 0)):
        p.box((W - .08, .40, .02), (0, -.205, .006), e, bevel=.006, seg=2, keep=True)
    p.box((W - .1, .39, .006), (0, -.045, H), plastic("121212", wear=0))
    p.grid(lambda u, v: (-.20 + .30 * u, -.19 - .11 * v - (.0 if v < .5 else .02), H + .055 - (.0 if v < .6 else (v - .6) * .55) + .008 * math.sin(u * 11)), 9, 8, cloth("2f4a7a", "28406a"), thick=.008, su=.3, sv=.35)
    p.box((.20, .12, .24), (.17, D / 2 - .08, H + .265), picture(art.label("powder", "SUDS", "#2f6a4a", "#f2ead0", 400, 480, 120, "washing powder"), "2f6a4a", rough=.8), rot=(0, 0, 6), front=True)
    p.solid((W, D, H), (0, 0, H / 2)), p.solid((W, .12, .15), (0, D / 2 - .06, H + .07))
    return p


@prop
def laundry_tub():
    p = Prop("", "Double concrete laundry tub", 1024, 150, "iron")
    c, g = concrete(splash=.1, moss=.12), chrome(rust=.45)
    W, D, H, z = 1.14, .54, .86, .46
    t = .05
    for y in (-D / 2 + t / 2, D / 2 - t / 2):
        p.box((W, t, H - z), (0, y, (H + z) / 2), c, bevel=.010, keep=True)
    for x in (-W / 2 + t / 2, 0, W / 2 - t / 2):
        p.box((t, D - .006, H - z - .004), (x, 0, (H + z) / 2 - .003), c, bevel=.008, keep=True)
    p.box((W - .02, D - .02, t), (0, 0, z + t / 2), c, keep=True)
    for s in (-1, 1):
        p.cyl(.025, .004, (s * .27, 0, z + t), iron(), n=12)
        for y in (-.2, .2):
            p.box((.06, .06, z), (s * .48, y, z / 2), painted("8d9a8a", wear=.5), bevel=.004, keep=True, share="leg")
        p.tube([(s * .27, 0, z), (s * .27, 0, .30), (s * .2, .05, .24), (0, .1, .24), (0, .22, .22), (0, .22, 0)], .021, iron("5a5750"), n=8, smooth=2, vs=.5)
        x = s * .13
        p.tube([(x, D / 2 + .02, 1.02), (x, D / 2 - .05, 1.02), (x, D / 2 - .12, 1.02), (x, D / 2 - .135, .97)], .010, g, n=8, smooth=2, share="tap")
        for r in (0, 90):
            p.box((.06, .010, .010), (x, D / 2 - .04, 1.065), g, rot=(0, 0, r + 30), bevel=.002, share="handle")
        p.cyl(.008, .04, (x, D / 2 - .04, 1.025), g, n=6, share="stem")
    p.box((.94, .045, .07), (0, -.2, .18), painted("8d9a8a", wear=.5), bevel=.004)
    wb = timber("a07c52", "80603c", splash=0, moss=0)
    with p.at((-.29, -.04, z + .10), (-16, 0, 0)):        # washboard
        for s in (-1, 1):
            p.box((.03, .022, .56), (s * .15, 0, .28), wb, bevel=.003, share="wb")
        p.box((.30, .020, .10), (0, 0, .49), wb, bevel=.003)
        p.grid(lambda u, v: (-.135 + .27 * u, .006 * math.sin(v * 2 * math.pi * 11) - .004, .08 + .34 * v), 1, 44, steel(rust=.3), thick=.004, su=.27, sv=.4)
    p.lathe([(0, 0), (.10, 0), (.125, .25), (.13, .25), (.13, .25), (.12, .25), (.096, .01), (0, .01)], (.27, 0, z + t + .004), plastic("3f6f9a"), n=18)
    p.solid((W, D, H - z), (0, 0, (H + z) / 2), pen="wood"), p.solid((1.02, .46, z), (0, 0, z / 2), pen="wood")
    p.spot((.45, 0, H + .005), .04, .3), p.spot((0, 0, .02), .2, .4, "floor")
    return p


@prop
def bookcase():
    p = Prop("", "Bookcase", 2048, 60)
    w = varnish("7d4e2a", "5d3619")
    W, D, H = .92, .28, 1.50
    for s in (-1, 1):
        p.box((.022, D, H), (s * (W / 2 - .011), 0, H / 2), w, bevel=.002, keep=True, share="side")
    p.box((W - .04, .008, H - .06), (0, D / 2 - .006, H / 2), w, keep=True), p.box((W - .04, .018, .07), (0, -D / 2 + .02, .035), w)
    zs = [.07, .42, .76, 1.08, H - .02]
    for z in zs:
        p.box((W + (.03 if z > 1.4 else -.04), D + (.02 if z > 1.4 else -.01), .022), (0, 0, z + .011), w, bevel=.002, keep=True)
    pg = mat("pages", "cfc3a2", "bcae8a", rough=.95, dirt=.4, grain=.5, bump=.3)
    k = 0
    for r, z in enumerate(zs[:-1]):
        x = -W / 2 + .035
        gap = zs[r + 1] - z - .022
        end = (W / 2 - .05, .10, W / 2 - .05, .16)[r]
        while x < end:
            t = random.uniform(.018, .045)
            h = gap * random.uniform(.62, .92)
            d = random.uniform(.13, .19)
            lean = 0 if x + .09 < end else 13
            i = (k * 7) % 20
            pic = picture(art.spine(i), ("7b2b24", "24465a", "2d5136", "b59f68", "3a3733")[k % 5], rough=.7, wear=.25, wearc="b8a888")
            with p.at((x + t / 2 + (h * .11 if lean else 0), -D / 2 + .035 + random.uniform(0, .02), z + .022), (0, -lean, 0)):
                p.box((t, d, h), (0, d / 2, h / 2), pic, front=True, share=None)
                p.box((t - .005, d - .006, .004), (0, d / 2 + .002, h), pg, share=f"pages{k % 4}")
            x += t + .0015 + (.02 if lean else 0)
            k += 1
    # lying books, a paua shell, a framed photo, a spare radio
    for j in range(3):
        p.box((.21, .15, .032), (.30, -.01, .42 + .022 + .016 + j * .033), picture(art.spine(j + 3), "24465a", rough=.7), rot=(0, 0, random.uniform(-8, 8)))
    sh = mat("paua", "3f7f86", "6a4f93", rough=.12, vary=.9, scale=14, metal=.5, dirt=.3, bump=.3)
    p.lathe([(0, 0), (.03, .004), (.06, .02), (.072, .042), (.072, .042), (.066, .044), (.05, .024), (0, .010)], (.29, -.01, .42 + .022 + .10), sh, n=18, squash=(1.1, .8), rot=(0, 0, 20))
    p.box((.17, .012, .13), (.30, .0, 1.08 + .022 + .072), picture(art.landscape("coast"), "3a2a1c"), rot=(-10, 0, -8), front=True)
    with p.at((.18, 0, H + .002), (0, 0, -6)):
        p.box((.34, .11, .20), (0, 0, .10), varnish("6a3d20", "4a2814", rough=.3), bevel=.02, seg=2)
        p.box((.18, .006, .14), (-.06, -.056, .10), cloth("b09a68", weave=30)), p.box((.09, .006, .05), (.10, -.056, .14), picture(art.label("dial", "AM  6 8 10 14", "#e8d9a4", "#3a2a18", 300, 160, 40)), front=True)
        for x in (.08, .125):
            p.cyl(.014, .016, (x, -.055, .065), plastic("d9cfb4"), rot=(90, 0, 0), n=12, share="knob")
        p.tube([(.15, .03, .2), (.20, .03, .55)], .002, chrome(), n=4)
    p.solid((W, D, H), (0, 0, H / 2))
    p.spot((.3, -.02, 1.11), .08, .2), p.spot((-.25, 0, H + .01), .12, .35)
    return p


def dresser(p, W, D, H, rows, w, knob, legs=.12):
    p.box((W, D, H - legs), (0, 0, legs + (H - legs) / 2), w, bevel=.004, keep=True)
    p.box((W + .03, D + .02, .022), (0, -.005, H + .008), w, bevel=.005, keep=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.cyl(.014, legs + .02, (sx * (W / 2 - .06), sy * (D / 2 - .06), 0), w, r2=.022, n=8, share="leg")
    h = (H - legs - .03) / rows
    for r in range(rows):
        cols = 2 if r == rows - 1 else 1
        for c in range(cols):
            ww = (W - .03) / cols
            x = (c - (cols - 1) / 2) * ww
            o = random.choice((0, 0, .012, .05))
            z = legs + .015 + h * (r + .5)
            p.box((ww - .008, .02 + o, h - .008), (x, -D / 2 - .008 - o / 2, z), w, bevel=.004, keep=True)
            for s in ((-1, 1) if cols == 1 else (0,)):
                p.lathe([(0, 0), (.007, 0), (.007, .012), (.017, .018), (.018, .026), (0, .031)], (x + s * ww * .28, -D / 2 - .018 - o, z), knob, rot=(90, 0, 0), n=10, share="knob")
    p.solid((W, D + .03, H + .01), (0, 0, H / 2))


@prop
def drawers():
    p = Prop("", "Chest of drawers", 1024, 50)
    dresser(p, .84, .44, .98, 4, painted("d3c7a6", wear=.5, wearc="6a4a30"), varnish("4a2c18", "341e10"))
    lace = cloth("ddd5bf", weave=40, dirt=.35)
    p.lathe([(0, 0), (.20, 0), (.20, .003), (0, .003)], (-.10, 0, 1.0), lace, n=20, squash=(1, .8))
    p.box((.17, .012, .22), (-.20, .08, 1.11), picture(art.landscape("paddock"), "6a4a2a"), rot=(-12, 0, 14), front=True)
    br = mat("brass", "a58a4a", "7f6a38", metal=.9, rough=.3, dirt=.5)
    p.lathe([(0, 0), (.06, 0), (.062, .012), (.02, .03), (.014, .10), (.018, .13), (0, .13)], (.24, .03, 1.0), br, n=16)
    p.lathe([(.055, 0), (.10, 0), (.10, .0), (.065, .15), (.062, .15), (.096, .003)], (.24, .03, 1.15), cloth("c9b27a", tile=(art.flowers(*ROSE), .4), weave=60, dirt=.35), n=20)
    p.spot((.02, -.05, 1.005), .1, .4)
    return p


@prop
def sideboard():
    p = Prop("", "Sideboard with record player", 2048, 70)
    w, c = varnish("8a5530", "6a3d20"), chrome()
    W, D, H = 1.5, .44, .74
    p.box((W, D, H - .18), (0, 0, .18 + (H - .18) / 2), w, bevel=.005, keep=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.tube([(sx * .62, sy * .15, .19), (sx * .68, sy * .18, 0)], [.022, .012], w, n=8, share="leg")
    for i, x in enumerate((-.5, .5)):
        for s in (-1, 1):
            p.box((.238, .016, H - .23), (x + s * .1205, -D / 2 - .007, .18 + (H - .18) / 2), w, bevel=.003, share=f"door{i}{s}")
            p.tube([(x + s * .02, -D / 2 - .014, .50), (x + s * .02, -D / 2 - .034, .50), (x + s * .02, -D / 2 - .034, .40), (x + s * .02, -D / 2 - .014, .40)], .005, c, n=6, share="pull")
    for r in range(3):
        o = (.0, .03, 0)[r]
        p.box((.494, .016 + o, .166), (0, -D / 2 - .007 - o / 2, .18 + .10 + r * .174), w, bevel=.003, share=f"dr{r}")
        p.box((.16, .012, .012), (0, -D / 2 - .02 - o, .18 + .14 + r * .174), c, bevel=.003, share="bar")
    # record player, lid up, and a stack of records
    with p.at((-.42, 0, H), (0, 0, 2)):
        b = cloth("3f5a63", "36505a", weave=50)
        p.box((.40, .34, .11), (0, 0, .055), b, bevel=.008), p.box((.40, .09, .30), (0, .21, .24), b, rot=(-14, 0, 0), bevel=.008)
        p.cyl(.145, .008, (-.04, 0, .111), rubber("2a2a2a"), n=28)
        p.cyl(.142, .003, (-.04, 0, .1195), mat("vinylrec", "0f0f10", rough=.15, dirt=.3, dust=.5), n=28), p.cyl(.05, .001, (-.04, 0, .1226), plastic("b0402a"), n=18), p.cyl(.004, .012, (-.04, 0, .12), c, n=6)
        p.tube([(.155, .10, .112), (.155, .10, .145), (.15, .08, .147), (.08, -.06, .135)], .005, c, n=6), p.box((.018, .035, .012), (.075, -.07, .132), plastic("d9cfb4"), rot=(0, 0, 25), bevel=.002)
        for x in (.14, .175):
            p.cyl(.012, .012, (x, -.13, .11), plastic("d9cfb4"), n=10, share="kn")
    for i in range(9):
        p.box((.31, .004, .31), (.02 + i * .0075, .02, H + .155), picture(art.landscape(("lake", "coast", "paddock")[i % 3]), ("7b2b24", "c9a24a", "24465a", "d9d2bf", "2d5136")[i % 5], rough=.7), rot=(-4 - i * .5, 0, -90), front=True, share=f"lp{i % 3}")
    p.lathe([(0, 0), (.05, 0), (.075, .05), (.06, .12), (.03, .17), (.04, .21), (.035, .21), (.026, .17), (0, .16)], (.50, .05, H), enamel("a86a2c", rust=0, wear=.05), n=20)
    for k in range(7):
        a = k * .9
        p.tube([(.50, .05, H + .17), (.50 + .05 * math.cos(a), .05 + .05 * math.sin(a), H + .34), (.50 + .15 * math.cos(a), .05 + .10 * math.sin(a), H + .50 - .01 * k)], [.002, .002, .010], mat("toetoe", "b8a67c", "94835a", rough=1, dirt=.2), n=5, share="toe")
    p.solid((W, D, H - .15), (0, 0, .45))
    p.spot((.22, -.02, H + .005), .1, .4)
    return p


@prop
def wardrobe():
    p = Prop("", "Wardrobe", 1024, 90)
    w, c = varnish("6f4323", "4f2c14"), mat("brass", "a58a4a", "7f6a38", metal=.9, rough=.3, dirt=.5)
    W, D, H = 1.12, .55, 1.84
    for s in (-1, 1):
        p.box((.022, D, H - .08), (s * (W / 2 - .011), 0, .08 + (H - .08) / 2), w, bevel=.002, keep=True, share="side")
    p.box((W, .01, H - .1), (0, D / 2 - .006, H / 2 + .04), w, keep=True), p.box((W + .05, D + .04, .03), (0, -.01, H), w, bevel=.008, keep=True), p.box((W - .03, D - .02, .02), (0, 0, .16), w, keep=True)
    p.box((W - .01, .03, .10), (0, -D / 2 + .025, .09), w, bevel=.003), p.box((W - .04, D - .04, .018), (0, 0, 1.55), w)
    p.tube([(-W / 2 + .02, 0, 1.46), (W / 2 - .02, 0, 1.46)], .013, steel(), n=8)
    for s, aj in ((-1, 0), (1, 62)):
        with p.at((s * (W / 2 - .002), -D / 2, .17), (0, 0, s * aj)):
            ww = W / 2 - .004
            p.box((ww, .020, H - .20), (-s * ww / 2, -.010, (H - .20) / 2), w, bevel=.003, keep=True)
            p.box((ww - .14, .008, H - .48), (-s * ww / 2, -.022, (H - .20) / 2), varnish("85532d", "653a1c"), bevel=.003)
            p.lathe([(0, 0), (.007, 0), (.007, .014), (.016, .02), (0, .032)], (-s * (ww - .035), -.02, .80), c, rot=(90, 0, 0), n=10)
    tw = [cloth("3d4a33", tile=(art.tartan("swanni", "#3f5638", [(.0, .5, "#1c201c"), (.72, .06, "#8a3a2a")]), .18)), cloth("2c3440", "252c36"), cloth("8a7a5a", "776849"), cloth("7a2a26", tile=(art.tartan("red", "#8c2f29", [(.0, .22, "#1f2c24"), (.3, .05, "#d9c26a"), (.5, .22, "#1f2c24"), (.8, .05, "#d9d2bd")]), .22))]
    for i, m in enumerate(tw):
        x = .06 + i * .11
        ln = (.95, .85, 1.1, .8)[i]
        p.tube([(x, 0, 1.475), (x, 0, 1.44), (x, 0, 1.42)], .003, steel(), n=4)
        p.grid(lambda u, v, x=x, ln=ln, i=i: (lambda a, hw, q: (x + q * .045 * (1 - .3 * v) * (1 + .25 * math.sin(a * 5 + i)) * (1 if v < .98 else .2), hw * math.cos(a), 1.42 - ln * (1 - v) - .09 * abs(math.cos(a)) ** 1.5 * (v > .9)))(-2 * math.pi * u, (.21 if v < .93 else .21 - (v - .93) * 2.2), math.sin(-2 * math.pi * u)), 18, 12, m, su=.5, sv=ln, keep=False)
    p.box((.40, .30, .20), (-.24, 0, 1.665), cloth("6a5234", "594328", weave=40), bevel=.015), p.box((.30, .28, .11), (.25, 0, 1.62), plastic("8f5f38", rough=.9), bevel=.004)
    for s in (-1, 1):
        p.solid((.03, D, H), (s * (W / 2 - .01), 0, H / 2))
    p.solid((W, .03, H), (0, D / 2 - .01, H / 2)), p.solid((W, D, .17), (0, 0, .085)), p.solid((W, D, .05), (0, 0, H)), p.solid((W / 2, .03, H - .2), (-W / 4, -D / 2 - .01, H / 2)), p.solid((W, D, .03), (0, 0, 1.55))
    p.spot((.2, 0, .175), .18, .4), p.spot((0, 0, H + .02), .25, .4)
    return p


@prop
def tv_old():
    p = Prop("", "Old television on a stand", 1024, 40)
    w, k = varnish("6a3d20", "4a2814"), plastic("242322")
    p.box((.84, .44, .025), (0, 0, .50), w, bevel=.004, keep=True), p.box((.80, .42, .02), (0, 0, .20), w, bevel=.003, keep=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.tube([(sx * .36, sy * .17, .49), (sx * .39, sy * .19, 0)], [.022, .013], w, n=8, keep=True, share="leg")
    z = .5125
    p.box((.72, .20, .54), (0, -.07, z + .29), w, bevel=.014, seg=2, keep=True), p.box((.56, .20, .42), (0, .12, z + .28), k, bevel=.05, seg=2, keep=True)
    p.box((.52, .014, .46), (-.08, -.168, z + .29), k, bevel=.006)
    gl = mat("tube", "2b3532", "353f3b", rough=.07, dirt=.35, dust=.0, bump=0, metal=.15)
    p.grid(lambda u, v: (-.08 + (u - .5) * .46, -.176 - .022 * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2), z + .29 + (v - .5) * .385), 10, 8, gl, su=.46, sv=.385, keep=True)
    p.box((.13, .008, .46), (.265, -.172, z + .29), steel(rust=.05, rough=.35), bevel=.002)
    for zz in (.43, .33):
        with p.at((.265, -.176, z + zz), (90, 0, 0)):
            p.lathe([(0, 0), (.032, 0), (.029, .024), (0, .026)], (0, 0, 0), k, n=18, share="tune"), p.box((.008, .058, .012), (0, 0, .028), chrome(), bevel=.002, share="tg")
    for i in range(7):
        p.box((.10, .005, .006), (.265, -.178, z + .09 + i * .018), k, share="slot")
    p.lathe([(0, 0), (.055, 0), (.05, .02), (.02, .035), (0, .036)], (.05, -.03, z + .56), k, n=14)
    for s in (-1, 1):
        p.tube([(.05, -.03, z + .59), (.05 + s * .26, -.03, z + .59 + .42)], .003, chrome(), n=5)
    p.box((.36, .26, .07), (-.10, 0, .245), k, bevel=.006), p.box((.19, .004, .03), (-.12, -.132, .25), glass("101a14"))
    for i in range(4):
        p.box((.19, .105, .026), (.27, -.01, .223 + i * .027), picture(art.label(f"tape{i}", ("RUGBY 87", "Footrot", "Xmas 91", "Goodnight")[i].replace("Footrot", "Dog trials"), "#e9e2cb", "#1f1f1f", 400, 60, 40), "1a1a1a"), rot=(0, 0, random.uniform(-6, 6)), front=True)
    p.solid((.84, .44, .52), (0, 0, .26)), p.solid((.72, .42, .56), (0, .02, z + .29), pen="plastic")
    return p


@prop
def heater():
    p = Prop("", "Two-bar heater", 512, 6, "iron")
    e, c = enamel("b59a5c", rust=.3), chrome()
    p.box((.56, .14, .05), (0, .01, .045), e, bevel=.012, keep=True)
    for s in (-1, 1):
        p.box((.035, .15, .34), (s * .27, .01, .20), e, bevel=.012, keep=True, share="end"), p.cyl(.014, .025, (s * .24, -.03, 0), rubber(), n=8, share="f"), p.cyl(.014, .025, (s * .24, .05, 0), rubber(), n=8, share="f")
    p.grid(lambda u, v: (-.25 + .5 * u, .07 - .0 - .075 * (2 * v - 1) ** 2 * 1.3, .08 + .27 * v), 2, 10, mat("refl", "b9b8b0", metal=1, rough=.15, rust=.2, dirt=.4), thick=.004, su=.5, sv=.36, keep=True)
    for z in (.16, .27):
        p.tube([(-.25, .01, z), (.25, .01, z)], .011, mat("elem", "c9c0aa", "8a6a4a", rough=.9, bump=.6, scale=40), n=8, share="bar")
    for i in range(14):
        p.tube([(-.24 + i * .037, -.058, .075), (-.24 + i * .037, -.066, .21), (-.24 + i * .037, -.05, .355)], .0018, c, n=4, share="guard")
    for z in (.08, .17, .26, .35):
        p.tube([(-.25, -.062, z), (.25, -.062, z)], .0018, c, n=4, share="guardh")
    p.tube([(.27, .09, .06), (.30, .22, .01), (.15, .32, .006), (-.1, .26, .006), (-.3, .34, .006)], .004, plastic("3a2a20"), n=5, smooth=4)
    p.solid((.58, .16, .38), (0, .01, .19))
    return p


@prop
def bench_clutter():
    """Stands on a bench or table."""
    p = Prop("", "Kitchen bench bits", 1024, 6, "iron")
    c, k = chrome(), plastic("1f1e1d")
    with p.at((-.36, .02, 0), (0, 0, 24)):         # electric jug
        p.lathe([(0, 0), (.072, 0), (.08, .01), (.076, .14), (.062, .185), (.058, .19), (.045, .20), (.012, .205), (.012, .22), (0, .222)], (0, 0, 0), c, n=22)
        p.tube([(.07, 0, .13), (.095, 0, .165), (.10, 0, .18)], [.016, .012, .010], c, n=8), p.tube([(-.072, 0, .05), (-.125, 0, .06), (-.125, 0, .17), (-.06, 0, .185)], .010, k, n=8, smooth=3)
    with p.at((-.12, .03, 0), (0, 0, -8)):         # toaster
        p.box((.27, .15, .17), (0, 0, .10), c, bevel=.03, seg=3), p.box((.28, .16, .025), (0, 0, .015), k, bevel=.006)
        for y in (-.03, .03):
            p.box((.19, .022, .004), (0, y, .184), plastic("0c0b0a", wear=0), share="slot")
        p.box((.012, .03, .018), (-.145, 0, .13), k, bevel=.003)
        br = mat("toast", "a8713a", "7a4a22", rough=1, bump=.7, scale=20, dirt=.2)
        p.slab([(-.05, 0), (.05, 0), (.055, .07), (.0, .085), (-.055, .07)], .014, (.02, -.03, .145), br, bevel=.003)
    for i, (t, h) in enumerate((("FLOUR", .17), ("SUGAR", .145), ("TEA", .12))):
        m = enamel("c4622c", rust=.15, wear=.2)
        r = .058 - i * .007
        x = .11 + i * .125
        p.lathe([(0, 0), (r, 0), (r, h), (r, h), (r + .003, h), (r + .003, h + .018), (r - .006, h + .024), (0, h + .026)], (x, .05, 0), m, n=18, share=f"tin{i}")
        p.lathe([(0, 0), (.006, 0), (.011, .012), (0, .02)], (x, .05, h + .025), k, n=8, share="nob")
        p.grid(lambda u, v, r=r, x=x, h=h: (x + (r + .0012) * math.sin((u - .5) * 1.7), .05 - (r + .0012) * math.cos((u - .5) * 1.7), h * (.3 + .4 * v)), 6, 1, picture(art.label(t, t, "#efe3c4", "#5a2a18", 360, 220, 70)), su=.1, sv=.06, front=True)
    jar = mat("yeast", "2a1408", "1a0c05", rough=.12, dirt=.25)
    p.lathe([(0, 0), (.028, 0), (.034, .01), (.034, .045), (.026, .055), (.026, .055), (.030, .055), (.030, .072), (0, .073)], (.05, -.09, 0), jar, n=14)
    p.lathe([(0, 0), (.032, 0), (.037, .08), (.037, .08), (.034, .08), (.03, .006), (0, .006)], (.20, -.10, 0), enamel("7f9aa0", rust=0), n=14), p.tube([(.235, -.10, .02), (.26, -.10, .03), (.26, -.10, .055), (.237, -.10, .065)], .0045, enamel("7f9aa0", rust=0), n=5)
    p.solid((.95, .28, .2), (0, 0, .10))
    return p


# --- on the wall ---------------------------------------------------------------------------------
def frame(title, img, w, h, mat_, z=1.5, tex=512, t=.035):
    p = Prop("", title, tex, 2, ground=False)
    p.box((w, .008, h), (0, -.008, z), picture(img, rough=.4, dirt=.3), front=True, keep=True, tint=.5)
    for s in (-1, 1):
        p.box((w + 2 * t, .024, t), (0, -.013, z + s * (h + t) / 2), mat_, bevel=.005, share="h", keep=True), p.box((t, .024, h), (s * (w + t) / 2, -.013, z), mat_, bevel=.005, share="v", keep=True)
    p.solid((w + 2 * t, .03, h + 2 * t), (0, -.015, z))
    return p


@prop
def picture_lake():
    return frame("Painting: lake and lupins", art.landscape("lake"), .74, .49, mat("gilt", "a58a4a", "7a6230", rough=.4, metal=.5, wear=.3, wearc="5a3a24", dirt=.6, bump=.4, scale=20), tex=1024)


@prop
def picture_coast():
    return frame("Painting: pohutukawa coast", art.landscape("coast"), .60, .40, varnish("4a2c18", "341e10"))


@prop
def picture_paddock():
    return frame("Painting: sheep paddock", art.landscape("paddock"), .48, .32, painted("d8d0b8"), t=.03)


@prop
def flying_ducks():
    p = Prop("", "Three flying ducks", 512, 2, ground=False)
    gl = lambda c, c2: mat("glaze" + c, c, c2, rough=.12, vary=.6, dirt=.4, bump=.05, dust=.2, scale=12)
    bod, hd, br, wi, bk = gl("8a6a48", "6a4e34"), gl("1f5a3c", "174a30"), gl("7a3a22", "642c18"), gl("6f7f8c", "4f5f6c"), gl("d09a2a", "b9851f")
    for i, (x, z, s) in enumerate(((-.42, 1.48, 1.0), (.02, 1.62, .8), (.38, 1.74, .62))):
        with p.at((x, -.02, z), (0, 14, 0), s):
            p.cushion((.24, .05, .075), (0, 0, 0), bod, puff=.5, cuts=4, round_=.5, lump=0, share="body", keep=True), p.cushion((.10, .052, .078), (-.085, -.002, 0), br, puff=.5, cuts=3, round_=.5, lump=0, share="breast")
            p.tube([(-.11, 0, .01), (-.155, 0, .03), (-.185, 0, .035)], [.024, .018, .020], hd, n=8, share="neck"), p.cushion((.055, .038, .042), (-.20, -.002, .036), hd, puff=.3, cuts=3, round_=.5, lump=0, share="head")
            p.box((.04, .018, .009), (-.240, -.002, .030), bk, bevel=.004, share="bill"), p.lathe([(.0205, -.004), (.0225, 0), (.0205, .004)], (-.140, 0, .024), gl("e6e0d0", "d9d2c0"), rot=(0, 68, 0), n=10, share="ring")
            for a, l in ((58, 1.0), (118, .8)):
                p.slab([(0, -.03), (.13 * l, -.028), (.20 * l, .0), (.13 * l, .022), (.02, .035)], .014, (-.01, -.018 if a < 90 else .004, .02), wi, rot=(0, -a, 0), bevel=.004, share=f"wing{a}", keep=True)
            p.slab([(0, -.02), (.07, -.03), (.08, .0), (.07, .022), (0, .018)], .012, (.11, 0, 0), bod, bevel=.003, share="tail")
    p.solid((.30, .05, .30), (-.42, -.02, 1.5)), p.solid((.25, .05, .25), (.02, -.02, 1.64)), p.solid((.2, .05, .2), (.38, -.02, 1.75))
    return p


@prop
def wall_clock():
    p = Prop("", "Kitchen clock", 512, 2, "plastic", ground=False)
    with p.at((0, 0, 1.85), (90, 0, 0)):
        p.lathe([(0, 0), (.15, 0), (.155, .01), (.15, .04), (.138, .045), (.135, .030), (.135, .030), (0, .030)], (0, 0, 0), plastic("c4622c"), n=28, keep=True)
    p.slab([(.135 * math.cos(i * math.pi / 14), .135 * math.sin(i * math.pi / 14)) for i in range(28)], .004, (0, -.033, 1.85), picture(art.clock()), front=True, keep=True, tint=.5)
    p.solid((.3, .05, .3), (0, -.025, 1.85))
    return p


@prop
def wall_calendar():
    p = Prop("", "Farm supplies calendar", 512, 1, "plastic", ground=False)
    p.grid(lambda u, v: ((u - .5) * .30, -.004 - .018 * (1 - v) ** 3 * (.4 + u), 1.35 + .45 * v), 6, 10, picture(art.calendar(), rough=.7), thick=.003, su=.3, sv=.45, front=True, keep=True)
    p.tube([(0, -.002, 1.84), (0, -.014, 1.845)], .003, steel(), n=5), p.tube([(-.06, -.006, 1.80), (0, -.008, 1.843), (.06, -.006, 1.80)], .001, steel(), n=3)
    p.solid((.3, .02, .45), (0, -.01, 1.57))
    return p


@prop
def antlers():
    p = Prop("", "Mounted deer antlers", 1024, 5, ground=False)
    w, b = varnish("4a2c18", "341e10"), mat("antler", "9a8460", "6a5236", rough=.6, bump=.6, scale=16, dirt=.5, grain=.5)
    out = [(0, -.17), (.09, -.10), (.115, .02), (.08, .10), (0, .12), (-.08, .10), (-.115, .02), (-.09, -.10)]
    p.slab(out, .024, (0, -.012, 1.75), w, bevel=.006, keep=True)
    p.cushion((.10, .06, .12), (0, -.045, 1.77), mat("skull", "cbbf9f", "ab9c78", rough=.8, bump=.4, dirt=.5), puff=.3, cuts=3, round_=.45, lump=.004)
    for s in (-1, 1):
        beam = [(s * .035, -.06, 1.80), (s * .11, -.10, 1.90), (s * .24, -.16, 2.02), (s * .33, -.17, 2.18), (s * .33, -.13, 2.36), (s * .27, -.10, 2.50)]
        p.tube(beam, [.022] + [x for x in [.0215, .021, .0205, .020, .0195, .019, .0185, .018, .0175, .017, .0165, .016, .015, .0135, .012, .010, .008, .006, .004, .002]], b, n=8, smooth=3, keep=True) if False else \
            p.tube(beam, .016, b, n=8, smooth=3, keep=True)
        for a, c_, d in (((.06, -.07, 1.83), (.07, -.19, 1.85), (.05, -.27, 1.96)), ((.15, -.12, 1.94), (.17, -.25, 1.98), (.15, -.31, 2.08)), ((.315, -.17, 2.14), (.34, -.27, 2.20), (.32, -.32, 2.30)), ((.33, -.14, 2.34), (.41, -.15, 2.43), (.43, -.14, 2.52)), ((.29, -.11, 2.46), (.24, -.17, 2.54), (.22, -.18, 2.62))):
            p.tube([(s * a[0], a[1], a[2]), (s * c_[0], c_[1], c_[2]), (s * d[0], d[1], d[2])], [.013, .009, .002], b, n=6)
    p.box((.12, .003, .03), (0, -.025, 1.63), mat("brass", "a58a4a", "7f6a38", metal=.9, rough=.3, dirt=.5))
    p.solid((.24, .1, .3), (0, -.05, 1.74)), p.solid((.8, .25, .7), (0, -.16, 2.2), pen="wood")
    return p


@prop
def dart_board():
    p = Prop("", "Dartboard", 1024, 5, ground=False)
    p.box((.56, .02, .62), (0, -.011, 1.73), mat("cork", "8f6a42", "75532f", rough=1, bump=.8, scale=30, dirt=.4), bevel=.003, keep=True)
    with p.at((0, -.02, 1.73), (90, 0, 0)):
        p.lathe([(0, 0), (.225, 0), (.225, .03), (.225, .03), (0, .03)], (0, 0, 0), plastic("171615"), n=32, keep=True)
    p.slab([(.222 * math.cos(i * math.pi / 16), .222 * math.sin(i * math.pi / 16)) for i in range(32)], .004, (0, -.051, 1.73), picture(art.dartboard(), "171615", rough=.95), front=True, keep=True, tint=.5)
    for x, z, c in ((.03, 1.80, "a8352a"), (-.05, 1.70, "a8352a"), (.09, 1.76, "2a5a8c")):
        p.tube([(x, -.053, z), (x + .004, -.085, z + .006), (x + .006, -.11, z + .01), (x + .01, -.16, z + .02)], [.001, .004, .0035, .002], mat("brass", "a58a4a", "7f6a38", metal=.9, rough=.3, dirt=.5), n=6)
        for r in (0, 90):
            p.box((.028, .032, .0015), (x + .011, -.165, z + .021), plastic(c), rot=(0, r, 0), share="flight" + c)
    p.solid((.56, .06, .62), (0, -.03, 1.73))
    return p


@prop
def coat_hooks():
    p = Prop("", "Coat hooks with a bush shirt and raincoat", 1024, 6, ground=False)
    w, h = varnish("6a3d20", "4a2814"), iron()
    p.box((.95, .022, .11), (0, -.011, 1.72), w, bevel=.004, keep=True)
    xs = (-.36, -.12, .12, .36)
    for x in xs:
        p.tube([(x, -.02, 1.75), (x, -.07, 1.74), (x, -.09, 1.78)], .006, h, n=6, smooth=2, share="hook"), p.tube([(x, -.02, 1.71), (x, -.05, 1.69), (x, -.06, 1.715)], .005, h, n=6, share="hook2")
    sw = cloth("3d4a33", tile=(art.tartan("swanni", "#3f5638", [(.0, .5, "#1c201c"), (.72, .06, "#8a3a2a")]), .16), weave=35)
    rc = mat("raincoat", "b8912a", "a37f22", rough=.3, dirt=.5, wear=.2, wearc="7a6a42", bump=.25, scale=10)

    def coat(x, m, ln, hw, seed):
        def body(u, v):
            a = math.pi * (1 - u)           # front half only, its back lies on the wall
            t = 1 - v
            wd = .05 + (hw - .05) * min(1, t / .18) ** .6 + .02 * t
            dp = .05 + .065 * min(1, t / .2)
            fold = 1 + .16 * math.sin(a * 6 + seed + t * 2) * t + .07 * math.sin(a * 13 + seed * 2) * t
            return (x + wd * math.cos(a) * (1 + .03 * math.sin(t * 6 + seed)), -.02 - dp * math.sin(a) * fold, 1.74 - ln * t - .03 * abs(math.cos(a)) * (t < .2))
        p.grid(body, 22, 14, m, thick=.006, su=.9, sv=ln, keep=True)
        for s in (-1, 1):
            p.tube([(x + s * hw * .35, -.055, 1.665), (x + s * hw * .78, -.055, 1.60), (x + s * (hw + .03), -.055, 1.42), (x + s * (hw + .045), -.06, 1.22), (x + s * (hw + .04), -.065, 1.06)], [.035, .056, .058, .05, .046], m, n=10, keep=True)
        p.cushion((.20, .08, .17), (x, -.075, 1.66), m, rot=(24, 0, 0), puff=.5, cuts=4, round_=.5, lump=.008)
        return body
    coat(-.25, sw, .86, .17, .5), coat(.25, rc, 1.02, .18, 2.1)
    for z in (1.50, 1.42, 1.34):
        p.tube([(-.25 - .012, -.139, z), (-.25 + .012, -.139, z - .002)], .004, plastic("2a1f16"), n=5, share="toggle")
    hat = cloth("6a5a3c", "55472e", weave=50)
    p.lathe([(.0, .0), (.085, .0), (.095, -.03), (.10, -.075), (.16, -.115), (.158, -.118), (.095, -.085), (.088, -.03), (0, -.008)], (.0, -.10, 1.83), hat, rot=(38, 0, 0), n=20)
    p.solid((.95, .17, .95), (0, -.085, 1.30), pen="plastic")
    return p


# --- on the floor -----------------------------------------------------------------------------------
@prop
def gumboots():
    p = Prop("", "Gumboots and jandals on a mat", 1024, 4, "plastic")
    mt = mat("coir", "7a5f3a", "5f4828", rough=1, bump=1, scale=40, dirt=.6, dust=.3)
    p.box((.78, .46, .016), (0, 0, .008), mt, bevel=.004, keep=True)

    def boot(x, y, yaw, c, s=1.0, lie=False, sole="3a2f28"):
        m = rubber(c, rough=.35, splash=.55, dust=.25, moss=0)
        rings = []
        # heel to toe foot, then up the leg
        for z, cx, rx, ry in ((.0, -.045, .155, .050), (.02, -.045, .158, .052), (.045, -.043, .152, .052), (.075, -.030, .130, .050), (.105, -.008, .092, .048), (.14, .012, .066, .050), (.20, .015, .062, .054), (.28, .018, .067, .060), (.345, .018, .070, .064), (.35, .018, .073, .067), (.36, .018, .073, .067)):
            rings.append([(cx - rx * math.cos(t) * (1 if math.cos(t) > 0 else .85 if z < .1 else 1), ry * math.sin(t) * (1 if z > .09 else 1 + .12 * math.cos(t)), z) for t in [2 * math.pi * i / 18 for i in range(18)]])
        with p.at((x, y, .017 if not lie else .075), (0, 0, yaw), s):
            with p.at((0, 0, 0), (90, 0, 0) if lie else (0, 0, 0)):
                p.grid(lambda u, v: rings[round(v * 10)][round(u * 18) % 18], 18, 10, m, thick=.005, su=.55, sv=.5, keep=True, share="boot" + c)
                p.slab([(a[0] * 1.03, a[1] * 1.05) for a in rings[0]], .018, (0, 0, .004), rubber(sole), rot=(-90, 0, 0), share="sole")
    boot(-.27, .05, -98, "2a2c2a"), boot(-.13, .07, -84, "2a2c2a")
    boot(.06, .09, -70, "7a2a22", .72), boot(.20, .0, 20, "7a2a22", .72, True)
    for x, y, r in ((.27, -.13, 78), (.14, -.15, 100)):
        foot = [(-.13, -.030), (-.05, -.032), (.05, -.046), (.11, -.040), (.14, .0), (.11, .038), (.04, .044), (-.05, .034), (-.13, .030), (-.145, 0)]
        with p.at((x, y, .017), (0, 0, r)):
            p.slab([(a, -b) for a, b in foot], .014, (0, 0, .008), rubber("27507f", splash=.2), rot=(-90, 0, 0), bevel=.003, share="jandal"), p.slab([(a * .97, -b * .94) for a, b in foot], .003, (0, 0, .0165), rubber("d3cdb9", splash=.2), rot=(-90, 0, 0), share="jtop")
            for s in (-1, 1):
                p.tube([(.085, 0, .016), (.07, s * .012, .045), (.01, s * .040, .040), (-.03, s * .040, .012)], .0055, rubber("27507f"), n=5, smooth=2, share="strap")
    p.solid((.3, .32, .36), (-.2, .05, .18))
    return p


@prop
def sheepskin():
    p = Prop("", "Sheepskin rug", 1024, 3, "plastic")
    m = mat("wool", "d2c8ab", "a39470", rough=1, vary=.5, scale=34, bump=1, dirt=.45, dirtc="6a5a40", dust=0)
    L, W = 1.05, .66

    def edge(a):
        c, s = math.cos(a), math.sin(a)
        r = 1 + .16 * max(0, math.cos(4 * (a - math.pi / 4))) ** 3 - .05 * math.cos(2 * a) + .02 * math.sin(a * 17) + .015 * math.sin(a * 29)
        return L / 2 * c * r, W / 2 * s * r

    def fn(u, v):
        a = 2 * math.pi * u
        x, y = edge(a)
        q = 1 - v
        k = min(1, q * 1.08)
        fl = .030 * (1 - k ** 7) + .011 * math.sin(x * k * 61 + math.sin(y * k * 23) * 2) * math.sin(y * k * 67 + math.sin(x * k * 19) * 2) * (1 - k ** 6)
        return (x * k, y * k, max(.003, fl) if v > 0 else .001)
    p.grid(fn, 64, 20, m, su=2.7, sv=.45, keep=True)
    p.solid((.9, .5, .012), (0, 0, .006))
    return p


@prop
def braided_rug():
    p = Prop("", "Braided rag rug", 1024, 4, "plastic")
    cols = ["7a3a2c", "4a5a3c", "b08a4a", "3a4a5c", "9a6a5a", "5a4a3a", "b5a88a", "6a2f38"]
    n = 11
    for i in range(n):
        f = (i + .5) / n
        a, b = .28 + .52 * f, .52 * f
        pts = [(a * math.cos(t) if abs(math.cos(t)) > 0 else 0, b * math.sin(t), .007) for t in [2 * math.pi * k / 36 for k in range(36)]]
        p.tube([(x + math.copysign(0, x), y, z) for x, y, z in pts], .0235, cloth(cols[i % 8], cols[(i * 3 + 2) % 8], weave=0, vary=.2, scale=26, bump=.6, dust=.3), n=6, closed=True, vs=.5, keep=True)
    p.solid((1.3, .8, .012), (0, 0, .006))
    return p


@prop
def toy_bee():
    p = Prop("", "Wooden pull-along bee", 512, 1, ground=True)
    red, yel, blk, blu = painted("b0302a", wear=.35), painted("d9a81e", wear=.35), painted("1f1e1d", wear=.3), painted("2f6a9a", wear=.35)
    with p.at((0, 0, .075), (0, 90, 0)):
        p.lathe([(0, -.085), (.02, -.08), (.036, -.05), (.040, -.01), (.038, .03), (.03, .06), (.03, .06), (0, .062)], (0, 0, 0), yel, n=18, keep=True)
        for z in (-.04, .0):
            p.lathe([(.0395, z - .007), (.0415, z - .005), (.0415, z + .005), (.0395, z + .007)], (0, 0, 0), blk, n=18, share="stripe")
    p.lathe([(0, -.032), (.022, -.024), (.033, 0), (.022, .024), (0, .032)], (.085, 0, .085), red, n=14)
    for s in (-1, 1):
        p.lathe([(0, -.008), (.05, -.008), (.05, .008), (0, .008)], (-.03, s * .052, .05), red, rot=(90, 0, 0), n=20, share="wheel", keep=True)
        p.slab([(.045 * math.cos(t) - .005, .028 * math.sin(t)) for t in [2 * math.pi * k / 14 for k in range(14)]], .005, (-.01, s * .05, .125), blu, rot=(-62, 0, s * 14), share="wing", keep=True)
        p.tube([(.095, s * .012, .112), (.105, s * .02, .15)], .0016, steel(), n=4), p.lathe([(0, -.008), (.008, 0), (0, .008)], (.105, s * .02, .155), yel, n=8, share="ball")
        p.cyl(.006, .004, (.112, s * .016, .092), blk, rot=(0, 90, 0), n=8, share="eye")
    p.tube([(-.03, -.06, .05), (-.03, .06, .05)], .005, steel(), n=6)
    p.tube([(.115, 0, .075), (.18, .02, .01), (.26, -.03, .003), (.32, .04, .003), (.40, .03, .003)], .002, cloth("d8cdb2"), n=4, smooth=3)
    p.solid((.22, .12, .14), (0, 0, .08))
    return p
