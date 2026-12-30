"""Put trees, bushes, street lamps, fences, power poles and railings back on the ground, and take out plants that stand in the sea.

    python seat_plants.py            say what would change
    python seat_plants.py --write    change world/aotearoa.wrp

They had been seated on a heightmap read half a cell (3.125 m) off, so on slopes they floated or sank by up to
several metres. The game puts height sample (0, 0) exactly on the south-west corner, measured with SurfaceY.
"""
from __future__ import annotations

import math
import sys
from collections import defaultdict

import numpy as np
from scipy.spatial import cKDTree

from place_nz_models import SHIFT, WRP
from wrp import World, stem

LAMPS = ("lamp_city1", "wall_fen1_5", "power_pole_wood1", "wall_railing_1")
BRIDGE_M = 20.0  # railings this close to a bridge follow its deck, so they stay


def main() -> None:
    w = World(WRP)
    moves = defaultdict(list)
    lamp_base = {}
    for name in LAMPS:
        gaps = [o["m"][10] - w.ground(o["m"][9], o["m"][11], SHIFT) for o in w.objs if stem(o) == name]
        bins = np.round(np.array(gaps), 2)
        values, counts = np.unique(bins, return_counts=True)
        lamp_base[name] = float(values[counts.argmax()])
    print("origin above the ground", lamp_base)
    bridges = cKDTree([(o["m"][9], o["m"][11]) for o in w.objs if stem(o).startswith("bridge")])
    for o in w.objs:
        plant, name = "\\plants" in o["path"].lower(), stem(o)
        if not plant and name not in lamp_base:
            continue
        x, y, z = o["m"][9:12]
        if name == "wall_railing_1" and bridges.query((x, z))[0] < BRIDGE_M:
            continue
        ground = w.ground(x, z, SHIFT)
        if plant:  # sink a little more on steep ground so the downhill side of the trunk stays covered
            slope = math.hypot(w.ground(x + 1, z, SHIFT) - w.ground(x - 1, z, SHIFT),
                               w.ground(x, z + 1, SHIFT) - w.ground(x, z - 1, SHIFT)) / 2
            want = ground - min(0.03 + 0.3 * slope, 0.35)
        else:
            want = ground + lamp_base[name]
        moves["plants" if plant else name].append(want - y)
        o["m"][10] = want
    before = len(w.objs)
    w.objs = [o for o in w.objs if "\\plants" not in o["path"].lower()
              or w.ground(o["m"][9], o["m"][11], SHIFT) > 0]
    print("plants standing in the sea removed", before - len(w.objs))
    for name, v in moves.items():
        v = np.abs(np.array(v))
        print(f"{name}: {len(v)}, moved a median of {np.median(v):.2f} m, {(v > 0.5).sum()} by over 0.5 m, "
              f"{(v > 2).sum()} by over 2 m, most {v.max():.2f} m")
    if "--write" in sys.argv:
        w.save(WRP)
        print("written")


if __name__ == "__main__":
    main()
