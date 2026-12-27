"""Final pad pass: flatten remaining building footprints and leave building heights alone."""
import math, struct, sys
from pathlib import Path
import json
import numpy as np
from PIL import Image
sys.path.insert(0, r"C:\Users\harri\AppData\Local\Temp\merkgod-boots")
from odol56_fixed import parse_model_info

MAP = Path(r"P:\maps\aotearoa")
WRP = MAP / "world" / "aotearoa.wrp"
PNG = MAP / "source" / "heightmap_4096.png"
META = MAP / "source" / "heightmap.json"
CELL = 6.25
GRID = 4096
MARGIN = 1.2
PREFIX = ("house_","shed_","village_","city_","office","church","factory","workshop","rail_station","mil_guardhouse","mil_barracks","mil_firestation","airfield_","bunker","busstation","bach","woolshed","doc_hut","dairy","hobbit")
CUSTOM = {"bach": (5.0, 6.0), "woolshed": (8.0, 16.0), "doc_hut": (4.5, 4.5), "dairy": (6.5, 8.0), "hobbit_hole": (5.5, 5.5)}

raw = bytearray(WRP.read_bytes())
h = np.frombuffer(bytes(raw), dtype="<f4", count=GRID*GRID, offset=24).reshape(GRID, GRID).copy()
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
    path = bytes(raw[off+60:off+60+plen]).decode("ascii")
    objs.append({"mat": mat, "id": oid, "midx": midx, "path": path, "stem": Path(path.replace("\\","/")).stem.lower(), "x": mat[9], "y": mat[10], "z": mat[11]})
    off += 60 + plen
tail = bytes(raw[off:])
cache = {}

def half(obj):
    stem = obj["stem"]
    if stem in cache:
        return cache[stem]
    if stem in CUSTOM:
        cache[stem] = (CUSTOM[stem][0] + MARGIN, CUSTOM[stem][1] + MARGIN)
        return cache[stem]
    p = Path(r"P:\\") / obj["path"]
    mi = parse_model_info(p.read_bytes())
    mn, mx = mi["bbox_min"], mi["bbox_max"]
    cache[stem] = (max(abs(mn[0]), abs(mx[0])) + MARGIN, max(abs(mn[2]), abs(mx[2])) + MARGIN)
    return cache[stem]

def yaw_of(mat):
    return math.degrees(math.atan2(mat[6], mat[8])) % 360.0

def rect_max(x, z, yaw, hx, hz):
    rad = math.hypot(hx, hz)
    r0 = int(np.clip((z-rad)/CELL, 0, GRID-1)); r1 = int(np.clip((z+rad)/CELL, 0, GRID-1))
    c0 = int(np.clip((x-rad)/CELL, 0, GRID-1)); c1 = int(np.clip((x+rad)/CELL, 0, GRID-1))
    zz = (np.arange(r0, r1+1)+0.5)*CELL; xx = (np.arange(c0, c1+1)+0.5)*CELL
    dx = xx[None,:]-x; dz = zz[:,None]-z
    a = math.radians(yaw); c, s = math.cos(a), math.sin(a)
    lx = dx*c + dz*(-s); lz = dx*s + dz*c
    inside = (np.abs(lx) <= hx) & (np.abs(lz) <= hz)
    patch = h[r0:r1+1, c0:c1+1]
    return float(patch[inside].max()) if inside.any() else float(h[int(np.clip(z/CELL,0,GRID-1)), int(np.clip(x/CELL,0,GRID-1))])

