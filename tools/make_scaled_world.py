"""Make a bare, scaled copy of the world to try a different map size in game.

Takes the packed-ready world on the work drive and writes a separate terrain with the same 4096 height
points set further apart. The ground, surface tiles and ground picture are stretched to match, and nearly
all objects are left out. The real map's files are only read.

    python make_scaled_world.py [--cell 7.5] [--source P:\\maps\\aotearoa] [--out P:\\maps\\aotea30k] [--no-paa] [--pack]

Everything lands in --out: config.cpp, world, data\\layers, and mission\\dayzOffline.aotea30k. The test
terrain has its own name (aotea30k), so it can sit beside the real one. The name must be as long as
"aotearoa", because the paths inside the world file are swapped in place.
"""
from __future__ import annotations

import argparse
import csv
import os
import re
import shutil
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

import wrp

OLD, NEW = "aotearoa", "aotea30k"
assert len(OLD) == len(NEW)
REPO = Path(__file__).resolve().parents[1]
TILES, TILE_PX = 64, 512
OLD_SIZE = wrp.GRID * wrp.CELL
# Places to look at: the far ends of the land, a mid-map town and the mountains.
STOPS = ["Auckland", "Kaitāia", "Gisborne", "Wellington", "Christchurch", "Queenstown", "Te Anau", "Invercargill"]
KEEP_NEAR_STOP = 40  # vanilla objects kept at each stop, to judge jitter, collision and pathing


def rename(raw: bytes) -> bytes:
    return re.sub(rb"(?i)maps\\" + OLD.encode() + rb"(?=\\)", lambda _: b"maps\\" + NEW.encode(), raw)


def stops() -> list[tuple[str, float, float]]:
    rows = {r["name"]: r for r in csv.DictReader((REPO / "source" / "towns.csv").open(encoding="utf-8"))}
    return [(n, float(rows[n]["x"]), float(rows[n]["y"])) for n in STOPS]


def write_world(source: Path, out: Path, cell: float) -> None:
    w = wrp.World(source)
    grid = struct.pack("<I", wrp.GRID)
    at = [i for i in range(4, 24, 4) if w.prefix[i:i + 4] == struct.pack("<f", wrp.CELL)]
    if len(at) != 1 or grid not in w.prefix[4:24]:
        sys.exit(f"Unexpected world header: {w.prefix[:24].hex(' ')}")
    f = cell / wrp.CELL
    heights_end = 24 + wrp.GRID ** 2 * 4
    head = bytearray(w.prefix[:24])
    head[at[0]:at[0] + 4] = struct.pack("<f", cell)
    w.prefix = bytes(head) + w.prefix[24:heights_end] + rename(w.prefix[heights_end:])
    w.tail = rename(w.tail)
    vanilla = [o for o in w.objs if o["path"].lower().startswith("dz\\")]
    keep = {}
    for _, x, z in stops():
        near = sorted(vanilla, key=lambda o: (o["m"][9] - x) ** 2 + (o["m"][11] - z) ** 2)
        keep.update({id(o): o for o in near[:KEEP_NEAR_STOP]})
    total = len(w.objs)
    w.objs = list(keep.values())
    for o in w.objs:
        o["m"][9] *= f
        o["m"][11] *= f
    out.parent.mkdir(parents=True, exist_ok=True)
    w.save(out)
    print(f"  world: {wrp.GRID} points at {cell:g} m = {wrp.GRID * cell:g} m, kept {len(w.objs)} of {total} objects")


