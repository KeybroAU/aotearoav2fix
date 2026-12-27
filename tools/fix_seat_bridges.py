"""Turn wood bridges onto the road and flatten pads under building footprints only."""
from __future__ import annotations

import json
import math
import re
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, r"C:\Users\harri\AppData\Local\Temp\merkgod-boots")
from odol56_fixed import parse_model_info

MAP = Path(r"P:\maps\aotearoa")
WRP = MAP / "world" / "aotearoa.wrp"
PNG = MAP / "source" / "heightmap_4096.png"
META = MAP / "source" / "heightmap.json"
BRIDGES_TB = MAP / "source" / "objects" / "bridges_tb.txt"
CELL = 6.25
GRID = 4096
MARGIN = 1.2

BUILDING_PREFIX = (
    "house_", "shed_", "village_", "city_", "office", "church", "factory",
    "workshop", "rail_station", "mil_guardhouse", "mil_barracks", "mil_firestation",
    "airfield_", "bunker", "busstation", "bach", "woolshed", "doc_hut", "dairy",
    "hobbit",
)
CUSTOM_HALF = {
    "bach": (5.0, 6.0),
    "woolshed": (8.0, 16.0),
    "doc_hut": (4.5, 4.5),
    "dairy": (6.5, 8.0),
    "hobbit_hole": (5.5, 5.5),
}

raw = bytearray(WRP.read_bytes())
h = np.frombuffer(bytes(raw), dtype="<f4", count=GRID * GRID, offset=24).reshape(GRID, GRID).copy()
before = h.copy()

start = bytes(raw).find(b"dz\\structures\\residential\\houses\\house_2w02.p3d") - 60
prefix = bytes(raw[:start])
objs = []
off = start
while off + 60 <= len(raw):
    plen = struct.unpack_from("<I", raw, off + 52)[0]
    if plen == 0 or plen > 260 or off + 60 + plen > len(raw):
        break
    mat = struct.unpack_from("<12f", raw, off)
    oid = struct.unpack_from("<I", raw, off + 48)[0]
    midx = struct.unpack_from("<I", raw, off + 56)[0]
    path = bytes(raw[off + 60 : off + 60 + plen]).decode("ascii")
    objs.append({
        "mat": mat, "id": oid, "midx": midx, "path": path,
        "stem": Path(path.replace("\\", "/")).stem.lower(),
        "x": mat[9], "y": mat[10], "z": mat[11],
    })
    off += 60 + plen
tail = bytes(raw[off:])


def yaw_matrix(x, y, z, yaw_deg):
    a = math.radians(yaw_deg)
    c, s = math.cos(a), math.sin(a)
    return struct.pack("<12f", c, 0.0, -s, 0.0, 1.0, 0.0, s, 0.0, c, x, y, z)


def yaw_of(mat):
    return math.degrees(math.atan2(mat[6], mat[8])) % 360.0


def is_building(stem):
    return any(stem.startswith(p) or stem == p for p in BUILDING_PREFIX)


bbox_cache = {}


def model_half(obj):
    stem = obj["stem"]
    if stem in bbox_cache:
        return bbox_cache[stem]
    if stem in CUSTOM_HALF:
        hx, hz = CUSTOM_HALF[stem]
        bbox_cache[stem] = (hx + MARGIN, hz + MARGIN)
        return bbox_cache[stem]
    path = Path(r"P:\\") / obj["path"]
    half = None
    if path.exists() and path.read_bytes()[:4] == b"ODOL":
        mi = parse_model_info(path.read_bytes())
        mn, mx = mi["bbox_min"], mi["bbox_max"]
        half = (max(abs(mn[0]), abs(mx[0])) + MARGIN, max(abs(mn[2]), abs(mx[2])) + MARGIN)
    bbox_cache[stem] = half
    return half


def rect_max(grid, x, z, yaw, hx, hz):
    rad = math.hypot(hx, hz)
    r0 = int(np.clip((z - rad) / CELL, 0, GRID - 1))
    r1 = int(np.clip((z + rad) / CELL, 0, GRID - 1))
    c0 = int(np.clip((x - rad) / CELL, 0, GRID - 1))
    c1 = int(np.clip((x + rad) / CELL, 0, GRID - 1))
    zz = (np.arange(r0, r1 + 1) + 0.5) * CELL
    xx = (np.arange(c0, c1 + 1) + 0.5) * CELL
    dx = xx[None, :] - x
    dz = zz[:, None] - z
    a = math.radians(yaw)
    c, s = math.cos(a), math.sin(a)
    local_x = dx * c + dz * (-s)
    local_z = dx * s + dz * c
    inside = (np.abs(local_x) <= hx) & (np.abs(local_z) <= hz)
    patch = grid[r0:r1 + 1, c0:c1 + 1]
    if not np.any(inside):
        r = int(np.clip(z / CELL, 0, GRID - 1))
        cidx = int(np.clip(x / CELL, 0, GRID - 1))
        return float(grid[r, cidx])
    return float(patch[inside].max())


