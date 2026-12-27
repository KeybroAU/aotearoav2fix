"""Final exclusive pads and a single rail-bed grade."""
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
    if stem.startswith(("wreck_","container_")) and not stem.startswith("wreck_c130"): return 5.0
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
print("sites", len(sites))

# Nearest site owns each cell inside its radius; blend outside.
# Process in tiles around sites to avoid a full-map nearest search.
weight = np.zeros_like(h)
target_map = np.zeros_like(h)
for x,z,rad,target in sites:
    blend=10.0
    r0=int(np.clip((z-rad-blend)/CELL,0,GRID-1)); r1=int(np.clip((z+rad+blend)/CELL,0,GRID-1))
    c0=int(np.clip((x-rad-blend)/CELL,0,GRID-1)); c1=int(np.clip((x+rad+blend)/CELL,0,GRID-1))
    zz=(np.arange(r0,r1+1)+0.5)*CELL; xx=(np.arange(c0,c1+1)+0.5)*CELL
    d=np.hypot(xx[None,:]-x, zz[:,None]-z)
    w=np.clip((rad+blend-d)/blend,0,1); w=w*w*(3-2*w); w[d<=rad]=1.0
    # nearer / stronger claim wins
    claim = w
    sub_w = weight[r0:r1+1, c0:c1+1]
    sub_t = target_map[r0:r1+1, c0:c1+1]
    take = claim > sub_w
    sub_w[take] = claim[take]
    sub_t[take] = target
    weight[r0:r1+1, c0:c1+1] = sub_w
    target_map[r0:r1+1, c0:c1+1] = sub_t

h = np.where(weight>0, h*(1-weight)+target_map*weight, h).astype(np.float32)
print("building cells", int((weight>0).sum()))

# Rail bed from chained pieces.
rails=[(x,y,z) for stem,x,y,z in objs if stem=="rail_track_25"]
unused=set(range(len(rails)))
chains=[]
while unused:
    i=unused.pop(); chain=[i]
    grown=True
    while grown:
        grown=False
        ends=[chain[0], chain[-1]]
        best=None
        for end in ends:
            x,y,z=rails[end]
            for j in unused:
                x2,y2,z2=rails[j]
                d=(x2-x)**2+(z2-z)**2
                if d<32**2 and (best is None or d<best[0]):
                    best=(d,j,end)
        if best:
            unused.remove(best[1])
            if best[2]==chain[0]: chain.insert(0, best[1])
            else: chain.append(best[1])
            grown=True
    chains.append(chain)

rail_w = np.zeros_like(h)
rail_t = np.zeros_like(h)
samples=0
for chain in chains:
    pts=[rails[i] for i in chain]
    for a,b in zip(pts, pts[1:]+pts[-1:]):
        dist=math.hypot(b[0]-a[0], b[2]-a[2]) or 1.0
        steps=max(2, int(dist/3.0))
        for k in range(steps+1):
            t=k/steps
            x=a[0]+(b[0]-a[0])*t
            y=a[1]+(b[1]-a[1])*t
            z=a[2]+(b[2]-a[2])*t
            target=y+0.48
            rad, blend=5.5, 7.0
            r0=int(np.clip((z-rad-blend)/CELL,0,GRID-1)); r1=int(np.clip((z+rad+blend)/CELL,0,GRID-1))
            c0=int(np.clip((x-rad-blend)/CELL,0,GRID-1)); c1=int(np.clip((x+rad+blend)/CELL,0,GRID-1))
            zz=(np.arange(r0,r1+1)+0.5)*CELL; xx=(np.arange(c0,c1+1)+0.5)*CELL
            d=np.hypot(xx[None,:]-x, zz[:,None]-z)
            w=np.clip((rad+blend-d)/blend,0,1); w=w*w*(3-2*w); w[d<=rad]=1
            sub=rail_w[r0:r1+1,c0:c1+1]
            take=w>sub
            sub[take]=w[take]
            rail_t[r0:r1+1,c0:c1+1][take]=target
            rail_w[r0:r1+1,c0:c1+1]=sub
            samples += 1
# Rails win over building blend, but not over a building core.
rail_w = np.where(weight>=0.99, 0.0, rail_w)
h = np.where(rail_w>0, h*(1-rail_w)+rail_t*rail_w, h).astype(np.float32)
print("rail samples", samples, "rail cells", int((rail_w>0).sum()), "chains", len(chains))

raw[24:24+GRID*GRID*4]=np.asarray(h,dtype="<f4").tobytes()
WRP.write_bytes(raw)
meta=json.loads(META.read_text(encoding="utf-8"))
black=float(meta["png_black_m"]); white=float(meta["png_white_m"])
scaled=np.clip((np.flipud(h)-black)/(white-black),0,1)
Image.fromarray(np.rint(scaled*65535).astype(np.uint16)).save(PNG)

def relief(x,z,rad):
    r0=int(np.clip((z-rad)/CELL,0,GRID-1)); r1=int(np.clip((z+rad)/CELL,0,GRID-1))
    c0=int(np.clip((x-rad)/CELL,0,GRID-1)); c1=int(np.clip((x+rad)/CELL,0,GRID-1))
    p=h[r0:r1+1,c0:c1+1]
    return float(p.min()), float(p.max()), float(p.max()-p.min())
print("wanaka", relief(6149.68,5569.10,8))
r=int(8390.7/CELL); c=int(13124.2/CELL)
print("rail origin terr", float(h[r,c]))
print("rail along", float(h[int(8378/CELL), c]), float(h[int(8402/CELL), c]))