def scale_rvmat(text: str, i: int, j: int, step: float, border: float, size: float) -> str:
    """Point tile (i from the west, j from the north) at its place on the bigger map."""
    old_step = OLD_SIZE / TILES
    old_border = (TILE_PX - old_step) / 2
    old = (old_border - old_step * i, OLD_SIZE + old_border - old_step * j)
    new = (border - step * i, size + border - step * j)
    found = 0

    def swap(m: re.Match) -> str:
        nonlocal found
        x, y = (float(v) * TILE_PX for v in m[1].split(",")[:2])
        if (x, y) == (0, 0):
            return m[0]  # the detail textures' own transforms
        if abs(x - old[0]) > 0.1 or abs(y - old[1]) > 0.1:
            sys.exit(f"Tile {i:03}_{j:03} is not where a {OLD_SIZE:g} m map puts it: {x}, {y}, expected {old}")
        found += 1
        return f"pos[]={{{new[0] / TILE_PX:.9g},{new[1] / TILE_PX:.9g},0}}"

    text = re.sub(r"pos\[\]=\{([^}]*)\}", swap, text)
    if found != 2:
        sys.exit(f"Tile {i:03}_{j:03}: expected 2 map transforms, found {found}")
    return re.sub(rf"(?i)maps\\{OLD}(?=\\)", lambda _: f"maps\\{NEW}", text)


def write_layers(source: Path, out: Path, cell: float) -> None:
    size = wrp.GRID * cell
    step = size / TILES
    border = (TILE_PX - step) / 2
    if border < 8:
        sys.exit(f"A {size:g} m map needs more than {TILES} x {TILES} tiles at 1 m per pixel. Use the full build for that.")
    out.mkdir(parents=True, exist_ok=True)
    mats = [p for p in source.iterdir() if p.suffix.lower() == ".rvmat"]
    for p in mats:
        raw = p.read_bytes()
        if raw[:4] == b"\0raP":
            sys.exit(f"{p} is binarized. Point --source at the editable layers.")
        i, j = (int(v) for v in re.match(r"(?i)p_(\d+)-(\d+)_", p.name).groups())
        (out / p.name).write_bytes(scale_rvmat(raw.decode("latin-1"), i, j, step, border, size).encode("latin-1"))

    f = cell / wrp.CELL
    old_border = (TILE_PX - OLD_SIZE / TILES) / 2
    a = old_border - border / f
    box = (a, a, a + TILE_PX / f, a + TILE_PX / f)
    pngs = [p for p in source.iterdir() if re.match(r"(?i)[sm]_\d+_\d+_.*\.png$", p.name)]
    if not pngs:
        sys.exit(f"No S_ or M_ .png tiles in {source}")

    def one(p: Path) -> None:
        im = Image.open(p)
        if im.size != (TILE_PX, TILE_PX):
            sys.exit(f"{p.name} is {im.size}, expected {TILE_PX} x {TILE_PX}")
        # Mask colours pick the surface, so they must not be blended.
        how = Image.NEAREST if p.name[0] in "mM" else Image.BICUBIC
        im.resize((TILE_PX, TILE_PX), how, box=box).save(out / p.name, compress_level=1)

    with ThreadPoolExecutor(os.cpu_count()) as pool:
        list(pool.map(one, pngs))
    print(f"  layers: {len(mats)} materials, {len(pngs)} tiles, {step:g} m apart with a {border:g} m border")


def block(text: str, name: str) -> str:
    """The body of a config class, braces included."""
    start = text.index("{", re.search(rf"class {name}\b[^;{{]*\{{", text).start())
    depth = 0
    for k in range(start, len(text)):
        depth += {"{": 1, "}": -1}.get(text[k], 0)
        if depth == 0:
            return text[start:k + 1]
    sys.exit(f"Unclosed class {name} in config.cpp")


