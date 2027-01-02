"""Write data/fences.txt, the fences, railings and short track pieces that scripts/5_Mission/AotearoaFences.c draws.

    python list_fences.py [file.wrp]

Run after anything that moves a fence or the ground under one. M lines name the models, a C line opens a 100 m square, and
each F line is one panel: model number, x, height, z, yaw, pitch, roll.
"""
from __future__ import annotations

import math
import sys
from collections import defaultdict

from place_nz_models import WRP
from smooth_roads import ROOT
from wrp import World, stem

DRAWN = ("wall_wood2_5_nolc", "wall_woodf_5", "wall_railing_1", "rail_tracke_8", "rail_tracke_4",
         "wall_indfnc_9", "wall_indfnc_3_d", "wall_indfnc_pole",
         "nz_servo_sign", "nz_servo_sign_kp", "nz_servo_sign_zed", "nz_servo_sign_puk", "nz_servo_skip", "nz_mine_wheel")


def main() -> None:
    w = World(next((a for a in sys.argv[1:] if a.endswith(".wrp")), WRP))
    models: list[str] = []
    cells = defaultdict(list)
    for o in w.objs:
        if stem(o) not in DRAWN:
            continue
        if o["path"] not in models:
            models.append(o["path"])
        m = o["m"]
        pitch = -math.asin(max(-1.0, min(1.0, m[7])))    # the game counts nose down as positive
        roll = -math.asin(max(-1.0, min(1.0, m[1] / max(math.cos(pitch), 0.1))))
        yaw = math.degrees(math.atan2(m[6], m[8]))
        cells[int(m[9] // 100) * 1000 + int(m[11] // 100)].append(
            f"F {models.index(o['path'])} {m[9]:.2f} {m[10]:.2f} {m[11]:.2f} {yaw:.1f} {math.degrees(pitch):.1f} {math.degrees(roll):.1f}")
    out = ["M " + p.replace("\\", "/") for p in models]
    for c in sorted(cells):
        out += [f"C {c}"] + cells[c]
    (ROOT / "data" / "fences.txt").write_text("\n".join(out) + "\n", encoding="ascii", newline="\n")
    print(sum(map(len, cells.values())), "panels in", len(cells), "squares,", len(models), "models")


if __name__ == "__main__":
    main()
