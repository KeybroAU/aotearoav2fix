"""Lay DayZ's own asphalt road pieces along the highways, so they look and drive like roads.

    python lay_asphalt.py            say what would change
    python lay_asphalt.py --write    change world/aotearoa.wrp

Run it last: the ground, the bridges and the railway must be where they stay. Safe to run again, old pieces are taken up.
Pieces stop short of bridge decks and railway lines, and where two highways run together only one gets them.
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter

import numpy as np
from scipy.spatial import cKDTree

from place_nz_models import WRP
from smooth_roads import ROOT, heights, road_samples
from tidy_roads import model_half
from wrp import World, stem

PARTS = "dz\\structures\\roads\\parts\\"
LONG, SHORT = 12.5, 6.25  # asf1_12 and asf1_6
BEND = 10.0  # degrees over a long piece before short ones are used
WIDE = 4.5  # half the tarred width that has to clear the ground


def main() -> None:
    w = World(WRP)
    w.objs = [o for o in w.objs if not stem(o).startswith("asf1_")]
    net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))
    decks, cache = [], {}
    for o in w.objs:
        if "bridge" in stem(o) or "ferry" in stem(o):
            hx, hz = model_half(o["path"], cache) or (8.0, 8.0)
            m = o["m"]
            for a in np.arange(-hx, hx + 0.1, 3.0):
                for b in np.arange(-hz, hz + 0.1, 3.0):
                    decks.append((m[9] + a * m[0] + b * m[6], m[11] + a * m[2] + b * m[8]))
    decks = cKDTree(decks)
    rails = cKDTree([(o["m"][9] + k * o["m"][6], o["m"][11] + k * o["m"][8]) for o in w.objs if stem(o) == "rail_track_25" for k in (-12, -6, 0, 6, 12)])
    ground = w.h.astype(np.float64)
    laid, facing, new, done = [], [], [], Counter()
    ids, tag = max(o["id"] for o in w.objs), w.objs[0]["tag"]
    highways = [q for q in net["roads"] if q["kind"] == "highway"]
    for n, q in enumerate(sorted(highways, key=lambda q: -len(q["points"]))):
        s = road_samples(q, 0.25)
        if s is None:
            continue
        p = s[0]
        before = cKDTree(laid) if laid else None
        i = 0
        while i < len(p) - 1:
            def reach(length: float) -> int:
                j = i + 1
                while j < len(p) - 1 and math.dist(p[j], p[i]) < length:
                    j += 1
                return j
            j = reach(LONG)
            mid, a, b = p[(i + j) // 2], p[i], p[j]
            t1, t2 = mid - a, b - mid
            turn = abs(math.degrees(math.atan2(t1[0] * t2[1] - t1[1] * t2[0], t1 @ t2)))
            long, name = LONG, "asf1_12"
            if turn > BEND / 2 or math.dist(a, b) < LONG - 0.5:
                j, long, name = reach(SHORT), SHORT, "asf1_6"
            if math.dist(p[i], p[j]) < long - 0.5:
                break
            u = (p[j] - p[i]) / math.dist(p[i], p[j])
            c = p[i] + u * long / 2
            i = j
            if decks.query(c)[0] < long / 2 + 1.5:
                done["left for a bridge"] += 1
                continue
            if rails.query(c)[0] < long / 2 + 3:
                done["left for the railway"] += 1
                continue
            if before is not None:
                d, k = before.query(c)
                if d < 6 and abs(facing[k] @ u) > 0.8:
                    done["already covered"] += 1
                    continue
            side = np.array([-u[1], u[0]])
            g = [(k * long / 2, o, c + u * k * long / 2 + side * o) for k in np.linspace(-1, 1, 7) for o in (-WIDE, 0, WIDE)]
            y = heights(ground, np.array([x[2] for x in g]))
            if y.min() < 0.8:
                done["left at the water"] += 1
                continue
            along = np.array([x[0] for x in g])
            slope = float(np.polyfit(along, y, 1)[0])
            poke = float((y - slope * along).max() - (y - slope * along).mean())
            k = 1 / math.sqrt(1 + slope * slope)
            ids += 1
            new.append({"m": [float(u[1]), 0.0, float(-u[0]), float(-u[0] * slope * k), k, float(-u[1] * slope * k), float(u[0] * k), slope * k, float(u[1] * k),
                              float(c[0]), float((y - slope * along).mean() + min(poke, 0.12) + 0.015 + 0.008 * (n % 3)), float(c[1])],
                        "id": ids, "tag": tag, "path": f"{PARTS}{name}.p3d"})
            laid.append(c)
            facing.append(u)
            done[name] += 1
            done["ground through the tar by over 5 cm"] += poke > 0.17
    w.objs += new
    print(dict(done))
    if "--write" in sys.argv:
        w.save(WRP)
        print("written")


if __name__ == "__main__":
    main()
