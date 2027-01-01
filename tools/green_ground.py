"""Bring the greens of the ground picture into the range of DayZ's own maps.

    python green_ground.py BACKUP_DIR            counts what would change
    python green_ground.py BACKUP_DIR --write    repaints the tiles in P:/maps/aotearoa/data/layers

Grass on the map was bluer and about twice as bright as on Livonia and Chernarus, so it looked mint green in game,
most of all in the towns. Only green ground changes: sand, tar, rock, snow and water keep their colours, and the change
fades out towards them. Every tile is copied to BACKUP_DIR first and always painted from that copy, so running again
gives the same result.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from repaint_ground import LAYERS, TOOL


def ramp(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def greener(a: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The picture with its greens corrected, and how much of the change each pixel took."""
    a = a.astype(np.float32)
    r, g, b = a[..., 0], np.maximum(a[..., 1], 1), a[..., 2]
    rg, bg = r / g, b / g
    take = ramp(2 - rg - bg, 0.10, 0.22) * (1 - ramp(rg, 0.97, 1.04)) * (1 - ramp(bg, 0.90, 1.0)) * ramp(g, 15, 35)
    light = np.minimum(0.66 * g + 12, g)
    new = np.stack([light * np.clip(0.73 + (rg - 0.60) * 0.45, 0.66, 1.0), light, light * np.clip(0.36 + (bg - 0.44) * 0.42, 0.30, 0.56)], -1)
    return (a + (new - a) * take[..., None]).round().clip(0, 255).astype(np.uint8), take


def main() -> None:
    backup, write = Path(sys.argv[1]), "--write" in sys.argv
    backup.mkdir(parents=True, exist_ok=True)

    def one(png: Path) -> float:
        kept = backup / png.name
        if write and not kept.exists():
            shutil.copy2(png.with_suffix(".paa"), backup / (png.stem + ".paa"))
            shutil.copy2(png, kept)
        with Image.open(kept if kept.exists() else png) as im:
            new, take = greener(np.asarray(im.convert("RGB")))
        if write and take.max() > 0.02:
            Image.fromarray(new).save(png)
            subprocess.run([str(TOOL), str(png), str(png.with_suffix(".paa"))], check=True, capture_output=True)
        return float((take > 0.5).mean())

    with ThreadPoolExecutor(16) as pool:
        share = list(pool.map(one, sorted(LAYERS.glob("S_*_lco.png"))))
    print(f"{len(share)} tiles, {sum(s > 0 for s in share)} with green ground, {np.mean(share):.0%} of the picture")


if __name__ == "__main__":
    main()