def write_config(out: Path, cell: float) -> None:
    cfg = (REPO / "config.cpp").read_text(encoding="utf-8")
    f, size = cell / wrp.CELL, wrp.GRID * cell
    nav = block(cfg, "Navmesh").replace(f"\\maps\\{OLD}\\navmesh\\{OLD}.nm", f"\\maps\\{NEW}\\navmesh\\{NEW}.nm")
    assert NEW in nav, "navmeshName has changed in config.cpp"
    nav = re.sub(r"seedPosition\[\] = \{(\d+), 0, (\d+)\};.*",
                 lambda m: f"seedPosition[] = {{{int(m[1]) * f:g}, 0, {int(m[2]) * f:g}}};", nav)
    (out / "config.cpp").write_text(f"""// Made by tools/make_scaled_world.py. A bare size test, not for release.
class CfgPatches
{{
	class {NEW}
	{{
		units[] = {{}};
		weapons[] = {{}};
		requiredVersion = 0.1;
		requiredAddons[] = {{"DZ_Data", "DZ_Scripts", "DZ_Structures", "DZ_Worlds_Chernarusplus_World"}};
	}};
}};
class CfgWorldList
{{
	class {NEW} {{}};
}};
class CfgWorlds
{{
	class CAWorld;
	class ChernarusPlus: CAWorld {{}};
	class {NEW}: ChernarusPlus
	{{
		description = "Map size test";
		worldName = "maps\\{NEW}\\world\\{NEW}.wrp";
		mapSize = {size:g};
		centerPosition[] = {{{size / 2:g}, {size / 2:g}, 142}};
		newRoadsShape = "";
		userMapPath = "";
		latitude = 41.5;
		longitude = 172.6;
		startDate = "15/01/2027";
		startTime = "10:00";
		class Navmesh
		{nav};
		class Names {{}};
		clutterGrid = 1.0;
		clutterDist = 125.0;
		noDetailDist = 40.0;
		fullDetailDist = 15.0;
		class UsedTerrainMaterials
		{block(cfg, "UsedTerrainMaterials")};
	}};
}};
""", encoding="utf-8")
    (out / "$PBOPREFIX$").write_text(f"maps\\{NEW}\n")


def write_mission(out: Path, cell: float) -> None:
    """No loot or saved state: a player who is moved round the map, with a few infected at each stop."""
    f, size = cell / wrp.CELL, wrp.GRID * cell
    spots = [(n, x * f, z * f) for n, x, z in stops()]
    spots += [("far NE sea corner", size - 150, size - 150), ("far SW sea corner", 150, 150)]
    adds = "\n".join(f'\t\tm_Names.Insert("{n.encode("ascii", "ignore").decode()}"); m_Spots.Insert("{x:.0f} 0 {z:.0f}");'
                     for n, x, z in spots)
    folder = out / "mission" / f"dayzOffline.{NEW}"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "init.c").write_text(f"""// Made by tools/make_scaled_world.py. Moves the player to a new spot every 40 seconds.
void main()
{{
	GetGame().GetWorld().SetDate(2027, 1, 15, 10, 0);
}}

class CustomMission: MissionServer
{{
	ref array<string> m_Names = new array<string>;
	ref array<vector> m_Spots = new array<vector>;
	int m_Next;

	override void OnInit()
	{{
		super.OnInit();
{adds}
		GetGame().GetCallQueue(CALL_CATEGORY_GAMEPLAY).CallLater(NextSpot, 40000, true);
	}}

	void NextSpot()
	{{
		array<Man> players = new array<Man>;
		GetGame().GetPlayers(players);
		if (players.Count() == 0)
			return;
		int i = m_Next % m_Spots.Count();
		m_Next++;
		vector p = m_Spots[i];
		p[1] = Math.Max(GetGame().SurfaceY(p[0], p[2]), 0) + 0.5;
		foreach (Man man : players)
		{{
			man.SetAllowDamage(false);
			man.SetPosition(p);
		}}
		for (int k = 0; k < 4; k++)
		{{
			vector q = Vector(p[0] + 15 + k * 3, 0, p[2] + 15);
			q[1] = GetGame().SurfaceY(q[0], q[2]);
			if (q[1] > 0.3)
				GetGame().CreateObject("ZmbM_FarmerFat_Brown", q, false, true, true);
		}}
		Print("[SizeTest] " + m_Names[i] + " at " + p.ToString());
	}}

	override PlayerBase CreateCharacter(PlayerIdentity identity, vector pos, ParamsReadContext ctx, string characterName)
	{{
		vector start = m_Spots[0];
		start[1] = GetGame().SurfaceY(start[0], start[2]);
		Entity ent = GetGame().CreatePlayer(identity, characterName, start, 0, "NONE");
		Class.CastTo(m_player, ent);
		GetGame().SelectPlayer(identity, m_player);
		return m_player;
	}}
}};

Mission CreateCustomMission(string path)
{{
	return new CustomMission();
}}
""")
    print("  stops: " + ", ".join(f"{n} {x:.0f} {z:.0f}" for n, x, z in spots))


