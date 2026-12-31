"""Repaint the ground where the highways moved: old road paint beside the new line, and raised shore still coloured as sea.

    python repaint_ground.py BEFORE.wrp AFTER.wrp BACKUP_DIR            say what would change
    python repaint_ground.py BEFORE.wrp AFTER.wrp BACKUP_DIR --write    change the tiles in P:/maps/aotearoa/data/layers

The ground picture is cut into 64 x 64 tiles of 512 pixels, 1 m each, that overlap by 112. Every tile is copied to
BACKUP_DIR before it first changes, and always painted from that copy, so running again gives the same result.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

from highways import lines, rail_plan, resample
from smooth_roads import ROOT, heights
from wrp import World, stem

LAYERS = Path("P:/maps/aotearoa/data/layers")
TOOL = Path("C:/Program Files (x86)/Steam/steamapps/common/DayZ Tools/Bin/ImageToPAA/ImageToPAA.exe")
TILE, STEP, EDGE, MARGIN = 512, 400, 56, 48
BED = np.array([84.0, 68.0, 60.0])     # brown ballast under the railway
SAND = np.array([172.0, 158.0, 124.0])


def main() -> None:
    before, after, backup = World(sys.argv[1]).h.astype(np.float64), World(sys.argv[2]).h.astype(np.float64), Path(sys.argv[3])
    write = "--write" in sys.argv
    if write:
        backup.mkdir(parents=True, exist_ok=True)
    net = json.loads((ROOT / "source" / "roads.json").read_text(encoding="utf-8"))
    old = np.vstack([resample(np.array([a[:2] for a in q["points"]], float)) for q in net["roads"] if q["kind"] == "highway"])
    new = np.vstack([c["p"] for c in lines(net)])
    rail = np.vstack([p for p, _ in rail_plan(net)])
    old_rail = np.vstack([resample(np.array([a[:2] for a in q["points"]], float)) for q in net["rails"]])
    after_objs = World(sys.argv[2]).objs
    water = np.array([(o["m"][9], o["m"][11]) for o in after_objs if "water" in stem(o)] or [(-9e3, -9e3)])
    side = [(np.array([a[:2] for a in q["points"]], float), net["kinds"][q["kind"]]["width"] / 2) for q in net["roads"] if q["kind"] != "highway"]
    side_p = np.vstack([resample(p) for p, _ in side])
    t_old, t_new, t_rail, t_side, t_was, t_water = map(cKDTree, (old, new, rail, side_p, old_rail, water))

    # tiles worth a look
    hot = np.vstack([old[t_new.query(old)[0] > 2.0], new, rail, old_rail])
    grid = np.argwhere(np.abs(after - before) > 0.12)[:, ::-1] * 6.25
    hot = np.vstack([hot, grid[np.minimum(t_new.query(grid)[0], t_rail.query(grid)[0]) < 40]])
    tiles = set()
    for d in (-EDGE, 0, EDGE):
        for e in (-EDGE, 0, EDGE):
            i, j = np.floor((hot[:, 0] + d) / STEP).astype(int), np.floor((25600 - hot[:, 1] + e) / STEP).astype(int)
            tiles |= set(zip(i.clip(0, 63).tolist(), j.clip(0, 63).tolist()))

    @lru_cache(maxsize=60)
    def picture(i: int, j: int):
        name = f"S_{i:03d}_{j:03d}_lco.png"
        f = backup / name if (backup / name).exists() else LAYERS / name
        return np.asarray(Image.open(f).convert("RGB")) if f.exists() else None

    def region(x0: int, top: int, size: int) -> np.ndarray:
        """Pixels from x0 eastwards and from top southwards, taken from the middle of each tile."""
        out = np.zeros((size, size, 3), np.float32)
        for i in range(max(0, x0 // STEP), min(63, (x0 + size) // STEP) + 1):
            for j in range(max(0, top // STEP), min(63, (top + size) // STEP) + 1):
                im = picture(i, j)
                if im is None:
                    continue
                gx, gy = i * STEP, j * STEP
                a0, a1, b0, b1 = max(gx, x0), min(gx + STEP, x0 + size), max(gy, top), min(gy + STEP, top + size)
                if a0 < a1 and b0 < b1:
                    out[b0 - top:b1 - top, a0 - x0:a1 - x0] = im[b0 - gy + EDGE:b1 - gy + EDGE, a0 - gx + EDGE:a1 - gx + EDGE]
        # past the edge of the map there is nothing to blend with
        return out

    def fill(img: np.ndarray, good: np.ndarray, sigma: float) -> tuple[np.ndarray, np.ndarray]:
        w = gaussian_filter(good.astype(np.float32), sigma)
        c = np.stack([gaussian_filter(img[..., k] * good, sigma) for k in range(3)], -1)
        return c / np.maximum(w, 1e-6)[..., None], w

    rng = np.random.default_rng(5)
    grain = rng.normal(0, 1, (TILE + 2 * MARGIN,) * 2).astype(np.float32)
    changed, strip, shore, names = 0, 0, 0, []
    size = TILE + 2 * MARGIN
    for i, j in sorted(tiles):
        x0, top = i * STEP - EDGE - MARGIN, j * STEP - EDGE - MARGIN
        gx, gy = np.meshgrid(np.arange(size) + x0 + 0.5, np.arange(size) + top + 0.5)
        xy = np.c_[gx.ravel(), 25600 - gy.ravel()]
        far = lambda t: t.query(xy, distance_upper_bound=60)[0].reshape(size, size)
        d_old, d_new, d_rail, d_side, d_was = far(t_old), far(t_new), far(t_rail), far(t_side), far(t_was)
        d_water = t_water.query(xy, distance_upper_bound=90)[0].reshape(size, size)
        inside = xy.clip(1, 25590)
        ha, hb = heights(after, inside).reshape(size, size), heights(before, inside).reshape(size, size)
        img = region(x0, top, size)
        painted = (d_old < 7.0) | (d_new < 7.0) | (d_side < 5.0) | (d_rail < 4.5) | (d_was < 5.0)
        ghost = (d_old < 7.0) & (d_new > 4.6) & (d_side > 4.5) & (d_rail > 4.0)
        ghost |= (d_was < 4.5) & (d_rail > 2.2) & (d_new > 4.6) & (d_side > 4.0) & (d_old > 6.0)
        track = (d_rail < 2.0) & (d_was > 1.5) & (d_new > 4.6) & (d_side > 3.5)
        wet = (ha > 0.45) & (np.minimum(d_new, d_rail) < 45) & ((ha - hb > 0.12) | (np.minimum(d_new, d_rail) < 16)) & (img[..., 2] > img[..., 0] + 6) & (ha < 9) & (hb < 1.6)
        near = np.minimum(d_new, d_rail)
        wet |= (ha > 1.2) & (ha < 30) & (near < 55) & (d_water > 80) & (img[..., 2] > img[..., 0] + 25)  # sea colour well above the sea
        if not (ghost | wet | track)[MARGIN:-MARGIN, MARGIN:-MARGIN].any():
            continue
        blue = img[..., 2] > img[..., 0] + 6
        land, w1 = fill(img, ~painted & ~(blue & ((hb < 1.6) | wet)) & (img.sum(-1) > 0), 7.0)
        wide, w2 = fill(img, ~painted & ~blue & (hb > 0.7) & (hb < 4) & (img.sum(-1) > 0), 14.0)
        dry = np.where((w2 > 0.004)[..., None], wide, SAND)
        land = np.where((w1 > 0.01)[..., None], land, dry)
        noise = (grain[(np.arange(size) + top)[:, None] % size, (np.arange(size) + x0)[None] % size] * 4.0)[..., None]
        m1 = gaussian_filter(ghost.astype(np.float32), 0.8)[..., None]
        m2 = gaussian_filter(wet.astype(np.float32), 1.2)[..., None]
        out = img + (land + noise - img) * np.clip(m1 * 1.3, 0, 1)
        out = out + (dry + noise - out) * np.clip(m2 * 1.3, 0, 1)
        m3 = gaussian_filter(track.astype(np.float32), 0.8)[..., None]
        out = out + (BED + noise - out) * np.clip(m3 * 1.2, 0, 0.9)
        strip += int(ghost[EDGE + MARGIN:-EDGE - MARGIN, EDGE + MARGIN:-EDGE - MARGIN].sum())
        shore += int(wet[EDGE + MARGIN:-EDGE - MARGIN, EDGE + MARGIN:-EDGE - MARGIN].sum())
        changed += 1
        name = f"S_{i:03d}_{j:03d}_lco"
        core = out[MARGIN:-MARGIN, MARGIN:-MARGIN].clip(0, 255).round().astype(np.uint8)
        if write:
            for ext in (".png", ".paa"):
                if not (backup / (name + ext)).exists():
                    shutil.copy2(LAYERS / (name + ext), backup / (name + ext))
            Image.fromarray(core).save(LAYERS / (name + ".png"))
            names.append(name)
    print(f"{changed} tiles, {strip} m2 of old road paint and {shore} m2 of sea colour")
    if write:
        for n in names:
            r = subprocess.run([str(TOOL), str(LAYERS / (n + ".png")), str(LAYERS / (n + ".paa"))], capture_output=True)
            if r.returncode:
                sys.exit(f"{n} did not convert: {r.stdout[-300:]}")
        print("converted", len(names))


if __name__ == "__main__":
    main()
