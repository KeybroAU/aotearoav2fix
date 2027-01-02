# Handover: base fences and lived-in dressing, 3 January 2027

Grok Build, 12:03 am Australia/Brisbane. Live Workshop map 0.6.23 and the hosted server were not changed. DayZ was not started, stopped or closed.

## Why this work

Harri asked at 11:45 pm on 2 January for more filler: fences in towns, guard rails, deadfall and beach rocks. That first pass scattered pieces. At 11:53 pm he said it had to look like other DayZ maps, with military bases fenced and sandbags in place.

## What other maps do

Chernarus `P:\DZ\worlds\chernarusplus\world\chernarusplus.wrp` and Livonia `P:\DZ\worlds\enoch\world\enoch.wrp` were read with bisbox. The Aotearoa reader `tools/wrp.py` cannot open those OPRW files.

At Tisy on Chernarus the perimeter is `wall_indfnc_9`, with `wall_indfnc_3` and damaged 3 m panels filling the run, and poles at the ends. Nearest fence gap there is about 5.5 m. H-barriers sit in rows inside the fence, about 5.5 m apart for `hbarrier_6m`. Sandbags sit at the guard towers and the gate, not along the fence. Livonia uses the same pattern with `wall_indfnc2_*` and `roadblock_bags_*`.

Chernarus lifts, measured against the ground: industrial fence about 0.55 m, pole about 0.75 m, `hbarrier_6m` about 0.60 m, `hbarrier_4m` about 0.45 m, `hbarrier_1m` about 0.55 m, `roadblock_bags_long` about 0.05 m. Those lifts are in `LIFT` in `tools/fill_lived.py`.

## What is on the map now

`tools/fill_lived.py` strips ids `0x30000000` to `0x38000000`, then writes the dressing again. The live editing world is `world/aotearoa.wrp`, 879,136 objects, 43,207 of them from this filler.

Seven compounds have an industrial fence, a gate where the road crosses, H-barriers inside, and sandbags at the gate and the towers:

- Waiouru Army Camp, about 18959, 15303
- Burnham Military Camp, about 12359, 7678
- Linton Army Camp, including the west barracks at 18484, 13528
- Ohakea camp buildings, about 18409, 13959
- Ohakea airfield buildings, about 18678, 14930
- Waiouru Ammunition Area, about 18786, 16480
- Devonport Naval Base, about 17616, 20004. The north side is water, so that edge has gaps.

Counts in the world: 664 industrial fence pieces, 338 H-barriers, 69 sandbag walls, 21,933 town palings, 4,915 guardrails, 13,479 fallen logs and stumps, 1,809 beach rocks.

Town yards get palings only when at least 7 of the 9 planned panels fit. Guardrails are continuous runs of at least 6 panels, on a drop of 2.4 m or a bend of 18 degrees. Deadfall is in groups of 2 to 4. Beach rocks are in groups of 3 to 6.

`tools/list_fences.py` now also lists `wall_indfnc_9`, `wall_indfnc_3_d` and `wall_indfnc_pole`, because the game leaves these wall panels undrawn. `data/fences.txt` has 44,376 panels in 2,030 squares, 14 models. The client script is still `scripts/5_Mission/AotearoaFences.c`.

## Checked

- Fence panels from this filler: none sit inside a road edge.
- Guardrail nearest neighbour: median 2.4 m, none over 6 m.
- Base fence, barrier and sandbag origins: none more than 0.3 m under the ground.
- Linton west barracks at 18484, 13528 sit inside the Linton fence box.

## Not checked

Not packed. Not looked at in game. Pathing not rebuilt. Not uploaded. The hosted server still needs the seven 0.6.23 mission files listed in `docs/handover/2027-01-02-coarse-ground.md`.

When DayZ is free, look at the seven compounds above, one town yard, one railed bend, one patch of bush and one beach. Pass is a closed fence with a road gate, barriers inside, sandbags at the towers, and no fence across the road.

## Files and backups

- Source: branch `claude/project-thread-x555jp`, commit `7d839a5`. `origin/main` is still `ccde66e` from 0.6.23.
- World before any lived filler: `E:\aotearoa_backups\20270102_before_lived\aotearoa.wrp`
- World with the scattered filler: `E:\aotearoa_backups\20270102_lived_scatter\aotearoa.wrp`
- World with this dressing: `E:\aotearoa_backups\20270102_bases\aotearoa.wrp`, same bytes as `world/aotearoa.wrp`
- To rebuild: from `tools`, `python fill_lived.py IN.wrp OUT.wrp`, then `python list_fences.py OUT.wrp`

## Limits

No Workshop upload, no merge to main, no signing, until Harri gives a fresh yes. Do not change KeybroKiwianaClothing or KeybrosKiwiKai. Sign only with the existing Keybro key, and only when a pack is asked for.
