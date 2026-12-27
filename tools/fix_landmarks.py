"""Reseat landmarks onto the authored sites and open water."""
from pathlib import Path
import json, math, re, struct
import numpy as np

WRP = Path(r"P:\maps\aotearoa\world\aotearoa.wrp")
raw = bytearray(WRP.read_bytes())
hmap = np.frombuffer(bytes(raw), dtype="<f4", count=4096 * 4096, offset=24).reshape(4096, 4096)

def terr(x, z):
    r = int(np.clip(z / 6.25, 0, 4095))
    c = int(np.clip(x / 6.25, 0, 4095))
    return float(hmap[r, c])

start = bytes(raw).find(b"dz\\structures\\residential\\houses\\house_2w02.p3d") - 60
prefix = bytes(raw[:start])
objs = []
off = start
max_id = 0
max_midx = 0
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
    max_id = max(max_id, oid)
    max_midx = max(max_midx, midx)
    off += 60 + plen
tail = bytes(raw[off:])

def stem(path):
    return path.replace("/", "\\").split("\\")[-1][:-4].lower()

drop = {"tower_tc2_base", "tower_tc2_mid", "tower_tc2_top", "office_municipal2", "sky_tower", "beehive", "ferry"}
kept = []
removed = 0
for obj in objs:
    if stem(obj["path"]) in drop:
        removed += 1
        continue
    kept.append(obj)
objs = kept
print("removed", removed, "kept", len(objs))

PATHS = {
    "sky_tower": r"maps\aotearoa\structures\sky_tower\sky_tower.p3d",
    "beehive": r"maps\aotearoa\structures\beehive\beehive.p3d",
    "ferry": r"maps\aotearoa\structures\ferry\ferry.p3d",
}
midx_for = {}
for obj in objs:
    midx_for.setdefault(obj["path"], obj["midx"])
next_midx = max_midx + 1
for path in PATHS.values():
    if path not in midx_for:
        midx_for[path] = next_midx
        next_midx += 1

def yaw_matrix(x, y, z, yaw_deg):
    a = math.radians(yaw_deg)
    c, s = math.cos(a), math.sin(a)
    mat = bytearray(48)
    struct.pack_into("<12f", mat, 0, c, 0.0, -s, 0.0, 1.0, 0.0, s, 0.0, c, x, y, z)
    return bytes(mat)

next_id = max_id + 1
placed = []

def add(name, x, y, z, yaw, loot_y):
    global next_id
    objs.append({"mat": yaw_matrix(x, y, z, yaw), "id": next_id, "midx": midx_for[PATHS[name]],
                 "path": PATHS[name], "x": x, "y": y, "z": z})
    next_id += 1
    cls = {"sky_tower": "Land_sky_tower", "beehive": "Land_beehive",
           "ferry": "Land_ferry"}[name]
    placed.append((cls, x, y + loot_y, z))
    print(name, round(x, 2), round(y, 2), round(z, 2), "yaw", yaw, "terr", round(terr(x, z), 2))

sx, sz = 17225.28, 20206.48
add("sky_tower", sx, terr(sx, sz), sz, 0.0, 0.2)
bx, bz = 17288.40, 11921.92
add("beehive", bx, terr(bx, bz), bz, 345.0, 1.4)

def hull_worst(cx, cz, yaw):
    a = math.radians(yaw)
    fx, fz = math.sin(a), math.cos(a)
    rx, rz = math.cos(a), -math.sin(a)
    worst = -999.0
    for lz in range(-50, 51, 5):
        for lx in (-9, -4, 0, 4, 9):
            x = cx + lx * rx + lz * fx
            z = cz + lx * rz + lz * fz
            worst = max(worst, terr(x, z))
    return worst

def hull_hits(cx, cz, yaw):
    a = math.radians(yaw)
    fx, fz = math.sin(a), math.cos(a)
    rx, rz = math.cos(a), -math.sin(a)
    hits = 0
    for obj in objs:
        path = obj["path"]
        if "plants" in path or "tree" in path.lower() or "bush" in path.lower():
            continue
        lx = (obj["x"] - cx) * rx + (obj["z"] - cz) * rz
        lz = (obj["x"] - cx) * fx + (obj["z"] - cz) * fz
        if abs(lx) <= 14 and abs(lz) <= 56:
            hits += 1
    return hits

