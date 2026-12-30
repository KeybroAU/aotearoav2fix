"""Take away the steep mounds under the guard and control towers.

    python level_towers.py            say what would change
    python level_towers.py --write    change world/aotearoa.wrp

An earlier pass lifted the ground to meet the towers' origins, which sit 6 to 10 m above their feet. The ground is
filled back in from the land around each mound, with a level pad under the tower. Run seat_buildings.py,
seat_plants.py and place_nz_models.py --write afterwards.
"""
from __future__ import annotations

import sys

import numpy as np

from place_nz_models import WRP
from wrp import CELL, GRID, World, stem

PAD = {"mil_guardtower": 6.0, "mil_atc_small": 13.0}
REACH = 32.0
KEEP = ("mil_guardhouse", "bunker", "mil_barracks", "house_", "shed_")


def main() -> None:
    w = World(WRP)
    towers = [(o["m"][9], o["m"][11], PAD[stem(o)], stem(o)) for o in w.objs if stem(o) in PAD]
    r, c = np.mgrid[0:GRID, 0:GRID].astype(np.float32) * CELL
    free = np.zeros((GRID, GRID), bool)
    for x, z, _, _ in towers:
        free |= np.hypot(c - x, r - z) < REACH
    for o in w.objs:
        if stem(o).startswith(KEEP):
            x, z = o["m"][9], o["m"][11]
            i, j = int(z / CELL), int(x / CELL)
            if free[max(i - 3, 0):i + 4, max(j - 3, 0):j + 4].any():
                free[np.hypot(c - x, r - z) < 13] = False
    before = w.h.copy()
    rows, cols = np.where(free)
    h = w.h.astype(np.float64)
    h[free] = np.nanmedian(h[free])
    for _ in range(3000):
        h[rows, cols] = (h[rows - 1, cols] + h[rows + 1, cols] + h[rows, cols - 1] + h[rows, cols + 1]) / 4
    for x, z, pad, name in towers:
        spot = (np.hypot(c - x, r - z) < pad + CELL) & free
        level = float(np.median(h[spot]))
        h[spot] = level
        i, j = round(z / CELL), round(x / CELL)
        ring = np.hypot(c - x, r - z)
        rim = h[(ring > pad + CELL) & (ring < pad + 2.5 * CELL)]
        print(f"{name} {x:.0f} {z:.0f}: {before[i, j]:.1f} -> {level:.1f} m, ground around the pad {rim.min():.1f} to {rim.max():.1f}")
    w.h = h.astype(np.float32)
    print("samples changed", int((np.abs(w.h - before) > 0.05).sum()))
    if "--write" in sys.argv:
        w.save(WRP)
        print("written")


if __name__ == "__main__":
    main()