def patch_rect(x, z, yaw, hx, hz, target, blend=8.0):
    rad = math.hypot(hx, hz) + blend
    r0 = int(np.clip((z-rad)/CELL, 0, GRID-1)); r1 = int(np.clip((z+rad)/CELL, 0, GRID-1))
    c0 = int(np.clip((x-rad)/CELL, 0, GRID-1)); c1 = int(np.clip((x+rad)/CELL, 0, GRID-1))
    zz = (np.arange(r0, r1+1)+0.5)*CELL; xx = (np.arange(c0, c1+1)+0.5)*CELL
    dx = xx[None,:]-x; dz = zz[:,None]-z
    a = math.radians(yaw); c, s = math.cos(a), math.sin(a)
    lx = dx*c + dz*(-s); lz = dx*s + dz*c
    dist = np.hypot(np.maximum(np.abs(lx)-hx, 0.0), np.maximum(np.abs(lz)-hz, 0.0))
    w = np.clip(1.0 - dist/max(blend, 0.1), 0.0, 1.0)
    w = w*w*(3.0-2.0*w)
    patch = h[r0:r1+1, c0:c1+1]
    h[r0:r1+1, c0:c1+1] = patch*(1.0-w) + target*w

def is_building(stem):
    return any(stem.startswith(p) or stem == p for p in PREFIX)

# Lift any building whose origin dropped below its own centre ground, then flatten.
lifted = 0
for obj in objs:
    if not is_building(obj["stem"]):
        continue
    r = int(np.clip(obj["z"]/CELL, 0, GRID-1)); c = int(np.clip(obj["x"]/CELL, 0, GRID-1))
    ground = float(h[r, c])
    if ground > obj["y"] + 0.05:
        obj["y"] = ground
        mat = list(obj["mat"]); mat[10] = obj["y"]; obj["mat"] = tuple(mat)
        lifted += 1
print("buildings lifted to centre ground", lifted)

pads = 0
for _pass in range(3):
    n = 0
    for obj in objs:
        if not is_building(obj["stem"]):
            continue
        hx, hz = half(obj)
        high = rect_max(obj["x"], obj["z"], yaw_of(obj["mat"]), hx, hz)
        if high <= obj["y"] + 0.12:
            continue
        patch_rect(obj["x"], obj["z"], yaw_of(obj["mat"]), hx, hz, obj["y"])
        n += 1
        print(f"  pass {_pass+1} {obj['stem']} {obj['x']:.1f},{obj['z']:.1f} high {high:.2f} -> {obj['y']:.2f}")
    pads += n
    print("pass", _pass+1, "pads", n)
    if n == 0:
        break

# Reseat only non-building props that were sitting on the old ground.
reseated = 0
for obj in objs:
    if is_building(obj["stem"]) or any(k in obj["stem"] for k in ("bridge", "water", "ferry", "ship_")):
        continue
    r = int(np.clip(obj["z"]/CELL, 0, GRID-1)); c = int(np.clip(obj["x"]/CELL, 0, GRID-1))
    old = float(before[r, c]); new = float(h[r, c])
    if abs(new-old) < 0.05 or abs(obj["y"]-old) > 1.2:
        continue
    obj["y"] += new-old
    mat = list(obj["mat"]); mat[10] = obj["y"]; obj["mat"] = tuple(mat)
    reseated += 1
print("props reseated", reseated, "pads", pads)

still = 0
for obj in objs:
    if not is_building(obj["stem"]):
        continue
    hx, hz = half(obj)
    high = rect_max(obj["x"], obj["z"], yaw_of(obj["mat"]), hx, hz)
    if high > obj["y"] + 0.25:
        still += 1
        print(f"  still {obj['stem']} {obj['x']:.1f},{obj['z']:.1f} bury {high-obj['y']:.2f}")
print("still buried", still)

out = bytearray(prefix)
for obj in objs:
    path = obj["path"].encode("ascii")
    out += struct.pack("<12f", *obj["mat"])
    out += struct.pack("<III", obj["id"], len(path), obj["midx"])
    out += path
out += tail
out[24:24+GRID*GRID*4] = np.asarray(h, dtype="<f4").tobytes()
WRP.write_bytes(out)
meta = json.loads(META.read_text(encoding="utf-8"))
scaled = np.clip((h - float(meta["png_black_m"])) / (float(meta["png_white_m"]) - float(meta["png_black_m"])), 0.0, 1.0)
Image.fromarray(np.flipud(np.rint(scaled * 65535.0).astype(np.uint16))).save(PNG)
print("wrote", WRP)
