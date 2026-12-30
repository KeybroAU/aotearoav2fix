"""Build DayZ MLOD models from the generated OBJ blockouts.

Writes structures/<name>/<name>.p3d for the bach, DOC hut, woolshed, dairy and
road-sign post. Object Builder is not required: the OBJ files already have
groups, UVs, convex geometry components and roadway faces.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

PY3D_DIR = Path(
    r"C:\Users\harri\.cursor\plugins\cache\dayz-n-chill-agentic-z"
    r"\74408309\4c5263f768acc2f8e07157057397e6640ba148b1\scripts\tools\py3d"
)
sys.path.insert(0, str(PY3D_DIR))
import py3d

MAP_DIR = Path(__file__).resolve().parents[1]
MODEL_DIR = MAP_DIR / "docs" / "models"
TEX_DIR = MAP_DIR / "data" / "models"
SIGN_DIR = MAP_DIR / "data" / "signs"

BUILDINGS = ("bach", "doc_hut", "woolshed", "dairy", "hobbit_hole", "ferry", "sky_tower", "beehive", "chateau")
FOOD = {
    "v_can": ("v_energy_co.paa", "v_can.rvmat", 0.5),
    "watties_tin": ("watties_beans_co.paa", "watties_tin.rvmat", 0.45),
    "lp_bottle": ("lp_bottle_co.paa", "lp_bottle.rvmat", 1.6),
    "whittakers_block": ("whittakers_milk_co.paa", "whittakers_block.rvmat", 0.25),
}
ROADWAY = {"hobbit_hole": "wood_planks_int", "chateau": "wood_planks_int", "ferry": "metal_thick_ext", "beehive": "concrete_int"}
FOOD_TEX = MAP_DIR / "data" / "food" / "models"

RVMAT = """ambient[]={1,1,1,1};
diffuse[]={1,1,1,1};
forcedDiffuse[]={0,0,0,0};
emmisive[]={0,0,0,1};
specular[]={0.2,0.2,0.2,1};
specularPower=30;
PixelShaderID="Super";
VertexShaderID="Super";
class Stage1
{
	texture="#(argb,8,8,3)color(0.5,0.5,1,1,NOHQ)";
	uvSource="tex";
	class uvTransform
	{
		aside[]={1,0,0};
		up[]={0,1,0};
		dir[]={0,0,0};
		pos[]={0,0,0};
	};
};
class Stage2
{
	texture="#(argb,8,8,3)color(0.5,0.5,0.5,1,DT)";
	uvSource="tex";
	class uvTransform
	{
		aside[]={1,0,0};
		up[]={0,1,0};
		dir[]={0,0,0};
		pos[]={0,0,0};
	};
};
"""


def parse_obj(path: Path) -> dict:
    verts: list[tuple[float, float, float]] = []
    uvs: list[tuple[float, float]] = []
    faces: list[dict] = []
    group = "camo"
    material = ""
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("v "):
            _, x, y, z = line.split()[:4]
            verts.append((float(x), float(y), float(z)))
        elif line.startswith("vt "):
            parts = line.split()
            uvs.append((float(parts[1]), float(parts[2])))
        elif line.startswith("g ") or line.startswith("o "):
            group = line.split(None, 1)[1].strip() or group
        elif line.startswith("usemtl "):
            material = line.split(None, 1)[1].strip()
        elif line.startswith("f "):
            corners = []
            for token in line.split()[1:]:
                bits = token.split("/")
                vi = int(bits[0]) - 1
                ti = int(bits[1]) - 1 if len(bits) > 1 and bits[1] else None
                corners.append((vi, ti))
            if len(corners) > 4:
                for i in range(1, len(corners) - 1):
                    faces.append({"group": group, "material": material, "corners": [corners[0], corners[i], corners[i + 1]]})
            else:
                faces.append({"group": group, "material": material, "corners": corners})
    return {"verts": verts, "uvs": uvs, "faces": faces}


def face_normal(points: list[tuple[float, float, float]]) -> tuple[float, float, float]:
    a = np.array(points[0], dtype=np.float64)
    b = np.array(points[1], dtype=np.float64)
    c = np.array(points[2], dtype=np.float64)
    n = np.cross(b - a, c - a)
    length = float(np.linalg.norm(n))
    if length < 1e-8:
        return (0.0, 1.0, 0.0)
    n = n / length
    return (float(n[0]), float(n[1]), float(n[2]))


def add_selection(lod, name: str, point_ids: set[int], face_ids: set[int]) -> None:
    sel = py3d.Selection(lod.points, lod.faces)
    for i, point in enumerate(lod.points):
        if i in point_ids:
            sel.points[point] = 1
    for i, face in enumerate(lod.faces):
        if i in face_ids:
            sel.faces[face] = 1
    lod.selections[name] = sel


def texture_for(material: str, sign: str | bool) -> tuple[str, str]:
    if sign == "town":
        return (r"maps\aotearoa\data\signs\sign_Wellington_co.paa", r"maps\aotearoa\data\signs\sign_town.rvmat")
    if sign:
        return (r"maps\aotearoa\data\signs\post_SH1_ca.paa", r"maps\aotearoa\data\signs\sign_post.rvmat")
    if isinstance(material, str) and material in FOOD:
        paa, rvmat, _mass = FOOD[material]
        return (rf"maps\aotearoa\data\food\models\{paa}", rf"maps\aotearoa\data\food\models\{rvmat}")
    paa_name = f"{material}_co.paa"
    rvmat = TEX_DIR / f"{material}.rvmat"
    if not rvmat.exists():
        rvmat.write_text(RVMAT, encoding="utf-8")
    if not (TEX_DIR / paa_name).exists() and not (TEX_DIR / f"{material}.paa").exists():
        print(f"  missing texture for {material}")
    return (rf"maps\aotearoa\data\models\{paa_name}", rf"maps\aotearoa\data\models\{material}.rvmat")


def to_dayz(obj: dict, mirror: bool) -> dict:
    """The OBJ files are wound for a right-handed viewer. DayZ is left-handed, and an MLOD face shows from the
    side its first-two-edge cross product points away from. Mirroring x turns the winding round and keeps
    lettering readable, so signs and food use that. Buildings keep their layout and only reverse the corners."""
    if mirror:
        obj["verts"] = [(-x, y, z) for x, y, z in obj["verts"]]
    else:
        for face in obj["faces"]:
            face["corners"] = list(reversed(face["corners"]))
    return obj


def orient_inward(obj: dict) -> None:
    """Flip geometry faces so each convex component points at its centre, as DayZ collision needs."""
    groups: dict[str, list[dict]] = {}
    for face in obj["faces"]:
        groups.setdefault(face["group"], []).append(face)
    for faces in groups.values():
        ids = {vi for face in faces for vi, _ in face["corners"]}
        if not ids:
            continue
        centre = np.mean([obj["verts"][i] for i in ids], axis=0)
        for face in faces:
            corners = face["corners"]
            if len(corners) < 3:
                continue
            pts = [obj["verts"][vi] for vi, _ in corners]
            normal = np.array(face_normal(pts))
            mid = np.mean(pts, axis=0)
            if float(np.dot(normal, mid - centre)) > 0:
                face["corners"] = list(reversed(corners))


def build_visual(obj: dict, sign: str | bool):
    lod = py3d.LOD()
    lod.resolution = 0.0
    for coords in obj["verts"]:
        point = py3d.Point()
        point.coords = coords
        lod.points.append(point)
    group_points: dict[str, set[int]] = {}
    group_faces: dict[str, set[int]] = {}
    all_points: set[int] = set()
    all_faces: set[int] = set()
    for face in obj["faces"]:
        corners = face["corners"]
        if len(corners) < 3:
            continue
        pts = [obj["verts"][vi] for vi, _ in corners]
        normal = face_normal(pts)
        normal_index = len(lod.facenormals)
        lod.facenormals.append(normal)
        texture, material = texture_for(face["material"], sign)
        built = py3d.Face(lod.points, lod.facenormals)
        built.texture = texture
        built.material = material
        for vi, ti in corners:
            vertex = py3d.Vertex(lod.points, lod.facenormals)
            vertex.point_index = vi
            vertex.normal_index = normal_index
            if ti is not None and 0 <= ti < len(obj["uvs"]):
                u, v = obj["uvs"][ti]
                vertex.uv = (u, 1.0 - v)
            else:
                vertex.uv = (0.0, 0.0)
            built.vertices.append(vertex)
            all_points.add(vi)
            group_points.setdefault(face["group"], set()).add(vi)
        face_index = len(lod.faces)
        lod.faces.append(built)
        all_faces.add(face_index)
        group_faces.setdefault(face["group"], set()).add(face_index)
    add_selection(lod, "camo", all_points, all_faces)
    for name, ids in group_faces.items():
        if name and name != "camo":
            add_selection(lod, name, group_points.get(name, set()), ids)
    return lod


def penetration_for(name: str) -> str:
    if name in ("v_can", "watties_tin"):
        return r"dz\data\data\penetration\iron.rvmat"
    if name in ("lp_bottle", "whittakers_block"):
        return r"dz\data\data\penetration\plastic.rvmat"
    if name.startswith("sign_"):
        return r"dz\data\data\penetration\iron.rvmat"
    return r"dz\data\data\penetration\wood.rvmat"


def build_geometry(obj: dict, mass: float, house: bool, material: str = ""):
    lod = py3d.LOD()
    lod.resolution = 1.0e13
    for coords in obj["verts"]:
        point = py3d.Point()
        point.coords = coords
        point.mass = mass / max(len(obj["verts"]), 1)
        lod.points.append(point)
    group_points: dict[str, set[int]] = {}
    group_faces: dict[str, set[int]] = {}
    for face in obj["faces"]:
        corners = face["corners"]
        if len(corners) < 3:
            continue
        pts = [obj["verts"][vi] for vi, _ in corners]
        normal = face_normal(pts)
        normal_index = len(lod.facenormals)
        lod.facenormals.append(normal)
        built = py3d.Face(lod.points, lod.facenormals)
        built.material = material
        for vi, _ in corners:
            vertex = py3d.Vertex(lod.points, lod.facenormals)
            vertex.point_index = vi
            vertex.normal_index = normal_index
            vertex.uv = (0.0, 0.0)
            built.vertices.append(vertex)
            group_points.setdefault(face["group"], set()).add(vi)
        face_index = len(lod.faces)
        lod.faces.append(built)
        group_faces.setdefault(face["group"], set()).add(face_index)
    for name, ids in group_faces.items():
        add_selection(lod, name, group_points.get(name, set()), ids)
    lod.properties["autocenter"] = "0"
    if house:
        lod.properties["class"] = "house"
        lod.properties["map"] = "house"
    return lod


def fix_lod_winding(lod) -> None:
    """Reverse any geometry face whose normal points out of its component."""
    groups: dict[str, list] = {}
    for name, sel in lod.selections.items():
        if not name.lower().startswith("component"):
            continue
        groups[name] = [face for face in lod.faces if sel.faces.get(face)]
    if not groups:
        groups["all"] = list(lod.faces)
    for faces in groups.values():
        ids = {vertex.point_index for face in faces for vertex in face.vertices}
        if not ids:
            continue
        centre = np.mean([lod.points[i].coords for i in ids], axis=0)
        for face in faces:
            pts = [np.array(lod.points[vertex.point_index].coords) for vertex in face.vertices]
            if len(pts) < 3:
                continue
            normal = np.cross(pts[1] - pts[0], pts[2] - pts[0])
            mid = np.mean(pts, axis=0)
            if float(np.dot(normal, mid - centre)) > 0:
                face.vertices.reverse()
                pts = [np.array(lod.points[vertex.point_index].coords) for vertex in face.vertices]
                normal = np.cross(pts[1] - pts[0], pts[2] - pts[0])
            length = float(np.linalg.norm(normal))
            if length > 1e-8:
                normal = normal / length
                lod.facenormals.append((float(normal[0]), float(normal[1]), float(normal[2])))
                normal_index = len(lod.facenormals) - 1
                for vertex in face.vertices:
                    vertex.normal_index = normal_index


def copy_lod(src, resolution: float):
    lod = py3d.LOD()
    lod.resolution = resolution
    for point in src.points:
        copied = py3d.Point()
        copied.coords = point.coords
        copied.mass = None
        lod.points.append(copied)
    lod.facenormals = list(src.facenormals)
    for face in src.faces:
        built = py3d.Face(lod.points, lod.facenormals)
        built.texture = face.texture
        built.material = face.material
        for vertex in face.vertices:
            copied = py3d.Vertex(lod.points, lod.facenormals)
            copied.point_index = vertex.point_index
            copied.normal_index = vertex.normal_index
            copied.uv = vertex.uv
            built.vertices.append(copied)
        lod.faces.append(built)
    for name, sel in src.selections.items():
        point_ids = {i for i, point in enumerate(src.points) if sel.points.get(point)}
        face_ids = {i for i, face in enumerate(src.faces) if sel.faces.get(face)}
        add_selection(lod, name, point_ids, face_ids)
    lod.properties.update(src.properties)
    return lod


def build_roadway(obj: dict, name: str):
    """Walkable faces. Their texture picks the footstep sound."""
    lod = py3d.LOD()
    lod.properties["autocenter"] = "0"
    surface = ROADWAY.get(name, "concrete_ext")
    lod.resolution = 3.0e15
    for coords in obj["verts"]:
        point = py3d.Point()
        point.coords = coords
        lod.points.append(point)
    for face in obj["faces"]:
        corners = face["corners"]
        if len(corners) < 3:
            continue
        pts = [obj["verts"][vi] for vi, _ in corners]
        normal = face_normal(pts)
        normal_index = len(lod.facenormals)
        lod.facenormals.append(normal)
        built = py3d.Face(lod.points, lod.facenormals)
        built.texture = rf"dz\surfaces\data\roadway\{surface}.paa"
        for k, (vi, _) in enumerate(corners):
            vertex = py3d.Vertex(lod.points, lod.facenormals)
            vertex.point_index = vi
            vertex.normal_index = normal_index
            vertex.uv = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))[k % 4]
            built.vertices.append(vertex)
        lod.faces.append(built)
    return lod


def build_memory(obj: dict):
    lod = py3d.LOD()
    lod.resolution = 1.0e15
    xs = [v[0] for v in obj["verts"]]
    ys = [v[1] for v in obj["verts"]]
    zs = [v[2] for v in obj["verts"]]
    centre = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2)
    point = py3d.Point()
    point.coords = centre
    lod.points.append(point)
    # Named memory points are selections of one point.
    for name, coords in (
        ("ce_center", centre),
        ("boundingbox_min", (min(xs), min(ys), min(zs))),
        ("boundingbox_max", (max(xs), max(ys), max(zs))),
    ):
        if name != "ce_center":
            extra = py3d.Point()
            extra.coords = coords
            lod.points.append(extra)
        index = len(lod.points) - 1
        add_selection(lod, name, {index}, set())
    return lod


def build_landcontact(obj: dict):
    lod = py3d.LOD()
    lod.resolution = 2.0e15
    xs = [v[0] for v in obj["verts"]]
    zs = [v[2] for v in obj["verts"]]
    ys = [v[1] for v in obj["verts"]]
    y0 = min(ys)
    corners = [
        (min(xs), y0, min(zs)),
        (max(xs), y0, min(zs)),
        (max(xs), y0, max(zs)),
        (min(xs), y0, max(zs)),
    ]
    for coords in corners:
        point = py3d.Point()
        point.coords = coords
        lod.points.append(point)
    return lod


def write_model(name: str, sign: str | bool, mass: float, house: bool = True, folder: Path | None = None) -> Path:
    mirror = bool(sign) or name in FOOD
    visual = to_dayz(parse_obj(MODEL_DIR / f"{name}.obj"), mirror)
    geometry = to_dayz(parse_obj(MODEL_DIR / f"{name}_geometry.obj"), mirror)
    orient_inward(geometry)
    if name in FOOD:
        for face in visual["faces"]:
            face["material"] = name
    model = py3d.P3D()
    model.lods.append(build_visual(visual, sign))
    for lod_name in ("_lod1", "_lod2"):
        lod_path = MODEL_DIR / f"{name}{lod_name}.obj"
        if lod_path.exists():
            lod_obj = to_dayz(parse_obj(lod_path), mirror)
            if name in FOOD:
                for face in lod_obj["faces"]:
                    face["material"] = name
            lod = build_visual(lod_obj, sign)
            lod.resolution = 1.0 if lod_name == "_lod1" else 2.0
            model.lods.append(lod)
    geo = build_geometry(geometry, mass, house=house, material=penetration_for(name))
    fix_lod_winding(geo)
    model.lods.append(geo)
    model.lods.append(copy_lod(geo, 6.0e15))
    model.lods.append(copy_lod(geo, 7.0e15))
    model.lods.append(copy_lod(geo, 1.0e4))
    roadway_path = MODEL_DIR / f"{name}_roadway.obj"
    if roadway_path.exists():
        model.lods.append(build_roadway(to_dayz(parse_obj(roadway_path), mirror), name))
    model.lods.append(build_memory(visual))
    model.lods.append(build_landcontact(geometry))
    out_dir = folder or (MAP_DIR / "structures" / name)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{name}.p3d"
    model.save(out)
    findings = model.validate()
    errors = [f for f in findings if str(getattr(f, "severity", "")).upper() == "ERROR"]
    print(f"{name}: {out} lods={len(model.lods)} findings={len(findings)} errors={len(errors)}")
    for finding in errors[:8]:
        print(f"  {finding.severity} {finding.code} {finding.msg}")
    return out


def main() -> None:
    if not getattr(py3d, "IS_DAYZ_FORK", False):
        raise SystemExit("Need the DayZ py3d fork")
    for name in BUILDINGS:
        write_model(name, sign=False, mass=10000.0)
    write_model("sign_town", sign="town", mass=40.0)
    write_model("sign_post", sign=True, mass=15.0)
    for name, (_paa, _rvmat, mass) in FOOD.items():
        write_model(name, sign=False, mass=mass, house=False, folder=MAP_DIR / "structures" / "food" / name)


if __name__ == "__main__":
    main()
