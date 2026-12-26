"""Switch town ground from grass to gravel in the generated layer materials.

Towns were painted as pasture, so DayZ grew grass through the streets. This
rewrites the rvmat files for every layer tile that overlaps a town, replacing
grass and tall-grass surfaces with gravel. The world file keeps the same
material names, so the Terrain Builder export does not have to be repeated.
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

MAP_DIR = Path(__file__).resolve().parents[1]
LAYERS = MAP_DIR / "data" / "layers"
TOWNS = MAP_DIR / "source" / "towns.csv"
TILE_M = 400.0
GRID = 64
REPLACEMENTS = (
    ("cp_grass_tall_nopx.paa", "cp_gravel_nopx.paa"),
    ("cp_grass_tall_ca.paa", "cp_gravel_ca.paa"),
    ("cp_grass_nopx.paa", "cp_gravel_nopx.paa"),
    ("cp_grass_ca.paa", "cp_gravel_ca.paa"),
)


def town_tiles() -> set[tuple[int, int]]:
    tiles: set[tuple[int, int]] = set()
    with TOWNS.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            x = float(row["x"])
            y = float(row["y"])
            radius = float(row["radius"]) * 1.05
            min_tx = max(0, int(math.floor((x - radius) / TILE_M)))
            max_tx = min(GRID - 1, int(math.floor((x + radius) / TILE_M)))
            min_ty = max(0, int(math.floor((y - radius) / TILE_M)))
            max_ty = min(GRID - 1, int(math.floor((y + radius) / TILE_M)))
            for tx in range(min_tx, max_tx + 1):
                for ty in range(min_ty, max_ty + 1):
                    # Layer filenames count tile rows from the north edge.
                    tiles.add((tx, GRID - 1 - ty))
    return tiles


def main() -> None:
    tiles = town_tiles()
    changed = 0
    scanned = 0
    for tx, ty in sorted(tiles):
        for path in LAYERS.glob(f"P_{tx:03d}-{ty:03d}_*.rvmat"):
            scanned += 1
            text = path.read_text(encoding="utf-8")
            updated = text
            for old, new in REPLACEMENTS:
                updated = updated.replace(old, new)
            if updated != text:
                path.write_text(updated, encoding="utf-8")
                changed += 1
    print(f"town tiles {len(tiles)}; rvmats scanned {scanned}; rewritten {changed}")


if __name__ == "__main__":
    main()
