"""python sheet.py OUT.jpg COLUMNS WIDTH NAME...   one labelled picture from pictures/single."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import art

D = Path(__file__).resolve().parents[1] / "pictures" / "single"


def sheet(out, cols, w, names, folder=D):
    h = w * 2 // 3
    rows = -(-len(names) // cols)
    im = Image.new("RGB", (cols * w, rows * h), "#15171a")
    for i, n in enumerate(names):
        t = Image.open(folder / f"{n}.png").convert("RGB").resize((w, h), Image.LANCZOS)
        im.paste(t, (i % cols * w, i // cols * h))
        d = ImageDraw.Draw(im)
        js = folder / f"{n}.json"
        text = json.loads(js.read_text())["title"] if js.exists() else n
        f = art.font(max(12, w // 42))
        x, y = i % cols * w + w // 60, (i // cols + 1) * h - w // 18
        d.rectangle([x, y, x + d.textlength(text, font=f) + w // 40, y + w // 24], fill="#101010")
        d.text((x + w // 80, y + w // 48), text, font=f, fill="white", anchor="lm")
    im.save(out, quality=88)


if __name__ == "__main__":
    sheet(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:])
