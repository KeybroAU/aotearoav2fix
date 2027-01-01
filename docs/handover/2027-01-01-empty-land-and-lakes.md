# Handover: empty land and lakes

1 January 2027, Brisbane time. On `main`, not on the Workshop. The live Workshop version is still 0.6.18.

## What changed

- Land with nothing on it fell from 40% to 7.9%. There are 166 new sites: 59 garden properties, 42 dairy farms, 26 sheep farms, 12 stations, 7 old farms, 7 crop farms and 13 back-country huts, each with loot and infected.
- About 216,000 objects were added round them: paddock hedges, shelterbelts, orchards, hay bales, scrub, dune and riverside plants, and rocks. The map now has 646,565 objects.
- All 15 lakes have real water in place of a purple placeholder. Low banks are raised with a slope, and the water stays below roads and houses.
- Blue paint on dry ground round the lakes is gone (134,000 square metres).
- The Waiouru Ammunition Area moved from the bed of Lake Taupo to 18786, 16480, with its loot, gas, infected and label.
- Pathing was rebuilt on the finished map.

## How to run it again

Start from a map without the fill, in this order:

1. `tools/move_camp.py IN.wrp OUT.wrp`, then `tools/move_camp.py --mission FROM TO`
2. `tools/lake_water.py OUT.wrp --write`
3. `tools/fill_land.py` (arguments are at the top of the file)
4. `tools/list_fences.py`
5. `tools/clear_highways.py --loot` to keep loot with its buildings
6. `tools/paint_shores.py MAP.wrp BACKUP_DIR --write`
7. Pack, rebuild the pathing, pack again

On Harri's PC, `E:\aotearoa_repair\fill.sh` runs steps 1 to 5 and `build_all.ps1` runs step 7.

`data/plant_roles.json` says which models each kind of plant uses. Change it and run the fill again to swap models without moving anything. It covers only the plants added by the fill, not the older bush.

## Checked

- Looked at in game: 10 farms and huts on earlier runs, then 7 lakes and the moved camp on the finished build.
- No plant or rock from the fill is within 1 m of a road, measured on an earlier layout of the same fill.

## Not checked, or still wrong

- Nobody has walked the farms or watched infected use the new pathing there.
- Frame rate with the extra objects was not measured.
- Lakes Waikare, Tarawera, Ohau, Wanaka, Benmore, Hawea, Aviemore and Manapouri were not looked at.
- Lake Brunner is about a third of its old painted size, because a highway crosses its bed.
- The game stops drawing a water tile once its middle is out of view, which is why the lakes use 12.5 m tiles. Do not go back to 50 m ones.
- From before: the dip where SH73 crosses the railway (13206, 8500), the kink before the rail bridge (17885, 14252), about 35 wrecks on highways and 3 buildings touching a road edge.

## Backups

- Before: `E:\aotearoa_backups\20270101_fill_before` and the branch `backup/2027-01-01-before-fill`
- After: `E:\aotearoa_backups\20270101_fill_after`. The map file is too big for git, so this is the only other copy.

## Next

- Native plant pack in `E:\NZBushAndFauna`: 36 plants, no animals. Leave its planting script out, because it is written for a Chernarus-sized map. Test the frame rate before swapping large areas. Its two totara classes point at the wrong folder.
- Gang pads (`Land_nz_gang_pad_mob`, `_bp`, `_hh`, `_tm`, `_rk`) are not on the map. Each needs about 27 x 27 m of flat ground with the gate (+z) facing the street, one or two per town. They had not been walked in game when this was written.
- A Workshop update needs Harri's yes.
