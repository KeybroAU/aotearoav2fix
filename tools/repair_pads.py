"""Restore exclusive pads for houses whose 6 m footprint still spans a slope."""
import json, math, re, struct
from pathlib import Path
import numpy as np
from PIL import Image

WRP=Path(r"P:\maps\aotearoa\world\aotearoa.wrp")
PNG=Path(r"P:\maps\aotearoa\source\heightmap_4096.png")
META=Path(r"P:\maps\aotearoa\source\heightmap.json")
PROTO=Path(r"E:\aotearoa_workshop_stage\AotearoaFix\mpmissions\dayzOffline.aotearoa\mapgroupproto.xml")
CELL=6.25; GRID=4096; SIZE=25600.0
raw=bytearray(WRP.read_bytes())
h=np.frombuffer(bytes(raw), dtype="<f4", count=GRID*GRID, offset=24).reshape(GRID,GRID).copy()

proto=PROTO.read_text(encoding="utf-8", errors="replace")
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

def hat(x,z):
    return float(h[int(np.clip(z/CELL,0,GRID-1)), int(np.clip(x/CELL,0,GRID-1))])

def relief(x,z,rad=6.0):
    samples=[hat(x+dx,z+dz) for dx in (-rad,0,rad) for dz in (-rad,0,rad)]
    return max(samples)-min(samples)

houses=[]
for stem,x,y,z in objs:
    if stem not in floors: continue
    if not stem.startswith(("house_","village_","office","church","shed_","workshop","city_","farm_","barn_","factory","rail_station","mil_")):
        continue
    houses.append((stem,x,y,z,y+floors[stem]-0.08))

bad=[b for b in houses if relief(b[1], b[3])>1.2]
print("bad", len(bad))
# include neighbours so each building keeps its own floor height
sites=[]
for stem,x,y,z,target in houses:
    if any((x-b[1])**2+(z-b[3])**2 < 42**2 for b in bad):
        sites.append((x,z,13.0,target,stem))
print("sites", len(sites))

best_d=np.full(h.shape, 1e9, dtype=np.float32)
target_map=np.zeros_like(h)
for x,z,rad,target,stem in sites:
    blend=6.0
    r0=int(np.clip((z-rad-blend)/CELL,0,GRID-1)); r1=int(np.clip((z+rad+blend)/CELL,0,GRID-1))
    c0=int(np.clip((x-rad-blend)/CELL,0,GRID-1)); c1=int(np.clip((x+rad+blend)/CELL,0,GRID-1))
    zz=(np.arange(r0,r1+1)+0.5)*CELL; xx=(np.arange(c0,c1+1)+0.5)*CELL
    d=np.hypot(xx[None,:]-x, zz[:,None]-z).astype(np.float32)
    sub=best_d[r0:r1+1, c0:c1+1]
    take=(d<=rad+blend) & (d<sub)
    sub[take]=d[take]
    best_d[r0:r1+1, c0:c1+1]=sub
    tm=target_map[r0:r1+1, c0:c1+1]; tm[take]=target; target_map[r0:r1+1, c0:c1+1]=tm

w=np.clip((19.0-best_d)/6.0, 0, 1)
w=w*w*(3-2*w)
w[best_d<=13.0]=1.0
w[best_d>1e8]=0.0
h=np.where(w>0, h*(1-w)+target_map*w, h).astype(np.float32)

# wreck pads last
for stem,x,y,z in objs:
    if not stem.startswith("wreck_") or "c130" in stem or "v3s" in stem:
        continue
    if y-hat(x,z) <= 1.3:
        continue
    target=y-0.15
    r0=int(np.clip((z-6)/CELL,0,GRID-1)); r1=int(np.clip((z+6)/CELL,0,GRID-1))
    c0=int(np.clip((x-6)/CELL,0,GRID-1)); c1=int(np.clip((x+6)/CELL,0,GRID-1))
    for r in range(r0,r1+1):
        for c in range(c0,c1+1):
            cx=(c+0.5)*CELL; cz=(r+0.5)*CELL
            d=math.hypot(cx-x, cz-z)
            if d<=4.0:
                h[r,c]=max(float(h[r,c]), target)
            elif d<=6.0:
                t=(6.0-d)/2.0
                h[r,c]=float(h[r,c])*(1-t)+max(float(h[r,c]), target)*t
    print("wreck", stem, round(x,1), round(z,1), "terr", round(hat(x,z),2))

raw[24:24+GRID*GRID*4]=np.asarray(h,dtype="<f4").tobytes()
WRP.write_bytes(raw)
meta=json.loads(META.read_text(encoding="utf-8"))
black=float(meta["png_black_m"]); white=float(meta["png_white_m"])
scaled=np.clip((np.flipud(h)-black)/(white-black),0,1)
Image.fromarray(np.rint(scaled*65535).astype(np.uint16)).save(PNG)
left=[(relief(x,z), stem, round(x,1), round(z,1)) for stem,x,y,z,target in houses if relief(x,z)>1.2]
print("remaining relief", len(left))
for row in sorted(left, reverse=True)[:12]:
    print(" ", row)
print("wanaka", [round(hat(6149.7+dx, 5569.1+dz),2) for dx,dz in ((0,0),(6,0),(-6,0),(0,6),(0,-6))])
