"""Even out the ground under every road and railway: no sideways lean, no humps, and gentler climbs.

    python smooth_roads.py            say what would change
    python smooth_roads.py --write    change world/aotearoa.wrp

Roads are painted on the ground, so a bumpy road is bumpy ground. This solves for new heights near the roads that
keep each road level across, smooth along and under a set climb, while buildings keep the shape of the ground they
stand on (they may rise or fall as a block), and bridges, the shore and lake beds stay put. Everything standing on
ground that moves goes with it. Run seat_bridges, seat_buildings, seat_plants, seat_signs and place_nz_models afterwards.
"""
from __future__ import annotations

import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import cg
from scipy.spatial import cKDTree

from highways import lines as highway_lines, rail_plan
from place_nz_models import WRP
from wrp import CELL, GRID, World, stem

ROOT = Path(__file__).resolve().parent.parent
CLIMB = {"highway": 0.10, "street": 0.10, "gravel": 0.15, "track": 0.20, "rail": 0.06}
STEP = 3.0          # metres between samples along a road
REACH = 45.0        # ground further than this from a road never moves
SHORE = 0.8         # ground lower than this never moves
RAIL_UP = -0.48     # a track piece's origin sits this far above the ground
LONG = 5            # samples each way for the smoothness test (15 m)
MOST = 7.0          # past this many metres of cut or fill the ground pulls back
NZ_HALF = {"nz_chateau": (32.0, 14.0), "nz_beehive": (19.0, 19.0), "nz_parliament": (19.0, 14.0), "nz_cathedral": (12.0, 19.0),
           "nz_good_shepherd": (5.0, 10.0), "nz_cape_light": (4.0, 4.0), "nz_stirling_point": (3.0, 3.0), "nz_woolshed": (9.0, 12.0),
           "nz_bach": (6.0, 7.0), "nz_dairy": (7.0, 8.0), "nz_doc_hut": (5.0, 6.0), "nz_hobbit_hole": (8.0, 8.0),
           "nz_house_1870s": (5.2, 6.0), "nz_house_california": (5.2, 6.0), "nz_house_english": (5.2, 6.0)}  # half width, half depth


def road_samples(q: dict, step: float = STEP):
    p = np.array([a[:2] for a in q["points"]], float)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    if s[-1] < 12:
        return None
    t = np.arange(0, s[-1], step)
    pts = np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])]
    d = np.gradient(pts, axis=0)
    d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]
    return pts, d, np.c_[-d[:, 1], d[:, 0]]


def weights(p: np.ndarray):
    """The three corners and their shares for the height at each point, on the game's own triangles."""
    x, z = p[:, 0] / CELL, p[:, 1] / CELL
    c, r = np.clip(x.astype(int), 0, GRID - 2), np.clip(z.astype(int), 0, GRID - 2)
    u, v = x - c, z - r
    low = u + v <= 1
    i = r * GRID + c
    idx = np.where(low[:, None], np.c_[i, i + 1, i + GRID], np.c_[i + GRID + 1, i + GRID, i + 1])
    w = np.where(low[:, None], np.c_[1 - u - v, u, v], np.c_[u + v - 1, 1 - u, 1 - v])
    return idx, w


def heights(h: np.ndarray, p: np.ndarray) -> np.ndarray:
    idx, w = weights(p)
    return (h.ravel()[idx] * w).sum(1)


def model_half(path: str, cache: dict) -> tuple[float, float] | None:
    """Half width (x) and half depth (z) from a binarized model's header."""
    if path in cache:
        return cache[path]
    cache[path] = NZ_HALF.get(path.split("\\")[-1][:-4].lower())
    for base in (Path("P:/"), ROOT.parent):
        f = base / path
        if f.is_file():
            b = f.read_bytes()[:4000]
            if b[:4] != b"ODOL":
                break
            for k in range(8, 60):
                n = struct.unpack_from("<I", b, k)[0]
                if 1 < n < 40 and k + 4 + 4 * n + 72 < len(b):
                    res = struct.unpack_from(f"<{n}f", b, k + 4)
                    if all(0 <= r < 1e17 for r in res) and res[0] < 100 and max(res) >= 1000:
                        box = struct.unpack_from("<6f", b, k + 4 + 4 * n + 48)
                        if 0 < box[3] < 200 and 0 < box[5] < 200:
                            cache[path] = (box[3], box[5])
                        break
            break
    return cache[path]


