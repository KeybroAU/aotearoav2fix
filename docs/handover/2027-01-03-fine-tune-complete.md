# Aotearoa fine-tune handover, 3 January 2027

Written by Grok Build at about 1:42 am Brisbane. This covers the fine-tune window Harri asked for at 12:08 am, from about 12:08 am to 1:48 am Brisbane. The mid-pass note `docs/handover/2027-01-03-fine-tune.md` stops at the rock moves and is superseded by this file.

Nothing was packed, signed, uploaded, or merged. DayZ was not started, stopped, or brought to the front. The hosted server was not touched. KeybroKiwianaClothing and KeybrosKiwiKai were not changed. `lake_water.py --write` was not run.

## What changed

Branch `claude/project-thread-x555jp` on `KeybroAU/aotearoav2fix`. The last source fix is `4370c4f`. The handover is in `42caa60`, `42ae427` and the commit that records the 1:46 am check. The world file is not in git.

Earlier in the window:

- 34 loot groups that sat off their buildings after the pad reseat were lifted to the model height. Commit `759c2a1`.
- The last steep building pads were levelled, signs and loot were reseated, 14 shoreline rocks more than a metre underwater were moved ashore, and a power pole at 23408, 16550 was moved inland. Commit `6cec6e5`.
- Three plane-crash pieces were moved ashore, and the DOC hut crates that had sunk or floated were seated. Commit `b4957a5`.
- The heightmap still showed the false east coast after that ground had been sunk. The leftover streets, houses, Hamlet28 and Farm39 were removed, and the sunk squares were given sea materials and sea pictures. Commits `bcae686` and `9930989`.
- A paling at 12296, 8336 stood about 4 m above the ground and was seated. Commit `f99c3a2`.
- The Parliament label was moved onto the building. Commit `a101b2b`.
- Eighteen pubs and clinics had a track through the building. Each was moved beside the track, with its loot. Commit `040906a`.
- Twenty-four sheds, baches and houses that stood on a road were moved clear, with their loot. Commit `20a6b14`.
- Seventy fence panels that stood wholly off the ground were seated, and thirty buildings with a wall more than a metre into a road were moved clear. Commit `a483df8`.
- Three woolsheds and three brick houses were moved clear of roads. The steep shed at 18494, 12933 was given a level pad, and the heightmap was patched for those cells. Commit `3630ed7`.
- Ferry site 4 was moved off the sunk east coast. The hull now lies at 24140, 17020 and the freight at 24000, 17020. The DOC hut crate at 18491, 12930 was seated. Commit `ab8379d`.
- Twenty-five wrecks whose centres were inside a highway or street were parked on the shoulder. That pass used a midpoint filter and missed wrecks beside road segments longer than 50 m. Commits `1e87f56` and `2bba2c1`.
- The Sky Tower, ChristChurch Cathedral and Harbour Bridge labels were moved onto the models. The Parliament set-piece record was moved to the building. Commits `37b344d` and `aa7223d`.
- Two one-lane bridge signs on open SH8 near 7450, 6020 were removed. Commit `db7493b`.
- Two service-station signs were seated, and `data/fences.txt` was rewritten. Commit `3caf7dc`.
- Two motorbike spawns on steep ground were moved to flatter ground. Commit `c720677`.
- Ten deer, sheep and boar zones with centres in the water were moved ashore. Commit `e636ea8`.

Later in the window, after 1:30 am:

- Seven containers stood in a street, three in a row at 9140, 3532 and three beside the harbour factory at 15815, 11825. Each was moved clear, with its loot and the matching `pois_tb.txt` and `pois_spawner.json` rows. Commit `8042ca0`.
- A road check that only looked at segments whose midpoint was within 25 m had missed long streets. With a road grid, 49 more wrecks had their centres in a highway or street. Each was parked on the shoulder, with its loot. One matching row in `townwrecks_tb.txt` was updated. Four wrecks whose centres sit within 2 cm of the road edge were left. The shed at 4410, 2592 had its centre in a street, and eight doghouses stood in a street. Those were moved clear, and the shed loot moved with the shed. Commit `4f5c658`.
- 155 bins, couches, woodpiles, benches, tables and washing machines stood more than 0.15 m into a highway or street. Each was moved onto the shoulder. One bin at 16273, 15543 sits in a road junction, where a sideways move stayed in the road, and was left. These props have no source rows. Commit `4370c4f`.

