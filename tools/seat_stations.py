"""Stand each railway station beside its track, platform to the rails, instead of on top of it.

    python seat_stations.py [file.wrp]            say what would change
    python seat_stations.py [file.wrp] --write    change it

Only stations with track running under them move, to the nearest flat free spot along the line. Plants there make way.
The station model has no loot spots, so nothing else has to follow. Run it after lay_rail.py.
"""
from __future__ import annotations

import json
import math
import sys

import numpy as np
from scipy.spatial import cKDTree

from highways import facing, rail_plan
from place_nz_models import WRP
from smooth_roads import ROOT, heights
from tidy_roads import Roads, Solids, axis, corners
from wrp import World, stem

NAME = "rail_station_big"
FLOOR = 5.14    # the model's middle above the ground it stands on
GAP = 1.9       # from the middle of the track to the platform edge


def main() -> None:
    path = next((a for a in sys.argv[1:] if a.endswith(".wrp")), WRP)
    w = World(path)
    net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))
    plan = [p for p, _ in rail_plan(net)]
    p, t = np.vstack(plan), np.vstack([facing(q) for q in plan])
    rails, solids, streets, ground = cKDTree(p), Solids(w), Roads(), w.h.astype(np.float64)
    moved = []

    def gap(x: float, z: float, ax: np.ndarray, half) -> float:
        i = rails.query_ball_point((x, z), math.hypot(*half) + 6)
        if not i:
            return 9.0
        d = p[i] - (x, z)
        return float(np.maximum(np.abs(d @ ax) - half[0], np.abs(d @ np.array([-ax[1], ax[0]])) - half[1]).min())

    for o, half in zip(solids.o, solids.size):
        m = o["m"]
        if stem(o) != NAME or gap(m[9], m[11], axis(o), half) >= 1.7:
            continue
        here, best = np.array([m[9], m[11]]), None
        for i in rails.query_ball_point(here, 130)[::2]:
            for side in (1, -1):
                out = side * np.array([-t[i][1], t[i][0]])      # from the track towards the station; its platform is at the back
                for off in (GAP + 0.1, GAP + 0.6, GAP + 1.2):
                    c = p[i] + out * (half[1] + off)
                    ax = np.array([out[1], -out[0]])
                    if best is not None and math.dist(c, here) >= best[0]:
                        continue
                    if gap(*c, ax, half) < GAP or len(streets.inside(*c, ax, half[0] + 0.7, half[1] + 0.7)):
                        continue
                    box = corners(*c, ax, half[0] + 0.5, half[1] + 0.5)
                    if solids.hit(box, o):
                        continue
                    n = np.array([-ax[1], ax[0]])
                    h = heights(ground, np.array([c + a * half[0] * ax + b * half[1] * n for a in np.linspace(-1, 1, 7) for b in np.linspace(-1, 1, 5)]))
                    cost = math.dist(c, here) + 25 * np.ptp(h)
                    if h.min() < 1.0 or np.ptp(h) > 1.6 or (best is not None and cost >= best[0]):
                        continue
                    best = (cost, c, ax, out, float(np.median(h)), float(np.ptp(h)))
        if best is None:
            print(f"  no room near {here.round().tolist()}, left")
            continue
        _, c, ax, out, level, relief = best
        print(f"  {here.round().tolist()} moved {math.dist(c, here):.0f} m to {c.round().tolist()}, ground uneven by {relief:.1f} m")
        o["m"] = [float(ax[0]), 0.0, float(ax[1]), 0.0, 1.0, 0.0, float(out[0]), 0.0, float(out[1]), float(c[0]), level + FLOOR, float(c[1])]
        solids.refresh()
        moved.append((c, ax, half))
    if moved:
        mid = cKDTree([c for c, _, _ in moved])
        keep = []
        for o in w.objs:
            if "\\plants" in o["path"].lower() or o["path"].startswith("nzbush"):
                q = np.array([o["m"][9], o["m"][11]])
                if any(abs((q - moved[k][0]) @ moved[k][1]) < moved[k][2][0] + 1.5 and abs((q - moved[k][0]) @ np.array([-moved[k][1][1], moved[k][1][0]])) < moved[k][2][1] + 1.5
                       for k in mid.query_ball_point(q, 20)):
                    continue
            keep.append(o)
        print(len(moved), "stations moved,", len(w.objs) - len(keep), "plants cleared")
        w.objs = keep
    if "--write" in sys.argv:
        w.save(path)
        print("written", path)


if __name__ == "__main__":
    main()
