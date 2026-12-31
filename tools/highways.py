"""One clean centre line for every highway.

Highways that share a road are drawn twice in source/roads.json, a few metres apart, so they weave around each other.
lines() keeps the first and joins the others to it, rounds off sharp kinks and moves a highway off a railway it runs along.
"""
from __future__ import annotations

import math

import numpy as np
import scipy.sparse as sp
from scipy.ndimage import gaussian_filter1d
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree

SHARED = 13.0     # metres apart at which two highways going the same way are one road
ROUND = 7.0       # metres of smoothing along the line
MOST_OFF = 1.8    # metres the smoothed line may leave the drawn road, which is painted on the ground
RAIL_GAP = 12.0   # metres between the middle of a road and the middle of a railway beside it


def resample(p: np.ndarray, step: float = 1.0) -> np.ndarray:
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    keep = np.r_[True, np.diff(s) > 1e-6]
    p, s = p[keep], s[keep]
    t = np.linspace(0, s[-1], max(2, int(round(s[-1] / step)) + 1))
    return np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])]


def facing(p: np.ndarray) -> np.ndarray:
    d = np.gradient(p, axis=0)
    return d / np.maximum(np.hypot(*d.T), 1e-9)[:, None]


def rounded(p: np.ndarray) -> np.ndarray:
    if len(p) < 12:
        return p
    a, b = p[0].copy(), p[-1].copy()
    pad = 30
    ext = np.r_[2 * a - p[pad:0:-1], p, 2 * b - p[-2:-pad - 2:-1]] if len(p) > pad + 1 else p
    q = gaussian_filter1d(ext, ROUND, axis=0)
    q = q[pad:pad + len(p)] if len(p) > pad + 1 else q
    off = q - p
    d = np.hypot(*off.T)
    q = p + off * np.minimum(1, MOST_OFF / np.maximum(d, 1e-9))[:, None]
    q = gaussian_filter1d(q, 2.0, axis=0, mode="nearest")
    q[0], q[-1] = a, b
    return resample(q)


def off_rails(p: np.ndarray, rails: np.ndarray, rail_dir: np.ndarray) -> np.ndarray:
    """Move a road off a railway it runs along. It stays on the side it mostly has, and crosses at most once at each end."""
    tree = cKDTree(rails)
    for _ in range(5):
        t = facing(p)
        side = np.c_[-t[:, 1], t[:, 0]]
        d, k = tree.query(p)
        near = (np.abs((t * rail_dir[k]).sum(1)) > 0.8) & (d < RAIL_GAP)
        lean = ((p - rails[k]) * side).sum(1)
        i, runs = 0, []
        while i < len(p):
            if near[i]:
                j = i
                while j < len(p) and near[j]:
                    j += 1
                if runs and i - runs[-1][1] < 120:
                    runs[-1][1] = j
                else:
                    runs.append([i, j])
                i = j
            else:
                i += 1
        push = np.zeros(len(p))
        for i, j in runs:
            if j - i < 40:
                continue
            wide = slice(max(0, i - 150), min(len(p), j + 150))
            way = 1.0 if np.median(np.clip(lean[wide], -30, 30)) >= 0 else -1.0
            along = np.abs((t[i:j] * rail_dir[k[i:j]]).sum(1)) > 0.5
            push[i:j] = np.where(along & (np.abs(lean[i:j]) < 30), way * np.maximum(0, RAIL_GAP + 0.5 - way * lean[i:j]), 0)
        if np.abs(push).max() < 0.4:
            break
        ends = np.minimum(np.arange(len(p)), np.arange(len(p))[::-1]) / 25.0
        p = resample(p + side * (gaussian_filter1d(push, 14.0, mode="nearest") * np.minimum(1, ends))[:, None])
        p = resample(gaussian_filter1d(p, 5.0, axis=0, mode="nearest") * 1.0) if len(p) > 40 else p
    return p


