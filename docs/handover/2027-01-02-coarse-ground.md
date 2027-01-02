# Handover: coarse ground squares, 2 January 2027

Grok Build, evening of 2 January 2027, Australia/Brisbane. Live Workshop map and hosted server were not changed. Live version remains 0.6.22.

## Why this work

Claude's landgrid tests showed small objects return when ground squares grow from 6.25 m to 25 m or 50 m. landgrid keeps only the commonest material, so roads and mixed ground are wrong. The unfinished job was a converter that keeps the surface look on bigger squares.

## What Claude already had on E:

Read, not changed:

- `E:\aotearoa_repair\grok_ground\HANDOFF.md` and `grok_ground_run.txt`. The converter was not on disk there.
- `E:\aotearoa_repair\sheets_l512`, `sheets_l1024`, `sheets_l2048`, `ground_compare.jpg`.
- `E:\aotearoa_models` building tests and handovers, including the dam and townhouse notes.
- `E:\aotearoa_props\build\@KeybroNZProps`, packed 2 January 12:59 pm.
- `E:\aotearoa_grok\HANDOFF.md`. Round 1 results are still empty. `grok_round1.log` says writes were blocked.
- `E:\keybros_test\website_grok`, site update logged at 5:46 pm. Not committed.

## What was built

- `tools/coarse_ground.py` writes an N by N world. N must divide 4096 and be a multiple of 64.
- `tools/check_ground.py` samples 200,000 pixels. It treats an empty mask slot as the first filled slot, so a pass does not prove the game will draw that slot.
- Grid row 0 is the south edge. Tile row 0 and mask row 0 are the north edge.
- A new square whose small squares share one material keeps that material. A mixed square gets a `Q_` material and the tile mask is repainted.
- Output of the 1024 build: `E:\aotearoa_repair\coarse1024\aotearoa.wrp` and `layers\`. Backup: `E:\aotearoa_backups\20270102_coarse1024\`.
- Pack helper: `E:\aotearoa_navgen\explore\pack_coarse.py`. Signs with `Keybro.biprivatekey`. Does not pass `--key`. Does not change `P:\maps\aotearoa\data\layers` or `E:\aotearoav2fix\world\aotearoa.wrp`.

1024 build counts from the converter: kept 955338, mixed 93238, over 6 surfaces 0, lost pixels 0, materials 25088.

## Local tours

All tours used `E:\aotearoa_repair\look_nz.ps1` with `-NoFront`. DayZ was closed afterwards. Hosted server was not restarted.

1. 6:26 pm to 6:30 pm. Pack `E:\aotearoa_repair\dist_coarse1024`, PBO 893695207 bytes, masks as `.paa` only. Small objects were back. Market view had a hard black ground patch. Other tour views looked normal. Sheet: `E:\aotearoa_repair\tour\sheet_before_png.jpg`.
2. 6:51 pm to 6:54 pm. Same pack after adding the rewritten mask `.png` files. PBO 900711796 bytes, 918 mask pngs, packed market png hash matched the rewritten png. Market patch was still black. Sheet: `E:\aotearoa_repair\tour\sheet_png_pack.jpg`.
3. 7:02 pm to 7:05 pm. Market material `Q_059-021_08430.rvmat` pointed at a new mask name `m_059_021_q_lco`, which is not on P:. PBO 900731526 bytes. Market patch was still black. The material file on disk was then pointed back at `m_059_021_lco.png`. The packed PBO from this test was left as the last local pack.

## What the market check showed

Camera `market0` is 23736.87, 16869.72. New cell 949, 674. Material `Q_059-021_08430.rvmat`, slot 0 only, texture path `cp_gravel`.

- Original mask at that camera: slot 1.
- Rewritten mask at that camera: slot 0.
- Rewritten mask PAA decoded back to the same black slot 0.
- Yard, garden, car park, Hamilton street and t1 cameras also sit on slot-0 `Q_` materials, and those views drew ground. Their original mask slot was already 0.

So the black patch is not explained by a missing PAA, a short PAA, or the packed mask png being the old file. Pointing the market material at a mask name that P: does not have also did not clear it.

`check_ground.py` had passed 200000 of 200000 because it substitutes a filled slot when the sampled slot is empty. That check cannot see this fault.

## Still open

The 1024 coarse map is not ready to publish. Small objects returned. The market black patch is still there after the mask pack and the unique mask name test.

Next useful check: find why a slot-0 `Q_` square draws at the yard and not at the market, using the packed files only. Do not copy the coarse WRP over the live world, and do not upload Workshop, until a local tour shows the market ground drawn.

## Not done

- No Workshop upload.
- No hosted server file change.
- Clothing and Kai mods were not touched.
- `world/`, `preview/`, and `data/ground/*.png` stay untracked. The coarse WRP stays under `E:\aotearoa_backups\`.
