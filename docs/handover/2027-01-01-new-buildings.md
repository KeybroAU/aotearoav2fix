# Handover: new NZ buildings, green ground and railway bends

1 January 2027, 9 pm, Brisbane time. Harri asked for the tidy-up to go on, and for the new buildings to go on the map once done. In Harri's local copy (`E:\Aotearoa_Play`). Uploaded to Aotearoa Fix as 0.6.22 on 2 January 2027, 4:06 pm, with the walked building pack from `E:\aotearoa_models\release\2027-01-02` (new A380). The live 0.6.21 is kept in `E:\aotearoa_backups\20270102_live_0621`. The pathing was not rebuilt for the plane's small shape changes, and the townhouse stair rail can catch players; both belong in the next build.

## What changed

- 84 new pieces on the map: 18 service stations, ten gang pads (one or two a town), eight townhouse rows, 16 brick houses, three Baldwin houses in Dunedin, gold mines at 18976, 18908 and 11246, 9737, and an A380 at 16595, 20532. The rest are signs and props. Te Anau and Kaikoura had no room for a Ponga station.
- NZ police cars at the lone police car event and at all 66 police wrecks in roadblocks and pile-ups.
- Loot points of all NZ buildings and the Sky Tower turned a quarter turn, from the corrected building pack. 0.6.21 and older have the fault.
- Five random spawn spots that sat on the new lots are gone.
- 914 ground tiles are a natural green.
- Railway bends use short track pieces. 11 of 13 stations moved off the tracks.
- Tilted fences, railings and track drawn by the client script leaned the wrong way on slopes. Fixed. The script also draws the fuel price signs, which the game leaves out.

## How to run it again

From `tools`, on a copy of the world file, with `PYTHONUTF8=1`:

1. `green_ground.py`
2. `lay_rail.py`, `seat_stations.py`, `clear_highways.py`
3. `place_new_buildings.py WORLD.wrp mapgrouppos.xml PLACEMENT.json --write` (safe to rerun)
4. `clear_spawns.py WORLD.wrp PLACEMENT.json MISSION --write`, then `list_fences.py`
5. `E:\aotearoa_repair\build_nz.ps1`

`PLACEMENT.json` is `E:\aotearoa_repair\nz_src\buildings\server\placement.json`.

## Backup

`E:\aotearoa_backups\20270101_buildings_before` and `20270101_green_before` hold everything from before. The finished world file, pathing, mission and building pack are in `20270101_buildings_after`.

## Checked

- 33 spots in game on the final pack: 94 frames a second at the lowest. Signs draw, both mines stand well, buildings are level and face the road.
- On a running server, every placed service station, pad, house, mine and the A380 held 2 to 15 items, and 26 police cars had spawned with items in or around them.

## Not checked

- Walking through the new buildings. The models thread does that.
- Infected around the new buildings, and a server with other players.

## Still wrong

- Railway lines meet at sharp corners at 10397, 6391; 17872, 18972; 18053, 16682; 12158, 7455 and 18546, 13900. Short pieces beside some stations show no gravel.
- Long grass grows in rows at Auckland Airport, round the A380.
- Rivers are only painted on the ground.
- The older faults listed in `2027-01-01-polish.md` from the kauri down.

## Servers

Hosted servers need all the changed mission files: `mapgrouppos.xml`, `mapgroupproto.xml`, `cfgeventgroups.xml`, `cfgeventspawns.xml`, `db/events.xml` and `db/types.xml`.
