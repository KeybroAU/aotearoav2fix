# Aotearoa spawn fixes

These are the 26 and 27 December 2026 fixes for the Aotearoa DayZ map. Town spawn was covered in tall grass because town ground used pasture surfaces. The client pack was stale, the full pack used the wrong PBO prefix, the server mission was an incomplete overlay, and `@AotearoaMap` had an empty addons folder. Later work seated buildings, rails, and loot, and replaced the landmark stand-ins with custom models.

## What changed

- Town layer materials now use gravel instead of grass, so streets in Christchurch and the other towns stay clear.
- Future terrain generation paints town ground as scree/gravel.
- `config.cpp` and `$PBOPREFIX$` are back in the map root, with prefix `maps\aotearoa`.
- `tools/pack_mod.py` packs from a clean P: staging folder, includes `.p3d` models, binarizes only the custom models, and checks Addon Builder’s real result code.
- The packed `aotearoa.pbo` is about 1.19 GB and contains the world, navmesh, and layers.
- `@AotearoaMap` now ships `aotearoa_map.pbo`.
- The server mission is the full packed `dayzOffline.aotearoa` with `cfgeconomycore.xml`.
- Custom hobbit holes, ferries, Sky Tower, Beehive, and Chateau replace the vanilla stand-ins. Their loot groups are in `mapgrouppos.xml` and `mapgroupproto.aotearoa.xml`.
- `areaflags.map` is painted for this map. The 80 MB file stays with the mission on disk and is not stored in this repo.
- Lake water tiles that spilled onto dry banks were removed, and coastal ground under the Christchurch and Timaru stations was lifted out of the sea. `tools/fix_water.py` records that pass. Loot heights in `mapgrouppos.xml` follow the lifted ground. Wood bridges were turned a quarter turn so the deck follows the road, and building pads were flattened to the model footprint where slope ground still entered the walls.
- Port of Wellington and its containers now stand on the North Island harbour south of Wellington. Both Interislander ferries sit stern-to in dredged berths, and dry shore and road beds that sat in the wave band were lifted clear of the sea.
- Town and road signs now show the name on the road face. The packed UVs had landed on the grey half, so the writing sat on the back.
- Trees and bushes are seated on the terrain. Most of them had been several metres above the ground.
- The Beehive is a round tiered building and the Sky Tower shaft and pods are round.
- The ferry now has a bow, passenger windows, seats, side rails and a funnel. The chateau openings have glass and frames.
- The paper map can zoom out to the whole 25.6 km terrain. The pack copies the 4096 satellite tiles from the work drive, because the repo does not store them.
- The pack also copies `navmesh/aotearoa.nm` from the work drive. The repo does not store that file either, and infected need it to path.
- The paper map item declares `MapDefaults` before it sets the zoom range. Without that declaration the server crashes while reading `aotearoa_map.pbo`.
- The world config keeps `ChernarusMap` parented to `ItemMap` while it widens the zoom range. Redefining the class without that parent made the economy ignore `ChernarusMap` and `AotearoaMap`.
- 30 December 2026: the finished NZ buildings and the full-size Sky Tower are placed, the set pieces no longer spawn twice, and the landmark models, signs and loot angles are repaired (see CHANGELOG.md, Unreleased). The NZ models come from two packs of their own, `KeybroNZBuildings.pbo` and `KeybroNZSkyTower.pbo`, which `tools/pack_mod.py` copies into `@Aotearoa/addons`. The world needs both.

## What this repo leaves out

World binaries stay on the work drive: `world/aotearoa.wrp`, `navmesh/aotearoa.nm`, and the layer PNGs. Signing keys and `serverDZ.cfg` passwords are not in this repo. Until the map is finished, each work pass is also copied to `E:\aotearoa_backups\` because the WRP is too large for GitHub. The placement lists and heightmap preview that fit in git are stored under `source/`.

## Pack and run

On the Windows machine with P: mounted and DayZ Tools installed:

```bat
cd /d P:\maps\aotearoa
pack.bat
```

Install `dist\@Aotearoa` and `dist\@AotearoaMap` into the DayZ and DayZ Server folders, copy `dist\server\mpmissions\dayzOffline.aotearoa` into `mpmissions`, and keep the existing `serverDZ.cfg`. Local servers can leave `verifySignatures = 0` until the PBOs are signed.
