"""Remove the false copy of the East Cape coast that stood in the sea at the map's eastern edge.

    python sink_ghost_coast.py IN.wrp OUT.wrp [mission folder]

The heightmap held that coastline twice, the second time about 700 m too far east with a straight cliff on its west side.
Its ground goes down to the sea floor, and what stood on it comes off the map and out of the mission's loot spots.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as nd

from wrp import CELL, World

INSIDE = (2950, 3990)    # a height cell on the false coast (row, column)
FLOOR = -14.0


def main() -> None:
    w = World(Path(sys.argv[1]))
    lab, _ = nd.label(w.h > -1.0)
    ghost = lab == lab[INSIDE]
    if not lab[INSIDE] or ghost.sum() > 20000:
        sys.exit("no false coast here")
    real = (w.h > -1.0) & ~ghost
    near = nd.distance_transform_edt(~ghost)
    zone = (near < 16) & (near < nd.distance_transform_edt(~real))
    flat = np.where(zone, np.minimum(w.h, FLOOR), w.h)
    w.h[:] = np.where(zone, np.minimum(nd.gaussian_filter(flat, 3), -6.0), w.h)

    def on(x: float, z: float) -> bool:
        return 0 <= x < 25600 and 0 <= z < 25600 and bool(zone[int(z / CELL), int(x / CELL)])
    before = len(w.objs)
    w.objs = [o for o in w.objs if not on(o["m"][9], o["m"][11])]
    w.save(Path(sys.argv[2]))
    print(int(zone.sum()), "height points sunk,", before - len(w.objs), "objects removed")
    if len(sys.argv) > 3:
        for path in sorted(Path(sys.argv[3]).rglob("*.xml")):
            text = path.read_text(encoding="utf-8", errors="surrogateescape")
            hits = [0]

            def drop(m: re.Match) -> str:
                line = m.group(0)
                p = re.search(r'pos="([-\d.]+) [-\d.]+ ([-\d.]+)"', line) or re.search(r'\bx="([-\d.]+)".*?\bz="([-\d.]+)"', line)
                if p and on(float(p[1]), float(p[2])):
                    hits[0] += 1
                    return ""
                return line
            new = re.sub(r"[^\n]*(?:/>|</group>)[^\n]*\n", drop, text)
            if hits[0]:
                print(path.name, hits[0], "spots removed")
                path.write_text(new, encoding="utf-8", errors="surrogateescape", newline="\n")


if __name__ == "__main__":
    main()
