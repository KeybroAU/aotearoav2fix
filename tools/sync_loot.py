"""Sync loot positions to the seated world and fix crash-site and ship heights."""
import json, re, struct
from pathlib import Path
import numpy as np

WRP = Path(r"P:\maps\aotearoa\world\aotearoa.wrp")
SPAWN = Path(r"P:\maps\aotearoa\source\objects\setpieces_spawner.json")
raw = WRP.read_bytes()
h = np.frombuffer(raw, dtype="<f4", count=4096*4096, offset=24).reshape(4096, 4096)

def terr(x, z):
    r = int(np.clip(z/6.25, 0, 4095)); c = int(np.clip(x/6.25, 0, 4095))
    return float(h[r, c])

objs = {}
start = 0
while True:
    i = raw.find(b".p3d", start)
    if i < 0:
        break
    s = i
    while s > 0 and 32 <= raw[s-1] < 127:
        s -= 1
    if s >= 24:
        x, y, z = struct.unpack_from("<fff", raw, s-24)
        if 0 <= x <= 25600 and 0 <= z <= 25600 and -120 <= y <= 900:
            stem = Path(raw[s:i+4].decode("ascii", "replace").replace("\\", "/")).stem.lower()
            objs.setdefault(stem, []).append((x, y, z))
    start = i + 4

ships = {}
if SPAWN.exists():
    for o in json.loads(SPAWN.read_text(encoding="utf-8"))["Objects"]:
        if o["name"].startswith("Land_Ship_Big_"):
            ships.setdefault(o["name"], []).append(tuple(o["pos"]))

C130_LIFT = 5.19

def snap(name, x, y, z):
    stem = name[5:].lower() if name.lower().startswith("land_") else name.lower()
    cands = objs.get(stem, [])
    if cands:
        best = min(cands, key=lambda o: (o[0]-x)**2 + (o[2]-z)**2)
        if (best[0]-x)**2 + (best[2]-z)**2 <= 4.0:
            return best[0], best[1], best[2], "wrp"
    if name in ships:
        best = min(ships[name], key=lambda o: (o[0]-x)**2 + (o[2]-z)**2)
        if (best[0]-x)**2 + (best[2]-z)**2 <= 4.0:
            return best[0], best[1], best[2], "ship"
    if name == "Land_Wreck_C130J_Cargo":
        return x, terr(x, z) + C130_LIFT, z, "c130"
    if name.startswith("Land_Ship_Big_"):
        return None
    return x, y, z, "keep"

paths = [
    Path(r"P:\maps\aotearoa\mission\dayzOffline.aotearoa\mapgrouppos.xml"),
    Path(r"P:\maps\aotearoa\dist\server\mpmissions\dayzOffline.aotearoa\mapgrouppos.xml"),
    Path(r"P:\maps\aotearoa\dist\workshop\@AotearoaFix\mpmissions\dayzOffline.aotearoa\mapgrouppos.xml"),
    Path(r"E:\aotearoa_workshop_stage\AotearoaFix\mpmissions\dayzOffline.aotearoa\mapgrouppos.xml"),
]
pat = re.compile(r'(<group name="([^"]+)" pos=")([0-9.\-]+) ([0-9.\-]+) ([0-9.\-]+)(")')

for path in paths:
    if not path.exists():
        print("missing", path)
        continue
    text = path.read_text(encoding="utf-8")
    stats = {"wrp": 0, "ship": 0, "c130": 0, "keep": 0, "drop": 0, "moved": 0}
    def repl(m):
        name = m.group(2)
        x, y, z = float(m.group(3)), float(m.group(4)), float(m.group(5))
        got = snap(name, x, y, z)
        if got is None:
            stats["drop"] += 1
            return ""
        nx, ny, nz, kind = got
        stats[kind] += 1
        if abs(ny - y) > 0.01 or abs(nx - x) > 0.01 or abs(nz - z) > 0.01:
            stats["moved"] += 1
        return f'{m.group(1)}{nx:.6f} {ny:.6f} {nz:.6f}{m.group(6)}'
    new = pat.sub(repl, text)
    new = re.sub(r"\n\s*\n", "\n", new)
    path.write_text(new, encoding="utf-8")
    print(path, stats)

# Raise dynamic event C130 origins so the wreck and its loot sit on the ground.
event_paths = [
    Path(r"P:\maps\aotearoa\mission\dayzOffline.aotearoa\aotearoa\dynamic_events.json"),
    Path(r"P:\maps\aotearoa\dist\server\mpmissions\dayzOffline.aotearoa\aotearoa\dynamic_events.json"),
    Path(r"P:\maps\aotearoa\dist\workshop\@AotearoaFix\mpmissions\dayzOffline.aotearoa\aotearoa\dynamic_events.json"),
    Path(r"E:\aotearoa_workshop_stage\AotearoaFix\mpmissions\dayzOffline.aotearoa\aotearoa\dynamic_events.json"),
    Path(r"P:\maps\aotearoa\source\objects\dynamic_events.json"),
]
for path in event_paths:
    if not path.exists():
        continue
    data = json.loads(path.read_text(encoding="utf-8"))
    changed = [0]
    def walk(node):
        if isinstance(node, dict):
            if node.get("cls") == "Land_Wreck_C130J_Cargo" and "y" in node and "x" in node and "z" in node:
                want = terr(float(node["x"]), float(node["z"])) + C130_LIFT
                if abs(float(node["y"]) - want) > 0.05:
                    node["y"] = round(want, 2)
                    changed[0] += 1
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(data)
    path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    print("events", path, "raised", changed[0])

# Keep the spawned C130 at the same height as the world object.
for path in [
    SPAWN,
    Path(r"P:\maps\aotearoa\mission\dayzOffline.aotearoa\aotearoa\setpieces_spawner.json"),
    Path(r"E:\aotearoa_workshop_stage\AotearoaFix\mpmissions\dayzOffline.aotearoa\aotearoa\setpieces_spawner.json"),
]:
    if not path.exists():
        continue
    data = json.loads(path.read_text(encoding="utf-8"))
    n = 0
    for o in data.get("Objects", []):
        if o.get("name") == "Land_Wreck_C130J_Cargo":
            o["pos"][1] = round(terr(o["pos"][0], o["pos"][2]) + C130_LIFT, 3)
            n += 1
    path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    print("setpieces", path, n)