`data/fences.txt` still lists 48687 panels in 2060 squares and 14 models. The world still has 883465 objects.

## Paths

- Live world: `E:\aotearoav2fix\world\aotearoa.wrp`, 192615010 bytes, written 3 January 2027 1:39:23 am Brisbane.
- Same world: `E:\aotearoa_backups\20270103_finetune\aotearoa.wrp` and `E:\aotearoa_backups\20270103_after_clutter\aotearoa.wrp`.
- Before the container moves: `E:\aotearoa_backups\20270103_after_signs\aotearoa.wrp`.
- Before the second wreck pass: `E:\aotearoa_backups\20270103_after_containers\aotearoa.wrp`.
- Before the clutter moves: `E:\aotearoa_backups\20270103_after_wrecks2\aotearoa.wrp`.
- `20270103_before_sheds` was copied after the first shed move, so it is not a rollback point. The world before those shed moves is nearer `20270103_before_roadbuildings`.
- Scratch scripts and move lists from the late checks: `E:\aotearoa_backups\20270103_contmove.py`, `20270103_container_moves.json`, `20270103_wreckmove2.py`, `20270103_wreck_moves2.json`, `20270103_sheddog.py`, `20270103_cluttermove.py`, `20270103_clutter_moves.json`.
- Mission loot: `mission/dayzOffline.aotearoa/mapgrouppos.xml`.
- Shared hand-off: `E:\aotearoa_repair\grok_ground\HANDOFF.md`.

## Checked

- `python tools/check_map.py`: all checks passed after the clutter moves.
- World objects: 883465.
- Buildings on ground below 0.2 m: only the harbour bridge pieces and the two ferry sets, which sit over water.
- Player spawns: 120, none in a highway or street.
- Infected zone centres on ground below 0.2 m: the three InfectedVillage zones on the Interislander wreck, left on purpose.
- Wreck centres more than 2 cm inside a highway or street: 0.
- Container centres in a highway or street: 0.
- Bins and the other street clutter more than 0.15 m into a highway or street: 1, the junction bin at 16273, 15543.
- Loot groups matched to a model: 10772, none more than 3 m from the model. The second wreck batch has loot on the wreck height.
- Lamps, poles, bus stops and signs more than 0.3 m into a highway or street: 0. Bus stops: 126, none in the water.
- Traders: 165, none wet, none more than 1.2 m off the ground, none in a highway or street.
- Food stash objects: 80, none on ground below 0.3 m. Four trailer stashes sit 1.0 m above the ground, which is the trailer lift.
- Claude hand-off files at 1:46 am: `E:\aotearoa_grok\HANDOFF.md` last written 2 January 11:31 pm. `E:\aotearoa_repair\grok_ground\HANDOFF.md` was last written at 1:41 am by this pass, when the handover note was appended. Claude had not changed it. `sheets_next2` is still missing. `night.log` still ends with the 2 January 10:46 pm pack and "DayZ open, no second look".

## Still undone

- Not packed, not looked at in game, pathing not rebuilt.
- Workshop is still 0.6.23. A new upload needs a fresh yes. The 10:02 pm yes was used by the 0.6.23 upload.
- Hosted server still needs the seven 0.6.23 mission files. Leave it until Harri updates those files.
- Do not run `lake_water.py --write` on the current world. The dry run would shrink Taupo from 167578 m2 to 312 m2.
- Left for an in-game look: metal bridge deck height, harbour bridge, blue river paint, snow tiles, Wakatipu and Tarawera water, lake-shore water pieces buried under the ground, yard fences beside the moved pubs and clinics, DOC hut and Baldwin overlap with tracks, and `house_2b03` street setback.
- Rail bridge at 7344.6, 2787.6 is still about 0.25 m off the rails. The pitched rail bridges at 16756.9, 14967.0 and 12018.2, 7208.1 were left.
- Cattle Graze at 17301.6, 18359.2 and boar Rest at 4003.1, 6496.9 sit on wash around -0.4 m and were left.
- Flax at 18672.2, 19618.0 sits on ground -0.53 and was left.
- One bin at 16273, 15543 is still in a road junction.
- Plants whose centres sit in a street were left as verge planting.
- Vehicle spawns that sit on a road were left, because those spawns belong on the road.
- `towns_tb.txt` and `towns_spawner.json` were not broad-synced. 213 town spawner objects are farther than 1 m from a world object of the same name.
