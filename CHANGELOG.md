# Changelog

Versions follow `MAJOR.MINOR.PATCH`. `VERSION` holds the current one, and `mod/mod.cpp` must match it (the map checks enforce this). To release, note changes under `## Unreleased` and run `python tools/release.py --push`; GitHub builds the release. Old releases are never replaced (see "Releases" in the README).

## Unreleased

### Added

- Military camps, the ammunition area, Devonport and Ohakea have an industrial fence around the buildings, with a gate where the road enters, H-barriers inside and sandbags at the gate and the guard towers. Town yards that can take a full run have palings on the back and both sides. Guardrails run continuously where the ground drops away or the road bends. Fallen logs sit in small groups in the bush, and beach rocks sit in groups above the water. Bushes no longer punch gaps in those fences, and a paling or rail is lifted when the ground rises under the middle of the panel (`tools/fill_lived.py`).
- Three farm buildings left in the sea at the east edge, near 24741, 18482, are gone from the POI lists. The surface mask and map legend are back in `source/`, and `tools/check_map.py` passes again.
- A container at the Picton yard, 15208, 15541, sat in the water and now stands on the dry ground 10 m inland. The factory at 15858, 11844 had half its floor over the harbour and now stands inland at 15840, 11829, with its loot moved with it.
- Five rail bridges met the track with a step of up to 2.4 m. Each deck now meets the rails at both ends, and the bridge at 16757, 14967 is pitched to follow the slope. The three metal bridge pieces at Auckland, 17123, 19955, now share one deck height.
- Eight ammunition-area pieces, bunkers, a nest, a tent and two guard towers near 19360, 16450, were in the set-piece list and missing from the world. They are back on the ground.
- Eleven rail-station loot groups sat 11 m to 71 m off their stations, and 69 wreck loot groups faced the wrong way. The station loot now sits on the station and faces with it, and the wreck loot faces with the wreck. The container moved off the water at 15208, 15541 has its loot with it.
- After those pads were levelled, 597 fences, lamps, wrecks and plants were put back on the new ground, and 34 loot groups were lifted to the buildings that moved.
- Town and road signs that had drifted off the ground are seated again. A hatchback spawn at 18653, 21497 sat in the water and now stands 10 m inland. An infected village at 15923, 23097 had its centre on the shore and now sits 20 m inland. A power pole at 23408, 16550 stood in the water and now stands 8 m inland.
- Buildings whose corners still differed by more than 2.8 m were given a level pad, and the tracks those pads had raised were put back. The house at 6134, 5585 had one corner 3.1 m below the others and is level now.
- Fourteen shoreline rocks sat more than a metre underwater. Each one now stands on the dry shore beside where it was.
- Three plane-crash pieces sat in the water and now sit on the shore. The DOC hut crates that had sunk or floated are back on the ground beside the huts.
- A paling at 12296, 8336 stood about 4 m above the ground and now sits with the other palings.
- The Parliament label sat in the harbour at 17330, 12017. It now sits on the building at 17255, 11913.
- Eighteen pubs and clinics had a track running through the building. Each one now stands beside the track, and its loot moved with it.
- Twenty-four sheds, baches and houses stood on a road. Each one now stands beside the road, and its loot moved with it.
- Seventy fence panels stood above the ground after the pads. Each one is back on the ground. Thirty more buildings had a wall more than a metre into a road, including baches beside a track and the house at 20224, 17833. Each one now stands clear of the road, and its loot moved with it.
- Three woolsheds and three brick houses had a wall in a track or street. Each one now stands clear, and its loot moved with it. The shed at 18494, 12933 stood across a 3.3 m drop. The ground under it is levelled, and the track beside it is unchanged.
- The stranded ferry site at 24735, 17024 sat on the sunk east coast, with the hull and the freight over water 14 m deep. The hull now lies in the shallows at 24140, 17020, and the freight sits on the beach at 24000, 17020. The DOC hut crate at 18491, 12930 is back on the ground.
- Twenty-five wrecked cars stood in a highway or a street, the worst of them 3.1 m into the highway at 16704, 14794. Each one now stands on the shoulder, and its loot moved with it.
- The Sky Tower label sat 176 m from the tower, the ChristChurch Cathedral label sat 123 m from the cathedral, and the Harbour Bridge label sat 352 m from the bridge. Each label now sits on its landmark. The Parliament map record now matches the building as well.
- Two one-lane bridge signs stood on SH8 near 7450, 6020, where the highway climbs without a bridge. Those two signs are gone.
- The service-station sign at 14532, 12159 sat 0.43 m into the ground, and the one at 14359, 23422 stood 0.49 m above it. Both now sit on the ground.
- Two motorbike spawns, at 18506, 12924 and 11364, 8362, sat on ground that fell more than 2.5 m across the spawn. Each one now sits on flatter ground a few metres away.
- Ten deer, sheep and boar zones had their centres in the water, the deepest at 4027, 6605 on ground -13 m. Each centre now sits on the shore. Two centres on the wash, and the three infected zones on the Interislander wreck, were left.
- Seven containers stood in a street, three of them in a row at 9140, 3532 and three beside the harbour factory at 15815, 11825. Each one now stands clear of the street, and its loot moved with it.
- Forty-nine more wrecks had their centres in a highway or a street. The earlier shoulder pass missed them where a road segment was longer than 50 m. Each one now stands on the shoulder, and its loot moved with it. Four wrecks whose centres sit within 2 cm of the road edge were left.
- The shed at 4410, 2592 had its centre in a street, and eight doghouses stood in a street. Each one now stands clear of the street. The shed loot moved with it.
- One hundred and fifty-five bins, couches, woodpiles, benches, tables and washing machines stood in a highway or a street. Each one now stands on the shoulder. One bin at 16273, 15543 sits in a road junction and was left.
- The false east coast was already sunk in the world, but the heightmap still had that land, with Hamlet28, Farm39, 14 houses and their streets. The heightmap now matches the sunk ground, and those leftover streets, houses and the farm record are gone. The sunk squares still used grass and road materials, and the ground pictures still showed that coast. Those squares now use the sea material of their tile, and the colour and mask pictures are sea where the ground is under water.
- Houses, the pub at 3739, 5835 and the shed at 20199, 17837 stood across drops of 3 m or more. The worst house, at 20223, 17833, had downhill corners 15 m below the uphill ones. The ground under each of those buildings is now a level pad. Two infected zones, at 17267, 20195 and 10316, 6180, had their centres in the water and now sit on the bank.
- The finished NZ buildings are on the map: 56 baches, 16 DOC huts, 72 woolsheds, 20 dairies, 9 hobbit holes and the Beehive replace the old models in place, and 40 each of the 1870s house, California bungalow and English bungalow replace one-storey vanilla houses. The full-size walkable Sky Tower replaces the old model in Auckland, on its own level pad (`tools/place_nz_models.py`)
- The detailed Chateau Tongariro replaces the old one on level ground, and the walkable Interislander ferry replaces both old ones at Wellington and Picton. New on the map: ChristChurch Cathedral, Parliament beside the Beehive, the Church of the Good Shepherd at Tekapo, the Cape Reinga light, the Stirling Point signpost, and the Auckland Harbour Bridge, which gives the Sky Tower's island its first road (`tools/place_nz_landmarks.py`)
- `tools/wrp.py` reads and writes the world file, and `docs/DOWNLOADED_MODELS.md` lists the licence of every downloaded model
- The empty countryside is filled in. Land with nothing on it falls from 40% to 8%: 153 farms and stations and 13 back-country huts with loot and infected, 6,427 panels of yard fence, and about 216,000 hedge, shelterbelt, orchard, scrub, dune, riverside and rock pieces (`tools/fill_land.py`). Which model each kind of plant uses is listed in `data/plant_roles.json`, so native trees can be swapped in without changing the layout
- The bush is New Zealand bush. 443,801 European trees and bushes are swapped for Kiwide's native plants (rimu, kohuhu, manuka, punga, totara, cabbage trees, ferns, flax, toetoe, karamu, kowhai, pohutukawa on northern shores and 21 kauri in the far north), and 169,310 more ferns, pungas and young trees fill the gaps between them. The DayZ pines, farm hedges, poplars and orchards stay (`tools/native_bush.py`, shares in `data/native_mix.json`). The plants are packed beside the map from a folder listed in `AOTEAROA_NZ_PACKS`
- New NZ buildings on level lots facing the road: 18 service stations, ten gang pads, eight townhouse rows, 16 brick houses, three Dunedin houses, two gold mines and an A380 at Auckland Airport (`tools/place_new_buildings.py`). NZ police cars replace the DayZ ones at all 66 police wrecks. Random spawn spots on the new lots are gone (`tools/clear_spawns.py`)
- The towns are filled in: 24,800 more pieces, such as wrecks, sheds, stalls, garden plots, containers, tyre piles, bins, benches and native garden plants, with loot spots for those that hold loot

