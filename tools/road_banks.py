"""Lift roads and railway clear of the sea and ease the steepest highway climbs.

    python road_banks.py [file.wrp]            say what would change
    python road_banks.py [file.wrp] --write    change it

Run after smooth_roads, which leaves ground at the shore alone and only cuts or fills a few metres. Bridges, wharves and
buildings stay put. Everything else on ground that moves goes with it.
"""
from __future__ import annotations

import json
import math
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

from highways import BRIDGE, facing, lines, rail_plan, resample
from place_nz_models import WRP
from smooth_roads import RAIL_UP, ROOT, box_cells, heights, model_half
from wrp import CELL, GRID, World, stem

DRY = {"highway": 1.7, "rail": 1.6, "street": 1.3, "gravel": 1.3, "track": 1.2}  # lowest a road may run, metres above the sea
HALF = {"highway": 5.0, "rail": 4.8, "street": 3.5, "gravel": 2.5, "track": 2.0}
STEEP = {"highway": 0.29, "rail": 0.15, "gravel": 0.36, "track": 0.42, "street": 0.36}
DEEP = 14.0      # deepest cut or fill for a climb
SPREAD = 150.0   # metres it takes to ease in beside a bridge or building


def limited(y: np.ndarray, g: float) -> np.ndarray:
    """Halfway between the lowest line above and the highest line below that never climb faster than g."""
    up, dn = y.copy(), y.copy()
    for i in range(1, len(y)):
        up[i] = max(up[i], up[i - 1] - g); dn[i] = min(dn[i], dn[i - 1] + g)
    for i in range(len(y) - 2, -1, -1):
        up[i] = max(up[i], up[i + 1] - g); dn[i] = min(dn[i], dn[i + 1] + g)
    return (up + dn) / 2


def ramped(y: np.ndarray, pin: np.ndarray, was: np.ndarray, g: float = 0.26) -> np.ndarray:
    """Bring a side road up or down to the highway it meets no faster than g."""
    lo, hi = np.where(pin, y, -1e9), np.where(pin, y, 1e9)
    s = np.maximum(g, np.abs(np.diff(was)) + 0.03)  # a hill track that is steeper anyway keeps its climb
    for i in range(1, len(y)):
        lo[i] = max(lo[i], lo[i - 1] - s[i - 1]); hi[i] = min(hi[i], hi[i - 1] + s[i - 1])
    for i in range(len(y) - 2, -1, -1):
        lo[i] = max(lo[i], lo[i + 1] - s[i]); hi[i] = min(hi[i], hi[i + 1] + s[i])
    return np.where(pin, y, np.clip(y, lo, np.maximum(lo, hi)))


def seat_track(o: dict, h: np.ndarray, near_bridge: bool) -> None:
    m = o["m"]
    f = math.hypot(m[6], m[8]) or 1.0
    ux, uz = m[6] / f, m[8] / f
    e = heights(h, np.array([(m[9] + s * 12.5 * ux, m[11] + s * 12.5 * uz) for s in (-1, 1)]))
    slope, y = (e[1] - e[0]) / 25.0, (e[0] + e[1]) / 2 + RAIL_UP
    if near_bridge and abs(m[10] - y) > 0.3:
        return
    q = 1 / math.sqrt(1 + slope * slope)
    m[6:9] = [ux * q, slope * q, uz * q]
    m[3:6] = [-ux * slope * q, q, -uz * slope * q]
    m[10] = y


