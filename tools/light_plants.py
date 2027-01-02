"""Give Kiwide's native plants light versions for the distance.

    python light_plants.py SOURCE_FOLDER OUT_FOLDER

The plants come with four detail levels and the last still has about 4,000 triangles. DayZ has a fixed budget for detail
and leaves small objects out once it is spent, so a hillside of these trees made street lamps, sheds and cars vanish.
Levels 3 and up are rebuilt here: trunks are thinned, and a share of the leaf cards is kept and enlarged to cover the
same area. The three pungas also lose the named properties that made them draw as white columns.
"""
from __future__ import annotations

import math
import random
import sys
from collections import defaultdict
from pathlib import Path

from build_models import py3d

LEVELS = {"trees": (1000, 180, 24), "bushes": (450, 70, 8)}    # triangles in levels 3, 4 and 5
GROW = (2.0, 3.5, 8.0)                                                   # most a leaf card is enlarged, per level


def parts(lod) -> list[list]:
    up = list(range(len(lod.points)))

    def top(a: int) -> int:
        while up[a] != a:
            up[a] = up[up[a]]
            a = up[a]
        return a
    for f in lod.faces:
        for v in f.vertices[1:]:
            up[top(v.point_index)] = top(f.vertices[0].point_index)
    got = defaultdict(list)
    for f in lod.faces:
        got[top(f.vertices[0].point_index)].append(f)
    return list(got.values())


def tris(faces) -> int:
    return sum(len(f) - 2 for f in faces)


def area(pts) -> float:
    a = 0.0
    for i in range(1, len(pts) - 1):
        u = [pts[i][k] - pts[0][k] for k in range(3)]
        v = [pts[i + 1][k] - pts[0][k] for k in range(3)]
        a += 0.5 * math.sqrt((u[1] * v[2] - u[2] * v[1]) ** 2 + (u[2] * v[0] - u[0] * v[2]) ** 2 + (u[0] * v[1] - u[1] * v[0]) ** 2)
    return a


def thin(faces, cell: float) -> list:
    """Faces as lists of (point, normal, uv, flags), corners closer than one cell joined."""
    keep, out = {}, []
    for f in faces:
        ring = []
        for v in f.vertices:
            c = v.point.coords
            key = tuple(round(q / cell) for q in c) if cell else v.point_index
            got = keep.setdefault(key, (c, v.normal, v.uv, v.point.flags, key))
            if got[4] not in [r[4] for r in ring]:
                ring.append(got)
        if len(ring) >= 3:
            out.append((f, ring))
    return out


def size(faces) -> tuple[list[float], list[float]]:
    c = [v.point.coords for f in faces for v in f.vertices]
    return [min(p[k] for p in c) for k in range(3)], [max(p[k] for p in c) for k in range(3)]


def lighten(lod, want: int, seed: str, box, most: float) -> None:
    rng = random.Random(seed)
    lo, hi = size(lod.faces)
    tall = hi[1] - lo[1]
    stem, leaves = [], []
    for p in parts(lod):
        a, b = size(p)
        (stem if b[1] - a[1] > 0.3 * tall and len(p) > 20 else leaves).append((p, max(b[k] - a[k] for k in range(3))))
    chosen = []
    cell = tall * 0.01
    while True:                                             # trunk: at most a third of the budget
        trunk = [q for p, _ in stem for q in thin(p, cell)]
        if sum(len(r) - 2 for _, r in trunk) <= want / 3:
            break
        cell *= 1.25
    chosen += trunk
    room = want - sum(len(r) - 2 for _, r in trunk)
    cards = []
    for p, big in leaves:
        t = thin(p, 0)
        step = 0.15
        while len(t) > (4 if want > 300 else 2 if want > 30 else 1) and step < 0.8:
            s = thin(p, big * step)
            if not s:
                break
            t, step = s, step + 0.1
        cards.append((t, sum(area([r[0] for r in ring]) for _, ring in t)))
    total = sum(a for _, a in cards)
    order = sorted(cards, key=lambda q: rng.random() ** (1 / max(q[1], 1e-9)) if total < 1 else -math.log(rng.random()) / max(q[1], 1e-9),
                   reverse=total < 1)
    used, got = [], 0.0
    for t, a in order:
        n = sum(len(r) - 2 for _, r in t)
        if n > room:
            continue
        room -= n
        got += a
        used.append(t)
    grow = min(math.sqrt(total / got), most) if got else 1
    for t in used:
        c = [v[0] for _, r in t for v in r]
        mid = [sum(p[k] for p in c) / len(c) for k in range(3)]
        for f, r in t:
            chosen.append((f, [([mid[k] + (v[0][k] - mid[k]) * grow for k in range(3)], *v[1:]) for v in r]))
    points, normals, faces, where = [], [], [], {}
    for f, ring in chosen:
        n = py3d.Face(points, normals)
        n.flags, n.texture, n.material = f.flags, f.texture, f.material
        for c, normal, uv, flags, _ in ring:
            # stay inside the nearest level's box: a bigger one moves the model's centre, and with it every plant on the map
            c = tuple(min(max(c[k], box[0][k]), box[1][k]) for k in range(3))
            key = (round(c[0], 4), round(c[1], 4), round(c[2], 4))
            if key not in where:
                where[key] = len(points)
                p = py3d.Point()
                p.coords, p.flags = c, flags
                points.append(p)
            v = py3d.Vertex(points, normals)
            v.point_index, v.normal_index, v.uv = where[key], len(normals), uv
            normals.append(tuple(normal))
            n.vertices.append(v)
        faces.append(n)
    for name, new in (("points", points), ("facenormals", normals), ("faces", faces)):
        getattr(lod, name)[:] = new
    for f in lod.faces:
        f.all_points, f.all_normals = lod.points, lod.facenormals
        for v in f.vertices:
            v.all_points, v.all_normals = lod.points, lod.facenormals
    lod.sharp_edges = []
    lod.selections.clear()


def main() -> None:
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    for path in sorted(src.rglob("*.p3d")):
        rel = path.relative_to(src)
        kind = rel.parts[0].lower()
        read = lambda: py3d.P3D(open(path, "rb"))
        m = read()
        seen = {round(l.resolution): l for l in m.lods if l.resolution < 100}
        rest = [l for l in m.lods if l.resolution >= 100]
        new = [seen[1], seen[3]]
        new[1].resolution = 2.0
        for k, want in enumerate(LEVELS[kind]):
            l = next(q for q in read().lods if round(q.resolution) == (3 if k == 0 else 4))
            lighten(l, want, rel.name.lower() + str(k), size(seen[1].faces), GROW[k])
            l.resolution = 3.0 + k
            new.append(l)
        m.lods = new + rest
        if rel.name.lower().startswith("punga"):
            for l in m.lods:
                for k in list(l.properties):
                    del l.properties[k]
                if l.resolution < 10 or abs(l.resolution / 1e13 - 1) < .01:
                    l.properties.update({"class": "treesoft", "map": "tree", "autocenter": "0", "canbeoccluded": "0"})
        to = out / rel
        to.parent.mkdir(parents=True, exist_ok=True)
        m.save(str(to))
        print(rel.name, [tris([f.vertices for f in l.faces]) for l in new])


if __name__ == "__main__":
    main()
