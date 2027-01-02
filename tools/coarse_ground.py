"""Give the ground bigger squares so DayZ keeps the small objects.

    python coarse_ground.py IN.wrp LAYERS_IN OUT.wrp LAYERS_OUT N

N is 512, 1024 or 2048. Heights and objects stay as they are. A new square keeps its
material only when that material fills every mask slot the square uses. Otherwise
the square gets one material that keeps each used mask slot in its original
place, because the game reads those slot numbers from the tile mask. The mask
files are left unchanged.

Grid row 0 is the south edge. Mask row 0 and tile row 0 are the north edge.
"""
from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

COLORS = np.array([(0, 0, 0), (255, 0, 0), (0, 255, 0), (0, 0, 255), (128, 85, 64), (255, 255, 0)], np.uint8)
STAGE = re.compile(r'class Stage(\d+)\s*\{\s*texture="([^"]*)";', re.S)


def read_names(raw: bytes, at: int) -> tuple[list[str], int]:
    count = struct.unpack_from("<I", raw, at)[0]
    at += 4
    names = []
    for _ in range(count):
        parts = []
        while True:
            n = struct.unpack_from("<I", raw, at)[0]
            at += 4
            if n == 0:
                break
            parts.append(raw[at:at + n])
            at += n
        names.append(b"".join(parts).decode("ascii"))
    return names, at


def write_names(names: list[str]) -> bytes:
    out = bytearray(struct.pack("<I", len(names)))
    for name in names:
        raw = name.encode("ascii")
        if raw:
            out += struct.pack("<I", len(raw)) + raw
        out += struct.pack("<I", 0)
    return bytes(out)


def slots_of(path: Path) -> list[tuple[str, str]]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    found = {int(n): tex for n, tex in STAGE.findall(text)}
    return [(found.get(3 + 2 * i, ""), found.get(4 + 2 * i, "")) for i in range(6)]


def write_rvmat(template: str, slots: list[tuple[str, str]]) -> str:
    text = template
    for i in range(6):
        nopx, ca = slots[i] if i < len(slots) else ("", "")
        for stage, tex, gen in ((3 + 2 * i, nopx, 1 if nopx else 0), (4 + 2 * i, ca, 2 if ca else 0)):
            text, n = re.subn(
                rf'(class Stage{stage}\s*\{{\s*texture=")[^"]*(";\s*texGen=)\d+',
                lambda m, tex=tex, gen=gen: m.group(1) + tex + m.group(2) + str(gen),
                text,
                count=1,
                flags=re.S,
            )
            if n != 1:
                raise SystemExit(f"material template has no Stage{stage}")
    return text


def slot_map(mask: np.ndarray) -> np.ndarray:
    packed = mask[:, :, 0].astype(np.uint32) << 16 | mask[:, :, 1].astype(np.uint32) << 8 | mask[:, :, 2]
    out = np.full(mask.shape[:2], 255, np.uint8)
    for i, (r, g, b) in enumerate(COLORS):
        out[packed == ((int(r) << 16) | (int(g) << 8) | int(b))] = i
    if (out == 255).any():
        y, x = np.argwhere(out == 255)[0]
        raise SystemExit(f"mask colour not in the slot list: {tuple(int(v) for v in mask[y, x])}")
    return out


