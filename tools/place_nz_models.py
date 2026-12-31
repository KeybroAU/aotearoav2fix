"""Put the finished NZ buildings and the full-size Sky Tower on the map.

    python place_nz_models.py            say what would change
    python place_nz_models.py --write    change world/aotearoa.wrp, mapgrouppos.xml and the heightmap preview

The models live in their own packs, KeybroNZBuildings.pbo and KeybroNZSkyTower.pbo, which pack_mod.py puts in
@Aotearoa/addons beside aotearoa.pbo. The four old buildings share origin and footprint with their
replacements, so they swap in place. The three houses take the place of some one-storey vanilla houses.
Running it twice changes nothing the second time.
"""
from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from wrp import CELL, GRID, World, matrix, stem, yaw

MAP_DIR = Path(__file__).resolve().parents[1]
WRP = MAP_DIR / "world" / "aotearoa.wrp"
POS = MAP_DIR / "mission" / "dayzOffline.aotearoa" / "mapgrouppos.xml"
SHIFT = 0.0  # metres from the south-west corner to the first height sample, measured in game (SurfaceY)
SWAP = {"bach": "nz_bach", "doc_hut": "nz_doc_hut", "woolshed": "nz_woolshed", "dairy": "nz_dairy",
        "beehive": "nz_beehive", "hobbit_hole": "nz_hobbit_hole"}
HOUSES = ("nz_house_1870s", "nz_house_california", "nz_house_english")
HOUSE_HALF = (5.2, 6.0)
PER_HOUSE = 40
HOUSE_GAP_M = 45.0  # between two houses of the same kind
TOWER = (("base", 0.0, 0), ("shaft", 43.4611, 0), ("shaft", 79.5537, 180), ("shaft", 115.6463, 0),
         ("pod", 151.7389, 0), ("deck", 180.613, 0), ("spire", 211.5, 0))
TOWER_R = 23.0
LANDMARKS = ("nz_chateau", "nz_ferry_1", "nz_ferry_2", "nz_ferry_3", "nz_ferry_4", "nz_cape_light",
             "nz_good_shepherd", "nz_stirling_point", "nz_cathedral", "nz_parliament", "nz_harbour_span", "nz_harbour_end", "nz_harbour_mid")  # these hold loot
AUCKLAND = (17178.1, 20146.9)


def model(name: str) -> str:
    pack = "KeybroNZSkyTower" if name.startswith("nz_skytower") else "KeybroNZBuildings"
    return f"{pack}\\{name}\\{name}.p3d"


def road_points() -> np.ndarray:
    out = []
    data = json.loads((MAP_DIR / "source" / "roads.json").read_text(encoding="utf-8"))
    for road in data["roads"] if isinstance(data, dict) else data:
        p = np.array(road["points"], float)[:, :2]
        for a, b in zip(p, p[1:]):
            n = max(1, int(math.dist(a, b) / 3))
            out += [a + (b - a) * k / n for k in range(n)]
    return np.array(out)


def footprint(w: World, x: float, z: float, heading: float, hx: float, hz: float) -> list[float]:
    a = math.radians(heading)
    c, s = math.cos(a), math.sin(a)
    return [w.ground(x + u * c + v * s, z - u * s + v * c, SHIFT)
            for u in np.linspace(-hx, hx, 7) for v in np.linspace(-hz, hz, 7)]


