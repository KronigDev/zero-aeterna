"""The mouse pointers: pointers.py <folder with silhouettes> <picture>
An arrow, and beside it a sign for what a click would do. All in one row, the names stand in `NAMES` of game/session/pointer.gd in the same order."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter

SIDE, FINE = 128, 4             # the picture of one pointer, and how much finer it is drawn
GOLD, PALE, DARK, BAD = (232, 178, 76), (255, 240, 205), (30, 19, 10), (214, 58, 40)
SIGNS = {
    "attack": "crossed-swords", "attack_move": "sword-brandish", "capture": "flying-flag", "build": "hammer-nails", "garrison": "entry-door", "occupy": "tower-flag",
    "guard": "shield", "remove_guard": "shield-disabled", "patrol": "boot-prints", "call_to_arms": "ringing-bell", "heal": "healing", "collect": "open-treasure-chest",
    "trade": "two-coins", "target": "archery-target", "unset_rally": "flag-objective", "flare": "flame",
    "tree": "wood-axe", "rock": "war-pick", "ore": "mining", "fruit": "basket", "grain": "wheat", "fish": "double-fish", "meat": "meat", "ruins": "broken-pottery",
    "food": "cornucopia", "wood": "wood-pile", "stone": "stone-pile", "metal": "gold-bar", "no": "cross-mark"}
CROSSED = ["garrison", "occupy", "guard", "heal", "build", "trade", "attack", "capture"]


def mask(paint):
    big = Image.new("L", (SIDE * FINE, SIDE * FINE)); paint(ImageDraw.Draw(big)); return np.asarray(big, float) / 255


def arrow(d):
    d.polygon([(v[0] * FINE, v[1] * FINE) for v in [(8, 6), (8, 68), (23, 54), (34, 79), (46, 74), (35, 49), (55, 48)]], 255)


def silhouette(name):
    shape = Image.open(os.path.join(sys.argv[1], name + ".png")).convert("RGBA").split()[3]
    shape = shape.crop(shape.getbbox()); room = 62 * FINE; scale = room / max(shape.size)
    shape = shape.resize([round(v * scale) for v in shape.size], Image.LANCZOS)
    big = Image.new("L", (SIDE * FINE, SIDE * FINE)); middle = 88 * FINE
    big.paste(shape, (middle - shape.size[0] // 2, middle - shape.size[1] // 2)); return np.asarray(big, float) / 255


def lay(picture, shape, top, bottom, edge=3.4):
    """A shape with light from above, a dark edge and a soft shadow, over what is there already."""
    far = distance_transform_edt(shape < 0.5) / FINE
    shadow = np.clip(gaussian_filter((np.roll(shape, (2 * FINE, 2 * FINE), (0, 1)) > 0.5).astype(float), 3 * FINE) * 0.55, 0, 1)
    rim = np.clip(edge + 0.5 - far, 0, 1)
    rows = np.linspace(0, 1, shape.shape[0])[:, None, None]
    inside = np.array(top) * (1 - rows) + np.array(bottom) * rows
    lit = np.clip(distance_transform_edt(shape > 0.5) / FINE / 2.2, 0, 1)[..., None]
    inside = inside * (0.72 + 0.28 * lit)
    for alpha, colour in ((shadow, np.zeros(3)), (rim, np.array(DARK, float)), (shape, inside)):
        a = alpha[..., None]; before = picture[..., 3:]; after = a + before * (1 - a)
        picture[..., :3] = (colour * a + picture[..., :3] * before * (1 - a)) / np.maximum(after, 1e-6); picture[..., 3:] = after


def cross(d):
    for a, b in (((62, 62), (114, 114)), ((114, 62), (62, 114))):
        d.line([tuple(v * FINE for v in a), tuple(v * FINE for v in b)], 255, 9 * FINE)


def pointer(sign="", crossed=False):
    picture = np.zeros((SIDE * FINE, SIDE * FINE, 4)); base = mask(arrow)
    if sign:
        lay(picture, silhouette(SIGNS[sign]), *((BAD, (150, 30, 20)) if sign == "no" else ((150, 140, 128), (110, 102, 92)) if crossed else (PALE, GOLD)))
        if crossed:
            lay(picture, mask(cross), BAD, (170, 36, 24), 2.6)
    lay(picture, base, PALE, GOLD)
    whole = Image.fromarray(np.dstack([np.clip(picture[..., :3], 0, 255), picture[..., 3] * 255]).round().astype(np.uint8), "RGBA")
    return whole.resize((SIDE, SIDE), Image.LANCZOS)


if __name__ == "__main__":
    names = [("", False)] + [(n, False) for n in SIGNS] + [(n, True) for n in CROSSED]
    row = Image.new("RGBA", (SIDE * len(names), SIDE))
    for i, (name, crossed) in enumerate(names):
        row.paste(pointer(name, crossed), (i * SIDE, 0))
    row.save(sys.argv[2])
    print([n + ("_disabled" if c else "") for n, c in names])
