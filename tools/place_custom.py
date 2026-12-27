"""Place custom buildings and lake water into the seated WRP, then retarget loot groups."""
from pathlib import Path
import math, re, shutil, struct
from collections import defaultdict
import numpy as np

WRP = Path(r"P:\maps\aotearoa\world\aotearoa.wrp")
BACKUP = Path(r"E:\aotearoa_navgen\backup_pre_custom")
BACKUP.mkdir(parents=True, exist_ok=True)
if not (BACKUP / "aotearoa.wrp").exists():
    shutil.copy2(WRP, BACKUP / "aotearoa.wrp")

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
print("parsed", len(objs), "tail", len(tail))

def load_tb(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        m = re.match(r'"([^"]+)";([0-9.\-]+);([0-9.\-]+);([0-9.\-]+);', line)
        if m:
            rows.append([m.group(1).lower(), float(m.group(2)) - 200000.0, float(m.group(3)), float(m.group(4)), line])
    return rows

pois = load_tb(r"P:\maps\aotearoa\source\objects\pois_tb.txt")
towns = load_tb(r"P:\maps\aotearoa\source\objects\towns_tb.txt")
lakes = load_tb(r"P:\maps\aotearoa\source\objects\lakes_tb.txt")

houses = [(i, stem, x, z) for i, (stem, x, z, yaw, line) in enumerate(pois) if stem.startswith("house_1w0")]
used = set()
clusters = []
for i, stem, x, z in houses:
    if i in used:
        continue
    group = [(i, stem, x, z)]
    used.add(i)
    changed = True
    while changed:
        changed = False
        for j, st, xx, zz in houses:
            if j in used:
                continue
            if any(math.hypot(xx - gx, zz - gz) < 25 for _, _, gx, gz in group):
                group.append((j, st, xx, zz))
                used.add(j)
                changed = True
    clusters.append(group)

bach_pts = {(round(x, 2), round(z, 2)) for g in clusters if len(g) == 4 for _, _, x, z in g}
sheds = [(x, z) for stem, x, z, yaw, line in pois if stem == "shed_w4"]
hut_pts = set()
for g in clusters:
    if len(g) == 1 and g[0][1] == "house_1w01":
        x, z = g[0][2], g[0][3]
        near = min(math.hypot(x - sx, z - sz) for sx, sz in sheds)
        if terr(x, z) > 200 and near < 20:
            hut_pts.add((round(x, 2), round(z, 2)))
farm_pts = {(round(x, 2), round(z, 2), stem) for stem, x, z, yaw, line in pois if stem in ("barn_metal_big", "farm_cowsheda")}
store_pts = {(round(x, 2), round(z, 2)) for stem, x, z, yaw, line in towns if stem == "city_store"}
print("targets bach", len(bach_pts), "huts", len(hut_pts), "farms", len(farm_pts), "stores", len(store_pts), "lakes", len(lakes))

NEW = {
    "bach": r"maps\aotearoa\structures\bach\bach.p3d",
    "doc_hut": r"maps\aotearoa\structures\doc_hut\doc_hut.p3d",
    "woolshed": r"maps\aotearoa\structures\woolshed\woolshed.p3d",
    "dairy": r"maps\aotearoa\structures\dairy\dairy.p3d",
    "water": r"maps\aotearoa\structures\aotearoa_water_50\aotearoa_water_50.p3d",
}
midx_for = {}
for obj in objs:
    midx_for.setdefault(obj["path"], obj["midx"])
next_midx = max_midx + 1
for path in NEW.values():
    if path not in midx_for:
        midx_for[path] = next_midx
        next_midx += 1

def near_set(pts, x, z, tol=1.2):
    for px, pz in pts:
        if math.hypot(px - x, pz - z) <= tol:
            return True
    return False

swapped = []
counts = defaultdict(int)
for obj in objs:
    stem = obj["path"].replace("/", "\\").split("\\")[-1][:-4].lower()
    key = None
    if stem.startswith("house_1w0") and near_set(bach_pts, obj["x"], obj["z"]):
        key = "bach"
    elif stem == "house_1w01" and near_set(hut_pts, obj["x"], obj["z"]):
        key = "doc_hut"
    elif stem in ("barn_metal_big", "farm_cowsheda") and any(math.hypot(px - obj["x"], pz - obj["z"]) <= 1.2 and stem == st for px, pz, st in farm_pts):
        key = "woolshed"
    elif stem == "city_store" and near_set(store_pts, obj["x"], obj["z"]):
        key = "dairy"
    if key:
        swapped.append((key, obj["x"], obj["y"], obj["z"], stem))
        obj["path"] = NEW[key]
        obj["midx"] = midx_for[NEW[key]]
        counts[key] += 1
print("swapped", dict(counts))

# Seat swapped buildings: origin on the local terrain if the old object floated or sank.
for obj in objs:
    stem = obj["path"].replace("/", "\\").split("\\")[-1][:-4].lower()
    if stem not in ("bach", "doc_hut", "woolshed", "dairy"):
        continue
    ground = terr(obj["x"], obj["z"])
    if abs(obj["y"] - ground) > 0.35:
        # keep a small embed so the floor meets the pad
        new_y = ground
        mat = bytearray(obj["mat"])
        struct.pack_into("<f", mat, 40, new_y)
        obj["mat"] = bytes(mat)
        obj["y"] = new_y
        counts["reseated"] += 1
print("reseated", counts["reseated"])

# Append lake planes at the absolute water level stored in lakes_tb.
next_id = max_id + 1
water_mat_base = None
for lx, lz, level, line in [(r[1], r[2], float(r[4].split(";")[7]), r[4]) for r in lakes]:
    mat = bytearray(48)
    # identity transform, position x,y,z at floats 9,10,11 -> bytes 36,40,44
    struct.pack_into("<12f", mat, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, lx, level, lz)
    objs.append({"mat": bytes(mat), "id": next_id, "midx": midx_for[NEW["water"]], "path": NEW["water"], "x": lx, "y": level, "z": lz})
    next_id += 1
print("water added", len(lakes))

out = bytearray(prefix)
for obj in objs:
    path = obj["path"].encode("ascii")
    out += obj["mat"]
    out += struct.pack("<III", obj["id"], len(path), obj["midx"])
    out += path
out += tail
WRP.write_bytes(out)
print("wrote wrp", WRP, "size", len(out), "objects", len(objs))

# Retarget loot groups for the swapped buildings.
FLOORS = {"bach": 0.450, "doc_hut": 0.300, "woolshed": 1.200, "dairy": 0.150}
CLASS = {"bach": "Land_Aotearoa_Bach", "doc_hut": "Land_Aotearoa_DocHut", "woolshed": "Land_Aotearoa_Woolshed", "dairy": "Land_Aotearoa_Dairy"}
OLD = {
    "bach": re.compile(r"Land_House_1W0[1-6]"),
    "doc_hut": re.compile(r"Land_House_1W01"),
    "woolshed": re.compile(r"Land_(Barn_Metal_Big|Farm_CowshedA)"),
    "dairy": re.compile(r"Land_City_Store"),
}
loot_paths = [
    Path(r"P:\maps\aotearoa\mission\dayzOffline.aotearoa\mapgrouppos.xml"),
    Path(r"P:\maps\aotearoa\dist\server\mpmissions\dayzOffline.aotearoa\mapgrouppos.xml"),
    Path(r"P:\maps\aotearoa\dist\workshop\@AotearoaFix\mpmissions\dayzOffline.aotearoa\mapgrouppos.xml"),
    Path(r"E:\aotearoa_workshop_stage\AotearoaFix\mpmissions\dayzOffline.aotearoa\mapgrouppos.xml"),
    Path(r"E:\aotearoa_seat_out\server\mpmissions\dayzOffline.aotearoa\mapgrouppos.xml"),
]
pat = re.compile(r'<group name="([^"]+)" pos="([0-9.\-]+) ([0-9.\-]+) ([0-9.\-]+)"')

def retarget(text):
    changed = 0
    def repl(m):
        nonlocal changed
        name, x, y, z = m.group(1), float(m.group(2)), float(m.group(3)), float(m.group(4))
        for key, ox, oy, oz, stem in swapped:
            if math.hypot(ox - x, oz - z) <= 2.0 and OLD[key].fullmatch(name):
                changed += 1
                ny = oy + FLOORS[key]
                return f'<group name="{CLASS[key]}" pos="{ox:.6f} {ny:.6f} {oz:.6f}"'
        return m.group(0)
    return pat.sub(repl, text), changed

for path in loot_paths:
    if not path.exists():
        print("missing loot", path)
        continue
    text = path.read_text(encoding="utf-8")
    new, changed = retarget(text)
    path.write_text(new, encoding="utf-8")
    print("loot", path, "changed", changed)

# Keep Terrain Builder sources aligned with the placed models.
def rewrite_tb(path, mapping):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    out_lines = []
    n = 0
    for line, row in zip(lines, load_tb(path)):
        stem, x, z, yaw, raw_line = row
        repl = mapping(stem, x, z)
        if repl:
            line = raw_line.replace(f'"{stem}"', f'"{repl}"', 1)
            # original file may use original casing
            line = re.sub(r'^"[^"]+"', f'"{repl}"', raw_line)
            n += 1
        else:
            line = raw_line
        out_lines.append(line)
    Path(path).write_text("\n".join(out_lines) + "\n", encoding="utf-8", newline="\r\n")
    return n

def pois_map(stem, x, z):
    if stem.startswith("house_1w0") and near_set(bach_pts, x, z):
        return "bach"
    if stem == "house_1w01" and near_set(hut_pts, x, z):
        return "doc_hut"
    if stem in ("barn_metal_big", "farm_cowsheda") and any(math.hypot(px - x, pz - z) <= 1.2 and stem == st for px, pz, st in farm_pts):
        return "woolshed"
    return None

def town_map(stem, x, z):
    if stem == "city_store" and near_set(store_pts, x, z):
        return "dairy"
    return None

print("tb pois", rewrite_tb(r"P:\maps\aotearoa\source\objects\pois_tb.txt", pois_map))
print("tb towns", rewrite_tb(r"P:\maps\aotearoa\source\objects\towns_tb.txt", town_map))
