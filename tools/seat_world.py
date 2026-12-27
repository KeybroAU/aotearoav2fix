"""Seat Aotearoa buildings, rails, and bridges, and correct loot heights."""
from __future__ import annotations

import json
import math
import re
import shutil
import struct
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

MAP = Path(r"P:\maps\aotearoa")
WRP = MAP / "world" / "aotearoa.wrp"
PNG = MAP / "source" / "heightmap_4096.png"
META = MAP / "source" / "heightmap.json"
PROTO = MAP / "mission" / "dayzOffline.aotearoa" / "mapgroupproto.xml"
if not PROTO.exists():
    PROTO = Path(r"E:\aotearoa_workshop_stage\AotearoaFix\mpmissions\dayzOffline.aotearoa\mapgroupproto.xml")

CELL = 6.25
GRID = 4096
SIZE = 25600.0
FLOOR_CLEARANCE = 0.06

SKIP_SHIFT = (
    "tower", "lighthouse", "ship_", "bridge", "rail_bridge", "guardtower",
    "smokestack", "airfield", "wreck_c130", "container_",
)

FOOT = {
    "house_1": 8.0,
    "house_2": 9.0,
    "farm_": 14.0,
    "barn_": 14.0,
    "shed_": 8.0,
    "village_": 11.0,
    "city_": 18.0,
    "tenement_": 16.0,
    "office": 16.0,
    "church": 14.0,
    "mil_barracks": 16.0,
    "mil_guardhouse": 8.0,
    "mil_firestation": 12.0,
    "mil_tent": 12.0,
    "rail_station": 16.0,
    "workshop": 10.0,
    "factory": 14.0,
}


def class_name(stem: str) -> str:
    return "Land_" + stem


def foot_radius(stem: str) -> float | None:
    for prefix, rad in FOOT.items():
        if stem.startswith(prefix):
            return rad
    return None