def lines(net: dict) -> list[dict]:
    """[{ref, p (1 m apart), join}] in the order they should be laid; later ones end on earlier ones."""
    rr = [r for r, _ in rail_plan(net)]
    rails, rail_dir = np.vstack(rr), np.vstack([facing(r) for r in rr])
    out: list[dict] = []
    done = np.zeros((0, 2))
    done_dir = np.zeros((0, 2))
    ways = [q for q in net["roads"] if q["kind"] == "highway" and len(q["points"]) > 1]

    def size(q):
        p = np.array([a[:2] for a in q["points"]], float)
        return np.hypot(*np.diff(p, axis=0).T).sum()

    for q in sorted(ways, key=lambda q: (0 if q.get("ref") == "SH1" else 1, -size(q))):
        p = resample(np.array([a[:2] for a in q["points"]], float))
        if len(p) < 7:
            continue
        p = rounded(p)
        p = off_rails(p, rails, rail_dir)
        if len(done):
            d, k = cKDTree(done).query(p)
            same = (d < SHARED) & (np.abs((facing(p) * done_dir[k]).sum(1)) > 0.7) | (d < 3.0)
        else:
            same, k = np.zeros(len(p), bool), np.zeros(len(p), int)
        # a short stretch between two shared ones is part of them
        i = 0
        parts = []
        while i < len(p):
            j = i
            while j < len(p) and same[j] == same[i]:
                j += 1
            if not same[i] and j - i >= (60 if i > 0 and j < len(p) else 15):
                parts.append((i, j))
            i = j
        before = len(out)
        for i, j in parts:
            piece = p[i:j]
            head = done[k[i - 1]][None] if i > 0 else np.zeros((0, 2))
            tail = done[k[j]][None] if j < len(p) else np.zeros((0, 2))
            joined = resample(np.r_[head, piece[4 if len(head) else 0:len(piece) - (4 if len(tail) else 0)], tail])
            bend = np.abs(np.diff(np.unwrap(np.arctan2(*facing(rounded(joined))[::6].T))))
            if len(joined) < 120 and len(bend) and bend.max() > 1.2:  # a stub that doubles back on itself
                continue
            out.append({"ref": q.get("ref", ""), "p": rounded(joined), "head": len(head) > 0, "tail": len(tail) > 0})
        new = [c["p"] for c in out[before:]]
        for c in new:
            done, done_dir = np.vstack([done, c]), np.vstack([done_dir, facing(c)])
    return out


def rail_lines(net: dict) -> list[np.ndarray]:
    """The railway as smooth lines, 1 m apart. Where the drawn line doubles back out of a station only one track is kept."""
    out: list[np.ndarray] = []
    done, done_dir = np.zeros((0, 2)), np.zeros((0, 2))

    def smooth(q: np.ndarray) -> np.ndarray:
        ends = q[0].copy(), q[-1].copy()
        for sigma, most in ((18.0, 7.0), (9.0, 1.5)):  # trains need long curves
            pad = min(60, len(q) - 2)
            ext = np.r_[2 * q[0] - q[pad:0:-1], q, 2 * q[-1] - q[-2:-pad - 2:-1]]
            off = gaussian_filter1d(ext, sigma, axis=0)[pad:pad + len(q)] - q
            q = q + off * np.minimum(1, most / np.maximum(np.hypot(*off.T), 1e-9))[:, None]
        q[0], q[-1] = ends
        return resample(q)

    for q in net["rails"]:
        p = resample(np.array(q["points"], float)[:, :2])
        if len(done):
            d, k = cKDTree(done).query(p)
            same = (d < 8.0) & (np.abs((facing(p) * done_dir[k]).sum(1)) > 0.8)
        else:
            same, k = np.zeros(len(p), bool), np.zeros(len(p), int)
        i = 0
        while i < len(p):
            j = i
            while j < len(p) and same[j] == same[i]:
                j += 1
            if not same[i] and j - i >= 40:
                head = done[k[i - 1]][None] if i > 0 else np.zeros((0, 2))
                tail = done[k[j]][None] if j < len(p) else np.zeros((0, 2))
                cut = p[i + (12 if i > 0 else 0): j - (12 if j < len(p) else 0)]
                out.append(resample(np.r_[head, cut, tail]))
            i = j
        if out:
            done = np.vstack(out)
            done_dir = np.vstack([facing(c) for c in out])
    # lines that meet end to end and carry on the same way are one line, so they curve through a station
    def join() -> bool:
        for a in range(len(out)):
            for b in range(a + 1, len(out)):
                for x in (out[a], out[a][::-1]):
                    for y in (out[b], out[b][::-1]):
                        if math.dist(x[-1], y[0]) < 3.0:
                            u, v = x[-1] - x[max(0, len(x) - 40)], y[min(39, len(y) - 1)] - y[0]
                            if u @ v / (math.hypot(*u) * math.hypot(*v)) > 0.3:
                                merged = resample(np.r_[x, y[1:]])
                                out[:] = [c for n, c in enumerate(out) if n not in (a, b)] + [merged]
                                return True
        return False

    while join():
        pass
    out = [smooth(c) for c in out if len(c) > 45]
    return out


BRIDGE = 25.0  # metres from the middle of a rail_bridge_40 to where its own rails end


