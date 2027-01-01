"""Flat artwork: signs, labels, cloth patterns and wall pictures. All drawn here, no logos copied."""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "art_cache"
FONTS = HERE.parents[1] / "tools" / "fonts"
BOLD, SANS, SERIF = "DejaVuSans-Bold.ttf", "DejaVuSans.ttf", "DejaVuSerif-Bold.ttf"


def font(size, face=BOLD):
    return ImageFont.truetype(str(FONTS / face), size)


def keep(name, make):
    OUT.mkdir(exist_ok=True)
    p = OUT / f"{name}.png"
    if not p.exists():
        st = random.getstate()
        random.seed(name)
        im = make()
        random.setstate(st)
        tmp = p.with_suffix(f".{random.random()}.tmp.png")
        im.save(tmp)
        tmp.replace(p)
    return p


def words(d, xy, text, size, fill, face=BOLD, anchor="mm", squeeze=None):
    f = font(size, face)
    if squeeze:
        while d.textlength(text, font=f) > squeeze and size > 8:
            size -= 2
            f = font(size, face)
    d.text(xy, text, font=f, fill=fill, anchor=anchor)


def hand(im, xy, text, size, fill, lean=0.0, wob=2):
    """Brush lettering: each letter a little off."""
    x, y = xy
    f = font(size, BOLD)
    for ch in text:
        t = Image.new("L", (size * 2, size * 2), 0)
        ImageDraw.Draw(t).text((size, size), ch, font=f, fill=255, anchor="mm")
        t = t.rotate(random.uniform(-5, 5) + lean, resample=Image.BICUBIC)
        im.paste(Image.new("RGB", t.size, fill), (int(x - size + random.uniform(-wob, wob)), int(y - size + random.uniform(-wob * 2, wob * 2))), t)
        x += ImageDraw.Draw(im).textlength(ch, font=f) * 0.96


def kiwi(d, cx, cy, s, fill):
    """A plain walking kiwi, facing left."""
    d.ellipse([cx - .30 * s, cy - .30 * s, cx + .48 * s, cy + .24 * s], fill=fill)
    d.ellipse([cx - .52 * s, cy - .36 * s, cx - .24 * s, cy - .10 * s], fill=fill)
    d.polygon([(cx - .40 * s, cy - .12 * s), (cx - .28 * s, cy - .34 * s), (cx + .02 * s, cy - .28 * s), (cx - .18 * s, cy + .12 * s)], fill=fill)
    d.polygon([(cx - .49 * s, cy - .28 * s), (cx - .47 * s, cy - .18 * s), (cx - .92 * s, cy + .12 * s)], fill=fill)
    for x, k in ((-.02, -.10), (.16, .08)):
        d.line([(cx + x * s, cy + .18 * s), (cx + (x + .05) * s, cy + .36 * s), (cx + (x + k) * s, cy + .52 * s)], fill=fill, width=int(.06 * s), joint="curve")
        fx, fy = cx + (x + k) * s, cy + .52 * s
        for a in (-.16, -.06, .07):
            d.line([(fx, fy), (fx + a * s, fy + .045 * s)], fill=fill, width=int(.035 * s))


def blank(w, h, c):
    im = Image.new("RGB", (w, h), c)
    return im, ImageDraw.Draw(im)


# --- signs -----------------------------------------------------------------------------------
def finger(text, km, bg="#e9b81c", fg="#151515"):
    def make():
        im, d = blank(1024, 176, bg)
        d.rounded_rectangle([8, 8, 1015, 167], 16, outline=fg, width=7)
        words(d, (44, 88), text, 96, fg, anchor="lm", squeeze=720)
        words(d, (980, 88), str(km), 96, fg, anchor="rm")
        return im
    return keep(f"finger_{text}_{km}", make)


def kiwi_sign():
    def make():
        im, d = blank(512, 512, "#f0b517")
        d.rounded_rectangle([12, 12, 500, 500], 30, outline="#111111", width=12)
        im = im.rotate(-45)            # drawn upright below, the plate hangs as a diamond
        t = Image.new("RGB", (512, 512), "#f0b517")
        kiwi(ImageDraw.Draw(t), 276, 246, 250, "#111111")
        t = t.rotate(-45)
        base, bd = blank(512, 512, "#f0b517")
        mask = Image.new("L", (512, 512), 0)
        ImageDraw.Draw(mask).ellipse([10, 10, 502, 502], fill=255)
        base.paste(t, (0, 0), mask)
        bd.rounded_rectangle([14, 14, 498, 498], 30, outline="#111111", width=12)
        return base
    return keep("kiwi_sign", make)


