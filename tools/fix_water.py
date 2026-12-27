"""Keep lake water inside the lake, and lift station ground that sits under the sea."""
from __future__ import annotations

import json
import re
import struct
from pathlib import Path

import numpy as np
from PIL import Image

MAP = Path(r"P:\maps\aotearoa")
WRP = MAP / "world" / "aotearoa.wrp"
PNG = MAP / "source" / "heightmap_4096.png"
META = MAP / "source" / "heightmap.json"
CELL = 6.25
GRID = 4096

raw = bytearray(WRP.read_bytes())
h = np.frombuffer(bytes(raw), dtype="<f4", count=GRID * GRID, offset=24).reshape(GRID, GRID).copy()
before = h.copy()

Image.MAX_IMAGE_PIXELS = None
sat = np.asarray(Image.open(MAP / "source" / "satellite_25600.png"))
sat_rows = np.clip((25600 - (np.arange(GRID) * CELL + CELL / 2)).astype(int), 0, 25599)
sat_cols = np.clip((np.arange(GRID) * CELL + CELL / 2).astype(int), 0, 25599)
sample = sat[sat_rows][:, sat_cols]
ocean = (sample[:, :, 0] < 45) & (sample[:, :, 2] > sample[:, :, 0] + 15) & (sample[:, :, 2] > 40)
land = ~ocean
water = np.flipud(np.asarray(Image.open(MAP / "source" / "water_4096.png")))
lake = water[:, :, 0] > 40

def terr_at(grid, x, z):
    r = int(np.clip(z / CELL, 0, GRID - 1))
    c = int(np.clip(x / CELL, 0, GRID - 1))
    return float(grid[r, c])

def in_lake(x, z):
    r = int(np.clip(z / CELL, 0, GRID - 1))
    c = int(np.clip(x / CELL, 0, GRID - 1))
    return bool(lake[r, c])

def raise_pad(x, z, radius, target, blend):
    r0 = int(np.clip((z - radius - blend) / CELL, 0, GRID - 1))
    r1 = int(np.clip((z + radius + blend) / CELL, 0, GRID - 1))
    c0 = int(np.clip((x - radius - blend) / CELL, 0, GRID - 1))
    c1 = int(np.clip((x + radius + blend) / CELL, 0, GRID - 1))
    zz = (np.arange(r0, r1 + 1) + 0.5) * CELL
    xx = (np.arange(c0, c1 + 1) + 0.5) * CELL
    d = np.hypot(xx[None, :] - x, zz[:, None] - z)
    w = np.clip((radius + blend - d) / max(blend, 0.1), 0.0, 1.0)
    w = w * w * (3 - 2 * w)
    w[d <= radius] = 1.0
    patch = h[r0:r1 + 1, c0:c1 + 1]
    lifted = np.maximum(patch, target)
    h[r0:r1 + 1, c0:c1 + 1] = patch * (1 - w) + lifted * w

low_land = land & ~lake & (h < 0.0)
h = np.where(low_land, 0.6, h)
print("dry land cells lifted out of the sea", int(low_land.sum()))

for x, z in ((13156.9, 8124.6), (10406.3, 6380.3)):
    raise_pad(x, z, 28.0, 2.2, 16.0)
    print("station pad", x, z, "now", terr_at(h, x, z))

start = bytes(raw).find(b"dz\\structures\\residential\\houses\\house_2w02.p3d") - 60
prefix = bytes(raw[:start])
objs = []
off = start
while off + 60 <= len(raw):
    plen = struct.unpack_from("<I", raw, off + 52)[0]
    if plen == 0 or plen > 260 or off + 60 + plen > len(raw):
        break
    mat = bytes(raw[off:off + 48])
    oid = struct.unpack_from("<I", raw, off + 48)[0]
    midx = struct.unpack_from("<I", raw, off + 56)[0]
    path = bytes(raw[off + 60:off + 60 + plen]).decode("ascii")
    x, y, z = struct.unpack_from("<fff", raw, off + 36)
    objs.append({"mat": mat, "id": oid, "midx": midx, "path": path, "x": x, "y": y, "z": z})
    off += 60 + plen