def relaxed(p: np.ndarray, over: list[int], most: float = 16.0) -> tuple[np.ndarray, list[int]]:
    """Ease bends that turn more than so many degrees in 25 m, by bending the line like a springy strip.

    Bridges and the line's ends stay where they are, and the strip leaves a bridge in the bridge's own direction.
    """
    n = len(p)
    held = np.zeros(n, bool)
    held[[0, 1, -2, -1]] = True
    for c in over:
        held[c - int(BRIDGE) - 1:c + int(BRIDGE) + 2] = True
    marks = [p[c].copy() for c in over]
    d2 = sp.diags([1.0, -2.0, 1.0], [0, 1, 2], shape=(n - 2, n))
    stiff = 12.0 ** 4 * (d2.T @ d2)
    hold = np.ones(n)
    q = p
    for _ in range(14):
        w = np.where(held, 1e7, hold)
        q = np.c_[tuple(spsolve((stiff + sp.diags(w)).tocsc(), w * p[:, k]) for k in (0, 1))]
        a = np.unwrap(np.arctan2(*np.gradient(q, axis=0).T))
        turn = np.zeros(n)
        turn[12:-13] = np.degrees(np.abs(a[25:] - a[:-25]))
        tight = turn > most
        if not tight.any():
            break
        near = np.clip(gaussian_filter1d(tight.astype(float), 25.0, mode="nearest") * 4, 0, 1)
        hold = hold * (1 - 0.75 * near)
    q = resample(q)
    return q, sorted(int(np.hypot(*(q - s).T).argmin()) for s in marks)


def rail_plan(net: dict) -> list[tuple[np.ndarray, list[int]]]:
    """Each railway line with the places it crosses a river: the line runs dead straight for a bridge's length there."""
    spots: list[tuple[float, float]] = []
    for q in net["rails"]:
        for b in q["bridges"]:
            if all(math.dist((b["x"], b["y"]), s) > 45 for s in spots):
                spots.append((b["x"], b["y"]))
    plan = [[p, []] for p in rail_lines(net)]
    reach = int(BRIDGE + 4)
    for s in spots:
        n, i = min(((n, int(np.hypot(*(p - s).T).argmin())) for n, (p, _) in enumerate(plan)), key=lambda a: math.dist(plan[a[0]][0][a[1]], s))
        p = plan[n][0]
        i = min(max(i, reach + 1), len(p) - reach - 2)
        if math.dist(p[i], s) > 40 or len(p) < 2 * reach + 4:
            continue
        a, b = p[i - reach].copy(), p[i + reach].copy()
        mid, along = (a + b) / 2, (b - a) / math.dist(a, b)

        def straight(turn: float) -> np.ndarray:
            c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            u = np.array([c * along[0] - s * along[1], s * along[0] + c * along[1]])
            return mid + u * np.linspace(-reach, reach, 2 * reach + 1)[:, None]

        def worst(turn: float) -> float:
            lo, hi = max(0, i - 170), min(len(p), i + 171)
            q = p[lo:hi].copy()
            q[i - reach - lo:i + reach + 1 - lo] = straight(turn)
            r, _ = relaxed(q, [i - lo])
            f = np.unwrap(np.arctan2(*facing(r).T))
            return float(np.degrees(np.abs(f[25:] - f[:-25])).max()) + 0.15 * abs(turn)

        chord = straight(min((0, 10, -10, 20, -20, 30, -30, 40, -40), key=worst) if worst(0) > 20 else 0)
        q = p.copy()
        q[i - reach:i + reach + 1] = chord
        plan[n][0] = q
        plan[n][1].append(i)
    return [relaxed(p, sorted(c)) for p, c in plan]


def turn_deg(a: np.ndarray, b: np.ndarray) -> float:
    return abs(math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0], a @ b)))


if __name__ == "__main__":
    import json
    from pathlib import Path

    net = json.loads((Path(__file__).resolve().parent.parent / "source" / "roads.json").read_text(encoding="utf-8"))
    ls = lines(net)
    raw = sum(np.hypot(*np.diff(np.array([a[:2] for a in q["points"]], float), axis=0).T).sum() for q in net["roads"] if q["kind"] == "highway")
    print(f"{len(ls)} lines, {sum(len(c['p']) for c in ls) / 1000:.1f} km, drawn {raw / 1000:.1f} km")
    bends = np.concatenate([np.degrees(np.abs(np.diff(np.unwrap(np.arctan2(*facing(c['p'])[::6].T))))) for c in ls])
    print("turn over 6 m, degrees 50/90/99/most", np.percentile(bends, [50, 90, 99, 100]).round(1))
    rr = np.vstack([r for r, _ in rail_plan(net)])
    T = cKDTree(rr)
    for c in ls:
        d, _ = T.query(c["p"])
        i = 0
        while i < len(d):
            j = i
            while j < len(d) and d[j] < 7:
                j += 1
            if j - i > 25:
                print("beside the railway", c["ref"], j - i, "m", c["p"][(i + j) // 2].round())
            i = max(j, i + 1)
