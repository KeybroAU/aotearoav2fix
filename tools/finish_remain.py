"""Safer remaining seating: widen slope pads and cut rail-bridge spans only."""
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

def hat(x,z):
    r=int(np.clip(z/CELL,0,GRID-1)); c=int(np.clip(x/CELL,0,GRID-1))
    return float(h[r,c])

def relief(x,z,rad=6.0):
    samples=[]
    for dx in (-rad, 0, rad):
        for dz in (-rad, 0, rad):
            samples.append(hat(x+dx, z+dz))
    return max(samples)-min(samples)

rails=[(x,y,z) for stem,x,y,z in objs if stem=="rail_track_25"]
bridges=[(x,y,z) for stem,x,y,z in objs if stem=="rail_bridge_40"]
cuts=0
for x,y,z in bridges:
    near=sorted((math.hypot(rx-x, rz-z), rx, ry, rz) for rx,ry,rz in rails if math.hypot(rx-x, rz-z)<28)
    if not near:
        continue
    deck=float(np.median([ry for _,_,ry,_ in near[:4]]))
    pair=min(((math.hypot(bx-x, bz-z), bx, bz) for bx,by,bz in bridges if (bx,bz)!=(x,z)), default=None)
    if pair and pair[0]<28:
        ax, az = pair[1]-x, pair[2]-z
    else:
        ax, az = near[0][1]-x, near[0][3]-z
    length=math.hypot(ax,az) or 1.0
    ux, uz = ax/length, az/length
    px, pz = -uz, ux
    target=deck-2.2
    r0=int(np.clip((z-28)/CELL,0,GRID-1)); r1=int(np.clip((z+28)/CELL,0,GRID-1))
    c0=int(np.clip((x-28)/CELL,0,GRID-1)); c1=int(np.clip((x+28)/CELL,0,GRID-1))
    changed=False
    for r in range(r0, r1+1):
        for c in range(c0, c1+1):
            cx=(c+0.5)*CELL; cz=(r+0.5)*CELL
            along=(cx-x)*ux + (cz-z)*uz
            across=(cx-x)*px + (cz-z)*pz
            if abs(along)<=20 and abs(across)<=6.0 and h[r,c] > target:
                end=max(0.0, (abs(along)-12.0)/8.0)
                want=target*(1.0-end) + float(h[r,c])*end
                if want < h[r,c]-0.05:
                    h[r,c]=want
                    changed=True
    if changed:
        cuts += 1
print("bridge spans cut", cuts)

sites=[]
for stem,x,y,z in objs:
    if not stem.startswith(("house_","village_","office","church","shed_","workshop","city_","farm_","barn_","factory","rail_station","mil_")):
        continue
    if relief(x,z,6.0) <= 1.6 and relief(x,z,8.0) <= 2.2:
        continue
    if stem in floors:
        target=y+floors[stem]-0.08
    else:
        target=hat(x,z)
    rad=10.0 if "guardtower" in stem else 13.0
    sites.append((x,z,rad,target,stem))

best_d=np.full(h.shape, 1e9, dtype=np.float32)
target_map=np.zeros_like(h)
radius_map=np.zeros_like(h)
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
    rm=radius_map[r0:r1+1, c0:c1+1]; rm[take]=rad; radius_map[r0:r1+1, c0:c1+1]=rm

w=np.zeros_like(h)
owned=best_d<1e8
# core inside the winning radius, blend over 6 m beyond it
core=owned & (best_d<=radius_map)
fade=owned & ~core
w[core]=1.0
w[fade]=np.clip((radius_map[fade]+6.0-best_d[fade])/6.0, 0, 1)
w=w*w*(3-2*w)
w[core]=1.0
h=np.where(w>0, h*(1-w)+target_map*w, h).astype(np.float32)
print("slope pads", len(sites))

# Seat wrecks whose origin is clearly above local ground, excluding models with a known origin lift.
SKIP_WRECK=("c130","v3s")
wreck_n=0
for stem,x,y,z in objs:
    if not stem.startswith("wreck_"):
        continue
    if any(tag in stem for tag in SKIP_WRECK):
        continue
    terr=hat(x,z)
    if y-terr > 1.3:
        # drop a small pad under the wreck to just below the origin
        target=y-0.15
        # only raise terrain; a floating wreck means ground is too low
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
        wreck_n += 1
        print(f"  wreck {stem} {x:.1f},{z:.1f} origin {y:.2f} was {terr:.2f}")
print("wreck pads", wreck_n)

raw[24:24+GRID*GRID*4]=np.asarray(h,dtype="<f4").tobytes()
WRP.write_bytes(raw)
meta=json.loads(META.read_text(encoding="utf-8"))
black=float(meta["png_black_m"]); white=float(meta["png_white_m"])
scaled=np.clip((np.flipud(h)-black)/(white-black),0,1)
Image.fromarray(np.rint(scaled*65535).astype(np.uint16)).save(PNG)
print("wrote wrp")
for x,z,rad,target,stem in sites:
    print(f"  {stem} {x:.1f},{z:.1f} relief6 {relief(x,z,6):.2f} terr {hat(x,z):.2f}")
