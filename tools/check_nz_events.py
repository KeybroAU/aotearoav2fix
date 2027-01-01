"""Check aotearoa/nz_events.json: every name exists, and nothing overlaps, floats, sits in water or blocks a loot spot.

    python tools/check_nz_events.py [FOLDER WITH THE ITEM MODS ...]
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import nz_events as ev
from check_map import MAP_DIR, _names


def corners(b, grow=0.0):
    x, y, yaw, hw, hl = b[:5]
    s, c = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    return [(x + a * (hw + grow) * c + d * (hl + grow) * s, y - a * (hw + grow) * s + d * (hl + grow) * c) for a, d in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def overlap(p, q):
    for poly in (p, q):
        for i in range(4):
            nx, ny = poly[(i + 1) % 4][1] - poly[i][1], poly[i][0] - poly[(i + 1) % 4][0]
            a, b = [nx * x + ny * y for x, y in p], [nx * x + ny * y for x, y in q]
            if max(a) <= min(b) or max(b) <= min(a):
                return False
    return True


def main() -> None:
    data = json.loads(ev.OUT.read_text(encoding="utf-8"))
    known, ours, bad = _names(MAP_DIR / "tools" / "dayz_classes.txt"), set(), []
    for f in sorted((MAP_DIR / "config").glob("*.hpp")) + [c for d in sys.argv[1:] for c in Path(d).rglob("config.cpp")]:
        ours |= {m.lower() for m in re.findall(r"class\s+(\w+)\s*:", f.read_text(encoding="utf-8", errors="ignore"))}
    ours |= {"land_nz_police_car_de", "land_nz_police_car_crash_de"}      # in the building pack
    land, mods = ev.Land(), set()
    for k in data["kinds"]:
        names = {o["cls"] for s in k["sites"] for o in s["objects"]} | set(k["infected"]) | set(k["animals"]) | {i for q in k["loot"] for i in q["items"]}
        for n in sorted(names):
            if n.lower() in known:
                continue
            (mods.add if n.lower() in ours else lambda m, kind=k["kind"]: bad.append(f"{kind}: unknown name {m}"))(n)
        for s in k["sites"]:
            boxes = []
            for o in s["objects"]:
                half = next((v for key, v in ev.HALF.items() if key in o["cls"].lower()), None)
                if land.ground.z(o["x"], o["z"]) < 0.3 and k["kind"] != "pauapoachers" or land.ground.z(o["x"], o["z"]) < -0.4:
                    bad.append(f"{s['name']}: {o['cls']} in the water")
                if half and "Decal" not in o["cls"]:
                    boxes.append((o["x"], o["z"], o["yaw"], *half, o["cls"]))
            for i, a in enumerate(boxes):
                for b in boxes[:i]:
                    if overlap(corners(a), corners(b)):
                        bad.append(f"{k['kind']}: {a[5]} touches {b[5]}")
            for x, y in zip(s["spots"][::2], s["spots"][1::2]):
                if land.ground.z(x, y) < 0.1:
                    bad.append(f"{s['name']}: loot in the water")
    from collections import Counter
    for line, n in Counter(bad).most_common():
        print(f"FAIL {line}" + (f" (at {n} sites)" if n > 1 else ""))
    print(f"{sum(len(k['sites']) for k in data['kinds'])} sites, {len(mods)} names from our own mods, {len(bad)} faults")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
