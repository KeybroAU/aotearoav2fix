"""Checks on the finished props, from the .p3d files themselves.

    python look.py            every prop

Reads each model back and checks: faces the right way round, size limits, light versions, solid parts, picture files, loot spots.
"""
import struct
import sys
from pathlib import Path

import numpy as np

D = Path(__file__).resolve().parents[1] / "KeybroNZProps" / "data"


def read(path):
    d = path.read_bytes()
    assert d[:4] == b"MLOD"
    o, lods = 12, []

    def text(o):
        e = d.index(b"\0", o)
        return d[o:e].decode("latin1"), e + 1
    for _ in range(struct.unpack("<I", d[8:12])[0]):
        _, _, _, np_, nn, nf, _ = struct.unpack("<4sIIIIII", d[o:o + 28])
        o += 28
        P = np.frombuffer(d, "<f4", np_ * 4, o).reshape(-1, 4)[:, :3]
        o += np_ * 16
        N = np.frombuffer(d, "<f4", nn * 3, o).reshape(-1, 3)
        o += nn * 12
        F, names = [], set()
        for _ in range(nf):
            k = struct.unpack("<I", d[o:o + 4])[0]
            v = [struct.unpack("<IIff", d[o + 4 + 16 * i:o + 20 + 16 * i]) for i in range(k)]
            o += 72
            t, o = text(o)
            m, o = text(o)
            names.add((t, m))
            F.append(v)
        o += 4
        tags = []
        while True:
            t, o = text(o + 1)
            n = struct.unpack("<I", d[o:o + 4])[0]
            tags.append((t, d[o + 4:o + 4 + n]))
            o += 4 + n
            if t == "#EndOfFile#":
                break
        lods.append((struct.unpack("<f", d[o:o + 4])[0], P, N, F, names, tags))
        o += 4
    return lods


def triangles(P, F):
    t = [(f[0][0], f[i][0], f[i + 1][0]) for f in F for i in range(1, len(f) - 1)]
    return P[np.array(t, int)] if t else np.zeros((0, 3, 3))


def inside_out(T, rays=500, seed=3):
    """Share of looks at the model from outside that land on the back of a face. Files store faces wound inward, so flip first."""
    rng = np.random.default_rng(seed)
    a, b, c = T[:, 0], T[:, 2], T[:, 1]
    n = np.cross(b - a, c - a)
    lo, hi = T.min((0, 1)), T.max((0, 1))
    R = np.linalg.norm(hi - lo)
    bad = hit = 0
    worst = []
    for _ in range(rays):
        tgt = a[rng.integers(len(a))] * .5 + b[rng.integers(len(a))] * .5 if rng.random() < .3 else T[rng.integers(len(a))].mean(0)
        d = rng.normal(size=3)
        d[1] = -abs(d[1]) * .8
        d /= np.linalg.norm(d)
        o = tgt - d * R * 2
        det = -(n @ d)
        ao = o - a
        dao = np.cross(ao, d)
        with np.errstate(all="ignore"):
            inv = 1 / det
            u, v, t = np.einsum("ij,ij->i", c - a, dao) * inv, -np.einsum("ij,ij->i", b - a, dao) * inv, np.einsum("ij,ij->i", ao, n) * inv
        ok = (abs(det) > 1e-12) & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)
        if ok.any():
            i = np.where(ok, t, np.inf).argmin()
            hit += 1
            if det[i] < 0:
                bad += 1
                worst.append(T[i].mean(0))
    return bad / max(hit, 1), worst


def check(path):
    out = []
    L = {r: x for r, *x in read(path)}
    res = sorted(L)
    vis = [r for r in res if r < 1000]
    counts = [len(triangles(L[r][0], L[r][2])) for r in vis]
    if counts != sorted(counts, reverse=True) or counts[-1] > 320:
        out.append(f"light versions {counts}")
    if counts[0] > 9000:
        out.append(f"heavy: {counts[0]}")
    T = triangles(L[vis[0]][0], L[vis[0]][2])
    share, worst = inside_out(T)
    if share > .03:
        out.append(f"{share:.0%} of looks hit the back of a face, near {np.round(np.median(worst, 0), 2).tolist()}")
    for t, m in L[vis[0]][3]:
        for f in (D / Path(t.replace("\\", "/")).name.replace(".paa", ".jpg"), D / Path(m.replace("\\", "/")).name):
            if not f.exists():
                out.append(f"missing {f.name}")
    uv = np.array([v[2:] for f in L[vis[0]][2] for v in f])
    if uv.min() < -.001 or uv.max() > 1.001:
        out.append(f"paint off the sheet {uv.min():.2f}..{uv.max():.2f}")
    if not np.isfinite(L[vis[0]][0]).all() or not np.isfinite(L[vis[0]][1]).all():
        out.append("broken numbers")
    for want in (1e4, 1e13, 1e15, 2e15, 6e15, 7e15):
        if not any(abs(r - want) < want * 1e-3 for r in res):
            out.append(f"no part {want:g}")
    geo = next((L[r] for r in res if abs(r - 1e13) < 1e10), None)
    if geo and len(geo[0]):
        g, v = geo[0], L[vis[0]][0]
        over = np.maximum(v.min(0) - g.min(0), g.max(0) - v.max(0)).max()
        if over > .2:
            out.append(f"solid part sticks out {over:.2f} m past what you see")
    return path.stem, counts, out


if __name__ == "__main__":
    from multiprocessing import Pool
    files = [D / f"nz_prop_{n}.p3d" for n in sys.argv[1:]] or sorted(D.glob("*.p3d"))
    bad = 0
    with Pool() as pool:
        for name, counts, out in pool.imap(check, files):
            bad += bool(out)
            print(f"{'  !!' if out else '  ok'} {name:32s} {counts} {'; '.join(out)}")
    print(f"{len(files)} models, {bad} with something to look at")
    sys.exit(bool(bad))
