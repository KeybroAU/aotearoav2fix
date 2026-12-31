"""Put the NZ landmarks on the map: Chateau, ferry, the church at Tekapo, Cape Reinga light, Stirling Point,
ChristChurch Cathedral, Parliament and the Harbour Bridge.

    python place_nz_landmarks.py                         say what would change
    python place_nz_landmarks.py --only chateau ferry    some of them (default: all)
    python place_nz_landmarks.py --write                 change world/aotearoa.wrp

Run seat_plants.py and place_nz_models.py --write afterwards, which put the loot groups right.
Origins sit on the ground at the middle of each model and the front faces +z. The bridge comes in 25 m sections with
the road at height 0, and runs from the end of Auckland's streets to the Sky Tower's island, which no road reached.
Running it twice changes nothing the second time.
"""
from __future__ import annotations

import argparse
import math

import numpy as np
from scipy.spatial import cKDTree

from place_nz_models import WRP, flatten_disc, model
from wrp import World, matrix, stem, yaw

SWAP = {"chateau": "chateau"}  # same origin, front and footprint as the old model
FERRY = ((1, -42.0), (2, -10.0), (3, 18.0), (4, 41.0))  # section, metres along the old ferry's own z axis
PICTON_SHIFT = 10.0
# landmark: stand-in now there, where, half width, half length, heading (None keeps the stand-in's)
REPLACE = {"cape_light": ("lighthouse", 13098, 24572, 4, 4, 0.0),
           "good_shepherd": ("church3", 8774, 6892, 5, 10, None),
           "cathedral": ("church1_yellow", 13025, 7857, 12, 19, None)}
# landmark: near, half width, half length, heading
OPEN = {"stirling_point": (4566, 2136, 5, 5, 180.0), "parliament": (17254.6, 11912.8, 19, 14, 345.0)}
BRIDGE = ((17178.1, 20308.1), (17299.0, 20267.8))
SECTIONS = (("span", 0), ("end", 0), ("mid", 0), ("end", 180), ("span", 180))


