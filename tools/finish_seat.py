"""Finish remaining building pads, rail spans, wrecks, and stations."""
import math
import re
import struct
from pathlib import Path
import json
import numpy as np
from PIL import Image

WRP = Path(r"P:\maps\aotearoa\world\aotearoa.wrp")
PNG = Path(r"P:\maps\aotearoa\source\heightmap_4096.png")
META = Path(r"P:\maps\aotearoa\source\heightmap.json")
PROTO = Path(r"E:\aotearoa_workshop_stage\AotearoaFix\mpmissions\dayzOffline.aotearoa\mapgroupproto.xml")
CELL=6.25; GRID=4096; SIZE=25600.0

raw = bytearray(WRP.read_bytes())
h = np.frombuffer(bytes(raw), dtype="<f4", count=GRID*GRID, offset=24).reshape(GRID, GRID).copy()

proto = PROTO.read_text(encoding="utf-8", errors="replace")
floors={}
for gm in re.finditer(r'<group name="([^"]+)"[^>]*>(.*?)</group>', proto, re.S):
    ys=[]
    for cm in re.finditer(r'<container name="([^"]+)"[^>]*>(.*?)</container>', gm.group(2), re.S):
        if "lootfloor" in cm.group(1).lower() or 'tag name="floor"' in cm.group(2):
            ys += [float(p) for p in re.findall(r'<point pos="[^"]*? ([0-9.\-]+) [^"]*"', cm.group(2))]
    if ys:
        floors[gm.group(1).lower().replace("land_","")] = min(ys)

objs=[]
start=0
while True:
    i=raw.find(b".p3d", start)
    if i<0: break
    s=i
    while s>0 and 32<=raw[s-1]<127: s-=1
    if s>=24:
        x,y,z=struct.unpack_from("<fff", raw, s-24)
        if 0<=x<=SIZE and 0<=z<=SIZE:
            stem=Path(raw[s:i+4].decode("ascii","replace").replace("\\","/")).stem.lower()
            objs.append((stem,x,y,z))
    start=i+4

def hat(x,z):
    r=int(np.clip(z/CELL,0,GRID-1)); c=int(np.clip(x/CELL,0,GRID-1))
    return float(h[r,c])

def patch(x,z,radius,target,blend):
    r0=int(np.clip((z-radius-blend)/CELL,0,GRID-1)); r1=int(np.clip((z+radius+blend)/CELL,0,GRID-1))
    c0=int(np.clip((x-radius-blend)/CELL,0,GRID-1)); c1=int(np.clip((x+radius+blend)/CELL,0,GRID-1))
    zz=(np.arange(r0,r1+1)+0.5)*CELL; xx=(np.arange(c0,c1+1)+0.5)*CELL
    d=np.hypot(xx[None,:]-x, zz[:,None]-z)
    w=np.clip((radius+blend-d)/max(blend,0.1),0,1); w=w*w*(3-2*w); w[d<=radius]=1
    patch=h[r0:r1+1,c0:c1+1]
    h[r0:r1+1,c0:c1+1]=patch*(1-w)+target*w

def relief(x,z,rad):
    r0=int(np.clip((z-rad)/CELL,0,GRID-1)); r1=int(np.clip((z+rad)/CELL,0,GRID-1))
    c0=int(np.clip((x-rad)/CELL,0,GRID-1)); c1=int(np.clip((x+rad)/CELL,0,GRID-1))
    p=h[r0:r1+1,c0:c1+1]
    return float(p.max()-p.min()), float(p.max()), float(p.min())

# Remaining building pads, largest buildings last so they win overlaps.
buildings=[]
for stem,x,y,z in objs:
    if stem not in floors:
        continue
    if stem.startswith(("house_","farm_","barn_","shed_","village_","city_","office","church","factory","workshop","mil_barracks","rail_station")):
        buildings.append((stem,x,y,z))
buildings.sort(key=lambda b: 0 if b[0].startswith("house_") else 1)
fixed=0
for stem,x,y,z in buildings:
    rad = 16.0 if stem.startswith(("city_","rail_station","farm_","barn_")) else 13.0
    target = y + floors[stem] - 0.08
    rel, tmax, tmin = relief(x,z,rad*0.7)
    if rel < 1.2 and tmax < target + 0.35 and tmin > target - 1.0:
        continue
    patch(x,z,rad,target,12.0)
    fixed += 1
print("repadded", fixed)

# Rail spans: interpolate between neighbouring pieces and grade the bed.
rails=[(x,y,z) for stem,x,y,z in objs if stem=="rail_track_25"]
graded=0
for i,(x,y,z) in enumerate(rails):
    # nearest neighbour
    best=None; bestd=1e9
    for x2,y2,z2 in rails:
        d=(x2-x)**2+(z2-z)**2
        if 1<d<bestd and d<32**2:
            bestd=d; best=(x2,y2,z2)
    if best is None:
        samples=[(x,y,z)]
    else:
        samples=[]
        for t in np.linspace(0,1,6):
            samples.append((x+(best[0]-x)*t, y+(best[1]-y)*t, z+(best[2]-z)*t))
    for sx,sy,sz in samples:
        target=sy+0.48
        if abs(hat(sx,sz)-target) < 0.7:
            continue
        patch(sx,sz,6.5,target,8.0)
        graded += 1
print("rail span samples graded", graded)

# Wrecks and containers on slopes.
wrecks=0
for stem,x,y,z in objs:
    if not (stem.startswith("wreck_") or stem.startswith("container_")):
        continue
    if stem.startswith("wreck_c130"):
        continue
    rel,tmax,tmin=relief(x,z,6.0)
    if rel<1.0 and abs(hat(x,z)-y)<0.8:
        continue
    patch(x,z,6.0,y-0.05,8.0)
    wrecks += 1
print("wreck pads", wrecks)

raw[24:24+GRID*GRID*4]=np.asarray(h,dtype="<f4").tobytes()
WRP.write_bytes(raw)
meta=json.loads(META.read_text(encoding="utf-8"))
black=float(meta["png_black_m"]); white=float(meta["png_white_m"])
scaled=np.clip((np.flipud(h)-black)/(white-black),0,1)
Image.fromarray(np.rint(scaled*65535).astype(np.uint16)).save(PNG)
print("wrote")

# verify wanaka and rail
x,z=6149.68,5569.10
print("wanaka relief", relief(x,z,8))
print("rail origin terr", hat(13124.2,8390.7), "along", hat(13124.2,8378), hat(13124.2,8402))