def patch_rect(grid, x, z, yaw, hx, hz, target, blend):
    rad = math.hypot(hx, hz) + blend
    r0 = int(np.clip((z - rad) / CELL, 0, GRID - 1))
    r1 = int(np.clip((z + rad) / CELL, 0, GRID - 1))
    c0 = int(np.clip((x - rad) / CELL, 0, GRID - 1))
    c1 = int(np.clip((x + rad) / CELL, 0, GRID - 1))
    zz = (np.arange(r0, r1 + 1) + 0.5) * CELL
    xx = (np.arange(c0, c1 + 1) + 0.5) * CELL
    dx = xx[None, :] - x
    dz = zz[:, None] - z
    a = math.radians(yaw)
    c, s = math.cos(a), math.sin(a)
    local_x = dx * c + dz * (-s)
    local_z = dx * s + dz * c
    ox = np.maximum(np.abs(local_x) - hx, 0.0)
    oz = np.maximum(np.abs(local_z) - hz, 0.0)
    dist = np.hypot(ox, oz)
    w = np.clip(1.0 - dist / max(blend, 0.1), 0.0, 1.0)
    w = w * w * (3.0 - 2.0 * w)
    patch = grid[r0:r1 + 1, c0:c1 + 1]
    grid[r0:r1 + 1, c0:c1 + 1] = patch * (1.0 - w) + target * w


def terr(grid, x, z):
    r = int(np.clip(z / CELL, 0, GRID - 1))
    c = int(np.clip(x / CELL, 0, GRID - 1))
    return float(grid[r, c])


turned = 0
for obj in objs:
    if obj["stem"] != "bridge_wood_25":
        continue
    yaw = (yaw_of(obj["mat"]) + 90.0) % 360.0
    obj["mat"] = struct.unpack("<12f", yaw_matrix(obj["x"], obj["y"], obj["z"], yaw))
    turned += 1
print("wood bridges turned", turned)

pads = 0
missing = set()
for obj in objs:
    if not is_building(obj["stem"]):
        continue
    half = model_half(obj)
    if half is None:
        missing.add(obj["stem"])
        continue
    high = rect_max(h, obj["x"], obj["z"], yaw_of(obj["mat"]), half[0], half[1])
    if high <= obj["y"] + 0.18:
        continue
    patch_rect(h, obj["x"], obj["z"], yaw_of(obj["mat"]), half[0], half[1], obj["y"], blend=8.0)
    pads += 1
    if pads <= 30:
        print(f"  pad {obj['stem']} {obj['x']:.1f},{obj['z']:.1f} high {high:.2f} -> {obj['y']:.2f}")
print("pads flattened", pads, "missing bbox", sorted(missing))

reseated = 0
for obj in objs:
    if any(k in obj["stem"] for k in ("bridge", "water", "ferry", "ship_")):
        continue
    old = terr(before, obj["x"], obj["z"])
    new = terr(h, obj["x"], obj["z"])
    if abs(new - old) < 0.05 or abs(obj["y"] - old) > 1.2:
        continue
    obj["y"] += new - old
    mat = list(obj["mat"])
    mat[10] = obj["y"]
    obj["mat"] = tuple(mat)
    reseated += 1
print("objects reseated", reseated)

# sanity: terrain change should stay local
delta = np.abs(h - before)
print("cells changed", int((delta > 0.05).sum()), "max drop", float((before - h).max()), "max rise", float((h - before).max()))

out = bytearray(prefix)
for obj in objs:
    path = obj["path"].encode("ascii")
    out += struct.pack("<12f", *obj["mat"])
    out += struct.pack("<III", obj["id"], len(path), obj["midx"])
    out += path
out += tail
out[24:24 + GRID * GRID * 4] = np.asarray(h, dtype="<f4").tobytes()
WRP.write_bytes(out)

meta = json.loads(META.read_text(encoding="utf-8"))
scaled = np.clip((h - float(meta["png_black_m"])) / (float(meta["png_white_m"]) - float(meta["png_black_m"])), 0.0, 1.0)
Image.fromarray(np.flipud(np.rint(scaled * 65535.0).astype(np.uint16))).save(PNG)
print("wrote", WRP)

lines = []
changed = 0
for line in BRIDGES_TB.read_text(encoding="utf-8").splitlines():
    parts = line.split(";")
    if parts and parts[0].strip('"') == "bridge_wood_25" and len(parts) > 3:
        parts[3] = f"{(float(parts[3]) + 90.0) % 360.0:.1f}"
        changed += 1
        line = ";".join(parts)
    lines.append(line)
BRIDGES_TB.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("bridges_tb updated", changed)

pat = re.compile(r'(<group name="([^"]+)" pos=")([0-9.\-]+) ([0-9.\-]+) ([0-9.\-]+)(")')
for path in (
    MAP / "mission" / "dayzOffline.aotearoa" / "mapgrouppos.xml",
    Path(r"C:\Program Files (x86)\Steam\steamapps\common\DayZServer\mpmissions\dayzOffline.aotearoa\mapgrouppos.xml"),
):
    if not path.exists():
        continue
    text = path.read_text(encoding="utf-8")
    moved = 0
    pieces = []
    last = 0
    for m in pat.finditer(text):
        pieces.append(text[last:m.start()])
        x, y, z = float(m.group(3)), float(m.group(4)), float(m.group(5))
        old = terr(before, x, z)
        new = terr(h, x, z)
        ny = y
        if abs(new - old) >= 0.05 and abs(y - old) <= 1.5:
            ny = y + (new - old)
            moved += 1
        pieces.append(f"{m.group(1)}{x:.6f} {ny:.6f} {z:.6f}{m.group(6)}")
        last = m.end()
    pieces.append(text[last:])
    path.write_text("".join(pieces), encoding="utf-8")
    print("loot moved", moved, path)