def pad(w: World, x: float, z: float, radius: float, blend: float = 10.0) -> float:
    g = [w.ground(x + radius * r * math.cos(t), z + radius * r * math.sin(t)) for r in (0, .5, 1) for t in np.linspace(0, 6, 13)]
    level = float(np.median(g))
    flatten_disc(w, x, z, radius, level, blend)
    return level


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--only", nargs="*", default=[*SWAP, *REPLACE, *OPEN, "harbour", "ferry"])
    args = ap.parse_args()
    w = World(WRP)
    have = {stem(o) for o in w.objs}
    tag = next(o["tag"] for o in w.objs if stem(o) == "nz_beehive")
    before = w.h.copy()
    heights = {id(o): o["m"][10] - w.ground(o["m"][9], o["m"][11]) for o in w.objs}
    new, drop, pads = [], set(), []

    def put(name: str, x: float, y: float, z: float, heading: float) -> None:
        new.append({"m": matrix(x, y, z, heading), "id": 0, "tag": tag, "path": model("nz_" + name)})
        print(f"nz_{name} at {x:.1f} {y:.2f} {z:.1f}, facing {heading:.0f}")

    for name in args.only:
        if name in SWAP and "nz_" + name not in have:
            for o in w.objs:
                if stem(o) == SWAP[name]:
                    o["path"] = model("nz_" + name)
                    print("nz_" + name, "in place at", [round(v, 1) for v in o["m"][9:12]])
                    if name == "chateau":  # it stood on a slope with one corner in the air
                        x, y, z = o["m"][9:12]
                        flatten_disc(w, x, z, 28, y - 0.03, 16)
                        pads.append((x, z, 26, 12, yaw(o)))
        elif name in REPLACE and "nz_" + name not in have:
            old, x, z, hx, hz, heading = REPLACE[name]
            o = min((o for o in w.objs if stem(o) == old), key=lambda o: math.dist((o["m"][9], o["m"][11]), (x, z)))
            x, z, turn = o["m"][9], o["m"][11], yaw(o)
            drop.add(id(o))
            level = pad(w, x, z, math.hypot(hx, hz))
            pads.append((x, z, hx, hz, turn if heading is None else heading))
            put(name, x, level, z, pads[-1][4])
        elif name in OPEN and "nz_" + name not in have:
            x0, z0, hx, hz, heading = OPEN[name]
            solid = cKDTree([(o["m"][9], o["m"][11]) for o in w.objs if id(o) not in drop
                             and "\\plants" not in o["path"].lower() and "\\rocks" not in o["path"].lower()])
            r, best = math.hypot(hx, hz), (0, x0, z0) if name == "parliament" else None  # beside the Beehive
            for dx in range(-60, 61, 2) if best is None else ():
                for dz in range(-60, 61, 2):
                    x, z = x0 + dx, z0 + dz
                    if solid.query((x, z))[0] < r + 5:
                        continue
                    g = [w.ground(x + r * math.cos(t), z + r * math.sin(t)) for t in np.linspace(0, 6, 13)]
                    if min(g) < 1.0:
                        continue
                    cost = math.hypot(dx, dz) + 20 * (max(g) - min(g))
                    if best is None or cost < best[0]:
                        best = (cost, x, z)
            if best is None:
                print("no clear spot for", name)
                continue
            level = pad(w, best[1], best[2], r)
            pads.append((best[1], best[2], hx, hz, heading))
            put(name, best[1], level, best[2], heading)
        elif name == "ferry":
            for o in [o for o in w.objs if stem(o) == "ferry"]:
                x, y, z = o["m"][9:12]
                a = math.radians(yaw(o))
                drop.add(id(o))
                if x > 17000:  # at Picton the stern stopped 10 m short of the shore
                    z -= PICTON_SHIFT
                for section, s in FERRY:
                    put(f"ferry_{section}", x + s * math.sin(a), y, z + s * math.cos(a), yaw(o))
        elif name == "harbour" and "nz_harbour_span" not in have:
            (ax, az), (bx, bz) = BRIDGE
            length = math.dist(*BRIDGE)
            dx, dz = (bx - ax) / length, (bz - az) / length
            level = max(w.ground(ax, az), w.ground(bx, bz)) - 0.15
            for x, z in BRIDGE:
                flatten_disc(w, x, z, 9, level, 22)
            heading = math.degrees(math.atan2(dx, dz)) % 360
            for k, (part, turn) in enumerate(SECTIONS):
                s = length / 2 + 25 * (k - 2)
                put("harbour_" + part, ax + s * dx, level + 0.03, az + s * dz, (heading + turn) % 360)
            pads.append(((ax + bx) / 2, (az + bz) / 2, 9, length / 2, heading))

    nid = max(o["id"] for o in w.objs) + 1
    for n, o in enumerate(new):
        o["id"] = nid + n
    keep, cleared = [], 0
    for o in w.objs:
        if id(o) in drop:
            continue
        x, z, low = o["m"][9], o["m"][11], o["path"].lower()
        inside = False
        if "\\plants" in low or "\\rocks" in low or stem(o).startswith(("wall_", "lamp_", "wreck_")):
            for px, pz, hx, hz, heading in pads:
                a = math.radians(heading)
                rx, rz = x - px, z - pz
                if abs(rx * math.cos(a) - rz * math.sin(a)) < hx + 1 and abs(rx * math.sin(a) + rz * math.cos(a)) < hz + 1:
                    inside = True
        if inside:
            cleared += 1
            continue
        if stem(o) != "nz_chateau" and any(math.hypot(x - p[0], z - p[1]) < 120 for p in pads):
            o["m"][10] = w.ground(x, z) + heights[id(o)]
        keep.append(o)
    w.objs = keep + new
    print(f"{len(new)} placed, {len(drop)} stand-ins out, {cleared} plants, fences and wrecks cleared, "
          f"{int((np.abs(w.h - before) > 0.05).sum())} ground samples changed")
    if args.write:
        w.save(WRP)
        print("written")


if __name__ == "__main__":
    main()
