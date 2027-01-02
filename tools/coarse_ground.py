"""Give the ground bigger squares so DayZ keeps the small objects, without changing how the ground looks.

    python coarse_ground.py IN.wrp LAYERS_IN OUT.wrp LAYERS_OUT N

IN.wrp has 4096 x 4096 ground squares of 6.25 m, OUT.wrp gets N x N (512 or 1024). Heights and objects stay as they are.
LAYERS_OUT gets every material the new world uses, and the mask pictures that had to change.

A 400 m tile has one mask picture: 1 pixel a metre, 56 pixels of border on each side, north at the top. Its colour mixes
the material's four slots: red, green and blue are how far slots 1, 2 and 3 cover what is below them, and (128,85,64) is
an even mix of all four. Every tile gets one material holding all the surfaces it shows, and mask pixels are painted over
where a small square swapped a surface (paved roads, verges). Only a tile with five surfaces needs more materials.
No slot is left empty, because an empty one shows black where the mask blurs into it.

World row 0 is the south edge, mask row 0 and tile row 0 are the north edge.
"""
from __future__ import annotations

import re
import struct
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

from pave_roads import read_names

COLORS = np.array([(0, 0, 0), (255, 0, 0), (0, 255, 0), (0, 0, 255), (128, 85, 64)], np.uint8)
MIX = 4
BORDER = 56
STAGE = re.compile(r'class Stage(\d+)\s*\{\s*texture="([^"]*)";', re.S)


def slots_of(path: Path) -> list[tuple[str, str]]:
    found = {int(n): tex for n, tex in STAGE.findall(path.read_text(encoding="utf-8"))}
    return [(found.get(3 + 2 * i, ""), found.get(4 + 2 * i, "")) for i in range(4)]


def write_rvmat(text: str, slots: list[tuple[str, str]]) -> str:
    for i, pair in enumerate(slots):
        for stage, tex, gen in ((3 + 2 * i, pair[0], 1), (4 + 2 * i, pair[1], 2)):
            text, n = re.subn(rf'(class Stage{stage}\s*\{{\s*texture=")[^"]*(";\s*texGen=)\d+',
                              lambda m: m[1] + tex + m[2] + str(gen if tex else 0), text, count=1, flags=re.S)
            if n != 1:
                raise SystemExit(f"material has no Stage{stage}")
    return text


def codes_of(path: Path) -> np.ndarray:
    im = np.asarray(Image.open(path).convert("RGB"))
    out = np.full(im.shape[:2], 255, np.uint8)
    for i, c in enumerate(COLORS):
        out[(im == c).all(2)] = i
    if (out == 255).any():
        raise SystemExit(f"{path.name} has a colour that is not a slot")
    return out


def load(path: Path):
    raw = path.read_bytes()
    n, _, tx, ty = struct.unpack_from("<4I", raw, 4)
    at = 24 + tx * ty * 4
    grid = np.frombuffer(raw, "<u2", n * n, at).reshape(n, n)
    names, tail = read_names(raw, at + 2 * n * n)
    return raw, n, at, grid, [x.decode() for x in names], tail


def squares(tile: int, n: int, flip: bool = False) -> np.ndarray:
    """The ground square under each of a tile's 512 mask pixels, along one axis."""
    metres = tile * 400 - BORDER + np.arange(512) + 0.5
    at = np.floor((25600 - metres if flip else metres) / (25600 / n)).astype(int)
    return at.clip(0, n - 1)


def shown(codes, mats, table):
    """Surface number each pixel shows. table: material -> 4 surface numbers, -1 for an empty slot. -2 is the even mix."""
    sl = table[mats]
    out = np.take_along_axis(sl, np.minimum(codes, 3)[..., None].astype(int), 2)[..., 0]
    mix = codes == MIX
    same = (sl == sl[..., :1]).all(2)
    out[mix] = np.where(same[mix], sl[..., 0][mix], -2)
    return out


