"""Ease the two places where a highway or the railway still dips or kinks sharply.

    python ease_dips.py IN.wrp OUT.wrp

At the SH73 level crossing the road fell into the railway's cutting and climbed straight out. Road and rails now share one
gentler height there. The approaches to the rail bridge near 17885, 14252 lose their bumps. Everything standing on ground that
moves goes with it. Run lay_rail.py and lay_asphalt.py afterwards, then clear_highways.py --loot.
"""
from __future__ import annotations

import json
import sys

import numpy as np
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree

from highways import BRIDGE, lines, rail_plan, resample
from smooth_roads import ROOT, heights
from wrp import CELL, GRID, World, stem

# where, and how far along each line the height may change
SPOTS = [((13234.0, 8516.0), {"road": 190, "rail": 420}), ((17900.0, 14267.0), {"rail": 90})]
STIFF = {"road": 30000.0, "rail": 60000.0}  # how strongly each keeps to an even climb
FLAT, FADE = 5.0, 26.0  # metres beside the line that follow it fully, and where the change ends


def main() -> None:
    w = World(sys.argv[1])
    h = w.h.astype(np.float64)
    net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))
    sets = {"road": [(c["p"], []) for c in lines(net)], "rail": rail_plan(net)}
    at, lift = [], []
    for spot, reach in SPOTS:
        parts, n = [], 0
        for kind, far in reach.items():
            p, over = min(sets[kind], key=lambda q: np.hypot(*(q[0] - spot).T).min())
            i = int(np.hypot(*(p - spot).T).argmin())
            a, b = max(0, i - far), min(len(p), i + far + 1)
            under = np.zeros(b - a, bool)
            for c in over:  # the river bed below a bridge says nothing about the line, and stays as it is
                under |= np.abs(np.arange(a, b) - c) < BRIDGE - 1
            parts.append((kind, p[a:b], heights(h, p[a:b]), under, n))
            n += b - a
        m, rhs = lil_matrix((n, n)), np.zeros(n)
        def row(ids, k, want, strength):
            for x, s in zip(ids, k):
                rhs[x] += strength * s * want
                for y, t in zip(ids, k):
                    m[x, y] += strength * s * t
        for kind, p, y, under, off in parts:
            size = len(p)
            for j in range(size):
                edge = min(j, size - 1 - j)
                row([off + j], [1.0], y[j], 1e5 if edge < 8 else 0.0 if under[j] else 0.002)
            for j in range(1, size - 1):
                row([off + j - 1, off + j, off + j + 1], [1.0, -2.0, 1.0], 0.0, STIFF[kind])
        if len(parts) == 2:
            d, k = cKDTree(parts[1][1]).query(parts[0][1])
            j = int(d.argmin())
            row([parts[0][4] + j, parts[1][4] + int(k[j])], [1.0, -1.0], 0.0, 1e4)
        new = spsolve(m.tocsr(), rhs)
        for kind, p, y, under, off in parts:
            z = new[off:off + len(p)]
            print(kind, "steepest was", round(float(np.abs(np.gradient(y)[~under]).max()), 2), "now", round(float(np.abs(np.gradient(z)).max()), 2),
                  "| cut", round(float((y - z)[~under].max()), 1), "fill", round(float((z - y)[~under].max()), 1))
            print("  ", y[::20].round(1).tolist(), "\n  ", z[::20].round(1).tolist())
            at.append(p[~under])
            lift.append((z - y)[~under])
    # each line on its own, then blended by nearness, so two lines that share a height agree where they meet
    grid = np.argwhere(np.ones((GRID, GRID), bool))[:, ::-1] * CELL
    total, share = np.zeros(len(grid)), np.zeros(len(grid))
    reach = np.zeros(len(grid))
    for p, d in zip(at, lift):
        far, k = cKDTree(p).query(grid, distance_upper_bound=FADE)
        ok = np.isfinite(far)
        near = np.clip(1 - (far[ok] - FLAT) / (FADE - FLAT), 0, 1)
        near = near * near * (3 - 2 * near)
        s = 1 / (far[ok] + 1.0) ** 2
        total[ok] += d[k[ok]] * s
        share[ok] += s
        reach[ok] = np.maximum(reach[ok], near)
    change = np.where(share > 0, total / np.maximum(share, 1e-9), 0) * reach
    new = h + change.reshape(GRID, GRID)
    # round off the sharp leftovers of the old cutting beside the crossing, away from every road and rail
    every = [np.array([a[:2] for a in q["points"]], float) for q in net["roads"] if q["kind"] != "highway"]
    every = cKDTree(np.vstack([resample(p) for p in every if len(p) > 1] + [p for p, _ in sets["road"] + sets["rail"]]))
    spot = SPOTS[0][0]
    beside = np.hypot(*(grid - spot).T)
    nearby = np.flatnonzero(beside < 130)
    nearby = nearby[(cKDTree(np.vstack(at[:2])).query(grid[nearby])[0] < 42) & (every.query(grid[nearby])[0] > 10.5) & (h.ravel()[nearby] > 1.0)]
    flat, was = new.ravel(), new.ravel().copy()
    for _ in range(14):
        flat[nearby] = (flat[nearby] + flat[nearby - 1] + flat[nearby + 1] + flat[nearby - GRID] + flat[nearby + GRID]) / 5
        flat[nearby] = np.clip(flat[nearby], was[nearby] - 6, was[nearby] + 6)
    moved, still = 0, set()
    xy = np.array([(o["m"][9], o["m"][11]) for o in w.objs])
    dy = heights(new, xy) - heights(h, xy)
    for o, d in zip(w.objs, dy):
        if abs(d) > 0.01:
            if any(k in stem(o) for k in ("water", "bridge")):
                still.add(stem(o))
                continue
            o["m"][10] += float(d)
            moved += 1
    print(int((np.abs(new - h) > 0.05).sum()), "ground samples moved, most", round(float(np.abs(new - h).max()), 1), "m;", moved, "things moved with them; left:", still)
    w.h[:] = new.astype(w.h.dtype)
    w.save(sys.argv[2])


if __name__ == "__main__":
    main()
