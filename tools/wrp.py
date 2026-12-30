"""Read and write the object list and heightmap of world/aotearoa.wrp (the 1WZD file Terrain Builder exports)."""
from __future__ import annotations

import math
import struct
from pathlib import Path

import numpy as np

GRID = 4096
CELL = 6.25
FIRST_OBJECT = b"dz\\structures\\residential\\houses\\house_2w02.p3d"


class World:
    def __init__(self, path: Path):
        raw = Path(path).read_bytes()
        self.h = np.frombuffer(raw, "<f4", GRID * GRID, 24).reshape(GRID, GRID).copy()  # row = z, column = x
        off = raw.find(FIRST_OBJECT) - 60
        self.prefix = raw[:off]
        self.objs: list[dict] = []
        while off + 60 <= len(raw):
            size = struct.unpack_from("<I", raw, off + 52)[0]
            if size == 0 or size > 260:
                break
            m = list(struct.unpack_from("<12f", raw, off))
            oid, _, tag = struct.unpack_from("<III", raw, off + 48)
            self.objs.append({"m": m, "id": oid, "tag": tag, "path": raw[off + 60:off + 60 + size].decode("ascii")})
            off += 60 + size
        self.tail = raw[off:]

    def save(self, path: Path) -> None:
        out = bytearray(self.prefix)
        out[24:24 + GRID * GRID * 4] = self.h.astype("<f4").tobytes()
        for o in self.objs:
            p = o["path"].encode("ascii")
            out += struct.pack("<12f", *o["m"]) + struct.pack("<III", o["id"], len(p), o["tag"]) + p
        Path(path).write_bytes(bytes(out) + self.tail)

    def ground(self, x: float, z: float, shift: float = 0.0) -> float:
        fx = min(max((x - shift) / CELL, 0.0), GRID - 1.001)
        fz = min(max((z - shift) / CELL, 0.0), GRID - 1.001)
        c, r = int(fx), int(fz)
        u, v = fx - c, fz - r
        a, b, d, e = self.h[r, c], self.h[r, c + 1], self.h[r + 1, c], self.h[r + 1, c + 1]
        if u + v <= 1:
            return float(a + (b - a) * u + (d - a) * v)
        return float(e + (d - e) * (1 - u) + (b - e) * (1 - v))


def stem(o: dict) -> str:
    return o["path"].split("\\")[-1][:-4].lower()


def yaw(o: dict) -> float:
    return math.degrees(math.atan2(o["m"][6], o["m"][8])) % 360


def matrix(x: float, y: float, z: float, heading: float) -> list[float]:
    a = math.radians(heading)
    c, s = math.cos(a), math.sin(a)
    return [c, 0.0, -s, 0.0, 1.0, 0.0, s, 0.0, c, x, y, z]
