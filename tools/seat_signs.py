"""Put every spawned town and road sign back on the ground after the terrain has changed.

    python seat_signs.py [mission folder]     default: the repo's mission
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from place_nz_models import MAP_DIR, SHIFT, WRP
from wrp import World


def seat(mission: Path) -> dict[str, int]:
    world, moved = World(WRP), {}
    for name in ("signs_spawner.json", "roadsigns_spawner.json"):
        path = mission / "aotearoa" / name
        data = json.loads(path.read_text(encoding="utf-8"))
        moved[name] = 0
        for o in data["Objects"]:
            x, y, z = o["pos"]
            ground = world.ground(x, z, SHIFT)
            if abs(ground - y) > 0.1:
                o["pos"][1] = round(ground, 2)
                moved[name] += 1
        path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")
    return moved


if __name__ == "__main__":
    print(seat(Path(sys.argv[1]) if len(sys.argv) > 1 else MAP_DIR / "mission" / "dayzOffline.aotearoa"))
