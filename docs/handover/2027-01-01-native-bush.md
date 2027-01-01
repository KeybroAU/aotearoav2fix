# Handover: native bush

1 January 2027, Brisbane time. On `main`, in Harri's local copy and on the Workshop as 0.6.20.

## What changed

- 443,801 trees and bushes became Kiwide's NZ native plants, each where the old plant stood. Another 169,310 ferns, pungas and young trees were added between them, because the native trees are smaller. The map now has 815,875 objects.
- The DayZ pines, farm hedges, poplars, orchards and about half of the riverside plants are as they were.
- What grows where depends on island, height above the sea, distance to the coast and whether the land is bush, scrub, dune or riverside. Pohutukawa grow on northern shores, and there are 21 kauri in the far north.
- Pathing was rebuilt on the finished map.

## Faults found in the plant pack, for Kiwide

Our copy is fixed. The originals in `E:\NZBushAndFauna` are untouched.

- All three pungas draw as white columns reaching into the sky. Taking the named properties (`style=plant`, `shadow=hybrid` and others) off the model, adding the ones the cabbage trees have, and packing again cured it.
- Both totara have no texture in game: the models look in `Trees\totara\Data`, but the files are one folder up. Our copy has them in both places.
- The totara leaf texture was very bright with pale edges. Ours is darker and duller.
- The planting script scatters plants over a Chernarus-sized map when the server starts, so it is left out.

## How to run it again

1. `tools/native_bush.py IN.wrp OUT.wrp`, on a map that has been through `tools/fill_land.py` and not through this tool before.
2. Copy the result to `world/aotearoa.wrp`.
3. Pack with the plant folder in `AOTEAROA_NZ_PACKS`, rebuild the pathing, pack again. On Harri's PC, `E:\aotearoa_repair\build_nz.ps1` does this and writes to `E:\aotearoa_repair\dist_nz`.

Change `data/native_mix.json` to change the shares. `keep` leaves the DayZ plant that was there.

## Checked

- Looked at in game: all 36 plants, five areas of bush from the ground and from above, roads through the bush, and the towns of Rotorua, Nelson and Queenstown.
- Measured: no native plant is on a road, and none is within 4 m of the middle of a house.
- Frame rate at ten bush spots, in a small test window: 120 to 163 now, 140 to 156 with the old trees. The slowest spot went from 141 to 120. Cutting `EXTRA` in `tools/native_bush.py` wins most of that back.

## Not checked, or still wrong

- Nobody has walked the new bush, chopped a native tree, or watched infected move through it.
- Frame rate at full screen on a slower PC.
- The forest floor still has DayZ's autumn leaves, and willows, poplars and some riverside bushes are still orange.
- Kauri and totara leaves look blocky from a distance.

## Backups

- Before: `E:\aotearoa_backups\20270101_fill_after`, and the finished pack without native plants in `E:\aotearoa_repair\dist`
- After: `E:\aotearoa_backups\20270101_native_after`, with the map, the pathing and our fixed plant pack

## Workshop

Uploaded as 0.6.20 on 1 January 2027 with Harri's and Kiwide's yes, without the planting script. The copy downloaded from Steam was compared with the one uploaded. The version before it is in `E:\aotearoa_backups\20270101_live_0.6.19`. The mission files are the same as in 0.6.19. The hosted servers were not touched.