def plate(key, lines, bg, fg, w=768, h=384, border=True):
    def make():
        im, d = blank(w, h, bg)
        if border:
            d.rounded_rectangle([10, 10, w - 11, h - 11], 22, outline=fg, width=9)
        tot = sum(s for _, s in lines) * 1.25
        y = h / 2 - tot / 2
        for t, s in lines:
            words(d, (w / 2, y + s * .62), t, s, fg, squeeze=w * .86)
            y += s * 1.25
        return im
    return keep("plate_" + key, make)


def doc_sign():
    def make():
        im, d = blank(1024, 640, "#24452c")
        y = "#f3d34a"
        words(d, (60, 92), "Rimu Gully Track", 84, y, anchor="lm", squeeze=900)
        d.line([(60, 158), (964, 158)], fill=y, width=5)
        for i, (a, b) in enumerate((("Lookout", "20 min"), ("Swingbridge", "1 hr 15 min"), ("Tarn Hut", "4 hr"), ("Road end via ridge", "2 days"))):
            words(d, (60, 224 + i * 76), a, 54, y, SANS, "lm")
            words(d, (964, 224 + i * 76), b, 54, y, SANS, "rm")
        words(d, (60, 575), "No dogs. Kiwi live here.", 42, "#f5f2e2", SANS, "lm")
        kiwi(d, 920, 560, 92, "#f5f2e2")
        return im
    return keep("doc_sign", make)


def brushed(key, lines, bg, fg, w=768, h=512):
    def make():
        im, d = blank(w, h, bg)
        y = h / 2 - sum(s for _, s in lines) * .62 + lines[0][1] * .5
        for t, s in lines:
            tw = d.textlength(t, font=font(s)) * .96
            hand(im, (w / 2 - tw / 2 + s * .3, y), t, s, fg)
            y += s * 1.22
        return im.filter(ImageFilter.GaussianBlur(.7))
    return keep("brush_" + key, make)


# --- cloth, lino, paper (repeat without a seam) -------------------------------------------------
def flowers(key, bg, petals, leaf, n=9, size=512):
    def make():
        im, d = blank(size, size, bg)

        def each(x, y, r, fn):
            for ox in (-size, 0, size):
                for oy in (-size, 0, size):
                    if -r * 2 < x + ox < size + r * 2 and -r * 2 < y + oy < size + r * 2:
                        fn(x + ox, y + oy)
        spots = []
        for _ in range(900):
            x, y = random.random() * size, random.random() * size
            if all(min(abs(x - a), size - abs(x - a)) ** 2 + min(abs(y - b), size - abs(y - b)) ** 2 > (size / n * 1.25) ** 2 for a, b in spots):
                spots.append((x, y))
        for x, y in spots:
            r, c, a0 = size / n * random.uniform(.38, .62), random.choice(petals), random.random() * 6.28

            def leafs(px, py):
                for k in range(3):
                    a = a0 + k * 2.1
                    q = [(px + math.cos(a) * r * 1.9, py + math.sin(a) * r * 1.9), (px + math.cos(a + .45) * r * 1.1, py + math.sin(a + .45) * r * 1.1), (px, py),
                         (px + math.cos(a - .45) * r * 1.1, py + math.sin(a - .45) * r * 1.1)]
                    d.polygon(q, fill=leaf)
            each(x, y, r * 2, leafs)

            def bloom(px, py):
                dark = tuple(int(int(c[i:i + 2], 16) * .68) for i in (1, 3, 5))
                for ring, col, k in ((.62, c, 6), (.34, dark, 5)):
                    for i in range(k):
                        a = a0 + i * 2 * math.pi / k
                        qx, qy, qr = px + math.cos(a) * r * ring, py + math.sin(a) * r * ring, r * (.52 if ring > .5 else .3)
                        d.ellipse([qx - qr, qy - qr, qx + qr, qy + qr], fill=col)
                d.ellipse([px - r * .2, py - r * .2, px + r * .2, py + r * .2], fill="#3a2a14")
            each(x, y, r * 2, bloom)
        return im.filter(ImageFilter.GaussianBlur(.8))
    return keep("flowers_" + key, make)


