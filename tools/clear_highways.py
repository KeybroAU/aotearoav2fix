"""Move buildings back from the highways, and set every loot spot to its building's place and height.

    python clear_highways.py [file.wrp]                                 say what would change
    python clear_highways.py [file.wrp] --write                         change it
    python clear_highways.py --loot BEFORE.wrp AFTER.wrp FROM.xml TO.xml

Move the buildings before smooth_roads. Use --loot once the ground is final, so the spots in mapgrouppos.xml follow
their buildings from the map as it was to the map as it is.
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter, defaultdict

import numpy as np
from scipy.spatial import cKDTree

from highways import facing, lines
from place_nz_models import POS, WRP
from smooth_roads import ROOT, heights, model_half
from tidy_roads import Roads, Solids, axis, corners
from wrp import CELL, World, stem

GONE = "<!--gone-->"
ROOM = 5.6  # metres from the middle of a highway to the nearest wall
SKIP = ("wreck", "lamp", "power", "aotearoa_water", "stone", "sign", "nz_skytower")
LINE = re.compile(r'(<group name="Land_([^"]+)" pos=")([-\d.]+) ([-\d.]+) ([-\d.]+)"')


def move_loot(before: World, after: World, text: str) -> tuple[str, dict]:
    """Spots keep their offset from the building they belong to. Objects are matched by id."""
    now = {o["id"]: o for o in after.objs}
    at = defaultdict(list)
    for o in before.objs:
        if "\\plants" not in o["path"].lower() and not o["path"].startswith("nzbush"):
            at[stem(o)].append(o)
    trees = {k: cKDTree([(o["m"][9], o["m"][11]) for o in v]) for k, v in at.items()}
    n = Counter()

    def redo(m: re.Match) -> str:
        name = m[2].lower()
        if name not in trees:
            n["no such building"] += 1
            return m[0]
        x, y, z = float(m[3]), float(m[4]), float(m[5])
        d, i = trees[name].query((x, z))
        old = at[name][i]
        new = now.get(old["id"])
        if d < 1.5 and new is None:
            n["taken out with its building"] += 1
            return GONE + m[0]
        if d > 1.5:
            n["too far from its building"] += 1
            return m[0]
        a, b = old["m"], new["m"]
        if max(abs(a[9] - b[9]), abs(a[11] - b[11]), abs(a[10] - b[10])) < 0.01:
            n["unchanged"] += 1
            return m[0]
        n["moved"] += 1
        return f'{m[1]}{x + b[9] - a[9]:.6f} {y + b[10] - a[10]:.6f} {z + b[11] - a[11]:.6f}"'

    text = LINE.sub(redo, text)
    return "".join(l for l in text.splitlines(True) if GONE not in l), dict(n)


def main() -> None:
    path = next((a for a in sys.argv[1:] if a.endswith(".wrp")), WRP)
    w = World(path)
    net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))
    ways = [c["p"] for c in lines(net)]
    p, t = np.vstack(ways), np.vstack([facing(q) for q in ways])
    road = cKDTree(p)
    track = cKDTree([(o["m"][9] + k * o["m"][6], o["m"][11] + k * o["m"][8]) for o in w.objs if stem(o).startswith("rail_track") for k in np.arange(-12, 13, 3)])
    solids, streets = Solids(w), Roads()
    landed, out = [], set()

    def reach(o, x, z, tree, pts, half):
        i = tree.query_ball_point((x, z), 45)
        if not i:
            return 99.0, None
        c = pts[i] - (x, z)
        ux = axis(o)
        uz = np.array([-ux[1], ux[0]])
        d = np.hypot(np.maximum(np.abs(c @ ux) - half[0], 0), np.maximum(np.abs(c @ uz) - half[1], 0))
        return float(d.min()), i[int(d.argmin())]

    tp = track.data
    for o, size in zip(solids.o, solids.size):
        name, low, m = stem(o), o["path"].lower(), o["m"]
        if name.startswith(SKIP) or "bridge" in name or any(k in low for k in ("\\roads\\", "\\walls", "\\rail\\tracks")):
            continue
        gap, i = reach(o, m[9], m[11], road, p, size)
        if gap >= 4.4:
            continue
        side = np.array([-t[i][1], t[i][0]])
        off = np.array([m[9], m[11]]) - p[i]
        best, near = None, 1.0 if off @ side >= 0 else -1.0
        for way, room in ((near, ROOM), (-near, ROOM), (near, 4.6), (-near, 4.6)):
            if room < ROOM and best is not None:
                break
            for along in (0, 6, -6, 12, -12, 18, -18, 26, -26, 34, -34, 44, -44, 56, -56, 70, -70):
                for step in np.arange(0.5, 40, 0.5):
                    to = np.array([m[9], m[11]]) + way * side * step + t[i] * along
                    if reach(o, *to, road, p, size)[0] < room:
                        continue
                    cost = step + 0.6 * abs(along)
                    if best is not None and cost >= best[0]:
                        break
                    if track.query(to)[0] < 40 and reach(o, *to, track, tp, size)[0] < 3.2:
                        continue
                    if len(streets.inside(*to, axis(o), size[0] + 0.7, size[1] + 0.7)):
                        continue
                    if solids.hit(corners(*to, axis(o), size[0] + 0.4, size[1] + 0.4), o):
                        continue
                    if abs(w.ground(*to) - w.ground(m[9], m[11])) > 3.0 or w.ground(*to) < 1.0:
                        continue
                    best = (cost, to)
                    break
        if best is None:
            print(f"  no room for {name} at {m[9]:.0f} {m[11]:.0f}, {gap:.1f} m from the middle of the road" + (", taken out" if gap < 2.5 else ", left"))
            if gap < 2.5:
                out.add(id(o))
            continue
        to = best[1]
        dy = w.ground(*to) - w.ground(m[9], m[11])
        print(f"  {name} at {m[9]:.0f} {m[11]:.0f} moved {math.dist(to, (m[9], m[11])):.1f} m")
        m[9], m[10], m[11] = float(to[0]), float(m[10] + dy), float(to[1])
        solids.refresh()
        landed.append((to, axis(o), size))
    keep = []
    for o in w.objs:
        if id(o) in out:
            continue
        if "\\plants" in o["path"].lower() or o["path"].startswith("nzbush") or stem(o).startswith("wall_"):
            c = np.array([o["m"][9], o["m"][11]])
            if any(abs((c - to) @ ax) < s[0] + 1.5 and abs((c - to) @ np.array([-ax[1], ax[0]])) < s[1] + 1.5 for to, ax, s in landed):
                continue
        keep.append(o)
    print(len(w.objs) - len(keep), "plants and fence panels cleared from where they now stand")
    w.objs = keep
    if landed:
        level(w, landed)
    if "--write" in sys.argv:
        w.save(path)
        print("written", path)


def level(w: World, landed: list) -> None:
    """Flat ground under each building that moved, fading out over 9 m. What stands on that ground goes with it."""
    old = w.h.astype(np.float64)
    new = old.copy()
    for to, ax, size in landed:
        n = np.array([-ax[1], ax[0]])
        c0, r0 = (to / CELL).astype(int)
        for r in range(r0 - 8, r0 + 9):
            for c in range(c0 - 8, c0 + 9):
                v = np.array([c * CELL, r * CELL]) - to
                d = math.hypot(max(abs(v @ ax) - size[0], 0), max(abs(v @ n) - size[1], 0))
                k = min(max(1 - (d - 5.0) / 9.0, 0), 1)
                new[r, c] += (w.ground(*to) - old[r, c]) * k
    lift = heights(new, xy := np.array([(o["m"][9], o["m"][11]) for o in w.objs])) - heights(old, xy)
    mine = {(float(to[0]), float(to[1])) for to, _, _ in landed}
    for o, d in zip(w.objs, lift):
        if abs(d) > 0.01 and (o["m"][9], o["m"][11]) not in mine and "bridge" not in stem(o) and "water" not in stem(o):
            o["m"][10] += float(d)
    print("ground levelled under the moved buildings, by up to", round(float(np.abs(new - old).max()), 2), "m")
    w.h[:] = new.astype(w.h.dtype)


def loot(before: str, after: str, src: str, dst: str) -> None:
    with open(src, encoding="utf-8") as f:
        text, n = move_loot(World(before), World(after), f.read())
    print("loot spots:", n)
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--loot"]:
        loot(*sys.argv[2:6])  # BEFORE.wrp AFTER.wrp FROM.xml TO.xml
    else:
        main()
