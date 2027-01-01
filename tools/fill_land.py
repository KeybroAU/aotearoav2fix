"""Fill the empty land: farms, shelterbelts, hedges, paddock trees, scrub, dune plants, riverside willows and rocks.

    python fill_land.py IN.wrp OUT.wrp [POS_IN.xml POS_OUT.xml ZOMBIES_IN.xml ZOMBIES_OUT.xml]

Always start from the map without the fill. data/plant_roles.json says which models each kind of plant uses. The layout
does not depend on that list, so a native tree pack can go in by changing the list and running this again: every plant
comes back in the same place. Everything added here has an id of FIRST_ID or higher.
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
from place_nz_models import model
from seat_buildings import HEIGHTS
from smooth_roads import ROOT, model_half, road_samples
from tidy_roads import axis, corners, lean, overlap
from wrp import CELL, GRID, World, matrix, stem

FIRST_ID = 0x20000000
COLOURS = {"beach": 0xFFE68C, "pasture": 0x78BE3C, "farmland": 0xC8C85A, "bush": 0x145A1E, "pine": 0x3C6E46,
           "tussock": 0xBEA050, "scree": 0x969696, "rock": 0x5A504B, "volcanic": 0x783C32}
# origin above the ground, measured on Chernarus with SurfaceY
MORE_HEIGHTS = {"barn_wood1": 3.164, "barn_wood2": 2.822, "barn_metal_big": 5.68, "farm_cowsheda": 3.145,
                "farm_cowshedb": 3.184, "farm_cowshedc": 3.213, "misc_feedshack": 2.337, "misc_greenhouse": 1.339,
                "misc_polytunnel": 1.309, "shed_w1": 1.226, "shed_w3": 0.889, "shed_w5": 1.546, "shed_w6": 1.472,
                "misc_toilet_dry": 1.578, "misc_deerstand1": 3.407, "misc_haybale": 0.72}
FARMS, HOUSES, SHEDS, MISC = (f"dz\\structures\\{k}\\" for k in ("industrial\\farms", "residential\\houses", "residential\\sheds", "residential\\misc"))
PLACE = {n: FARMS + n for n in ("barn_wood1", "barn_wood2", "barn_metal_big", "farm_cowsheda", "farm_cowshedb", "farm_cowshedc")}
PLACE |= {n: SHEDS + n for n in ("shed_w1", "shed_w3", "shed_w4", "shed_w5", "shed_w6")}
PLACE |= {n: MISC + n for n in ("misc_feedshack", "misc_greenhouse", "misc_polytunnel", "misc_toilet_dry", "misc_deerstand1")}
PLACE |= {n: HOUSES + n for n in ("house_1w01", "house_1w02", "house_1w03", "house_1w05", "house_1w06", "house_2w01", "house_2w03")}
PLACE["misc_haybale"] = "dz\\structures\\industrial\\misc\\misc_haybale"
CLASS = {"barn_wood1": "Barn_Wood1", "barn_wood2": "Barn_Wood2", "barn_metal_big": "Barn_Metal_Big", "farm_cowsheda": "Farm_CowshedA",
         "farm_cowshedb": "Farm_CowshedB", "farm_cowshedc": "Farm_CowshedC", "misc_feedshack": "Misc_FeedShack",
         "misc_greenhouse": "Misc_Greenhouse", "misc_polytunnel": "Misc_Polytunnel", "misc_toilet_dry": "Misc_Toilet_Dry",
         "misc_deerstand1": "Misc_DeerStand1"}
CLASS |= {n: n.replace("shed_w", "Shed_W") for n in PLACE if n.startswith("shed_w")}
CLASS |= {n: "House_" + n[6:].upper() for n in PLACE if n.startswith("house_")}
HOMES = ("house_1w01", "house_1w02", "house_1w03", "house_1w05", "house_1w06", "house_2w01", "house_2w03",
         "nz_house_1870s", "nz_house_california", "nz_house_english", "nz_house_1870s", "nz_house_california")
SHED = ("shed_w1", "shed_w3", "shed_w4", "shed_w5", "shed_w6")
KITS = (("sheep", 30, ("HOME", "nz_woolshed", "barn_wood2", "SHED"), 4),
        ("dairy", 32, ("HOME", "farm_cowsheda", "farm_cowshedb", "misc_feedshack", "SHED"), 4),
        ("crops", 46, ("HOME", "barn_metal_big", "SHED", "farm_cowshedc"), 1),
        ("old", 38, ("HOME", "barn_wood1", "SHED", "misc_toilet_dry"), 1),
        ("garden", 24, ("HOME", "misc_greenhouse", "misc_polytunnel", "SHED"), 3))
STATION = ("station", 28, ("HOME", "nz_woolshed", "SHED", "farm_cowshedc"), 1)
HUT = ("hut", 12, ("nz_doc_hut",), 1)


def main() -> None:
    src, dst = sys.argv[1:3]
    w = World(src)
    w.objs = [o for o in w.objs if not FIRST_ID <= o["id"] < FIRST_ID + 0x8000000]
    tag = Counter(o["tag"] for o in w.objs).most_common(1)[0][0]
    roles = {k: [p.replace("/", "\\") + ".p3d" for p in v] for k, v in json.loads((ROOT / "data" / "plant_roles.json").read_text(encoding="utf-8")).items()}
    rng = np.random.default_rng(2027)
    cache: dict = {}
    count = Counter()

    # the ground
    Image.MAX_IMAGE_PIXELS = None
    mask = np.asarray(Image.open("P:/maps/aotearoa/source/mask_4096.png").convert("RGB"))[::-1].astype(int)
    mask = mask[..., 0] * 65536 + mask[..., 1] * 256 + mask[..., 2]
    on = {k: mask == v for k, v in COLOURS.items()}
    gz, gx = np.gradient(w.h, CELL)
    slope = np.degrees(np.arctan(np.hypot(gx, gz)))
    dry = w.h > 1.2
    shore = ndimage.distance_transform_edt(w.h > 0.3) * CELL
    wet = np.zeros_like(dry)
    for o in w.objs:
        if "aotearoa_water" in stem(o):
            r, c = int(o["m"][11] / CELL), int(o["m"][9] / CELL)
            s = np.s_[max(r - 4, 0):r + 6, max(c - 4, 0):c + 6]
            wet[s] |= w.h[s] < o["m"][10] + 0.3
    river = np.zeros_like(dry)
    for o in w.objs:
        if stem(o) in ("stone3", "stone5"):
            river[int(o["m"][11] / CELL), int(o["m"][9] / CELL)] = True
    to_lake = ndimage.distance_transform_edt(~wet) * CELL
    to_river = ndimage.distance_transform_edt(~river) * CELL

    # what must stay clear: roads, railway, runways, buildings
    net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))
    road_p, road_t, room = [], [], []
    for q in net["roads"] + [{"kind": "highway", "points": c["p"].tolist()} for c in highway_lines(net)]:
        s = road_samples(q, 2.0)
        if s is not None:
            road_p.append(s[0]); road_t.append(np.stack([s[2][:, 1], -s[2][:, 0]], -1))
            room.append(np.full(len(s[0]), net["kinds"][q["kind"]]["width"] / 2))
    road_p, road_t, room = np.vstack(road_p), np.vstack(road_t), np.concatenate(room)
    track = np.array([(o["m"][9] + k * o["m"][6], o["m"][11] + k * o["m"][8]) for o in w.objs
                      if stem(o).startswith("rail_") or "bridge" in stem(o) for k in range(-12, 13, 4)])
    line = np.vstack([road_p, track])
    line_half = np.concatenate([room, np.full(len(track), 3.0)])
    t_line = cKDTree(line)
    t_road = cKDTree(road_p)
    big, big_r = [], []
    for o in w.objs:
        n, low = stem(o), o["path"].lower()
        if "\\plants" in low or n.startswith(("rail_", "asf", "wall_", "aotearoa_water", "stone", "rock_")):
            continue
        half = model_half(o["path"], cache) or (5.0, 5.0)
        big.append((o["m"][9], o["m"][11])); big_r.append(1.0 if n.startswith(("lamp", "power_pole")) else min(math.hypot(*half), 45.0))
    big, big_r = np.array(big), np.array(big_r)
    homes = cKDTree(big[big_r > 3.5])
    closed = np.zeros_like(dry)
    for q in json.loads((ROOT / "source" / "pois.json").read_text(encoding="utf-8")):
        reach = {"airfield": q["radius"] * 0.45, "whakaari": 0, "landmark": 25}.get(q["kind"], q["radius"] * 0.8)
        polys = [np.array(s["points"], float) for s in q.get("surfaces", [])]
        boxes = [(p.min(0) - 25, p.max(0) + 25) for p in polys] + [(np.array([q["x"], q["y"]]) - reach, np.array([q["x"], q["y"]]) + reach)]
        for a, b in boxes:
            (c0, r0), (c1, r1) = (a / CELL).astype(int).clip(0), (b / CELL).astype(int) + 1
            closed[r0:r1, c0:c1] = True
    allowed = dry & ~wet & ~closed

    new: list[dict] = []
    filled = [(o["m"][9], o["m"][11]) for o in w.objs if "\\plants\\tree" in o["path"].lower() or "\\tree\\" in o["path"].lower() or "\\rocks\\" in o["path"].lower()]
    t_filled = cKDTree(filled)

    def at(a, x, z):
        return a[np.clip(np.rint(z / CELL).astype(int), 0, GRID - 1), np.clip(np.rint(x / CELL).astype(int), 0, GRID - 1)]

    def add(path, x, y, z, turn, scale=1.0):
        m = matrix(x, y, z, turn)
        m[:9] = [v * scale for v in m[:9]]
        o = {"m": m, "id": FIRST_ID + len(new), "tag": tag, "path": path}
        new.append(o)
        return o

    # ---- farms, high country stations and huts
    nz_up = {}
    for o in w.objs:
        if stem(o).startswith("nz_"):
            nz_up.setdefault(stem(o), []).append(o["m"][10] - w.ground(o["m"][9], o["m"][11]))
    nz_up = {k: float(np.median(v)) for k, v in nz_up.items()}
    up = {**HEIGHTS, **MORE_HEIGHTS, **nz_up}
    path_of = lambda n: (PLACE[n] + ".p3d") if n in PLACE else model(n)
    farms: list[tuple] = []
    touched: list[tuple] = []
    grass = on["pasture"] | on["farmland"]
    before_h = w.h.copy()

    def site(kit, x, z, turn):
        """Lay the buildings of one kit out in a yard, or return None."""
        kind, radius, names, _ = kit
        names = [HOMES[rng.integers(len(HOMES))] if n == "HOME" else SHED[rng.integers(len(SHED))] if n == "SHED" else n for n in names]
        boxes, out = [], []
        for n in sorted(names, key=lambda n: -max(model_half(path_of(n), cache) or (6, 6))):
            hx, hz = model_half(path_of(n), cache) or (6.0, 6.0)
            best = None
            for _ in range(160):
                a, d = rng.uniform(0, 2 * math.pi), radius * math.sqrt(rng.uniform(0, 1))
                px, pz = x + d * math.cos(a), z + d * math.sin(a)
                h = (turn + 90 * rng.integers(4)) % 360
                ax = np.array([math.cos(math.radians(h)), -math.sin(math.radians(h))])
                box = corners(px, pz, ax, hx + 2.5, hz + 2.5)
                if np.hypot(*(box - (x, z)).T).max() > radius + 2 or any(overlap(box, b) for b in boxes):
                    continue
                if best is None or d > best[0]:
                    best = (d, px, pz, h, box)
            if best is None:
                return None
            boxes.append(best[4]); out.append((n, *best[1:4]))
        return out

    def settle(kits, where, apart, far, steepest, near_road):
        cand = np.argwhere(where[4::8, 4::8]) * 8 + 4
        xy = cand[:, ::-1] * CELL + rng.uniform(-12, 12, (len(cand), 2))
        d_road = t_road.query(xy)[0]
        order = np.argsort(rng.uniform(0, 1, len(xy)) + (np.clip((d_road - 120) / 250, 0, 1.5) if near_road else 0))
        xy = xy[order]
        xy = xy[homes.query(xy)[0] > far]
        weight = np.array([k[3] for k in kits], float)
        for x, z in xy:
            if any(math.dist((x, z), f[:2]) < apart for f in farms):
                continue
            kit = kits[rng.choice(len(kits), p=weight / weight.sum())]
            R = kit[1]
            gap = t_line.query((x, z))[0]
            if gap < R + 20 or len(t_filled.query_ball_point((x, z), R)) > 6:
                continue
            r, c = int(z / CELL), int(x / CELL)
            k = int(R / CELL) + 3
            s = np.s_[r - k:r + k + 1, c - k:c + k + 1]
            zz, xx = np.mgrid[r - k:r + k + 1, c - k:c + k + 1] * CELL
            dd = np.hypot(xx - x, zz - z)
            inner = dd < R + 4
            if not (allowed[s] & (to_river[s] > 9))[inner].all() or (kit is not HUT and (on["beach"][s] | on["scree"][s])[inner].any()) or np.ptp(w.h[s][inner]) > steepest * R / 30:
                continue
            _, i = t_road.query((x, z))
            turn = math.degrees(math.atan2(*road_t[i])) if gap < 300 else rng.uniform(0, 360)
            plan = site(kit, x, z, turn)
            if plan is None:
                continue
            level = float(w.h[s][inner].mean())
            t = np.clip(1 - (dd - R) / 15, 0, 1)
            t = t * t * (3 - 2 * t)
            w.h[s] = w.h[s] * (1 - t) + level * t
            touched.append((x, z, R + 15 + CELL))
            farms.append((x, z, R, kit[0], turn, plan))
            count[kit[0]] += 1

    lowland = allowed & grass & (slope < 9)
    settle(KITS, lowland, 330, 190, 5.5, True)
    settle((STATION,), allowed & on["tussock"] & (slope < 11), 650, 300, 5.5, True)
    settle((HUT,), allowed & (on["tussock"] | on["scree"] | on["volcanic"] | grass) & (slope < 14) & (w.h > 70), 700, 330, 8.0, False)
    gone = 0
    t_farm = cKDTree([f[:2] for f in farms])
    yard = np.array([f[2] for f in farms])
    keep = []
    ground_before = World.__new__(World); ground_before.h = before_h
    for o in w.objs:
        x, z = o["m"][9], o["m"][11]
        d, i = t_farm.query((x, z))
        if d < touched[i][2]:
            low = o["path"].lower()
            if d < yard[i] + 2 and ("\\plants" in low or "\\rocks" in low or stem(o).startswith("wall_")):
                gone += 1
                continue
            o["m"][10] += w.ground(x, z) - ground_before.ground(x, z)
        keep.append(o)
    w.objs = keep
    loot = []
    for x, z, R, kind, turn, plan in farms:
        for n, px, pz, h in plan:
            o = add(path_of(n), px, w.ground(px, pz) + up[n], pz, h)
            loot.append((CLASS.get(n, n), o["m"][9:12], h))
        if kind in ("hut",):
            continue
        # post and rail round the yard, open on the side facing the road
        side = R + 3
        ca, sa = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        gate = int(rng.integers(4))
        for k, (ux, uz) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
            n = int(side * 2 // 5)
            for i in range(n):
                s = (i + 0.5) * 5 - n * 2.5
                if abs(s) < 6 and k in (gate, (gate + 2) % 4) or rng.random() < 0.07:
                    continue
                lx, lz = ux * n * 2.5 - uz * s, uz * n * 2.5 + ux * s
                fx, fz = x + lx * ca + lz * sa, z - lx * sa + lz * ca
                d, j = t_line.query((fx, fz))
                if d < line_half[j] + 3.5 or homes.query((fx, fz))[0] < 5:
                    continue
                head = turn + (90 if ux else 0)
                lean(w, add("dz\\structures\\walls\\wall_woodf_5.p3d", fx, 0.0, fz, head), 0, 2.5, 0.06)
                count["yard fence"] += 1

    # ---- plants and rocks
    yards = np.array([f[2] for f in farms])
    near_big = [(r0, cKDTree(big[(big_r > lo) & (big_r <= r0)])) for lo, r0 in ((0, 1.5), (1.5, 6), (6, 12), (12, 20), (20, 46)) if ((big_r > lo) & (big_r <= r0)).any()]

    def free(x, z, steepest, margin=3.0):
        p = np.stack([x, z], -1)
        ok = (x > 30) & (z > 30) & (x < 25570) & (z < 25570)
        ok &= at(allowed, x, z) & (at(slope, x, z) < steepest)
        i = np.nonzero(ok)[0]
        d, j = t_line.query(p[i])
        i = i[d > line_half[j] + margin]
        for r0, t in near_big:
            i = i[t.query(p[i])[0] > r0 + margin]
        d, j = t_farm.query(p[i])
        i = i[d > yards[j] + 7]
        out = np.zeros(len(x), bool)
        out[i] = True
        return out

    half_up = {}

    def put(role, x, z, lo=0.8, hi=1.2, gap=2.5):
        """Drop plants of one role at the points given, clear of older trees and of one another."""
        nonlocal t_filled
        if not len(x):
            return 0
        u, turn, size = rng.random(len(x)), rng.uniform(0, 360, len(x)), rng.uniform(lo, hi, len(x))
        p = np.stack([x, z], -1)
        ok = t_filled.query(p)[0] > gap
        names = roles[role]
        for k in np.nonzero(ok)[0]:
            g = w.ground(x[k], z[k])
            s = math.hypot(w.ground(x[k] + 1, z[k]) - w.ground(x[k] - 1, z[k]), w.ground(x[k], z[k] + 1) - w.ground(x[k], z[k] - 1)) / 2
            add(names[int(u[k] * len(names))], float(x[k]), g - min(0.03 + 0.3 * s, 0.35), float(z[k]), float(turn[k]), float(size[k]))
            filled.append((x[k], z[k]))
        count[role] += int(ok.sum())
        t_filled = cKDTree(filled)
        return int(ok.sum())

    def rocks(names, x, z, lo, hi, sunk):
        for k in range(len(x)):
            n = names[rng.integers(len(names))]
            if n not in half_up:
                raw = Path("P:/" + f"dz/rocks/{n}.p3d").read_bytes()[:4000]
                for a in range(8, 60):
                    c = struct.unpack_from("<I", raw, a)[0]
                    if 1 < c < 40 and a + 76 + 4 * c < len(raw):
                        res = struct.unpack_from(f"<{c}f", raw, a + 4)
                        if all(0 <= q < 1e17 for q in res) and res[0] < 100 and max(res) >= 1000:
                            half_up[n] = -struct.unpack_from("<6f", raw, a + 52 + 4 * c)[1]
                            break
            s = rng.uniform(lo, hi)
            add(f"dz\\rocks\\{n}.p3d", float(x[k]), w.ground(x[k], z[k]) + half_up[n] * s * (1 - 2 * sunk), float(z[k]), float(rng.uniform(0, 360)), s)
            filled.append((x[k], z[k]))
        count["rocks"] += len(x)

    def noise(step, seed):
        n = np.random.default_rng(seed).random((GRID * 6 // step + 4,) * 2)
        z, x = np.mgrid[0:GRID, 0:GRID] * (6 / step)
        return ndimage.map_coordinates(n, [z, x], order=3, mode="nearest").astype(np.float32)

    def scatter(where, spacing, chance):
        """Jittered points over a mask; chance may be a map."""
        xs = np.arange(spacing / 2, 25600, spacing)
        X, Z = (a.ravel() for a in np.meshgrid(xs, xs))
        X = X + rng.uniform(-0.48, 0.48, len(X)) * spacing
        Z = Z + rng.uniform(-0.48, 0.48, len(Z)) * spacing
        ok = at(where, X, Z)
        X, Z = X[ok], Z[ok]
        ok = rng.random(len(X)) < (at(chance, X, Z) if isinstance(chance, np.ndarray) else chance)
        return X[ok], Z[ok]

    def lay(role, x, z, steepest, margin=3.0, **kw):
        ok = free(x, z, steepest, margin)
        return put(role, x[ok], z[ok], **kw)

    # paddocks: a grid per district, turned to the nearest road
    step = 1000.0
    seeds = np.array([(x + rng.uniform(-320, 320), z + rng.uniform(-320, 320)) for x in np.arange(500, 25600, step) for z in np.arange(500, 25600, step)])
    t_seed = cKDTree(seeds)
    flat = grass & allowed & (slope < 17)
    for si, (sx, sz) in enumerate(seeds):
        _, i = t_road.query((sx, sz))
        a = math.atan2(*road_t[i])
        ux, uz = math.sin(a), math.cos(a)
        du, dv = rng.uniform(120, 200), rng.uniform(95, 160)
        style = rng.choice(3, p=(0.4, 0.3, 0.3))  # pine, poplar or hedge country
        pts = {k: [] for k in ("shelter_pine", "shelter_poplar", "hedge", "paddock_tree", "native_tree", "orchard")}
        bales = []
        nu, nv = int(900 / du) + 1, int(900 / dv) + 1
        spot = lambda u, v: (sx + u * ux + v * uz, sz + u * uz - v * ux)
        r, c = int(sz / CELL), int(sx / CELL)
        here = flat[max(r - 150, 0):r + 150, max(c - 150, 0):c + 150].any()
        for iu in range(-nu, nu + 1):
            for iv in range(-nv, nv + 1):
                for along, length in ((0, du), (1, dv)):
                    kind, gate = rng.random(), rng.uniform(0.2, 0.8) * length
                    role = (("shelter_pine", "shelter_poplar", "hedge")[style] if kind < 0.36 else "hedge" if kind < 0.6 else "paddock_tree" if kind < 0.75 else None)
                    gap = {"shelter_pine": 5.0, "shelter_poplar": 4.0, "hedge": 3.6, "paddock_tree": 17.0}.get(role, 0)
                    if role is None or not here:
                        continue
                    s = np.arange(gap / 2, length, gap)
                    s = s[np.abs(s - gate) > 5.5] + 0
                    j = rng.normal(0, 0.35, (2, len(s)))
                    u = iu * du + (s + j[0] if along == 0 else j[1])
                    v = iv * dv + (j[1] if along == 0 else s + j[0])
                    pts[role].append(np.stack(spot(u, v), -1))
                inside, n = rng.random(), 0
                mu, mv = iu * du + rng.uniform(0.3, 0.7) * du, iv * dv + rng.uniform(0.3, 0.7) * dv
                if not here:
                    continue
                if inside < 0.40:  # a few trees for the stock to stand under
                    n = rng.integers(2, 7)
                    pts["paddock_tree"].append(np.stack(spot(iu * du + rng.uniform(12, du - 12, n), iv * dv + rng.uniform(12, dv - 12, n)), -1))
                elif inside < 0.52:  # a leftover patch of bush
                    n = rng.integers(10, 30)
                    pts["native_tree"].append(np.stack(spot(mu + rng.normal(0, 12, n), mv + rng.normal(0, 9, n)), -1))
                elif inside < 0.64:
                    n = rng.integers(5, 14)
                    bales.append(np.stack(spot(iu * du + rng.uniform(12, du - 12, n), iv * dv + rng.uniform(12, dv - 12, n)), -1))
                elif inside < 0.67:
                    U, V = np.meshgrid(np.arange(14, min(du, 80), 7), np.arange(14, min(dv, 70), 6))
                    pts["orchard"].append(np.stack(spot(iu * du + U.ravel(), iv * dv + V.ravel()), -1))
        for role, parts in pts.items():
            if not parts:
                continue
            p = np.vstack(parts)
            p = p[(t_seed.query(p)[1] == si)]
            p = p[at(flat, p[:, 0], p[:, 1])] if len(p) else p
            if len(p):
                lay(role, p[:, 0], p[:, 1], 17, 4.5 if "shelter" in role or "tree" in role else 3.0,
                    lo=0.85, hi=1.15, gap=1.8 if role == "hedge" else 2.6)
        if bales:
            p = np.vstack(bales)
            p = p[t_seed.query(p)[1] == si]
            p = p[at(flat, p[:, 0], p[:, 1])] if len(p) else p
            if len(p):
                ok = free(p[:, 0], p[:, 1], 7) & (t_filled.query(p)[0] > 4)
                for x, z in p[ok]:
                    add(PLACE["misc_haybale"] + ".p3d", float(x), w.ground(x, z) + up["misc_haybale"], float(z), float(rng.uniform(0, 360)))
                count["hay bales"] += int(ok.sum())
    print("paddocks done", dict(count), flush=True)

    n1, n2 = noise(90, 1), noise(260, 2)
    patch = np.clip((n1 * 0.6 + n2 * 0.6 - 0.58) * 4, 0, 1)
    hills = grass & allowed & (slope >= 9)
    lay("scrub", *scatter(hills, 9, patch * 0.55), 34, gap=2.0)
    lay("native_tree", *scatter(hills, 16, patch * 0.35), 32)
    lay("paddock_tree", *scatter(hills, 60, 0.35), 25)
    high = on["tussock"] & allowed
    lay("high_scrub", *scatter(high, 9, patch * 0.6 + 0.05), 36, gap=1.8)
    lay("native_tree", *scatter(high & (w.h < 260), 24, patch * 0.3), 32)
    lay("dune", *scatter(on["beach"] & allowed & (shore > 14), 8, patch * 0.6 + 0.10), 30, gap=2.0)
    coast = (grass | on["beach"]) & allowed & (shore > 22) & (shore < 75)
    lay("coast_tree", *scatter(coast, 13, patch * 0.5 + 0.06), 34, gap=3.5)
    lay("scrub", *scatter(coast, 10, patch * 0.4 + 0.05), 34, gap=2.0)
    bank = allowed & ~on["bush"] & ~on["pine"] & (((to_river > 9) & (to_river < 20)) | ((to_lake > 4) & (to_lake < 16)))
    lay("waterside", *scatter(bank, 11, 0.4), 28, gap=4)
    print("plants done", dict(count), flush=True)

    bare = allowed & (on["scree"] | on["rock"] | on["volcanic"])
    for where, spacing, chance, names, lo, hi, sunk in (
            (bare, 13, patch * 0.45 + 0.05, ("stone1", "stone2", "stone4", "rock_apart2"), 0.6, 1.5, 0.3),
            (high, 24, patch * 0.35 + 0.04, ("stone1", "stone2", "stone4", "rock_apart2"), 0.5, 1.2, 0.3),
            (hills, 45, patch * 0.35, ("stone2", "stone4", "rock_apart2"), 0.5, 1.1, 0.35),
            (bare & (slope > 14), 70, 0.45, ("rock_apart1", "rock_monolith1", "rock_monolith2", "rock_monolith3", "rock_spike1"), 0.6, 1.1, 0.3),
            (high & (slope > 16), 130, 0.4, ("rock_apart1", "rock_monolith2", "rock_monolith3"), 0.5, 0.9, 0.35),
            (on["beach"] & allowed | (grass & allowed & (shore < 26)), 30, patch * 0.4, ("stone1", "stone2", "stone4", "rock_apart2"), 0.5, 1.3, 0.35)):
        x, z = scatter(where, spacing, chance)
        ok = free(x, z, 50, 6.0 if spacing < 60 else 14.0)
        x, z = x[ok], z[ok]
        t_filled = cKDTree(filled)
        ok = t_filled.query(np.stack([x, z], -1))[0] > (2.0 if spacing < 60 else 5.0)
        rocks(names, x[ok], z[ok], lo, hi, sunk)
    w.objs += new
    print("farms", len(farms), "added", len(new), "objects,", gone, "older plants cleared from yards,", len(w.objs), "in all")
    print(dict(count))
    w.save(dst)
    json.dump([(round(f[0]), round(f[1]), f[2], f[3]) for f in farms], open(ROOT / "source" / "farms.json", "w"))
    if len(sys.argv) > 3:
        src_pos, dst_pos, src_z, dst_z = sys.argv[3:7]
        text = open(src_pos, encoding="utf-8").read()
        rows = "".join(f'    <group name="Land_{n}" pos="{p[0]:.6f} {p[1]:.6f} {p[2]:.6f}" rpy="-0.000000 0.000000 {h if h <= 180 else h - 360:.6f}" '
                       f'a="{(90 - h + 180) % 360 - 180:.6f}" />\n' for n, p, h in loot)
        open(dst_pos, "w", encoding="utf-8", newline="\n").write(text.replace("</map>", rows + "</map>"))
        text = open(src_z, encoding="utf-8").read()
        rows = "".join(f'        <zone name="{"InfectedSolitude" if k == "hut" else "InfectedVillage"}" smin="0" smax="0" dmin="{0 if k == "hut" else 1}" '
                       f'dmax="{1 if k == "hut" else 3}" x="{x:.1f}" z="{z:.1f}" r="{R}" />\n' for x, z, R, k, *_ in farms)
        cut = text.rindex("    </territory>")
        open(dst_z, "w", encoding="utf-8", newline="\n").write(text[:cut] + rows + text[cut:])
        print(len(loot), "loot buildings,", len(farms), "infected zones")


if __name__ == "__main__":
    main()
