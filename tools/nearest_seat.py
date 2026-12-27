"""Nearest-building pads and a corrected rail bed."""
import json, math, re, struct
from pathlib import Path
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
        if 0<=x<=SIZE and 0<=z<=SIZE and -120<=y<=900:
            stem=Path(raw[s:i+4].decode("ascii","replace").replace("\\","/")).stem.lower()
            objs.append((stem,x,y,z))
    start=i+4

def radius_for(stem):
    if stem.startswith(("city_","rail_station","farm_","barn_","factory")): return 16.0
    if stem.startswith(("house_","village_","office","church","shed_","workshop","mil_")): return 12.0
    if stem.startswith(("wreck_","container_")) and "c130" not in stem: return 5.0
    return None

sites=[]
for stem,x,y,z in objs:
    rad=radius_for(stem)
    if rad is None: continue
    if stem in floors:
        target=y+floors[stem]-0.08
    elif stem.startswith(("wreck_","container_")):
        target=y-0.05
    else:
        continue
    sites.append((x,z,rad,target))

best_d = np.full(h.shape, 1e9, dtype=np.float32)
target_map = np.zeros_like(h)
core = np.zeros(h.shape, dtype=bool)
blend_w = np.zeros_like(h)
for x,z,rad,target in sites:
    blend=8.0
    r0=int(np.clip((z-rad-blend)/CELL,0,GRID-1)); r1=int(np.clip((z+rad+blend)/CELL,0,GRID-1))
    c0=int(np.clip((x-rad-blend)/CELL,0,GRID-1)); c1=int(np.clip((x+rad+blend)/CELL,0,GRID-1))
    zz=(np.arange(r0,r1+1)+0.5)*CELL; xx=(np.arange(c0,c1+1)+0.5)*CELL
    d=np.hypot(xx[None,:]-x, zz[:,None]-z).astype(np.float32)
    sub_d=best_d[r0:r1+1, c0:c1+1]
    take=(d<=rad+blend) & (d<sub_d)
    sub_d[take]=d[take]
    best_d[r0:r1+1, c0:c1+1]=sub_d
    tm=target_map[r0:r1+1, c0:c1+1]
    tm[take]=target
    target_map[r0:r1+1, c0:c1+1]=tm
    # recompute core/blend from winning distance after all sites: done below

# blend weight from winning distance is not stored per radius; use a fixed blend from core.
# Rebuild core: winning distance <= the winner radius is unknown, so mark core where best_d <= 12
# and use distance falloff from the winning site distance.
core = best_d <= 12.0
w = np.clip((20.0 - best_d) / 8.0, 0.0, 1.0)
w = w*w*(3-2*w)
w[core] = 1.0
w[best_d>1e8] = 0.0
h = np.where(w>0, h*(1-w)+target_map*w, h).astype(np.float32)
print("owned cells", int((w>0).sum()))

# Rails
rails=[(x,y,z) for stem,x,y,z in objs if stem=="rail_track_25"]
unused=set(range(len(rails)))
chains=[]
while unused:
    i=unused.pop(); chain=[i]; grown=True
    while grown:
        grown=False
        best=None
        for end in (chain[0], chain[-1]):
            x,y,z=rails[end]
            for j in unused:
                x2,y2,z2=rails[j]
                d=(x2-x)**2+(z2-z)**2
                if d<32**2 and (best is None or d<best[0]):
                    best=(d,j,end)
        if best:
            unused.remove(best[1])
            if best[2]==chain[0]: chain.insert(0,best[1])
            else: chain.append(best[1])
            grown=True
    chains.append(chain)

rail_d=np.full(h.shape, 1e9, dtype=np.float32)
rail_t=np.zeros_like(h)
for chain in chains:
    pts=[rails[i] for i in chain]
    segs=list(zip(pts, pts[1:])) or [(pts[0], pts[0])]
    for a,b in segs:
        dist=math.hypot(b[0]-a[0], b[2]-a[2]) or 1.0
        steps=max(2, int(dist/3.0))
        for k in range(steps+1):
            t=k/steps
            x=a[0]+(b[0]-a[0])*t
            y=a[1]+(b[1]-a[1])*t
            z=a[2]+(b[2]-a[2])*t
            target=y+0.48
            rad,blend=6.0,6.0
            r0=int(np.clip((z-rad-blend)/CELL,0,GRID-1)); r1=int(np.clip((z+rad+blend)/CELL,0,GRID-1))
            c0=int(np.clip((x-rad-blend)/CELL,0,GRID-1)); c1=int(np.clip((x+rad+blend)/CELL,0,GRID-1))
            zz=(np.arange(r0,r1+1)+0.5)*CELL; xx=(np.arange(c0,c1+1)+0.5)*CELL
            d=np.hypot(xx[None,:]-x, zz[:,None]-z).astype(np.float32)
            sub=rail_d[r0:r1+1, c0:c1+1]
            take=(d<=rad+blend) & (d<sub)
            sub[take]=d[take]
            rail_d[r0:r1+1, c0:c1+1]=sub
            rt=rail_t[r0:r1+1, c0:c1+1]
            rt[take]=target
            rail_t[r0:r1+1, c0:c1+1]=rt

rw=np.clip((12.0-rail_d)/6.0, 0, 1)
rw=rw*rw*(3-2*rw)
rw[rail_d<=6.0]=1
rw[rail_d>1e8]=0
rw[core]=0  # keep building floors
h=np.where(rw>0, h*(1-rw)+rail_t*rw, h).astype(np.float32)

raw[24:24+GRID*GRID*4]=np.asarray(h,dtype="<f4").tobytes()
WRP.write_bytes(raw)
meta=json.loads(META.read_text(encoding="utf-8"))
black=float(meta["png_black_m"]); white=float(meta["png_white_m"])
scaled=np.clip((np.flipud(h)-black)/(white-black),0,1)
Image.fromarray(np.rint(scaled*65535).astype(np.uint16)).save(PNG)

x,z=6149.68,5569.10
r=int(z/CELL); c=int(x/CELL)
print("wanaka window")
print(np.round(h[r-2:r+3, c-2:c+3], 2))
print("rail", float(h[int(8390.7/CELL), int(13124.2/CELL)]), float(h[int(8378/CELL), int(13124.2/CELL)]), float(h[int(8402/CELL), int(13124.2/CELL)]))
