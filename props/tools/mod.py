"""Write the mod's own files from what build.py made: config.cpp, model.cfg, loot groups, sizes, room layouts.

    python mod.py
"""
import json
import math
from pathlib import Path

import sets

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "KeybroNZProps"
SINGLE = ROOT / "pictures" / "single"

# How loot is set out for each prop: where it belongs, what kinds of thing. Names are DayZ's own.
HOME = (["Village", "Town"], ["food", "tools", "clothes", "containers"])
USE = {
    "tin_boat": (["Coast", "Village"], ["tools", "containers", "food"]), "honesty_stall": (["Farm", "Village"], ["food", "containers"]),
    "long_drop": (["Hunting", "Village"], ["tools", "clothes"]), "picnic_table": (["Hunting", "Village"], ["food", "tools", "containers"]),
    "bunk_bed": (["Hunting", "Village"], ["clothes", "containers", "tools", "food"]), "double_bed": (["Village", "Town"], ["clothes", "containers"]),
    "wardrobe": (["Village", "Town"], ["clothes", "containers"]), "drawers": (["Village", "Town"], ["clothes", "tools"]), "laundry_tub": (["Village", "Town"], ["tools", "clothes"]),
    "water_cylinder": (["Village", "Town"], ["clothes", "tools"]), "log_burner": (["Village", "Town"], ["tools", "food"]),
}
OPENS = {"farm_gate": ("the gate", "doorMetalSmall", 100), "long_drop": ("the dunny", "doorWoodSmall", -105)}


def info():
    return [json.loads(f.read_text()) for f in sorted(SINGLE.glob("*.json"))]


def loot_point(p):
    """DayZ's server turns loot spots a quarter turn from the model: a building facing heading 90 is listed there with angle 0."""
    x, y, z = p
    return z, y, -x


def main():
    items = info()
    units = ",\n".join(f'\t\t\t"Land_{i["name"]}"' for i in items)
    c = f"""// Written by tools/mod.py. Change the props there, not here.
class CfgPatches
{{
	class KeybroNZProps
	{{
		units[] =
		{{
{units}
		}};
		weapons[] = {{}};
		requiredVersion = 0.1;
		requiredAddons[] = {{"DZ_Data", "DZ_Structures", "KeybrosCore"}};
	}};
}};

class CfgMods
{{
	class KeybroNZProps
	{{
		dir = "KeybroNZProps";
		name = "Keybro NZ Props";
		author = "KeybroAU";
		version = "0.1";
		type = "mod";
	}};
}};

class CfgVehicles
{{
	class HouseNoDestruct;
"""
    for i in items:
        short = i["name"][8:]
        c += f'\tclass Land_{i["name"]}: HouseNoDestruct\n\t{{\n\t\tscope = 1;\n\t\tdisplayName = "{i["title"]}";\n\t\tmodel = "\\KeybroNZProps\\data\\{i["name"]}.p3d";\n'
        if short in OPENS:
            what, snd, _ = OPENS[short]
            c += f"""		class Doors
		{{
			class Doors1
			{{
				displayName = "{what}";
				component = "Doors1";
				soundPos = "doors1_action";
				animPeriod = 1.2;
				initPhase = 0;
				initOpened = 0.4;
				soundOpen = "{snd}Open";
				soundClose = "{snd}Close";
				soundLocked = "{snd}Rattle";
				soundOpenABit = "{snd}OpenABit";
			}};
		}};
"""
        c += "\t};\n"
    c += "};\n"
    (MOD / "config.cpp").write_text(c, encoding="utf-8", newline="\n")

    m = """// Written by tools/mod.py. Binarize reads it when the mod is packed.
class CfgSkeletons
{
	class Default
	{
		isDiscrete = 1;
		skeletonInherit = "";
		skeletonBones[] = {};
	};
	class nz_prop_door: Default
	{
		skeletonBones[] = {"doors1", ""};
	};
};
class CfgModels
{
	class Default
	{
		sections[] = {};
		sectionsInherit = "";
		skeletonName = "";
	};
"""
    for i in items:
        short = i["name"][8:]
        if short in OPENS:
            m += f"""	class {i["name"]}: Default
	{{
		skeletonName = "nz_prop_door";
		class Animations
		{{
			class Doors1
			{{
				type = "rotation";
				source = "Doors1";
				selection = "doors1";
				axis = "doors1_axis";
				memory = 1;
				minValue = 0;
				maxValue = 1;
				angle0 = 0;
				angle1 = {math.radians(OPENS[short][2]):.4f};
			}};
		}};
	}};
"""
        else:
            m += f"\tclass {i['name']}: Default {{}};\n"
    (MOD / "data" / "model.cfg").write_text(m + "};\n", newline="\n")
    (MOD / "mod.cpp").write_text('name = "Keybro NZ Props";\nauthor = "KeybroAU";\noverview = "New Zealand farm, roadside and household pieces for the Aotearoa map.";\nversion = "0.1";\n', newline="\n")

    x = ['<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>', "<prototype>"]
    for i in items:
        if not i["loot"]:
            continue
        use, cats = USE.get(i["name"][8:], HOME)
        n = len(i["loot"])
        x.append(f'    <group name="Land_{i["name"]}" lootmax="{min(2, n)}">')
        x += [f'        <usage name="{u}" />' for u in use]
        for kind, tag in (("shelves", "shelves"), ("floor", "floor")):
            pts = [q for q in i["loot"] if q[3] == kind]
            if not pts:
                continue
            x.append(f'        <container name="loot{kind.capitalize()}" lootmax="{min(2, len(pts))}">')
            x += [f'            <category name="{k}" />' for k in cats] + [f'            <tag name="{tag}" />']
            for p, r, h, _ in pts:
                a, b, d = loot_point(p)
                x.append(f'            <point pos="{a:.3f} {b:.3f} {d:.3f}" range="{r:.3f}" height="{h:.3f}" flags="32" />')
            x.append("        </container>")
        x.append("    </group>")
    (ROOT / "server").mkdir(exist_ok=True)
    (ROOT / "server" / "mapgroupproto_nz_props.xml").write_text("\n".join(x) + "\n</prototype>\n", newline="\n")

    sizes = {i["name"]: {k: i[k] for k in ("title", "size", "min", "max", "triangles")} for i in items}
    (ROOT / "server" / "sizes.json").write_text(json.dumps(sizes, indent=1).replace("\n   ", "").replace("\n  ]", "]"), newline="\n")
    rooms = {}
    for name, (size, things) in sets.SETS.items():
        rooms[name] = {"room_width_x": size[0], "room_depth_z": size[1],
                       "things": [{"class": "Land_nz_prop_" + t, "x": round(-px, 3), "y": round(pz, 3), "z": round(-py, 3), "heading": round(-yaw % 360, 1)} for t, px, py, pz, yaw in things]}
    (ROOT / "server" / "room_sets.json").write_text(json.dumps(rooms, indent=1), newline="\n")
    print(f"{len(items)} props, {sum(bool(i['loot']) for i in items)} with loot, {len(rooms)} room sets")


if __name__ == "__main__":
    main()
