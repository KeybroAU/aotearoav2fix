"""Repair seating: restore heightmap, reseat by lowest floor, flatten pads, grade rails."""
from __future__ import annotations

import json
import math
import re
import struct
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

MAP = Path(r"P:\maps\aotearoa")
WRP = MAP / "world" / "aotearoa.wrp"
BACKUP = Path(r"E:\aotearoa_navgen\backup_pre_seat\aotearoa.wrp")
PNG = MAP / "source" / "heightmap_4096.png"
META = MAP / "source" / "heightmap.json"
PROTO = Path(r"E:\aotearoa_workshop_stage\AotearoaFix\mpmissions\dayzOffline.aotearoa\mapgroupproto.xml")

CELL = 6.25
GRID = 4096
SIZE = 25600.0
CLEAR = 0.08

SKIP = ("tower", "lighthouse", "ship_", "bridge", "rail_", "guardtower", "smokestack", "airfield", "wreck_c130", "container_")

FOOT = {
    "house_": 12.0,
    "farm_": 16.0,
    "barn_": 16.0,
    "shed_": 10.0,
    "village_": 14.0,
    "city_": 22.0,
    "tenement_": 18.0,
    "office": 18.0,
    "church": 16.0,
    "mil_": 14.0,
    "workshop": 12.0,
    "factory": 16.0,
}


def foot_radius(stem):
    for prefix, rad in FOOT.items():
        if stem.startswith(prefix):
            return rad
    return None


def load_floors():
    proto = PROTO.read_text(encoding="utf-8", errors="replace")
    out = {}
    for gm in re.finditer(r'<group name="([^"]+)"[^>]*>(.*?)</group>', proto, re.S):
        name, body = gm.group(1), gm.group(2)
        ys = []
        for cm in re.finditer(r'<container name="([^"]+)"[^>]*>(.*?)</container>', body, re.S):
            cname, cbody = cm.group(1), cm.group(2)
            if "lootfloor" in cname.lower() or 'tag name="floor"' in cbody:
                ys += [float(p) for p in re.findall(r'<point pos="[^"]*? ([0-9.\-]+) [^"]*"', cbody)]
        if ys:
            out[name.lower().replace("land_", "")] = min(ys)
    return out


def parse(raw):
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
                stem = Path(raw[s:i + 4].decode("ascii", "replace").replace("\\", "/")).stem.lower()
                objs.append([stem, x, y, z, s - 20])
        start = i + 4
    return objs


def hat(h, x, z):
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
    d = np.hypot(xx[None, :] - x, zz[:, None] - z)
    w = np.clip((radius + blend - d) / max(blend, 0.1), 0.0, 1.0)
    w = w * w * (3.0 - 2.0 * w)
    w[d <= radius] = 1.0
    patch = h[r0:r1 + 1, c0:c1 + 1]
    h[r0:r1 + 1, c0:c1 + 1] = patch * (1.0 - w) + target * w


def main():
    backup = BACKUP.read_bytes()
    raw = bytearray(WRP.read_bytes())
    h = np.frombuffer(backup, dtype="<f4", count=GRID * GRID, offset=24).reshape(GRID, GRID).copy()
    floors = load_floors()
    base_objs = parse(backup)
    print("objects", len(base_objs), "floors", len(floors))

    # Index backup objects by stem+rounded xz so we can restore or reseat Y.
    shifts = defaultdict(list)
    seated = []
    for stem, x, y, z, y_off in base_objs:
        if any(k in stem for k in SKIP) or stem not in floors or foot_radius(stem) is None:
            struct.pack_into("<f", raw, y_off, y)
            continue
        terr = hat(h, x, z)
        ground = y + floors[stem]
        delta = (terr + CLEAR) - ground
        if abs(delta) < 0.40 or abs(delta) > 8.0:
            new_y = y
            delta = 0.0
        else:
            new_y = y + delta
        struct.pack_into("<f", raw, y_off, new_y)
        if delta:
            shifts[stem].append(delta)
        seated.append((stem, x, new_y, z, floors[stem]))

    print("reseated", sum(len(v) for v in shifts.values()))
    for stem, vals in sorted(shifts.items(), key=lambda kv: -len(kv[1])):
        print(f"  {stem:24} n={len(vals):4} median={float(np.median(vals)):+.2f}")

    pads = 0
    for stem, x, y, z, floor_off in seated:
        rad = foot_radius(stem)
        target = y + floor_off - CLEAR
        # two passes so neighbouring pads settle
        patch_box(h, x, z, rad, target, blend=14.0)
        pads += 1
    for stem, x, y, z, floor_off in seated:
        rad = foot_radius(stem)
        target = y + floor_off - CLEAR
        patch_box(h, x, z, rad, target, blend=10.0)
    print("pads", pads)

    # Rail chains: grade only where the bed misses the rail.
    rails = [(x, y, z) for stem, x, y, z, _ in base_objs if stem == "rail_track_25"]
    unused = set(range(len(rails)))
    chains = []
    while unused:
        i = unused.pop()
        chain = [i]
        changed = True
        while changed:
            changed = False
            x, y, z = rails[chain[-1]]
            best = None
            bestd = 32.0 ** 2
            for j in list(unused):
                x2, y2, z2 = rails[j]
                d = (x2 - x) ** 2 + (z2 - z) ** 2
                if d < bestd:
                    bestd = d
                    best = j
            if best is not None:
                unused.remove(best)
                chain.append(best)
                changed = True
        chains.append(chain)
    rail_cells = 0
    for chain in chains:
        pts = [rails[i] for i in chain]
        for x, y, z in pts:
            target = y + 0.48
            # sample a few points along to neighbours
            terr = hat(h, x, z)
            if abs(terr - target) < 0.75:
                continue
            patch_box(h, x, z, 7.0, target, blend=9.0)
            rail_cells += 1
    print("rail pieces graded", rail_cells, "chains", len(chains))

    cuts = 0
    for stem, x, y, z, _ in base_objs:
        if not (stem.startswith("bridge") or stem == "rail_bridge_40"):
            continue
        terr = hat(h, x, z)
        if y >= terr - 0.8:
            continue
        patch_box(h, x, z, 12.0, y - 0.4, blend=8.0)
        cuts += 1
    print("bridge cuts", cuts)

    raw[24:24 + GRID * GRID * 4] = np.asarray(h, dtype="<f4").tobytes()
    WRP.write_bytes(raw)

    meta = json.loads(META.read_text(encoding="utf-8"))
    black = float(meta["png_black_m"])
    white = float(meta["png_white_m"])
    scaled = np.clip((np.flipud(h) - black) / (white - black), 0.0, 1.0)
    Image.fromarray(np.rint(scaled * 65535.0).astype(np.uint16)).save(PNG)
    print("wrote wrp and heightmap")


if __name__ == "__main__":
    main()