def tartan(key, bg, stripes, size=512):
    """stripes: (start, width, colour) in 0..1"""
    def make():
        im = Image.new("RGB", (size, size), bg)
        for vert in (0, 1):
            over = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            d = ImageDraw.Draw(over)
            for a, w, c in stripes:
                rgb = tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
                box = [a * size, 0, (a + w) * size, size] if vert else [0, a * size, size, (a + w) * size]
                d.rectangle(box, fill=(*rgb, 135))
            im.paste(over, (0, 0), over)
        px = im.load()
        for y in range(size):
            for x in range(size):
                if (x + y) % 6 < 3:
                    px[x, y] = tuple(int(v * .88) for v in px[x, y])
        return im
    return keep("tartan_" + key, make)


def stripes(key, cols, size=512):
    def make():
        im, d = blank(size, size, cols[0])
        w = size / len(cols)
        for i, c in enumerate(cols):
            d.rectangle([0, i * w, size, (i + 1) * w], fill=c)
        return im
    return keep("stripes_" + key, make)


def crochet(size=768):
    """Granny squares, dark borders."""
    cols = ["#c4562b", "#d9a32f", "#6f7f35", "#8a2f2b", "#d8cdb2", "#3f6a73", "#a85a7a"]

    def make():
        im, d = blank(size, size, "#26201c")
        k = 4
        s = size // k
        for i in range(k):
            for j in range(k):
                c = random.sample(cols, 3)
                x, y = i * s, j * s
                for q, col in enumerate(c):
                    m = 9 + q * s * .15
                    d.rectangle([x + m, y + m, x + s - m, y + s - m], fill=col)
                    for t in range(int((s - 2 * m) / 14)):
                        for e in ((x + m + 7 + t * 14, y + m + 7), (x + m + 7 + t * 14, y + s - m - 7), (x + m + 7, y + m + 7 + t * 14), (x + s - m - 7, y + m + 7 + t * 14)):
                            d.ellipse([e[0] - 2, e[1] - 2, e[0] + 2, e[1] + 2], fill="#26201c")
                d.ellipse([x + s / 2 - 8, y + s / 2 - 8, x + s / 2 + 8, y + s / 2 + 8], fill="#d9a32f")
        return im
    return keep("crochet", make)


def formica(key, bg, fleck, size=512):
    def make():
        im, d = blank(size, size, bg)
        for _ in range(900):
            x, y, r = random.random() * size, random.random() * size, random.uniform(1, 4)
            d.ellipse([x - r, y - r * .6, x + r, y + r * .6], fill=random.choice(fleck))
        return im.filter(ImageFilter.GaussianBlur(.6))
    return keep("formica_" + key, make)


