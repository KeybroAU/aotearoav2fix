"""Move the wrecked cars that block a highway onto its shoulder.

    python park_wrecks.py IN.wrp OUT.wrp

A wreck counts as blocking when any of it is within 3.2 m of the middle of the road (the tar is 4 m each side). It goes to the
nearest clear spot beside the road, more or less in line with it. Run clear_highways.py --loot afterwards.
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter

import numpy as np
from scipy.spatial import cKDTree

from highways import facing, lines
from smooth_roads import ROOT, model_half
from tidy_roads import axis, corners, overlap
from wrp import World, matrix, stem

INSIDE, EDGE = 3.2, 4.5


def main() -> None:
    w = World(sys.argv[1])
    net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))
    hw = lines(net)
    p, t = np.vstack([c["p"] for c in hw]), np.vstack([facing(c["p"]) for c in hw])
    road = cKDTree(p)
    other = cKDTree(np.vstack([np.array([a[:2] for a in q["points"]], float) for q in net["roads"] if q["kind"] != "highway"]))
    cache, rng, done = {}, np.random.default_rng(7), Counter()
    solid = [o for o in w.objs if "\\plants" not in o["path"].lower() and not o["path"].startswith("nzbush") and not stem(o).startswith(("asf1_", "aotearoa_water"))]
    tree = cKDTree([(o["m"][9], o["m"][11]) for o in solid])

    def near(x, z, ax, hx, hz):
        """Smallest distance from the middle of the road to the car."""
        i = road.query_ball_point((x, z), 14)
        if not i:
            return 99.0
        c = p[i] - (x, z)
        return float(np.hypot(np.maximum(np.abs(c @ ax) - hx, 0), np.maximum(np.abs(c @ np.array([-ax[1], ax[0]])) - hz, 0)).min())

    def free(box, me):
        for i in tree.query_ball_point(box.mean(0), 32):
            o = solid[i]
            if o is me:
                continue
            h = model_half(o["path"], cache) or (4.0, 4.0)
            if overlap(box, corners(o["m"][9], o["m"][11], axis(o), h[0] + 0.3, h[1] + 0.3)):
                return False
        return True

    for o in solid:
        if not stem(o).startswith("wreck_") or "c130" in stem(o):
            continue
        x, y, z = o["m"][9:12]
        hx, hz = model_half(o["path"], cache)
        if near(x, z, axis(o), hx, hz) >= INSIDE:
            continue
        i = int(road.query((x, z))[1])
        best = None
        for along in range(-80, 81, 4):
            j = i + along
            if not 0 <= j < len(p) or math.dist(p[j], p[i]) > abs(along) * 1.1 + 1:
                continue
            side = np.array([-t[j][1], t[j][0]])
            for way in (1, -1):
                keep_side = way * float((np.array([x, z]) - p[i]) @ np.array([-t[i][1], t[i][0]])) >= 0
                to = p[j] + way * side * (EDGE + hx + 0.3)
                turn = math.degrees(math.atan2(t[j][0], t[j][1])) + (0 if keep_side else 180)
                cost = abs(along) + (0 if keep_side else 15)
                if best and cost >= best[0]:
                    continue
                ground = w.ground(*to)
                if ground < 1.0 or abs(ground - w.ground(*p[j])) > 1.2 or other.query(to)[0] < 9:
                    continue
                f = math.radians(turn)
                ax = np.array([math.cos(f), -math.sin(f)])
                if near(*to, ax, hx, hz) < EDGE - 0.1 or not free(corners(*to, ax, hx, hz), o):
                    continue
                best = (cost, to, turn)
        if best is None:
            done["no room, left"] += 1
            print("  no room near", stem(o), round(x), round(z))
            continue
        _, to, turn = best
        up = y - w.ground(x, z)
        m = list(matrix(float(to[0]), w.ground(*to) + up, float(to[1]), (turn + float(rng.uniform(-6, 6))) % 360))
        u = np.array([m[6], m[8]])  # lean with the climb of the road
        rise = (w.ground(*(to + u * hz)) - w.ground(*(to - u * hz))) / (2 * hz)
        k = 1 / math.sqrt(1 + rise * rise)
        m[3:9] = [float(v) for v in (-u[0] * rise * k, k, -u[1] * rise * k, u[0] * k, rise * k, u[1] * k)]
        o["m"] = m
        done["moved"] += 1
    print(dict(done))
    w.save(sys.argv[2])


if __name__ == "__main__":
    main()
