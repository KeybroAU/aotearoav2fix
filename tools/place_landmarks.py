"""Place landmark models on the seated Aotearoa world."""
from pathlib import Path
import math, re, struct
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

PATHS = {
    "hobbit_hole": r"maps\aotearoa\structures\hobbit_hole\hobbit_hole.p3d",
    "ferry": r"maps\aotearoa\structures\ferry\ferry.p3d",
    "sky_tower": r"maps\aotearoa\structures\sky_tower\sky_tower.p3d",
    "beehive": r"maps\aotearoa\structures\beehive\beehive.p3d",
    "chateau": r"maps\aotearoa\structures\chateau\chateau.p3d",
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
    # DayZ/Arma yaw: rotate around Y. aside=(c,0,-s)? Use the same convention as existing objects:
    # identity when yaw 0: aside 1,0,0; up 0,1,0; dir 0,0,1.
    mat = bytearray(48)
    struct.pack_into("<12f", mat, 0, c, 0.0, -s, 0.0, 1.0, 0.0, s, 0.0, c, x, y, z)
    return bytes(mat)

placed = []

# Hobbiton ring houses around the pub.
HX, HZ = 19067.4, 18100.8
hobbits = 0
for obj in objs:
    stem = obj["path"].replace("/", "\\").split("\\")[-1][:-4].lower()
    if stem.startswith("house_1w0") and math.hypot(obj["x"] - HX, obj["z"] - HZ) < 70:
        obj["path"] = PATHS["hobbit_hole"]
        obj["midx"] = midx_for[PATHS["hobbit_hole"]]
        ground = terr(obj["x"], obj["z"])
        mat = bytearray(obj["mat"])
        struct.pack_into("<f", mat, 40, ground)
        obj["mat"] = bytes(mat)
        obj["y"] = ground
        hobbits += 1
        placed.append(("Land_Aotearoa_HobbitHole", obj["x"], ground + 0.15, obj["z"]))
print("hobbit holes", hobbits)

# Chateau replaces the hotel stand-in.
chateau = 0
for obj in objs:
    stem = obj["path"].replace("/", "\\").split("\\")[-1][:-4].lower()
    if stem == "hotel" and math.hypot(obj["x"] - 18808.34, obj["z"] - 16604.21) < 5:
        obj["path"] = PATHS["chateau"]
        obj["midx"] = midx_for[PATHS["chateau"]]
        ground = terr(obj["x"], obj["z"])
        mat = bytearray(obj["mat"])
        struct.pack_into("<f", mat, 40, ground)
        obj["mat"] = bytes(mat)
        obj["y"] = ground
        chateau += 1
        placed.append(("Land_Aotearoa_Chateau", obj["x"], ground + 0.25, obj["z"]))
print("chateau", chateau)

def clear_spot(cx, cz, radius, need=18.0):
    best = None
    for dx in range(-int(radius), int(radius) + 1, 8):
        for dz in range(-int(radius), int(radius) + 1, 8):
            x, z = cx + dx, cz + dz
            if not (0 <= x <= 25600 and 0 <= z <= 25600):
                continue
            if terr(x, z) < 2.0:
                continue
            nearest = min((math.hypot(o["x"] - x, o["z"] - z) for o in objs
                           if o["path"].endswith(".p3d") and "plants" not in o["path"]), default=999)
            if nearest < need:
                continue
            score = math.hypot(dx, dz)
            if best is None or score < best[0]:
                best = (score, x, z, terr(x, z))
    return best

next_id = max_id + 1

def add(name, x, y, z, yaw, loot_y):
    global next_id
    objs.append({"mat": yaw_matrix(x, y, z, yaw), "id": next_id, "midx": midx_for[PATHS[name]],
                 "path": PATHS[name], "x": x, "y": y, "z": z})
    next_id += 1
    cls = {"sky_tower": "Land_Aotearoa_SkyTower", "beehive": "Land_Aotearoa_Beehive",
           "ferry": "Land_Aotearoa_Ferry"}[name]
    placed.append((cls, x, y + loot_y, z))
    print(name, round(x, 1), round(y, 2), round(z, 1), "yaw", yaw)

spot = clear_spot(17178.1, 20146.9, 180, need=22)
if spot:
    add("sky_tower", spot[1], spot[3], spot[2], 0.0, 0.2)
else:
    print("no sky tower spot")

spot = clear_spot(17246.9, 12028.1, 160, need=20)
if spot:
    add("beehive", spot[1], spot[3], spot[2], 0.0, 1.4)
else:
    print("no beehive spot")

def ferry_spot(cx, cz, heading):
    # Step away from the pad until the ground drops toward the sea, then sit the car deck near sea level.
    best = None
    for dist in range(40, 140, 8):
        for ang in range(0, 360, 15):
            a = math.radians(ang)
            x = cx + dist * math.sin(a)
            z = cz + dist * math.cos(a)
            h = terr(x, z)
            if h > 1.5:
                continue
            # Prefer water beside the terminal, not far offshore.
            score = dist + abs(h)
            if best is None or score < best[0]:
                best = (score, x, z, h, ang)
    return best

for label, cx, cz, heading in (
    ("wellington", 18116.9, 11998.1, 90.0),
    ("picton", 15888.1, 11959.4, 45.0),
):
    spot = ferry_spot(cx, cz, heading)
    if not spot:
        print("no ferry spot", label)
        continue
    # Car deck is the model origin, so lift it just above the water.
    y = max(spot[3], 0.2) + 0.4
    add("ferry", spot[1], y, spot[2], heading, 0.2)
    print(" ", label, "terrain", round(spot[3], 2))

out = bytearray(prefix)
for obj in objs:
    path = obj["path"].encode("ascii")
    out += obj["mat"]
    out += struct.pack("<III", obj["id"], len(path), obj["midx"])
    out += path
out += tail
WRP.write_bytes(out)
print("wrote", len(objs), "objects")

# Loot groups for the new landmarks.
loot_paths = [
    Path(r"P:\maps\aotearoa\mission\dayzOffline.aotearoa\mapgrouppos.xml"),
    Path(r"P:\maps\aotearoa\dist\server\mpmissions\dayzOffline.aotearoa\mapgrouppos.xml"),
    Path(r"P:\maps\aotearoa\dist\workshop\@AotearoaFix\mpmissions\dayzOffline.aotearoa\mapgrouppos.xml"),
    Path(r"E:\aotearoa_workshop_stage\AotearoaFix\mpmissions\dayzOffline.aotearoa\mapgrouppos.xml"),
    Path(r"E:\aotearoa_seat_out\server\mpmissions\dayzOffline.aotearoa\mapgrouppos.xml"),
]
# Drop old Hobbiton house groups and the Chateau hotel group, then append the new ones.
drop_centres = [(HX, HZ, 70.0, re.compile(r"Land_House_1W0[1-6]")),
                (18808.34, 16604.21, 8.0, re.compile(r"Land_Hotel"))]
pat = re.compile(r'\s*<group name="([^"]+)" pos="([0-9.\-]+) ([0-9.\-]+) ([0-9.\-]+)"[^/]*/>')

def rewrite(text):
    def repl(m):
        name, x, z = m.group(1), float(m.group(2)), float(m.group(4))
        for cx, cz, rad, rx in drop_centres:
            if rx.fullmatch(name) and math.hypot(x - cx, z - cz) <= rad:
                return ""
        return m.group(0)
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
print("placed", len(placed))
