"""Write mission areaflags.map for Aotearoa from the loot-tier map and loot groups.

Layer size is 4096, world size is 25600 m. Usage bits follow cfglimitsdefinition.xml.
Value bits are Tier1..Tier4. Pixel y=0 is the south edge.
"""

from __future__ import annotations

import csv
import json
import re
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import build_mission
import economy
import generate_terrain as g

MAP_DIR = TOOLS.parent
MISSION = MAP_DIR / "mission" / "dayzOffline.aotearoa"
LIVE = Path(r"C:\Program Files (x86)\Steam\steamapps\common\DayZServer\mpmissions\dayzOffline.aotearoa")

USAGES = [
    "Military", "Police", "Medic", "Firefighter", "Industrial", "Farm", "Coast",
    "Town", "Village", "Hunting", "Office", "School", "Prison", "Lunapark",
    "SeasonalEvent", "ContaminatedArea", "Historical",
]
USAGE_INDEX = {name: i for i, name in enumerate(USAGES)}

LAYER = 4096
WORLD = 25600
USAGE_BITS = 32
VALUE_BITS = 8


def pack_layer(mask: np.ndarray) -> bytes:
    flat = np.asarray(mask, dtype=np.uint8).reshape(-1)
    return np.packbits(flat, bitorder="little").tobytes()


def paint_disk(layer: np.ndarray, x: float, z: float, radius_m: float) -> None:
    cx = int(np.clip(x / WORLD * LAYER, 0, LAYER - 1))
    cz = int(np.clip(z / WORLD * LAYER, 0, LAYER - 1))
    radius = max(1, int(radius_m / WORLD * LAYER))
    z0, z1 = max(0, cz - radius), min(LAYER, cz + radius + 1)
    x0, x1 = max(0, cx - radius), min(LAYER, cx + radius + 1)
    zz, xx = np.ogrid[z0:z1, x0:x1]
    disk = (zz - cz) ** 2 + (xx - cx) ** 2 <= radius ** 2
    layer[z0:z1, x0:x1][disk] = 1


def proto_usages(path: Path) -> dict[str, list[str]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    found: dict[str, list[str]] = {}
    for name, body in re.findall(r'<group name="([^"]+)"[^>]*>(.*?)</group>', text, flags=re.S):
        found[name] = re.findall(r'<usage name="([^"]+)"', body)
    return found


def main() -> None:
    h, idx, towns, roads, pois = build_mission.load()
    land = h > 0.3
    tier = economy.tier_map(h, land, towns, pois)
    # Heightmap row 0 is north. Areaflags y=0 is south.
    tier_south = np.flipud(tier)

    usage_layers = [np.zeros((LAYER, LAYER), dtype=np.uint8) for _ in range(USAGE_BITS)]
    value_layers = [np.zeros((LAYER, LAYER), dtype=np.uint8) for _ in range(VALUE_BITS)]
    for tier_id in (1, 2, 3, 4):
        value_layers[tier_id - 1][tier_south == tier_id] = 1

    proto_path = LIVE / "mapgroupproto.xml"
    pos_path = LIVE / "mapgrouppos.xml"
    usages = proto_usages(proto_path)
    pos_text = pos_path.read_text(encoding="utf-8", errors="replace")
    painted = 0
    for name, x, z in re.findall(
        r'<group name="([^"]+)" pos="([-\d.]+) [-\d.]+ ([-\d.]+)"', pos_text
    ):
        for usage in usages.get(name, []):
            bit = USAGE_INDEX.get(usage)
            if bit is None:
                continue
            paint_disk(usage_layers[bit], float(x), float(z), 45.0)
            painted += 1

    for town in towns:
        x, z = float(town["x"]), float(town["y"])
        radius = float(town["radius"]) + 40.0
        if town.get("tier") == "military":
            paint_disk(usage_layers[USAGE_INDEX["Military"]], x, z, radius + 150.0)
        else:
            paint_disk(usage_layers[USAGE_INDEX["Town"]], x, z, radius)
            paint_disk(usage_layers[USAGE_INDEX["Village"]], x, z, radius)

    out = bytearray()
    out += struct.pack("<IIII", LAYER, LAYER, WORLD, WORLD)
    out += struct.pack("<I", USAGE_BITS)
    for layer in usage_layers:
        out += pack_layer(layer)
    out += struct.pack("<I", VALUE_BITS)
    for layer in value_layers:
        out += pack_layer(layer)

    targets = [
        LIVE / "areaflags.map",
        MISSION / "areaflags.map",
        MAP_DIR / "dist" / "server" / "mpmissions" / "dayzOffline.aotearoa" / "areaflags.map",
        MAP_DIR / "dist" / "workshop" / "@AotearoaFix" / "mpmissions" / "dayzOffline.aotearoa" / "areaflags.map",
    ]
    for target in targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(out)
        print(f"wrote {target} ({len(out)} bytes)")

    # Auckland should be tier 1 and north of the map centre.
    ax = int(17178.1 / WORLD * LAYER)
    az = int(20146.9 / WORLD * LAYER)
    print(f"painted usage hits {painted}")
    print(f"Auckland tier bits {[int(value_layers[i][az, ax]) for i in range(4)]}")
    print(f"tier counts {[(i + 1, int((tier == i + 1).sum())) for i in range(4)]}")


if __name__ == "__main__":
    main()
