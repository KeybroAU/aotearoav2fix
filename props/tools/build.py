"""Make the NZ props.

    python build.py                 everything
    python build.py NAME [NAME...]  only these (names as in the prop files, without nz_prop_)
    python build.py --list

Needs: pip install bpy numpy pillow scipy (Python 3.13). Writes KeybroNZProps/data and pictures/single.
"""
import json
import os
import subprocess
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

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
        out.save_maps(prop, *kit.bake(prop, ob, 4 if DRAFT else 8))
        info, lods = out.write(prop, ob)
        for o in lods:
            out.paint_over(o, prop.name)
        d = out.ROOT / "pictures" / "single"
        d.mkdir(parents=True, exist_ok=True)
        out.portrait(d / f"{name}.png", lods[0], "grass" if name in __import__("farm").PROPS else "boards",
                     *((600, 400) if DRAFT else (780, 520)), samples=10 if DRAFT else 24)
        (d / f"{name}.json").write_text(json.dumps(info))
        return f"{name}: triangles {info['triangles']}, size {info['size']}, {time.time() - t:.0f} s"
    except Exception:
        return f"FAILED {name}\n" + traceback.format_exc()


def launch(name):
    """Each prop gets a fresh process: Blender sometimes crashes, and then only that prop is tried again."""
    for _ in range(3):
        try:
            r = subprocess.run([sys.executable, __file__, "--one", name], capture_output=True, text=True, timeout=900)
        except subprocess.TimeoutExpired:
            continue
        for line in reversed(r.stdout.splitlines()):
            if line.startswith("RESULT "):
                return json.loads(line[7:])
    return f"FAILED {name}: crashed three times\n{r.stderr[-800:]}"


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--list"]:
        print("\n".join(table()))
        sys.exit()
    if args[:1] == ["--one"]:
        print("\nRESULT " + json.dumps(one(args[1])), flush=True)
        os._exit(0)
    bad = 0
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        for r in pool.map(launch, args or subprocess.run([sys.executable, __file__, "--list"], capture_output=True, text=True).stdout.split()):
            print(r, flush=True)
            bad += r.startswith("FAILED")
    sys.exit(bool(bad))
