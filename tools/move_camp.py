"""Bring the Waiouru Ammunition Area up out of Lake Taupo.

    python move_camp.py IN.wrp OUT.wrp              move its buildings to open ground towards Waiouru
    python move_camp.py --mission FROM_DIR TO_DIR   move its gas, infected and crate spawns to match

The camp had been laid out on the bed of the lake, up to 10 m under the water line. Run before lake_water.py. The loot spots
follow with clear_highways.py --loot.
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from place_nz_models import flatten_disc
from smooth_roads import ROOT
from tidy_roads import Roads
from wrp import World, stem

OLD = (19361.2, 16455.0)
REACH = 75.0
RECORD = ROOT / "source" / "moved_camp.json"


def main() -> None:
    w = World(sys.argv[1])
    kit = [o for o in w.objs if stem(o).startswith(("mil_", "bunker")) and math.dist(OLD, (o["m"][9], o["m"][11])) < REACH]
    roads = Roads()
    solid = cKDTree([(o["m"][9], o["m"][11]) for o in w.objs if "\\plants" not in o["path"].lower() and o not in kit])
    plants = cKDTree([(o["m"][9], o["m"][11]) for o in w.objs if "\\plants" in o["path"].lower()])
    lakes = np.vstack([np.array(p, float) for q in json.loads((ROOT / "source" / "lakes.json").read_text(encoding="utf-8")) for p in q["outlines"]])
    lakes = cKDTree(lakes)
    best = None
    for x in np.arange(OLD[0] - 1800, OLD[0] + 1800, 25):
        for z in np.arange(OLD[1] - 2600, OLD[1] + 400, 25):
            if solid.query((x, z))[0] < 85 or lakes.query((x, z))[0] < 260:
                continue
            g = [w.ground(x + r * math.cos(a), z + r * math.sin(a)) for r in (0, 25, 50, 62) for a in np.arange(0, 6.28, 0.7)]
            road = roads.clear(x, z)
            if road < 75:
                continue
            cost = (max(g) - min(g)) * 60 + len(plants.query_ball_point((x, z), 60)) * 12 + max(road - 160, 0) + 0.4 * math.dist((x, z), OLD)
            if best is None or cost < best[0]:
                best = (cost, x, z, max(g) - min(g), road)
    _, x, z, rise, road = best
    print(f"{len(kit)} buildings from {OLD} to {x:.0f} {z:.0f}, ground there varies {rise:.1f} m, road {road:.0f} m away")
    seat = [o["m"][10] - w.ground(o["m"][9], o["m"][11]) for o in kit]
    flat, before = float(np.mean([w.ground(x + a, z + b) for a in (-30, 0, 30) for b in (-30, 0, 30)])), w.h.copy()
    flatten_disc(w, x, z, 56, flat, 18)
    was = World.__new__(World)
    was.h = before
    gone = len(w.objs)
    w.objs = [o for o in w.objs if "\\plants" not in o["path"].lower() or math.dist((x, z), (o["m"][9], o["m"][11])) > 56]
    for o in w.objs:
        if math.dist((x, z), (o["m"][9], o["m"][11])) < 82:
            o["m"][10] += w.ground(o["m"][9], o["m"][11]) - was.ground(o["m"][9], o["m"][11])
    for o, up in zip(kit, seat):
        o["m"][9] += x - OLD[0]
        o["m"][11] += z - OLD[1]
        o["m"][10] = w.ground(o["m"][9], o["m"][11]) + up
    print(gone - len(w.objs), "plants cleared")
    RECORD.write_text(json.dumps({"from": OLD, "to": [float(x), float(z)], "ground": round(flat, 2)}) + "\n")
    w.save(sys.argv[2])


def mission(src: Path, dst: Path) -> None:
    r = json.loads(RECORD.read_text())
    dx, dz = r["to"][0] - OLD[0], r["to"][1] - OLD[1]

    def shift(m: re.Match) -> str:
        x, z = float(m[2]), float(m[4])
        if math.dist((x, z), OLD) > REACH:
            return m[0]
        shift.n += 1
        return f"{m[1]}{x + dx:.1f}{m[3]}{z + dz:.1f}{m[5]}"

    for name in ("cfgeventspawns.xml", "env/zombie_territories.xml"):
        shift.n = 0
        text = re.sub(r'(\bx=")([-\d.]+)("\s+z=")([-\d.]+)(")', shift, (src / name).read_text(encoding="utf-8"))
        (dst / name).write_text(text, encoding="utf-8", newline="\n")
        print(name, shift.n, "moved")
    raw = (src / "cfgEffectArea.json").read_text(encoding="utf-8")
    text, n = re.subn(r"19361\.2,(\s+)[\d.]+,(\s+)16455\.0", lambda m: f"{r['to'][0]:.1f},{m[1]}{r['ground']},{m[2]}{r['to'][1]:.1f}", raw)
    json.loads(text)
    (dst / "cfgEffectArea.json").write_text(text, encoding="utf-8", newline="\n")
    print("cfgEffectArea.json", n, "moved")


if __name__ == "__main__":
    if sys.argv[1] == "--mission":
        mission(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        main()