def find_ferry(tx, tz):
    best = None
    for yaw in (0, 45, 90, 135):
        for dist in range(48, 240, 4):
            for ang in range(0, 360, 5):
                a = math.radians(ang)
                x = tx + dist * math.sin(a)
                z = tz + dist * math.cos(a)
                if hull_worst(x, z, yaw) > 0.15:
                    continue
                if hull_hits(x, z, yaw):
                    continue
                # Prefer close to the terminal, then a heading that keeps the hull along the shore.
                score = dist
                if best is None or score < best[0]:
                    best = (score, x, z, yaw, hull_worst(x, z, yaw))
    return best

# Stern-to berths: Wellington ramp faces the terminal from the north, Picton from the south.
for label, tx, tz in (("wellington", 18116.9, 11998.1), ("picton", 15888.1, 11959.4)):
    spot = find_ferry(tx, tz)
    if not spot:
        raise SystemExit("no ferry water " + label)
    y = 0.6
    add("ferry", spot[1], y, spot[2], spot[3], 0.2)
    print(" ", label, "dist", spot[0], "worst terrain", round(spot[4], 2))

out = bytearray(prefix)
for obj in objs:
    path = obj["path"].encode("ascii")
    out += obj["mat"]
    out += struct.pack("<III", obj["id"], len(path), obj["midx"])
    out += path
out += tail
WRP.write_bytes(out)
print("wrote", len(objs), "objects")

# Keep hobbit and chateau loot already written; replace sky, beehive and ferry groups.
loot_paths = [
    Path(r"P:\maps\aotearoa\mission\dayzOffline.aotearoa\mapgrouppos.xml"),
    Path(r"P:\maps\aotearoa\dist\server\mpmissions\dayzOffline.aotearoa\mapgrouppos.xml"),
    Path(r"P:\maps\aotearoa\dist\workshop\@AotearoaFix\mpmissions\dayzOffline.aotearoa\mapgrouppos.xml"),
    Path(r"E:\aotearoa_workshop_stage\AotearoaFix\mpmissions\dayzOffline.aotearoa\mapgrouppos.xml"),
    Path(r"E:\aotearoa_seat_out\server\mpmissions\dayzOffline.aotearoa\mapgrouppos.xml"),
]
drop_names = {
    "Land_sky_tower", "Land_beehive", "Land_ferry",
    "Land_Tower_TC2_Base", "Land_Office_Municipal2",
}
pat = re.compile(r'\s*<group name="([^"]+)" pos="[^"]+"[^/]*/>')

def rewrite(text):
    def repl(m):
        return "" if m.group(1) in drop_names else m.group(0)
    text = pat.sub(repl, text)
    extra = []
    for name, x, y, z in placed:
        extra.append(f'    <group name="{name}" pos="{x:.6f} {y:.6f} {z:.6f}" rpy="-0.000000 0.000000 0.000000" a="-0.000003" />')
    if "</map>" not in text:
        raise SystemExit("mapgrouppos missing </map>")
    text = text.replace("</map>", "\n".join(extra) + "\n</map>")
    text = re.sub(r"\n\s*\n", "\n", text)
    return text

for path in loot_paths:
    if path.exists():
        path.write_text(rewrite(path.read_text(encoding="utf-8")), encoding="utf-8")
        print("loot", path)

# Drop the vanilla Sky Tower and Beehive stand-ins from the set-piece spawner.
spawn_paths = [
    Path(r"P:\maps\aotearoa\source\objects\setpieces_spawner.json"),
    Path(r"P:\maps\aotearoa\dist\server\mpmissions\dayzOffline.aotearoa\aotearoa\setpieces_spawner.json"),
    Path(r"P:\maps\aotearoa\dist\workshop\@AotearoaFix\mpmissions\dayzOffline.aotearoa\aotearoa\setpieces_spawner.json"),
    Path(r"E:\aotearoa_workshop_stage\AotearoaFix\mpmissions\dayzOffline.aotearoa\aotearoa\setpieces_spawner.json"),
    Path(r"E:\aotearoa_seat_out\server\mpmissions\dayzOffline.aotearoa\aotearoa\setpieces_spawner.json"),
]
standins = {"Land_Tower_TC2_Base", "Land_Tower_TC2_Mid", "Land_Tower_TC2_Top", "Land_Office_Municipal2"}
for path in spawn_paths:
    if not path.exists():
        continue
    data = json.loads(path.read_text(encoding="utf-8"))
    before = len(data["Objects"])
    data["Objects"] = [o for o in data["Objects"] if o["name"] not in standins]
    path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    print("spawner", path, before, "->", len(data["Objects"]))
print("placed", len(placed))