def main() -> None:
    src, lin, dst, lout = map(Path, sys.argv[1:5])
    n = int(sys.argv[5])
    if n not in (512, 1024, 2048):
        raise SystemExit("N is 512, 1024 or 2048")
    raw, old_n, at, grid, names, tail = load(src)
    if old_n != 4096:
        raise SystemExit("this world has bigger squares already")
    lout.mkdir(parents=True, exist_ok=True)
    if any(lout.iterdir()):
        raise SystemExit(f"{lout} is not empty")
    surfaces: dict[tuple[str, str], int] = {}
    table = np.full((len(names), 4), -1, np.int32)
    for i, name in enumerate(names):
        if name:
            for k, pair in enumerate(slots_of(lin / name.split("\\")[-1])):
                if any(pair):
                    table[i, k] = surfaces.setdefault(pair, len(surfaces))
    pairs = list(surfaces)
    new = np.zeros((n, n), np.uint16)
    out_names = [""]
    stats = Counter()
    for col in range(64):
        for row in range(64):
            mask = lin / f"M_{col:03d}_{row:03d}_lco.png"
            codes = codes_of(mask)
            zs, xs = squares(row, 4096, True), squares(col, 4096)
            mats = grid[zs[:, None], xs[None, :]]
            inside = np.zeros((512, 512), bool)
            inside[BORDER:-BORDER, BORDER:-BORDER] = True
            own = np.unique(mats[inside])
            surf = shown(codes, mats, table)
            # the border belongs to other tiles, whose slots mean other things: there only paving carries over
            plain = np.array([not names[m].endswith(("_paved.rvmat", "_verge.rvmat")) for m in np.unique(mats)])
            is_plain = plain[np.searchsorted(np.unique(mats), mats)]
            tile_slots = [Counter(surf[inside & (codes == k)].tolist()) for k in range(4)]
            for c in tile_slots:
                c.pop(-1, None)
                c.pop(-2, None)
            base = [t.most_common(1)[0][0] if t else -1 for t in tile_slots]
            want = Counter(surf[inside].tolist())
            want.pop(-1, None)
            mixes = want.pop(-2, 0)
            if mixes:  # the mix needs the slots as its own material has them
                m = Counter(mats[inside & (surf == -2)].tolist()).most_common(1)[0][0]
                base = table[m].tolist()
            # each surface once, the rarest left out when there are more than four
            full = []
            for s in base:
                full.append(s if s in want and s not in full or mixes else -1)
            for s, _ in want.most_common():
                if s not in full and -1 in full:
                    full[full.index(-1)] = s
            for s, c in want.most_common():  # a common surface beats a rare one that only held its slot
                if s not in full and not mixes:
                    k = min(range(4), key=lambda q: want[full[q]])
                    if want[full[k]] < c:
                        full[k] = s
            if len([s for s in full if s >= 0]) > 1:
                top = want.most_common(1)[0][0]
                full = [s if s >= 0 else top for s in full]
            template = (lin / names[own[0]].split("\\")[-1]).read_text(encoding="utf-8")
            made: dict[tuple, int] = {}

            def material(sl) -> int:
                key = tuple(sl)
                if key not in made:
                    name = f"P_{col:03d}-{row:03d}_G{len(made):02d}.rvmat"
                    text = write_rvmat(template, [pairs[s] if s >= 0 else ("", "") for s in key])
                    (lout / name).write_text(text, encoding="utf-8", newline="\n")
                    made[key] = len(out_names)
                    out_names.append("maps\\aotearoa\\data\\layers\\" + name)
                return made[key]

            bz, bx = squares(row, n, True), squares(col, n)
            blocks = (bz[:, None] * n + bx[None, :])
            painted = codes.copy()
            lut = np.arange(len(pairs) + 2)

            def paint(where, sl) -> None:
                s = surf[where]
                c = codes[where].copy()
                for v in np.unique(s):
                    hit = s == v
                    if v >= 0 and v in sl:
                        keep = np.array([k < 4 and sl[k] == v for k in range(5)])[c]
                        c[hit & ~keep] = sl.index(v)
                    elif v == -2:
                        pass
                    else:
                        stats["lost" if v >= 0 else "was empty"] += int(hit.sum())
                painted[where] = c

            missing = [s for s in want if s not in full]
            special = np.unique(blocks[inside & np.isin(surf, missing)]) if missing else []
            left = inside & ~np.isin(blocks, special)
            paint(left, full)
            rows = np.unique(bz[BORDER:-BORDER])
            cols = np.unique(bx[BORDER:-BORDER])
            new[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1] = material(full)
            for b in special:
                here = inside & (blocks == b)
                need = Counter(surf[here].tolist())
                need.pop(-1, None)
                need.pop(-2, None)
                sl = list(full)
                for s, c in need.most_common():
                    if s not in sl:
                        k = min(range(4), key=lambda q: need.get(sl[q], 0))
                        if need.get(sl[k], 0) < c:
                            sl[k] = s
                paint(here, sl)
                new[b // n, b % n] = material(sl)
                stats["special squares"] += 1
            # carry paint a little way into the border, so the blur at a tile's edge stays right
            edge = ~inside & ~is_plain
            if edge.any():
                g = [k for k in range(4) if full[k] >= 0 and "cp_gravel" in pairs[full[k]][1].lower()]
                if g:
                    painted[edge & np.isin(surf, [full[k] for k in g])] = g[0]
            if (painted != codes).any():
                stats["masks"] += 1
                stats["pixels painted"] += int((painted != codes)[inside].sum())
                Image.fromarray(COLORS[painted]).save(lout / mask.name)
            stats["materials"] += len(made)
    if len(out_names) > 32767:  # the game reads the number as signed
        raise SystemExit("too many materials")
    body = bytearray(raw[:4]) + struct.pack("<2I", n, n) + raw[12:20] + struct.pack("<f", 25600 / n) + raw[24:at]
    body += new.astype("<u2").tobytes() + struct.pack("<I", len(out_names))
    for name in out_names:
        body += (struct.pack("<I", len(name)) + name.encode() if name else b"") + struct.pack("<I", 0)
    dst.write_bytes(body + raw[tail:])
    print(dict(stats))


if __name__ == "__main__":
    main()
