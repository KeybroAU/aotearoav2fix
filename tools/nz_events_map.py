"""Draw the New Zealand event sites on a plain map. Used by nz_events.py --map."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import generate_terrain as g
import nz_events as ev

INK = {"milktanker": "#ffffff", "logging": "#8b5a2b", "stocktruck": "#ffe08a", "roadworks": "#ff7a00", "boozebus": "#2f6bff", "gangrun": "#111111",
       "burnouts": "#e0218a", "freedomcampers": "#00b8a9", "civildefence": "#8bd450", "hunterscamp": "#1f5d2b", "pauapoachers": "#7a4fd0", "rescueheli": "#e02b20"}


def draw(data: dict, out: Path, size: int = 2200) -> None:
    land = ev.Land()
    h = np.asarray(Image.fromarray(land.ground.h).resize((size, size), Image.BILINEAR))
    dy, dx = np.gradient(h, g.SIZE_M / size)
    light = np.clip(0.86 - 0.9 * (dx + dy), 0.55, 1.1)[..., None]
    high = np.clip(h / 330, 0, 1)[..., None]
    rgb = (np.array([176, 196, 150]) * (1 - high) + np.array([205, 196, 176]) * high) * light
    rgb[h <= 0] = (160, 190, 208)
    im = Image.new("RGB", (size + 620, size), "#f4f2ec")
    im.paste(Image.fromarray(rgb.clip(0, 255).astype(np.uint8)))
    d, k = ImageDraw.Draw(im), size / g.SIZE_M
    big, small = (ImageFont.truetype(str(Path(__file__).parent / "fonts" / "DejaVuSans.ttf"), n) for n in (27, 21))
    for _, p in land.ways:
        d.line([(x * k, size - y * k) for x, y in p[::8]], fill="#8a8378", width=3)
    for name, (x, y, _) in land.towns.items():
        if name in ("Auckland", "Wellington", "Christchurch", "Hamilton", "Tauranga", "Dunedin", "Napier", "Nelson", "Rotorua", "Invercargill", "Queenstown",
                    "Gisborne", "New Plymouth", "Whangārei", "Kaitāia", "Greymouth", "Blenheim", "Timaru", "Taupō", "Te Anau"):
            d.text((x * k + 9, size - y * k - 13), name, font=small, fill="#33302a", stroke_width=3, stroke_fill="#f4f2ec")
    y = 40
    d.text((size + 30, y), "Possible spots, and how many", font=big, fill="#222222")
    d.text((size + 30, y + 34), "run at once on the server", font=big, fill="#222222")
    for n, kind in enumerate(data["kinds"]):
        ink, top = INK[kind["kind"]], y + 105 + n * 74
        for s in kind["sites"]:
            x, z = s["x"] * k, size - s["z"] * k
            d.ellipse([x - 8, z - 8, x + 8, z + 8], fill=ink, outline="#222222" if ink != "#111111" else "#ffffff", width=2)
        d.ellipse([size + 30, top, size + 54, top + 24], fill=ink, outline="#222222", width=2)
        d.text((size + 68, top - 10), kind["label"], font=big, fill="#222222")
        d.text((size + 68, top + 24), f"{kind['active']} of {len(kind['sites'])}, for about {kind['minutes']} minutes", font=small, fill="#5d584e")
    im.save(out, quality=90)
