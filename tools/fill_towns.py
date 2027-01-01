"""Fill the towns: parks, sports grounds, gardens and NZ houses in the empty blocks, sheds, cars and garden things in the
yards, and bins, benches, bus stops and parked cars along the streets.

    python fill_towns.py WORLD.wrp MISSION PLACEMENT.json             say what would change
    python fill_towns.py WORLD.wrp MISSION PLACEMENT.json --write     change the world, mapgrouppos.xml and data/town_filler.json

PLACEMENT.json comes with the NZ building pack. data/prop_sizes.txt holds each DayZ prop's outline and the height of its origin above its foot, measured in game. Nothing
goes on a road, rail line, river or another object, or on a spot where the mission spawns a car. Props on sloping ground sit
level on its lowest corner or lean with it. data/town_filler.json lists what was placed, so a second run takes the old filler
out first. Run after place_new_buildings.py, and list_fences.py, clear_spawns.py and the pathing after it.
"""
from __future__ import annotations

import csv
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from highways import facing, lines, rail_plan, resample
from place_new_buildings import river
from place_nz_models import model
from smooth_roads import ROOT, heights, model_half
from tidy_roads import Roads, axis, corners, overlap
from wrp import CELL, World, matrix, stem, yaw

LIST, SIZES = ROOT / "data" / "town_filler.json", ROOT / "data" / "prop_sizes.txt"
MISC, WRECK, BUSH = "dz\\structures\\residential\\misc\\", "dz\\structures\\wrecks\\vehicles\\wreck_", "nzbushandfauna\\"
IND, HOMES = "dz\\structures\\industrial\\", "dz\\structures\\residential\\"
CARS = [WRECK + n for n in ("hb01_aban1_blue", "hb01_aban1_green", "hb01_aban2_white", "hb01_aban2_blue", "hb02_aban1_black", "hb02_aban1_red",
                            "hb02_aban2_blue", "sed01_aban1_black", "sed01_aban1_wine", "sed01_aban2_white", "sed02_aban1_grey", "sed02_aban1_red",
                            "sed02_aban2_yellow", "sed02_aban2_grey", "offroad02_aban1", "offroad02_aban2")]
VANS = [WRECK + n for n in ("truck01_aban1_blue", "truck01_aban2_orange")]
CARAVANS = [WRECK + n for n in ("caravan_mgreen", "caravan_wbrown", "caravan_wgreen")]
BOATS = ["dz\\structures\\wrecks\\ships\\boat_small1.p3d"[:-4], "dz\\structures\\wrecks\\ships\\boat_small2"]
SHEDS = [HOMES + "sheds\\shed_" + n for n in ("w1", "w2", "w3", "w5", "w6", "m1", "m3", "m4")]
TREES = [BUSH + n for n in ("trees\\pohutukawa\\data\\pohutukawa_s", "trees\\kowhai\\data\\kowhai_l", "trees\\cabbage\\data\\cabbage_m",
                            "trees\\cabbage\\data\\cabbage_l", "trees\\punga\\data\\punga_m", "trees\\totara\\totara_s")]
SHRUBS = [BUSH + n for n in ("bushes\\flax\\data\\flax_m", "bushes\\flax\\data\\flax_s", "trees\\kohuhu\\data\\kohuhu_s", "trees\\kowhai\\data\\kowhai_s",
                             "bushes\\karemu\\data\\karemu_l", "trees\\cabbage\\data\\cabbage_s")]
BIN, SKIP = MISC + "garbage_bin", [MISC + "garbage_container" + n for n in ("", "_paper", "_glass")]
BENCH = [MISC + "misc_bench" + n for n in "125"]
# what a yard may hold: chance, choices, distance from the house, where (b behind, s beside, a anywhere but the front, f front)
YARD = [(.50, SHEDS, 2.5, "b"), (.34, CARS, 1.2, "s"), (.10, CARS + VANS, 1.5, "f"), (.07, CARAVANS, 2.0, "a"), (.06, BOATS, 1.5, "a"),
        (.60, [BIN], .9, "s"), (.24, [MISC + "garden_plot"], 2.0, "b"), (.10, [MISC + "misc_greenhouse"], 2.0, "b"),
        (.26, [MISC + "misc_woodpile1", MISC + "misc_woodpile2"], .9, "a"), (.10, [MISC + "misc_doghouse"], 1.2, "a"),
        (.06, [MISC + "misc_chickencoop", MISC + "misc_hutch"], 2.5, "b"), (.16, [MISC + "misc_table"], 1.8, "b"),
        (.12, [MISC + "misc_sunshade"], 2.0, "b"), (.08, [MISC + "misc_sandbox"], 2.5, "b"), (.05, [MISC + "misc_seesaw"], 2.5, "b"),
        (.07, [IND + "misc\\misc_tirepile"], 1.2, "b"), (.08, [IND + "misc\\misc_pallets1", IND + "misc\\misc_boardspack1"], 1.2, "a"),
        (.05, ["dz\\structures\\furniture\\various\\couch_dz"], .8, "f"), (.06, ["dz\\structures\\furniture\\eletrical_appliances\\washing_machine\\washing_machine"], .8, "a"),
        (.35, TREES, 3.5, "a"), (.55, SHRUBS, 1.4, "a"), (.45, SHRUBS, 1.4, "f"), (.40, SHRUBS, 1.4, "s")]
