"""Clear the roads and mend the fences.

    python tidy_roads.py            say what would change
    python tidy_roads.py --write    change world/aotearoa.wrp and mapgrouppos.xml

The fence panel's long side is the model's x axis, but the panels had been turned as if it were z, so every panel stood
crosswise to its fence line. This turns them, takes out doubled panels and those in a road or through a building,
leans fences and railings with the slope, and shifts lamps, power poles, wrecks and buildings that block a road.
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter, defaultdict

import numpy as np
from scipy.spatial import cKDTree

from place_nz_models import POS, WRP
from seat_buildings import HEIGHTS
from smooth_roads import ROOT, model_half, road_samples
from wrp import World, stem

FENCE, RAILING = "wall_fen1_5", "wall_railing_1"
HALF = {FENCE: 2.5, RAILING: 1.2}
POSTS = ("lamp_city1", "power_pole_wood1", "power_pole_wood1_amp")
SMALL = ("wreck_", "container_", "mil_tent", "house_", "nz_bach", "shed_w4")  # moved aside when they block a road
SHIFTABLE = ("house_", "nz_woolshed", "nz_house", "nz_bach", "airfield_", "mil_atc_big", "factory_small")
SMALL_HOUSE = "house_1w01"  # takes the place of a house that has no room
TOO_DEEP = 2.5  # metres one model's outline may reach into another's
SOLID_SKIP = ("wall_", "lamp_", "power_pole", "stone", "rock_", "rail_track", "aotearoa_water", "wreck_")


class Roads:
    def __init__(self):
        net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))
        pts, half, end, side = [], [], [], []
        for q in net["roads"]:
            s = road_samples(q, 1.0)
            if s is None:
                continue
            n = len(s[0])
            pts.append(s[0]); side.append(s[2])
            half.append(np.full(n, net["kinds"][q["kind"]]["width"] / 2))
            end.append(np.minimum(np.arange(n), n - 1 - np.arange(n)))
        self.p, self.half, self.end, self.side = np.vstack(pts), np.concatenate(half), np.concatenate(end), np.vstack(side)
        self.tree = cKDTree(self.p)

    def clear(self, x: float, z: float) -> float:
        """Distance from the nearest road edge, negative on the road."""
        d, i = self.tree.query((x, z), k=40)
        return float((d - self.half[i]).min())

    def inside(self, x, z, ax, hx, hz):
        """Road samples under a box at x, z whose x axis points along ax."""
        i = np.array(self.tree.query_ball_point((x, z), math.hypot(hx, hz) + 0.1), int)
        if not len(i):
            return i
        d = self.p[i] - (x, z)
        return i[(np.abs(d @ ax) <= hx) & (np.abs(d @ np.array([-ax[1], ax[0]])) <= hz)]


def axis(o: dict) -> np.ndarray:
    m = o["m"]
    n = math.hypot(m[0], m[2]) or 1.0
    return np.array([m[0] / n, m[2] / n])


def corners(x, z, ax, hx, hz) -> np.ndarray:
    n = np.array([-ax[1], ax[0]])
    return np.array([(x, z) + a * hx * ax + b * hz * n for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))])


def overlap(a: np.ndarray, b: np.ndarray) -> bool:
    for q in (a, b):
        for k in range(2):
            e = q[k + 1] - q[k]
            e = e / (math.hypot(*e) or 1)
            pa, pb = a @ e, b @ e
            if pa.max() <= pb.min() or pb.max() <= pa.min():
                return False
    return True


class Solids:
    def __init__(self, w: World):
        self.cache: dict = {}
        self.o = [o for o in w.objs if "\\plants" not in o["path"].lower() and not o["path"].startswith("nzbush") and not stem(o).startswith(SOLID_SKIP)]
        self.size = [model_half(o["path"], self.cache) or (6.0, 6.0) for o in self.o]
        self.refresh()

    def refresh(self):
        self.box = [corners(o["m"][9], o["m"][11], axis(o), *s) for o, s in zip(self.o, self.size)]
        self.tree = cKDTree([(o["m"][9], o["m"][11]) for o in self.o])

    def hit(self, box: np.ndarray, skip: dict | None = None) -> bool:
        return any(self.o[i] is not skip and overlap(box, self.box[i])
                   for i in self.tree.query_ball_point(box.mean(0), 45.0))


def depth(a: np.ndarray, b: np.ndarray) -> float:
    best = 1e9
    for q in (a, b):
        for k in range(2):
            e = (q[k + 1] - q[k]) / math.dist(q[k + 1], q[k])
            pa, pb = a @ e, b @ e
            best = min(best, min(pa.max(), pb.max()) - max(pa.min(), pb.min()))
    return best


def lean(w: World, o: dict, along: int, half: float, up: float) -> None:
    """Set a panel on the line between the ground at its two ends."""
    m = o["m"]
    f = math.hypot(m[along], m[along + 2]) or 1.0
    ux, uz = m[along] / f, m[along + 2] / f
    a, b = w.ground(m[9] - half * ux, m[11] - half * uz), w.ground(m[9] + half * ux, m[11] + half * uz)
    s = max(-0.7, min(0.7, (b - a) / (2 * half)))
    q = 1 / math.sqrt(1 + s * s)
    m[along:along + 3] = [ux * q, s * q, uz * q]
    m[3:6] = [-ux * s * q, q, -uz * s * q]
    m[10] = (a + b) / 2 + up


def main() -> None:
    w = World(WRP)
    roads, done, drop = Roads(), Counter(), set()
    solids = Solids(w)

    # Buildings, tents, containers and wrecks across a road, away from its end, go to the nearest free side.
    moved, stuck = [], []
    for o in w.objs:
        name = stem(o)
        if not name.startswith(SMALL):
            continue
        hx, hz = model_half(o["path"], solids.cache) or (6.0, 6.0)
        m, ax = o["m"], axis(o)
        on = roads.inside(m[9], m[11], ax, hx, hz)
        if not len(on) or roads.end[on].min() <= 3:
            continue
        i = on[len(on) // 2]
        best = None
        for step in np.arange(0.5, 26, 0.5):
            for sign in (1, -1):
                x, z = np.array([m[9], m[11]]) + sign * step * roads.side[i]
                box = corners(x, z, ax, hx + 0.5, hz + 0.5)
                reach = hx + hz
                k = np.array(roads.tree.query_ball_point((x, z), reach + 6), int)
                d = roads.p[k] - (x, z)
                gap = np.hypot(np.maximum(np.abs(d @ ax) - hx, 0), np.maximum(np.abs(d @ np.array([-ax[1], ax[0]])) - hz, 0))
                if len(k) and (gap < roads.half[k] + 0.7).any():
                    continue
                if w.ground(x, z) > 0.8 and not solids.hit(box, o):
                    best = (x, z)
                    break
            if best:
                break
        if not best:
            stuck.append((name, round(m[9]), round(m[11])))
            continue
        moved.append((name, m[9], m[11], best[0], best[1]))
        dy = w.ground(*best) - w.ground(m[9], m[11])
        m[9], m[10], m[11] = float(best[0]), m[10] + dy, float(best[1])
        done["moved off a road: " + name.split("_")[0]] += 1
        solids.refresh()
    print("no free side found:", stuck)

    # Buildings standing inside one another: move one to open ground close by, or put a small house in its place.
    renamed = {}
    template = next(o["path"] for o in w.objs if stem(o) == SMALL_HOUSE)
    for turn in range(3):
        for i, o in enumerate(solids.o):
            name, m = stem(o), o["m"]
            if not name.startswith(SHIFTABLE):
                continue
            near = [j for j in solids.tree.query_ball_point((m[9], m[11]), 60) if j != i
                    and not re.search("bridge|sky|ship|ferry|harbour", stem(solids.o[j]))]
            if not any(depth(solids.box[i], solids.box[j]) > TOO_DEEP for j in near):
                continue
            (hx, hz), ax, spot = solids.size[i], axis(o), None
            level = w.ground(m[9], m[11])
            for r in np.arange(1.0, 90.0 if name.startswith(("airfield", "mil_atc")) else 14.0, 1.0):
                for t in np.linspace(0, 2 * math.pi, 32, endpoint=False):
                    x, z = m[9] + r * math.cos(t), m[11] + r * math.sin(t)
                    ground = [w.ground(*c) for c in corners(x, z, ax, hx, hz)]
                    if min(ground) < 0.8 or max(ground) - min(ground) > 1.5 or len(roads.inside(x, z, ax, hx + 1, hz + 1)):
                        continue
                    if not solids.hit(corners(x, z, ax, hx + 0.3, hz + 0.3), o):
                        spot = (float(x), float(z))
                        break
                if spot:
                    break
            if spot:
                moved.append((name, m[9], m[11], *spot))
                m[10] += w.ground(*spot) - level
                m[9], m[11] = spot
                done["moved out of another building: " + name] += 1
            elif name.startswith("house_") and name != SMALL_HOUSE:
                renamed[(name, round(m[9], 1), round(m[11], 1))] = f"{m[10] - HEIGHTS[name] + HEIGHTS[SMALL_HOUSE]:.6f}"
                m[10] += HEIGHTS[SMALL_HOUSE] - HEIGHTS[name]
                o["path"] = template
                solids.size[i] = model_half(template, solids.cache)
                done["swapped for a small house: " + name] += 1
            else:
                stuck.append((name, round(m[9]), round(m[11])))
                continue
            solids.refresh()
    print("still stuck:", stuck)

    # Lamps and poles standing in a road step to its edge.
    for o in w.objs:
        if stem(o) not in POSTS:
            continue
        m = o["m"]
        if roads.clear(m[9], m[11]) > 0.3:
            continue
        ok = False
        for r in np.arange(0.5, 9, 0.5):
            for t in np.linspace(0, 2 * math.pi, 24, endpoint=False):
                x, z = m[9] + r * math.cos(t), m[11] + r * math.sin(t)
                if roads.clear(x, z) > 0.8 and not solids.hit(corners(x, z, np.array([1.0, 0.0]), 0.4, 0.4)):
                    m[10] += w.ground(x, z) - w.ground(m[9], m[11])
                    m[9], m[11] = x, z
                    ok = True
                    break
            if ok:
                break
        if not ok:
            drop.add(id(o))
        done[("moved" if ok else "removed") + " from a road: " + stem(o)] += 1

    # Fences and railings.
    fences = [o for o in w.objs if stem(o) == FENCE]
    xz = np.array([(o["m"][9], o["m"][11]) for o in fences])
    joined = []
    for along in (0, 6) if fences else ():
        d = np.array([(o["m"][along], o["m"][along + 2]) for o in fences])
        ends = np.vstack([xz + 2.5 * d, xz - 2.5 * d])
        joined.append(float((cKDTree(ends).query(ends, k=2)[0][:, 1] < 0.8).mean()))
    joined = joined or [1.0, 0.0]
    print(f"fence ends that meet: {joined[0]:.0%} along the panel, {joined[1]:.0%} crosswise")
    if joined[1] > joined[0]:
        for o in fences:
            m = o["m"]
            f = math.hypot(m[6], m[8])
            c, s = m[8] / f, m[6] / f  # new x axis is the old z axis
            m[0:9] = [s, 0.0, c, 0.0, 1.0, 0.0, -c, 0.0, s]
        done["fence panels turned"] = len(fences)
    for name, along, up in ((FENCE, 0, None), (RAILING, 6, None)):
        group = [o for o in w.objs if stem(o) == name]
        if not group:
            continue
        gaps = np.round([o["m"][10] - w.ground(o["m"][9], o["m"][11]) for o in group], 2)
        v, n = np.unique(gaps, return_counts=True)
        up = float(v[n.argmax()])
        half = HALF[name]
        tree = cKDTree([(o["m"][9], o["m"][11]) for o in group])
        gone = set()
        for i, o in enumerate(group):
            m = o["m"]
            f = math.hypot(m[along], m[along + 2])
            u = np.array([m[along], m[along + 2]]) / f
            c = np.array([m[9], m[11]])
            if min(roads.clear(*(c + k * half * u)) for k in (-1, -0.5, 0, 0.5, 1)) < (0.2 if name == FENCE else -0.2):
                gone.add(i); done[name + " taken out of a road"] += 1
                continue
            twin = False
            for j in tree.query_ball_point(c, half):
                q = group[j]["m"]
                if j >= i or j in gone:
                    continue
                g = math.hypot(q[along], q[along + 2])
                if abs(u[0] * q[along] + u[1] * q[along + 2]) / g > 0.94 and math.dist(c, (q[9], q[11])) < half * 0.5:
                    twin = True
                    break
            if twin:
                gone.add(i); done[name + " doubled, removed"] += 1
                continue
            if solids.hit(corners(*c, u, half - 0.3, 0.1)):
                gone.add(i); done[name + " through a building, removed"] += 1
                continue
            lean(w, o, along, half, up)
        drop.update(id(group[i]) for i in gone)
        done[name + " left"] = len(group) - len(gone)
    w.objs = [o for o in w.objs if id(o) not in drop]

    text = POS.read_text(encoding="utf-8")
    line = re.compile(r'(<group name="Land_([^"]+)" pos=")([-\d.]+) ([-\d.]+) ([-\d.]+)"')
    at = defaultdict(list)
    for name, x, z, nx, nz in moved:
        at[name].append((x, z, nx, nz))
    carried, swapped = 0, []

    def redo(m: re.Match) -> str:
        nonlocal carried
        for x, z, nx, nz in at.get(m[2].lower(), ()):  # in order, as a building may have moved more than once
            if math.hypot(float(m[3]) - x, float(m[5]) - z) < 1.0:
                carried += 1
                m = line.match(f'{m[1]}{nx:.6f} {m[4]} {nz:.6f}"')
        y = renamed.get((m[2].lower(), round(float(m[3]), 1), round(float(m[5]), 1)))
        if y:
            swapped.append(1)
            return f'<group name="Land_House_1W01" pos="{m[3]} {y} {m[5]}"'
        return m[0]

    text = line.sub(redo, text)
    for k, v in sorted(done.items()):
        print(f"  {k}: {v}")
    print(f"{len(moved)} moved in all, {carried} loot spots went with them; {len(renamed)} houses swapped, {len(swapped)} loot spots changed")
    if "--write" in sys.argv:
        w.save(WRP)
        POS.write_text(text, encoding="utf-8", newline="\n")
        print("written")


if __name__ == "__main__":
    main()
