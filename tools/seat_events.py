"""Set the plane crash debris and the food stash pieces on the ground of the current world.

    python seat_events.py [IN.wrp]

Their heights were saved when the events were made, and the ground has been changed in places since.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from food_stashes import LIFT
from wrp import CELL, World

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "mission" / "dayzOffline.aotearoa" / "aotearoa"


def main() -> None:
    w = World(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "world" / "aotearoa.wrp")

    def ground(x: float, z: float) -> float:
        i, j = int(x / CELL), int(z / CELL)
        u, v = x / CELL - i, z / CELL - j
        a, b, c, d = (float(w.h[j + q, i + p]) for q in (0, 1) for p in (0, 1))
        return a + (b - a) * u + (c - a) * v if u + v <= 1 else d + (c - d) * (1 - u) + (b - d) * (1 - v)

    moved, worst = 0, 0.0
    path = DATA / "dynamic_events.json"
    events = json.loads(path.read_text(encoding="utf-8"))
    for event in events["events"]:
        if event["kind"] != "planecrash":
            continue
        for o in (o for s in event["sites"] for o in s["objects"] if "C130J" not in o["cls"]):
            y = round(ground(o["x"], o["z"]) + LIFT.get(o["cls"], 0.0), 2)
            if abs(y - o["y"]) > 0.05:
                moved, worst, o["y"] = moved + 1, max(worst, abs(y - o["y"])), y
    path.write_text(json.dumps(events, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"plane crashes: {moved} pieces moved, up to {worst:.2f} m")

    moved, worst = 0, 0.0
    path = DATA / "foodstash_spawner.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for o in data["Objects"]:
        y = round(ground(o["pos"][0], o["pos"][2]) + LIFT.get(o["name"], 0.0), 3)
        if abs(y - o["pos"][1]) > 0.05:
            moved, worst, o["pos"][1] = moved + 1, max(worst, abs(y - o["pos"][1])), y
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"food stashes: {moved} pieces moved, up to {worst:.2f} m")


if __name__ == "__main__":
    main()
