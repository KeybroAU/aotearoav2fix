"""Move Port of Wellington onto the North Island, berth the ferries, and lift flooded roads."""
from __future__ import annotations

import json
import math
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
water = np.flipud(np.asarray(Image.open(MAP / "source" / "water_4096.png")))
lake = water[:, :, 0] > 40


def terr_at(grid, x, z):
    r = int(np.clip(z / CELL, 0, GRID - 1))
    c = int(np.clip(x / CELL, 0, GRID - 1))
    return float(grid[r, c])


def flatten_pad(cx, cz, heading, length, width, target, blend):
    a = math.radians(heading)
    fx, fz = math.sin(a), math.cos(a)
    rx, rz = math.cos(a), -math.sin(a)
    radius = math.hypot(length, width) / 2 + blend
    r0 = int(np.clip((cz - radius) / CELL, 0, GRID - 1))
    r1 = int(np.clip((cz + radius) / CELL, 0, GRID - 1))
    c0 = int(np.clip((cx - radius) / CELL, 0, GRID - 1))
    c1 = int(np.clip((cx + radius) / CELL, 0, GRID - 1))
    for r in range(r0, r1 + 1):
        z = (r + 0.5) * CELL
        for c in range(c0, c1 + 1):
            x = (c + 0.5) * CELL
            dx, dz = x - cx, z - cz
            along = dx * fx + dz * fz
            across = dx * rx + dz * rz
            ox = max(abs(along) - length / 2, 0.0)
            oz = max(abs(across) - width / 2, 0.0)
            dist = math.hypot(ox, oz)
            if dist > blend:
                continue
            w = 1.0 if dist <= 0 else (1.0 - dist / blend)
            w = w * w * (3 - 2 * w)
            h[r, c] = h[r, c] * (1 - w) + max(h[r, c], target) * w


def dredge(cx, cz, heading, length, width, depth):
    a = math.radians(heading)
    fx, fz = math.sin(a), math.cos(a)
    rx, rz = math.cos(a), -math.sin(a)
    radius = math.hypot(length, width) / 2 + 4
    r0 = int(np.clip((cz - radius) / CELL, 0, GRID - 1))
    r1 = int(np.clip((cz + radius) / CELL, 0, GRID - 1))
    c0 = int(np.clip((cx - radius) / CELL, 0, GRID - 1))
    c1 = int(np.clip((cx + radius) / CELL, 0, GRID - 1))
    cut = 0
    for r in range(r0, r1 + 1):
        z = (r + 0.5) * CELL
        for c in range(c0, c1 + 1):
            x = (c + 0.5) * CELL
            dx, dz = x - cx, z - cz
            along = dx * fx + dz * fz
            across = dx * rx + dz * rz
            if abs(along) <= length / 2 and abs(across) <= width / 2 and h[r, c] > depth:
                # Keep the quay dry. Only cut ground that is already low or wet.
                if h[r, c] < 1.4:
                    h[r, c] = depth
                    cut += 1
    return cut


def yaw_matrix(x, y, z, yaw_deg):
    a = math.radians(yaw_deg)
    c, s = math.cos(a), math.sin(a)
    mat = bytearray(48)
    struct.pack_into("<12f", mat, 0, c, 0.0, -s, 0.0, 1.0, 0.0, s, 0.0, c, x, y, z)
    return bytes(mat)


def read_yaw(mat):
    dirx = struct.unpack_from("<f", mat, 24)[0]
    dirz = struct.unpack_from("<f", mat, 32)[0]
    return math.degrees(math.atan2(dirx, dirz)) % 360.0


low_land = (~ocean) & (~lake) & (h < 1.0) & (h > -2.5)
h = np.where(low_land, np.maximum(h, 1.0), h)
print("dry land cells lifted to 1.0 m", int(low_land.sum()))

roads = json.loads((MAP / "source" / "roads.json").read_text(encoding="utf-8"))
road_lifts = 0
for road in roads["roads"]:
    for x, z in road["points"]:
        r = int(np.clip(z / CELL, 0, GRID - 1))
        c = int(np.clip(x / CELL, 0, GRID - 1))
        if lake[r, c] or before[r, c] >= 1.2:
            continue
        for dr in range(-2, 3):
            for dc in range(-2, 3):
                rr, cc = r + dr, c + dc
                if 0 <= rr < GRID and 0 <= cc < GRID and not lake[rr, cc] and h[rr, cc] < 1.2:
                    h[rr, cc] = 1.2
                    road_lifts += 1
