"""Height fields for the frames of the interface, made like the reliefs: frames.py <folder for results> <folder with .png of the silhouettes>
Every frame is drawn four times as large as it is used. Needs numpy, scipy and Pillow."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt as reach, gaussian_filter as blur

import tables

results, shapes = sys.argv[1], sys.argv[2]
os.makedirs(results, exist_ok=True)
SIDE = 512
y, x = np.mgrid[0:SIDE, 0:SIDE].astype(np.float32) + .5
BRONZE, GOLD, IRON = np.array((.62, .33, .13), np.float32), np.array((1., .66, .24), np.float32), np.array((.30, .27, .25), np.float32)
INK = np.array((.0105, .0075, .0055), np.float32)


def noise(scales, seed):
    r = np.random.default_rng(seed)
    total = np.zeros((SIDE, SIDE), np.float32)
    for s, a in scales:
        n = blur(r.standard_normal((SIDE, SIDE)), s, mode="wrap")
        total += a * n / n.std()
    return total


grit = noise([(1.5, .6), (5, .7), (16, 1.)], 11)


def rounded(inset, radius, half=SIDE / 2):
    """Distance to a rounded square, positive inside."""
    qx, qy = np.abs(x - SIDE / 2) - (half - inset - radius), np.abs(y - SIDE / 2) - (half - inset - radius)
    return radius - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)


def bead(d, middle, width):
    """Round moulding along a line at a distance from the edge."""
    t = np.clip(1 - ((d - middle) / (width / 2)) ** 2, 0, 1)
    return np.sqrt(t) * width * .55, np.clip((width / 2 - np.abs(d - middle)) / 1.5 + .5, 0, 1)


class Piece:
    def __init__(self, fill=INK, fill_alpha=.95, area=None):
        self.height = .16 * grit
        self.colour = np.ones((SIDE, SIDE, 3), np.float32) * fill * (1 + .16 * grit)[..., None]
        self.metal = np.zeros((SIDE, SIDE), np.float32)
        self.rough = np.full((SIDE, SIDE), .62, np.float32)
        self.alpha = (np.ones((SIDE, SIDE), np.float32) if area is None else np.clip(area / 1.5 + .5, 0, 1)) * fill_alpha

    def lay(self, up, share, colour, rough=.3, metal=1.0, base=0.0):
        inside = share > .02
        self.height = np.where(inside, base + up + .10 * grit * (up > 1), self.height)
        s = share[..., None]
        self.colour = self.colour * (1 - s) + colour * (1 + .05 * grit)[..., None] * s
        self.metal = self.metal * (1 - share) + metal * share
        self.rough = self.rough * (1 - share) + rough * share
        self.alpha = np.maximum(self.alpha, share)

    def save(self, name, size, box=None):
        cavity = np.clip((blur(self.height, 6) - self.height) / 7, 0, 1)
        np.savez_compressed(os.path.join(results, name + ".npz"), height=blur(self.height, .8).astype(np.float32), colour=np.clip(self.colour * (1 - .7 * cavity)[..., None], 0, 1).astype(np.float32),
                            metal=self.metal.astype(np.float32), rough=self.rough.astype(np.float32), dark=(1 - self.metal).astype(np.float32), alpha=self.alpha.astype(np.float32), size=np.array(size), box=np.array(box or (0, 0, SIDE, SIDE)))


def meander(u, v, unit=5.0):
    """Greek key: distance to its line. u runs along (one repeat = unit), v from 0 below to 4 above."""
    u = np.mod(u, unit)
    best = np.full(np.shape(u), 9.0, np.float32)
    for shift in (-unit, 0, unit):
        points = [(0, 0), (0, 4), (4, 4), (4, 1.25), (2, 1.25), (2, 2.6)]
        lines = list(zip(points[:-1], points[1:])) + [((0, 0), (unit, 0))]
        for (ax, ay), (bx, by) in lines:
            ax, bx = ax + shift, bx + shift
            t = np.clip(((u - ax) * (bx - ax) + (v - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
            best = np.minimum(best, np.maximum(np.abs(u - ax - t * (bx - ax)), np.abs(v - ay - t * (by - ay))))
    return best


def panel(name, metal, alpha, line=True):
    p = Piece(fill_alpha=alpha, area=rounded(6, 26))
    d = rounded(6, 26)
    up, share = bead(d, 11, 18); p.lay(up, share, metal, .30)
    if line:
        up, share = bead(d, 31, 6); p.lay(up * .8, share, metal * .8, .35)
    # A stud with a cut corner in each corner.
    c = np.maximum(np.abs(np.abs(x - SIDE / 2) - (SIDE / 2 - 24)), np.abs(np.abs(y - SIDE / 2) - (SIDE / 2 - 24)))
    share = np.clip((17 - c) / 1.5 + .5, 0, 1)
    p.lay(np.clip(17 - c, 0, 9) * 1.2 + 6, share, metal, .28)
    p.save(name, 128)


def slot(name, metal, width=16, rough=.3):
    d = rounded(4, 20)
    p = Piece(fill_alpha=0)
    up, share = bead(d, width / 2 + 2, width); p.lay(up, share, metal, rough)
    inner = np.clip(1 - (d - width - 2) / 26, 0, 1) * (d > width) * .55        # soft shadow on the picture
    p.colour = np.where((share < .5)[..., None], 0, p.colour)
    p.alpha = np.maximum(share, inner * (d > 0))
    p.save(name, 128)


def button(name, fill, metal, press=1.0):
    half = np.array(fill, np.float32)
    d = rounded(4, 30)
    p = Piece(fill=half, fill_alpha=1.0, area=d)
    p.height += press * 14 * np.sqrt(np.clip(1 - (1 - np.clip((d - 14) / 60, 0, 1)) ** 2, 0, 1))
    p.rough[:] = .5
    up, share = bead(d, 9, 13); p.lay(up, share, metal, .3)
    p.save(name, 96)


panel("panel", BRONZE, .93)
panel("panel_light", BRONZE * .9, .80, False)
slot("slot", BRONZE * .85)
slot("slot_hot", GOLD, 18, .22)
slot("slot_off", IRON, 14, .5)
button("button", (.050, .020, .011), BRONZE)
button("button_hot", (.13, .045, .018), GOLD)
button("button_down", (.030, .012, .008), GOLD, -.7)
button("button_off", (.016, .014, .013), IRON, .5)

# Round frame of the minimap with a running meander.
r = np.hypot(x - 256, y - 256)
turn = np.arctan2(y - 256, x - 256) / (2 * np.pi)
p = Piece(fill_alpha=0)
outside, inside = 252.0, 205.0
body = np.clip(np.minimum(outside - r, r - inside) / 1.5 + .5, 0, 1)
p.lay(np.full_like(r, 2.0), body, np.array((.035, .021, .012), np.float32), .5, .3)
for middle, width in ((246, 11), (210, 10)):
    up, share = bead(r, middle, width); p.lay(up, share, BRONZE, .27)
scale = 5.0
keys = 44
d = meander(turn * keys * 5.0, (r - 217) / scale) * scale
share = np.clip((1.75 - d) / 1.2 + .5, 0, 1) * (r > 213) * (r < 243)
p.lay(np.clip(2.6 - d, 0, 2) * 1.7 + 3, share, GOLD, .28)
p.alpha = np.maximum(body, np.clip(1 - (inside - r) / 22, 0, 1) * (r < inside) * .6)
p.colour = np.where((r < inside)[..., None], 0, p.colour)
p.save("bezel", 512)

# Strip with a meander that repeats seamlessly: 8 keys on 512 points, 64 high.
p = Piece(fill_alpha=0)
v = (y - 224) / 64
d = meander(x / SIDE * 40, 4 - (y - 235) / 10.2) * 10.2
share = np.clip((3.6 - d) / 1.2 + .5, 0, 1) * (y > 224) * (y < 288)
p.lay(np.clip(5 - d, 0, 4) * 1.4 + 2, share, GOLD, .28)
p.alpha = share
p.save("meander", 256, (0, 224, 512, 288))

# Round medallion for the sign of a people, and a small knob.
p = Piece(fill=np.array((.05, .02, .012), np.float32), fill_alpha=1, area=250 - r)
p.height += -10 * np.clip(1 - (r / 215) ** 4, 0, 1)
for middle, width, metal in ((234, 28, BRONZE), (212, 9, GOLD)):
    up, share = bead(r, middle, width); p.lay(up, share, metal, .27)
n = np.abs(np.mod(turn * 60, 1) - .5)
p.save("medallion", 192)
p = Piece(fill=BRONZE, fill_alpha=1, area=250 - r)
p.lay(np.sqrt(np.clip(1 - (r / 250) ** 2, 0, 1)) * 130, np.clip((248 - r) / 1.5, 0, 1), GOLD * .9, .24)
p.save("knob", 32)


def shape_of(text):
    """Mask and material of a layer as in tables.RELIEFS."""
    words = text.split()
    size, dx, dy, turning = (float(w) for w in (words[2:] + [".84", "0", "0", "0"][len(words) - 2:]))
    if words[0].startswith("("):
        picture = Image.new("L", (SIDE, SIDE), 0); pen = ImageDraw.Draw(picture)
        if words[0] == "(lambda)":
            pen.polygon([(60, 470), (215, 40), (297, 40), (452, 470), (352, 470), (256, 175), (160, 470)], fill=255)
        elif words[0] == "(sun)":
            for i in range(16):
                a = i * np.pi / 8; long = 250 if i % 2 == 0 else 205
                pen.polygon([(256 + 95 * np.cos(a - .16), 256 + 95 * np.sin(a - .16)), (256 + long * np.cos(a), 256 + long * np.sin(a)), (256 + 95 * np.cos(a + .16), 256 + 95 * np.sin(a + .16))], fill=255)
            pen.ellipse((180, 180, 332, 332), fill=255)
        elif words[0] == "(tanit)":
            pen.polygon([(256, 215), (430, 500), (82, 500)], fill=255)
            pen.rectangle((60, 190, 452, 226), fill=255); pen.rectangle((60, 130, 96, 226), fill=255); pen.rectangle((416, 130, 452, 226), fill=255)
            pen.ellipse((186, 20, 326, 160), fill=255)
    else:
        picture = Image.open(os.path.join(shapes, words[0] + ".png")).convert("RGBA").split()[3]
    picture = picture.crop(picture.getbbox())
    scale = SIDE * size / max(picture.size)
    picture = picture.resize((max(1, round(picture.size[0] * scale)), max(1, round(picture.size[1] * scale))), Image.LANCZOS)
    whole = Image.new("L", (SIDE, SIDE), 0)
    whole.paste(picture, (round(SIDE / 2 + dx * SIDE - picture.size[0] / 2), round(SIDE / 2 + dy * SIDE - picture.size[1] / 2)))
    return np.asarray(whole, np.float32) / 255, tables.MATERIALS[words[1]]


def emboss(p, layers, dome=26.0, base=0.0):
    for number, text in enumerate(layers):
        share, (tint, metal, rough) = shape_of(text)
        if number:
            gap = reach(share < .5); near = np.clip(1 - (gap - 2) / 9, 0, 1) * (share < .5)
            p.height = p.height * (1 - near) - 3 * near; p.colour *= (1 - .8 * near)[..., None]; p.metal *= 1 - near
        d = reach(share > .5)
        t = np.clip(d / 11, 0, 1)
        up = 12 * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)) + dome * (1 - np.exp(-blur(d, 3) / 38)) + 5 * number
        p.lay(up, share, np.array(tint, np.float32), rough, metal, base)


for name, (size, *layers) in tables.LOOSE.items():
    p = Piece(fill=INK, fill_alpha=0)
    emboss(p, layers)
    rim = np.clip(blur(np.clip(1 - (reach(p.alpha < .5) - 5) / 12, 0, 1), 5), 0, 1) * .8
    p.colour = np.where((p.alpha < .5)[..., None], INK, p.colour)
    p.alpha = np.maximum(p.alpha, rim)
    p.save("res_" + name, size)
for name, layers in tables.EMBLEMS.items():
    p = Piece(fill=np.array((.05, .02, .012), np.float32), fill_alpha=1, area=250 - r)
    p.height += -10 * np.clip(1 - (r / 215) ** 4, 0, 1)
    for middle, width, metal in ((234, 28, BRONZE), (212, 9, GOLD)):
        up, share = bead(r, middle, width); p.lay(up, share, metal, .27)
    emboss(p, layers, 22, -8)
    p.save("emblem_" + name, 192)

# The sign of the program: a golden helmet on a blue shield with a meander around it.
p = Piece(fill=np.array((.018, .13, .62), np.float32), fill_alpha=1, area=253 - r)
p.height += 26 * np.clip(1 - (r / 175) ** 2, 0, 1)
rays = np.clip(np.cos(turn * 2 * np.pi * 24) * 3, -1, 1)
p.colour *= (1 + .22 * rays * np.clip((r - 60) / 60, 0, 1))[..., None]
band = (r > 180) & (r < 232)
p.colour[band] = np.array((.03, .012, .007), np.float32); p.height[band] = -4
for middle, width, metal in ((242, 22, BRONZE), (229, 6, GOLD), (180, 12, GOLD)):
    up, share = bead(r, middle, width); p.lay(up, share, metal, .25)
picture = Image.new("L", (SIDE * 4, SIDE * 4), 0); pen = ImageDraw.Draw(picture)
steps = 20
key = [(0, 0), (0, 4), (3.2, 4), (3.2, 1.5), (1.7, 1.5), (1.7, 2.6), (2.3, 2.6)]
for i in range(steps):
    def at(u, v):
        a, far = (i + u / 4.4) / steps * 2 * np.pi, (190 + v * 7.6) * 4
        return (SIDE * 2 + far * np.cos(a), SIDE * 2 + far * np.sin(a))
    for (u0, v0), (u1, v1) in zip(key, key[1:]):
        points = [at(u0 + (u1 - u0) * t, v0 + (v1 - v0) * t) for t in np.linspace(0, 1, 9)]
        pen.line(points, fill=255, width=18, joint="curve")
        for q in (points[0], points[-1]):
            pen.ellipse((q[0] - 9, q[1] - 9, q[0] + 9, q[1] + 9), fill=255)
    pen.line([at(u, 0) for u in np.linspace(0, 4.4, 12)], fill=255, width=18, joint="curve")
share = np.asarray(picture.resize((SIDE, SIDE), Image.LANCZOS), np.float32) / 255
p.lay(5 * np.sqrt(np.clip(share, 0, 1)), share, GOLD, .25)
emboss(p, ("crested-helmet gold .60 0 .005",), 34, 14)
p.save("program", 512)
print("FRAMES")
