"""Swap the European bush for Kiwide's NZ native plants.

    python native_bush.py IN.wrp OUT.wrp

Every plant stays where it stood; only the model, its turn and its size change. The native trees are smaller than the
beeches they replace, so ferns, pungas and young trees are added between them, clear of roads, water and buildings. The DayZ pines, and the willows, poplars,
orchards and hedges on farms, are left alone. Shares for each kind of ground are in data/native_mix.json. Run after
fill_land.py. The same map always gives the same bush.
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

from highways import lines as highway_lines
from smooth_roads import ROOT, model_half, road_samples
from wrp import CELL, GRID, World, matrix, stem

NEW_ID = 0x28000000
FILL = 0x20000000  # plants from fill_land.py have ids from here up
TREES = ("t_fagussylvatica", "t_betulapendula", "t_quercusrobur", "t_carpinus")
UNDER = ("b_cycas", "b_corylusavellana", "b_crataeguslaevigata", "b_sambucusnigra", "b_prunusspinosa", "b_rosacanina", "b_betulahumilis")
HIGH = 130.0  # metres above the sea where the lowland trees stop
KAURI_FROM = 19000.0  # kauri only grow in the north
KAURI_APART = 420.0
EXTRA = (("under", 0.6), ("young", 0.2))  # chance of each beside every bush tree
SIZES = {"kauri": (0.62, 0.8), "rimu": (1.05, 1.6), "kohuhu": (0.9, 1.3), "punga": (0.85, 1.25), "totara": (0.7, 1.0)}  # smallest and largest


def clear_of(w: World, p: np.ndarray) -> np.ndarray:
    """Which points are dry and off every road, track, building and other placed thing."""
    net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))
    line, half = [], []
    for q in net["roads"] + [{"kind": "highway", "points": c["p"].tolist()} for c in highway_lines(net)]:
        s = road_samples(q, 2.0)
        if s is not None:
            line.append(s[0])
            half.append(np.full(len(s[0]), net["kinds"][q["kind"]]["width"] / 2))
    half = np.concatenate(half)
    d, j = cKDTree(np.vstack(line)).query(p)
    ok = (d > half[j] + 4) & np.array([w.ground(x, z) > 1.0 for x, z in p])
    cache, things = {}, {}
    for o in w.objs:
        if "\\plants" in o["path"].lower() or o["path"].startswith("nzbush"):
            continue
        reach = math.hypot(*(model_half(o["path"], cache) or (5.0, 5.0)))
        size = next((s for s in (1.5, 6, 12, 20) if reach <= s), 46)
        things.setdefault(size, []).append((o["m"][9], o["m"][11]))
    for size, spots in things.items():
        ok &= cKDTree(spots).query(p)[0] > size + 2
    return ok


def main() -> None:
    w = World(sys.argv[1])
    mix = {k: v for k, v in json.loads((ROOT / "data" / "native_mix.json").read_text(encoding="utf-8")).items() if k[0] != "_"}
    rng = np.random.default_rng(1840)
    land = w.h > 0.4
    parts, n = ndimage.label(land)
    sizes = ndimage.sum(land, parts, range(1, n + 1))
    big = np.argsort(-sizes)[:2] + 1
    middle = [ndimage.center_of_mass(parts == k)[0] for k in big]
    north = ndimage.distance_transform_edt(parts != big[int(np.argmax(middle))]) < ndimage.distance_transform_edt(parts != big[int(np.argmin(middle))])
    coast = ndimage.distance_transform_edt(land) * CELL
    models = sorted({m for v in mix.values() for m in v})
    patch = {m: ndimage.zoom(ndimage.gaussian_filter(rng.normal(size=(130, 130)), 1.0), GRID / 130, order=1) for m in models}  # so each kind grows in groups
    spread = {m: p / p.std() for m, p in patch.items()}

    def pick(kind: str, r: int, c: int) -> str:
        names = list(mix[kind])
        share = np.array([mix[kind][m] * math.exp(0.7 * spread[m][r, c]) for m in names])
        return names[int(rng.choice(len(names), p=share / share.sum()))]

    tag = next(o["tag"] for o in w.objs if o["id"] >= FILL)
    old = {"scrub": ("b_prunusspinosa", "b_rosacanina_2s", "b_sambucusnigra_1s"), "high_scrub": ("b_rosacanina_1s", "b_betulahumilis"), "dune": ("b_peganumharmala",)}
    count, kauri, bush = Counter(), [], []

    def native(name: str, x: float, z: float) -> tuple[list[float], str]:
        low, high = next((v for k, v in SIZES.items() if k in name), (0.82, 1.15))
        size = float(rng.uniform(low, high))
        m = list(matrix(x, w.ground(x, z) - 0.12 * size, z, float(rng.uniform(0, 360))))
        count[name.rsplit("/", 1)[1]] += 1
        return [v * size for v in m[:9]] + m[9:], "nzbushandfauna\\" + name.replace("/", "\\") + ".p3d"

    for o in w.objs:
        s = stem(o)
        if "\\plants" not in o["path"].lower():
            continue
        x, z = o["m"][9], o["m"][11]
        r, c = min(max(int(z / CELL), 0), GRID - 1), min(max(int(x / CELL), 0), GRID - 1)
        g, up = w.ground(x, z), bool(north[r, c])
        near_sea = coast[r, c] < 110 and g < 40
        if s.startswith(TREES):
            if o["id"] >= FILL and s.startswith("t_quercusrobur_3s"):
                kind = "paddock"
            elif near_sea:
                kind = "coast_north" if up and rng.random() < 0.7 else "coast_south" if not up else "north_low"
            else:
                kind = ("north" if up else "south") + ("_high" if g > HIGH else "_low")
        elif s.startswith("t_salixalba"):
            kind = "waterside"
        elif o["id"] >= FILL and s.startswith(("b_crataeguslaevigata", "b_corylusavellana_1f")):
            continue  # farm hedges
        elif o["id"] >= FILL and s.startswith(old["dune"]):
            kind = "dune" if g < 25 else "high_scrub"
        elif o["id"] >= FILL and s.startswith(old["high_scrub"]):
            kind = "dune" if near_sea else "high_scrub"
        elif o["id"] >= FILL and s.startswith(old["scrub"]):
            kind = "high_scrub" if g > 2 * HIGH else "scrub"
        elif s.startswith(UNDER):
            kind = "under"
        else:
            continue
        name = pick(kind, r, c)
        if kind == "north_low" and z > KAURI_FROM and not near_sea and all(math.dist((x, z), k) > KAURI_APART for k in kauri) and rng.random() < 0.05:
            name = "trees/kauri/data/kauri"
            kauri.append((x, z))
        if name == "keep":
            count["kept"] += 1
            continue
        o["m"], o["path"] = native(name, x, z)
        if kind[:5] in ("north", "south"):
            bush.append((x, z))
    swapped = sum(count.values()) - count["kept"]
    for kind, chance in EXTRA:
        p = np.array(bush)[rng.random(len(bush)) < chance]
        turn, out = rng.uniform(0, 2 * math.pi, len(p)), rng.uniform(2.5, 5.5, len(p))
        p = p + np.stack([np.sin(turn), np.cos(turn)], -1) * out[:, None]
        p = p[(p > 30).all(1) & (p < GRID * CELL - 30).all(1)]
        for x, z in p[clear_of(w, p)].tolist():
            m, path = native(pick(kind, int(z / CELL), int(x / CELL)), x, z)
            w.objs.append({"m": m, "id": 0, "tag": tag, "path": path})
    for k, o in enumerate(o for o in w.objs if o["id"] == 0):
        o["id"] = NEW_ID + k
    print(swapped, "plants swapped,", sum(count.values()) - count["kept"] - swapped, "added,", len(kauri), "kauri,", len(w.objs), "objects in all")
    print(dict(count.most_common()))
    w.save(sys.argv[2])


if __name__ == "__main__":
    main()