### Fixed

- Small objects no longer vanish on normal graphics settings. The ground is packed with 25 m squares instead of 6.25 m ones, which also raises the frame rate, and every square metre was checked against the old ground (`tools/coarse_ground.py`, `tools/check_ground.py`)
- Plane crash and food stash pieces that were sunk in the ground or floating now sit on it (`tools/seat_events.py`)
- A false second copy of the East Cape coast in the sea at the map's eastern edge is gone (`tools/sink_ghost_coast.py`), and so are 4,000 street lamps and power poles that stood twice in the same spot
- Loot in the NZ buildings and the Sky Tower lands on its shelves and floors. It was a quarter turn off, and some fell outside the walls. `tools/pack_mod.py` now takes each building's loot list from its own pack
- The ground picture is a natural green instead of blue-green on 914 tiles (`tools/green_ground.py`)
- Railway bends are laid in 4 m and 8 m pieces that follow the curve, and 11 stations are off the tracks (`tools/lay_rail.py`, `tools/seat_stations.py`). Script-drawn fences, railings and track lean the right way on slopes (`tools/list_fences.py`)
- The country is green. 61,038 orange farm hedges, poplars, willows, fruit trees and scrub bushes are Livonia's summer ones, and the brown grass, orange ferns and fallen beech leaves on the ground are summer grass and green ferns (`tools/summer_plants.py`)
- The ground uses DayZ's current terrain shader, so strips of the wrong ground no longer cut through the bush (`tools/modern_ground.py`), and the green ground has its own textures that don't shine white in the sun (`tools/make_ground_textures.py`)
- About 3,700 lone spikes and holes in the ground, up to 9 m tall, are flattened (`tools/clip_spikes.py`)
- The red, blue and grey roof blocks painted on the ground picture are gone from around 3,944 building spots (`tools/clear_roof_paint.py`)
- The SH73 level crossing near 13234, 8516 no longer drops 8 m into the railway cutting and straight back out. The railway's steepest stretch there falls from 42% to 15%, and the bumps before the rail bridge near 17900, 14267 are out (`tools/ease_dips.py`)
- 79 wrecked cars that blocked a highway are parked on its shoulder (`tools/park_wrecks.py`), and the last 3 houses touching a highway are moved back (`tools/clear_highways.py`)
- The 15 lakes have real water. They had shown a purple placeholder with lettering, over part of each lake only. Banks that were too low to hold a lake are raised with a natural slope, and water stays below roads and houses (`tools/lake_water.py`). Lake blue painted on dry ground round the shores is now the colour of the land beside it (`tools/paint_shores.py`)
- The Waiouru Ammunition Area stood on the bed of Lake Taupo, up to 10 m under water. It is on level ground west of the lake, with its loot, gas, infected and map label (`tools/move_camp.py`)
- All 50 set pieces (the wrecked Interislander, base guard towers, tents and bunkers) spawned a second time on top of the ones built into the world. The pack now leaves their spawner file out when the world already has them
- The landmark, bach, hut, woolshed and dairy models had no collision in game, so players and bullets went straight through. The faces were wound inside out and the walkable floors upside down. The town and road signs had the name on the back
- The hobbit hole can be entered, and the Beehive has steps, a ceiling and stairs between its floors
- Loot spots at the hobbit holes, ferries, Chateau, Beehive and 20 Wellington containers were turned the wrong way, and two spots belonged to a plane wreck that isn't there
- 3,009 vanilla buildings stand at the height the official maps use, measured in game (`tools/seat_buildings.py`). About 940 houses were 2 to 5 m in the ground, and the wrecked ship hung in the air in five pieces. The 13 loot points an earlier pass had lifted in the 2B03 house, police station and hospital are back at their vanilla heights, because the buildings were too low, not the points
- Trees, bushes, street lamps, fences, power poles and signs sit on the ground. 369,281 plants had been seated half a cell off the true ground, 44,222 of them by over 2 m; 2,254 plants standing in the sea are gone (`tools/seat_plants.py`, `tools/seat_signs.py`)
- The 18 guard and control towers stood on steep mounds that an earlier pass had raised to meet them. The ground is back to its natural height with a level pad under each (`tools/level_towers.py`)
- Wooden bridges join deck to deck and their ramps reach the ground at both ends. Doubled bridges where two roads share a crossing are down to one, and a bridge that ran down a hillside is gone (`tools/seat_bridges.py`)
- The ground under all 376 km of road is evened out: roads are level from side to side, humps are gone and climbs are gentler. Streets leaning by more than 15% drop from 8.7% of their length to 0.3%, and highway humps of over 30 cm from 8.8% to 0.8%. Mountain passes stay steep (`tools/smooth_roads.py`)
- All 10,286 fence panels stood crosswise to their fence line; they now run along it and lean with the slope. Doubled panels and those in a road or through a building are gone, 404 street lamps and 277 railings are off the road, 45 buildings, tents, containers and wrecks no longer block one, and buildings that stood inside one another, such as the hangars at three airports, are moved apart or swapped for a smaller house (`tools/tidy_roads.py`)
- Highways, gravel roads and tracks outside the towns no longer have waist-high grass and forest litter growing on them (`tools/pave_roads.py`), and the highways are laid with DayZ's own asphalt pieces, with lane lines (`tools/lay_asphalt.py`)
- The railway lies on evened-out ground. Parts of the line north of Christchurch hung up to 4 m in the air (`tools/smooth_roads.py`)
- Garden fences are palings and farm fences are post and rail in place of thin wire (`tools/wood_fences.py`). The game leaves most of the map's own wall panels undrawn, though they still stop players, so a client script now draws the ones near the player (`scripts/5_Mission/AotearoaFences.c`, list from `tools/list_fences.py`)
- Highways that share a route were drawn twice and wove around each other. Each now follows one clean line with rounded bends, and SH1 no longer runs along the railway near Kaikoura (`tools/highways.py`). Asphalt pieces meet at the same height and close up on bends; the only stretches without them are the bridges (`tools/lay_asphalt.py`)
- About 18 km of highway along the coast sat within 1.7 m of the sea, some of it under water. It now runs on a low bank, the steepest climb on SH6 is eased, and side roads ramp up to the highways (`tools/road_banks.py`)
- The railway follows one line at stations, where it used to double back over itself, and runs onto 12 straight bridges at the right height; it used to pass beside them or through their girders (`tools/lay_rail.py`)
- 15 buildings, five of them stations, stand back from the highways, and their loot spots moved with them (`tools/clear_highways.py`)
- `structures/model.cfg` lists the part of the signs and food models that changes texture. Without it every town sign read Wellington in game

