"""Give every lake a proper water surface.

    python lake_water.py file.wrp [--write]    lay the surface
    python lake_water.py --models              build the tiles in structures/

The old tile drew as a purple square with lettering on it, because its picture was the one the game uses to pick footstep
sounds. These use the game's own lake material, and players can swim in and drink from them. The game stops drawing a water
tile once its middle is out of view, its own 50 m pond included, which leaves a hole round the player, so the lakes are laid in
12.5 m tiles with 6.25 m ones along the shore, and the bank under their outer edge is raised to meet
the water so none of it hangs over lower ground. Some lake beds are open on the downhill side; there the water stands only
as high as the ground can hold it. Run before fill_land.py. Safe to run again.
"""
from __future__ import annotations

import heapq
import json
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree

from place_nz_models import WRP
from smooth_roads import ROOT, road_samples
from wrp import CELL, GRID, World, matrix, stem

TILE = "maps\\aotearoa\\structures\\aotearoa_water_{0}\\aotearoa_water_{0}.p3d"
SIZES = {50: 50.0, 12: 12.5, 6: 6.25}
WAVES = 6.25  # metres one repeat of the ripple picture covers
DAM = 2.5  # metres of bank worth building to hold a lake at its proper level
SLOPE = 4.0  # metres a tall bank falls for each 6.25 m outwards
BANK = 0.35  # metres the raised bank stands above the water


def build_models() -> None:
    from build_models import fix_lod_winding, py3d
    for name, size in SIZES.items():
        model, half, n = py3d.P3D(), size / 2, size / WAVES
        for res, texture, material in ((1.0, r"dz\data\data\normalmap1_dxt5.paa", r"dz\water\ponds\data\water_lake.rvmat"),
                                       (3.0e15, r"dz\surfaces\data\roadway\water_ext.paa", "")):
            lod = py3d.LOD()
            lod.resolution = res
            lod.properties["autocenter"] = "0"
            if res == 1.0:
                lod.properties["lodnoshadow"] = "1"
            # the game draws a face from the side its corners run clockwise, so these run the other way round to show upwards
            for c in ((-half, 0.0, -half), (half, 0.0, -half), (half, 0.0, half), (-half, 0.0, half)):
                p = py3d.Point()
                p.coords = c
                lod.points.append(p)
            lod.facenormals.append((0.0, 1.0, 0.0))
            f = py3d.Face(lod.points, lod.facenormals)
            f.texture, f.material = texture, material
            for k, uv in enumerate(((0.0, 0.0), (n, 0.0), (n, n), (0.0, n))):
                v = py3d.Vertex(lod.points, lod.facenormals)
                v.point_index, v.normal_index, v.uv = k, 0, uv
                f.vertices.append(v)
            lod.faces.append(f)
            model.lods.append(lod)
        out = ROOT / "structures" / f"aotearoa_water_{name}"
        out.mkdir(parents=True, exist_ok=True)
        model.save(out / f"aotearoa_water_{name}.p3d")
        print("built", out.name)


def held(h: np.ndarray) -> np.ndarray:
    """How high water would stand at each point before it ran off the edge of the window."""
    out = np.full(h.shape, np.inf)
    rows, cols = h.shape
    heap = [(float(h[r, c]), r, c) for r in range(rows) for c in range(cols) if r in (0, rows - 1) or c in (0, cols - 1)]
    for v, r, c in heap:
        out[r, c] = v
    heapq.heapify(heap)
    while heap:
        v, r, c = heapq.heappop(heap)
        for a, b in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1), (r + 1, c + 1), (r - 1, c - 1), (r + 1, c - 1), (r - 1, c + 1)):
            if 0 <= a < rows and 0 <= b < cols and out[a, b] == np.inf:
                out[a, b] = max(v, float(h[a, b]))
                heapq.heappush(heap, (out[a, b], a, b))
    return out


