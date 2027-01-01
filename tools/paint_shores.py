"""Paint sand over lake blue that no water covers.

    python paint_shores.py MAP.wrp BACKUP_DIR            say what would change
    python paint_shores.py MAP.wrp BACKUP_DIR --write    change the tiles in P:/maps/aotearoa/data/layers

The ground picture had the lakes painted on it in blue, which spills up the hills around them now that the lakes have real
water. Blue within 130 m of a lake that stands above its water becomes the colour of the land beside it, with a strip of sand at the
water. Tiles are always painted from the copy in BACKUP_DIR, so running again gives the same result.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

from repaint_ground import EDGE, LAYERS, MARGIN, SAND, STEP, TILE, TOOL
from smooth_roads import heights
from wrp import World, stem

HALF = {"aotearoa_water_50": 25.0, "aotearoa_water_12": 6.25, "aotearoa_water_6": 3.125}
REACH = 130.0


def main() -> None:
    w, backup, write = World(sys.argv[1]), Path(sys.argv[2]), "--write" in sys.argv
    backup.mkdir(parents=True, exist_ok=True)
    ground = w.h.astype(np.float64)
    pts = np.array([(o["m"][9] + a, o["m"][11] + b, o["m"][10]) for o in w.objs if stem(o) in HALF
                    for h in [HALF[stem(o)]] for a in np.arange(-h + 3.125, h, 6.25) for b in np.arange(-h + 3.125, h, 6.25)])
    lake = cKDTree(pts[:, :2])
    tiles = set()
    for d in (-REACH - EDGE, 0, REACH + EDGE):
        for e in (-REACH - EDGE, 0, REACH + EDGE):
            tiles |= set(zip(((pts[:, 0] + d) // STEP).astype(int).clip(0, 63).tolist(), ((25600 - pts[:, 1] + e) // STEP).astype(int).clip(0, 63).tolist()))
    size = TILE + 2 * MARGIN
    grain = np.random.default_rng(5).normal(0, 1, (size, size)).astype(np.float32)

    def picture(i, j):
        name = f"S_{i:03d}_{j:03d}_lco.png"
        f = backup / name if (backup / name).exists() else LAYERS / name
        return np.asarray(Image.open(f).convert("RGB")) if f.exists() else None

    def region(x0, top):
        out = np.zeros((size, size, 3), np.float32)
        for i in range(max(0, x0 // STEP), min(63, (x0 + size) // STEP) + 1):
            for j in range(max(0, top // STEP), min(63, (top + size) // STEP) + 1):
                im = picture(i, j)
                gx, gy = i * STEP, j * STEP
                a0, a1, b0, b1 = max(gx, x0), min(gx + STEP, x0 + size), max(gy, top), min(gy + STEP, top + size)
                if im is not None and a0 < a1 and b0 < b1:
                    out[b0 - top:b1 - top, a0 - x0:a1 - x0] = im[b0 - gy + EDGE:b1 - gy + EDGE, a0 - gx + EDGE:a1 - gx + EDGE]
        return out

    names, total = [], 0
    for i, j in sorted(tiles):
        x0, top = i * STEP - EDGE - MARGIN, j * STEP - EDGE - MARGIN
        gx, gy = np.meshgrid(np.arange(size) + x0 + 0.5, np.arange(size) + top + 0.5)
        xy = np.c_[gx.ravel(), 25600 - gy.ravel()]
        d, k = lake.query(xy, distance_upper_bound=REACH)
        d, hit = d.reshape(size, size), np.isfinite(d).reshape(size, size)
        if not hit.any():
            continue
        level = np.where(hit, pts[np.minimum(k, len(pts) - 1), 2].reshape(size, size), 0)
        g = heights(ground, xy.clip(1, 25590)).reshape(size, size)
        img = region(x0, top)
        blue = (img[..., 2] > img[..., 0] + 7) & (img.sum(-1) > 0)
        under = hit & (g < level - 0.05) & (d < 4.5)  # a surface really lies over it
        bare = hit & blue & ~under
        if bare[MARGIN:-MARGIN, MARGIN:-MARGIN].sum() < 20:
            continue
        good = (~blue & (img.sum(-1) > 0)).astype(np.float32)
        weight = np.zeros((size, size), np.float32)
        land = np.zeros_like(img)
        for sigma in (40.0, 16.0, 6.0):  # the nearer land wins where there is some
            a = gaussian_filter(good, sigma)
            c = np.stack([gaussian_filter(img[..., q] * good, sigma) for q in range(3)], -1) / np.maximum(a, 1e-6)[..., None]
            t = np.clip(a / 0.08, 0, 1)[..., None]
            land = land * (1 - t) + c * t
            weight = np.maximum(weight, a)
        land = np.where((weight > 0.004)[..., None], land, SAND)
        beach = np.clip(1.6 - (g - level) / 0.8, 0, 1)[..., None] * 0.8
        land = land * (1 - beach) + SAND * beach
        noise = (grain[(np.arange(size) + top)[:, None] % size, (np.arange(size) + x0)[None] % size] * 4.0)[..., None]
        m = np.clip(gaussian_filter(bare.astype(np.float32), 1.5) * 1.4, 0, 1)[..., None]
        out = img + (land + noise - img) * m
        total += int(bare[EDGE + MARGIN:-EDGE - MARGIN, EDGE + MARGIN:-EDGE - MARGIN].sum())
        name = f"S_{i:03d}_{j:03d}_lco"
        names.append((name, out[MARGIN:-MARGIN, MARGIN:-MARGIN].clip(0, 255).round().astype(np.uint8)))
    print(f"{len(names)} tiles, {total} m2 of bare lake blue")
    if not write:
        return
    for name, _ in names:
        for ext in (".png", ".paa"):
            if not (backup / (name + ext)).exists():
                shutil.copy2(LAYERS / (name + ext), backup / (name + ext))
    for name, core in names:
        Image.fromarray(core).save(LAYERS / (name + ".png"))
        r = subprocess.run([str(TOOL), str(LAYERS / (name + ".png")), str(LAYERS / (name + ".paa"))], capture_output=True)
        if r.returncode:
            sys.exit(f"{name} did not convert: {r.stdout[-300:]}")
    print("converted", len(names))


if __name__ == "__main__":
    main()
