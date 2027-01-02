"""Compare the surface each sampled mask pixel shows before and after coarse_ground.py.

    python check_ground.py IN.wrp LAYERS_IN OUT.wrp LAYERS_OUT
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from coarse_ground import read_names, slot_map, slots_of


def load(wrp: Path):
    raw = wrp.read_bytes()
    lx, ly, tx, ty = struct.unpack_from("<4I", raw, 4)
    mat_at = 24 + tx * ty * 4
    grid = np.frombuffer(raw, "<u2", lx * ly, mat_at).reshape(ly, lx)
    names, _ = read_names(raw, mat_at + 2 * lx * ly)
    return lx, grid, names


def main() -> None:
    src, layers_in, dst, layers_out = map(Path, sys.argv[1:5])
    n0, grid0, names0 = load(src)
    n1, grid1, names1 = load(dst)
    rng = np.random.default_rng(1)
    slots_cache: dict[tuple[str, int], list] = {}
    mask_cache: dict[tuple[str, int, int], np.ndarray] = {}

    def slots(folder: Path, names: list[str], idx: int):
        key = (str(folder), idx)
        if key not in slots_cache:
            path = folder / Path(names[idx]).name
            if not path.exists():
                path = layers_in / Path(names[idx]).name
            slots_cache[key] = slots_of(path)
        return slots_cache[key]

    def mask(folder: Path, col: int, row: int) -> np.ndarray:
        key = (str(folder), col, row)
        if key not in mask_cache:
            path = folder / f"M_{col:03d}_{row:03d}_lco.png"
            if not path.exists():
                path = layers_in / path.name
            mask_cache[key] = slot_map(np.array(Image.open(path).convert("RGB")))
        return mask_cache[key]

    match = 0
    empty = 0
    total = 200000
    k = n0 // n1
    for _ in range(total):
        z = int(rng.integers(0, n0))
        x = int(rng.integers(0, n0))
        tile_col, tile_row = x // 64, 63 - (z // 64)
        y, xx = (63 - (z % 64)) * 8 + int(rng.integers(0, 8)), (x % 64) * 8 + int(rng.integers(0, 8))
        old_slots = slots(layers_in, names0, int(grid0[z, x]))
        old = old_slots[int(mask(layers_in, tile_col, tile_row)[y, xx])]
        if not old[0] and not old[1]:
            old = next((s for s in old_slots if s[0] or s[1]), ("", ""))
        new_idx = int(grid1[z // k, x // k])
        new_slots = slots(layers_out, names1, new_idx)
        new = new_slots[int(mask(layers_out, tile_col, tile_row)[y, xx])]
        if not new[0] and not new[1]:
            empty += 1
        match += old == new
    print(f"{match} of {total} sampled pixels keep their surface ({match / total:.4f})")
    print(f"{empty} of {total} sampled pixels land on an empty material slot")


if __name__ == "__main__":
    main()
