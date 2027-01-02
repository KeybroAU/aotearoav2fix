"""Compare the surface the ground shows before and after coarse_ground.py, metre by metre.

    python check_ground.py IN.wrp LAYERS_IN OUT.wrp LAYERS_OUT
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import numpy as np

from coarse_ground import codes_of, load, shown, slots_of, squares


def main() -> None:
    a, la, b, lb = map(Path, sys.argv[1:5])
    surfaces: dict[tuple[str, str], int] = {}

    def world(path, folder):
        raw, n, at, grid, names, tail = load(path)
        table = np.full((len(names), 4), -1, np.int32)
        for i, name in enumerate(names):
            if name:
                for k, pair in enumerate(slots_of(folder / name.split("\\")[-1])):
                    if any(pair):
                        table[i, k] = surfaces.setdefault(pair, len(surfaces))
        return raw, n, at, grid, names, tail, table

    A, B = world(a, la), world(b, lb)
    print("heights same:", A[0][24:A[2]] == B[0][24:B[2]], " objects same:", A[0][A[5]:] == B[0][B[5]:])
    print("materials", len(A[4]), "->", len(B[4]), " squares", A[1], "->", B[1])
    wrong, empty, total, bad = 0, 0, 0, Counter()
    for col in range(64):
        for row in range(64):
            name = f"M_{col:03d}_{row:03d}_lco.png"
            got = []
            for w, folder in ((A, la), (B, lb)):
                mats = w[3][squares(row, w[1], True)[:, None], squares(col, w[1])[None, :]][56:-56, 56:-56]
                if not all(w[4][m].split("\\")[-1].startswith(f"P_{col:03d}-{row:03d}_") for m in np.unique(mats)):
                    raise SystemExit(f"tile {col}-{row} uses another tile's material")
                path = folder / name if (folder / name).exists() else la / name
                got.append(shown(codes_of(path)[56:-56, 56:-56], mats, w[6]))
            diff = (got[0] != got[1]) & (got[0] != -1)
            wrong += int(diff.sum())
            empty += int((got[1] == -1).sum())
            total += diff.size
            if diff.any():
                bad[f"{col}-{row}"] = int(diff.sum())
    print(f"{total - wrong} of {total} square metres show the same surface ({1 - wrong / total:.6f}), {empty} show an empty slot")
    print("most changed tiles (of 160,000):", bad.most_common(8))


if __name__ == "__main__":
    main()