def main() -> None:
    if "--models" in sys.argv:
        return build_models()
    path = next((a for a in sys.argv[1:] if a.endswith(".wrp")), WRP)
    w = World(path)
    tiles = [o for o in w.objs if stem(o).startswith("aotearoa_water")]
    ids, tag = [o["id"] for o in tiles], tiles[0]["tag"]
    w.objs = [o for o in w.objs if not stem(o).startswith("aotearoa_water")]
    spare = max(o["id"] for o in w.objs if o["id"] < 0x20000000) + 1
    net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))
    roads = cKDTree(np.vstack([s[0] for q in net["roads"] for s in [road_samples(q, 2.0)] if s is not None]))
    dry = [(o["m"][9], o["m"][11], w.ground(o["m"][9], o["m"][11])) for o in w.objs
           if stem(o).startswith(("asf1", "house_", "shed_", "lamp_", "mil_", "nz_", "wreck_"))]
    old = World.__new__(World)
    old.h = w.h.copy()
    made, raised, kept_low = 0, 0, 0
    for lake in json.loads((ROOT / "source" / "lakes.json").read_text(encoding="utf-8")):
        near = [o["m"][10] for o in tiles if np.hypot(o["m"][9] - lake["centre"][0], o["m"][11] - lake["centre"][1]) < 1500 and abs(o["m"][10] - lake["surface_m"]) < 1]
        level = float(np.median(near)) if near else lake["surface_m"]
        pts = np.vstack([np.array(p, float) for p in lake["outlines"]])
        r0, c0 = (int((v - 100) // 50) * 8 for v in (pts[:, 1].min(), pts[:, 0].min()))
        r1, c1 = (int((v + 100) // 50 + 1) * 8 for v in (pts[:, 1].max(), pts[:, 0].max()))
        shape = Image.new("1", (c1 - c0, r1 - r0))
        for p in lake["outlines"]:
            one = Image.new("1", shape.size)
            ImageDraw.Draw(one).polygon([(a / CELL - c0, b / CELL - r0) for a, b in p], fill=1)
            shape = ImageChops.logical_xor(shape, one)
        inside = np.asarray(shape)
        h = w.h[r0:r1 + 1, c0:c1 + 1]
        room = np.zeros_like(h, bool)
        room[:-1, :-1] = ndimage.binary_dilation(inside, iterations=3)
        top = held(h)
        basins, n = ndimage.label(room & (top - h > 0.4) & (h < level), np.ones((3, 3)))
        ponds = []
        for k in range(1, n + 1):
            stand = float(np.median(top[basins == k]))
            if (basins == k).sum() * CELL * CELL >= 250:
                ponds.append((level if stand > level - DAM else stand - 0.1, k))
        count, lifted, worst, area, done = dict.fromkeys(SIZES, 0), 0, 0.0, 0.0, np.zeros_like(h, bool)
        for stand, k in sorted(ponds, reverse=True):
            pool = ndimage.binary_propagation((basins == k) & (h < stand), mask=room & (h < stand - 0.05) & (top > stand - DAM))
            for x, z, g in dry:  # a road or a house in the lake bed: let the water down until it stands clear
                r, c = int(round(z / CELL)) - r0, int(round(x / CELL)) - c0
                if 0 <= r < h.shape[0] and 0 <= c < h.shape[1] and pool[max(r - 1, 0):r + 2, max(c - 1, 0):c + 2].any() and g - 0.35 < stand:
                    stand = g - 0.35
            full = ndimage.binary_propagation((basins == k) & (h < stand), mask=room & (h < stand - 0.05) & (top > stand - DAM)) & ~done
            if full.sum() < 6:
                continue
            done |= full
            area += full.sum() * CELL * CELL
            covered = np.zeros_like(h, bool)

            def lay(size, r, c, n):
                nonlocal made
                covered[r:r + n + 1, c:c + n + 1] = True
                w.objs.append({"m": matrix((c0 + c + n / 2) * CELL, stand, (r0 + r + n / 2) * CELL, 0.0), "id": ids.pop() if ids else spare + made,
                               "tag": tag, "path": TILE.format(size)})
                made += 1
                count[size] += 1

            for r in range(0, r1 - r0, 8):
                for c in range(0, c1 - c0, 8):
                    here = full[r:r + 9, c:c + 9]
                    if not here.any():
                        continue
                    for a in range(r, r + 8, 2):
                        for b in range(c, c + 8, 2):
                            patch = full[a:a + 3, b:b + 3]
                            if patch.any() and not ((h[a:a + 3, b:b + 3] < stand) & ~patch).any():
                                lay(12, a, b, 2)
                                continue
                            for y, x in ((a, b), (a, b + 1), (a + 1, b), (a + 1, b + 1)):
                                if full[y:y + 2, x:x + 2].any():
                                    lay(6, y, x, 1)
            lift = covered & ~full & (h < stand + BANK)
            for r, c in np.argwhere(lift & (stand + BANK - h > 3)):  # a tall bank gets a slope down its outer side
                reach = int((stand + BANK - h[r, c]) / SLOPE) + 1
                for a in range(max(r - reach, 0), min(r + reach + 1, h.shape[0])):
                    for b in range(max(c - reach, 0), min(c + reach + 1, h.shape[1])):
                        to = stand + BANK - SLOPE * np.hypot(a - r, b - c)
                        if not full[a, b] and not covered[a, b] and h[a, b] < to and roads.query(((c0 + b) * CELL, (r0 + a) * CELL))[0] > 9:
                            h[a, b] = to
            for r, c in np.argwhere(lift):
                if roads.query(((c0 + c) * CELL, (r0 + r) * CELL))[0] < 9:
                    kept_low += 1
                    continue
                worst = max(worst, stand + BANK - float(h[r, c]))
                h[r, c] = stand + BANK
                lifted += 1
        raised += lifted
        print(f"{lake['name'].encode('ascii', 'replace').decode():12} level {level:7.2f}  {len(ponds)} pools at {', '.join(f'{s:.1f}' for s, _ in ponds)}  {area:7.0f} of {lake['area_m2']:7.0f} m2  "
              f"{count[12]:4} big and {count[6]:3} small tiles, bank raised at {lifted:4} points, most {worst:.1f} m")
    moved = 0
    for o in w.objs:
        x, z = o["m"][9], o["m"][11]
        if stem(o).startswith("aotearoa_water"):
            continue
        r, c = int(z / CELL), int(x / CELL)
        if 0 <= r < GRID - 1 and 0 <= c < GRID - 1 and (w.h[r:r + 2, c:c + 2] != old.h[r:r + 2, c:c + 2]).any():
            o["m"][10] += w.ground(x, z) - old.ground(x, z)
            moved += 1
    print(len(tiles), "old tiles,", made, "new,", raised, "ground points raised,", kept_low, "left by roads,", moved, "objects lifted with the bank")
    if "--write" in sys.argv:
        w.save(path)
        print("written", path)


if __name__ == "__main__":
    main()
