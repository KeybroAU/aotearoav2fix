"""Swap the wire fence panels, which never show in game, for wooden fences that do.

    python wood_fences.py            say what would change
    python wood_fences.py --write    change world/aotearoa.wrp

wall_fen1_5 stands in the world but the game draws nothing for it. Farm paddocks get post and rail, gardens get palings.
Run tidy_roads.py first: it turns the panels the right way.
"""
from __future__ import annotations

import math
import sys
from collections import Counter

import numpy as np
from scipy.spatial import cKDTree

from place_nz_models import WRP
from tidy_roads import FENCE, lean
from wrp import World, stem

WALLS = "dz\\structures\\walls\\"
PALING = ("wall_wood2_5_nolc", 2.5, 0.01)  # model, half length, height of its middle above the ground
RAIL = ("wall_woodf_5", 2.6, 0.06)
FARM = 60.0  # this close to a woolshed a fence belongs to the farm


def main() -> None:
    w = World(WRP)
    sheds = cKDTree([(o["m"][9], o["m"][11]) for o in w.objs if "woolshed" in stem(o)])
    done, farm, drop = Counter(), [], set()
    for o in w.objs:
        if stem(o) != FENCE:
            continue
        if sheds.query((o["m"][9], o["m"][11]))[0] < FARM:
            farm.append(o)
            drop.add(id(o))
        else:
            o["path"] = f"{WALLS}{PALING[0]}.p3d"
            lean(w, o, 0, PALING[1], PALING[2])
            done["garden palings"] += 1
    # Farm fences: join the panels into runs, then lay post and rail end to end along each.
    ends = {id(o): (np.array([o["m"][9], o["m"][11]]), np.array([o["m"][0], o["m"][2]]) / math.hypot(o["m"][0], o["m"][2])) for o in farm}
    left, new, ids = farm[:], [], max(o["id"] for o in w.objs)
    while left:
        run = [left.pop()]
        p0, u = ends[id(run[0])]
        grown = True
        while grown:
            grown = False
            for o in left[:]:
                p, v = ends[id(o)]
                if abs(u @ v) > 0.99 and any(math.dist(p, ends[id(q)][0]) < 5.6 for q in run) and abs((p - p0) @ np.array([-u[1], u[0]])) < 0.8:
                    run.append(o)
                    left.remove(o)
                    grown = True
        along = [(ends[id(o)][0] - p0) @ u for o in run]
        a, b = min(along) - 2.5, max(along) + 2.5
        n = max(1, round((b - a) / (2 * RAIL[1])))
        for k in range(n):
            c = p0 + u * (a + (k + 0.5) * (b - a) / n)
            ids += 1
            o = {**run[0], "id": ids, "path": f"{WALLS}{RAIL[0]}.p3d",
                 "m": [float(u[0]), 0.0, float(u[1]), 0.0, 1.0, 0.0, float(-u[1]), 0.0, float(u[0]), float(c[0]), 0.0, float(c[1])]}
            lean(w, o, 0, RAIL[1], RAIL[2])
            new.append(o)
        done["farm runs"] += 1
    done["farm post and rail pieces"] = len(new)
    w.objs = [o for o in w.objs if id(o) not in drop] + new
    print(dict(done))
    if "--write" in sys.argv:
        w.save(WRP)
        print("written")


if __name__ == "__main__":
    main()