HOUSES = (("nz_house_california", 5), ("nz_house_english", 5), ("nz_house_1870s", 5), ("nz_house_brick", 3), ("nz_bach", 3), ("nz_townhouses", 1), ("nz_dairy", 1))
NEW_HOUSES = {"capital": 50, "city": 30, "town": 20, "village": 10, "hamlet": 4}
PARKS = {"capital": 9, "city": 5, "town": 4, "village": 2, "hamlet": 1}
P = {  # a park's pieces: model or choices, metres across, metres up, turned by
    "playground": [(MISC + "misc_carousel_small", -6, 2, 0), (MISC + "misc_carousel", 7, 6, 0), (MISC + "misc_seesaw", -6, -5, 90), (MISC + "misc_sandbox", 1, -4, 0),
                   (BENCH, 0, 11, 180), (BENCH, -11, 0, 90), (BENCH, 11, -3, 270), (BIN, 11, -6, 270), (MISC + "misc_noticeboard1", 4, -12, 0),
                   (TREES, -12, 12, 0), (TREES, 13, 13, 0), (TREES, -13, -12, 0), (SHRUBS, 12, -12, 0), (SHRUBS, -9, 12, 0)],
    "sports": [(MISC + "misc_football_gate", 0, 15, 180), (MISC + "misc_football_gate", 0, -15, 0), (MISC + "misc_stadiumbenches", 14, 0, 270), (BENCH, -13, 4, 90),
               (BENCH, -13, -4, 90), (BIN, -13, 0, 90), (MISC + "misc_toilet_mobile", -14, 12, 90), (TREES, 14, 15, 0), (TREES, -14, -15, 0)],
    "garden": [(MISC + "garden_plot", -7, 6, 0), (MISC + "garden_plot", 0, 6, 0), (MISC + "garden_plot", -7, -2, 0), (MISC + "garden_plot", 0, -2, 0),
               (MISC + "misc_greenhouse", 10, 7, 0), (SHEDS, 10, -3, 270), (MISC + "misc_well_pump_blue", 4, -9, 0), (BENCH, -4, -11, 0), (MISC + "misc_boxwooden", 7, -9, 0),
               (TREES, -13, 12, 0), (TREES, 13, -12, 0), (SHRUBS, -13, -6, 0)],
    "camp": [(CARAVANS, -9, 8, 20), (CARAVANS, 0, 9, 350), (CARAVANS, 9, 7, 340), (MISC + "misc_table_camp", -4, 4, 0), (MISC + "misc_chair_camp1", -6, 3, 60),
             (MISC + "misc_chair_camp2", -2, 3, 300), (MISC + "misc_toilet_mobile", 12, -8, 270), (MISC + "misc_toilet_mobile", 12, -10.5, 270),
             (MISC + "misc_trailroof_small", -5, -7, 0), (BIN, 11, -4, 270), (CARS, 4, -4, 80), (TREES, -13, 13, 0), (TREES, 14, 13, 0), (SHRUBS, -13, -12, 0)],
    "parking": [(CARS, -11, 6, 0), (CARS, -7.5, 6, 180), (CARS, -.5, 6, 0), (CARS, 6.5, 6, 180), (CARS, -7.5, -6, 0), (CARS, 3, -6, 180), (VANS, 9, -6, 0),
                (SKIP, -13, -12, 0), (SKIP, -10.5, -12, 0), (BIN, 12, 11, 180), (MISC + "misc_roadbarrier", 0, 12, 0), (TREES, -14, 13, 0), (TREES, 14, 13, 0)],
    "yard": [(IND + "containers\\container_1bo", -9, 8, 0), (IND + "containers\\container_1aoh", -9, 1, 0), (IND + "misc\\misc_pallets2", 0, 9, 0), (IND + "misc\\misc_boardspack2", 5, 8, 0),
             (IND + "misc\\misc_concretepipe", 10, 3, 90), (IND + "misc\\misc_tirepile_group", 9, -6, 0), (VANS, 0, -2, 30), (IND + "misc\\misc_gcontainer_big", -8, -9, 90),
             (HOMES + "sheds\\shed_m3", 6, -12, 0), (IND + "misc\\misc_barrelempty", 2, 5, 0), (IND + "misc\\misc_barrelempty", 3, 5.5, 0)],
    "market": [(HOMES + "stores\\city_stand_fastfood", -8, 7, 180), (HOMES + "stores\\city_stand_grocery", 0, 8, 180), (HOMES + "stores\\city_stand_news1", 8, 7, 180),
               (MISC + "misc_sunshade", -6, -1, 0), (MISC + "misc_sunshade", 1, -1, 0), (BENCH, 7, -1, 0), (MISC + "misc_advertcolumn", 11, -9, 0), (BIN, -11, 0, 90),
               (BENCH, -2, -9, 0), (TREES, -13, -12, 0), (TREES, 13, 13, 0)],
}
ORDER = ("playground", "parking", "sports", "garden", "market", "camp", "yard")


