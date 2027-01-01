"""Take event spots (wrecks, cars, planks, roadblocks) out of cfgeventspawns.xml where they fall on an NZ building's lot.

    python clear_spawns.py WORLD.wrp PLACEMENT.json MISSION [MISSION ...] [--write]
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

from scipy.spatial import cKDTree

from wrp import World, stem

ROOM = 1.5      # metres kept clear round the outline


def main() -> None:
    wrp, sizes, *missions = [a for a in sys.argv[1:] if a != "--write"]
    size = json.load(open(sizes, encoding="utf-8"))
    lots = [(o["m"], size["Land_" + stem(o)]) for o in World(wrp).objs if "Land_" + stem(o) in size and "harbour" not in stem(o)]
    tree = cKDTree([(m[9], m[11]) for m, _ in lots])
    for mission in missions:
        path, gone, event = Path(mission) / "cfgeventspawns.xml", Counter(), ""
        out = []
        for line in path.read_bytes().decode("utf-8").splitlines(True):
            event = (re.search(r'<event name="([^"]+)"', line) or [0, event])[1]
            at = re.search(r'<pos x="([-\d.]+)" z="([-\d.]+)"', line)
            hit = False
            if at:
                x, z = float(at[1]), float(at[2])
                for k in tree.query_ball_point((x, z), 45):
                    m, s = lots[k]
                    dx, dz = x - m[9], z - m[11]
                    u, v = dx * m[0] + dz * m[2], dx * m[6] + dz * m[8]
                    hit |= s["x"][0] - ROOM < u < s["x"][1] + ROOM and s["z"][0] - ROOM < v < s["z"][1] + ROOM
            if hit:
                gone[event] += 1
            else:
                out.append(line)
        print(path, dict(gone) or "nothing in the way")
        if gone and "--write" in sys.argv:
            path.write_bytes("".join(out).encode("utf-8"))


if __name__ == "__main__":
    main()
