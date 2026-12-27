"""Landmark blockouts for docs/CUSTOM_MODELS.md items 7 to 11."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_models as mm

TEX = mm.TEX_DIR
TEX.mkdir(parents=True, exist_ok=True)


def save_tex(name: str, tile: float, img: Image.Image) -> None:
    img.save(TEX / f"{name}.png", optimize=True)
    mm.TEXTURES[name] = (tile, lambda: img)


def solid(name, tile, colour):
    rng = np.random.default_rng(abs(hash(name)) % 10_000)
    noise = (rng.random((512, 512)) * 18 - 9).astype(np.int16)
    arr = np.clip(np.array(colour, dtype=np.int16) + noise[..., None], 0, 255).astype(np.uint8)
    save_tex(name, tile, Image.fromarray(arr))


solid("aotearoa_grass", 4.0, (74, 112, 52))
solid("aotearoa_door_green", 1.0, (36, 110, 52))
solid("aotearoa_door_yellow", 1.0, (214, 176, 48))
solid("aotearoa_door_red", 1.0, (168, 42, 38))
solid("aotearoa_ferry_white", 4.0, (236, 236, 232))
solid("aotearoa_ferry_blue", 2.0, (20, 62, 128))
solid("aotearoa_ferry_red", 2.0, (176, 32, 40))
solid("aotearoa_hotel_cream", 2.0, (214, 196, 160))
solid("aotearoa_tower_grey", 4.0, (168, 170, 172))
solid("aotearoa_beehive", 2.0, (196, 168, 112))

# Reuse existing textures already registered by make_models.
for name in ("aotearoa_timber", "aotearoa_concrete", "aotearoa_window", "aotearoa_trim_white",
             "aotearoa_iron_roof_red", "aotearoa_iron_grey", "aotearoa_brick"):
    if name not in mm.TEXTURES:
        raise SystemExit(f"missing texture {name}")


def hobbit_hole() -> mm.Mesh:
    m = mm.Mesh("hobbit_hole")
    # Grassy mound, origin at the centre of the footprint.
    m.box(-4.0, 4.0, 0.0, 1.2, -4.0, 4.0, "aotearoa_grass", "mound", solid=False)
    m.box(-3.4, 3.4, 1.2, 2.6, -3.4, 3.4, "aotearoa_grass", "mound", solid=False)
    m.box(-2.4, 2.4, 2.6, 3.6, -2.4, 2.4, "aotearoa_grass", "mound", solid=False)
    m.box(-1.2, 1.2, 3.6, 4.1, -1.2, 1.2, "aotearoa_grass", "mound", solid=False)
    # Collision stays on the buried shell so the front room remains open.
    m.box(-4.0, 4.0, 0.0, 1.2, -4.0, -1.7, "aotearoa_grass", "mound")
    m.box(-4.0, -2.3, 0.0, 2.3, -1.7, 3.6, "aotearoa_grass", "mound")
    m.box(2.3, 4.0, 0.0, 2.3, -1.7, 3.6, "aotearoa_grass", "mound")
    # Cut a front room into the mound: floor, side walls, back wall, ceiling.
    m.box(-2.2, 2.2, 0.0, 0.12, -1.6, 3.6, "aotearoa_timber", "floor", walk=True)
    m.box(-2.2, -1.9, 0.12, 2.3, -1.6, 3.6, "aotearoa_timber", "walls")
    m.box(1.9, 2.2, 0.12, 2.3, -1.6, 3.6, "aotearoa_timber", "walls")
    m.box(-2.2, 2.2, 0.12, 2.3, -1.6, -1.3, "aotearoa_timber", "walls")
    m.box(-2.2, 2.2, 2.15, 2.3, -1.6, 3.6, "aotearoa_timber", "ceiling", solid=False)
    # Round door and two round windows on the front face.
    m.stretched([(-0.7, 0.12, 3.62), (0.7, 0.12, 3.62), (0.7, 2.05, 3.62), (-0.7, 2.05, 3.62)],
                "aotearoa_door_green", "door")
    m.stretched([(-2.05, 1.15, 3.45), (-1.25, 1.15, 3.45), (-1.25, 1.95, 3.45), (-2.05, 1.95, 3.45)],
                "aotearoa_window", "glass")
    m.stretched([(1.25, 1.15, 3.45), (2.05, 1.15, 3.45), (2.05, 1.95, 3.45), (1.25, 1.95, 3.45)],
                "aotearoa_window", "glass")
    # Chimney and a short picket fence.
    m.box(-0.25, 0.25, 4.1, 5.0, -0.25, 0.25, "aotearoa_brick", "chimney")
    for x in np.linspace(-3.6, 3.6, 10):
        m.box(float(x), float(x) + 0.08, 0.0, 0.9, 4.3, 4.38, "aotearoa_trim_white", "fence", solid=False)
    m.box(-3.6, 3.6, 0.7, 0.82, 4.28, 4.4, "aotearoa_trim_white", "fence", solid=False)
    m.box(-0.5, 0.5, 0.0, 0.9, 4.2, 4.45, "aotearoa_trim_white", "gate", solid=False)
    return m


def ferry() -> mm.Mesh:
    m = mm.Mesh("ferry")
    # 100 x 18 m hull, origin at the centre of the car deck.
    m.box(-9.0, 9.0, -2.4, 0.0, -50.0, 50.0, "aotearoa_ferry_white", "hull")
    for x0, x1 in ((-9.08, -8.92), (8.92, 9.08)):
        m.box(x0, x1, -0.55, -0.15, -50.0, 50.0, "aotearoa_ferry_blue", "stripe", solid=False)
        m.box(x0, x1, -0.15, 0.25, -50.0, 50.0, "aotearoa_ferry_red", "stripe", solid=False)
    m.box(-8.4, 8.4, 0.0, 0.15, -48.0, 46.0, "aotearoa_iron_grey", "cardeck", walk=True)
    # Stern ramp.
    m.box(-4.0, 4.0, -0.2, 0.15, 46.0, 52.0, "aotearoa_iron_grey", "ramp", walk=True)
    # Passenger deck and bridge.
    m.box(-8.0, 8.0, 4.2, 4.35, -36.0, 28.0, "aotearoa_ferry_white", "passenger", walk=True)
    m.box(-8.0, -7.7, 4.35, 7.2, -36.0, 28.0, "aotearoa_ferry_white", "walls")
    m.box(7.7, 8.0, 4.35, 7.2, -36.0, 28.0, "aotearoa_ferry_white", "walls")
    m.box(-8.0, 8.0, 4.35, 7.2, -36.0, -35.7, "aotearoa_ferry_white", "walls")
    m.box(-8.0, 8.0, 7.2, 7.4, -36.0, 28.0, "aotearoa_ferry_white", "roof")
    m.box(-4.0, 4.0, 7.4, 10.6, -8.0, 6.0, "aotearoa_ferry_white", "bridge")
    m.stretched([(-3.6, 8.2, 6.05), (3.6, 8.2, 6.05), (3.6, 10.2, 6.05), (-3.6, 10.2, 6.05)],
                "aotearoa_window", "glass")
    # Stairs from the car deck to the passenger deck.
    for i in range(8):
        y = 0.15 + i * 0.5
        m.box(6.2, 7.6, y, y + 0.12, -20.0 + i * 0.4, -19.2 + i * 0.4, "aotearoa_iron_grey", "stairs", walk=True)
    m.box(-9.0, 9.0, 0.15, 1.1, -50.0, -49.7, "aotearoa_ferry_white", "rail", solid=False)
    m.box(-9.0, 9.0, 0.15, 1.1, 49.7, 50.0, "aotearoa_ferry_white", "rail", solid=False)
    return m


def sky_tower() -> mm.Mesh:
    m = mm.Mesh("sky_tower")
    # Scaled to 120 m. Base and observation deck are enterable.
    m.box(-6.0, 6.0, 0.0, 8.0, -6.0, 6.0, "aotearoa_tower_grey", "base", solid=False)
    m.wall_x(-6.0, 6.0, 6.0, 0.4, 0.0, 8.0, "aotearoa_tower_grey", "base", openings=[(-1.6, 1.6, 0.0, 4.0)])
    m.wall_x(-6.0, 6.0, -6.0, 0.4, 0.0, 8.0, "aotearoa_tower_grey", "base")
    m.wall_z(-6.0, 6.0, -6.0, 0.4, 0.0, 8.0, "aotearoa_tower_grey", "base")
    m.wall_z(-6.0, 6.0, 6.0, 0.4, 0.0, 8.0, "aotearoa_tower_grey", "base")
    m.box(-4.5, 4.5, 0.0, 0.15, -4.5, 4.5, "aotearoa_concrete", "floor", walk=True)
    m.stretched([(-1.6, 0.0, 6.05), (1.6, 0.0, 6.05), (1.6, 4.0, 6.05), (-1.6, 4.0, 6.05)],
                "aotearoa_window", "door")
    m.box(-2.2, 2.2, 8.0, 96.0, -2.2, 2.2, "aotearoa_tower_grey", "shaft")
    # Three pods.
    for y0, rad in ((78.0, 7.5), (88.0, 9.0), (98.0, 7.0)):
        m.box(-rad, rad, y0, y0 + 6.0, -rad, rad, "aotearoa_tower_grey", "pod")
    m.box(-7.5, 7.5, 88.0, 88.15, -7.5, 7.5, "aotearoa_concrete", "deck", walk=True)
    m.box(-1.2, 1.2, 8.0, 88.0, -1.2, 1.2, "aotearoa_iron_grey", "shaftcore", solid=False)
    for i in range(40):
        y = 8.2 + i * 2.0
        m.box(-0.4, 0.4, y, y + 0.08, 1.3, 1.7, "aotearoa_iron_grey", "ladder", solid=False)
    m.box(-0.35, 0.35, 104.0, 120.0, -0.35, 0.35, "aotearoa_iron_grey", "mast")
    return m


def beehive() -> mm.Mesh:
    m = mm.Mesh("beehive")
    m.box(-12.0, 12.0, 0.0, 1.2, -12.0, 12.0, "aotearoa_concrete", "plinth", walk=True)
    radii = [11.0, 10.2, 9.3, 8.3, 7.2, 6.0, 4.7, 3.3]
    for i, rad in enumerate(radii):
        y0 = 1.2 + i * 2.8
        # Ground and first floors stay hollow so players can walk in.
        m.box(-rad, rad, y0, y0 + 2.8, -rad, rad, "aotearoa_beehive", "tiers", solid=i >= 2)
    m.wall_x(-11.0, 11.0, 11.0, 0.4, 1.2, 6.8, "aotearoa_beehive", "walls", openings=[(-1.4, 1.4, 1.2, 3.6)])
    m.wall_x(-10.2, 10.2, -10.2, 0.4, 1.2, 6.8, "aotearoa_beehive", "walls")
    m.wall_z(-11.0, 11.0, -11.0, 0.4, 1.2, 6.8, "aotearoa_beehive", "walls")
    m.wall_z(-10.2, 10.2, 10.2, 0.4, 1.2, 6.8, "aotearoa_beehive", "walls")
    # Enterable ground and first floors.
    m.box(-6.0, 6.0, 1.2, 1.35, -6.0, 6.0, "aotearoa_timber", "floor", walk=True)
    m.box(-5.0, 5.0, 4.0, 4.15, -5.0, 5.0, "aotearoa_timber", "floor", walk=True)
    m.box(-1.4, 1.4, 1.2, 3.6, 10.6, 11.1, "aotearoa_window", "door", solid=False)
    for i in range(6):
        y = 1.35 + i * 0.45
        m.box(4.2, 5.4, y, y + 0.1, -1.0 + i * 0.35, -0.3 + i * 0.35, "aotearoa_timber", "stairs", walk=True)
    return m


def chateau() -> mm.Mesh:
    m = mm.Mesh("chateau")
    # 50 x 18 m, three storeys, red roof, central portico. Front faces +z.
    m.box(-25.0, 25.0, 0.0, 0.2, -9.0, 9.0, "aotearoa_concrete", "floor", walk=True)
    m.wall_x(-25.0, 25.0, 9.0, 0.4, 0.2, 10.4, "aotearoa_hotel_cream", "walls",
             openings=[(-1.6, 1.6, 0.2, 3.2), (-18.0, -14.0, 1.2, 3.4), (-10.0, -6.0, 1.2, 3.4),
                       (6.0, 10.0, 1.2, 3.4), (14.0, 18.0, 1.2, 3.4),
                       (-18.0, -14.0, 4.6, 6.8), (-10.0, -6.0, 4.6, 6.8), (6.0, 10.0, 4.6, 6.8),
                       (14.0, 18.0, 4.6, 6.8), (-18.0, -14.0, 7.8, 9.8), (14.0, 18.0, 7.8, 9.8)])
    m.wall_x(-25.0, 25.0, -9.0, 0.4, 0.2, 10.4, "aotearoa_hotel_cream", "walls",
             openings=[(-2.0, 2.0, 0.2, 2.6)])
    m.wall_z(-9.0, 9.0, -25.0, 0.4, 0.2, 10.4, "aotearoa_hotel_cream", "walls")
    m.wall_z(-9.0, 9.0, 25.0, 0.4, 0.2, 10.4, "aotearoa_hotel_cream", "walls")
    m.box(-25.0, 25.0, 3.6, 3.8, -9.0, 9.0, "aotearoa_timber", "floor", walk=True)
    m.box(-25.0, 25.0, 7.0, 7.2, -9.0, 9.0, "aotearoa_timber", "floor", walk=True)
    m.gable_roof(50.0, 18.0, 10.4, 13.6, 0.6, 0.18, "aotearoa_iron_roof_red", "aotearoa_hotel_cream")
    # Portico.
    for x in (-3.2, 3.2):
        m.box(x - 0.25, x + 0.25, 0.2, 4.2, 9.0, 9.5, "aotearoa_trim_white", "portico")
    m.box(-4.0, 4.0, 4.2, 4.5, 8.6, 11.2, "aotearoa_trim_white", "portico")
    m.box(-3.6, 3.6, 0.2, 0.35, 9.0, 11.0, "aotearoa_concrete", "steps", walk=True)
    return m


def main() -> None:
    models = {
        "hobbit_hole": hobbit_hole,
        "ferry": ferry,
        "sky_tower": sky_tower,
        "beehive": beehive,
        "chateau": chateau,
    }
    for name, make in models.items():
        mesh = make()
        mesh.write()
        mm.render(mesh, mm.MAP_DIR / "preview" / f"models_{name}.png")
        print(f"{name}: {mesh.tris()} triangles, {len(mesh.components)} components, {len(mesh.roadway)} roadway")


if __name__ == "__main__":
    main()
