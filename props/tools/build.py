"""Make the NZ props.

    python build.py                 everything
    python build.py NAME [NAME...]  only these (names as in the prop files, without nz_prop_)
    python build.py --list

Needs: pip install bpy numpy pillow scipy (Python 3.13). Writes KeybroNZProps/data and pictures/single.
"""
import json
import os
import sys
import time
import traceback
from multiprocessing import Pool

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))


DRAFT = bool(os.environ.get("DRAFT"))     # DRAFT=1: small and quick, for looking at shapes


def table():
    import farm
    import rooms
    return {**farm.PROPS, **rooms.PROPS}


def one(name):
    t = time.time()
    try:
        import kit
        import out
        kit.reset(sum(map(ord, name)))
        bpy = kit.bpy
        bpy.context.scene.render.threads_mode, bpy.context.scene.render.threads = "FIXED", 1
        fn = table()[name]
        prop = fn()
        prop.name = "nz_prop_" + name
        if DRAFT:
            prop.tex //= 2
        ob = kit.join(prop)
        out.save_maps(prop, *kit.bake(prop, ob, 4 if DRAFT else 12))
        info, lods = out.write(prop, ob)
        for o in lods:
            out.paint_over(o, prop.name)
        d = out.ROOT / "pictures" / "single"
        d.mkdir(parents=True, exist_ok=True)
        out.portrait(d / f"{name}.png", lods[0], "grass" if name in __import__("farm").PROPS else "boards",
                     *((600, 400) if DRAFT else (960, 640)), samples=10 if DRAFT else 32)
        (d / f"{name}.json").write_text(json.dumps(info))
        return f"{name}: triangles {info['triangles']}, size {info['size']}, {time.time() - t:.0f} s"
    except Exception:
        return f"FAILED {name}\n" + traceback.format_exc()


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--list"]:
        print("\n".join(table()))
        sys.exit()
    bad = 0
    with Pool(os.cpu_count(), maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(one, args or list(table()), chunksize=1):
            print(r, flush=True)
            bad += r.startswith("FAILED")
    sys.exit(bool(bad))
