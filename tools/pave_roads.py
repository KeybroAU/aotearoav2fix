"""Keep grass and forest litter off the roads outside the towns.

    python pave_roads.py            say what would change
    python pave_roads.py --write    change world/aotearoa.wrp and add the materials to P:/maps/aotearoa/data/layers

Each 6.25 m square of ground points at one layer material. Squares a road covers get a copy of their material with every
growing surface swapped for gravel, and the middle of highways and streets gets nothing else. Safe to run again.
"""
from __future__ import annotations

import json
import re
import struct
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from highways import lines as highway_lines
from place_nz_models import WRP
from smooth_roads import ROOT, road_samples
from wrp import CELL, GRID, World

LAYERS = Path("P:/maps/aotearoa/data/layers")
GROWS = re.compile(r"surfaces(?:_bliss)?\\data\\terrain\\(?:cp_(?:grass_tall|grass|broadleaf_\w+?\d|conifer_\w+?\d)|en_(?:grass\d|forest_con))_(nopx|ca)\.paa", re.I)
ANY = re.compile(r"surfaces(?:_bliss)?\\data\\terrain\\(?:cp_(?:grass_tall|grass|gravel|rock|dirt|broadleaf_\w+?\d|conifer_\w+?\d)|en_(?:grass\d|forest_con))_(nopx|ca)\.paa", re.I)
SWAPS = {"paved": (ANY, "cp_gravel"), "verge": (GROWS, "cp_gravel")}


def read_names(raw: bytes, at: int) -> tuple[list[bytes], int]:
    count = struct.unpack_from("<I", raw, at)[0]
    at += 4
    out = []
    for _ in range(count):
        name = b""
        while True:  # an entry is a run of strings closed by an empty one
            n = struct.unpack_from("<I", raw, at)[0]
            at += 4
            if n == 0:
                break
            name += raw[at:at + n]
            at += n
        out.append(name)
    return out, at


def main() -> None:
    path = next((a for a in sys.argv[1:] if a.endswith('.wrp')), WRP)
    w = World(path)
    at = 24 + GRID * GRID * 4
    grid = np.frombuffer(w.prefix, "<u2", GRID * GRID, at).reshape(GRID, GRID).copy()
    names, end = read_names(w.prefix, at + GRID * GRID * 2)
    known = {n: i for i, n in enumerate(names)}
    net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))
    want = np.zeros((GRID, GRID), np.uint8)  # 1 verge, 2 paved
    for q in net["roads"] + [{"kind": "highway", "points": c["p"].tolist()} for c in highway_lines(net)]:
        s = road_samples(q, 1.0)
        if s is None:
            continue
        half = net["kinds"][q["kind"]]["width"] / 2
        p, _, side = s
        for off in np.arange(-half - 1.0, half + 1.01, 0.5):
            c = ((p + side * off) / CELL).astype(int).clip(0, GRID - 1)
            want[c[:, 1], c[:, 0]] = np.maximum(want[c[:, 1], c[:, 0]], 1)
        if q["kind"] in ("highway", "street"):
            for off in (-1.0, 0.0, 1.0):
                c = ((p + side * off) / CELL).astype(int).clip(0, GRID - 1)
                want[c[:, 1], c[:, 0]] = 2
    done, added, texts = Counter(), {}, {}
    for r, c in zip(*np.nonzero(want)):
        old = names[grid[r, c]]
        kind = "paved" if want[r, c] == 2 else "verge"
        if not old or old.endswith((b"_paved.rvmat", b"_verge.rvmat")):
            continue
        key = (old, kind)
        if key not in added:
            stem = old.decode().split("\\")[-1][:-6]
            pattern, to = SWAPS[kind]
            text = (LAYERS / f"{stem}.rvmat").read_text(encoding="utf-8")
            new = pattern.sub(lambda m: f"surfaces\\data\\terrain\\{to}_{m[1]}.paa", text)
            if new == text:
                added[key] = None
            else:
                name = old[:-6] + f"_{kind}.rvmat".encode()
                if name not in known:
                    known[name] = len(names)
                    names.append(name)
                added[key] = known[name]
                texts[f"{stem}_{kind}.rvmat"] = new
        if added[key] is not None:
            grid[r, c] = added[key]
            done[kind] += 1
    print(dict(done), "squares changed,", len(texts), "materials added,", len(names), "in all")
    if len(names) > 65535:
        sys.exit("too many materials")
    if "--write" in sys.argv:
        out = bytearray(w.prefix[:at])
        out += grid.astype("<u2").tobytes() + struct.pack("<I", len(names))
        for n in names:
            out += (struct.pack("<I", len(n)) + n if n else b"") + struct.pack("<I", 0)
        w.prefix = bytes(out) + w.prefix[end:]
        for name, text in texts.items():
            (LAYERS / name).write_text(text, encoding="utf-8")
        w.save(path)
        print("written")


if __name__ == "__main__":
    main()