def box_cells(o: dict, hx: float, hz: float, margin: float) -> np.ndarray:
    m = o["m"]
    x, z = m[9], m[11]
    n = math.hypot(m[0], m[2]) or 1.0
    ux, uz = m[0] / n, m[2] / n
    r = math.hypot(hx, hz) + margin
    c = np.arange(max(0, math.floor((x - r) / CELL)), min(GRID - 1, math.ceil((x + r) / CELL)) + 1)
    k = np.arange(max(0, math.floor((z - r) / CELL)), min(GRID - 1, math.ceil((z + r) / CELL)) + 1)
    gx, gz = np.meshgrid(c * CELL - x, k * CELL - z)
    inside = (np.abs(gx * ux + gz * uz) <= hx + margin) & (np.abs(-gx * uz + gz * ux) <= hz + margin)
    rr, cc = np.nonzero(inside)
    return (k[rr] * GRID + c[cc]).astype(np.int64)


def main() -> None:
    path = next((a for a in sys.argv[1:] if a.endswith('.wrp')), WRP)
    w = World(path)
    h0 = w.h.astype(np.float64)
    flat = h0.ravel()
    net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))

    # Ground that stays put, and blocks of ground that only move as a whole.
    stay, blocks, cache, missing = set(), [], {}, set()
    for o in w.objs:
        p, name = o["path"].lower(), stem(o)
        if "\\plants" in p or "\\rocks" in p or name.startswith(("wall_", "lamp_", "power_pole", "wreck_", "stone", "rock_")):
            continue
        if "water" in name:
            continue
        if name.startswith("rail_track"):
            continue
        if "bridge" in name or "harbour" in name or "ferry" in name or name.startswith("ship_"):
            size = model_half(o["path"], cache) or (20.0, 20.0)
            stay.update(box_cells(o, *size, 7.0).tolist())
            continue
        size = model_half(o["path"], cache)
        if size is None:
            missing.add(name)
            size = (12.0, 12.0)
        blocks.append(box_cells(o, *size, 2.5))
    if missing:
        print("size unknown, 12 m assumed:", sorted(missing))

    net["kinds"]["rail"] = {"width": 5.0}
    clean = [{"kind": "highway", "points": c["p"].tolist()} for c in highway_lines(net)]  # one line where highways share a road
    lines = clean + [q for q in net["roads"] if q["kind"] != "highway"] + [{"kind": "rail", "points": p.tolist()} for p, _ in rail_plan(net)]
    samples = [(q, road_samples(q)) for q in lines]
    samples = [(q, s) for q, s in samples if s is not None]
    centre = np.vstack([s[0] for _, s in samples])
    kind_half = np.concatenate([np.full(len(s[0]), net["kinds"][q["kind"]]["width"] / 2) for q, s in samples])
    gz, gx = np.divmod(np.arange(GRID * GRID), GRID)
    tree = cKDTree(centre)
    dist, near = tree.query(np.c_[gx * CELL, gz * CELL], distance_upper_bound=REACH)
    free = np.flatnonzero((dist < REACH) & (flat > SHORE))
    free = free[~np.isin(free, np.fromiter(stay, np.int64, len(stay)))]
    col = np.full(GRID * GRID, -1, np.int64)
    col[free] = np.arange(len(free))
    n = len(free)
    print(f"{len(centre) * STEP / 1000:.0f} km of road, {n} ground samples may move, {len(stay)} held by bridges and wharves")

    rows, cols, vals, rhs = [], [], [], []
    count = 0

    def add(idx, wt, target, strength):
        """Rows sum(wt * height[idx]) = target, written for the change in height."""
        nonlocal count
        k = len(idx)
        strength = np.broadcast_to(strength, (k,))
        b = (target - (flat[idx] * wt).sum(1)) * strength
        c = col[idx]
        rr = np.repeat(np.arange(k), idx.shape[1]).reshape(idx.shape) + count
        ok = c >= 0
        rows.append(rr[ok]); cols.append(c[ok]); vals.append((wt * strength[:, None])[ok]); rhs.append(b)
        count += k

    # Unmoved is best: loose beside the road, firm at the edge of its reach.
    d = dist[free] - kind_half[near[free]]
    hold = np.clip((d - 4.0) / (REACH - 8.0), 0.0, 1.0)
    add(free[:, None], np.ones((n, 1)), flat[free], 0.03 + 0.5 * hold ** 2)
    # The change itself spreads smoothly into the land beside the road.
    for step in (1, GRID):
        a = free[(col[np.minimum(free + step, GRID * GRID - 1)] >= 0) & (gx[free] < GRID - 1)]
        idx = np.c_[a, a + step]
        add(idx, np.tile([1.0, -1.0], (len(a), 1)), flat[a] - flat[a + step], 0.35)
    # Under a building the change is the same everywhere.
    for cells in blocks:
        if len(cells) > 1 and (col[cells] >= 0).any():
            pairs = np.c_[cells[1:], np.repeat(cells[0], len(cells) - 1)]
            add(pairs, np.tile([1.0, -1.0], (len(pairs), 1)), flat[pairs[:, 0]] - flat[pairs[:, 1]], 6.0)
    # Level across, smooth along.
    climbs = []
    for q, (p, t, side) in samples:
        half = net["kinds"][q["kind"]]["width"] / 2
        ic, wc = weights(p)
        for off in (half * 0.5, half, half + 1.5):
            il, wl = weights(p + side * off)
            ir, wr = weights(p - side * off)
            add(np.c_[il, ir], np.c_[wl, -wr], 0.0, 1.6 / off)
            add(np.c_[il, ir, ic], np.c_[wl / 2, wr / 2, -wc], 0.0, 0.8)
        for off, strength in ((half + 4, 0.45), (half + 8, 0.2)):  # gentle banks, no ditch or drop at the edge
            for way in (1, -1):
                ib, wb = weights(p + way * side * off)
                add(np.c_[ib, ic], np.c_[wb, -wc], 0.0, strength)
        for gap, strength in ((2, 1.5), (LONG, 0.7)):
            if len(p) > 2 * gap:
                add(np.c_[ic[:-2 * gap], ic[gap:-gap], ic[2 * gap:]], np.c_[wc[:-2 * gap], -2 * wc[gap:-gap], wc[2 * gap:]], 0.0, strength)
        if len(p) > 2:
            climbs.append((np.c_[ic[2:], ic[:-2]], np.c_[wc[2:], -wc[:-2]], CLIMB[q["kind"]] * 2 * STEP))
    base = count
    keep = (rows[:], cols[:], vals[:], rhs[:])
    h, change = flat.copy(), np.zeros(n)
    for turn in range(7):
        rows, cols, vals, rhs = (list(k) for k in keep)
        count = base
        if turn:
            steep = 0
            for idx, wt, most in climbs:
                rise = (h[idx] * wt).sum(1)
                over = np.abs(rise) > most * 0.98
                if over.any():
                    add(idx[over], wt[over], np.sign(rise[over]) * most * 0.96, 2.0)
                    steep += int(over.sum())
            far = np.abs(change) > MOST
            if far.any():
                add(free[far][:, None], np.ones((int(far.sum()), 1)), flat[free[far]] + np.sign(change[far]) * MOST, 0.8)
            print(f"  round {turn}: {steep * STEP / 1000:.1f} km over the climb limit")
        a = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(count, n))
        b = np.concatenate(rhs)
        ata = (a.T @ a).tocsr()
        diag = sp.diags(1.0 / ata.diagonal())
        change, info = cg(ata, a.T @ b, x0=change, rtol=1e-6, maxiter=4000, M=diag)
        h = flat.copy()
        h[free] += change
        h[free] = np.maximum(h[free], SHORE)
    print(f"ground moved: {(np.abs(change) > 0.25).sum()} samples by over 0.25 m, {(np.abs(change) > 2).sum()} by over 2 m, "
          f"{(np.abs(change) > 5).sum()} by over 5 m, most {np.abs(change).max():.1f} m")
    new = h.reshape(GRID, GRID).astype(np.float32)

    xy = np.array([(o["m"][9], o["m"][11]) for o in w.objs])
    lift = heights(new.astype(np.float64), xy) - heights(h0, xy)
    bridges = cKDTree([(o["m"][9], o["m"][11]) for o in w.objs if "bridge" in stem(o)])
    moved = 0
    for o, dy in zip(w.objs, lift):
        name = stem(o)
        if "water" in name or "bridge" in name or "harbour" in name or "ferry" in name or name.startswith("ship_"):
            continue
        m = o["m"]
        if name.startswith("rail_track"):  # lies on the ground between its two ends, except where it reaches out to a bridge
            f = math.hypot(m[6], m[8]) or 1.0
            ux, uz = m[6] / f, m[8] / f
            ends = np.array([(m[9] + k * 12.5 * ux, m[11] + k * 12.5 * uz) for k in (-1, 1)])
            e = heights(new.astype(np.float64), ends)
            slope, y = (e[1] - e[0]) / 25.0, (e[0] + e[1]) / 2 + RAIL_UP
            if bridges.query((m[9], m[11]))[0] < 45 and abs(m[10] - y) > 0.3:
                continue
            q = 1 / math.sqrt(1 + slope * slope)
            m[6:9] = [ux * q, slope * q, uz * q]
            m[3:6] = [-ux * slope * q, q, -uz * slope * q]
            m[10] = y
            moved += 1
        elif abs(dy) > 0.005:
            m[10] += float(dy)
            moved += 1
    print("objects moved with the ground", moved)
    w.h[:] = new
    if "--write" in sys.argv:
        w.save(path)
        print("written")
    else:
        np.save(ROOT.parent / "aotearoa_repair" / "h_try.npy", new) if (ROOT.parent / "aotearoa_repair").is_dir() else None


if __name__ == "__main__":
    main()
