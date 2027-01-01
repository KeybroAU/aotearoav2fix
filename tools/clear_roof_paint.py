"""Take the painted roofs off the ground picture.

    python clear_roof_paint.py BACKUP_DIR            say what would change
    python clear_roof_paint.py BACKUP_DIR --write    change the tiles in P:/maps/aotearoa/data/layers

build_satellite.py drew every building as a red, blue or grey block. Many buildings have moved since, and the real ones are
smaller than the blocks, so the paint showed beside them. The blocks become the colour of the ground around them. Tiles are
always painted from the copy in BACKUP_DIR, so running again gives the same result. Start a new BACKUP_DIR for each job.
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, gaussian_filter
from scipy.spatial import cKDTree

import generate_terrain as g
import pois  # noqa: F401  (adds its building footprints)
import towns as towns_mod
from highways import lines, resample
from repaint_ground import EDGE, LAYERS, MARGIN, STEP, TILE, TOOL
from smooth_roads import ROOT


def blocks() -> list[np.ndarray]:
    """Corners of every painted block, the way build_satellite.py drew them."""
    out = []
    for name in ("towns_spawner.json", "pois_spawner.json"):
        for o in json.loads((g.SOURCE_DIR / "objects" / name).read_text())["Objects"]:
            w, l = towns_mod.FOOTPRINTS.get(o["name"], (10, 12))
            a = math.radians(o["ypr"][0])
            out.append(np.array([(o["pos"][0] + x * math.cos(a) + y * math.sin(a), 25600 - (o["pos"][2] - x * math.sin(a) + y * math.cos(a)))
                                 for x, y in ((-w / 2, -l / 2), (w / 2, -l / 2), (w / 2, l / 2), (-w / 2, l / 2))]))
    return out


def main() -> None:
    backup, write = Path(sys.argv[1]), "--write" in sys.argv
    backup.mkdir(parents=True, exist_ok=True)
    shapes = blocks()
    mid = np.array([s.mean(0) for s in shapes])
    net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))
    road = cKDTree(np.vstack([resample(np.array([a[:2] for a in q["points"]], float)) for q in net["roads"]] + [c["p"] for c in lines(net)]))
    tiles = set()
    for d in (-EDGE - 30, 0, EDGE + 30):
        for e in (-EDGE - 30, 0, EDGE + 30):
            tiles |= set(zip(((mid[:, 0] + d) // STEP).astype(int).clip(0, 63).tolist(), ((mid[:, 1] + e) // STEP).astype(int).clip(0, 63).tolist()))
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

    def paint(tile):
        i, j = tile
        x0, top = i * STEP - EDGE - MARGIN, j * STEP - EDGE - MARGIN
        im = Image.new("L", (size, size))
        draw = ImageDraw.Draw(im)
        for s in shapes:
            if -40 < s[0, 0] - x0 < size + 40 and -40 < s[0, 1] - top < size + 40:
                draw.polygon([tuple(p) for p in s - (x0, top)], fill=255)
        roof = binary_dilation(np.asarray(im) > 0, iterations=2)
        if not roof[MARGIN:-MARGIN, MARGIN:-MARGIN].any():
            return None
        gx, gy = np.meshgrid(np.arange(size) + x0 + 0.5, np.arange(size) + top + 0.5)
        d = road.query(np.c_[gx.ravel(), 25600 - gy.ravel()], distance_upper_bound=12)[0].reshape(size, size)
        roof &= d > 3.5
        img = region(x0, top)
        blue = img[..., 2] > img[..., 0] + 6
        good = (~roof & (d > 5) & ~blue & (img.sum(-1) > 0)).astype(np.float32)
        land = img.copy()
        for sigma in (30.0, 12.0, 4.0):  # the nearer ground wins where there is some
            a = gaussian_filter(good, sigma)
            c = np.stack([gaussian_filter(img[..., k] * good, sigma) for k in range(3)], -1) / np.maximum(a, 1e-6)[..., None]
            t = np.clip(a / 0.08, 0, 1)[..., None]
            land = land * (1 - t) + c * t
        noise = (grain[(np.arange(size) + top)[:, None] % size, (np.arange(size) + x0)[None] % size] * 4.0)[..., None]
        m = np.clip(gaussian_filter(roof.astype(np.float32), 0.8) * 1.5, 0, 1)[..., None]
        out = img + (land + noise - img) * m
        return f"S_{i:03d}_{j:03d}_lco", out[MARGIN:-MARGIN, MARGIN:-MARGIN].clip(0, 255).round().astype(np.uint8)

    with ThreadPoolExecutor(12) as pool:
        done = [r for r in pool.map(paint, sorted(tiles)) if r]
        print(len(shapes), "painted blocks on", len(done), "tiles")
        if not write:
            return
        for name, _ in done:
            for ext in (".png", ".paa"):
                if not (backup / (name + ext)).exists():
                    shutil.copy2(LAYERS / (name + ext), backup / (name + ext))

        def convert(item):
            name, core = item
            Image.fromarray(core).save(LAYERS / (name + ".png"))
            return name, subprocess.run([str(TOOL), str(LAYERS / (name + ".png")), str(LAYERS / (name + ".paa"))], capture_output=True).returncode

        bad = [n for n, code in pool.map(convert, done) if code]
    if bad:
        sys.exit(f"did not convert: {bad}")
    print("converted", len(done))


if __name__ == "__main__":
    main()
