"""Lay each wooden bridge as one unbroken deck, with the foot of its ramps on the ground at both ends.

    python seat_bridges.py            say what would change
    python seat_bridges.py --write    change world/aotearoa.wrp

Measured in game on bridge_wood_25: the deck is level at 2.43 m above the origin for 9.5 m each way along the model's
x axis, then ramps down to 0.38 m at 16.2 m. Pieces 19 m apart therefore join deck to deck. Where two roads share a
bridge the map held two copies in one another, so each crossing keeps one.
"""
from __future__ import annotations

import math
import sys

import numpy as np

from place_nz_models import SHIFT, WRP
from wrp import World, stem, yaw

NAME = "bridge_wood_25"
STEP, FOOT, FOOT_Y, DECK_Y = 19.0, 16.2, 0.38, 2.43
STEEP = 0.35  # rise over run; past this a bridge makes no sense


def crossings(pieces: list[dict]) -> list[list[dict]]:
    left, out = pieces[:], []
    while left:
        group = [left.pop()]
        for o in group:
            for p in left[:]:
                if math.dist((o["m"][9], o["m"][11]), (p["m"][9], p["m"][11])) < 45:
                    group.append(p)
                    left.remove(p)
        out.append(group)
    return out


def lay(w: World, group: list[dict]):
    """Best (cost, heading, centre x, z, piece count, end heights) for one crossing."""
    a = math.radians(yaw(group[0]))
    dx, dz = math.cos(a), -math.sin(a)
    along = [o["m"][9] * dx + o["m"][11] * dz for o in group]
    mid = (min(along) + max(along)) / 2
    x0, z0 = (float(np.mean([o["m"][k] for o in group])) for k in (9, 11))
    x0, z0 = x0 + (mid - np.mean(along)) * dx, z0 + (mid - np.mean(along)) * dz
    first = max(1, math.ceil((max(along) - min(along) + 20 - 2 * FOOT) / STEP) + 1)
    best = None
    for n in (first, first + 1):
        half = STEP * (n - 1) / 2 + FOOT
        for shift in range(-8, 9):
            cx, cz = x0 + shift * dx, z0 + shift * dz
            g = lambda s: w.ground(cx + s * dx, cz + s * dz, SHIFT)
            lo, hi = g(-half), g(half)
            slope = (hi - lo) / (2 * half)
            line = lambda s: lo + slope * (s + half)
            deck = np.arange(-half + 7, half - 6.9, 1.0)
            buried = max(0.0, max(g(s) - line(s) - (DECK_Y - FOOT_Y) + 0.1 for s in deck))
            step_out = max(0.0, g(-half - 6) - lo + 6 * slope - 1.0) + max(0.0, g(half + 6) - hi - 6 * slope - 1.0)
            cost = 6 * buried + 12 * abs(slope) + 1.5 * step_out + 2.0 * (n - first) + 0.08 * abs(shift)
            if best is None or cost < best[0]:
                best = (cost, a, cx, cz, n, lo, hi, buried, step_out)
    return best


def tilted(x: float, y: float, z: float, a: float, p: float) -> list[float]:
    c, s, cp, sp = math.cos(a), math.sin(a), math.cos(p), math.sin(p)
    return [c * cp, sp, -s * cp, -c * sp, cp, s * sp, s, 0.0, c, x, y, z]


def main() -> None:
    w = World(WRP)
    pieces = [o for o in w.objs if stem(o) == NAME]
    drop: set[int] = set()
    new, decks = [], []
    for group in crossings(pieces):
        cost, a, cx, cz, n, lo, hi, buried, step_out = lay(w, group)
        half = STEP * (n - 1) / 2 + FOOT
        slope = (hi - lo) / (2 * half)
        dx, dz, p = math.cos(a), -math.sin(a), math.atan(slope)
        print(f"{cx:8.0f} {cz:6.0f}  {len(group)} pieces -> {n}, slope {100 * slope:+5.1f}%, ground over deck {buried:.1f} m, "
              f"bank above ramp {step_out:.1f} m")
        for k in range(n):
            s = STEP * (k - (n - 1) / 2)
            y = lo - FOOT_Y + slope * (s + half)
            new.append({**group[min(k, len(group) - 1)], "m": tilted(cx + s * dx, y, cz + s * dz, a, p)})
        drop.update(id(o) for o in group)
        if abs(slope) > STEEP:
            print("          taken away, the road here runs down a hillside")
            del new[-n:]
            continue
        decks.append((cx, cz, dx, dz, half))
    extra = max(o["id"] for o in w.objs)
    seen: set[int] = set()
    for o in new:
        if o["id"] in seen:
            extra += 1
            o["id"] = extra
        seen.add(o["id"])
    railings = 0
    for o in w.objs:  # railings that now run through a deck
        if stem(o) != "wall_railing_1":
            continue
        for cx, cz, dx, dz, half in decks:
            rx, rz = o["m"][9] - cx, o["m"][11] - cz
            if abs(rx * dx + rz * dz) < half and abs(rx * dz - rz * dx) < 4.2:
                drop.add(id(o))
                railings += 1
                break
    w.objs = [o for o in w.objs if id(o) not in drop] + new
    print(f"{len(pieces)} pieces -> {len(new)}, {railings} railings taken off the decks")
    if "--write" in sys.argv:
        w.save(WRP)
        print("written")


if __name__ == "__main__":
    main()