print("road bed cells lifted", road_lifts)

OLD = (16406.9, 12238.1, 45.0)
NEW = (17466.9, 11768.1, 90.0)
flatten_pad(NEW[0], NEW[1], NEW[2], 130.0, 70.0, 2.4, 18.0)
print("new port centre", NEW, "terr", round(terr_at(h, NEW[0], NEW[1]), 2))

W_FERRY = (18116.9, 12098.0, 180.0)
P_FERRY = (15888.1, 11816.0, 0.0)
print("wellington dredge", dredge(W_FERRY[0], W_FERRY[1], W_FERRY[2], 110.0, 26.0, -3.2))
print("picton dredge", dredge(P_FERRY[0], P_FERRY[1], P_FERRY[2], 120.0, 26.0, -3.2))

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

delta = (NEW[2] - OLD[2]) % 360.0
ang = math.radians(delta)
ca, sa = math.cos(ang), math.sin(ang)
moved = []
for obj in objs:
    if (obj["x"] - OLD[0]) ** 2 + (obj["z"] - OLD[1]) ** 2 > 120 ** 2:
        continue
    stem = obj["path"].replace("/", "\\").split("\\")[-1].lower()
    if not any(k in stem for k in ("container_", "factory_small")):
        continue
    old_x, old_y, old_z = obj["x"], obj["y"], obj["z"]
    dx, dz = old_x - OLD[0], old_z - OLD[1]
    ndx = dx * ca + dz * sa
    ndz = -dx * sa + dz * ca
    obj["x"] = NEW[0] + ndx
    obj["z"] = NEW[1] + ndz
    yaw = (read_yaw(obj["mat"]) + delta) % 360.0
    ground = terr_at(h, obj["x"], obj["z"])
    lift = old_y - terr_at(before, old_x, old_z)
    obj["y"] = ground + max(0.05, lift)
    obj["mat"] = yaw_matrix(obj["x"], obj["y"], obj["z"], yaw)
    moved.append((stem, old_x, old_z, obj["x"], obj["z"], yaw))
print("port objects moved", len(moved))

for obj in objs:
    if not obj["path"].lower().endswith("ferry.p3d"):
        continue
    if obj["z"] > 11950:
        obj["x"], obj["z"], yaw = W_FERRY
    else:
        obj["x"], obj["z"], yaw = P_FERRY
    obj["y"] = 0.6
    obj["mat"] = yaw_matrix(obj["x"], obj["y"], obj["z"], yaw)
    print("ferry", round(obj["x"], 1), obj["y"], round(obj["z"], 1), "yaw", yaw,
          "terr", round(terr_at(h, obj["x"], obj["z"]), 2))

reseated = 0
moved_ids = set()
for obj in objs:
    path = obj["path"].lower()
    if any(k in path for k in ("ferry.p3d", "ship_", "water", "bridge")):
        continue
    if (obj["x"] - NEW[0]) ** 2 + (obj["z"] - NEW[1]) ** 2 <= 130 ** 2 and any(
        k in path for k in ("container_", "factory_small")
    ):
        continue
    old = terr_at(before, obj["x"], obj["z"])
    new = terr_at(h, obj["x"], obj["z"])
    lift = new - old
    if lift > 0.05:
        obj["y"] += lift
        mat = bytearray(obj["mat"])
        struct.pack_into("<f", mat, 40, obj["y"])
        obj["mat"] = bytes(mat)
        reseated += 1
print("objects reseated", reseated)

out = bytearray(prefix)
for obj in objs:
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

pois_path = MAP / "source" / "pois.json"
pois = json.loads(pois_path.read_text(encoding="utf-8"))
for poi in pois:
    if poi.get("class") == "PortofWellington":
        poi["x"], poi["y"] = NEW[0], NEW[1]
        poi["tb"] = [200000 + NEW[0], NEW[1]]
        poi["heading"] = NEW[2]
        a = math.radians(NEW[2])
        fx, fz = math.sin(a), math.cos(a)
        rx, rz = math.cos(a), -math.sin(a)
        corners = []
        for along, across in ((-65, -35), (65, -35), (65, 35), (-65, 35)):
            corners.append([
                round(NEW[0] + along * fx + across * rx, 1),
                round(NEW[1] + along * fz + across * rz, 1),
            ])
        poi["surfaces"] = [{"kind": "concrete", "points": corners}]
