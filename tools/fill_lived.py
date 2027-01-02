"""Dress the map the way Chernarus and Livonia do: fenced bases, yard runs, rails on drops.

    python fill_lived.py IN.wrp OUT.wrp

A second run takes the previous filler out first. Ids start at FIRST_ID.
Military camps get an industrial fence with a gate where the road enters, H-barriers inside and sandbags at the gate and towers.
Town yards get a full paling run or none. Guardrails are continuous runs where the ground falls away.
Deadfall sits in small groups in the bush. Beach rocks sit in groups above the water.
Nothing goes through a building. Run list_fences.py afterwards.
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
FENCE9 = "dz\\structures\\walls\\wall_indfnc_9.p3d"
FENCE3 = "dz\\structures\\walls\\wall_indfnc_3_d.p3d"
POLE = "dz\\structures\\walls\\wall_indfnc_pole.p3d"
H6 = "dz\\structures\\military\\improvised\\hbarrier_6m.p3d"
H4 = "dz\\structures\\military\\improvised\\hbarrier_4m.p3d"
H1 = "dz\\structures\\military\\improvised\\hbarrier_1m.p3d"
BAG = "dz\\structures\\military\\improvised\\roadblock_bags_long.p3d"
HOUSES = ("house_", "nz_house_", "nz_bach")
LOGS = (
    ("dz\\plants\\tree\\d_fagussylvatica_fallenb.p3d", 0.08),
    ("dz\\plants\\tree\\d_fagussylvatica_fallenc.p3d", 0.06),
    ("dz\\plants\\tree\\d_pinussylvestris_fallen.p3d", 0.08),
    ("dz\\plants\\tree\\d_fagussylvatica_stump.p3d", 0.04),
    ("dz\\plants\\tree\\d_pinussylvestris_stump.p3d", 0.04),
)
BEACH_ROCKS = ("stone1", "stone2", "stone3", "stone4", "stone5", "rock_apart2")
# Chernarus sits these models this far above the ground. The origin is near the foot.
LIFT = {
    "wall_indfnc_9": 0.55,
    "wall_indfnc_3_d": 0.55,
    "wall_indfnc_pole": 0.75,
    "hbarrier_6m": 0.60,
    "hbarrier_4m": 0.45,
    "hbarrier_1m": 0.55,
    "roadblock_bags_long": 0.05,
}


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

    houses, solids, military, towers = [], [], [], []
    fences, rails = [], []
    for o in w.objs:
        n = stem(o)
        x, z = o["m"][9], o["m"][11]
        if n.startswith(HOUSES) or n in ("nz_townhouses", "nz_dairy", "nz_woolshed"):
            houses.append((x, z, yaw(o), n))
        if n.startswith("mil_") and not n.startswith("mil_tent"):
            military.append((x, z, n))
        if n in ("mil_guardtower", "mil_fortified_nest_watchtower", "mil_fortified_nest_big"):
            towers.append((x, z))
        path = o["path"].lower()
        if n.startswith(("wall_", "stone", "rock_")) or "plant" in path or "nzbush" in path or "bush" in path:
            continue
        if n.startswith(("lamp", "power_pole", "rail_", "t_", "b_", "c_")):
            continue
        solids.append((x, z))
    t_house = cKDTree([(h[0], h[1]) for h in houses])
    t_solid = cKDTree(solids) if solids else None
    t_mil = cKDTree([(m[0], m[1]) for m in military]) if military else None
    for o in w.objs:
        if stem(o) in ("wall_wood2_5_nolc", "wall_woodf_5", "wall_fen1_5", "wall_indfnc_9"):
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
        """Heading that lays a fence panel's long side, its model x, along (vx, vz)."""
        return math.degrees(math.atan2(-vz, vx))

    def along_z(vx, vz):
        """Heading that lays an H-barrier's long side, its model z, along (vx, vz)."""
        return math.degrees(math.atan2(vx, vz))

    def seat(path, x, z, heading, along, half):
        name = path.split("\\")[-1][:-4]
        o = add(path, x, 0.0, z, heading)
        lean(w, o, along, half, LIFT[name])
        # A dip in the middle of a panel must not bury it. Lift to the highest ground under the panel.
        m = o["m"]
        span = math.hypot(m[along], m[along + 2]) or 1.0
        ux, uz = m[along] / span, m[along + 2] / span
        high = max(w.ground(m[9] + k * half * ux, m[11] + k * half * uz) for k in (-1.0, -0.5, 0.0, 0.5, 1.0))
        if m[10] < high + LIFT[name]:
            m[10] = high + LIFT[name]
        return o

    # Military compounds: one fence around each group of buildings, a gate on the road, barriers inside.
    used = [False] * len(military)
    compounds = []
    for i, (x, z, _n) in enumerate(military):
        if used[i]:
            continue
        group = [i]
        used[i] = True
        grew = True
        while grew:
            grew = False
            for j, (x2, z2, _n2) in enumerate(military):
                if used[j]:
                    continue
                if any(math.hypot(x2 - military[k][0], z2 - military[k][1]) < 230 for k in group):
                    used[j] = True
                    group.append(j)
                    grew = True
        if len(group) >= 3:
            compounds.append(group)

    for group in compounds:
        xs = [military[i][0] for i in group]
        zs = [military[i][1] for i in group]
        pad = 22.0
        x0, x1 = min(xs) - pad, max(xs) + pad
        z0, z1 = min(zs) - pad, max(zs) + pad
        if x1 - x0 < 48:
            mid = (x0 + x1) / 2
            x0, x1 = mid - 24, mid + 24
        if z1 - z0 < 48:
            mid = (z0 + z1) / 2
            z0, z1 = mid - 24, mid + 24
        edges = (
            ((x0, z0), (x1, z0)),
            ((x1, z0), (x1, z1)),
            ((x1, z1), (x0, z1)),
            ((x0, z1), (x0, z0)),
        )
        gates = []
        panel_i = 0
        for (ax, az), (bx, bz) in edges:
            length = math.hypot(bx - ax, bz - az)
            vx, vz = (bx - ax) / length, (bz - az) / length
            heading = along_x(vx, vz)
            steps = max(1, int(round(length / 9.0)))
            for k in range(steps):
                t = (k + 0.5) / steps
                px, pz = ax + (bx - ax) * t, az + (bz - az) * t
                if not ground_ok(px, pz):
                    continue
                if not road_clear(px, pz, 1.6):
                    gates.append((px, pz, vx, vz))
                    continue
                if t_mil is not None and t_mil.query((px, pz))[0] < 8.0:
                    continue
                if t_solid is not None and t_solid.query((px, pz))[0] < 3.0:
                    continue
                path = FENCE3 if panel_i % 13 == 12 else FENCE9
                half = 1.5 if path == FENCE3 else 4.6
                seat(path, px, pz, heading, 0, half)
                fences.append((px, pz))
                count["base fence"] += 1
                panel_i += 1
        for cx, cz in ((x0, z0), (x1, z0), (x1, z1), (x0, z1)):
            if ground_ok(cx, cz) and road_clear(cx, cz, 1.6):
                seat(POLE, cx, cz, 0.0, 0, 0.2)
                count["base fence"] += 1
        # One gate dressing per road crossing: H-barriers and sandbags either side, inside the fence.
        seen = []
        for gx, gz, vx, vz in gates:
            if any(math.hypot(gx - sx, gz - sz) < 14 for sx, sz in seen):
                continue
            seen.append((gx, gz))
            nx, nz = -vz, vx
            cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
            if (cx - gx) * nx + (cz - gz) * nz < 0:
                nx, nz = -nx, -nz
            for side in (-1.0, 1.0):
                bx = gx + vx * side * 7.5 + nx * 5.0
                bz = gz + vz * side * 7.5 + nz * 5.0
                if ground_ok(bx, bz) and road_clear(bx, bz, 1.2):
                    seat(H6, bx, bz, along_z(vx, vz), 6, 3.2)
                    count["base barrier"] += 1
                sx = gx + vx * side * 4.2 + nx * 3.2
                sz = gz + vz * side * 4.2 + nz * 3.2
                if ground_ok(sx, sz) and road_clear(sx, sz, 0.8):
                    seat(BAG, sx, sz, along_x(vx, vz), 0, 2.2)
                    count["base sandbag"] += 1
        # A line of H-barriers inside the back of the compound, clear of the road.
        back_z = z0 + 8.0
        span = x1 - x0 - 16.0
        nbar = max(3, int(span / 5.6))
        for k in range(nbar):
            px = x0 + 8.0 + (k + 0.5) * span / nbar
            pz = back_z
            if not ground_ok(px, pz) or not road_clear(px, pz, 2.0):
                continue
            if t_mil is not None and t_mil.query((px, pz))[0] < 7.0:
                continue
            seat(H6 if k % 3 else H4, px, pz, along_z(1.0, 0.0), 6, 3.0)
            count["base barrier"] += 1
        count["base"] += 1

    # Sandbags and a short barrier beside each guard tower, facing out from the nearest compound centre.
    for tx, tz in towers:
        if not ground_ok(tx, tz):
            continue
        nearest = min(compounds, key=lambda g: min(math.hypot(tx - military[i][0], tz - military[i][1]) for i in g), default=None)
        if nearest is None:
            ox, oz = 1.0, 0.0
        else:
            cx = sum(military[i][0] for i in nearest) / len(nearest)
            cz = sum(military[i][1] for i in nearest) / len(nearest)
            ox, oz = tx - cx, tz - cz
            length = math.hypot(ox, oz) or 1.0
            ox, oz = ox / length, oz / length
        px, pz = -oz, ox
        for side, model, dist in ((-1.0, BAG, 4.5), (1.0, BAG, 4.5), (0.0, H1, 5.2)):
            sx = tx + ox * dist + px * side * 3.4
            sz = tz + oz * dist + pz * side * 3.4
            if not ground_ok(sx, sz) or not road_clear(sx, sz, 1.0):
                continue
            if model == BAG:
                seat(BAG, sx, sz, along_x(px, pz), 0, 2.2)
                count["base sandbag"] += 1
            else:
                seat(H1, sx, sz, along_z(px, pz), 6, 1.1)
                count["base barrier"] += 1

    t_fence = cKDTree(fences) if fences else None

    # Town yards: a full paling run on the back and both sides, or no fence at all.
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
        ready = []
        for px, pz, fence_h in spots:
            if not ground_ok(px, pz) or not road_clear(px, pz, 2.2):
                continue
            if t_house.query((px, pz))[0] < 4.6:
                continue
            if t_solid is not None and t_solid.query((px, pz))[0] < 2.4:
                continue
            if t_fence is not None and t_fence.query((px, pz))[0] < 2.2:
                continue
            ready.append((px, pz, fence_h))
        if len(ready) < 7:
            continue
        for px, pz, fence_h in ready:
            o = add(PALING, px, 0.0, pz, fence_h)
            lean(w, o, 0, 2.5, 0.01)
            m = o["m"]
            span = math.hypot(m[0], m[2]) or 1.0
            ux, uz = m[0] / span, m[2] / span
            high = max(w.ground(m[9] + k * 2.5 * ux, m[11] + k * 2.5 * uz) for k in (-1.0, -0.5, 0.0, 0.5, 1.0))
            if m[10] < high + 0.01:
                m[10] = high + 0.01
            fences.append((px, pz))
            count["town fence"] += 1
        t_fence = cKDTree(fences)

    # Guardrails only as a continuous run where the ground falls away from the road.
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
        for side in (1.0, -1.0):
            run = []
            for i, (x, z) in enumerate(pts):
                tx, tz = direction[i]
                px, pz = x + side * half * tz, z - side * half * tx
                ox, oz = x + side * (half + 6.0) * tz, z - side * (half + 6.0) * tx
                drop = w.ground(x, z) - w.ground(ox, oz)
                ok = (
                    (drop >= 2.4 or bend[i] >= 18)
                    and ground_ok(px, pz)
                    and road_clear(px, pz, 0.7)
                    and (t_guard is None or t_guard.query((px, pz))[0] >= 2.2)
                    and (t_solid is None or t_solid.query((px, pz))[0] >= 3.0)
                    and t_house.query((px, pz))[0] >= 6.0
                )
                if ok:
                    run.append((px, pz, float(heading[i])))
                    continue
                if len(run) >= 6:
                    for rx, rz, rh in run:
                        o = add(RAIL, rx, 0.0, rz, rh)
                        lean(w, o, 6, 1.2, 0.41)
                        m = o["m"]
                        span = math.hypot(m[6], m[8]) or 1.0
                        ux, uz = m[6] / span, m[8] / span
                        high = max(w.ground(m[9] + k * 1.2 * ux, m[11] + k * 1.2 * uz) for k in (-1.0, 0.0, 1.0))
                        if m[10] < high + 0.41:
                            m[10] = high + 0.41
                        rail_pts.append((rx, rz))
                        count["guardrail"] += 1
                run = []
            if len(run) >= 6:
                for rx, rz, rh in run:
                    o = add(RAIL, rx, 0.0, rz, rh)
                    lean(w, o, 6, 1.2, 0.41)
                    m = o["m"]
                    span = math.hypot(m[6], m[8]) or 1.0
                    ux, uz = m[6] / span, m[8] / span
                    high = max(w.ground(m[9] + k * 1.2 * ux, m[11] + k * 1.2 * uz) for k in (-1.0, 0.0, 1.0))
                    if m[10] < high + 0.41:
                        m[10] = high + 0.41
                    rail_pts.append((rx, rz))
                    count["guardrail"] += 1
        t_guard = cKDTree(rail_pts) if rail_pts else t_guard

    # Deadfall in small groups through the bush, clear of roads and houses.
    log_box = {path: model_box(Path("P:/") / path.replace("\\", "/")) for path, _ in LOGS}
    step = 48.0
    xs = np.arange(step / 2, 25600, step)
    X, Z = (a.ravel() for a in np.meshgrid(xs, xs))
    X = X + rng.uniform(-0.35, 0.35, len(X)) * step
    Z = Z + rng.uniform(-0.35, 0.35, len(Z)) * step
    rr = np.clip(np.rint(Z / CELL).astype(int), 0, GRID - 1)
    cc = np.clip(np.rint(X / CELL).astype(int), 0, GRID - 1)
    keep = forest[rr, cc] & (rng.random(len(X)) < 0.42)
    dead = []
    for x, z in zip(X[keep], Z[keep]):
        if not ground_ok(x, z) or not road_clear(x, z, 8.0):
            continue
        if t_house.query((x, z))[0] < 12:
            continue
        group = int(rng.integers(2, 5))
        placed = 0
        for _ in range(group):
            px = float(x + rng.uniform(-7.0, 7.0))
            pz = float(z + rng.uniform(-7.0, 7.0))
            if not ground_ok(px, pz) or not road_clear(px, pz, 7.0):
                continue
            if t_fence is not None and t_fence.query((px, pz))[0] < 4.0:
                continue
            if any((px - a) ** 2 + (pz - b) ** 2 < 16 for a, b in dead[-12:]):
                continue
            path, sink = LOGS[int(rng.integers(len(LOGS)))]
            min_y, _ = log_box[path]
            y = w.ground(px, pz) - min_y - sink
            add(path, px, float(y), pz, float(rng.uniform(0, 360)))
            dead.append((px, pz))
            placed += 1
        count["deadfall"] += placed

    # Beach rocks in groups on the dry sand.
    rock_box = {n: rock_half_up(n) for n in BEACH_ROCKS}
    step = 36.0
    xs = np.arange(step / 2, 25600, step)
    X, Z = (a.ravel() for a in np.meshgrid(xs, xs))
    X = X + rng.uniform(-0.3, 0.3, len(X)) * step
    Z = Z + rng.uniform(-0.3, 0.3, len(Z)) * step
    rr = np.clip(np.rint(Z / CELL).astype(int), 0, GRID - 1)
    cc = np.clip(np.rint(X / CELL).astype(int), 0, GRID - 1)
    keep = beach[rr, cc] & (shore[rr, cc] > 5) & (shore[rr, cc] < 26) & (rng.random(len(X)) < 0.38)
    rocks = [(o["m"][9], o["m"][11]) for o in w.objs if stem(o).startswith(("stone", "rock_"))]
    t_rock = cKDTree(rocks) if rocks else None
    for x, z in zip(X[keep], Z[keep]):
        if not ground_ok(x, z) or not road_clear(x, z, 3.0):
            continue
        if t_rock is not None and t_rock.query((x, z))[0] < 8.0:
            continue
        placed = 0
        for _ in range(int(rng.integers(3, 7))):
            px = float(x + rng.uniform(-4.5, 4.5))
            pz = float(z + rng.uniform(-4.5, 4.5))
            if not ground_ok(px, pz):
                continue
            name = BEACH_ROCKS[int(rng.integers(len(BEACH_ROCKS)))]
            scale = float(rng.uniform(0.5, 0.95 if name != "rock_apart2" else 0.7))
            y = w.ground(px, pz) + rock_box[name] * scale * (1 - 2 * 0.35)
            o = add(f"dz\\rocks\\{name}.p3d", px, float(y), pz, float(rng.uniform(0, 360)))
            o["m"][:9] = [v * scale for v in o["m"][:9]]
            rocks.append((px, pz))
            placed += 1
        if placed:
            count["beach rock"] += placed
            t_rock = cKDTree(rocks)

    w.objs += new
    w.save(dst)
    print(dict(count), "added", len(new), "objects,", len(w.objs), "in all")


if __name__ == "__main__":
    main()
