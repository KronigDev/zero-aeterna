"""Makes height fields and colours for all reliefs, and the flat golden signs: heights.py <folder with .png of the silhouettes> <folder for results>
Needs numpy, scipy and Pillow."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt as reach, gaussian_filter as blur
import tables

SIDE = 512
shapes, results = sys.argv[1], sys.argv[2]
only = sys.argv[3:] 
os.makedirs(results, exist_ok=True)
rng = np.random.default_rng(7)


def noise(scales, seed):
    r = np.random.default_rng(seed)
    total = np.zeros((SIDE, SIDE), np.float32)
    for s, a in scales:
        n = blur(r.standard_normal((SIDE, SIDE)), s, mode="wrap")
        total += a * n / n.std()
    return total


def mask(name, size, dx, dy, turn):
    picture = Image.open(os.path.join(shapes, name + ".png")).convert("RGBA").split()[3]
    box = picture.getbbox()
    picture = picture.crop(box)
    scale = SIDE * size / max(picture.size)
    picture = picture.resize((max(1, round(picture.size[0] * scale)), max(1, round(picture.size[1] * scale))), Image.LANCZOS)
    if turn:
        picture = picture.rotate(turn, Image.BICUBIC, expand=True)
    whole = Image.new("L", (SIDE, SIDE), 0)
    whole.paste(picture, (round(SIDE / 2 + dx * SIDE - picture.size[0] / 2), round(SIDE / 2 + dy * SIDE - picture.size[1] / 2)))
    return np.asarray(whole, np.float32) / 255


y, x = np.mgrid[0:SIDE, 0:SIDE].astype(np.float32) / (SIDE - 1) * 2 - 1
fine = noise([(1.2, .5), (4, .8), (14, 1.0)], 1)
smooth = noise([(9, .5), (26, 1.0)], 5)
grain = blur(np.random.default_rng(2).standard_normal((SIDE, SIDE)), (1.3, 40), mode="wrap"); grain /= grain.std()
veins = np.abs(noise([(22, 1), (8, .4)], 3))


def relief(name, tile, marks, *layers):
    base = np.array(tables.TILES[tile], np.float32) * .42
    colour = np.ones((SIDE, SIDE, 3), np.float32) * base
    colour *= (1.6 - 1.05 * np.clip(np.hypot(x * .95, y * .95), 0, 1.3))[..., None] * (1 + .10 * fine)[..., None]
    metal = np.zeros((SIDE, SIDE), np.float32)
    rough = np.full((SIDE, SIDE), .48, np.float32)
    # A dished tile with a worn surface.
    height = -7 * np.clip(1 - np.maximum(np.abs(x), np.abs(y)) ** 6, 0, 1) + .45 * fine
    ground = height.copy()
    level = np.zeros((SIDE, SIDE), np.float32)
    parts = []
    for text in layers:
        words = text.split()
        size, dx, dy, turn = (float(w) for w in (words[2:] + [".84", "0", "0", "0"][len(words) - 2:]))
        parts.append((mask(words[0], size, dx, dy, turn), words[1]))
    for i in range(marks):
        spot = np.clip((.062 - np.hypot(x - .80, y - (.80 - i * .20))) * SIDE / 2 + .5, 0, 1) * 1.0
        parts.append((spot, "gold"))
    for number, (shape, material) in enumerate(parts):
        tint, m, r = tables.MATERIALS[material]
        inside = shape > .5
        if not inside.any():
            print("EMPTY", name, material); continue
        if number:                                     # a groove keeps layers apart
            gap = reach(~inside)
            near = np.clip(1 - (gap - 2) / 9, 0, 1) * ~inside
            height = height * (1 - near) + (ground - 3) * near
            colour *= (1 - .75 * near)[..., None]
            metal *= 1 - near
        d = reach(inside)
        round_edge = 11.0
        t = np.clip(d / round_edge, 0, 1)
        up = 12 * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)) + 26 * (1 - np.exp(-blur(d, 3) / 38))
        up += 4 * number
        if material in ("wood", "oak", "wicker"):
            up += .8 * grain * t
            shade = 1 + .22 * grain
        elif material == "marble":
            up += .5 * fine * t
            shade = 1.05 - .16 * np.exp(-(veins / .10) ** 2)
        elif m:
            up += .55 * smooth * t
            shade = 1 + .06 * fine
        else:
            up += .7 * fine * t
            shade = 1 + .10 * fine
        soft = shape[..., None]
        paint = np.array(tint, np.float32) * np.clip(shade, .3, 1.7)[..., None]
        height = np.where(inside, ground.mean() + up, height)
        colour = colour * (1 - soft) + paint * soft
        metal = metal * (1 - shape) + m * shape
        rough = rough * (1 - shape) + np.clip(r + .03 * fine, .12, .9) * shape
    # Contact shadow around the relief and dirt in the grooves.
    cavity = np.clip((blur(height, 7) - height) / 9, 0, 1)
    colour *= (1 - .62 * cavity)[..., None]
    np.savez_compressed(os.path.join(results, name + ".npz"), height=blur(height, .8).astype(np.float32), colour=np.clip(colour, 0, 1).astype(np.float32), metal=metal.astype(np.float32), rough=rough.astype(np.float32))


def troop(name):
    """How a formation looks from above; the enemy is at the top."""
    whole = Image.new("L", (SIDE, SIDE), 0)
    pen = ImageDraw.Draw(whole)
    def men(places, size=22):
        for px, py in places:
            pen.rounded_rectangle((px - size, py - size, px + size, py + size), size * .45, fill=255)
    def block(columns, rows, gap, cx=256, cy=256, shift=0.0):
        return [(cx + (c - (columns - 1) / 2) * gap + (shift * gap if r % 2 else 0), cy + (r - (rows - 1) / 2) * gap) for r in range(rows) for c in range(columns)]
    def spears(places, dx=0, dy=-1, length=70):
        for px, py in places:
            pen.line((px + dx * 26, py + dy * 26, px + dx * (26 + length), py + dy * (26 + length)), fill=255, width=13)
    if name == "null": men([(256, 256)], 40)
    elif name == "scatter": men([(110, 150), (270, 90), (410, 170), (190, 270), (350, 300), (90, 400), (250, 420), (420, 420)])
    elif name == "box": men([p for p in block(6, 6, 66) if max(abs(p[0] - 256), abs(p[1] - 256)) > 120])
    elif name == "column_closed": men(block(3, 7, 58))
    elif name == "column_open": men(block(2, 5, 92))
    elif name == "line_closed": men(block(7, 3, 60))
    elif name == "line_open": men(block(5, 2, 94))
    elif name == "flank": men(block(3, 5, 58, 120) + block(3, 5, 58, 392))
    elif name == "skirmish": men(block(4, 3, 104, 230, shift=.5))
    elif name == "wedge": men([(256 + (c - r / 2) * 66, 100 + r * 66) for r in range(6) for c in range(r + 1)])
    elif name == "battle_line": men(block(7, 2, 62, cy=190) + block(3, 2, 62, 120, 370) + block(3, 2, 62, 392, 370), 21)
    elif name == "phalanx": men(block(7, 3, 60, cy=330)); spears(block(7, 1, 60, cy=270), length=130)
    elif name == "syntagma": men(block(6, 4, 62, cy=350)); spears(block(6, 1, 62, cy=257), length=190)
    elif name == "shield_wall": men(block(7, 2, 60, cy=330)); pen.rounded_rectangle((44, 200, 468, 240), 20, fill=255)
    elif name == "testudo": men(block(5, 5, 60)); pen.rounded_rectangle((62, 62, 450, 450), 60, outline=255, width=26)
    elif name == "anti_cavalry":
        men(block(4, 4, 62)); men([])
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            spears([(256 + (dy and (i - 1.5) * 62) + dx * 93, 256 + (dx and (i - 1.5) * 62) + dy * 93) for i in range(4)], dx, dy, 90)
    return np.asarray(whole, np.float32) / 255


def glyph(name, silhouette, side=96):
    """Golden sign with a dark rim, on nothing."""
    shape = mask(silhouette, .88, 0, 0, 0) if silhouette else troop(name.removeprefix("formation_"))
    d = reach(shape > .5)
    light = np.clip(1 - (y + 1) / 2, 0, 1)
    slope = blur(np.minimum(d, 16), 3)
    gy, gx = np.gradient(slope)
    edge = np.clip(-(gx + gy) * .55, -1, 1)
    top, low = np.array([255, 238, 196], np.float32), np.array([205, 150, 78], np.float32)
    colour = top * light[..., None] + low * (1 - light)[..., None]
    colour = np.clip(colour * (1 - .28 * edge)[..., None], 0, 255)
    rim = np.clip(blur(np.clip(1 - (reach(shape < .5) - 3) / 10, 0, 1), 4), 0, 1) * .85
    alpha = np.maximum(shape, rim)
    colour = colour * shape[..., None] + np.array([16, 10, 6], np.float32) * (1 - shape)[..., None]
    out = np.dstack([colour, alpha * 255]).astype(np.uint8)
    Image.fromarray(out, "RGBA").resize((side, side), Image.LANCZOS).save(os.path.join(results, "glyph", name + ".png"))


os.makedirs(os.path.join(results, "glyph"), exist_ok=True)
for name, entry in tables.RELIEFS.items():
    if not only or name in only:
        relief(name, *entry)
if not only or "glyphs" in only:
    for name, silhouette in tables.GLYPHS.items():
        glyph(name, silhouette)
    for name in "null scatter box column_closed column_open line_closed line_open flank skirmish wedge battle_line phalanx syntagma shield_wall testudo anti_cavalry".split():
        glyph("formation_" + name, "")
print("HEIGHTS", len(tables.RELIEFS), "GLYPHS", len(tables.GLYPHS))