## 0.6.11 - 2026-11-26

### Added

- New Zealand clothing (`tools/nz_gear.py`): Swanndri Bush Shirt, Swanndri Ranger Jacket, Stubbies, Jandals, All Blacks Tee and a Canterbury Rugby Jersey, retextured vanilla clothes added to the loot alongside them
- Dynamic events (`tools/dynamic_events.py`), picked at random each restart: 2 Air New Zealand cargo plane crashes (from 10 sites), a stranded Interislander ferry with its lifeboat and freight on the beach (from 9), and 4 DOC hut stashes (from 16), each with its own loot
- L&P 1.5 L (`Aotearoa_LP_Bottle`), a 1.5 litre bottle in shops, schools, offices and the stashes
- Custom models, ready to build in Object Builder like the V can: a Wattie's 420 g tin for the three Wattie's flavours, the L&P 1.5 L bottle, and a Whittaker's 250 g block for the three Whittaker's bars (docs/CUSTOM_MODELS.md item 12)
- The bach, DOC hut, woolshed and dairy models are detailed and furnished (window and door trim, chimney, long drop, bunks with mattresses, shearing stands, wool bales, stocked shelves, a drinks fridge and more), and each has loot points (`mission/dayzOffline.aotearoa/mapgroupproto.aotearoa.xml`), which `pack.bat` adds to the server once the building's model is built
- A weekly Discord digest (`.github/workflows/discord-weekly.yml`, Sunday 9 am NZ time): the week's releases, their main changes and what's coming next

