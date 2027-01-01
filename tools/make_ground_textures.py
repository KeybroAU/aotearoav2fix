"""Draw the map's own grass and bush floor textures.

    python make_ground_textures.py            writes data/ground/en_grass1_ca.paa, en_grass2_ca.paa and en_forest_con_ca.paa

The game picks the plants that grow on a piece of ground by the name of its texture, so these keep the names of Livonia's
summer grounds and grow the same green grass and ferns. Livonia's own textures shine white on this map, because the older
terrain shader it uses reads their alpha channel as gloss. These have almost none.
"""
from __future__ import annotations

import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from repaint_ground import TOOL
from smooth_roads import ROOT

SIZE = 1024
OUT = ROOT / "data" / "ground"
KINDS = {  # darkest and lightest blade, how many blades, how long, bare earth
    "en_grass1": ((22, 32, 10), (78, 88, 40), 60000, 26, 0.10),
    "en_grass2": ((28, 32, 12), (96, 92, 48), 52000, 34, 0.16),
    "en_forest_con": ((18, 24, 10), (62, 70, 34), 46000, 14, 0.34),
}


def cloud(rng: np.random.Generator, cells: int) -> np.ndarray:
    """Soft noise from 0 to 1 that repeats at the edges."""
    f = np.fft.fft2(rng.normal(size=(SIZE, SIZE)))
    k = np.hypot(*np.meshgrid(np.fft.fftfreq(SIZE) * SIZE, np.fft.fftfreq(SIZE) * SIZE))
    n = np.fft.ifft2(f * np.exp(-(k / cells) ** 2)).real
    return (n - n.min()) / np.ptp(n)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (dark, light, blades, long, bare) in KINDS.items():
        rng = np.random.default_rng(len(name) * 31)
        soft, fine = cloud(rng, 7), cloud(rng, 60)
        earth = np.array([46, 38, 24]) * (0.6 + 0.7 * fine[..., None])
        im = Image.fromarray(earth.clip(0, 255).astype(np.uint8))
        draw = ImageDraw.Draw(im)
        for x, y, a, l, t in zip(rng.uniform(0, SIZE, blades), rng.uniform(0, SIZE, blades), rng.uniform(0, 6.283, blades), rng.uniform(0.4, 1, blades) * long, rng.uniform(0, 1, blades)):
            if soft[int(y), int(x)] < bare + 0.25 * t:
                continue
            c = tuple(int(d + (e - d) * (0.25 * soft[int(y), int(x)] + 0.75 * t ** 1.6)) for d, e in zip(dark, light))
            for ox in (-SIZE, 0, SIZE):
                for oy in (-SIZE, 0, SIZE):
                    if -40 < x + ox < SIZE + 40 and -40 < y + oy < SIZE + 40:
                        draw.line((x + ox, y + oy, x + ox + l * np.cos(a), y + oy + l * np.sin(a)), fill=c, width=1 + (t > 0.7))
        im = im.filter(ImageFilter.GaussianBlur(0.6))
        im.putalpha(2)
        png = OUT / f"{name}_ca.png"
        im.save(png)
        subprocess.run([str(TOOL), str(png), str(png.with_suffix(".paa"))], check=True, capture_output=True)
        print(name, im.resize((1, 1), Image.BOX).getpixel((0, 0)), png.with_suffix(".paa").stat().st_size)


if __name__ == "__main__":
    main()