class Plan:
    """The world with room-finding: everything solid in boxes, so a new piece can be tried against it."""

    def __init__(self, w: World, size: dict, mission: Path):
        self.w, self.size, self.cache = w, size, {}
        self.h = w.h.astype(np.float64)
        self.roads = Roads()
        net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))
        self.net = net
        self.highway = cKDTree(np.vstack([c["p"] for c in lines(net)]))
        self.rails = cKDTree(np.vstack([p for p, _ in rail_plan(net)]))
        self.grid, self.stems = defaultdict(list), cKDTree([(0.0, 0.0)])
        trees, up = [], defaultdict(list)
        for o in w.objs:
            low = o["path"].lower()
            if "\\plants" in low or low.startswith("nzbush"):
                trees.append((o["m"][9], o["m"][11]))
                if low.startswith("nzbush") and len(up[low]) < 40:
                    up[low].append(o["m"][10] - w.ground(o["m"][9], o["m"][11]))
            else:
                self.keep(self.outline(o["path"], o["m"][9], o["m"][11], axis(o)))
        self.trees, self.up = cKDTree(trees), {k: float(np.median(v)) for k, v in up.items()}
        spots = [(float(a), float(b)) for a, b in re.findall(r'<pos x="([-\d.]+)" z="([-\d.]+)"', (mission / "cfgeventspawns.xml").read_text(encoding="utf-8"))]
        self.spawns = cKDTree(spots)

    def half(self, path: str) -> tuple[float, float, float, float]:
        """Half width and depth, and how far the middle sits from the origin."""
        s = self.size.get(path.lower())
        if s:
            return (s[1] - s[0]) / 2, (s[3] - s[2]) / 2, (s[0] + s[1]) / 2, (s[2] + s[3]) / 2
        if path.lower().startswith("nzbush"):
            return (.7, .7, 0, 0) if "bushes" in path or path.endswith(("_s", "_s.p3d")) else (1.2, 1.2, 0, 0)
        return (*(model_half(path if path.endswith(".p3d") else path + ".p3d", self.cache) or (4.0, 4.0)), 0, 0)

    def outline(self, path: str, x: float, z: float, ax: np.ndarray, room: float = 0.0) -> np.ndarray:
        hx, hz, mx, mz = self.half(path)
        out = np.array([-ax[1], ax[0]])
        c = np.array([x, z]) + ax * mx + out * mz
        return corners(*c, ax, hx + room, hz + room)

    def keep(self, box: np.ndarray) -> None:
        lo, hi = (box.min(0) // 20).astype(int), (box.max(0) // 20).astype(int)
        for i in range(lo[0], hi[0] + 1):
            for j in range(lo[1], hi[1] + 1):
                self.grid[i, j].append(box)

    def clear(self, box: np.ndarray, verge: float = 0.6, plants: bool = True) -> bool:
        lo, hi = (box.min(0) // 20).astype(int), (box.max(0) // 20).astype(int)
        for i in range(lo[0], hi[0] + 1):
            for j in range(lo[1], hi[1] + 1):
                if any(overlap(box, b) for b in self.grid[i, j]):
                    return False
        c, ax = box.mean(0), box[0] - box[3]
        hx, hz = math.hypot(*ax) / 2, math.hypot(*(box[1] - box[0])) / 2
        ax = ax / (2 * hx)
        r = math.hypot(hx, hz)
        if len(self.roads.inside(*c, ax, hx + verge, hz + verge)):
            return False
        for tree, room in ((self.highway, 5.5), (self.rails, 4.5), (self.spawns, 3.5)) + (((self.trees, .7),) if plants else ()):
            i = tree.query_ball_point(c, r + room)
            if i:
                d = tree.data[i] - c
                if ((np.abs(d @ ax) < hx + room) & (np.abs(d @ np.array([-ax[1], ax[0]])) < hz + room)).any():
                    return False
        g = heights(self.h, np.vstack([box, c[None]]))
        return g.min() > 1.3


def read_sizes(placement: str) -> dict:
    size = {}
    if SIZES.exists():
        for line in SIZES.read_text().splitlines():
            q = line.split("|")
            lo, hi, a, b, c = (list(map(float, r.split())) for r in q[1:])
            if max(b) > 0 and "sandbox" not in q[0]:      # what a player bumps into, which leaves out shadows and light cones
                lo, hi = [max(u, v) for u, v in zip(lo, a)], [min(u, v) for u, v in zip(hi, b)]
            size[q[0]] = size[q[0].removesuffix(".p3d")] = (lo[0], hi[0], lo[2], hi[2], c[1])
    for k, v in json.load(open(placement, encoding="utf-8")).items():
        n = model(k.removeprefix("Land_")).lower()
        size[n] = size[n.removesuffix(".p3d")] = (*v["x"], *v["z"], 0.0)
    return size


def main() -> None:
    wrp, mission, placement = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
    write = "--write" in sys.argv
    w = World(wrp)
    loot = (mission / "mapgrouppos.xml").read_text(encoding="utf-8")
    proto = {n.lower(): n for n in re.findall(r'<group name="(Land_\w+)"', (mission / "mapgroupproto.xml").read_text(encoding="utf-8"))}
    line = '    <group name="{}" pos="{:.6f} {:.6f} {:.6f}" rpy="-0.000000 0.000000 {:.6f}" a="{:.6f}" />\n'
    if LIST.exists():
        old = json.loads(LIST.read_text())
        gone = {(o[0], round(o[1], 1), round(o[2], 1)) for o in old}
        before = len(w.objs)
        w.objs = [o for o in w.objs if (stem(o), round(o["m"][9], 1), round(o["m"][11], 1)) not in gone]
        loot = "".join(r for r in loot.splitlines(True) if not (m := re.search(r'name="Land_(\w+)" pos="(\S+) \S+ (\S+)"', r))
                       or (m[1].lower(), round(float(m[2]), 1), round(float(m[3]), 1)) not in gone)
        print("old filler taken out", before - len(w.objs))
    size = read_sizes(placement)
    plan = Plan(w, size, mission)
    rng = np.random.default_rng(2027)
    nid = max(o["id"] for o in w.objs)
    tag = {"nz": next(o["tag"] for o in w.objs if stem(o) == "nz_beehive"), "dz": next(o["tag"] for o in w.objs if stem(o).startswith("lamp_city")),
           "bush": next(o["tag"] for o in w.objs if o["path"].lower().startswith("nzbush"))}
    new, done, groups = [], Counter(), []

    def pick(a):
        return a if isinstance(a, str) else a[int(rng.integers(len(a)))]

    def put(path: str, x: float, z: float, heading: float, what: str, room: float = 0.3, verge: float = 0.6, lean: float = 0.9) -> bool:
        nonlocal nid
        bush = path.startswith(BUSH)
        if not bush and path.lower() not in size:
            done["no size: " + path] += 1
            return False
        a = math.radians(heading)
        ax = np.array([math.cos(a), -math.sin(a)])
        box = plan.outline(path, x, z, ax, room)
        if not plan.clear(box, verge):
            return False
        g = heights(plan.h, plan.outline(path, x, z, ax))
        if np.ptp(g) > lean:
            return False
        if bush:
            y = w.ground(x, z) + plan.up.get(path.lower() + ".p3d", 0.0)
        else:       # level, with no corner in the air by more than a hand
            y = (float(g.mean()) if np.ptp(g) < 0.25 else float(g.min()) + 0.12) + size[path.lower()][4]
        nid += 1
        full = path if path.endswith(".p3d") else path + ".p3d"
        o = {"m": matrix(x, y, z, heading), "id": nid, "path": full, "tag": tag["bush" if bush else "nz" if path.startswith("KeybroNZ") else "dz"]}
        new.append(o)
        plan.keep(plan.outline(path, x, z, ax, 0.2))
        done[what] += 1
        name = proto.get("land_" + stem(o))
        if name:
            h = (heading + 180) % 360 - 180
            groups.append(line.format(name, x, y, z, h, (90 - h + 180) % 360 - 180))
        return True

    with open(ROOT / "source" / "towns.csv", encoding="utf-8") as f:
        towns = [(r["name"], r["tier"], float(r["x"]), float(r["y"]), float(r["radius"])) for r in csv.DictReader(f) if r["tier"] != "military"]
    streets = [resample(np.array([a[:2] for a in q["points"]], float)) for q in plan.net["roads"] if q["kind"] == "street" and len(q["points"]) > 1]
    streets = [q for q in streets if len(q) > 8]
    sp, st = np.vstack(streets), np.vstack([facing(q) for q in streets])
    tree = cKDTree(sp)

    for name, tier, cx, cz, radius in towns:
        near = np.array(sorted(tree.query_ball_point((cx, cz), radius * 1.25)), int)
        if not len(near):
            continue
        start = len(new)
        # parks: the emptiest squares in town
        found = []
        for dx in np.arange(-radius, radius + 1, 6):
            for dz in np.arange(-radius, radius + 1, 6):
                c = np.array([cx + dx, cz + dz])
                d, i = tree.query(c)
                if math.hypot(dx, dz) < radius * 1.1 and 17 < d < 34:
                    found.append((math.hypot(dx, dz) + rng.uniform(0, radius), c, near[0] if i is None else i))
        parks, first = [], int(rng.integers(len(ORDER)))
        for _, c, i in sorted(found, key=lambda q: q[0]):
            if len(parks) >= PARKS[tier]:
                break
            if any(math.dist(c, q) < 60 for q in parks):
                continue
            t = st[i]
            to = sp[i] - c
            n = np.array([-t[1], t[0]])
            n = n if n @ to > 0 else -n
            ax = np.array([n[1], -n[0]])
            if not plan.clear(corners(*c, ax, 15.5, 16.5), 0.3, plants=False) or np.ptp(heights(plan.h, corners(*c, ax, 15, 15))) > 2.5 or river(*c, 25):
                continue
            kind = "playground" if not parks else ORDER[(first + len(parks)) % len(ORDER)]
            facing_to = math.degrees(math.atan2(n[0], n[1]))
            for what, u, v, turn in P[kind]:
                q = c + ax * u - n * v      # a piece's "up" is away from the street
                put(pick(what), float(q[0]), float(q[1]), (facing_to + 180 + turn) % 360, "park pieces", 0.1)
            plan.keep(corners(*c, ax, 13.5, 13.5))
            parks.append(c)
            done["parks: " + kind] += 1
        # houses on free street frontage
        placed, order = [], rng.permutation(near)
        names = [n for n, k in HOUSES for _ in range(k)]
        for i in order:
            if len(placed) >= NEW_HOUSES[tier]:
                break
            side = 1 if rng.random() < .5 else -1
            out = side * np.array([-st[i][1], st[i][0]])
            house = names[int(rng.integers(len(names)))]
            path = model(house)
            x0, x1, z0, z1, _ = size[path.lower()]
            back = rng.uniform(3.0, 6.0) if "townhouses" not in house and "brick" not in house else 1.5
            o = sp[i] - out * (3.0 + back + z1)
            at = o - np.array([out[1], -out[0]]) * (x0 + x1) / 2
            if any(math.dist(at, q) < 15 for q in placed):
                continue
            if put(path, float(at[0]), float(at[1]), math.degrees(math.atan2(out[0], out[1])) % 360, "houses", 2.0, 1.0, 0.45):
                placed.append(at)
        # yards
        homes = [o for o in w.objs + new[start:] if re.match(r"house_[12]|nz_house|nz_bach|nz_dairy", stem(o)) and math.dist((o["m"][9], o["m"][11]), (cx, cz)) < radius * 1.25]
        for o in homes:
            x, z, ax = o["m"][9], o["m"][11], axis(o)
            hx, hz, mx, mz = plan.half(o["path"])
            fw = np.array([-ax[1], ax[0]])
            c = np.array([x, z]) + ax * mx + fw * mz
            d, i = tree.query(c)
            front = (sp[i] - c) / max(d, .1)
            # the house side nearest the street is its front, whichever way the model was drawn
            fronts = max(((ax, hx, hz), (-ax, hx, hz), (fw, hz, hx), (-fw, hz, hx)), key=lambda q: q[0] @ front)
            f, deep, wide = fronts
            s = np.array([f[1], -f[0]])
            base = math.degrees(math.atan2(f[0], f[1]))
            for chance, what, gap, where in YARD:
                if rng.random() > chance:
                    continue
                path = pick(what)
                if path in BOATS and min(w.ground(c[0] + 400 * math.sin(k), c[1] + 400 * math.cos(k)) for k in np.linspace(0, 6, 12)) > 1:
                    continue        # boats near the sea or a lake only
                px, pz, _, _ = plan.half(path)
                r = max(px, pz)
                for _ in range(14):
                    spot = where if where != "a" else ("b", "s")[int(rng.integers(2))]
                    if spot == "b":
                        q = c - f * (deep + gap + r + rng.uniform(0, 7)) + s * rng.uniform(-wide - 3, wide + 3)
                    elif spot == "f":
                        q = c + f * (deep + gap + r + rng.uniform(0, 3)) + s * rng.uniform(-wide, wide)
                    else:
                        q = c + s * (1 if rng.random() < .5 else -1) * (wide + gap + min(px, pz) + rng.uniform(0, 2)) + f * rng.uniform(-deep, deep)
                    turn = rng.uniform(0, 360) if path.startswith(BUSH) else base + 90 * int(rng.integers(4)) + rng.uniform(-6, 6)
                    if path in CARS or path in CARAVANS or path in VANS:
                        turn = base + 180 * int(rng.integers(2)) + rng.uniform(-5, 5) + (0 if pz >= px else 90)
                    elif path in SHEDS:
                        turn = base + rng.choice([0, 0, 90, 270])
                    if put(path, float(q[0]), float(q[1]), turn % 360, "yard pieces", 0.35):
                        break
        # streets
        last: dict[str, list] = defaultdict(list)
        along = {"parked cars": (CARS, 38, 1.3), "street bins": ([BIN], 55, 1.0), "benches": (BENCH, 75, 1.6), "skips": (SKIP, 95, 1.4),
                 "street trees": (TREES[:4], 26, 2.2), "rubbish": ([MISC + "garbage_pile" + n for n in "1346"], 85, 1.2),
                 "bus stops": ([HOMES + "bus\\busstop_city"], 260, 1.2), "noticeboards": ([MISC + "misc_noticeboard1"], 240, 1.2)}
        for i in rng.permutation(near):
            if len(tree.query_ball_point(sp[i], 9)) > 22:       # a crossing
                continue
            for what, (models, apart, back) in along.items():
                if rng.random() > .5 or any(math.dist(sp[i], q) < apart for q in last[what]):
                    continue
                if tier == "hamlet" and what in ("skips", "noticeboards"):
                    continue
                path = pick(models)
                px, pz, _, _ = plan.half(path)
                out = (1 if rng.random() < .5 else -1) * np.array([-st[i][1], st[i][0]])     # from the kerb to the road
                head = math.degrees(math.atan2(out[0], out[1]))
                car = what == "parked cars"
                if car:
                    head += 90 if pz >= px else 0
                deep = min(px, pz) if car else pz
                q = sp[i] - out * (3.0 + back + deep)
                if put(path, float(q[0]), float(q[1]), (head + (rng.uniform(-5, 5) if car else 0)) % 360, what, 0.25, 0.5):
                    last[what].append(sp[i])
                    break
    print(dict(done))
    print(len(new), "pieces,", len(groups), "of them hold loot;", Counter(stem(o) for o in new).most_common(12))
    w.objs += new
    if write:
        w.save(wrp)
        LIST.write_text(json.dumps([[stem(o), round(o["m"][9], 2), round(o["m"][11], 2)] for o in new], separators=(",", ":")) + "\n")
        (mission / "mapgrouppos.xml").write_text(loot.replace("</map>", "".join(groups) + "</map>"), encoding="utf-8", newline="\n")
        print("written")


if __name__ == "__main__":
    main()