### Fixed

- The bach's roof sat 1 m too far forward, leaving the back of the house open to the sky, and the DOC hut's walls poked through its roof

### Changed

- `tools/drink_models.py` builds every custom food and drink model from one table, and each item on a model has its own texture (the V can's texture is now `data/food/models/v_energy.png`)

## 0.6.10 - 2026-11-26

### Fixed

- `build_all.bat` failed on Windows with every food texture "out of date". The generators drew text with Linux font files, so on Windows they fell back to Pillow's tiny built-in font. The fonts (DejaVu and Liberation, both free to redistribute) now ship in `tools/fonts/`, and every generator uses them, so labels, maps, signs and branding come out the same on any computer
- The food check now compares what drew each texture (the item, the drawing code and the fonts, recorded in `data/food/inputs.json`) instead of the pixels, which differ slightly between computers
- The player map's sea, lake and river names are in italics again (the italic font was missing, so they were in the fallback font)

## 0.6.9 - 2026-11-26

### Added

- V Energy (`Aotearoa_SodaCan_V`), a 500 ml can of the Kiwi guarana energy drink, in shops, schools, offices and the food stashes
- A custom model for it: a tall 500 ml can (`tools/drink_models.py` writes three LODs, the Geometry, the texture, the material and a render, and docs/CUSTOM_MODELS.md item 12 has the Object Builder steps). V uses the new can as soon as `structures/food/v_can/v_can.p3d` is committed, and a V-labelled vanilla can until then

## 0.6.8 - 2026-11-26

### Changed

- README setup refreshed for the food and drink, the food stashes, the work-in-progress food mod, releases and backups (Quick start, Files, Packing, Server setup and Regenerating)
- `build_all.bat` now checks the food textures and builds the work-in-progress food copy, and releases bump the work-in-progress mod's version too

## 0.6.7 - 2026-11-26

### Added

- Food stashes: eight crashed Countdown trucks on the state highways, the stock room behind every dairy and the pantry at each bach, holding New Zealand food and topped up every 45 minutes (`tools/food_stashes.py`, run by the server's `init.c`)
- Label templates for the work-in-progress food (`wip/food/templates/`): each pack's label at twice its size, with the hidden areas and a safe area marked, to draw real label artwork on

### Changed

- Food labels styled closer to the real packs: L&P's "World Famous in New Zealand" lozenge, Foxton's windmill, "Kiwi kids are Weet-Bix kids", Whittaker's gold rules and dog and cat paws on the pet food
- New Zealand food spawns where you'd expect it: snacks and fizzy in shops, schools and offices, milk powder and honey on farms, tinned fish on the coast, pet food on farms

## 0.6.6 - 2026-11-26

### Added

- `wip/food/`: a work-in-progress copy of the food and drink as a separate test mod (`@AotearoaFoodWIP`, `AotearoaWIP_*` classes, not in the loot), built by `tools/wip_food.py` and packed with `pack_mod.py --wip`. Label images dropped into `wip/food/labels/` (ignored by git) are fitted onto each pack's fronts

## 0.6.5 - 2026-11-26

### Added

- More New Zealand food and drink, replacing their vanilla items in the loot: Anchor Milk Powder, Airborne Mānuka Honey, Pump Water Bottle, Hellers Bacon, Tux Dog Food and Jellimeat (31 items in all)
- Release backups: every version's files are copied into a `release-archive` release after each release and weekly, and optionally mirrored to a second repo (`BACKUP_REPO` variable and `BACKUP_TOKEN` secret)
- Pre-release check: `tools/release.py` runs `nz_food.py --verify` first, and `preview/nz_food_layouts.png` shows every food texture with its vanilla layout outlined

## 0.6.4 - 2026-11-26

### Changed

- The rice packet is now Rice Risotto (`Aotearoa_RiceRisotto`), with arborio rice on the label. It replaces vanilla rice in the loot

### Added

- `tools/release.py` cuts a release from the Unreleased changelog notes, and `--revert-to vX.Y.Z` re-releases an older version's files as a new version
- `tools/backup_releases.py` backs up every release's files, notes and checksums outside GitHub
- The release workflow refuses to replace an existing release and publishes a `SHA256SUMS` file

## 0.6.3 - 2026-11-26

### Added
- Nine Steam Workshop screenshots (`workshop/screenshots/`, `tools/make_workshop_shots.py`), including a shop shelf of the New Zealand food, and a Discord release post (`workshop/discord_post.md`)
- New Zealand food and drink (`tools/nz_food.py`), 24 retextured vanilla items that replace the vanilla ones in the loot: L&P, Fresh Up Apple, Foxton Fizz Creaming Soda and Raspberry and Lift Plus cans; Bluebird Ready Salted, Salt & Vinegar and Chicken chips and Munchos Tomato; Griffin's Toffee Pops, Shrewsburys and Chocolate Thins and Pascall Pineapple Lumps; Whittaker's Creamy Milk, Dark Ghana and Peanut Slab; Sanitarium Weet-Bix; Wattie's Baked Beans, Spaghetti and Peach Slices; Sealord Tuna; Pams Sardines; Palm Corned Beef; Marmite. Tins keep their label once opened
- In-game test checklist (`docs/IN_GAME_TEST_CHECKLIST.md`)
- New Zealand loot pass, 75 items: NZDF Steyr AUGs, M4s and FALs at the bases; police Glocks; more hunting rifles, shotguns and farm ammo; mānuka honey and milk powder; fishing, fencing and tramping gear; gumboots, raincoats, wool jumpers and beanies. Handguns, the Desert Eagle and the AKM are rarer

### Changed
- Loot changes are built on the vanilla entries (`tools/vanilla_types.xml`, `tools/refresh_vanilla_types.py`), keeping vanilla lifetimes, quantities and shelf tags
- Civilian towns are tier 3 or lower and military areas reach 150 m past the bases (was 400 m): Palmerston North, Queenstown, Rakaia, Twizel, Lyttelton and Rakaia Huts are no longer tier 4

### Fixed
- Map labels no longer overlap on the player map, the map item and the towns preview (`tools/labelplace.py`): each name moves round its town or site until it's clear, crowded river and lake names are left off, and the map item uses NZ abbreviations (SLSC, Holiday Pk)
- The old loot changes spawned every New Zealand weapon fully loaded and every ammo box full, and dropped vanilla's shelf tags

## 0.6.2 - 2026-11-26

### Added
- "Designed by Keybro" and Keybrogaming.com in the corner of the in-game map screen on Aotearoa (`scripts/5_Mission/AotearoaMapMenu.c`, `gui/layouts/aotearoa_map_watermark.layout`)
- Steam Workshop preview image and description (`workshop/`), with the Discord link and the no-repack notice
- GitHub banner with "Designed by Keybro" and Keybrogaming.com (`.github/banner.png`), in the README and for the repo's social preview
- Commits, pull requests and releases post to Discord (`.github/workflows/discord.yml`, secret `DISCORD_WEBHOOK`)
- The map checks make sure every spawner class, Terrain Builder template and starting gear item exists in DayZ, using lists from Sam's DayZ Object Finder (`tools/dayz_classes.txt`, `tools/dayz_models.txt`; refresh with `tools/refresh_object_list.py`)
- The world's own navmesh settings, keeping the South and Stewart Islands (`filterIsolatedIslands = 0`)
- Takistan pines and cycads, and Livonia buildings, from the DLC data; the Terrain Builder guide lists the DLC template libraries

### Fixed
- `config/names.hpp` was missing a closing brace, which stopped the config from building
- Buildings and props with class names DayZ does not have, so they never spawned: warehouses (now `Land_Factory_Small`), power poles, churches, tanks, the transformer and the trader fences
- About 125,000 trees, rocks, guardrails, rail bridges and props used Terrain Builder templates that do not exist
- The Interislander wreck's lifeboat used the wrong model name
- The terrain inherited the Chernarus 2D map overlay (`userMapPath`) and navmesh
- Chernarus-only mission files (area flags, dirt and fruit clusters, underground triggers) were merged into the server mission; `cfgEffectArea.json` is now named as DayZ expects, so Linux servers no longer load the Chernarus gas zones
- Sakhal surface materials Terrain Builder could not open (`sa_volcanic_red.rvmat` and others) replaced with Chernarus ones
- Artillery sounds played over land; they now come from offshore

## 0.6.1 - 2026-11-25

### Added
- "Designed by Keybro" and Keybrogaming.com watermarks on the loading screens, map picture, player map and map item (`tools/watermark.py`), and the credit in both mods' descriptions

## 0.6.0 - 2026-11-25

### Added
- New Zealand weather and seasons from the mod's world scripts: months follow the server date, with NZ monthly temperatures, short winter and long summer days, 4 degrees colder per 100 m, westerly rain, a changeable spring and light snow in winter storms. Mild sea, lake and river temperatures
- Event groups (`cfgeventgroups.xml`): five military convoys round each base, police roadblocks on the highway into every city and town, 34 pile-ups on State Highway 1 and the other highways, and twelve derailed trains on the main lines (three military)
- Set pieces from vanilla objects (`tools/setpieces.py`): the Sky Tower, a Harbour Bridge, Parliament Buildings, ChristChurch Cathedral in ruins, the Interislander wreck off Wellington and a Hercules crash near Ōhakea. On the 2D map, the player map and the map item
- Bigger military bases at Waiouru, Burnham, Linton and Ōhakea, and the Waiouru Ammunition Area: bunkers inside a static gas zone with hard army infected
- Dynamic gas zones at the bases, airfields, industrial sites and ports, and in the back country
- Police, medic, firefighter and priest infected at police stations, hospitals, fire stations and churches
- Motorbikes in towns and at baches, holiday parks, surf clubs and huts; plank piles at farms, industrial sites, huts, stations and ports
- `pack.bat --setpieces-in-wrp` for once the set pieces are built into the world

### Changed
- Wildlife: no wolves, bears, roe deer or foxes. More sheep, red deer, goats, cattle and wild pigs; red deer mostly in the high bush and goats on steep country
- More heli crashes, convoys, police situations and trains, and the vanilla police car wrecks switched on
- Chateau Tongariro is vanilla's grand hotel

### Fixed
- Military convoys spawned nothing (their positions had no group)
- Military infected used a zone name DayZ does not have, so no soldiers spawned at the bases
- Building rotations in the generated `mapgrouppos.xml` were mirrored, so loot could spawn outside the walls

## 0.5.0 - 2026-11-25

### Added
- In-game map item: a new mod, `@AotearoaMap`, with the class `AotearoaMap` (built on `ChernarusMap`). It has its own cover, a labelled sheet with the 1 km grid, and a legend listing every town and named place with its grid square. It takes over the vanilla map's loot spawns. `pack.bat` packs, signs and loads it; pass `--no-map-item` to leave it out
- Every starting gear preset carries the map, and each trading post has a navigation stall selling it, plus compasses, binoculars, chemlights and torches (Expansion market and trader files, TraderPlus price snippet)
- 2D map labels for 24 rivers, 16 peaks and ranges, 15 lakes, 13 seas, bays and harbours, and the 19 railway stations (`tools/labels.py`). They also appear on the player map and the map item
- Rakaia township on SH1 and the Main North Line, on the north bank of the Rakaia River
- Rakaia Huts, the fishing settlement at the Rakaia river mouth, with baches, sheds and a gravel lane
- Sign model hand-off: `docs/models/SIGNS_BRIEF.md`, the two sign materials and a dimensioned reference sheet (`tools/sign_handoff.py`)
- A map item zip on each release; the models zip now has the sign reference sheet

### Changed
- Loot is scaled to the map's loot points (52% of Chernarus's), so each building holds about as much as on Chernarus. `pack.bat --vanilla-loot` keeps vanilla amounts
- Farm utes fill any land more than 1 km from a vehicle (worst gap 1.7 km, now 1.06 km)
- The world sets its own map name and textures, so a vanilla `ChernarusMap` shows Aotearoa too
- Map labels use the location types DayZ's map styles (`Capital`, `City`, `Village`, `Local`)

### Fixed
- Trader site grid squares in `mission/mods/README.md` now count from the north, like the in-game map

## 0.4.0 - 2026-11-25

### Added
- Road signs: green place-name signs on every road into a town (with Māori names), State Highway shields, 50 and 100 km/h signs, Give Way and One Lane Bridge signs. That's 790 signs, generated with their textures and config; the two simple sign models are made from `docs/models/`
- Ready-to-import blockout models for a Kiwi bach, DOC hut, woolshed and corner dairy (`tools/make_models.py`), with tiling textures and config classes
- Trader sites for server mods: Waikato, Central Plateau and Rakaia trading posts with safe zones, and a Mackenzie black market. Fenced compounds of vanilla objects, DayZ Expansion trader NPCs, trader zones, safe zone and spawn region snippets, and TraderPlus snippets; `pack.bat --traders`, `--expansion` and `--traderplus`
- Balance and performance report (`tools/balance_report.py`, `docs/BALANCE_REPORT.md`)
- A models zip on each release (sign and building OBJ files and textures)

### Changed
- Farm utes and trucks on the back roads and farm tracks; no land is more than 1.5 km from a vehicle spawn (was 2.6 km)
- No vehicle spawns inside a safe zone

## 0.3.0 - 2026-11-25

### Added
- North Island Main Trunk and Main North Line railways with 18 stations
- 45 hamlets joined by gravel back roads
- Interislander ferry terminals at Wellington and Picton, 16 boat ramps, surf clubs, holiday parks, baches and DOC huts
- Landmarks: Milford Sound, Aoraki / Mount Cook Village, Chateau Tongariro, Waitomo Caves, Huka Falls, Church of the Good Shepherd, Moeraki Boulders and Stirling Point
- Town detail (street lamps, bus stops, back fences, garden trees) and abandoned cars
- New Zealand starting gear, server messages and rules, launch scripts, ban and whitelist files, BattlEye RCon config
- `pack.bat`: one-click packing, signing and a ready server folder, with easy / normal / hard difficulty
- Logo, icons, loading screens and map picture; printable player map
- Map checks on GitHub, a P: drive model checker, a Terrain Builder walkthrough and plans for custom models

### Fixed
- The building spawner files are no longer loaded by default; the buildings are already in the world, so they appeared twice

## 0.2.0 - 2026-11-25

### Added
- Terrain grown to 25.6 km, with raised volcanic cones for Ruapehu, Ngauruhoe, Tongariro and Taranaki
- Taranaki and Waikato towns, Linton Army Camp, Hamilton as a major city, Eltham
- Industrial plants (Fonterra Whareroa and Eltham, Marsden Point, Huntly, Glenbrook, Kinleith, Tiwai Point), Devonport Naval Base, Cape Reinga lighthouse
- World detail: bridges, lake water planes, power lines, guardrails, farm fences, hedgerows and rocks
- Loot positions and tiers, New Zealand loot changes, animal herds and weather

### Changed
- New Zealand back in its true north-up shape, stretched 1.4 times east-west

## 0.1.0 - 2026-11-24

### Added
- 20 km terrain from real New Zealand elevation data, surface mask and satellite texture
- 42 towns and bases with bilingual labels
- Lakes and rivers, state highways and town streets, points of interest and forests
- World config, mod files, server mission generator and Windows build scripts
