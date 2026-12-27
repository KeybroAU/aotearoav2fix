"""Make the Aotearoa mission loot groups match the buildings that are actually on the map."""

from __future__ import annotations

import re
from pathlib import Path

MISSING_TYPES = (
    "CeramicPot_Black",
    "CeramicPot_Gray",
    "CeramicPot_Natural",
    "CeramicPot_White",
    "ChristmasTree",
    "Static_FrozenScientist_DE",
    "ZmbM_takiCitizenUrbanB_BlueBright",
)

# Placed farm and rural buildings. Hunting loot had no building with the Hunting usage,
# and these farm containers had no food category or shelf tag.
FARM_GROUPS = (
    "Land_Farm_CowshedA",
    "Land_Shed_W4",
    "Land_Barn_Metal_Big",
    "Land_Barn_Wood1",
    "Land_Barn_Brick1",
    "Land_Barn_Brick2",
    "Land_Workshop1",
    "Land_City_Store",
)

PRISON_GROUPS = ("Land_Mil_Guardhouse1", "Land_Mil_Guardhouse2")

PRESET_REPLACEMENTS = (
    ('<item name="Flaregun" chance="0.01" />', '<item name="MakarovIJ70" chance="0.01" />'),
    (
        """		<cargo chance="1.0" name="Xmas_Ammo_Small">
			<item name="Ammo_Flare" chance="0.01" />
			<item name="Ammo_FlareRed" chance="0.01" />
			<item name="Ammo_FlareGreen" chance="0.01" />
			<item name="Ammo_FlareBlue" chance="0.01" />
		</cargo>""",
        """		<cargo chance="1.0" name="Xmas_Ammo_Small">
			<item name="Ammo_9x19" chance="0.01" />
			<item name="Ammo_380" chance="0.01" />
			<item name="Ammo_45ACP" chance="0.01" />
			<item name="Ammo_12gaPellets" chance="0.01" />
		</cargo>""",
    ),
)


def _group_span(text: str, name: str) -> tuple[int, int] | None:
    start = text.find(f'<group name="{name}"')
    if start < 0:
        return None
    end = text.find("</group>", start)
    if end < 0:
        return None
    return start, end + len("</group>")


def _ensure_usage(block: str, usage: str) -> str:
    if f'<usage name="{usage}"' in block:
        return block
    needle = "<container "
    at = block.find(needle)
    if at < 0:
        at = block.find("<dispatch")
    if at < 0:
        return block
    return block[:at] + f'\t\t\t\t<usage name="{usage}" />\n\t\t\t\t' + block[at:]


def _ensure_container_tag(block: str, tag: str, category: str | None = None) -> str:
    def fix(match: re.Match) -> str:
        body = match.group(0)
        if category and f'<category name="{category}"' not in body:
            body = body.replace("<tag ", f'<category name="{category}" />\n\t\t\t\t\t\t<tag ', 1)
            if f'<category name="{category}"' not in body:
                body = body.replace("</container>", f'\t\t\t\t\t\t<category name="{category}" />\n\t\t\t\t</container>', 1)
        if f'<tag name="{tag}"' not in body:
            if "<tag " in body:
                body = body.replace("<tag ", f'<tag name="{tag}" />\n\t\t\t\t\t\t<tag ', 1)
            elif "<point " in body:
                body = body.replace("<point ", f'<tag name="{tag}" />\n\t\t\t\t\t\t<point ', 1)
        return body

    return re.sub(r"<container\b.*?</container>", fix, block, flags=re.S)