pois_path.write_text(json.dumps(pois, indent=1) + "\n", encoding="utf-8")
print("pois updated")

tb_path = MAP / "source" / "objects" / "pois_tb.txt"
tb_lines = tb_path.read_text(encoding="utf-8").splitlines()
tb_out = []
tb_moved = 0
for line in tb_lines:
    parts = line.split(";")
    if len(parts) < 4:
        tb_out.append(line)
        continue
    name = parts[0].strip('"')
    try:
        tb_x = float(parts[1])
        tb_z = float(parts[2])
        yaw = float(parts[3])
    except ValueError:
        tb_out.append(line)
        continue
    x, z = tb_x - 200000.0, tb_z
    if (x - OLD[0]) ** 2 + (z - OLD[1]) ** 2 <= 120 ** 2 and (
        name.startswith("container_") or name == "factory_small"
    ):
        dx, dz = x - OLD[0], z - OLD[1]
        ndx = dx * ca + dz * sa
        ndz = -dx * sa + dz * ca
        nx, nz = NEW[0] + ndx, NEW[1] + ndz
        nyaw = (yaw + delta) % 360.0
        parts[1] = f"{200000 + nx:.3f}"
        parts[2] = f"{nz:.3f}"
        parts[3] = f"{nyaw:.3f}"
        tb_moved += 1
        tb_out.append(";".join(parts))
    else:
        tb_out.append(line)
tb_path.write_text("\n".join(tb_out) + "\n", encoding="utf-8")
print("pois_tb moved", tb_moved)

event_path = MAP / "mission" / "dayzOffline.aotearoa" / "cfgeventspawns.xml"
text = event_path.read_text(encoding="utf-8")
event_path.write_text(text.replace('x="16406.9" z="12238.1"', f'x="{NEW[0]}" z="{NEW[1]}"'), encoding="utf-8")
print("events updated")

pat = re.compile(
    r'(<group name="([^"]+)" pos=")([0-9.\-]+) ([0-9.\-]+) ([0-9.\-]+)(" rpy="[^"]*" a=")([^"]+)(")'
)
loot_path = MAP / "mission" / "dayzOffline.aotearoa" / "mapgrouppos.xml"
text = loot_path.read_text(encoding="utf-8")
changed = 0
port_names = {
    "Land_Container_1Bo", "Land_Container_1Mo", "Land_Container_1Moh",
    "Land_Container_1Aoh", "Land_Factory_Small",
}


def repl(m):
    global changed
    name = m.group(2)
    x, y, z = float(m.group(3)), float(m.group(4)), float(m.group(5))
    a = float(m.group(7))
    if name == "Land_ferry":
        if z > 11950:
            x, z, y, a = W_FERRY[0], W_FERRY[1], 0.8, W_FERRY[2]
        else:
            x, z, y, a = P_FERRY[0], P_FERRY[1], 0.8, P_FERRY[2]
        changed += 1
    elif (x - OLD[0]) ** 2 + (z - OLD[1]) ** 2 <= 120 ** 2 and name in port_names:
        dx, dz = x - OLD[0], z - OLD[1]
        ndx = dx * ca + dz * sa
        ndz = -dx * sa + dz * ca
        old_ground = terr_at(before, x, z)
        x, z = NEW[0] + ndx, NEW[1] + ndz
        y = terr_at(h, x, z) + max(0.2, y - old_ground)
        a = (a + delta) % 360.0
        changed += 1
    else:
        old = terr_at(before, x, z)
        new = terr_at(h, x, z)
        if new - old > 0.05:
            y += new - old
            changed += 1
    return f'{m.group(1)}{x:.6f} {y:.6f} {z:.6f}{m.group(6)}{a:.6f}{m.group(8)}'


loot_path.write_text(pat.sub(repl, text), encoding="utf-8")
print("loot changed", changed)
