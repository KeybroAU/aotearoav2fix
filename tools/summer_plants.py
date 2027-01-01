"""Swap the autumn trees, bushes, grass and leaf litter that are left for their green summer versions.

    python summer_plants.py IN.wrp OUT.wrp [--write]

The DayZ trees on the farms, rivers and town edges are the Chernarus ones, which are orange. Livonia has most of them in
green. Every plant stays where it is. The ground materials in P:/maps/aotearoa/data/layers
used Chernarus grass and fallen beech leaves, which grow brown grass and orange ferns; they point at Livonia's instead. Without --write only the map is made and the materials are left alone. Safe to run again.
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

from wrp import World, stem

LAYERS = Path("P:/maps/aotearoa/data/layers")
OLD, NEW = "surfaces\\data\\terrain\\", "surfaces_bliss\\data\\terrain\\"
GROUND = {"cp_broadleaf_dense1_": "en_forest_con_", "cp_conifer_moss1_": "en_forest_con_", "cp_grass_tall_": "en_grass2_", "cp_grass_": "en_grass1_"}
BUSH, TREE = "dz\\plants_bliss\\bush\\", "dz\\plants_bliss\\tree\\"
GREEN = {
    "b_corylusavellana_1f": BUSH + "b_corylusheterophylla_1s_summer",  # farm hedges
    "b_crataeguslaevigata_2s": BUSH + "b_sambucusnigra_2s_summer",
    "b_rosacanina_1s": BUSH + "b_rosacanina_1s_summer",
    "b_rosacanina_2s": BUSH + "b_rosacanina_2s_summer",
    "b_prunusspinosa_1s": BUSH + "b_prunusspinosa_1s_summer",
    "b_prunusspinosa_2s": BUSH + "b_prunusspinosa_2s_summer",
    "b_sambucusnigra_1s": BUSH + "b_sambucusnigra_1s_summer",
    "b_betulahumilis_1s": BUSH + "b_betulanana_1s_summer",
    "t_populusnigra_3s": TREE + "t_populusnigra_3sb_summer",
    "t_populusalba_2s": TREE + "t_fagussylvaticae_2s_summer",
    "t_quercusrobur_3s": TREE + "t_acer_2s_summer",
    "t_salixalba_2s": TREE + "t_salixalba_2sb_summer",
    "t_salixalba_2sb": TREE + "t_salixalba_2sb_summer",
    "t_prunusdomestica_2s": TREE + "t_malusdomestica_2s_summer",
    "t_malusdomestica_2s": TREE + "t_malusdomestica_2s_summer",
    "t_malusdomestica_1s": TREE + "t_pyruscommunis_2s_summer",
    "t_pyruscommunis_2s": TREE + "t_pyruscommunis_2s_summer",
}


def main() -> None:
    w = World(sys.argv[1])
    done = Counter()
    for o in w.objs:
        to = GREEN.get(stem(o)) if "\\plants" in o["path"].lower() else None
        if to:
            done[stem(o)] += 1
            o["path"] = to + ".p3d"
    print(sum(done.values()), "plants turned green", dict(done.most_common()))
    w.save(sys.argv[2])
    changed = 0
    for f in LAYERS.glob("*.rvmat"):
        text = new = f.read_text(encoding="utf-8")
        for a, b in GROUND.items():
            new = new.replace(OLD + a, NEW + b)
        if new != text:
            changed += 1
            if "--write" in sys.argv:
                f.write_text(new, encoding="utf-8")
    print(changed, "ground materials", "changed" if "--write" in sys.argv else "to change")


if __name__ == "__main__":
    main()
