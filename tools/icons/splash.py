"""The picture that is seen while the game starts: splash.py <picture from the game> <sign of the program> <game folder>
Writes art/ui/splash.png with the sign and the name, and art/ui/splash_back.webp without them for the menu. Needs numpy, scipy and Pillow."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import distance_transform_edt as reach, gaussian_filter as blur, label

WIDE, HIGH = 2560, 1600
game = sys.argv[3]


def golden(text, size, gap):
    """Raised letters of gold: a height field out of the distance to the edge, lit like polished metal."""
    font = ImageFont.truetype(os.path.join(game, "art/ui/fonts/Cinzel.ttf"), size * 2)
    font.set_variation_by_axes([720])
    widths = [font.getlength(c) for c in text]
    room = size
    mask = Image.new("L", (round(sum(widths) + gap * 2 * (len(text) - 1)) + room, size * 3), 0)
    pen, x = ImageDraw.Draw(mask), room / 2
    for c, w in zip(text, widths):
        pen.text((x, size * 2.35), c, font=font, fill=255, anchor="ls")
        x += w + gap * 2
    a = np.asarray(mask, np.float32) / 255
    d = reach(a > .5)
    edge = size * .085
    up = np.sqrt(np.clip(1 - (1 - np.clip(d / edge, 0, 1)) ** 2, 0, 1)) * edge * .9
    up = blur(up, 1.6)
    dz, dx = np.gradient(up)
    n = 1 / np.sqrt(1 + dx ** 2 + dz ** 2)
    nx, ny = -dx * n, -dz * n
    high = np.linspace(0, 1, a.shape[0])[:, None]
    # The sky above is bright, the horizon dark, the ground glows warm.
    look = np.clip(.50 - ny * .62 - nx * .22, 0, 1) + .16 * np.sin(high * 9 + nx * 3)
    shine = np.clip((-ny * .75 - nx * .45 + n * .5 - .78) * 5, 0, 1) ** 2
    stops, tones = [0, .25, .5, .75, 1.05], np.array([(58, 24, 6), (142, 78, 22), (214, 146, 56), (250, 206, 118), (255, 244, 208)], np.float32)
    colour = np.stack([np.interp(look, stops, tones[:, i]) for i in range(3)], -1) + shine[..., None] * 90
    out = np.dstack([np.clip(colour, 0, 255), a * 255]).astype(np.uint8)
    return Image.fromarray(out, "RGBA").resize((mask.width // 2, mask.height // 2), Image.LANCZOS)


def glow(whole, thing, at, width, strength, colour=(0, 0, 0)):
    """Shadow or light behind something."""
    veil = Image.new("L", whole.size, 0)
    veil.paste(thing.split()[3], at)
    veil = np.asarray(veil.filter(ImageFilter.GaussianBlur(width)), np.float32) / 255 * strength
    base = np.asarray(whole, np.float32)
    return Image.fromarray(np.clip(base * (1 - np.clip(veil, 0, 1)[..., None]) + np.array(colour, np.float32) * np.clip(veil, 0, 1)[..., None], 0, 255).astype(np.uint8))


art = Image.open(sys.argv[1]).convert("RGB")


def noise(shape, seed):
    """Clouds: several layers of soft noise, stretched along the horizon."""
    r = np.random.default_rng(seed); total = np.zeros(shape, np.float32)
    for wide, strength in ((120, 1), (52, .55), (22, .3), (9, .14), (4, .07)):
        n = blur(r.standard_normal(shape), (wide * .32, wide * 1.7)); total += strength * n / n.std()
    return total / total.std()


def with_sky(art):
    """Where the game shows nothing behind the world, an evening sky."""
    a = np.asarray(art, np.float32) / 255
    empty, count = label(a.max(-1) < .045)
    sizes = np.bincount(empty.ravel()); top = set(np.unique(empty[:3])) - {0}
    holes = np.isin(empty, [i for i in range(1, count + 1) if i in top or sizes[i] > 4000])
    holes[int(a.shape[0] * .72):] = False
    share = np.clip(blur(holes.astype(np.float32), 1.1) * 1.35 - .1, 0, 1)[..., None]
    h, w = holes.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    floor = np.where(holes.any(0), h - 1 - holes[::-1].argmax(0), 0).max()
    up = np.clip(1 - y / floor, 0, 1)
    stops = [0, .10, .28, .55, 1]
    tones = np.array([(1.0, .70, .36), (.98, .52, .27), (.66, .33, .31), (.27, .21, .33), (.07, .08, .17)], np.float32)
    sky = np.stack([np.interp(up, stops, tones[:, i]) for i in range(3)], -1)
    sun = np.exp(-(((x / w - .72) / .20) ** 2 + ((up - .06) / .22) ** 2))
    sky += sun[..., None] * np.array((.55, .34, .12), np.float32)
    n = noise((h, w), 21)
    cloud = np.clip(n * .55 - .05, 0, 1)
    lit = np.clip((n - np.roll(n, -7, 0)) * 2.2 + .35, 0, 1)                         # the sun shines on them from below
    tone = np.array((.30, .17, .20), np.float32) * (1 - lit[..., None]) + np.array((1.0, .56, .30), np.float32) * lit[..., None]
    tone *= (1.05 - .62 * up)[..., None]
    sky = sky * (1 - .72 * cloud[..., None]) + tone * .72 * cloud[..., None]
    a = a * (1 - share) + np.clip(sky, 0, 1) * share
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


# Less meadow and more sky than the camera of the game has.
moved = round(art.height * .29)
higher = Image.new("RGB", art.size)
higher.paste(art, (0, moved))
art = with_sky(higher)
scale = max(WIDE / art.width, HIGH / art.height)
art = art.resize((round(art.width * scale), round(art.height * scale)), Image.LANCZOS)
left, top = (art.width - WIDE) // 2, (art.height - HIGH) // 2
art = art.crop((left, top, left + WIDE, top + HIGH))
a = np.asarray(art, np.float32) / 255
y, x = np.mgrid[0:HIGH, 0:WIDE].astype(np.float32)
far = np.hypot((x / WIDE - .5) * 1.25, (y / HIGH - .5) * 1.15)
grey = (a * (.3, .59, .11)).sum(-1, keepdims=True)
a = grey + (a - grey) * .86                                                         # calmer colours, warm light, dark edges
a = a ** 1.02 * np.array((1.16, 1.0, .84), np.float32)
a *= np.clip(1.08 - far ** 2 * 1.15, .12, 1)[..., None]
back = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
os.makedirs(os.path.join(game, "art/ui"), exist_ok=True)
back.resize((1920, 1200), Image.LANCZOS).save(os.path.join(game, "art/ui/splash_back.webp"), quality=90, method=6)

# A dark veil in the middle carries the sign and the name.
middle = np.exp(-(((x / WIDE - .5) / .40) ** 2 + ((y / HIGH - .30) / .26) ** 2))
a *= (1 - .38 * middle)[..., None]
whole = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
sign = Image.open(sys.argv[2]).convert("RGBA").resize((430, 430), Image.LANCZOS)
name = golden("ZERO AETERNA", 190, 14)
at = ((WIDE - 430) // 2, 96)
whole = glow(whole, sign, (at[0], at[1] + 16), 34, .9)
whole = glow(whole, sign, at, 90, .28, (255, 170, 70))
whole.paste(sign, at, sign)
at = ((WIDE - name.width) // 2, 452)
whole = glow(whole, name, (at[0] + 4, at[1] + 9), 7, 1.0)
whole = glow(whole, name, at, 40, .75)
whole.paste(name, at, name)
band = Image.open(os.path.join(game, "art/ui/frames/meander.png")).convert("RGBA")
band = band.resize((band.width * 5 // 6, band.height * 5 // 6), Image.LANCZOS)
line = Image.new("RGBA", (band.width * 6, band.height), (0, 0, 0, 0))
for i in range(6):
    line.paste(band, (i * band.width, 0))
fade = np.asarray(line).copy()
fade[..., 3] = (fade[..., 3] * np.clip(np.minimum(np.arange(line.width), np.arange(line.width)[::-1]) / (line.width * .3), 0, 1)).astype(np.uint8)
line = Image.fromarray(fade, "RGBA")
at = ((WIDE - line.width) // 2, 742)
whole = glow(whole, line, (at[0], at[1] + 4), 6, .9)
whole.paste(line, at, line)
whole.save(os.path.join(game, "art/ui/splash.png"), optimize=True)
