"""Lay DayZ's own asphalt road pieces along the highways, so they look and drive like roads.

    python lay_asphalt.py [file.wrp]            say what would change
    python lay_asphalt.py [file.wrp] --write    change it

Run it last: the ground, the bridges and the railway must be where they stay. Safe to run again, old pieces are taken up.
Follows the clean lines from highways.py. Neighbouring pieces share one height where they meet, and on a bend they
overlap enough to close the wedge on its outside. Pieces run up to bridge decks and straight over level crossings.
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

from highways import facing, lines, turn_deg
from place_nz_models import WRP
from smooth_roads import ROOT, heights, model_half
from wrp import World, stem

PARTS = "dz\\structures\\roads\\parts\\"
LONG, SHORT = 12.5, 6.25  # asf1_12 and asf1_6
WIDE = 4.6                # half the width that has to clear the ground
UP = 0.03


def main() -> None:
    path = next((a for a in sys.argv[1:] if a.endswith(".wrp")), WRP)
    w = World(path)
    w.objs = [o for o in w.objs if not stem(o).startswith("asf1_")]
    net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))
    decks, cache = [], {}
    for o in w.objs:
        if "bridge" in stem(o) or "ferry" in stem(o):
            hx, hz = model_half(o["path"], cache) or (8.0, 8.0)
            m = o["m"]
            for a in np.arange(-hx, hx + 0.1, 1.5):
                for b in np.arange(-hz, hz + 0.1, 1.5):
                    decks.append((m[9] + a * m[0] + b * m[6], m[11] + a * m[2] + b * m[8]))
    decks = cKDTree(decks)
    ground = w.h.astype(np.float64)
    new, done = [], Counter()
    ids, tag = max(o["id"] for o in w.objs), w.objs[0]["tag"]
    for q in lines(net):
        p = q["p"]
        t = facing(p)
        side = np.c_[-t[:, 1], t[:, 0]]
        across = np.stack([heights(ground, p + side * o) for o in np.linspace(-WIDE, WIDE, 9)])
        y = 0.35 * across.max(0) + 0.65 * across.mean(0)       # the tar's own smooth height
        y = gaussian_filter1d(y, 2.0, mode="nearest") if len(y) > 5 else y
        i, n = 0, 0
        while i < len(p) - 3:
            def bend(j: int) -> float:
                return turn_deg(t[i], t[min(j, len(p) - 1)])
            long, name = (LONG, "asf1_12") if i + 12 < len(p) and bend(i + 12) < 2.0 else (SHORT, "asf1_6")
            j = min(i + int(round(long)), len(p) - 1)
            if long == LONG and np.abs(y[i:j + 1] - np.linspace(y[i], y[j], j - i + 1)).max() > 0.04:
                long, name = SHORT, "asf1_6"
                j = min(i + 6, len(p) - 1)
            u = p[j] - p[i]
            u /= max(math.hypot(*u), 1e-6)
            c = p[i] + u * long / 2
            nxt = i + max(3, int(math.floor(long - 0.25 - 1.6 * WIDE * math.tan(math.radians(min(bend(j) * 1.1, 30))))))
            if j == len(p) - 1:
                nxt = len(p)
            ends = p[i] + np.outer(np.linspace(0, long, 5), u)
            if (decks.query(ends)[0] < 0.8).sum() >= 2:
                done["left for a bridge"] += 1
                i += 2
                continue
            rise = (y[j] - y[i]) / max(j - i, 1)
            s = np.array([-u[1], u[0]])
            gp = np.array([p[i] + u * a + s * b for a in np.linspace(0, long, 6) for b in (-WIDE, 0, WIDE)])
            gy = heights(ground, gp)
            if gy.min() < 0.3:
                done["left at the water"] += 1
                i = nxt
                continue
            line = y[i] + rise * np.repeat(np.linspace(0, long, 6), 3)
            poke = float((gy - line).max())
            done["ground through the tar by over 5 cm"] += poke > UP + 0.05
            k = 1 / math.sqrt(1 + rise * rise)
            ids += 1
            new.append({"m": [float(u[1]), 0.0, float(-u[0]), float(-u[0] * rise * k), k, float(-u[1] * rise * k), float(u[0] * k), rise * k, float(u[1] * k),
                              float(c[0]), float(y[i] + rise * long / 2 + UP + 0.006 * (n % 3)), float(c[1])],
                        "id": ids, "tag": tag, "path": f"{PARTS}{name}.p3d"})
            done[name] += 1
            n += 1
            i = nxt
    # Nothing may grow or stand on the tar.
    tar = np.array([(o["m"][9] + k * o["m"][6], o["m"][11] + k * o["m"][8]) for o in new for k in ((-4.5, 0, 4.5) if stem(o) == "asf1_12" else (0,))])
    facing_at = np.array([(o["m"][6], o["m"][8]) for o in new for k in ((-4.5, 0, 4.5) if stem(o) == "asf1_12" else (0,))])
    facing_at /= np.hypot(*facing_at.T)[:, None]
    tree = cKDTree(tar)
    keep, still = [], Counter()
    where = tree.query(np.array([(o["m"][9], o["m"][11]) for o in w.objs]))[0]
    for o, d in zip(w.objs, where):
        name, low = stem(o), o["path"].lower()
        if d < 5.6 and ("\\plants" in low or "\\rocks" in low or name.startswith(("stone", "rock_"))):
            done["plants and rocks taken off the tar"] += 1
        elif d < 5.0 and name.startswith("wall_"):
            done["fence panels taken off the tar"] += 1
        else:
            keep.append(o)
            if d < 5.3 and name == "lamp_city1":  # to the edge of the road, on the side it is on
                m = o["m"]
                c = tar[tree.query((m[9], m[11]))[1]]
                v = np.array([m[9], m[11]]) - c
                a = facing_at[tree.query((m[9], m[11]))[1]]
                s = np.array([-a[1], a[0]]) * (1.0 if v @ np.array([-a[1], a[0]]) >= 0 else -1.0)
                to = c + a * (v @ a) + s * 5.7
                old, now = heights(ground, np.array([[m[9], m[11]], to]))
                m[9], m[11], m[10] = float(to[0]), float(to[1]), float(m[10] + now - old)
                done["street lamps moved to the edge"] += 1
                continue
            if d < 5.0 and not name.startswith(("rail_track", "aotearoa_water", "bridge", "rail_bridge")):
                still[name] += 1
    w.objs = keep + new
    print("still standing on the tar:", dict(still))
    print(dict(done))
    if "--write" in sys.argv:
        w.save(path)
        print("written", path)


if __name__ == "__main__":
    main()
