"""Add lived-in filler: town yard fences, roadside guardrails, forest deadfall and beach rocks.

    python fill_lived.py IN.wrp OUT.wrp

A second run takes the previous filler out first. Ids start at FIRST_ID. Fences and rails are leaned with the
ground. Nothing goes on a road, a railway, in the sea, or through a building. Run list_fences.py afterwards.
"""
from __future__ import annotations

import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

from highways import lines as highway_lines
from smooth_roads import ROOT, road_samples
from tidy_roads import lean
from wrp import CELL, GRID, World, matrix, stem, yaw

FIRST_ID = 0x30000000
ID_SPAN = 0x08000000
COLOURS = {"beach": 0xFFE68C, "bush": 0x145A1E, "pine": 0x3C6E46}
PALING = "dz\\structures\\walls\\wall_wood2_5_nolc.p3d"
RAIL = "dz\\structures\\walls\\wall_railing_1.p3d"
HOUSES = ("house_", "nz_house_", "nz_bach")
LOGS = (
    ("dz\\plants\\tree\\d_fagussylvatica_fallenb.p3d", 0.08),
    ("dz\\plants\\tree\\d_fagussylvatica_fallenc.p3d", 0.06),
    ("dz\\plants\\tree\\d_pinussylvestris_fallen.p3d", 0.08),
    ("dz\\plants\\tree\\d_fagussylvatica_stump.p3d", 0.04),
    ("dz\\plants\\tree\\d_pinussylvestris_stump.p3d", 0.04),
)
BEACH_ROCKS = ("stone1", "stone2", "stone3", "stone4", "stone5", "rock_apart2")


def model_box(path: Path) -> tuple[float, float]:
    """Lowest point and half length, from the min/max box in the model header."""
    raw = path.read_bytes()[:200]
    for off in (96, 92):
        box = struct.unpack_from("<6f", raw, off)
        if box[0] < box[3] and box[1] < box[4] and box[2] < box[5] and max(abs(v) for v in box) < 40:
            return box[1], max(box[3] - box[0], box[5] - box[2]) / 2
    raise RuntimeError(path)


def rock_half_up(name: str) -> float:
    """How far a rock's origin sits above its lowest point, read the same way as fill_land.py."""
    raw = Path(f"P:/dz/rocks/{name}.p3d").read_bytes()[:4000]
    for a in range(8, 60):
        c = struct.unpack_from("<I", raw, a)[0]
        if 1 < c < 40 and a + 76 + 4 * c < len(raw):
            res = struct.unpack_from(f"<{c}f", raw, a + 4)
            if all(0 <= q < 1e17 for q in res) and res[0] < 100 and max(res) >= 1000:
                return -struct.unpack_from("<6f", raw, a + 52 + 4 * c)[1]
    raise RuntimeError(name)


