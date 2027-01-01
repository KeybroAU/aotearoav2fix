"""Put the servos, gang pads, new houses, gold mines and the A380 on the map.

    python place_new_buildings.py WORLD.wrp LOOT.xml PLACEMENT.json            say what would change
    python place_new_buildings.py WORLD.wrp LOOT.xml PLACEMENT.json --write    change the world and the loot positions

PLACEMENT.json comes with the building pack and gives each model's outline. Every building gets a free lot beside a road,
front to the street, clear of buildings, roads, rails and power poles. The ground under it is levelled, plants and fences
on the lot make way, and whatever stands on the levelled edge keeps its height above the ground. Buildings already there are
left alone, so it is safe to run again.
"""
from __future__ import annotations

import csv
import json
import math
import sys
from collections import Counter
from functools import lru_cache

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

from highways import facing, lines, rail_plan
from place_nz_models import model
from repaint_ground import LAYERS
from smooth_roads import ROOT, heights
from tidy_roads import Roads, Solids, corners
from wrp import CELL, GRID, World, matrix, stem, yaw

# model, towns, road it faces, closest and furthest from the town's middle (share of its radius), most the ground may differ
SERVOS = {"nz_servo_kp": ("Hamilton", "Napier", "Invercargill", "Blenheim"), "nz_servo_zed": ("Auckland", "Christchurch", "Taupō", "Nelson"),
          "nz_servo_puk": ("Wellington", "Tauranga", "Timaru", "Kaitāia"), "nz_servo": ("Huntly", "Gore", "Westport", "Taumarunui"),
          "nz_servo_ponga": ("Rotorua", "Hokitika", "Kaikōura")}
PADS = {"nz_gang_pad_mob": ("Hastings", "Gisborne"), "nz_gang_pad_bp": ("Wellington", "Whakatāne"), "nz_gang_pad_hh": ("Auckland", "Whangārei"),
        "nz_gang_pad_tm": ("Rotorua", "Hamilton"), "nz_gang_pad_rk": ("Timaru", "Christchurch")}
BRICK = ("Hamilton", "Tauranga", "Christchurch", "Ashburton", "Cambridge", "Te Awamutu", "Masterton", "Invercargill", "Whangārei", "Palmerston North",
         "Blenheim", "Matamata", "Queenstown", "Hāwera", "New Plymouth", "Taupō")
ROWS = ("Auckland", "Auckland", "Hamilton", "Christchurch", "Christchurch", "Wellington", "Tauranga", "Queenstown")
JOBS = ([(m, t, "highway", 0.3, 3.5, 1.6) for m, ts in SERVOS.items() for t in ts]
        + [(m, t, "street", 0.3, 1.5, 1.6) for m, ts in PADS.items() for t in ts]
        + [("nz_townhouses", t, "street", 0.1, 1.3, 1.5) for t in ROWS]
        + [("nz_house_brick", t, "street", 0.3, 1.5, 1.6) for t in BRICK]
        + [("nz_house_baldwin", "Dunedin", "street", 0.1, 2.0, 2.2)] * 3)
PLANE = (("nose", 0, 23), ("middle", 0, 3), ("tail", 0, -19), ("wing_l", -20, 2), ("wing_r", 20, 2))
AIRPORT = (16666.9, 20540.3)
MINES = (("Thames", 1500), ("Westport", 2500))     # Coromandel and the West Coast
EXTRAS = {"nz_servo_kp": "nz_servo_sign_kp", "nz_servo_zed": "nz_servo_sign_zed", "nz_servo_puk": "nz_servo_sign_puk", "nz_servo": "nz_servo_sign"}