def main() -> None:
    path = next((a for a in sys.argv[1:] if a.endswith(".wrp")), WRP)
    w = World(path)
    h0 = w.h.astype(np.float64)
    h = h0.copy()
    flat = h.ravel()
    net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))
    held, cache = np.zeros(GRID * GRID, bool), {}
    for o in w.objs:
        p, name = o["path"].lower(), stem(o)
        if ("\\plants" in p or "\\rocks" in p or "water" in name or name.startswith("rail_track")
                or name.startswith(("wall_", "lamp_", "power_pole", "wreck_", "stone", "rock_", "asf1_", "sign_"))):
            continue
        if name == "rail_bridge_40":  # lay_rail puts these up again on the finished ground
            continue
        fixed = "bridge" in name or "harbour" in name or "ferry" in name or name.startswith("ship_")
        size = model_half(o["path"], cache) or ((20.0, 20.0) if fixed else (12.0, 12.0))
        held[box_cells(o, *size, 5.0 if fixed else 2.0)] = True

    plan = rail_plan(net)
    over = {id(p): c for p, c in plan}
    ways = [("highway", c["p"]) for c in lines(net)] + [("rail", p) for p, _ in plan]
    for q in net["roads"]:
        p = np.array([a[:2] for a in q["points"]], float)
        if q["kind"] != "highway" and len(p) > 1 and np.hypot(*np.diff(p, axis=0).T).sum() > 12:
            ways.append((q["kind"], resample(p)))
    lifted, bed_made = {}, np.zeros(GRID * GRID, bool)
    # Highways and railway first, then the side roads run up to meet them.
    for group in ([a for a in ways if a[0] in ("highway", "rail")], [a for a in ways if a[0] not in ("highway", "rail")]):
        was = h.copy()
        road_p, road_h = [], []
        P, H, W, C = [], [], [], []
        for kind, p in group:
            y = heights(was, p)
            cell = np.clip(np.rint(p / CELL).astype(int), 0, GRID - 1)
            pin = held[cell[:, 1] * GRID + cell[:, 0]]
            want = np.where(pin, y, np.maximum(y, DRY[kind]))
            if kind in STEEP and len(y) > 40:
                eased = limited(gaussian_filter1d(want, 4.0, mode="nearest"), STEEP[kind])
                fade = np.clip(np.minimum(np.arange(len(y)), np.arange(len(y))[::-1]) / SPREAD, 0, 1)
                if pin.any():
                    k = np.flatnonzero(pin)
                    d = np.abs(np.arange(len(y)) - k[np.clip(np.searchsorted(k, np.arange(len(y))), 0, len(k) - 1)])
                    d = np.minimum(d, np.abs(np.arange(len(y)) - k[np.clip(np.searchsorted(k, np.arange(len(y))) - 1, 0, len(k) - 1)]))
                    fade = np.minimum(fade, np.clip(d / SPREAD, 0, 1))
                far = np.abs(eased - want) > 0.6
                # only where a climb really is too steep
                near = gaussian_filter1d(far.astype(float), 15.0) > 0.02
                fade = fade * fade * (3 - 2 * fade)
                want = np.where(near, want + np.clip(eased - want, -DEEP, DEEP) * fade, want)
            if kind not in ("highway", "rail"):
                want = ramped(want, bed_made[cell[:, 1] * GRID + cell[:, 0]], heights(h0, p))
            if kind == "rail" and road_p:  # side by side with a highway, both run at one height
                roads = np.vstack(road_p)
                way = np.vstack([facing(r) for r in road_p])
                dd, ii = cKDTree(roads).query(p, k=240, distance_upper_bound=70)
                along = np.isfinite(dd) & (np.abs((way[np.minimum(ii, len(roads) - 1)] * facing(p)[:, None]).sum(2)) > 0.75)
                whose = np.repeat(np.arange(len(road_p)), [len(r) for r in road_p])[np.minimum(ii, len(roads) - 1)]
                for n in np.unique(whose[along]):  # one that only bends past it for a moment does not count
                    if (along & (whose == n)).any(1).sum() < 100:
                        along &= whose != n
                first = along.argmax(1)  # the nearest road that runs the same way, not one that crosses
                d = np.where(along.any(1), dd[np.arange(len(p)), first], 1e9)
                i = np.minimum(ii[np.arange(len(p)), first], len(roads) - 1)
                rise = np.zeros(len(want))
                rise[12:-13] = np.abs(y[25:] - y[:-25]) / 25
                hill = np.clip(gaussian_filter1d((rise > 0.16).astype(float), 50.0, mode="nearest") * 5, 0, 1)
                share = np.clip((26 + 34 * hill - d) / 9, 0, 1)  # over a steep hill it keeps to the road's easier climb
                beside = np.concatenate(road_h)[i]
                ok, n = share > 0.5, np.arange(len(p))
                if ok.any():  # where the road swings away for a moment on a hill, carry on between the two ends
                    on = np.flatnonzero(ok)
                    after = on[np.minimum(np.searchsorted(on, n), len(on) - 1)]
                    before = on[np.maximum(np.searchsorted(on, n, side="right") - 1, 0)]
                    gap = ~ok & (hill > 0.5) & (before < n) & (after > n) & (after - before < 90)
                    beside = np.where(gap, np.interp(n, on, beside[on]), beside)
                    share = np.where(gap, 1.0, share)
                want = want + (beside - want) * gaussian_filter1d(share, 8.0, mode="nearest")
                want = gaussian_filter1d(want, 8.0, mode="nearest")
            level = np.zeros(len(p), bool)
            for c in over.get(id(p), ()):  # level over a bridge, and up to it at a train's pace
                r = int(BRIDGE + 2)
                a, b = want[max(0, c - r - 12):c - r], want[c + r:c + r + 12]
                level[c - r:c + r + 1] = True
                want[c - r:c + r + 1] = max((a.mean() + b.mean()) / 2, min(a.mean(), b.mean()) + 0.4, 2.6)
            if level.any():
                pin = pin & ~level
                want = ramped(want, level, want, 0.045)
            s = gaussian_filter1d(want, 5.0, mode="nearest")
            want = np.where(pin, y, np.where(np.abs(want - y) > 0.03, np.maximum(s, DRY[kind]), y))
            ch = np.abs(want - y) > 0.03
            if kind == "highway":  # a level bed all the way, so no ground shows through the tar
                want, ch = np.where(ch | pin, want, gaussian_filter1d(y, 3.0, mode="nearest")), ~pin
            lifted[kind] = lifted.get(kind, 0) + int((ch & (y < DRY[kind])).sum())
            if level.any():  # the ground stays low under the middle of the bridge
                for c in over[id(p)]:
                    mid = slice(c - int(BRIDGE - 5), c + int(BRIDGE - 5) + 1)
                    ch[mid] = False
                    want[mid] = np.minimum(y[mid], want[mid] - 1.4)
            if kind == "highway":
                road_p.append(p); road_h.append(want)
            P.append(p); H.append(want); W.append(np.full(len(p), HALF[kind])); C.append(ch)
        rails = [n for n, (kind, _) in enumerate(group) if kind == "rail"]
        if rails:  # a highway that crosses the railway comes up or down to meet it
            rp, rh = np.vstack([P[n] for n in rails]), np.concatenate([H[n] for n in rails])
            rt = np.vstack([facing(P[n]) for n in rails])
            tree = cKDTree(rp)
            for n, (kind, p) in enumerate(group):
                if kind != "highway":
                    continue
                d, i = tree.query(p)
                meets = (d < 6.0) & (np.abs((facing(p) * rt[i]).sum(1)) < 0.75)
                if (np.abs(rh[i] - H[n])[meets] > 0.5).any():
                    y = ramped(np.where(meets, rh[i], H[n]), meets, H[n], 0.2)
                    y = np.where(meets, y, gaussian_filter1d(y, 4.0, mode="nearest"))
                    print("  a highway meets the railway", p[meets][0].round().tolist(), "changed by up to", np.abs(y - H[n]).max().round(1), "m")
                    H[n] = np.where(np.abs(y - H[n]) > 0.03, y, H[n])
        P, H, W, C = np.vstack(P), np.concatenate(H), np.concatenate(W), np.concatenate(C)
        print("metres lifted out of the wet", lifted, "highest cut and fill", (H - heights(was, P)).min().round(1), (H - heights(was, P)).max().round(1))

        gz, gx = np.divmod(np.arange(GRID * GRID), GRID)
        xy = np.c_[gx * CELL, gz * CELL]
        d, k = cKDTree(P).query(xy, distance_upper_bound=45.0)
        seen = np.isfinite(d) & ~held
        k = np.where(np.isfinite(d), k, 0)
        bed = W[k] + CELL * 1.05
        # Squares under a road: the changed ones take its height, and none may drop away beneath it.
        under = np.flatnonzero(seen & (d < bed))
        flat[under] = np.where(C[k[under]], H[k[under]], np.maximum(flat[under], H[k[under]] - 0.35))
        # Beside it: a bank that eases into the land.
        reach = seen & (d >= bed)
        out = np.where(reach, d - bed, 0)
        i = np.flatnonzero(reach & (out < 14))
        flat[i] = np.maximum(flat[i], np.minimum(H[k[i]] - 0.15 - 0.42 * out[i], 60000))
        j = np.flatnonzero(reach & (np.abs(H[k] - heights(was, P)[k]) > 1.0))
        room = 0.3 + 0.45 * out[j] + 0.035 * out[j] ** 2
        flat[j] = np.clip(flat[j], H[k[j]] - room, H[k[j]] + room)
        made = under[C[k[under]] | (group[0][0] == "highway")]
        held[made] = bed_made[made] = True  # the highway's bed stays as made

    ch = h - h0
    print(f"ground moved: {(np.abs(ch) > .25).sum()} samples by over 0.25 m, {(np.abs(ch) > 2).sum()} by over 2 m, {(np.abs(ch) > 6).sum()} by over 6 m, most {np.abs(ch).max():.1f} m")
    new = h.astype(np.float32).astype(np.float64)
    at = np.array([(o["m"][9], o["m"][11]) for o in w.objs])
    lift = heights(new, at) - heights(h0, at)
    bridges = cKDTree([(o["m"][9], o["m"][11]) for o in w.objs if "bridge" in stem(o)])
    moved = 0
    for o, dy in zip(w.objs, lift):
        name, m = stem(o), o["m"]
        if "water" in name or "bridge" in name or "harbour" in name or "ferry" in name or name.startswith("ship_"):
            continue
        if name.startswith("rail_track"):
            seat_track(o, new, bridges.query((m[9], m[11]))[0] < 45)
        elif abs(dy) > 0.005:
            m[10] += float(dy)
            moved += 1
    print("objects moved with the ground", moved)
    w.h[:] = new
    if "--write" in sys.argv:
        w.save(path)
        print("written", path)


if __name__ == "__main__":
    main()
