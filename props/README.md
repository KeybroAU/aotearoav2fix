# NZ props: farm, roadside and house pieces

62 models for the Aotearoa map, all drawn from scratch here. `server/sizes.json` lists them with their sizes.

- `KeybroNZProps/` the mod's source: models, pictures (.jpg), config. Needs Keybros Core.
- `server/mapgroupproto_nz_props.xml` loot spots. `server/room_sets.json` five furnished rooms, as offsets from the middle of the room.
- `tools/` what makes them. `pictures/` what they look like.

## Make the mod on the PC

    powershell -ExecutionPolicy Bypass -File props\tools\build.ps1 -Out E:\aotearoa_props

Then add `E:\aotearoa_props` to `AOTEAROA_NZ_PACKS` and `tools/pack_mod.py` picks up the packed mod and its loot.

## Placing

- Class names are `Land_nz_prop_...`, model paths `KeybroNZProps\data\nz_prop_....p3d`.
- The middle of the floor is 0, 0, 0 and the front faces +z. Furniture backs are at -z.
- Wall pieces (pictures, ducks, clock, calendar, antlers, dartboard, coat hooks, wall cupboards) have the wall at z = 0 and the floor at y = 0, so place them at floor height.
- `bench_clutter` goes on a bench (0.89 m) or table (0.76 m).
- The wire fence and sheep yard rails are 5 m and 3 m long and join end to end along x.

## Change something

`farm.py` and `rooms.py` hold the shapes, `mats.py` the paints, `art.py` the signs and pictures, `sets.py` the rooms.

    pip install bpy numpy pillow scipy
    python build.py NAME       one prop, about a minute (DRAFT=1 for a quick look)
    python mod.py              config and loot lists
    python look.py             checks every model
    python scene.py lounge     a picture of a room, or farm, roadside, yard

Run `build.py`, then `mod.py`, then `look.py`. Hand edits to `KeybroNZProps/` are lost on the next run.