def flatten_disc(w: World, x: float, z: float, radius: float, level: float, blend: float) -> None:
    reach = radius + blend
    for r in range(int((z - reach) / CELL), int((z + reach) / CELL) + 2):
        for c in range(int((x - reach) / CELL), int((x + reach) / CELL) + 2):
            d = math.hypot(c * CELL + SHIFT - x, r * CELL + SHIFT - z)
            t = min(max(1 - (d - radius) / blend, 0.0), 1.0)
            t = t * t * (3 - 2 * t)
            w.h[r, c] = w.h[r, c] * (1 - t) + level * t


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    w = World(WRP)
    before = w.h.copy()
    done = Counter()
    groups: dict[tuple[float, float], tuple[str, dict]] = {}  # old group position -> (new class, object)
    roads = road_points()
    road_tree = cKDTree(roads)
    new_tag = next((o["tag"] for o in w.objs if stem(o) == "hobbit_hole"), 0x1A9EE00)

    for o in w.objs:
        if stem(o) in SWAP and not o["path"].startswith("KeybroNZ"):
            name = SWAP[stem(o)]
            o["path"] = model(name)
            groups[round(o["m"][9], 1), round(o["m"][11], 1)] = ("Land_" + name, o)
            done[name] += 1

    # Houses: only on ground already flat under the whole house, spread out, front door to the nearest road.
    if not any(stem(o) in HOUSES for o in w.objs):
        spots = []
        for o in w.objs:
            if not re.fullmatch(r"house_1w0[12456]", stem(o)):
                continue
            x, z = o["m"][9], o["m"][11]
            dist, i = road_tree.query((x, z))
            want = math.degrees(math.atan2(roads[i][0] - x, roads[i][1] - z))
            heading = yaw(o) + 90 * round((want - yaw(o)) / 90)
            g = footprint(w, x, z, heading, *HOUSE_HALF)
            if max(g) - min(g) <= 0.3 and min(g) > 1.5 and dist < 60:
                spots.append((x, z, heading % 360, max(g), o))
        order = np.random.default_rng(64).permutation(len(spots))
        placed: dict[str, list] = {h: [] for h in HOUSES}
        for k in order:
            x, z, heading, top, o = spots[k]
            name = min(HOUSES, key=lambda h: len(placed[h]))
            if len(placed[name]) >= PER_HOUSE:
                break
            if any(math.hypot(x - a, z - b) < HOUSE_GAP_M for a, b in placed[name]):
                continue
            placed[name].append((x, z))
            groups[round(x, 1), round(z, 1)] = ("Land_" + name, o)
            o["path"], o["tag"], o["m"] = model(name), new_tag, matrix(x, top, z, heading)
            done[name] += 1
        print("house spots flat enough", len(spots))
        plants = [o for o in w.objs if "\\plants" in o["path"].lower()]
        plant_tree = cKDTree([(o["m"][9], o["m"][11]) for o in plants])
        drop = set()
        for name, o in groups.values():
            if name.removeprefix("Land_") not in HOUSES:
                continue
            a = math.radians(yaw(o))
            for i in plant_tree.query_ball_point((o["m"][9], o["m"][11]), 9):
                dx, dz = plants[i]["m"][9] - o["m"][9], plants[i]["m"][11] - o["m"][11]
                if (abs(dx * math.cos(a) - dz * math.sin(a)) < HOUSE_HALF[0] + 0.5
                        and abs(dx * math.sin(a) + dz * math.cos(a)) < HOUSE_HALF[1] + 0.5):
                    drop.add(id(plants[i]))
        w.objs = [o for o in w.objs if id(o) not in drop]
        done["trees cleared for the houses"] = len(drop)

    # Sky Tower: the old 120 m model goes; the new one needs a clear disc in central Auckland.
    if not any(stem(o).startswith("nz_skytower") for o in w.objs):
        old = [o for o in w.objs if stem(o) == "sky_tower"]
        w.objs = [o for o in w.objs if stem(o) != "sky_tower"]
        built = [o for o in w.objs if "\\plants" not in o["path"].lower() and "\\rocks" not in o["path"].lower()]
        tree = cKDTree([(o["m"][9], o["m"][11]) for o in built])
        best = None
        for dx in range(-320, 321, 4):
            for dz in range(-320, 321, 4):
                x, z = AUCKLAND[0] + dx, AUCKLAND[1] + dz
                if tree.query((x, z))[0] < TOWER_R + 1 or road_tree.query((x, z))[0] < TOWER_R + 5:
                    continue
                if any(math.hypot(built[i]["m"][9] - x, built[i]["m"][11] - z) < TOWER_R + 14
                       for i in tree.query_ball_point((x, z), TOWER_R + 14)
                       if re.search(r"\\(houses|residential|industrial|specific|military|rail)\\", built[i]["path"].lower())
                       and "lamp" not in stem(built[i])):
                    continue
                g = [w.ground(x + TOWER_R * math.cos(t), z + TOWER_R * math.sin(t), SHIFT) for t in np.linspace(0, 6, 13)]
                if min(g) < 1.5:
                    continue
                score = math.hypot(dx, dz) + 60 * (max(g) - min(g))
                if best is None or score < best[0]:
                    best = (score, x, z, max(g), min(g))
        if not best:
            raise SystemExit("no clear spot for the Sky Tower")
        _, x, z, hi, lo = best
        level = (hi + lo) / 2
        i = road_tree.query((x, z))[1]
        heading = math.degrees(math.atan2(roads[i][0] - x, roads[i][1] - z)) % 360
        print(f"Sky Tower at {x:.1f} {z:.1f}, ground {lo:.2f}..{hi:.2f} levelled to {level:.2f}, facing {heading:.0f}")
        keep = []
        for o in w.objs:  # plants and rocks on the pad
            if math.hypot(o["m"][9] - x, o["m"][11] - z) < TOWER_R and o not in built:
                done["plants cleared for the tower"] += 1
            else:
                keep.append(o)
        w.objs = keep
        flatten_disc(w, x, z, TOWER_R + 3, level, 14)
        for o in w.objs:  # keep whatever stands on the blended edge at the same height above the ground
            ox, oz = o["m"][9], o["m"][11]
            if math.hypot(ox - x, oz - z) < TOWER_R + 26:
                a = w.ground(ox, oz, SHIFT)
                now, w.h = w.h, before
                b = w.ground(ox, oz, SHIFT)
                w.h = now
                o["m"][10] += a - b
        nid = max(o["id"] for o in w.objs) + 1
        for n, (part, up, turn) in enumerate(TOWER):
            o = {"m": matrix(x, level + up, z, heading + turn), "id": nid + n, "tag": new_tag, "path": model("nz_skytower_" + part)}
            w.objs.append(o)
            if part in ("base", "deck"):
                key = (round(old[0]["m"][9], 1), round(old[0]["m"][11], 1)) if part == "base" and old else (o["id"], 0)
                groups[key] = ("Land_nz_skytower_" + part, o)
            done["tower pieces"] += 1
    print(dict(done))

    # Loot groups: rename and move the ones above, then make every angle agree with its building.
    text = POS.read_text(encoding="utf-8")
    line = re.compile(r'( *)<group name="([^"]+)" pos="(\S+) (\S+) (\S+)" rpy="(\S+) (\S+) (\S+)" a="(\S+)" />\n')
    objs = [o for o in w.objs if "\\plants" not in o["path"].lower() and "\\rocks" not in o["path"].lower()]
    tree = cKDTree([(o["m"][9], o["m"][11]) for o in objs])
    fixed = Counter()
    used = set()

    def entry(name: str, o: dict) -> str:
        h = (yaw(o) + 180) % 360 - 180
        a = (90 - h + 180) % 360 - 180
        return (f'    <group name="{name}" pos="{o["m"][9]:.6f} {o["m"][10]:.6f} {o["m"][11]:.6f}" '
                f'rpy="-0.000000 0.000000 {h:.6f}" a="{a:.6f}" />\n')

    def redo(m: re.Match) -> str:
        name, x, y, z = m[2], float(m[3]), float(m[4]), float(m[5])
        key = next((k for k in groups if abs(k[0] - x) < 0.6 and abs(k[1] - z) < 0.6), None)
        if key and re.search(r"Land_(House_1W0|bach|doc_hut|woolshed|dairy|beehive|hobbit_hole|sky_tower)", name):
            used.add(key)
            fixed["moved to the new models"] += 1
            return entry(*groups[key])
        want = name.lower().removeprefix("land_")
        near = [objs[i] for i in tree.query_ball_point((x, z), 1.5) if stem(objs[i]) == want]
        if not near:
            fixed["removed, no building there: " + name] += 1
            return ""
        o = min(near, key=lambda q: math.dist(q["m"][9:12], (x, y, z)))
        h, a = float(m[8]), float(m[9])
        if abs(o["m"][1]) + abs(o["m"][3]) > 1e-3:  # tilted: leave the game's own numbers
            return m[0]
        off = max(abs((h - yaw(o) + 180) % 360 - 180), abs((a - 90 + yaw(o) + 180) % 360 - 180))
        if off > 1 or abs(y - o["m"][10]) > 0.05:
            fixed["angle or height corrected: " + name] += 1
            return entry(name, o)
        return m[0]

    text = line.sub(redo, text)
    extra = "".join(entry(*groups[k]) for k in groups if k not in used)
    listed = [(m[2].lower(), float(m[3]), float(m[5])) for m in line.finditer(text + extra)]
    for o in objs:  # landmarks from place_nz_landmarks.py
        if stem(o) in LANDMARKS and not any(n == "land_" + stem(o) and math.hypot(x - o["m"][9], z - o["m"][11]) < 1
                                            for n, x, z in listed):
            extra += entry("Land_" + stem(o), o)
    text = text.replace("</map>", extra + "</map>")
    fixed["added"] = extra.count("<group")
    print(dict(fixed))
    if not args.write:
        print("dry run, nothing written")
        return
    POS.write_text(text, encoding="utf-8", newline="\n")
    w.save(WRP)
    from PIL import Image  # the preview follows every tool that changed the ground, so compare it with the world

    meta = json.loads((MAP_DIR / "source" / "heightmap.json").read_text(encoding="utf-8"))
    lo, hi = float(meta["png_black_m"]), float(meta["png_white_m"])
    png = np.flipud(np.rint(np.clip((w.h - lo) / (hi - lo), 0, 1) * 65535).astype(np.uint16))
    path = MAP_DIR / "source" / "heightmap_4096.png"
    if not path.exists() or not np.array_equal(np.array(Image.open(path)), png):
        Image.fromarray(png).save(path)
    print("written")


if __name__ == "__main__":
    main()
