"""Move the ground materials to the terrain shader DayZ's own maps use, and take the shine off the green grounds.

    python modern_ground.py                   rewrites the materials in P:/maps/aotearoa/data/layers

The map tool writes the older Terrain1 to Terrain15 shaders. On ground that blends several materials those can draw the
wrong one, such as a strip of fallen yellow leaves through green bush. Chernarus and Livonia use TerrainX, which has a
fixed place for each of six materials. The Livonia grass textures also shine white here, so the map's own copies from
make_ground_textures.py take their place. Materials already rewritten are left alone, so it is safe to run again.
"""
from __future__ import annotations

import re
from pathlib import Path

LAYERS = Path("P:/maps/aotearoa/data/layers")
PLAIN = "#(rgb,1,1,1)color(0.5,0.5,0.5,1,cdt)"


def modern(stem: str, text: str) -> str:
    text = re.sub(r"dz\\surfaces_bliss\\data\\terrain\\(en_(?:grass1|grass2|forest_con)_ca\.paa)", r"maps\\aotearoa\\data\\ground\\\1", text)
    if 'PixelShaderID="TerrainX"' in text:
        return text
    slots = [k != "N" for k in re.sub(r"_(paved|verge)$", "", stem).split("_")[2:]]
    stages = {int(n): t for n, t in re.findall(r'class Stage(\d+)\s*\{\s*texture="([^"]*)"', text)}
    if len(stages) != 2 + 3 * sum(slots) or not any(slots):
        raise SystemExit(f"{stem}: {len(stages)} stages for {sum(slots)} materials")
    out = [text[: text.index("PixelShaderID")] + 'PixelShaderID="TerrainX";\nVertexShaderID="Terrain";']
    out.append(f'class Stage2\n{{\n\ttexture="{PLAIN}";\n\ttexGen=0;\n}};')
    used = 0
    for slot in range(6):
        pair = ("", "")
        if slot < len(slots) and slots[slot]:
            pair = stages[3 + 3 * used], stages[4 + 3 * used]
            if "_nopx" not in pair[0] or "_ca" not in pair[1]:
                raise SystemExit(f"{stem}: unexpected textures {pair}")
            used += 1
        for side, tex in enumerate(pair):
            out.append(f'class Stage{3 + 2 * slot + side}\n{{\n\ttexture="{tex}";\n\ttexGen={side + 1 if tex else 0};\n}};')
    return "\n".join(out) + "\n"


def main() -> None:
    new = {}
    for f in sorted(LAYERS.glob("P_*.rvmat")):
        old = f.read_text()
        if (text := modern(f.stem, old)) != old:
            new[f] = text
    for f, text in new.items():
        f.write_text(text)
    print(f"{len(new)} ground materials rewritten")


if __name__ == "__main__":
    main()