def convert(out: Path) -> None:
    import pack_mod

    exe = pack_mod.tool(pack_mod.find_tools(None), "ImageToPAA", "ImageToPAA.exe")
    pngs = [p for p in (out / "data" / "layers").glob("*.png")]

    def one(p: Path) -> None:
        paa = p.with_suffix(".paa")
        res = subprocess.run([str(exe), str(p), str(paa)], capture_output=True)
        if not paa.exists():
            sys.exit(f"ImageToPAA failed on {p.name}: {res.stdout[-300:]!r}")

    with ThreadPoolExecutor(os.cpu_count()) as pool:
        list(pool.map(one, pngs))
    print(f"  converted {len(pngs)} tiles to .paa")


def pack(out: Path) -> None:
    """Pack into <out>\\dist\\@SizeTest. Run again after the navmesh is made."""
    import pack_mod

    stage = Path("P:/temp/aotea30k_pack")
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True)
    for name in ("config.cpp", "$PBOPREFIX$"):
        shutil.copy2(out / name, stage / name)
    for name in ("data", "world", "navmesh"):
        if (out / name).exists():
            shutil.copytree(out / name, stage / name, ignore=shutil.ignore_patterns("*.png"))
    if not (out / "navmesh" / f"{NEW}.nm").exists():
        print("  no navmesh yet: infected will stand still")
    addons = out / "dist" / "@SizeTest" / "addons"
    addons.mkdir(parents=True, exist_ok=True)
    include = stage.parent / "aotea30k_include.txt"
    include.write_text(pack_mod.COPY_DIRECT)
    tools = pack_mod.find_tools(None)
    pack_mod.run([pack_mod.tool(tools, "AddonBuilder", "AddonBuilder.exe"), pack_mod.p_path(stage), pack_mod.p_path(addons),
                  "-clear", "-packonly", f"-prefix=maps\\{NEW}", f"-include={pack_mod.p_path(include)}",
                  f"-temp={pack_mod.addon_temp('aotea30k')}"])
    made = addons / f"{stage.name}.pbo"
    pack_mod.assert_packed(tools, made)
    made.replace(addons / f"{NEW}.pbo")
    print(f"  packed {addons / (NEW + '.pbo')}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cell", type=float, default=7.5, help="metres between height points (default 7.5, a 30720 m map)")
    ap.add_argument("--source", type=Path, default=Path(r"P:\maps\aotearoa"))
    ap.add_argument("--out", type=Path, default=Path(r"P:\maps") / NEW)
    ap.add_argument("--no-paa", action="store_true", help="skip converting the tiles to .paa")
    ap.add_argument("--pack", action="store_true", help="only pack what is already in --out")
    args = ap.parse_args()
    if args.out.resolve() == args.source.resolve():
        sys.exit("--out must not be the real map's folder")
    if args.pack:
        return pack(args.out)
    args.out.mkdir(parents=True, exist_ok=True)
    write_world(args.source / "world" / f"{OLD}.wrp", args.out / "world" / f"{NEW}.wrp", args.cell)
    write_config(args.out, args.cell)
    write_mission(args.out, args.cell)
    write_layers(args.source / "data" / "layers", args.out / "data" / "layers", args.cell)
    if not args.no_paa:
        convert(args.out)


if __name__ == "__main__":
    main()
