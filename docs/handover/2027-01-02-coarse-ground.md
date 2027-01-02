# Handover: coarse ground squares, 2 January 2027

## Update, 9 pm: converter rewritten, replaces what is below

- The black patches and the flooded look came from the converter. It read the masks at 8 pixels a square; they are 1 pixel a metre with a 56 pixel border. Its packs also held more than 32,767 materials, which is probably what flooded the car park.
- `tools/coarse_ground.py` now gives each 400 m tile one material with every surface it shows, and repaints the mask where a road had swapped the surface. 4,204 materials, 573 masks repainted.
- `tools/check_ground.py` compares every square metre: 655,359,895 of 655,360,000 show the same surface. Heights and objects are byte for byte the same.
- `tools/pack_mod.py` makes the 25 m ground while packing. `world/aotearoa.wrp` stays at 6.25 m for editing.
- The mission now has the loot spots of the town filler and has lost those on the false East Cape coast. Copies from before: `E:\aotearoa_backups\20270102_before_coarse`.
- Seen in game at 10:20 pm on Harri's settings: 16 spots in towns, hills, snow and along tracks. No black, white or flooded ground, every small object shows, 154 to 240 fps. Pathing was built on that pack.
- Harri said yes at 10:02 pm to the Workshop update and at 10:03 pm to merging the matching code, with a backup each time. 0.6.22 is saved in `E:\aotearoa_backups\20270102_live_0622`.
- **0.6.23 went to the Workshop at 11:36 pm** with the new ground, the town filler, the townhouse stair fix and the reseated plane crashes and food stashes. The page shows the same size as the files sent (1,748,717,255 bytes).
- Server files changed since 0.6.22: `mapgrouppos.xml`, `mapgroupcluster.xml`, `cfgeventspawns.xml`, `env/cattle_territories.xml`, `env/zombie_territories.xml`, `aotearoa/dynamic_events.json`, `aotearoa/foodstash_spawner.json`. Harri updates the hosted server.
- To go back: the item and mission of 0.6.22 are in `E:\aotearoa_backups\20270102_live_0622`, and main before this merge is the branch `backup/2027-01-02-before-0623`.
- Next: outdoor props and furniture from the props pack, the chippy, pub, clubrooms, goalposts and dam, the NZ events, fruit plants. Drafts of spots are in `E:\keybros_test\map_drafts_grok` and need checking in game.
- 3 January, 12:03 am: military bases now have fences, H-barriers and sandbags. Brief: `docs/handover/2027-01-03-base-dressing.md`. Not packed and not seen in game.

## The first version, by Grok Build

Grok Build, evening of 2 January 2027, Australia/Brisbane. Live Workshop map and hosted server were not changed. Live version remains 0.6.22.

Do not publish any 1024 coarse map. The last pack that still draws dry ground is `E:\aotearoa_repair\dist_coarse1024_slots`. That pack still has black ground patches. The later cover pack failed the local tour.

## Why this work

Claude's landgrid tests showed small objects return when ground squares grow from 6.25 m to 25 m or 50 m. landgrid keeps only the commonest material, so roads and mixed ground are wrong. The unfinished job was a converter that keeps the surface look on bigger squares.

## What Claude already had on E:

Read, not changed:

- `E:\aotearoa_repair\grok_ground\HANDOFF.md` and `grok_ground_run.txt`.
- `E:\aotearoa_repair\sheets_l512`, `sheets_l1024`, `sheets_l2048`, `ground_compare.jpg`.
- `E:\aotearoa_models` building tests and handovers.
- `E:\aotearoa_props\build\@KeybroNZProps`.
- `E:\aotearoa_grok\HANDOFF.md`.
- `E:\keybros_test\website_grok`.

## Converter now on the branch

`tools/coarse_ground.py` writes an N by N world. N must divide 4096 and be a multiple of 64.

- Grid row 0 is the south edge. Tile row 0 and mask row 0 are the north edge.
- Heights and the WRP tail are copied unchanged.
- Mask files are left unchanged. The game still reads slot numbers from the original tile mask.
- A new square keeps its old material only when that material fills every mask slot used inside the square.
- Otherwise the square gets a `Q_` material. Each used mask slot stays in its original slot number. If two fine squares want different surfaces in the same slot, the commoner surface wins and the lost pixels are counted.
- `tools/check_ground.py` samples 200,000 pixels and now counts empty material slots instead of substituting a filled slot.