def main() -> None:
    src, layers_in, dst, layers_out = map(Path, sys.argv[1:5])
    n = int(sys.argv[5])
    if 4096 % n or n % 64:
        raise SystemExit("N must divide 4096 and be a multiple of 64")
    raw = src.read_bytes()
    lx, ly, tx, ty = struct.unpack_from("<4I", raw, 4)
    if (lx, ly) != (4096, 4096):
        raise SystemExit(f"expected 4096 ground squares, got {lx} x {ly}")
    mat_at = 24 + tx * ty * 4
    grid = np.frombuffer(raw, "<u2", lx * ly, mat_at).reshape(ly, lx)
    names, tail_at = read_names(raw, mat_at + 2 * lx * ly)
    layers_out.mkdir(parents=True, exist_ok=True)

    cache: dict[int, list[tuple[str, str]]] = {}

    def slots(idx: int) -> list[tuple[str, str]]:
        if idx not in cache:
            cache[idx] = slots_of(layers_in / Path(names[idx]).name)
        return cache[idx]

    templates: dict[tuple[int, int], str] = {}

    def template(col: int, row: int) -> str:
        key = (col, row)
        if key not in templates:
            hits = sorted(layers_in.glob(f"P_{col:03d}-{row:03d}_*.rvmat"))
            if not hits:
                raise SystemExit(f"no material for tile {col}-{row}")
            templates[key] = hits[0].read_text(encoding="utf-8", errors="ignore")
        return templates[key]

    k = 4096 // n
    side = k * 8
    new_grid = np.zeros((n, n), np.uint16)
    new_names = list(names)
    kept = mixed = over = lost = 0
    masks: dict[tuple[int, int], np.ndarray] = {}
    # Slot maps are cached per tile. A full RGB cache of every mask is too large.
    shared: dict[tuple, int] = {}
    conflicts = 0

    for row_n in range(n):
        if row_n % 32 == 0:
            print(f"row {row_n}/{n}", flush=True)
        for col_n in range(n):
            z0, x0 = row_n * k, col_n * k
            block = grid[z0:z0 + k, x0:x0 + k]
            tile_col, tile_row = x0 // 64, 63 - (z0 // 64)
            key = (tile_col, tile_row)
            if key not in masks:
                masks[key] = slot_map(np.array(Image.open(layers_in / f"M_{tile_col:03d}_{tile_row:03d}_lco.png").convert("RGB")))
            mask = masks[key]
            y0, x0m = (63 - ((z0 + k - 1) % 64)) * 8, (x0 % 64) * 8
            choice = mask[y0:y0 + side, x0m:x0m + side]
            same = bool(np.all(block == block[0, 0]))
            if same:
                filled = slots(int(block[0, 0]))
                used = set(int(v) for v in np.unique(choice))
                if all(filled[slot][0] or filled[slot][1] for slot in used):
                    new_grid[row_n, col_n] = int(block[0, 0])
                    kept += 1
                    continue
            mixed += 1
            votes: list[dict[tuple[str, str], int]] = [{} for _ in range(6)]
            for dz in range(k):
                for dx in range(k):
                    sl = slots(int(block[dz, dx]))
                    # piece row 0 is the north edge; block row 0 is the south edge
                    ys, xs = slice((k - 1 - dz) * 8, (k - dz) * 8), slice(dx * 8, dx * 8 + 8)
                    fallback = next((s for s in sl if s[0] or s[1]), ("", ""))
                    for slot in range(6):
                        hit = int((choice[ys, xs] == slot).sum())
                        if not hit:
                            continue
                        pair = sl[slot] if sl[slot][0] or sl[slot][1] else fallback
                        votes[slot][pair] = votes[slot].get(pair, 0) + hit
            chosen = []
            square_conflict = False
            for slot in range(6):
                if not votes[slot]:
                    chosen.append(("", ""))
                    continue
                best = max(votes[slot], key=votes[slot].get)
                chosen.append(best)
                missed = sum(votes[slot].values()) - votes[slot][best]
                if missed:
                    square_conflict = True
                    lost += missed
            if square_conflict:
                conflicts += 1
            share = (tile_col, tile_row, tuple(chosen))
            if share in shared:
                new_grid[row_n, col_n] = shared[share]
                continue
            name = f"maps\\aotearoa\\data\\layers\\Q_{tile_col:03d}-{tile_row:03d}_{len(shared):05d}.rvmat"
            (layers_out / Path(name).name).write_text(write_rvmat(template(tile_col, tile_row), chosen), encoding="utf-8", newline="\n")
            new_names.append(name)
            if len(new_names) > 65535:
                raise SystemExit("more materials than a world file can index")
            shared[share] = len(new_names) - 1
            new_grid[row_n, col_n] = shared[share]

    out = bytearray(raw[:4])
    out += struct.pack("<4If", n, n, tx, ty, 25600 / n)
    out += raw[24:mat_at]
    out += new_grid.astype("<u2").tobytes()
    out += write_names(new_names)
    out += raw[tail_at:]
    dst.write_bytes(out)
    print(f"kept {kept}, mixed {mixed}, squares with a slot conflict {conflicts}, pixels that lost their surface {lost}")
    print(f"materials {len(new_names)}, wrote {dst}")


if __name__ == "__main__":
    main()
