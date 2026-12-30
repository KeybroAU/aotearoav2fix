"""Stand every vanilla building at the height the official maps use, and mend the wrecked ship.

    python seat_buildings.py            say what would change
    python seat_buildings.py --write    change world/aotearoa.wrp

tools/building_heights.json holds how far each building's origin sits above the ground on Chernarus (or Livonia),
measured in game with SurfaceY. Run place_nz_models.py --write afterwards so mapgrouppos.xml follows.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from place_nz_models import SHIFT, WRP
from wrp import World, stem

HEIGHTS = json.loads(Path(__file__).with_name("building_heights.json").read_text(encoding="utf-8"))
SHIP = {"ship_big_backb": 17.145, "ship_big_castle": 27.302, "ship_big_backa": 18.661, "ship_big_frontb": 16.808,
        "ship_big_fronta": 18.308}  # vanilla heights above the sea
TOLERANCE = 0.1
DRY_GROUND = 0.5  # lower than this it stands in or beside the sea on purpose


def main() -> None:
    w = World(WRP)
    moved = defaultdict(list)
    shelter = float(np.median([o["m"][10] - w.ground(o["m"][9], o["m"][11], SHIFT) for o in w.objs if stem(o) == "busstation_wall"]))
    for o in w.objs:
        name, (x, y, z) = stem(o), o["m"][9:12]
        if name in SHIP:
            want, limit = SHIP[name], TOLERANCE
        elif name == "busstation_wall":
            want, limit = w.ground(x, z, SHIFT) + shelter, 0.3
        elif name in HEIGHTS and not name.startswith("container"):
            ground = w.ground(x, z, SHIFT)
            if ground < DRY_GROUND:
                continue
            want, limit = ground + HEIGHTS[name], TOLERANCE
        else:
            continue
        if abs(want - y) > limit:
            moved[name].append(want - y)
            o["m"][10] = want
    for name, v in sorted(moved.items(), key=lambda kv: -abs(np.median(kv[1]))):
        print(f"{name}: {len(v)} moved, median {np.median(v):+.2f} m, range {min(v):+.2f} to {max(v):+.2f}")
    print("total", sum(map(len, moved.values())))
    if "--write" in sys.argv:
        w.save(WRP)
        print("written")


if __name__ == "__main__":
    main()