The earlier converter kept a uniform square even when the mask used a slot that material left empty. That is the market black-patch fault. Camera `market0` sits on cell 949, 674. Squares 949, 677 and 949, 676 were kept as `P_059-021_N_N_L02_N.rvmat`, which fills only slot 2, while the mask there still has slot 1 pixels.

## Cover build

Command output of the cover build, counted again from the WRP:

- kept 930505, mixed 118071, materials 35289
- `check_ground.py`: 198190 of 200000 sampled pixels keep their surface (0.9909); 0 of 200000 land on an empty material slot
- WRP: `E:\aotearoa_repair\coarse1024_cover\aotearoa.wrp`, 158140659 bytes, header 1024 x 1024, cell 25.0
- Heights match the fine world and the earlier slots world exactly
- WRP tail after the material names matches the slots world
- Backup: `E:\aotearoa_backups\20270102_coarse1024_cover\aotearoa.wrp`
- Pack: `E:\aotearoa_repair\dist_coarse1024_cover\@Aotearoa\addons\aotearoa.pbo`, 933733981 bytes, signed with `Keybro.biprivatekey`
- Packed WRP hash matches the cover WRP
- 20359 `Q_` materials, none with every slot empty

Pack helper: `E:\aotearoa_navgen\explore\pack_coarse.py`. It does not change `P:\maps\aotearoa\data\layers` or `E:\aotearoav2fix\world\aotearoa.wrp`. It does not pass `--key`.

## Local tours

All tours used `E:\aotearoa_repair\look_nz.ps1` with `-NoFront`. DayZ was closed afterwards. Hosted server was not restarted.

### Cover pack, 8:33 pm to 8:35 pm

This tour failed. Shots are in `E:\aotearoa_repair\tour\shots_cover_2033\`.

- `yard0` `203437_20.jpg`: ground is white, with a black hole in the foreground. Small objects are still there.
- `market0` `203446_79.jpg`: the hard black ground patch is still there.
- `garden1` `203455_47.jpg`: ground draws.
- `carpark1` `203505_91.jpg`: the car park is under water.
- `Hamilton_st` `203514_61.jpg`: the street is under water.
- `t1` `203523_31.jpg`: ground draws.

The spawn view just before the cameras, `203430_30.jpg`, still showed dry grass. The flood is not a global water-level change.

### Slots pack, re-toured 8:41 pm to 8:42 pm

Same cameras, pack `E:\aotearoa_repair\dist_coarse1024_slots`, PBO 931721590 bytes from 8:05 pm.

- `yard0` `204155_54.jpg`: green ground, black foreground patch.
- `market0` `204205_08.jpg`: black patch still there.
- `garden1` `204214_63.jpg`: ground draws.
- `carpark1` `204223_31.jpg`: dry grass, same as the 8:11 pm tour.
- `Hamilton_st` `204232_84.jpg`: dry road and grass.
- `t1` `204241_54.jpg`: ground draws.

So the cover pack is the regression. The slots pack is the last local pack that keeps car park and Hamilton street dry. Neither pack is ready to publish.

## What is still open

The disk check says the cover materials fill every sampled mask slot. The game still drew white ground at the yard and water over the car park and Hamilton street. Heights, cell size, and the WRP tail are the same as the dry slots world. The cause of that in-game regression is not found yet.

Useful next checks:

1. Compare the packed cover addon with the packed slots addon, file by file, starting with the yard and car park tiles `046_018`, `045_017`, and `045_018`.
2. Find why the market black patch survives both packs.
3. Do not copy a coarse WRP over the live world, and do not upload Workshop, until a local tour shows dry ground and no black patches.

## Machine

Standby and hibernate on AC are off. `E:\aotearoa_repair\keep_awake.ps1` is running as PID 47428 and calls `SetThreadExecutionState` so the PC stays awake with the monitors off.

## Not done

- No Workshop upload.
- No hosted server file change.
- Clothing and Kai mods were not touched.
- `world/`, `preview/`, and `data/ground/*.png` stay untracked. Coarse WRPs stay under `E:\aotearoa_backups\`.