def _patch_proto(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    notes = []
    if 'group name="Land_Church2_1"' not in text:
        span = _group_span(text, "Land_Church2_2")
        if span:
            church = text[span[0]:span[1]].replace('group name="Land_Church2_2"', 'group name="Land_Church2_1"', 1)
            text = text.replace("</prototype>", church + "\n</prototype>", 1)
            notes.append("added loot points for Land_Church2_1")
    for name in FARM_GROUPS:
        span = _group_span(text, name)
        if not span:
            continue
        block = text[span[0]:span[1]]
        updated = _ensure_usage(block, "Hunting")
        updated = _ensure_usage(updated, "Farm")
        updated = _ensure_container_tag(updated, "shelves", "food")
        updated = _ensure_container_tag(updated, "floor", "lootdispatch")
        if updated != block:
            text = text[:span[0]] + updated + text[span[1]:]
            notes.append(f"farm and hunting loot on {name}")
    if 'group name="Land_Wreck_V3S"' not in text:
        span = _group_span(text, "Land_Wreck_V3S_DE")
        truck = _group_span(text, "Land_Wreck_truck01_aban1_orange")
        if span and truck:
            block = text[span[0]:span[1]].replace('group name="Land_Wreck_V3S_DE"', 'group name="Land_Wreck_V3S"', 1)
            block = _ensure_usage(block, "Industrial")
            block = _ensure_usage(block, "Farm")
            dispatch = text[truck[0]:truck[1]]
            d0 = dispatch.find("<dispatch")
            d1 = dispatch.find("</dispatch>")
            if d0 >= 0 and d1 > d0:
                block = block.replace("</group>", dispatch[d0:d1 + len("</dispatch>")] + "\n\t\t</group>", 1)
            text = text.replace("</prototype>", block + "\n</prototype>", 1)
            notes.append("added loot and wheel points for Land_Wreck_V3S")
    for name in PRISON_GROUPS:
        span = _group_span(text, name)
        if not span:
            continue
        block = text[span[0]:span[1]]
        updated = _ensure_usage(block, "Prison")
        if updated != block:
            text = text[:span[0]] + updated + text[span[1]:]
            notes.append(f"prison loot on {name}")
    path.write_text(text, encoding="utf-8")
    return notes


def _drop_types(path: Path) -> int:
    if not path.exists():
        return 0
    text = path.read_text(encoding="utf-8")
    removed = 0
    for name in MISSING_TYPES:
        pattern = rf'\s*<type name="{re.escape(name)}">.*?</type>'
        text, n = re.subn(pattern, "", text, count=1, flags=re.S)
        removed += n
    if removed:
        path.write_text(text, encoding="utf-8")
    return removed


def _add_usage(path: Path, predicate, usage: str) -> int:
    if not path.exists():
        return 0
    text = path.read_text(encoding="utf-8")
    changed = 0

    def fix(match: re.Match) -> str:
        nonlocal changed
        body = match.group(0)
        if not predicate(body) or f'<usage name="{usage}"' in body:
            return body
        changed += 1
        return body.replace("</type>", f'        <usage name="{usage}" />\n    </type>', 1)

    text = re.sub(r'<type name="[^"]+">.*?</type>', fix, text, flags=re.S)
    if changed:
        path.write_text(text, encoding="utf-8")
    return changed


def _usages(body: str) -> set[str]:
    return set(re.findall(r'<usage name="([^"]+)"', body))


def repair(mission: Path) -> list[str]:
    notes = []
    proto = mission / "mapgroupproto.xml"
    if proto.exists():
        notes.extend(_patch_proto(proto))
    presets = mission / "cfgrandompresets.xml"
    if presets.exists():
        text = presets.read_text(encoding="utf-8")
        for old, new in PRESET_REPLACEMENTS:
            if old in text:
                text = text.replace(old, new)
                notes.append("replaced ignored flare items in a Christmas preset")
        presets.write_text(text, encoding="utf-8")
    removed = 0
    farm_food = 0
    hunting = 0
    prison = 0
    for rel in ("db/types.xml", "aotearoa_ce/types.xml", "aotearoa_map_ce/types.xml"):
        path = mission / rel
        removed += _drop_types(path)
        farm_food += _add_usage(
            path,
            lambda body: "Farm" in _usages(body) and 'category name="food"' in body,
            "Village",
        )
        hunting += _add_usage(path, lambda body: _usages(body) == {"Hunting"}, "Farm")
        prison += _add_usage(path, lambda body: _usages(body) == {"Prison"}, "Military")
    if removed:
        notes.append(f"removed {removed} loot types this server build does not have")
    if farm_food:
        notes.append(f"farm food can also spawn in villages ({farm_food} types)")
    if hunting:
        notes.append(f"hunting-only loot can also spawn on farms ({hunting} types)")
    if prison:
        notes.append(f"prison-only loot can also spawn in military buildings ({prison} types)")
    return notes


if __name__ == "__main__":
    import sys

    target = Path(sys.argv[1])
    for line in repair(target):
        print(line)