def main() -> None:
    src, dst = sys.argv[1:3]
    w = World(src)
    w.objs = [o for o in w.objs if not FIRST_ID <= o["id"] < FIRST_ID + ID_SPAN]
    tag = Counter(o["tag"] for o in w.objs).most_common(1)[0][0]
    rng = np.random.default_rng(20270102)
    new: list[dict] = []
    count = Counter()

    Image.MAX_IMAGE_PIXELS = None
    mask = np.asarray(Image.open("P:/maps/aotearoa/source/mask_4096.png").convert("RGB"))[::-1].astype(int)
    mask = mask[..., 0] * 65536 + mask[..., 1] * 256 + mask[..., 2]
    beach = mask == COLOURS["beach"]
    forest = (mask == COLOURS["bush"]) | (mask == COLOURS["pine"])
    shore = ndimage.distance_transform_edt(w.h > 0.3) * CELL

    net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))
    road_p, road_d, road_half, road_kind = [], [], [], []
    ways = list(net["roads"]) + [{"kind": "highway", "points": c["p"].tolist()} for c in highway_lines(net)]
    for q in ways:
        s = road_samples(q, 2.0)
        if s is None:
            continue
        road_p.append(s[0])
        road_d.append(s[1])
        road_half.append(np.full(len(s[0]), net["kinds"][q["kind"]]["width"] / 2))
        road_kind.append(np.full(len(s[0]), {"street": 0, "track": 1, "gravel": 2, "highway": 3}[q["kind"]]))
    road_p, road_d = np.vstack(road_p), np.vstack(road_d)
    road_half, road_kind = np.concatenate(road_half), np.concatenate(road_kind)
    t_road = cKDTree(road_p)
    track = np.array([(o["m"][9], o["m"][11]) for o in w.objs if stem(o).startswith("rail_")], float)
    t_rail = cKDTree(track) if len(track) else None

    houses, solids = [], []
    fences, rails = [], []
    for o in w.objs:
        n = stem(o)
        x, z = o["m"][9], o["m"][11]
        if n.startswith(HOUSES) or n in ("nz_townhouses", "nz_dairy", "nz_woolshed"):
            houses.append((x, z, yaw(o), n))
        if n.startswith(("wall_", "stone", "rock_")) or "\\plants\\" in o["path"].lower():
            continue
        if n.startswith(("lamp", "power_pole", "rail_")):
            continue
        solids.append((x, z))
    t_house = cKDTree([(h[0], h[1]) for h in houses])
    t_solid = cKDTree(solids) if solids else None
    for o in w.objs:
        if stem(o) in ("wall_wood2_5_nolc", "wall_woodf_5", "wall_fen1_5"):
            fences.append((o["m"][9], o["m"][11]))
        elif stem(o) == "wall_railing_1":
            rails.append((o["m"][9], o["m"][11]))
    t_fence = cKDTree(fences) if fences else None
    t_guard = cKDTree(rails) if rails else None

    def ground_ok(x, z):
        return 20 < x < 25580 and 20 < z < 25580 and w.ground(x, z) > 1.1

    def road_clear(x, z, extra):
        d, j = t_road.query((x, z))
        if d < road_half[j] + extra:
            return False
        if t_rail is not None and t_rail.query((x, z))[0] < 4.0:
            return False
        return True

    def add(path, x, y, z, heading):
        o = {"m": matrix(x, y, z, heading), "id": FIRST_ID + len(new), "tag": tag, "path": path}
        new.append(o)
        return o

    def along_x(vx, vz):
        """Heading that lays the fence panel's long side, its model x, along (vx, vz)."""
        return math.degrees(math.atan2(-vz, vx))

    # Town yards: palings on the back and both sides, open to the street.
    for x, z, turn, name in houses:
        if name == "nz_townhouses":
            continue
        if t_fence is not None and t_fence.query((x, z))[0] < 9.0:
            continue
        d, j = t_road.query((x, z))
        if d > 42:
            continue
        to_road = road_p[j] - np.array([x, z])
        front = math.degrees(math.atan2(to_road[0], to_road[1]))
        fx, fz = math.sin(math.radians(front)), math.cos(math.radians(front))
        rx, rz = fz, -fx
        depth = 8.2 if name.startswith("nz_") else 7.4
        spots = []
        for k in range(-2, 3):
            spots.append((x - fx * depth + rx * k * 5.0, z - fz * depth + rz * k * 5.0, along_x(rx, rz)))
        for side in (-1.0, 1.0):
            for k in (-1, 0):
                spots.append((x + side * rx * depth + fx * k * 5.0, z + side * rz * depth + fz * k * 5.0, along_x(fx, fz)))
        placed = 0
        for px, pz, fence_h in spots:
            if not ground_ok(px, pz) or not road_clear(px, pz, 2.2):
                continue
            if t_house.query((px, pz))[0] < 4.6:
                continue
            if t_solid is not None and t_solid.query((px, pz))[0] < 2.4:
                continue
            if t_fence is not None and t_fence.query((px, pz))[0] < 2.2:
                continue
            o = add(PALING, px, 0.0, pz, fence_h)
            lean(w, o, 0, 2.5, 0.01)
            placed += 1
            fences.append((px, pz))
        if placed:
            count["town fence"] += placed
            t_fence = cKDTree(fences)

    # Guardrails on highways and gravel roads where the ground falls away, on bends, and on bridge approaches.
    rail_pts = list(rails)
    for q in ways:
        if q["kind"] not in ("highway", "gravel"):
            continue
        s = road_samples(q, 2.4)
        if s is None:
            continue
        pts, direction = s[0], s[1]
        half = net["kinds"][q["kind"]]["width"] / 2 + 1.0
        heading = np.degrees(np.arctan2(direction[:, 0], direction[:, 1]))
        bend = np.zeros(len(pts))
        if len(pts) > 8:
            dh = (heading[8:] - heading[:-8] + 180) % 360 - 180
            bend[4:-4] = np.abs(dh)
        for i, (x, z) in enumerate(pts):
            tx, tz = direction[i]
            for side in (1.0, -1.0):
                px, pz = x + side * half * tz, z - side * half * tx
                if not ground_ok(px, pz) or not road_clear(px, pz, 0.7):
                    continue
                ox, oz = x + side * (half + 6.0) * tz, z - side * (half + 6.0) * tx
                drop = w.ground(x, z) - w.ground(ox, oz)
                if drop < 1.5 and bend[i] < 14:
                    continue
                if t_guard is not None and t_guard.query((px, pz))[0] < 2.2:
                    continue
                if t_guard is not None and t_guard.query((px, pz))[0] < 2.0:
                    continue
                if t_solid is not None and t_solid.query((px, pz))[0] < 3.0:
                    continue
                if t_house.query((px, pz))[0] < 6.0:
                    continue
                o = add(RAIL, px, 0.0, pz, float(heading[i]))
                lean(w, o, 6, 1.2, 0.41)
                rail_pts.append((px, pz))
                count["guardrail"] += 1
                if count["guardrail"] % 250 == 0:
                    t_guard = cKDTree(rail_pts)
        t_guard = cKDTree(rail_pts) if rail_pts else t_guard

    # Deadfall in bush and pine, clear of roads and houses.
    log_box = {path: model_box(Path("P:/") / path.replace("\\", "/")) for path, _ in LOGS}
    step = 18.0
    xs = np.arange(step / 2, 25600, step)
    X, Z = (a.ravel() for a in np.meshgrid(xs, xs))
    X = X + rng.uniform(-0.45, 0.45, len(X)) * step
    Z = Z + rng.uniform(-0.45, 0.45, len(Z)) * step
    rr = np.clip(np.rint(Z / CELL).astype(int), 0, GRID - 1)
    cc = np.clip(np.rint(X / CELL).astype(int), 0, GRID - 1)
    keep = forest[rr, cc] & (rng.random(len(X)) < 0.34)
    X, Z = X[keep], Z[keep]
    dead = []
    t_dead = None
    for x, z in zip(X, Z):
        if not ground_ok(x, z) or not road_clear(x, z, 7.0):
            continue
        if t_house.query((x, z))[0] < 10:
            continue
        if any((x - a) ** 2 + (z - b) ** 2 < 49 for a, b in dead[-40:]):
            continue
        if t_dead is not None and t_dead.query((x, z))[0] < 7.0:
            continue
        path, sink = LOGS[int(rng.integers(len(LOGS)))]
        min_y, _ = log_box[path]
        y = w.ground(x, z) - min_y - sink
        add(path, float(x), float(y), float(z), float(rng.uniform(0, 360)))
        dead.append((x, z))
        count["deadfall"] += 1
        if count["deadfall"] % 200 == 0:
            t_dead = cKDTree(dead)

    # More rocks on the beaches, in patches above the water.
    rock_box = {n: rock_half_up(n) for n in BEACH_ROCKS}
    step = 8.0
    xs = np.arange(step / 2, 25600, step)
    X, Z = (a.ravel() for a in np.meshgrid(xs, xs))
    X = X + rng.uniform(-0.4, 0.4, len(X)) * step
    Z = Z + rng.uniform(-0.4, 0.4, len(Z)) * step
    rr = np.clip(np.rint(Z / CELL).astype(int), 0, GRID - 1)
    cc = np.clip(np.rint(X / CELL).astype(int), 0, GRID - 1)
    patch = ((np.sin(X / 37) + np.cos(Z / 29)) > 0.15)
    keep = beach[rr, cc] & (shore[rr, cc] > 4) & (shore[rr, cc] < 28) & patch & (rng.random(len(X)) < 0.55)
    X, Z = X[keep], Z[keep]
    rocks = [(o["m"][9], o["m"][11]) for o in w.objs if stem(o).startswith(("stone", "rock_"))]
    t_rock = cKDTree(rocks) if rocks else None
    for x, z in zip(X, Z):
        if not ground_ok(x, z) or not road_clear(x, z, 3.0):
            continue
        if any((x - a) ** 2 + (z - b) ** 2 < 10.24 for a, b in rocks[-40:]):
            continue
        if t_rock is not None and t_rock.query((x, z))[0] < 3.2:
            continue
        name = BEACH_ROCKS[int(rng.integers(len(BEACH_ROCKS)))]
        scale = float(rng.uniform(0.45, 0.95 if name != "rock_apart2" else 0.7))
        y = w.ground(x, z) + rock_box[name] * scale * (1 - 2 * 0.35)
        o = add(f"dz\\rocks\\{name}.p3d", float(x), float(y), float(z), float(rng.uniform(0, 360)))
        o["m"][:9] = [v * scale for v in o["m"][:9]]
        rocks.append((x, z))
        count["beach rock"] += 1
        if count["beach rock"] % 200 == 0:
            t_rock = cKDTree(rocks)

    w.objs += new
    w.save(dst)
    print(dict(count), "added", len(new), "objects,", len(w.objs), "in all")


if __name__ == "__main__":
    main()