def river(x: float, z: float, reach: int = 60) -> bool:
    """Is there water painted on the ground picture within reach? Rivers have no water surface, only the picture."""
    x0, top = int(x) - reach, int(GRID * CELL - z) - reach
    for i in range(x0 // 400, (x0 + 2 * reach) // 400 + 1):
        for j in range(top // 400, (top + 2 * reach) // 400 + 1):
            a = tile(i, j)[max(top - j * 400, 0):max(top + 2 * reach - j * 400, 0), max(x0 - i * 400, 0):max(x0 + 2 * reach - i * 400, 0)]
            if a.size and (a[..., 2].astype(int) > a[..., 1].astype(int) + 4).any():
                return True
    return False


@lru_cache(maxsize=400)
def tile(i: int, j: int) -> np.ndarray:
    with Image.open(LAYERS / f"S_{i:03d}_{j:03d}_lco.png") as im:
        return np.asarray(im.convert("RGB"))[56:456, 56:456]


def main() -> None:
    wrp, loot, sizes = sys.argv[1:4]
    write = "--write" in sys.argv
    w = World(wrp)
    size = {k.removeprefix("Land_"): (*v["x"], *v["z"]) for k, v in json.load(open(sizes, encoding="utf-8")).items()}
    net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))
    with open(ROOT / "source" / "towns.csv", encoding="utf-8") as f:
        towns = {r["name"]: (float(r["x"]), float(r["y"]), float(r["radius"])) for r in csv.DictReader(f)}
    main_roads = [c["p"] for c in lines(net)]
    hp, ht = np.vstack(main_roads), np.vstack([facing(q) for q in main_roads])
    streets, solids = Roads(), Solids(w)
    small = [q for q in net["roads"] if q["kind"] == "street"]
    from highways import resample
    sl = [resample(np.array([a[:2] for a in q["points"]], float)) for q in small if len(q["points"]) > 1]
    sl = [q for q in sl if len(q) > 5]
    sp, st = np.vstack(sl), np.vstack([facing(q) for q in sl])
    line = {"highway": (hp, ht, cKDTree(hp), 4.6), "street": (sp, st, cKDTree(sp), 3.0)}
    rails = cKDTree(np.vstack([p for p, _ in rail_plan(net)]))
    highway = line["highway"][2]
    water = cKDTree([(o["m"][9], o["m"][11]) for o in w.objs if "aotearoa_water" in stem(o)])
    poles = cKDTree([(o["m"][9], o["m"][11]) for o in w.objs if stem(o).startswith("power_pole")])
    ground = w.h.astype(np.float64)
    before, was = w.h.copy(), {id(o): o["m"][10] - w.ground(o["m"][9], o["m"][11]) for o in w.objs}
    have = [(stem(o), o["m"][9], o["m"][11]) for o in w.objs if stem(o) in size]
    tag = next(o["tag"] for o in w.objs if stem(o) == "nz_beehive")
    nid = max(o["id"] for o in w.objs)
    new, lots, done = [], [], Counter()

    def inside(p: np.ndarray, c, ax, hx, hz) -> bool:
        d = p - c
        return bool(((np.abs(d @ ax) <= hx) & (np.abs(d @ np.array([-ax[1], ax[0]])) <= hz)).any())

    def free(c: np.ndarray, out: np.ndarray, hx: float, hz: float, most: float, skirt: float = 0.8):
        """Level for a lot with its middle at c and its front facing out, or None."""
        ax = np.array([out[1], -out[0]])
        r = math.hypot(hx, hz) + 3
        if water.query(c)[0] < r + 8:
            return None
        for tree, room in ((highway, 5.2), (rails, 4.5), (poles, 0.5)):
            i = tree.query_ball_point(c, r + room)
            if i and inside(tree.data[i], c, ax, hx + room, hz + room):
                return None
        if len(streets.inside(*c, ax, hx + skirt, hz + skirt)):
            return None
        box = corners(*c, ax, hx + skirt, hz + skirt)
        if solids.hit(box) or any(math.dist(c, q[0]) < r + math.hypot(*q[3:5]) for q in lots):
            return None
        n = np.array([-ax[1], ax[0]])
        h = heights(ground, np.array([c + a * hx * ax + b * hz * n for a in np.linspace(-1, 1, 7) for b in np.linspace(-1, 1, 7)]))
        return None if h.min() < 1.5 or np.ptp(h) > most else (float(np.median(h)), float(np.ptp(h)))

    def add(name: str, x: float, y: float, z: float, heading: float) -> dict:
        nonlocal nid
        nid += 1
        o = {"m": matrix(x, y, z, heading), "id": nid, "tag": tag, "path": model(name)}
        new.append(o)
        done[name] += 1
        return o

    def lot(c, ax, out, hx, hz, level):
        lots.append((c, ax, out, hx, hz, level))

    for name, town, kind, near, far, most in JOBS:
        cx, cz, radius = towns[town]
        wanted = sum(1 for j in JOBS if j[0] == name and j[1] == town)
        here = sum(1 for n, x, z in have if n == name and math.dist((x, z), (cx, cz)) < far * radius + 60)
        if here + sum(1 for o in new if stem(o) == name and math.dist(o["m"][9:12:2], (cx, cz)) < far * radius + 60) >= wanted:
            continue
        x0, x1, z0, z1 = size[name]
        mid, hx, hz = np.array([(x0 + x1) / 2, (z0 + z1) / 2]), (x1 - x0) / 2, (z1 - z0) / 2
        p, t, tree, edge = line[kind]
        best = None
        for i in sorted(tree.query_ball_point((cx, cz), far * radius + 20))[::3]:
            d = math.dist(p[i], (cx, cz)) / radius
            if d < near:
                continue
            for side in (1, -1):
                out = side * np.array([-t[i][1], t[i][0]])  # from the lot towards the road
                for back in (1.5, 3.0, 5.0, 8.0, 12.0):
                    c = p[i] - out * (edge + back + hz)
                    cost = back + 6 * d
                    if best is not None and cost >= best[0]:
                        break
                    got = free(c, out, hx, hz, most)
                    if got is None:
                        continue
                    cost += 6 * got[1]
                    if best is None or cost < best[0]:
                        best = (cost, c, out, got[0], got[1], back)
        if best is None:
            print(f"  no lot for {name} at {town}")
            continue
        _, c, out, level, relief, back = best
        ax = np.array([out[1], -out[0]])
        at = c - mid[0] * ax - mid[1] * out
        heading = math.degrees(math.atan2(out[0], out[1])) % 360
        add(name, float(at[0]), level + 0.02, float(at[1]), heading)
        lot(c, ax, out, hx, hz, level)
        if name in EXTRAS:      # price sign by the road, on the lot's front corner
            s = at + ax * (x1 - 1.0) + out * (z1 - 1.3)
            add(EXTRAS[name], float(s[0]), level + 0.02, float(s[1]), heading)
            s = at + ax * (x1 - 1.6) + out * (z0 + 1.6)
            if name == "nz_servo":
                add("nz_servo_skip", float(s[0]), level + 0.02, float(s[1]), heading + 90)
        print(f"  {name:18} {town:17} {at[0]:8.1f} {at[1]:8.1f} facing {heading:3.0f}, {back:g} m back, ground uneven by {relief:.1f} m")

    if not any(n.startswith("nz_a380") for n, _, _ in have):
        best = None
        for dx in range(-420, 421, 12):
            for dz in range(-620, 621, 12):
                for deg in range(0, 180, 30):
                    c = np.array([AIRPORT[0] + dx, AIRPORT[1] + dz])
                    cost = math.hypot(dx, dz) + (0 if abs(dx) > 62 else 300)     # beside the runway, not on it
                    if best is not None and cost >= best[0]:
                        continue
                    a = math.radians(deg)
                    got = free(c, np.array([math.sin(a), math.cos(a)]), 41, 38, 3.0)
                    if got and cost + 60 * got[1] < (best[0] if best else 1e9):
                        best = (cost + 60 * got[1], c, deg, got)
        if best is None:
            print("  no room for the A380")
        else:
            _, c, deg, (level, relief) = best
            a = math.radians(deg)
            out, ax = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
            for part, e, n in PLANE:
                q = c + ax * e + out * n
                add("nz_a380_" + part, float(q[0]), level + 0.02, float(q[1]), deg)
            lot(c, ax, out, 41, 38, level)
            print(f"  A380 at {c[0]:.0f} {c[1]:.0f} facing {deg}, ground uneven by {relief:.1f} m")

    for town, reach in MINES:
        cx, cz, _ = towns[town]
        if any(n == "nz_gold_mine" and math.dist((x, z), (cx, cz)) < reach + 50 for n, x, z in have):
            continue
        x0, x1, z0, z1 = size["nz_gold_mine"]
        best = None
        ways = np.vstack([streets.p, hp])
        way = cKDTree(ways)
        for dx in range(-reach, reach + 1, 20):
            for dz in range(-reach, reach + 1, 20):
                c = np.array([cx + dx, cz + dz], float)
                if math.hypot(dx, dz) > reach or way.query(c)[0] > 260 or way.query(c)[0] < 35:
                    continue
                ring = heights(ground, np.array([c + 27 * np.array([math.sin(k), math.cos(k)]) for k in np.linspace(0, 2 * math.pi, 24, endpoint=False)]))
                up = 2 * math.pi * int(ring.argmax()) / 24
                out = -np.array([math.sin(up), math.cos(up)])           # its back to the hill
                rise = ring.max() - float(heights(ground, c[None])[0])
                if rise < 7:
                    continue
                got = free(c, out, 11, 16, 7.0)
                if got is None:
                    continue
                cost = 3 * got[1] - 2 * min(rise, 14)
                if (best is None or cost < best[0]) and not river(*c):
                    best = (cost, c, out, got, rise)
        if best is None:
            print("  no hillside for a mine near", town)
            continue
        _, c, out, (level, relief), rise = best
        ax = np.array([out[1], -out[0]])
        heading = math.degrees(math.atan2(out[0], out[1])) % 360
        level = float(np.median(heights(ground, np.array([c + out * 15 + ax * k for k in (-8, -4, 0, 4, 8)]))))   # level with the ground in front
        add("nz_gold_mine", float(c[0]), level + 0.02, float(c[1]), heading)
        q = c + ax * 9 + out * 13
        add("nz_mine_wheel", float(q[0]), level + 0.02, float(q[1]), heading + 35)
        lot(c, ax, out, 11, 16, level)
        print(f"  gold mine near {town} at {c[0]:.0f} {c[1]:.0f} facing {heading:.0f}, hill {rise:.0f} m behind, ground uneven by {relief:.1f} m")

    # level the lots, easing out over 9 m but never under a road, rail or building
    fixed = cKDTree(np.vstack([streets.p, hp, rails.data]))
    boxes = cKDTree(solids.tree.data)
    for c, ax, out, hx, hz, level in lots:
        r = math.hypot(hx, hz) + 9 + CELL
        for i in range(int((c[1] - r) / CELL), int((c[1] + r) / CELL) + 2):
            for j in range(int((c[0] - r) / CELL), int((c[0] + r) / CELL) + 2):
                q = np.array([j * CELL, i * CELL])
                d = q - c
                gap = math.hypot(max(abs(d @ ax) - hx, 0), max(abs(d @ out) - hz, 0))
                share = min(max(1 - (gap - CELL) / 9, 0), 1)     # one whole sample past the edge is level, so the lot itself is
                if share <= 0 or (gap > 0 and fixed.query(q)[0] < 7.5):
                    continue
                if gap > CELL and boxes.query(q)[0] < 14:
                    continue
                share = share * share * (3 - 2 * share)
                w.h[i, j] = w.h[i, j] * (1 - share) + level * share
    mids = cKDTree([q[0] for q in lots]) if lots else None
    keep, cleared = [], 0
    for o in w.objs:
        x, z, low, name = o["m"][9], o["m"][11], o["path"].lower(), stem(o)
        near = mids.query_ball_point((x, z), 75) if mids else []
        gone = False
        for k in near:
            c, ax, out, hx, hz, _ = lots[k]
            d = np.array([x, z]) - c
            if abs(d @ ax) < hx + 1 and abs(d @ out) < hz + 1 and ("\\plants" in low or low.startswith("nzbush") or "\\rocks" in low
                                                                  or name.startswith(("wall_", "lamp_", "wreck_", "stone", "rock_"))):
                gone = True
        if gone:
            cleared += 1
            continue
        if near:
            o["m"][10] = w.ground(x, z) + was[id(o)]
        keep.append(o)
    w.objs = keep + new
    print(dict(done))
    print(f"{len(new)} placed, {cleared} plants, fences and lamps cleared, {int((np.abs(w.h - before) > 0.05).sum())} ground samples changed")
    if write:
        w.save(wrp)
        text = open(loot, encoding="utf-8").read()
        rows = ""
        for o in new:
            h = (yaw(o) + 180) % 360 - 180
            a = (90 - h + 180) % 360 - 180
            rows += (f'    <group name="Land_{stem(o)}" pos="{o["m"][9]:.6f} {o["m"][10]:.6f} {o["m"][11]:.6f}" '
                     f'rpy="-0.000000 0.000000 {h:.6f}" a="{a:.6f}" />\n')
        open(loot, "w", encoding="utf-8", newline="\n").write(text.replace("</map>", rows + "</map>"))
        print("written")


if __name__ == "__main__":
    main()
