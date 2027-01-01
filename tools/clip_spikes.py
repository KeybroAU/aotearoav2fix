"""Take off single sharp peaks and holes in the ground.

    python clip_spikes.py IN.wrp OUT.wrp

Where the ground beside a road or a terrace was shaped, some lone height samples were left standing metres above or below
their neighbours, which show as pyramids. Each becomes the middle value of the nine around it. Ground under roads, railways,
buildings and bridges stays, and so do lake banks and the shore. What stands on ground that moves goes with it.
"""
from __future__ import annotations

import json
import math
import sys

import numpy as np
from scipy.ndimage import median_filter
from scipy.spatial import cKDTree

from highways import lines, rail_plan, resample
from smooth_roads import ROOT, heights, model_half
from wrp import CELL, GRID, World, stem

SHARP = 1.0  # metres above or below the middle of its neighbours


def main() -> None:
    w = World(sys.argv[1])
    old = w.h.astype(np.float64)
    net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))
    ways = cKDTree(np.vstack([resample(np.array([a[:2] for a in q["points"]], float)) for q in net["roads"] if q["kind"] != "highway" and len(q["points"]) > 1]
                             + [c["p"] for c in lines(net)] + [p for p, _ in rail_plan(net)]))
    cache, held = {}, {}
    for o in w.objs:
        low, name = o["path"].lower(), stem(o)
        if "\\plants" in low or low.startswith("nzbush") or "\\rocks" in low or "\\roads\\" in low or name.startswith(("wall_", "lamp_", "power_pole", "stone", "rock_", "wreck_", "rail_track")):
            continue
        reach = 45.0 if "water" in name else math.hypot(*(model_half(o["path"], cache) or (12.0, 12.0))) + 7.0
        held.setdefault(math.ceil(reach / 6) * 6, []).append((o["m"][9], o["m"][11]))
    held = {k: cKDTree(v) for k, v in held.items()}
    new, touched = old.copy(), 0
    for turn in range(4):
        mid = median_filter(new, 3)
        r, c = np.nonzero((np.abs(new - mid) > SHARP) & (new > 1.0) & (mid > 1.0))
        p = np.c_[c, r] * CELL
        ok = ways.query(p)[0] > 11.5
        for reach, tree in held.items():
            ok &= tree.query(p)[0] > reach
        new[r[ok], c[ok]] = mid[r[ok], c[ok]]
        touched += int(ok.sum())
    lift = heights(new, xy := np.array([(o["m"][9], o["m"][11]) for o in w.objs])) - heights(old, xy)
    for o, d in zip(w.objs, lift):
        if abs(d) > 0.01 and "water" not in stem(o) and "bridge" not in stem(o):
            o["m"][10] += float(d)
    print(touched, "spikes clipped, most", round(float(np.abs(new - old).max()), 1), "m;", int((np.abs(lift) > 0.05).sum()), "things moved with the ground")
    w.h[:] = new.astype(w.h.dtype)
    w.save(sys.argv[2])


if __name__ == "__main__":
    main()