def load_floor_offsets(path: Path) -> dict[str, float]:
    proto = path.read_text(encoding="utf-8", errors="replace")
    out = {}
    for gm in re.finditer(r'<group name="([^"]+)"[^>]*>(.*?)</group>', proto, re.S):
        name, body = gm.group(1), gm.group(2)
        ys = []
        for cm in re.finditer(r'<container name="([^"]+)"[^>]*>(.*?)</container>', body, re.S):
            cname, cbody = cm.group(1), cm.group(2)
            if "lootfloor" in cname.lower() or 'tag name="floor"' in cbody:
                ys += [float(p) for p in re.findall(r'<point pos="[^"]*? ([0-9.\-]+) [^"]*"', cbody)]
        if ys:
            ys.sort()
            out[name] = ys[len(ys) // 2]
    return out


def parse_objects(raw: bytes):
    objs = []
    start = 0
    while True:
        i = raw.find(b".p3d", start)
        if i < 0:
            break
        s = i
        while s > 0 and 32 <= raw[s - 1] < 127:
            s -= 1
        if s >= 24:
            x, y, z = struct.unpack_from("<fff", raw, s - 24)
            if 0 <= x <= SIZE and 0 <= z <= SIZE and -120 <= y <= 900:
                path = raw[s:i + 4].decode("ascii", "replace")
                stem = Path(path.replace("\\", "/")).stem.lower()
                objs.append({"stem": stem, "x": x, "y": y, "z": z, "y_off": s - 20})
        start = i + 4
    return objs


def height_at(h, x, z):
    r = int(np.clip(z / CELL, 0, GRID - 1))
    c = int(np.clip(x / CELL, 0, GRID - 1))
    return float(h[r, c])


def patch_box(h, x, z, radius, target, blend):
    r0 = int(np.clip((z - radius - blend) / CELL, 0, GRID - 1))
    r1 = int(np.clip((z + radius + blend) / CELL, 0, GRID - 1))
    c0 = int(np.clip((x - radius - blend) / CELL, 0, GRID - 1))
    c1 = int(np.clip((x + radius + blend) / CELL, 0, GRID - 1))
    zz = (np.arange(r0, r1 + 1) + 0.5) * CELL
    xx = (np.arange(c0, c1 + 1) + 0.5) * CELL
    dx = xx[None, :] - x
    dz = zz[:, None] - z
    d = np.hypot(dx, dz)
    w = np.clip((radius + blend - d) / max(blend, 0.1), 0.0, 1.0)
    w = w * w * (3 - 2 * w)
    w[d <= radius] = 1.0
    patch = h[r0:r1 + 1, c0:c1 + 1]
    h[r0:r1 + 1, c0:c1 + 1] = patch * (1 - w) + target * w


def main():
    raw = bytearray(WRP.read_bytes())
    h = np.frombuffer(bytes(raw), dtype="<f4", count=GRID * GRID, offset=24).reshape(GRID, GRID).copy()
    floors = load_floor_offsets(PROTO)
    objs = parse_objects(raw)
    print("objects", len(objs), "floor classes", len(floors))

    shifts = []
    for o in objs:
        stem = o["stem"]
        if any(k in stem for k in SKIP_SHIFT):
            continue
        if foot_radius(stem) is None:
            continue
        cname = None
        for key in floors:
            if key.lower().replace("land_", "") == stem:
                cname = key
                break
        if not cname:
            continue
        terr = height_at(h, o["x"], o["z"])
        floor = o["y"] + floors[cname]
        delta = (terr + FLOOR_CLEARANCE) - floor
        if abs(delta) < 0.35:
            continue
        # Keep the correction within a house-scale move.
        if abs(delta) > 8.0:
            continue
        o["y"] += delta
        struct.pack_into("<f", raw, o["y_off"], o["y"])
        shifts.append((stem, o["x"], o["z"], delta, floor, terr))

    print("shifted buildings", len(shifts))
    by = defaultdict(list)
    for stem, x, z, delta, floor, terr in shifts:
        by[stem].append(delta)
    for stem, vals in sorted(by.items(), key=lambda kv: -len(kv[1])):
        print(f"  {stem:24} n={len(vals):4} median_shift={float(np.median(vals)):+.2f}")

    # Flatten pads to the seated floor.
    pads = 0
    for o in objs:
        rad = foot_radius(o["stem"])
        if rad is None:
            continue
        cname = None
        for key in floors:
            if key.lower().replace("land_", "") == o["stem"]:
                cname = key
                break
        if cname:
            target = o["y"] + floors[cname] - FLOOR_CLEARANCE
        else:
            target = height_at(h, o["x"], o["z"])
        # Measure relief on the current grid.
        r0 = int(np.clip((o["z"] - rad) / CELL, 0, GRID - 1))
        r1 = int(np.clip((o["z"] + rad) / CELL, 0, GRID - 1))
        c0 = int(np.clip((o["x"] - rad) / CELL, 0, GRID - 1))
        c1 = int(np.clip((o["x"] + rad) / CELL, 0, GRID - 1))
        patch = h[r0:r1 + 1, c0:c1 + 1]
        relief = float(patch.max() - patch.min())
        bury = float(patch.max() - (target + FLOOR_CLEARANCE))
        if relief < 0.8 and bury < 0.25 and float(patch.min()) > target - 0.8:
            continue
        patch_box(h, o["x"], o["z"], rad, target, blend=10.0)
        pads += 1
    print("flattened pads", pads)

    # Rail beds follow the placed rail heights.
    rails = [o for o in objs if o["stem"] == "rail_track_25"]
    rail_fixes = 0
    for o in rails:
        terr = height_at(h, o["x"], o["z"])
        target = o["y"] + 0.48
        if abs(terr - target) < 0.6:
            # still check span ends
            pass
        patch_box(h, o["x"], o["z"], 8.0, target, blend=8.0)
        rail_fixes += 1
    print("graded rail pads", rail_fixes)

    # Buried bridges and rail bridges: drop the ground under the span.
    bridge_fixes = 0
    for o in objs:
        if not (o["stem"].startswith("bridge") or o["stem"] == "rail_bridge_40"):
            continue
        terr = height_at(h, o["x"], o["z"])
        if o["y"] >= terr - 0.8:
            continue
        target = o["y"] - 0.4
        patch_box(h, o["x"], o["z"], 12.0, target, blend=8.0)
        bridge_fixes += 1
        print(f"  cut bridge {o['stem']} xz={o['x']:.1f},{o['z']:.1f} terr {terr:.2f} -> {target:.2f}")
    print("bridge cuts", bridge_fixes)

    # Write heights back into the WRP float grid.
    raw[24:24 + GRID * GRID * 4] = np.asarray(h, dtype="<f4").tobytes()
    WRP.write_bytes(raw)

    meta = json.loads(META.read_text(encoding="utf-8"))
    black = float(meta["png_black_m"])
    white = float(meta["png_white_m"])
    scaled = np.clip((h - black) / (white - black), 0.0, 1.0)
    png = np.rint(scaled * 65535.0).astype(np.uint16)
    # PNG is north-up; WRP grid is south-up.
    Image.fromarray(np.flipud(png)).save(PNG)
    print("wrote", WRP)
    print("wrote", PNG)

    report = {
        "shifted": len(shifts),
        "pads": pads,
        "rails": rail_fixes,
        "bridges": bridge_fixes,
        "shift_classes": {k: {"n": len(v), "median": float(np.median(v))} for k, v in by.items()},
    }
    Path(r"E:\aotearoa_navgen\explore\seat_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