# --- wall pictures, books, labels -----------------------------------------------------------------
def landscape(key):
    """Painted scenery: a lake and mountain, a coast, or a paddock."""
    def make():
        w, h = 768, 512
        im, d = blank(w, h, "#9fb6c4")
        for y in range(h // 2 + 40):
            t = y / (h / 2)
            d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * min(1, t)) for a, b in zip((96, 138, 170), (222, 214, 190))))

        def ridge(base, amp, rough, col, snow=None):
            pts, y = [], [0.0] * (w + 1)
            ph = [(random.random() * 6, random.uniform(.6, 1.4)) for _ in range(7)]
            for x in range(w + 1):
                y[x] = base - sum(amp / (k + 1) ** rough * abs(math.sin(x / w * (k + 1) * 3 * f + p)) for k, (p, f) in enumerate(ph))
                pts.append((x, y[x]))
            d.polygon(pts + [(w, h), (0, h)], fill=col)
            if snow:
                for x in range(0, w, 2):
                    dy = snow - y[x]
                    if dy > 0:
                        d.line([(x, y[x]), (x + random.uniform(-9, 9), y[x] + dy * random.uniform(.25, .95))], fill="#eef1f2", width=3)
            return y
        if key == "lake":
            ridge(290, 190, 1.1, "#66788a", 220)
            ridge(310, 90, .9, "#4c6158")
            d.rectangle([0, 310, w, h], fill="#5d8a9c")
            for _ in range(700):
                x, y = random.random() * w, random.uniform(312, h)
                d.line([(x, y), (x + random.uniform(10, 50), y)], fill=random.choice(["#7fa6b2", "#476f80", "#a9c2c4"]), width=2)
            for _ in range(1500):
                x = random.random() * w
                y = h - random.random() ** 2 * 110 * (1 - .5 * math.sin(x / w * 3.1))
                d.line([(x, y), (x + random.uniform(-4, 4), y - random.uniform(10, 34))], fill=random.choice(["#a3884a", "#6f6a35", "#c4a55e", "#7b4f83"]), width=2)
        elif key == "coast":
            ridge(300, 110, 1, "#57705a")
            d.rectangle([0, 280, w, h], fill="#3f7f8c")
            for i in range(9):
                y = 300 + i * 14
                d.line([(x, y + 5 * math.sin(x / 30 + i * 2)) for x in range(0, w, 8)], fill="#dfe9e6", width=1 + i // 3)
            d.polygon([(0, 440), (w, 400), (w, h), (0, h)], fill="#d8c69a")
            for cx, cy, r in ((560, 190, 120), (640, 210, 100), (500, 220, 90)):
                for _ in range(260):
                    a, q = random.random() * 6.3, r * random.random() ** .5
                    x, y = cx + math.cos(a) * q, cy + math.sin(a) * q * .7
                    d.ellipse([x - 9, y - 7, x + 9, y + 7], fill=random.choice(["#2f4a2c", "#3d5c34", "#a8231f", "#c8322a", "#244023"]))
            d.line([(560, 400), (575, 260), (620, 220)], fill="#4b3a2c", width=16)
        else:
            ridge(300, 120, 1, "#7f9a5a")
            ridge(360, 70, .9, "#68863f")
            d.rectangle([0, 360, w, h], fill="#6f8f3f")
            for _ in range(70):
                x, y = random.random() * w, random.uniform(330, h - 20)
                s = (y - 250) / 22
                d.ellipse([x - s, y - s * .7, x + s, y + s * .6], fill="#e6e0cf")
                d.ellipse([x - s * 1.3, y - s * .5, x - s * .7, y + s * .1], fill="#2f2a25")
        return im.filter(ImageFilter.GaussianBlur(1.6))
    return keep("land_" + key, make)


def tea_towel():
    def make():
        im, d = blank(384, 640, "#ece5d2")
        d.rectangle([14, 14, 369, 625], outline="#a2332b", width=8)
        words(d, (192, 62), "AOTEAROA", 46, "#a2332b", SERIF)
        words(d, (192, 108), "New Zealand", 28, "#2e5740", SERIF)
        kiwi(d, 214, 236, 180, "#5a3d25")
        for i, (a, b) in enumerate((("Pavlova", "#c96a7c"), ("Jandals", "#33667f"), ("Pohutukawa", "#b02a25"), ("Pipi", "#8a7546"), ("Gumboots", "#3a3a38"))):
            words(d, (192, 400 + i * 42), a, 30, b, SERIF)
        return im
    return keep("tea_towel", make)


def calendar():
    def make():
        im, d = blank(384, 576, "#efeadc")
        p = Image.open(landscape("paddock")).resize((352, 234))
        im.paste(p, (16, 16))
        words(d, (192, 288), "MARCH", 40, "#8c2a22", SERIF)
        words(d, (192, 322), "Valley Farm Supplies", 20, "#333333", SANS)
        for i in range(7):
            words(d, (48 + i * 48, 356), "SMTWTFS"[i], 20, "#8c2a22")
        for n in range(1, 32):
            i, j = (n + 2) % 7, (n + 2) // 7
            words(d, (48 + i * 48, 390 + j * 36), str(n), 20, "#222222", SANS)
            if n < 18:
                d.line([(36 + i * 48, 380 + j * 36), (60 + i * 48, 402 + j * 36)], fill="#26408c", width=3)
        return im
    return keep("calendar", make)


def clock():
    def make():
        im, d = blank(384, 384, "#e9e2cd")
        for i in range(12):
            a = math.radians(i * 30 - 90)
            words(d, (192 + 145 * math.cos(a), 192 + 145 * math.sin(a)), str(i or 12), 38, "#2c2622", SERIF)
        for a, r, w in ((-62, 88, 11), (38, 132, 7)):
            d.line([(192, 192), (192 + r * math.cos(math.radians(a)), 192 + r * math.sin(math.radians(a)))], fill="#201c1a", width=w)
        d.ellipse([180, 180, 204, 204], fill="#201c1a")
        return im
    return keep("clock", make)


def dartboard():
    nums = [20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5]

    def make():
        im, d = blank(512, 512, "#171615")
        c = 256

        def ring(r, a, b):
            for i in range(20):
                d.pieslice([c - r, c - r, c + r, c + r], i * 18 - 99, i * 18 - 81, fill=(a, b)[i % 2])
        ring(190, "#a3261f", "#2b6a3a"), ring(180, "#1c1b19", "#d8cba4"), ring(120, "#a3261f", "#2b6a3a"), ring(110, "#1c1b19", "#d8cba4")
        for r, q in ((18, "#2b6a3a"), (8, "#a3261f")):
            d.ellipse([c - r, c - r, c + r, c + r], fill=q)
        for i, n in enumerate(nums):
            a = math.radians(i * 18 - 90)
            words(d, (c + 220 * math.cos(a), c + 220 * math.sin(a)), str(n), 32, "#d9d4c4")
        for _ in range(300):
            a, r = random.random() * 6.3, random.gauss(70, 50)
            d.point((c + r * math.cos(a), c + r * math.sin(a)), fill="#6b6250")
        return im
    return keep("dartboard", make)


SPINES = ["Edmonds-style baking", "Deer stalking", "Tramping the Tararuas", "Sheep dogs", "Knots", "The All Blacks story", "Native birds", "Home brewing", "Number 8 wire",
          "Trout flies", "Ferns", "Yates-style garden", "Atlas", "Station life", "Crosswords", "Tractor repair", "Shipwrecks", "Rugby 1987", "Jam and chutney", "Pig hunting"]


def spine(i):
    def make():
        t = SPINES[i % len(SPINES)].replace("Edmonds-style baking", "Sure to rise baking").replace("Yates-style garden", "The Kiwi garden")
        bg = random.choice(["#7b2b24", "#24465a", "#2d5136", "#c7b27a", "#3a3733", "#8d5a2b", "#d9d2bf", "#5d3a5c", "#b56a2a"])
        lum = sum(int(bg[j:j + 2], 16) for j in (1, 3, 5))
        im, d = blank(384, 72, bg)
        fg = "#e8d9a4" if lum < 400 else "#2a2018"
        words(d, (192, 36), t, 34, fg, random.choice([SERIF, BOLD, SANS]), squeeze=320)
        for x in (14, 360):
            d.line([(x, 0), (x, 72)], fill=fg, width=4)
        return im.rotate(90, expand=True)
    return keep(f"spine_{i}", make)


def fridge_door():
    """Magnets, a shopping list and a kid's drawing."""
    def make():
        im = Image.new("RGBA", (512, 768), (0, 0, 0, 0))

        def note(w, h, bg, xy, rot, fn):
            t = Image.new("RGBA", (w, h), bg)
            fn(ImageDraw.Draw(t))
            t = t.rotate(rot, expand=True, resample=Image.BICUBIC)
            im.alpha_composite(t, xy)

        def lst(d):
            for i, s in enumerate(("milk", "bread", "sausages", "toilet paper", "dog food", "BATTERIES")):
                words(d, (14, 24 + i * 27), s, 20, (30, 50, 120, 255), SANS, "lm")

        def kid(d):
            d.rectangle([0, 130, 220, 160], fill=(90, 150, 60, 255))
            d.ellipse([165, 10, 205, 50], fill=(240, 190, 40, 255))
            d.rectangle([30, 80, 100, 132], outline=(170, 50, 40, 255), width=5)
            d.line([(24, 82), (65, 44), (106, 82)], fill=(170, 50, 40, 255), width=6)
            for x in (130, 160):
                d.line([(x, 90), (x, 118)], fill=(40, 40, 40, 255), width=4)
                d.ellipse([x - 9, 72, x + 9, 90], outline=(40, 40, 40, 255), width=4)

        def vet(d):
            words(d, (70, 24), "VET", 26, (170, 30, 30, 255))
            words(d, (70, 52), "Dog, 2 pm Tue", 14, (30, 30, 30, 255), SANS)
        note(160, 190, (240, 236, 220, 255), (40, 70), 4, lst)
        note(220, 160, (246, 244, 238, 255), (236, 190), -6, kid)
        note(140, 72, (250, 240, 200, 255), (300, 60), 3, vet)
        d = ImageDraw.Draw(im)
        for x, y, c in ((118, 84, "#b5322a"), (350, 208, "#2b6a3a"), (372, 76, "#24465a"), (100, 360, "#d09a2a")):
            d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=c)
        return im
    return keep("fridge_door", make)


def label(key, text, bg, fg, w=384, h=256, size=64, sub=""):
    def make():
        im, d = blank(w, h, bg)
        d.rectangle([8, 8, w - 9, h - 9], outline=fg, width=5)
        words(d, (w / 2, h * (.42 if sub else .5)), text, size, fg, SERIF, squeeze=w * .84)
        if sub:
            words(d, (w / 2, h * .72), sub, size // 2, fg, SANS, squeeze=w * .84)
        return im
    return keep("label_" + key, make)
