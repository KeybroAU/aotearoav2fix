"""Lay the railway along the smooth lines from highways.py, with one straight bridge at each river.

    python lay_rail.py [file.wrp]            say what would change
    python lay_rail.py [file.wrp] --write    change it

Run after road_banks, which shapes the ground and the approaches. The bridge model carries its own rails, so track stops
at its ends. Straights use 25 m pieces and bends the 8 m and 4 m ones, so the rails follow the line and no piece sticks out
at the end of one. Rails sink a little where a road crosses, to keep the bump small. Safe to run again.
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

from highways import BRIDGE, facing, rail_plan, resample
from place_nz_models import WRP
from smooth_roads import RAIL_UP, ROOT, heights
from wrp import World, stem

TRACK = "dz\\structures\\rail\\tracks\\rail_track_25.p3d"
SPAN = "dz\\structures\\rail\\bridges\\rail_bridge_40.p3d"
DECK = 3.87     # measured in game: the deck is 4.01 above the bridge's origin, and track stands 0.14 above its bed
PIECES = [  # length, sharpest turn allowed from one end to the other, how far its middle stands above the 25 m piece's, model
    (25.0, 9.0, 0.0, TRACK),
    (8.0, 8.0, -0.08, "dz\\structures\\rail\\tracks\\rail_tracke_8.p3d"),
    (4.0, 360.0, -0.08, "dz\\structures\\rail\\tracks\\rail_tracke_4.p3d"),
]
SINK = 0.11     # at a level crossing


def main() -> None:
    path = next((a for a in sys.argv[1:] if a.endswith(".wrp")), WRP)
    w = World(path)
    net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))
    ground = w.h.astype(np.float64)
    ours = {p[3].split("\\")[-1][:-4] for p in PIECES} | {"rail_bridge_40"}
    old = [o for o in w.objs if stem(o) in ours]
    w.objs = [o for o in w.objs if stem(o) not in ours]
    ids, tag = max(o["id"] for o in old + w.objs), old[0]["tag"]
    roads = np.vstack([resample(np.array([a[:2] for a in q["points"]], float), 2.0) for q in net["roads"] if len(q["points"]) > 1])
    roads = cKDTree(roads)
    new, done = [], Counter()

    def put(path: str, a: np.ndarray, b: np.ndarray, ya: float, yb: float) -> None:
        nonlocal ids
        u = (b - a) / math.dist(a, b)
        rise = (yb - ya) / math.dist(a, b)
        k = 1 / math.sqrt(1 + rise * rise)
        c = (a + b) / 2
        ids += 1
        new.append({"m": [float(u[1]), 0.0, float(-u[0]), float(-u[0] * rise * k), k, float(-u[1] * rise * k), float(u[0] * k), rise * k, float(u[1] * k),
                          float(c[0]), float((ya + yb) / 2), float(c[1])], "id": ids, "tag": tag, "path": path})

    for p, over in rail_plan(net):
        t = facing(p)
        side = np.c_[-t[:, 1], t[:, 0]]
        y = np.stack([heights(ground, p + side * o) for o in (-2.5, 0, 2.5)]).mean(0)
        low = SINK * np.exp(-(roads.query(p)[0] / 9.0) ** 2)
        y = gaussian_filter1d(y, 3.0, mode="nearest") - low
        cuts = []
        for c in over:
            r = int(BRIDGE)
            level = float(np.mean([y[c - r - 1], y[c + r + 1]]) + np.mean([low[c - r - 1], low[c + r + 1]]))
            put(SPAN, p[c - r], p[c + r], level - DECK, level - DECK)
            y[c - r - 2:c - r + 1] = y[c + r:c + r + 3] = level
            cuts.append((c - r + 1, c + r - 1))
            done["bridges"] += 1
        # track from each bridge outwards, so the joins there are true and any overlap falls out on the line
        at = 0
        for lo, hi in cuts + [(len(p) - 1, None)]:
            seg = np.arange(at, lo + 1)
            if len(seg) > 8:
                back = at == 0 and hi is not None       # nothing behind it: start from the bridge
                order = seg[::-1] if back else seg
                n = np.arange(0, len(order) - 1 + 1e-9, 0.05)   # fine steps, so pieces meet end to end
                q = np.c_[tuple(np.interp(n, np.arange(len(order)), p[order, k]) for k in (0, 1))]
                qy = np.interp(n, np.arange(len(order)), y[order])
                way = np.degrees(np.unwrap(np.arctan2(*np.gradient(gaussian_filter1d(q, 20, axis=0, mode="nearest"), axis=0).T)))
                i = 0
                while i < len(q) - 11:                  # up to half a metre may stay open at the very end
                    far = np.hypot(*(q[i:i + 700] - q[i]).T)
                    for long, turn, up, model in PIECES:
                        hit = np.flatnonzero(far >= long - 0.04)
                        if len(hit) and np.ptp(way[i:i + int(hit[0]) + 1]) <= turn:
                            j = i + int(hit[0])
                            a, b, ya, yb = q[i], q[j], qy[i], qy[j]
                            break
                    else:                               # less than the shortest piece is left: reach back over the last one
                        j = len(q) - 1
                        b, yb = q[j], qy[j]
                        k = int(np.flatnonzero(np.hypot(*(q - b).T)[:i + 1] >= long)[-1]) if i else 0
                        a, ya = q[k], qy[k]
                        if not i:
                            break
                    put(model, a, b, ya + RAIL_UP + up, yb + RAIL_UP + up)
                    done[f"{long:g} m pieces"] += 1
                    i = j
            at = hi or 0
    w.objs += new
    print(len(old), "old pieces taken up;", dict(done))
    if "--write" in sys.argv:
        w.save(path)
        print("written", path)


if __name__ == "__main__":
    main()
