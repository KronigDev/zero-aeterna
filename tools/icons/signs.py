"""The signs on the minimap: signs.py <folder with silhouettes> <picture>
Five shapes side by side. The value of a pixel is its distance to the edge (0.5), so that the shader can draw them sharply in every size and with an edge around them."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt

LARGE, SMALL, REACH = 512, 64, 9.0      # REACH: distance in pixels of the small picture at which the value ends


def drawn(paint):
    picture = Image.new("L", (LARGE, LARGE)); paint(ImageDraw.Draw(picture)); return np.asarray(picture) > 127


def silhouette(name, turn=0.0):
    shape = Image.open(os.path.join(sys.argv[1], name + ".png")).convert("RGBA").split()[3]
    if turn:
        shape = shape.rotate(turn, Image.BICUBIC)
    shape = shape.crop(shape.getbbox()); side = 400; scale = side / max(shape.size)
    shape = shape.resize([round(v * scale) for v in shape.size], Image.LANCZOS)
    picture = Image.new("L", (LARGE, LARGE)); picture.paste(shape, tuple((LARGE - v) // 2 for v in shape.size)); return np.asarray(picture) > 127


def centre(d):
    """The heart of a town: a ring that stands on its corner, with a dot."""
    d.polygon([(256, 40), (472, 256), (256, 472), (40, 256)], 255)
    d.polygon([(256, 138), (374, 256), (256, 374), (138, 256)], 0)
    d.ellipse((204, 204, 308, 308), fill=255)


def temple(d):
    d.polygon([(256, 48), (470, 170), (470, 206), (42, 206), (42, 170)], 255)
    for x in (84, 224, 364):
        d.rectangle((x, 206, x + 64, 390), fill=255)
    d.rectangle((42, 390, 470, 462), fill=255)


def relic(d):
    """An ankh, thick enough for a few pixels."""
    d.ellipse((150, 34, 362, 270), fill=255); d.ellipse((212, 98, 300, 212), fill=0)
    d.rectangle((222, 250, 290, 478), fill=255); d.rectangle((92, 272, 420, 340), fill=255)


def stone(d):
    """Two hewn blocks with one on top."""
    d.rounded_rectangle((40, 270, 246, 420), 22, fill=255); d.rounded_rectangle((266, 270, 472, 420), 22, fill=255); d.rounded_rectangle((150, 100, 362, 250), 22, fill=255)


def metal(d):
    """An ingot."""
    d.polygon([(150, 130), (362, 130), (478, 392), (34, 392)], 255)


row = []
for shape in (drawn(centre), drawn(temple), drawn(relic), drawn(stone), drawn(metal)):
    distance = (distance_transform_edt(shape) - distance_transform_edt(~shape)) * SMALL / LARGE
    small = np.asarray(Image.fromarray(distance.astype(np.float32), "F").resize((SMALL, SMALL), Image.BOX))
    row.append(np.clip(small / REACH * .5 + .5, 0, 1))
Image.fromarray((np.hstack(row) * 255).round().astype(np.uint8), "L").save(sys.argv[2])
