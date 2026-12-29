"""The small signs above units: bar_signs.py <folder with silhouettes> <picture>
First the three ranks, then the auras. All in one row; the names stand in `BAR_SIGNS` of rust/bridge/src/painter.rs in the same order."""
import sys
import numpy as np
from PIL import Image
from pointers import BAD, FINE, GOLD, PALE, SIDE, SIGNS, lay, mask, silhouette

SMALL = 64
GREEN, BLUE = (150, 214, 96), (120, 176, 232)
AURAS = {
    "attack_bonus": ("crossed-swords", PALE, GOLD), "broken_sword": ("shield-disabled", BAD, (150, 30, 20)), "build_bonus": ("hammer-nails", PALE, GOLD), "buildgather_bonus": ("cog", PALE, GOLD),
    "damage": ("dripping-sword", BAD, (150, 30, 20)), "farm_bonus": ("wheat", PALE, GOLD), "fear": ("skull-crossed-bones", BAD, (150, 30, 20)), "heal": ("healing", PALE, GREEN),
    "health_bonus": ("health-normal", PALE, GREEN), "laurel": ("laurels", PALE, GOLD), "repair": ("flat-hammer", PALE, GOLD), "speed_bonus": ("walking-boot", PALE, BLUE),
    "standground": ("shield", PALE, BLUE), "xp": ("star-medal", PALE, GOLD)}


def chevrons(count):
    def paint(d):
        for i in range(count):
            y = 64 + (i - (count - 1) / 2) * 30
            d.polygon([(x * FINE, v * FINE) for x, v in [(64, y - 22), (108, y + 6), (108, y + 24), (64, y - 4), (20, y + 24), (20, y + 6)]], 255)
    return mask(paint)


def sign(shape, top, bottom):
    picture = np.zeros((SIDE * FINE, SIDE * FINE, 4)); lay(picture, shape, top, bottom, 5.0)
    return Image.fromarray(np.dstack([np.clip(picture[..., :3], 0, 255), picture[..., 3] * 255]).round().astype(np.uint8), "RGBA").resize((SMALL, SMALL), Image.LANCZOS)


def centred(name):
    SIGNS[name] = name; shape = silhouette(name); rows, columns = np.where(shape > 0.02)
    part = Image.fromarray((shape[rows.min():rows.max() + 1, columns.min():columns.max() + 1] * 255).astype(np.uint8)); scale = 108 * FINE / max(part.size)
    part = part.resize([round(v * scale) for v in part.size], Image.LANCZOS); big = Image.new("L", (SIDE * FINE, SIDE * FINE))
    big.paste(part, ((SIDE * FINE - part.size[0]) // 2, (SIDE * FINE - part.size[1]) // 2)); return np.asarray(big, float) / 255


signs = [sign(chevrons(1), (236, 180, 130), (168, 100, 56)), sign(chevrons(2), (245, 245, 250), (160, 166, 178)), sign(chevrons(3), PALE, GOLD)] + [sign(centred(n), a, b) for n, a, b in AURAS.values()]
row = Image.new("RGBA", (SMALL * len(signs), SMALL))
for i, one in enumerate(signs):
    row.paste(one, (i * SMALL, 0))
row.save(sys.argv[2]); print(len(signs), list(AURAS))