tail = bytes(raw[off:])

def spills(obj):
    if "water" not in obj["path"].lower():
        return False
    bad = 0
    for dx in (-24, -12, 0, 12, 24):
        for dz in (-24, -12, 0, 12, 24):
            x, z = obj["x"] + dx, obj["z"] + dz
            if (not in_lake(x, z)) and terr_at(before, x, z) < obj["y"] - 0.2:
                bad += 1
    return bad >= 3

kept = []
removed = 0
reseated = 0
for obj in objs:
    if spills(obj):
        removed += 1
        continue
    path = obj["path"].lower()
    if not any(k in path for k in ("water", "ship_", "ferry", "bridge")):
        old = terr_at(before, obj["x"], obj["z"])
        new = terr_at(h, obj["x"], obj["z"])
        lift = new - old
        if lift > 0.05:
            if obj["y"] - old > 2.0 and "rail_station" in path:
                obj["y"] = new + 0.05
            else:
                obj["y"] = obj["y"] + lift
            mat = bytearray(obj["mat"])
            struct.pack_into("<f", mat, 40, obj["y"])
            obj["mat"] = bytes(mat)
            reseated += 1
    kept.append(obj)

print("water tiles removed", removed, "objects reseated", reseated, "kept", len(kept))

# Lake cells deeper inside the shore should still have a tile nearby.
tiles = [(o["x"], o["z"]) for o in kept if "water" in o["path"].lower()]
uncovered = 0
lake_cells = 0
ys, xs = np.nonzero(lake)
for r, c in zip(ys[::8], xs[::8]):
    lake_cells += 1
    x, z = c * CELL, r * CELL
    if not any((x - tx) ** 2 + (z - tz) ** 2 <= 40 ** 2 for tx, tz in tiles):
        uncovered += 1
print("sampled lake cells", lake_cells, "without a nearby tile", uncovered)

out = bytearray(prefix)
for obj in kept:
    path = obj["path"].encode("ascii")
    out += obj["mat"]
    out += struct.pack("<III", obj["id"], len(path), obj["midx"])
    out += path
out += tail
out[24:24 + GRID * GRID * 4] = np.asarray(h, dtype="<f4").tobytes()
WRP.write_bytes(out)

meta = json.loads(META.read_text(encoding="utf-8"))
black = float(meta["png_black_m"])
white = float(meta["png_white_m"])
scaled = np.clip((h - black) / (white - black), 0.0, 1.0)
png = np.rint(scaled * 65535.0).astype(np.uint16)
Image.fromarray(np.flipud(png)).save(PNG)
print("wrote", WRP)

def shift_y(x, y, z, name):
    old = terr_at(before, x, z)
    new = terr_at(h, x, z)
    lift = new - old
    if lift <= 0.05:
        return y
    if y - old > 2.0 and "Station" in name:
        return new + 0.2
    return y + lift

pat = re.compile(r'(<group name="([^"]+)" pos=")([0-9.\-]+) ([0-9.\-]+) ([0-9.\-]+)(")')
for path in (
    MAP / 'mission' / 'dayzOffline.aotearoa' / 'mapgrouppos.xml',
    Path(r'C:\Program Files (x86)\Steam\steamapps\common\DayZServer\mpmissions\dayzOffline.aotearoa\mapgrouppos.xml'),
):
    text = path.read_text(encoding='utf-8')
    changed = 0
    pieces = []
    last = 0
    for m in pat.finditer(text):
        pieces.append(text[last:m.start()])
        x, y, z = float(m.group(3)), float(m.group(4)), float(m.group(5))
        ny = shift_y(x, y, z, m.group(2))
        if abs(ny - y) > 0.01:
            changed += 1
        pieces.append(f'{m.group(1)}{x:.6f} {ny:.6f} {z:.6f}{m.group(6)}')
        last = m.end()
    pieces.append(text[last:])
    path.write_text(''.join(pieces), encoding='utf-8')
    print('loot', path.name, 'moved', changed)
