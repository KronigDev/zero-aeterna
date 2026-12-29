"""Equipment: helmets, shields, weapons, tools and loads. Weapons lie along the z axis of the bone that holds them."""
import math

import numpy as np

from body import B, EMBLEM, HEAD_AT, HEAD_SIZE, MALE, REST, ball, facing, head_point, limb_matrix, ring_at, scalp, shell, smooth
from mesh import Part
from rig import frame, place, turn, unit, vec

UP = vec(0, 0, 1)
RIGHT, LEFT = REST["weapon_r"], REST["weapon_l"]


def at(matrix, *p):
    return (matrix @ np.array((*p, 1.0)))[:3]


def bent(matrix, points):
    return [at(matrix, *p) for p in points]


# Helmets and hats ------------------------------------------------------------------------------------------------------


def dome(s, line, out=0.075, strip="bronze", slot="metal", peak=0.0, tuft=None, rim=0.0, rim_out=0.02, edge=0.30):
    """Metal on the head above `line(a)`, with an optional brim."""
    lift = (lambda a, h: peak * max(0.0, (h - 0.55) / 0.45) ** 1.6) if peak else None
    both = (lambda a, h: (lift(a, h) if lift else 0.0) + (tuft(a, h) if tuft else 0.0)) if (lift or tuft) else None
    s.use(slot, bone=B["head"])
    around, up = s.segments(32, 16, 9), s.segments(10, 5, 3)
    rows, uvs = [], []
    for i in range(up + 1):
        t = i / up
        row, uv = [], []
        for j in range(around + 1):
            a = math.pi / 2 + 2 * math.pi * j / around
            low = line(a)
            h = low + (0.9995 - low) * (1 - (1 - t) ** 1.3)
            row.append(head_point(a, h, out=out + (both(a, h) if both else 0.0) - 0.03 * bumps(a, h)))
            uv.append(s.strip(strip, 1.4 * j / around, 1 - t))
        rows.append(row)
        uvs.append(uv)
    s.rows(rows, uvs)
    if s.detail == 0:
        # Thickness, seen from below.
        s.use(slot, (0.45, 0.42, 0.40))
        inner = [[head_point(math.pi / 2 + 2 * math.pi * j / around, line(math.pi / 2 + 2 * math.pi * j / around), out=o) for j in range(around + 1)] for o in (out, 0.012)]
        s.rows(inner, [[s.strip(strip, 1.4 * j / around, v) for j in range(around + 1)] for v in (0.9, 1.0)], flip=True)
        s.use(slot)
    if rim:
        rows = []
        for o, d in ((out, 0.0), (out + rim, -0.055), (out + rim, -0.075), (out - 0.005, -0.03)):
            rows.append([head_point(a, line(a), out=o) + vec(0, 0, d * (rim / 0.12)) for a in [math.pi / 2 + 2 * math.pi * j / around for j in range(around + 1)]])
        s.rows(rows, [[s.strip(strip, 1.4 * j / around, v) for j in range(around + 1)] for v in (.6, .3, .32, .6)], flip=True)


def bumps(a, h):
    """Helmets ignore the ears and the nose of the head below."""
    d = lambda da, dh, wa, wh: math.exp(-(((a + math.pi / 2 + da + math.pi) % (2 * math.pi) - math.pi) / wa) ** 2 - ((h - dh) / wh) ** 2)
    return d(math.pi / 2 + 0.05, -0.04, 0.13, 0.17) + d(-math.pi / 2 - 0.05, -0.04, 0.13, 0.17) + 1.7 * d(0, -0.16, 0.15, 0.17)


def level(front, side, back):
    return lambda a: front + (side - front) * smooth(0.6, 1.35, facing(a)) + (back - side) * smooth(1.7, 2.5, facing(a))


def cheeks(s, strip="bronze", slot="metal", length=0.62, wide=0.50, forward=0.55, out=0.055):
    """Plates over the cheeks."""
    s.use(slot, bone=B["head"])
    n, k = s.segments(5, 3, 2), s.segments(5, 3, 2)
    for x in (-1, 1):
        rows = []
        for i in range(k + 1):
            t = i / k
            h = 0.02 - length * t
            middle = math.pi / 2 - 0.10 - forward * t
            half = wide * (1 - 0.55 * t ** 1.5) * 0.5 * (1 - 0.12 * math.sin(math.pi * t * 2))
            rows.append([head_point(-math.pi / 2 + x * (middle + half * u), h, out=out - 0.02 * bumps(-math.pi / 2 + x * (middle + half * u), h)) for u in np.linspace(-1, 1, n + 1)])
        uv = [[s.strip(strip, 0.3 * j / n, i / k) for j in range(n + 1)] for i in range(k + 1)]
        s.rows(rows, uv, flip=x > 0)
        if s.detail == 0:
            s.rows([[p - unit(p - HEAD_AT) * 0.018 for p in row] for row in rows], uv, flip=x < 0)


def crest(s, height=0.20, start=-0.35, end=2.75, base=0.05, wide=0.045, slot="player", across=False, stand=0.0, strip="hair", out=0.075):
    """Horse hair along the top of the helmet, or across it."""
    n = s.segments(18, 9, 5)
    outer, inner = [], []
    for i in range(n + 1):
        t = i / n
        g = start + (end - start) * t
        way = vec(math.sin(g), 0, math.cos(g)) if across else vec(0, -math.cos(g + math.pi / 2) * -1 * -1, math.sin(g + math.pi / 2)) if False else (vec(math.sin(g - (start + end) / 2), 0, math.cos(g - (start + end) / 2)) if across else vec(0, math.sin(g), math.cos(g)))
        r = 1 / math.sqrt((way[0] / HEAD_SIZE[0]) ** 2 + (way[1] / HEAD_SIZE[1]) ** 2 + (way[2] / HEAD_SIZE[2]) ** 2)
        foot = HEAD_AT + way * (r + out + stand)
        size = height * (0.45 + 0.55 * math.sin(math.pi * min(0.12 + t * 0.95, 1.0)) ** 0.7)
        ragged = 0.014 * math.sin(i * 2.9) if s.detail == 0 else 0
        inner.append((foot, way))
        outer.append(foot + way * (size + ragged) + vec(0, 0.06 * t, 0) * (0 if across else 1))
    side = vec(0, 1, 0) if across else vec(1, 0, 0)
    s.use(slot, bone=B["head"])
    rows = [[f + side * wide for f, _ in inner], [f + side * wide * 1.5 + (o - f) * 0.55 for (f, _), o in zip(inner, outer)], outer, [f - side * wide * 1.5 + (o - f) * 0.55 for (f, _), o in zip(inner, outer)], [f - side * wide for f, _ in inner]]
    s.rows(rows, [[s.strip(strip, 1.1 * j / n, v) for j in range(n + 1)] for v in (0.0, 0.5, 1.0, 0.5, 0.0)], flip=across)
    for end_ in (0, -1):
        s.cap([r[end_] for r in rows], strip, [[(B["head"], 1)]] * 5, (end_ == -1) == across)
    if s.detail < 2:
        s.use("metal", bone=B["head"])
        s.sweep([f + w * 0.0 for f, w in inner], 0.026, "bronze", s.segments(6, 4), up=side, flat=1.0)
        if stand:
            for f, w in (inner[n // 4], inner[n // 2], inner[3 * n // 4]):
                s.rod(f - w * stand, f, 0.014, strip="bronze", segments=5)


def plume(s, foot, way, length=0.42, r=0.05, slot="player", strip="feather", droop=0.25):
    """A single feather or tuft."""
    n = s.segments(8, 5, 3)
    path = [foot + way * length * t + vec(0, droop * t * t * length, -droop * t ** 3 * length) for t in np.linspace(0, 1, n)]
    s.use(slot, bone=B["head"])
    s.sweep(path, [r * (0.35 + 0.65 * math.sin(math.pi * (0.12 + 0.80 * t))) for t in np.linspace(0, 1, n)], strip, s.segments(6, 4, 3), up=vec(1, 0, 0), flat=0.45)


def horns(s, slot="fixed"):
    for x in (-1, 1):
        s.use(slot, (0.85, 0.78, 0.62), bone=B["head"])
        foot = head_point(-math.pi / 2 + x * 1.45, 0.45, out=0.06)
        s.sweep([foot, foot + vec(x * .10, -.02, .06), foot + vec(x * .16, -.03, .18), foot + vec(x * .15, -.04, .32)], [.042, .038, .026, .006], "wood", s.segments(7, 5, 3))


def helmet(detail, kind, crested=0):
    """All helmets. `crested`: 0 plain, 1 with a crest, 2 with a high crest or plumes for leaders."""
    s = Part(detail)
    top = HEAD_AT + vec(0, 0, HEAD_SIZE[2] + 0.075)
    if kind == "pilos":
        dome(s, level(0.32, 0.20, 0.10), 0.062, peak=0.13, rim=0.022)
    elif kind == "corinthian":
        dome(s, level(0.20, 0.02, -0.55), 0.080, rim=0.012)
        cheeks(s, length=0.98, wide=1.05, forward=0.62, out=0.082)
        # Nose guard.
        s.use("metal", bone=B["head"])
        s.sweep([head_point(-math.pi / 2, h, out=o) for h, o in ((.30, .085), (.08, .095), (-.14, .085), (-.24, .070))], [.030, .026, .032, .018], "bronze", s.segments(6, 4, 3), flat=0.5, up=vec(0, 1, 0))
    elif kind in ("attic", "chalcidian"):
        dome(s, level(0.34, 0.06, -0.50), 0.072, rim=0.012)
        cheeks(s, length=0.70 if kind == "attic" else 0.85, wide=0.62, forward=0.48)
        if detail == 0:
            band_of_metal(s, 0.40, 0.030)
        if kind == "chalcidian":
            s.use("metal", bone=B["head"])
            s.sweep([head_point(-math.pi / 2, h, out=.080) for h in (.36, .18, .04)], [.024, .020, .010], "bronze", s.segments(6, 4, 3), flat=.5, up=vec(0, 1, 0))
    elif kind == "thracian":
        dome(s, level(0.30, 0.08, -0.45), 0.075, peak=0.10, tuft=lambda a, h: 0.10 * max(0, -math.sin(a)) * max(0, (h - 0.7) / 0.3), rim=0.030)
        cheeks(s, length=0.95, wide=0.72, forward=0.55)
    elif kind == "phrygian":
        dome(s, level(0.32, 0.08, -0.45), 0.075, peak=0.14, rim=0.018)
        s.use("metal", bone=B["head"])
        s.sweep([top + vec(0, .03, 0), top + vec(0, -.02, .10), top + vec(0, -.12, .13), top + vec(0, -.19, .07)], [.12, .085, .060, .030], "bronze", s.segments(9, 6, 4), up=vec(1, 0, 0))
        cheeks(s, length=0.80, wide=0.60)
    elif kind == "boeotian":
        dome(s, lambda a: 0.26 - 0.10 * smooth(1.2, 2.6, facing(a)) + 0.03 * math.cos(4 * a), 0.070, rim=0.135)
    elif kind in ("montefortino", "coolus"):
        dome(s, level(0.30, 0.14, 0.02), 0.068, peak=0.045 if kind == "montefortino" else 0.015, rim=0.020)
        neck_guard(s, 0.10 if kind == "montefortino" else 0.16)
        cheeks(s, length=0.72, wide=0.56)
        ball(s.use("metal"), top + vec(0, 0.01, 0.035 if kind == "montefortino" else 0.02), vec(.030, .030, .036), "bronze")
    elif kind == "imperial":
        dome(s, level(0.32, 0.10, -0.30), 0.072, strip="iron", rim=0.018)
        neck_guard(s, 0.18, "iron", -0.32)
        cheeks(s, "iron", length=0.86, wide=0.70)
        band_of_metal(s, 0.36, 0.028)
    elif kind in ("celtic", "agris"):
        dome(s, level(0.28, 0.10, -0.05), 0.070, strip="iron" if kind == "celtic" else "bronze", peak=0.07)
        neck_guard(s, 0.10, "iron" if kind == "celtic" else "bronze")
        cheeks(s, "bronze", length=0.70, wide=0.66)
        band_of_metal(s, 0.30, 0.040)
        ball(s.use("metal"), top + vec(0, 0.01, 0.055), vec(.032, .032, .042), "bronze")
    elif kind == "horned":
        dome(s, level(0.28, 0.12, -0.05), 0.070, peak=0.05)
        band_of_metal(s, 0.30, 0.045)
        horns(s)
    elif kind == "conical":         # Assyrian and Persian
        dome(s, level(0.34, 0.12, -0.10), 0.066, peak=0.24)
        if detail < 2:
            curtain(s, "scales", 0.40)
    elif kind == "segments":        # pieces of iron held by bands
        dome(s, level(0.32, 0.14, 0.0), 0.070, strip="iron", peak=0.11)
        for g in (0.0, math.pi / 2):
            s.use("metal", bone=B["head"])
            path = [head_point(g if t <= .5 else g + math.pi, 0.30 + 0.6995 * math.sin(math.pi * t), out=0.076 + 0.11 * max(0, (0.30 + 0.6995 * math.sin(math.pi * t) - .55) / .45) ** 1.6) for t in np.linspace(0, 1, s.segments(15, 9, 5))]
            s.sweep(path, .024, "bronze", 4, flat=.5)
        band_of_metal(s, 0.34, 0.040)
    elif kind == "han":             # small plates sewn together, with a high collar
        dome(s, level(0.34, 0.05, -0.05), 0.075, strip="lamellar", slot="metal", peak=0.05)
        curtain(s, "lamellar", 0.52, slot="metal", front=1.05)
        ball(s.use("player"), top + vec(0, 0.0, 0.05), vec(.045, .045, .055), "wool")
    elif kind == "han_iron":
        dome(s, level(0.30, 0.10, -0.15), 0.072, strip="iron", peak=0.10, rim=0.022)
        curtain(s, "lamellar", 0.45, slot="metal", front=1.15)
    elif kind == "sinew":           # leather cap of the Iberians
        dome(s, level(0.34, 0.12, -0.30), 0.052, strip="leather", slot="third", peak=0.03)
        band_of_metal(s, 0.38, 0.028)
    elif kind == "fur":
        dome(s, level(0.30, 0.02, -0.45), 0.085, strip="fur", slot="third", tuft=lambda a, h: 0.018 * math.sin(a * 13 + h * 17))
    elif kind == "wolf":            # skin of a wolf with its head on top
        dome(s, level(0.34, -0.05, -0.75), 0.075, strip="fur", slot="third", tuft=lambda a, h: 0.016 * math.sin(a * 13 + h * 17))
        s.use("third", bone=B["head"])
        s.sweep([top + vec(0, .06, -.02), top + vec(0, -.12, .035), top + vec(0, -.26, -.02), top + vec(0, -.37, -.065)], [.13, .135, .082, .05], "fur", s.segments(9, 6, 4), up=vec(1, 0, 0))
        for x in (-1, 1):
            s.sweep([top + vec(x * .09, -.02, .07), top + vec(x * .11, 0, .15), top + vec(x * .115, .01, .20)], [.045, .032, .006], "fur", s.segments(5, 4, 3))
        curtain(s, "fur", 0.40, slot="third")
    if crested == 1:
        crest(s, 0.17, out=0.075 + (0.05 if kind in ("thracian", "phrygian", "peak") else 0.0))
        tail(s)
    elif crested == 2:
        crest(s, 0.22, stand=0.07)
        tail(s)
    elif crested == 3:
        crest(s, 0.20, -1.25, 1.25, across=True)
    elif crested == 4:              # three feathers
        for x in (-1, 0, 1):
            plume(s, top + vec(x * .05, .02, -.02), unit(vec(x * .30, .05, 1)), 0.42, 0.045)
    elif crested == 5:              # one hanging tuft
        plume(s, top + vec(0, .02, .02), unit(vec(0, .4, 1)), 0.40, 0.055, strip="hair", droop=0.9)
    elif crested == 6:              # a feather at each side
        for x in (-1, 1):
            plume(s, HEAD_AT + vec(x * (HEAD_SIZE[0] + .06), .02, .10), unit(vec(x * .18, .05, 1)), 0.44, 0.040)
    return s


def tail(s):
    s.use("player", bone=[(B["head"], .8), (B["chest"], .2)])
    foot = HEAD_AT + vec(0, HEAD_SIZE[1] + .10, .02)
    s.sweep([foot + vec(0, .0, .06), foot + vec(0, .06, -.10), foot + vec(0, .05, -.30), foot + vec(0, .02, -.46)], [.060, .058, .045, .012], "hair", s.segments(6, 4, 3), up=vec(1, 0, 0), flat=.8)


def band_of_metal(s, height, wide, slot="metal", strip="bronze", out=0.080):
    s.use(slot, bone=B["head"])
    n = s.segments(28, 14, 8)
    angles = [math.pi / 2 + 2 * math.pi * j / n for j in range(n + 1)]
    rows = [[head_point(a, height - 0.16 * smooth(1.0, 2.6, facing(a)) + d, out=out + o - 0.03 * bumps(a, height)) for a in angles] for d, o in ((-wide * 1.6, 0.0), (-wide, .012), (wide, .012), (wide * 1.6, 0.0))]
    s.rows(rows, [[s.strip(strip, 1.4 * j / n, v) for j in range(n + 1)] for v in (.5, .4, .2, .1)])


def neck_guard(s, reach, strip="bronze", height=0.02):
    s.use("metal", bone=B["head"])
    n = s.segments(12, 7, 4)
    angles = np.linspace(-1.35, 1.35, n + 1)
    rows = []
    for o, d in ((0.06, 0.0), (0.06 + reach, -0.10), (0.06 + reach, -0.12), (0.05, -0.03)):
        rows.append([head_point(math.pi / 2 - a, height, out=0.065 + (o - 0.06) * math.cos(a * 1.05)) + vec(0, 0, d) for a in angles])
    s.rows(rows, [[s.strip(strip, .6 * j / n, v) for j in range(n + 1)] for v in (.6, .3, .32, .6)])


def curtain(s, strip, length, slot="metal", front=0.85, out=0.075):
    """Mail, plates or fur that covers neck and ears; open in front."""
    s.use(slot)
    n, k = s.segments(20, 11, 6), s.segments(4, 3, 2)
    rows, binds = [], []
    for i in range(k + 1):
        t = i / k
        row, bind = [], []
        for j in range(n + 1):
            a = -math.pi / 2 + front + (2 * math.pi - 2 * front) * j / n
            p = head_point(a, 0.02 - 0.25 * t, out=out + 0.02 * t)
            row.append(p + vec(0, 0.03 * t, -length * t * 0.75))
            bind.append([(B["head"], 1 - 0.6 * t), (B["chest"], 0.6 * t)])
        rows.append(row)
        binds.append(bind)
    s.sheet(rows, strip, binds, thickness=-0.02)


def hat(detail, kind):
    """Caps, turbans, scarves and crowns."""
    s = Part(detail)
    top = HEAD_AT + vec(0, 0, HEAD_SIZE[2])
    if kind == "petasos":           # felt hat of travellers
        dome(s, level(0.40, 0.34, 0.28), 0.055, strip="wool", slot="third", rim=0.26)
    elif kind == "straw":
        dome(s, level(0.42, 0.36, 0.30), 0.050, strip="wicker", slot="second", rim=0.24, peak=0.04)
    elif kind == "cone_straw":
        s.use("second", bone=B["head"])
        m = place(np.eye(3), HEAD_AT + vec(0, 0, 0.10))
        s.tube(m, [(0, .50, .50), (.02, .49, .49), (.16, .27, .27), (.32, .02, .02)], "wicker", s.segments(20, 12, 7), cap=(True, True))
    elif kind == "tiara":           # soft Persian cap that covers chin and neck
        dome(s, level(0.34, -0.10, -0.60), 0.058, strip="wool", slot="second", peak=0.05, tuft=lambda a, h: 0.012 * math.sin(a * 5 + h * 9))
        curtain(s, "wool", 0.36, slot="second", front=0.72, out=0.055)
        s.use("second", bone=B["head"])
        s.sweep([top + vec(0, .02, .03), top + vec(0, -.06, .13), top + vec(0, -.16, .12), top + vec(0, -.20, .05)], [.13, .10, .07, .03], "wool", s.segments(8, 6, 4), up=vec(1, 0, 0))
        band_of_metal(s, 0.36, 0.034, "third", "leather", 0.062)
    elif kind == "fluted":          # tall crown of the Immortals
        s.use("second", bone=B["head"])
        n = s.segments(28, 14, 8)
        m = place(turn(x=8), HEAD_AT + vec(0, .015, .09))
        s.tube(m, [(0, .275, .315), (.12, .275, .315), (.34, .300, .330), (.36, .285, .315)], "wool", n, cap=(False, True), shape=(lambda k, a: 1 + 0.018 * math.cos(14 * a)) if detail == 0 else None)
        band_of_metal(s, 0.34, 0.034)
    elif kind == "turban":
        s.use("main", bone=B["head"])
        scalp(s, level(0.36, 0.16, -0.10), 0.055, strip="linen", slot="main")
        for i, (h, r) in enumerate(((0.36, .062), (0.55, .058), (0.74, .050))):
            n = s.segments(20, 11, 7)
            path = [head_point(a, h - 0.20 * math.sin(a) * (1 if i % 2 else 0.4) * -1, out=0.055 + .012 * i) for a in np.linspace(0, 2 * math.pi, n)]
            s.sweep(path, r, "linen", s.segments(7, 5, 3), up=UP, caps=False)
        ball(s, HEAD_AT + vec(-.05, -.18, .36), vec(.085, .085, .075), "linen")
    elif kind == "headcloth":       # striped cloth of the Nile
        scalp(s, level(0.44, 0.05, -0.40), 0.050, strip="stripe", slot="main")
        curtain(s, "stripe", 0.55, slot="main", front=1.12, out=0.055)
        band_of_metal(s, 0.44, 0.026, out=0.056)
    elif kind == "scarf":
        scalp(s, level(0.46, -0.05, -0.70), 0.052, strip="linen", slot="second")
        curtain(s, "linen", 0.42, slot="second", front=0.95, out=0.052)
    elif kind == "hood":
        scalp(s, level(0.52, 0.10, -0.60), 0.075, strip="wool", slot="second", tuft=lambda a, h: 0.03 * max(0, math.sin(a)) * max(0, h))
        curtain(s, "wool", 0.50, slot="second", front=0.70, out=0.085)
    elif kind == "band":
        band_of_metal(s, 0.36, 0.030, "third", "leather", 0.046)
    elif kind == "diadem":
        band_of_metal(s, 0.36, 0.034, "metal", "bronze", 0.048)
        if detail == 0:
            for a in np.linspace(-1.0, 1.0, 7):
                ball(s.use("metal"), head_point(-math.pi / 2 + a, 0.42 + 0.06 * math.cos(a * 1.4), out=0.060), vec(.026, .02, .034), "bronze", rings=4)
    elif kind == "laurel":
        s.use("fixed", (0.55, 0.72, 0.30), bone=B["head"])
        count = s.segments(22, 12, 6)
        for i in range(count):
            a = 0.35 + (2 * math.pi - 0.7) * i / (count - 1) - math.pi / 2
            foot = head_point(a, 0.34 - 0.10 * smooth(1.0, 2.6, facing(a)), out=0.045)
            side = unit(np.cross(UP, foot - HEAD_AT)) * (1 if a < math.pi / 2 else -1)
            outward = unit(vec(*(foot - HEAD_AT)[:2], 0))
            way = unit(-side + UP * (0.55 if i % 2 else -0.15) + outward * 0.35)
            s.sweep([foot, foot + way * .06, foot + way * .12], [.010, .026, .003], "leather", 4, flat=.35, up=outward)
    elif kind == "crown_egypt":     # double crown for the Ptolemies
        s.use("fixed", (0.80, 0.16, 0.12), bone=B["head"])
        m = place(turn(x=6), HEAD_AT + vec(0, .02, .08))
        n = s.segments(22, 12, 7)
        s.tube(m, [(0, .285, .32), (.20, .30, .335), (.24, .29, .325)], "leather", n, cap=(False, True))
        s.box(m @ place(turn(x=-8), vec(0, .27, .16)), (.16, .05, .46), "leather", bevel=.012, taper=.8)
        s.use("fixed", (1.0, 0.98, 0.92))
        s.tube(m, [(.20, .24, .26), (.36, .20, .21), (.55, .11, .11), (.66, .085, .085), (.72, .10, .10), (.77, .05, .05)], "linen", n, cap=(False, True))
        band_of_metal(s, 0.36, 0.028, out=0.060)
    elif kind == "crown_kush":      # skullcap with cobras
        dome(s, level(0.40, 0.10, -0.35), 0.048, strip="leather", slot="third")
        band_of_metal(s, 0.40, 0.045, out=0.052)
        for x in (-.035, .035):
            s.use("metal", bone=B["head"])
            foot = head_point(-math.pi / 2 + x * 3, .44, out=.06)
            s.sweep([foot, foot + vec(0, -.05, .06), foot + vec(0, -.03, .12), foot + vec(0, -.07, .15)], [.020, .030, .022, .010], "bronze", s.segments(6, 4, 3))
    elif kind == "han_cap":         # stiff black cap of officials
        s.use("fixed", (0.14, 0.13, 0.14), bone=B["head"])
        m = place(turn(x=6), HEAD_AT + vec(0, .03, .12))
        s.tube(m, [(0, .27, .30), (.10, .26, .29), (.16, .25, .28)], "leather", s.segments(20, 12, 7), cap=(False, True), power=2.6)
        s.box(m @ place(turn(x=12), vec(0, .05, .14)), (.24, .22, .17), "leather", bevel=.02, taper=.9)
    elif kind == "han_scarf":
        scalp(s, level(0.36, 0.14, -0.35), 0.046, strip="linen", slot="player")
        ball(s.use("player"), HEAD_AT + vec(0, .08, .37), vec(.095, .095, .10), "linen")
    elif kind == "feathers":        # band with upright feathers
        band_of_metal(s, 0.40, 0.034, "third", "leather", 0.050)
        for i in range(s.segments(7, 5, 3)):
            a = math.pi / 2 + (i - s.segments(7, 5, 3) // 2) * 0.32
            foot = head_point(a, 0.30, out=0.05)
            plume(s, foot, unit(vec(*(foot - HEAD_AT)[:2] * 0.6, 0.55)), 0.34, 0.040, "fixed" if i % 2 else "player", droop=0.2)
    return s


# Shields ---------------------------------------------------------------------------------------------------------------


def shield(detail, kind="round", radius=None):
    """The front looks towards -y of the shield bone; its picture is chosen by the recipe."""
    s = Part(detail).use("main", bone=B["shield"])       # the slot "main" is only the front
    m = REST["shield"]
    circle = lambda r: (lambda a: (r * math.cos(a), r * math.sin(a)))
    oval = lambda w, h, p=2.0: (lambda a: tuple(v * (abs(math.cos(a)) ** p + abs(math.sin(a)) ** p) ** (-1 / p) for v in (w * math.cos(a), h * math.sin(a))))
    if kind == "aspis":
        r = radius or 0.86
        s.disc(m, circle(r), EMBLEM, lambda t: 0.20 * (1 - t ** 2.6) - (0.03 if t > 0.98 else 0), rim=0.030)
    elif kind == "round":
        r = radius or 0.70
        s.disc(m, circle(r), EMBLEM, lambda t: 0.10 * (1 - t * t), rim=0.022)
        boss(s, m, 0.12, 0.10)
    elif kind == "small":           # caetra
        r = radius or 0.48
        s.disc(m, circle(r), EMBLEM, lambda t: 0.07 * (1 - t * t), rim=0.020, back_strip="leather")
        boss(s, m, 0.10, 0.08)
    elif kind == "pelta":           # crescent of the peltasts
        def moon(a):
            r = 0.66 * (1 - 0.42 * math.exp(-((a - math.pi / 2) / 0.42) ** 2))
            return (r * math.cos(a) * 1.05, r * math.sin(a))
        s.disc(m, moon, EMBLEM, lambda t: 0.09 * (1 - t * t), rim=0.018, back_strip="wicker", rim_strip="leather", rim_slot="third")
    elif kind in ("oval", "scutum_oval"):
        w, h = (0.62, 1.05) if kind == "oval" else (0.66, 1.18)
        s.disc(m, oval(w, h), EMBLEM, lambda t: 0.14 * (1 - t * t), rim=0.022)
        spine(s, m, h * 0.80, 0.14)
    elif kind == "long":            # long Celtic shield with straight ends
        s.disc(m, oval(0.56, 1.20, 5.0), EMBLEM, lambda t: 0.10 * (1 - t * t), rim=0.020)
        spine(s, m, 0.95, 0.10)
    elif kind == "hexagon":
        def six(a):
            c, d = math.cos(a), math.sin(a)
            k = 1 / max(abs(c), abs(d) * 0.98 + abs(c) * 0.42)
            return (0.56 * c * k, 1.02 * d * k)
        s.disc(m, six, EMBLEM, lambda t: 0.08 * (1 - t * t), rim=0.020)
        boss(s, m, 0.13, 0.12, 1.4)
    elif kind == "scutum":
        curved(s, m, 0.70, 1.12, 0.24, 0.022)
        boss(s, m, 0.15, 0.12, y=-0.24)
    elif kind == "spara":           # wicker and leather, as high as a man
        curved(s, m, 0.66, 1.20, 0.05, 0.016, back="wicker")
    elif kind == "han":
        curved(s, m, 0.52, 0.98, 0.06, 0.020, waist=0.14)
        ridge(s, m, 0.90)
    elif kind == "hide":            # Kushite, leather with a wooden bar
        s.disc(m, oval(0.60, 0.98, 2.6), EMBLEM, lambda t: 0.10 * (1 - t * t) - 0.02 * t, rim=0.018, back_strip="hide", rim_strip="leather", rim_slot="third")
        s.use("fixed", (0.6, 0.45, 0.3))
        s.rod(at(m, 0, 0.05, -1.10), at(m, 0, 0.05, 1.10), 0.022, segments=s.segments(6, 4, 3))
    elif kind == "maurya":          # tall and narrow, round at the top
        def tall(a):
            c, d = math.cos(a), math.sin(a)
            p = 2.0 if d > 0 else 5.0
            k = (abs(c) ** p + abs(d) ** p) ** (-1 / p)
            return (0.50 * c * k, 1.18 * d * k)
        s.disc(m, tall, EMBLEM, lambda t: 0.09 * (1 - t * t), rim=0.018, back_strip="hide", rim_strip="leather", rim_slot="third")
    elif kind == "violin":          # Dipylon-like Persian with cut sides
        def cut(a):
            r = 1 - 0.36 * math.exp(-(math.sin(a) / 0.24) ** 2)
            return (0.66 * math.cos(a) * r, 0.98 * math.sin(a))
        s.disc(m, cut, EMBLEM, lambda t: 0.12 * (1 - t * t), rim=0.020)
        boss(s, m, 0.11, 0.10)
    return s


def boss(s, m, r, height, stretch=1.0, y=None):
    if s.detail == 2:
        return
    s.use("metal")
    base = m @ place(turn(x=90) @ np.diag((1, stretch, 1)), vec(0, (y if y is not None else -0.075), 0))
    s.tube(base, [(-.02, r * 1.45, r * 1.45), (0.012, r * 1.42, r * 1.42), (0.018, r, r), (height * .7, r * .72, r * .72), (height, .006, .006)], "bronze", s.segments(14, 8))


def spine(s, m, half, deep):
    """Wooden rib with a metal plate in the middle, typical of the Celtic oval shields."""
    if s.detail == 2:
        return
    s.use("fixed", (0.62, 0.48, 0.32))
    n = s.segments(12, 7)
    path = [at(m, 0, -deep * (1 - (z / half) ** 2 * 0.75) - 0.02, z) for z in np.linspace(-half, half, n)]
    radii = [0.018 + 0.052 * math.exp(-(z / 0.22) ** 2) for z in np.linspace(-half, half, n)]
    s.sweep(path, radii, "wood", s.segments(8, 5), up=m[:3, 0])
    s.use("metal")
    s.box(m @ place(turn(x=90), vec(0, -deep - 0.015, 0)), (.36, .17, .05), "bronze", bevel=.02)


def ridge(s, m, half):
    if s.detail < 2:
        s.use("third")
        s.sweep([at(m, 0, -0.085, z) for z in (-half, 0, half)], [.014, .028, .014], "wood", 5, up=m[:3, 0])


def curved(s, m, w, h, deep, rim, back="wood", waist=0.0):
    """Rectangular shield, bent around the body."""
    n, k = s.segments(12, 7, 4), s.segments(8, 4, 2)
    def point(u, v, side=0.0):
        half = w * (1 - waist * math.cos(v * math.pi) ** 2 * (1 if waist else 0) * (1 - abs(v)) )
        return at(m, half * u, -deep * (1 - u * u) + side - 0.02, h * v)
    rows = [[point(j / n * 2 - 1, i / k * 2 - 1) for j in range(n + 1)] for i in range(k + 1)]
    pic = [[(0.5 + 0.48 * (j / n * 2 - 1) * w / h, 0.5 - 0.48 * (i / k * 2 - 1)) for j in range(n + 1)] for i in range(k + 1)]
    s.rows(rows, pic, cell=EMBLEM)
    s.use("fixed", (0.75, 0.68, 0.55))
    s.rows([[point(j / n * 2 - 1, i / k * 2 - 1, 0.035) for j in range(n + 1)] for i in range(k + 1)], [[s.strip(back, 2 * w * j / n, i / k) for j in range(n + 1)] for i in range(k + 1)], flip=True)
    s.use("metal")
    edge = [point(j / n * 2 - 1, -1, .017) for j in range(n)] + [point(1, i / k * 2 - 1, .017) for i in range(k)] + [point(1 - j / n * 2, 1, .017) for j in range(n)] + [point(-1, 1 - i / k * 2, .017) for i in range(k + 1)]
    s.sweep(edge, rim, "bronze", s.segments(5, 4, 3), up=m[:3, 1], caps=False)


# Weapons ---------------------------------------------------------------------------------------------------------------


def blade(s, m, path, widths, thick=0.014, strip="iron", slot="metal", tint=(0.92, 0.95, 1.0)):
    """A flat blade with a ridge: points (y, z) in the plane of the weapon, widths across."""
    s.use("fixed", tint)
    widths = [w * 1.28 for w in widths]
    left, right, front, back = [], [], [], []
    for i, ((y, z), w) in enumerate(zip(path, widths)):
        a, b = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        d = unit(vec(0, b[0] - a[0], b[1] - a[1]))
        side = vec(0, d[2], -d[1])
        c = vec(0, y, z)
        left.append(at(m, *(c - side * w)))
        right.append(at(m, *(c + side * w)))
        front.append(at(m, *(c + vec(thick, 0, 0))))
        back.append(at(m, *(c - vec(thick, 0, 0))))
    n = len(path)
    for x, y, flip in ((left, front, True), (front, right, True), (right, back, True), (back, left, True)):
        s.rows([x, y], [[s.strip(strip, 1.4 * j / n, v) for j in range(n)] for v in (0.1, 0.8)], flip=not flip)


def hilt(s, m, guard=0.09, grip=0.20, pommel=0.034, wood=(0.45, 0.30, 0.18)):
    s.use("fixed", wood)
    s.rod(at(m, 0, 0, -grip / 2), at(m, 0, 0, grip / 2), .024, .022, "leather", s.segments(7, 5, 3))
    s.use("metal")
    s.box(m @ place(np.eye(3), vec(0, 0, grip / 2 - .01)), (.035, guard * 2, .030), "bronze", bevel=.008)
    if pommel:
        ball(s, at(m, 0, 0, -grip / 2 - .02), vec(pommel, pommel, pommel), "bronze", [(s.bind[0][0], 1)], 5)


def weapon(detail, kind, hand="r"):
    s = Part(detail)
    m = RIGHT if hand == "r" else LEFT
    s.use("fixed", bone=B["weapon_" + hand])
    brown, dark, pale = (0.62, 0.44, 0.27), (0.38, 0.26, 0.17), (0.80, 0.66, 0.45)
    # A little stronger than in reality, so that they can be made out from far above.
    pole = lambda low, high, r=0.026, tint=brown: (s.use("fixed", tint), s.rod(at(m, 0, 0, low), at(m, 0, 0, high), r * 1.3, r * 1.1, "wood", s.segments(7, 5, 3)))
    def tip(z, length, w, strip="iron", tint=(0.92, 0.95, 1.0)):
        s.use("fixed", tint)
        if detail < 2:
            s.rod(at(m, 0, 0, z - .10), at(m, 0, 0, z + .04), .034, .022, strip, s.segments(7, 5))
        blade(s, m, [(0, z), (0, z + length * .30), (0, z + length * .65), (0, z + length)], [.012, w, w * .7, .001], .016, strip, tint=tint)
    def butt(z):
        s.use("metal")
        s.rod(at(m, 0, 0, z), at(m, 0, 0, z - .18), .030, .004, "bronze", s.segments(6, 4, 3))
    if kind == "spear":
        pole(-1.55, 2.35)
        tip(2.35, .42, .062)
        butt(-1.55)
    elif kind == "short_spear":
        pole(-1.0, 1.75)
        tip(1.75, .38, .058)
    elif kind == "lance":           # for riders
        pole(-1.5, 2.9, .028)
        tip(2.9, .44, .056)
        butt(-1.5)
    elif kind == "sarissa":
        pole(-1.7, 6.2, .032)
        tip(6.2, .46, .060)
        butt(-1.7)
        s.use("metal")
        s.rod(at(m, 0, 0, 2.1), at(m, 0, 0, 2.38), .042, None, "bronze", s.segments(7, 5, 3))
    elif kind == "leaf_spear":      # broad blade of Celts and Kushites
        pole(-1.45, 2.05)
        blade(s, m, [(0, 2.0), (0, 2.18), (0, 2.42), (0, 2.75)], [.015, .115, .080, .001], .018)
        butt(-1.45)
    elif kind == "javelin":
        pole(-.85, 1.10, .018, pale)
        tip(1.10, .26, .036)
    elif kind == "javelins":        # spare ones in the other hand
        for x, y in ((-.035, 0), (.035, .02), (0, -.04)):
            s.use("fixed", pale)
            q = m @ place(turn(x=y * 40, y=x * 60), vec(x, y, 0))
            s.rod(at(q, 0, 0, -1.45), at(q, 0, 0, .30), .015, .013, "wood", s.segments(5, 4, 3))
            s.use("fixed", (0.92, 0.95, 1.0))
            s.rod(at(q, 0, 0, .30), at(q, 0, 0, .54), .028, .002, "iron", 4)
    elif kind == "pilum":
        pole(-.95, .55, .026)
        s.use("fixed", dark)
        s.box(m @ place(np.eye(3), vec(0, 0, .52)), (.075, .075, .15), "wood", bevel=.012, taper=.75)
        s.use("fixed", (0.86, 0.9, 0.96))
        s.rod(at(m, 0, 0, .66), at(m, 0, 0, 1.42), .013, .010, "iron", s.segments(6, 4, 3))
        blade(s, m, [(0, 1.40), (0, 1.46), (0, 1.62)], [.01, .036, .001], .018)
    elif kind == "xiphos":
        hilt(s, m)
        blade(s, m, [(0, .09), (0, .30), (0, .62), (0, .86), (0, 1.0)], [.050, .044, .066, .044, .001])
    elif kind == "gladius":
        hilt(s, m, .075, .20, .045, pale)
        blade(s, m, [(0, .09), (0, .50), (0, .80), (0, .98)], [.056, .052, .054, .001])
    elif kind in ("kopis", "falcata"):
        hilt(s, m, .06, .20, .03)
        blade(s, m, [(0, .08), (.03, .35), (-.01, .68), (-.07, .92), (-.05, 1.02)], [.050, .046, .080, .060, .001])
    elif kind == "longsword":
        hilt(s, m, .075, .22, .038)
        blade(s, m, [(0, .10), (0, .60), (0, 1.12), (0, 1.30)], [.052, .050, .046, .001])
    elif kind == "akinakes":
        hilt(s, m, .07, .19, .036)
        blade(s, m, [(0, .08), (0, .40), (0, .72)], [.046, .040, .001])
    elif kind == "dagger":
        hilt(s, m, .05, .17, .028)
        blade(s, m, [(0, .07), (0, .28), (0, .50)], [.036, .030, .001])
    elif kind == "jian":
        hilt(s, m, .055, .24, .034, dark)
        blade(s, m, [(0, .11), (0, .70), (0, 1.16), (0, 1.30)], [.040, .036, .032, .001])
    elif kind == "dao":
        hilt(s, m, .045, .26, 0, dark)
        s.use("metal")
        s.sweep([at(m, .0, .055 * math.cos(a), -.19 + .055 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 11)], .012, "bronze", 4, up=m[:3, 0], caps=False)
        blade(s, m, [(0, .11), (.005, .60), (.02, 1.02), (.045, 1.20)], [.040, .042, .042, .001])
    elif kind == "khopesh":
        hilt(s, m, .04, .22, .03)
        blade(s, m, [(0, .10), (0, .34), (-.10, .52), (-.14, .72), (-.04, .92), (.03, .96)], [.030, .032, .055, .062, .040, .001], strip="bronze", tint=(1.0, .82, .5))
    elif kind == "two_handed":      # rhomphaia
        s.use("fixed", dark)
        s.rod(at(m, 0, 0, -.55), at(m, 0, 0, .45), .028, None, "leather", s.segments(7, 5, 3))
        blade(s, m, [(0, .42), (0, .90), (-.03, 1.35), (-.12, 1.75)], [.050, .052, .050, .001])
    elif kind in ("axe", "battle_axe"):
        big = kind == "battle_axe"
        pole(-.45, .80, .026)
        s.use("fixed", (0.9, 0.93, 0.98))
        plate(s, m, [(.05, .60), (-.03, .60), (-.24 - .06 * big, .50 - .06 * big), (-.27 - .08 * big, .66), (-.23 - .06 * big, .83 + .06 * big), (-.03, .74), (.05, .74)], .022)
    elif kind == "sagaris":         # Scythian and Persian pick axe
        pole(-.40, .85, .024)
        s.use("fixed", (0.9, 0.93, 0.98))
        s.sweep(bent(m, [(0, .16, .84), (0, 0, .80), (0, -.18, .76), (0, -.30, .68)]), [.012, .034, .026, .004], "iron", s.segments(6, 4, 3), up=m[:3, 0])
    elif kind == "ge":              # Chinese dagger axe
        pole(-1.35, 1.95, .026)
        s.use("fixed", (0.9, 0.93, 0.98))
        plate(s, m, [(.10, 1.72), (-.02, 1.70), (-.42, 1.66), (-.05, 1.80), (-.02, 1.95), (.10, 1.80)], .014)
        tip(1.95, .34, .045)
    elif kind == "club":
        s.use("fixed", brown)
        s.sweep(bent(m, [(0, 0, -.18), (0, 0, .15), (0, .01, .50), (0, 0, .82)]), [.026, .030, .055, .065], "wood", s.segments(8, 6, 4), up=m[:3, 0])
        if detail == 0:
            for i in range(8):
                a = i * 2.4
                q = at(m, .055 * math.cos(a), .055 * math.sin(a), .48 + .035 * i)
                s.use("fixed", (.7, .72, .76))
                s.rod(q, q + (m[:3, 0] * math.cos(a) + m[:3, 1] * math.sin(a)) * .05, .014, .002, "iron", 4)
    elif kind == "mace":
        s.use("fixed", dark)
        s.rod(at(m, 0, 0, -.22), at(m, 0, 0, .66), .022, None, "wood", s.segments(6, 4, 3))
        ball(s.use("metal"), at(m, 0, 0, .74), vec(.085, .085, .095), "bronze", [(B["weapon_" + hand], 1)])
    elif kind == "staff":
        pole(-1.75, 1.45, .026)
        ball(s.use("metal"), at(m, 0, 0, 1.50), vec(.055, .055, .065), "bronze", [(B["weapon_" + hand], 1)])
    elif kind == "staff_snake":
        pole(-1.75, 1.45, .028)
        s.use("fixed", (0.36, 0.44, 0.20))
        s.sweep([at(m, .050 * math.cos(t * 17), .050 * math.sin(t * 17), -.2 + 1.45 * t) for t in np.linspace(0, 1, s.segments(44, 22, 8))], .020, "scales", s.segments(5, 4, 3), up=m[:3, 2])
    elif kind == "crozier":         # bent staff of druids and priests
        pole(-1.75, 1.30, .028)
        s.use("fixed", brown)
        s.sweep(bent(m, [(0, 0, 1.28), (0, -.02, 1.45), (0, -.12, 1.58), (0, -.24, 1.52), (0, -.24, 1.38), (0, -.15, 1.36)]), [.027, .026, .025, .024, .022, .016], "wood", s.segments(6, 4, 3), up=m[:3, 0])
    elif kind == "trident":
        pole(-1.55, 1.75, .026)
        s.use("fixed", (0.9, 0.93, 0.98))
        for y in (-.13, 0, .13):
            s.sweep(bent(m, [(0, 0, 1.72), (0, y, 1.86), (0, y, 2.10), (0, y, 2.22)]), [.018, .018, .016, .002], "iron", 5, up=m[:3, 0])
    elif kind == "fly_whisk":
        s.use("metal")
        s.rod(at(m, 0, 0, -.15), at(m, 0, 0, .25), .022, None, "bronze", s.segments(6, 4, 3))
        s.use("fixed", (.95, .93, .88))
        s.sweep(bent(m, [(0, 0, .24), (0, -.10, .42), (0, -.24, .40), (0, -.32, .24)]), [.030, .075, .060, .012], "hair", s.segments(7, 5, 3), up=m[:3, 0])
    elif kind == "goad":            # hook with which elephants are led
        pole(-.22, 1.05, .020, brown)
        s.use("metal")
        s.sweep(bent(m, [(0, 0, 1.03), (0, -.02, 1.16), (0, -.10, 1.20), (0, -.16, 1.10), (0, -.13, 1.02)]), [.024, .024, .020, .015, .002], "bronze", s.segments(6, 4, 3), up=m[:3, 0])
        tip(1.05, .26, .022)
    elif kind == "whip":
        pole(-.18, .95, .014, brown)
        s.use("fixed", dark)
        s.sweep(bent(m, [(0, 0, .94), (0, -.10, 1.25), (0, -.45, 1.30), (0, -.80, .95), (0, -.90, .60)]), [.010, .009, .008, .006, .002], "leather", 4, up=m[:3, 0])
    elif kind == "oar":
        pole(-1.2, 2.3, .028, pale)
        s.use("fixed", pale)
        blade(s, m, [(0, 2.2), (0, 2.45), (0, 3.0), (0, 3.15)], [.03, .11, .12, .08], .03, strip="wood", tint=pale)
    elif kind == "rod":             # for fishing
        pole(-.35, 2.6, .014, pale)
        s.use("fixed", (.9, .88, .8))
        s.sweep(bent(m, [(0, 0, 2.58), (0, -.35, 1.5), (0, -.55, .2), (0, -.60, -1.2)]), .004, "linen", 3, up=m[:3, 0])
    elif kind == "mallet":
        pole(-.30, .52, .022, brown)
        s.use("fixed", pale)
        s.rod(at(m, 0, -.18, .56), at(m, 0, .18, .56), .085, None, "wood", s.segments(9, 6, 4))
    elif kind == "scroll":
        s.use("fixed", (.93, .86, .68))
        s.rod(at(m, 0, 0, -.22), at(m, 0, 0, .22), .045, None, "linen", s.segments(8, 6, 4))
    return s


def plate(s, m, outline, thick):
    """A flat shape in the plane y-z of a weapon."""
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1])) < 0:
        outline = outline[::-1]
    front = [at(m, thick, y, z) for y, z in outline]
    back = [at(m, -thick, y, z) for y, z in outline]
    bind = [s.bind] * len(outline)
    s.cap(front, "iron", bind, True)
    s.cap(back, "iron", bind, False)
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        ids = [s.corner(p, s.strip("iron", .1 * i, v)) for p, v in ((front[i], .2), (front[j], .2), (back[j], .6), (back[i], .6))]
        s.face(*ids[::-1])
        s.group += 1


# Bows and slings -------------------------------------------------------------------------------------------------------


def bow(detail, kind="composite"):
    """Held in the left hand; the middle of the string follows the bone for it."""
    s = Part(detail).use("fixed", (0.55, 0.36, 0.20), B["weapon_l"])
    m = LEFT
    half, depth, curl = {"composite": (.92, .34, .16), "long": (1.45, .30, .0), "angular": (1.05, .42, .02), "han": (1.05, .36, .10)}[kind]
    n = s.segments(15, 9, 5)
    points, radii = [], []
    for t in np.linspace(-1, 1, n):
        a = abs(t)
        y = depth * a ** 1.6 if kind != "angular" else depth * a
        if curl:
            y += .06 * math.sin(math.pi * a) * -1 - curl * max(0, a - .78) / .22
        points.append(at(m, 0, y, half * t))
        radii.append(.030 * (1 - .55 * a))
    s.sweep(points, radii, "wood", s.segments(7, 5, 3), up=m[:3, 0], flat=1.25)
    s.use("third")
    s.rod(at(m, 0, 0.0, -.10), at(m, 0, 0.0, .10), .036, None, "leather", s.segments(7, 5, 3))
    # The string: both ends belong to the bow, the middle to the hand that pulls.
    rest = REST["string"][:3, 3]
    s.use("fixed", (.93, .9, .82))
    for end in (points[0], points[-1]):
        path = [end, (end + rest) / 2, rest]
        s.sweep(path, .008, "linen", 3, bind=lambda t: [(B["weapon_l"], 1 - t), (B["string"], t)], up=m[:3, 0], caps=False)
    return s


def arrow(detail, on_string=True):
    """An arrow in the hand that draws the string; it lies along the axis of that hand until it flies."""
    s = Part(detail).use("fixed", (.82, .68, .46), B["weapon_r"])
    m = RIGHT
    s.rod(at(m, 0, 0, 0), at(m, 0, 0, 1.12), .015, None, "wood", 4)
    s.use("fixed", (.9, .93, .98))
    s.rod(at(m, 0, 0, 1.12), at(m, 0, 0, 1.25), .030, .002, "iron", 4)
    fletching(s, [at(m, 0, 0, z) for z in (.02, .22)], m[:3, 0], m[:3, 1])
    return s


def fletching(s, ends, a, b, size=.055):
    s.use("fixed", (.95, .93, .9))
    for side in (a, b, -a, -b):
        p = [ends[0], ends[0] + side * size, ends[1] + side * size * .4, ends[1]]
        for flip in (False, True):
            ids = [s.corner(q, s.strip("feather", .1 * i, v)) for i, (q, v) in enumerate(zip(p, (.8, .2, .3, .8)))]
            s.face(*(ids[::-1] if flip else ids))
            s.group += 1


def quiver(detail, place_="back", slot="third"):
    s = Part(detail)
    if place_ == "back":
        m = place(turn(x=8, y=28), vec(-.12, .34, 2.42))
        bone = B["chest"]
    else:
        m = place(turn(x=-28, y=6), vec(.42, .14, 1.62))
        bone = B["pelvis"]
    s.use(slot, bone=bone)
    n = s.segments(10, 7, 4)
    s.tube(m, [(0, .075, .06), (.03, .095, .075), (.70, .115, .09), (.74, .125, .10)], "leather", n, cap=(True, False))
    s.use("metal")
    if detail == 0:
        for z in (.10, .60):
            s.tube(m, [(z, .110, .086), (z + .05, .114, .090)], "bronze", n)
    s.use("fixed", (.80, .66, .45))
    for i in range(s.segments(7, 5, 3)):
        a = i * 2.4
        x, y = .060 * math.cos(a) * (i % 3) / 2, .045 * math.sin(a) * (i % 3) / 2
        top = .92 + .03 * math.sin(i * 5)
        s.use("fixed", (.80, .66, .45))
        s.rod(at(m, x, y, .5), at(m, x * 1.3, y * 1.3, top), .010, None, "wood", 3, caps=False)
        fletching(s, [at(m, x * 1.3, y * 1.3, top), at(m, x * 1.2, y * 1.2, top - .14)], m[:3, 0], m[:3, 1], .040)
    if place_ == "back":
        s.use(slot)
        strap(s)
    return s


def strap(s, wide=.030):
    path = []
    for a in np.linspace(0, 2 * math.pi, s.segments(20, 12, 7)):
        c, d = math.cos(a), math.sin(a)
        z = 2.68 - 0.46 * c
        r = ring_at(MALE, min(max(z, 2.2), 3.1))
        path.append(vec((r[1] + .072) * c, r[4] + (r[2] + .072) * d, z + (0.03 if c < -.85 else 0)))
    s.sweep(path, .013, "leather", 4, flat=wide / .013, up=UP, bind=[(B["chest"], .7), (B["spine"], .3)], caps=False) if False else None
    n = len(path)
    rows = [[p + vec(0, 0, d) for p in path] for d in (-wide, wide)]
    s.rows(rows, [[s.strip("leather", 2.2 * j / n, v) for j in range(n)] for v in (.3, .6)], [[[(B["chest"], smooth(2.35, 2.7, p[2])), (B["spine"], 1 - smooth(2.35, 2.7, p[2]))] for p in row] for row in rows])


def sling(detail):
    """Leather straps with a stone in the pouch; hangs from the right hand."""
    s = Part(detail).use("third", bone=B["weapon_r"])
    m = RIGHT
    for x in (-.02, .02):
        s.sweep(bent(m, [(x, 0, 0), (x * 2, .0, .35), (x * 2.5, 0, .72)]), .010, "leather", 4, up=m[:3, 0])
    s.sweep(bent(m, [(-.055, 0, .70), (0, 0, .78), (.055, 0, .70)]), [.014, .034, .014], "leather", s.segments(6, 4, 3), up=m[:3, 1])
    return s


def sling_stone(detail):
    s = Part(detail).use("fixed", (.62, .60, .56))
    ball(s, at(RIGHT, 0, 0, .755), vec(.046, .046, .040), "wood", [(B["weapon_r"], 1)], 5)
    return s


def pouch(detail):
    s = Part(detail).use("third", bone=B["pelvis"])
    m = place(turn(x=-6, y=4), vec(.36, -.12, 1.86))
    s.tube(m, [(0, .06, .05), (.05, .11, .075), (.17, .12, .08), (.24, .09, .06)], "leather", s.segments(9, 6, 4), cap=(True, True))
    strap(s, .022)
    return s


def scabbard(detail, long=False, side=1):
    """Sheath at the hip."""
    s = Part(detail).use("third", bone=[(B["pelvis"], .8), (B["thigh_l" if side > 0 else "thigh_r"], .2)])
    m = place(turn(x=-24, y=-6 * side), vec(.40 * side, .05, 2.24))
    n = 1.15 if long else .80
    s.tube(m, [(-n, .012, .020), (-n + .06, .026, .050), (0, .032, .068)], "leather", s.segments(8, 6, 4), cap=(True, True), power=2.6)
    s.use("metal")
    s.tube(m, [(-.10, .036, .072), (.01, .038, .074)], "bronze", s.segments(8, 6, 4))
    s.tube(m, [(-n - .02, .008, .012), (-n + .10, .032, .056)], "bronze", s.segments(8, 6, 4))
    if detail < 2:
        s.use("fixed", (.42, .28, .17))
        s.rod(at(m, 0, 0, .02), at(m, 0, 0, .20), .026, .024, "leather", s.segments(7, 5))
        ball(s.use("metal"), at(m, 0, 0, .23), vec(.036, .036, .036), "bronze", s.bind, 5)
    return s


def crossbow(detail, big=False):
    """Held with both hands: the stock runs along the axis of the left hand's bone."""
    s = Part(detail).use("fixed", (.50, .33, .19), B["weapon_l"])
    m = LEFT
    k = 1.25 if big else 1.0
    s.box(m @ place(np.eye(3), vec(0, .02, -.75 * k)), (.060, .075, 1.25 * k), "wood", bevel=.012)
    n = s.segments(11, 7, 5)
    ends = []
    points = []
    for t in np.linspace(-1, 1, n):
        points.append(at(m, .62 * k * t, -.01, .46 * k - .20 * k * abs(t) ** 1.7))
    s.sweep(points, [.028 * (1 - .5 * abs(t)) for t in np.linspace(-1, 1, n)], "wood", s.segments(6, 4, 3), up=m[:3, 1])
    s.use("fixed", (.93, .9, .82))
    for x in (0, -1):
        s.sweep([points[x], at(m, 0, -.03, -.05 * k)], .009, "linen", 3, up=m[:3, 1], caps=False)
    s.use("metal")
    s.box(m @ place(np.eye(3), vec(0, .02, -.16 * k)), (.085, .095, .13), "bronze", bevel=.01)
    s.use("fixed", (.82, .68, .46))
    s.rod(at(m, 0, -.045, -.04 * k), at(m, 0, -.045, .60 * k), .011, None, "wood", 4)
    if big:
        s.use("fixed", (.42, .27, .16))
        s.sweep(bent(m, [(-.22, .05, -.84 * k), (0, .02, -.76 * k), (.22, .05, -.84 * k)]), .030, "wood", 5, up=m[:3, 1])
    return s


# Tools and loads -------------------------------------------------------------------------------------------------------


def tool(detail, kind):
    s = Part(detail).use("fixed", (.62, .44, .27), B["weapon_r"])
    m = RIGHT
    n = s.segments(7, 5, 3)
    if kind == "axe":
        s.rod(at(m, 0, 0, -.32), at(m, 0, 0, .95), .026, .024, "wood", n)
        s.use("fixed", (.82, .86, .92))
        plate(s, m, [(.06, .78), (-.04, .77), (-.22, .70), (-.25, .82), (-.22, .95), (-.04, .90), (.06, .90)], .026)
    elif kind == "pick":
        s.rod(at(m, 0, 0, -.32), at(m, 0, 0, .98), .028, .026, "wood", n)
        s.use("fixed", (.72, .76, .82))
        s.sweep(bent(m, [(0, .36, .82), (0, .18, .92), (0, 0, .95), (0, -.20, .92), (0, -.40, .80)]), [.006, .030, .044, .030, .005], "iron", s.segments(6, 4, 3), up=m[:3, 0])
    elif kind == "hammer":
        s.rod(at(m, 0, 0, -.18), at(m, 0, 0, .58), .024, None, "wood", n)
        s.use("fixed", (.70, .74, .80))
        s.box(m @ place(turn(x=90), vec(0, .15, .56)), (.10, .11, .30), "iron", bevel=.018)
    elif kind == "sickle":
        s.rod(at(m, 0, 0, -.12), at(m, 0, 0, .14), .024, None, "wood", n)
        path = [(0, .13), (.10, .26), (.10, .44), (-.02, .56), (-.18, .56), (-.28, .46)]
        blade(s, m, path, [.018, .030, .036, .034, .026, .001], .010)
    elif kind == "hoe":
        s.rod(at(m, 0, 0, -.55), at(m, 0, 0, 1.25), .024, None, "wood", n)
        s.use("fixed", (.72, .76, .82))
        s.box(m @ place(turn(x=70), vec(0, 0, 1.22)), (.20, .022, .26), "iron", bevel=.006)
    elif kind == "knife":
        hilt(s, m, .03, .16, 0)
        blade(s, m, [(0, .07), (.01, .24), (.03, .42)], [.034, .034, .001])
    elif kind == "net":
        s.use("fixed", (.72, .66, .50))
        s.sweep(bent(m, [(0, .0, .05), (0, -.05, -.18), (0, -.03, -.45), (0, 0, -.62)]), [.03, .12, .14, .03], "wicker", s.segments(8, 6, 4), up=m[:3, 0])
    return s


def load(detail, kind):
    """What people carry on the way home, around the bone for loads."""
    s = Part(detail).use("fixed", bone=B["load"])
    m = REST["load"]
    c = m[:3, 3]
    n = s.segments(8, 5, 4)
    rng = np.random.default_rng(3)
    if kind == "wood":
        # A bundle over the shoulder, along the y axis.
        for i in range(s.segments(9, 6, 4)):
            a = i * 2.4
            r = .035 + .075 * math.sqrt(i / 9)
            x, z = r * 1.4 * math.cos(a), r * 1.2 * math.sin(a)
            long = .78 + .12 * rng.random()
            s.use("fixed", tuple(np.array((.60, .44, .30)) * (.8 + .4 * rng.random())))
            s.rod(c + vec(x, -long, z), c + vec(x * .9, long, z), .050, .046, "wood", s.segments(7, 5, 4))
        s.use("fixed", (.75, .62, .40))
        for y in (-.40, .40):
            s.sweep([c + vec(.165 * math.cos(a), y, .150 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, s.segments(13, 8, 6))], .014, "wicker", 4, up=vec(0, 1, 0), caps=False)
    elif kind in ("stone", "metal"):
        basket(s, c, n)
        for i in range(s.segments(9, 6, 3)):
            a = i * 2.4
            r = .15 * math.sqrt((i + .5) / 9)
            tint = np.array((.72, .70, .66)) if kind == "stone" else np.array((.78, .56, .30)) if i % 3 else np.array((.55, .52, .50))
            s.use("fixed" if kind == "stone" else "fixed", tuple(tint * (.8 + .3 * rng.random())))
            q = c + vec(r * math.cos(a), r * math.sin(a), .19 + .05 * rng.random())
            s.box(place(turn(*(rng.random(3) * 90)), q), tuple(.10 + .06 * rng.random(3)), "iron" if kind == "metal" else "wood", bevel=.022, taper=.8)
    elif kind == "grain":
        for k in range(2 if detail else 3):
            q = c + vec((k - 1) * .10, (k % 2) * .06, (k % 2) * .06)
            tilt = turn(y=(k - 1) * 8 + 90, z=8 * k)
            mm = place(tilt, q)
            s.use("fixed", (.93, .76, .38))
            s.tube(mm, [(-.42, .10, .09), (-.10, .065, .06), (.05, .060, .055), (.30, .10, .09), (.55, .15, .13), (.66, .10, .09)], "wicker", n, cap=(True, True))
    elif kind == "fruit":
        basket(s, c, n)
        for i in range(s.segments(14, 8, 4)):
            a = i * 2.4
            r = .165 * math.sqrt((i + .5) / 14)
            s.use("fixed", ((.80, .16, .12), (.90, .52, .14), (.55, .16, .35), (.62, .70, .20))[i % 4])
            ball(s, c + vec(r * math.cos(a), r * math.sin(a), .22 + .05 * (1 - r / .165)), vec(.050, .050, .048), "leather", [(B["load"], 1)], 4)
    elif kind == "meat":
        s.use("fixed", (.74, .28, .20))
        s.sweep([c + vec(-.05, 0, -.22), c + vec(0, 0, -.05), c + vec(.02, 0, .14), c + vec(.02, 0, .26)], [.05, .13, .15, .05], "leather", s.segments(9, 6, 4))
        s.use("fixed", (.95, .92, .84))
        s.rod(c + vec(-.05, 0, -.20), c + vec(-.10, 0, -.42), .026, .034, "leather", s.segments(6, 4, 3))
    elif kind == "fish":
        for x in (-.10, 0, .10):
            s.use("fixed", (.62, .70, .76))
            s.sweep([c + vec(x, .0, .26), c + vec(x, -.02, .12), c + vec(x, 0, -.10), c + vec(x, 0, -.24), c + vec(x, 0, -.34)], [.012, .055, .050, .014, .050], "scales", s.segments(7, 5, 3), up=vec(1, 0, 0), flat=.6)
    elif kind == "goods":
        s.use("fixed", (.78, .64, .44))
        s.tube(place(np.eye(3), c + vec(0, .0, -.18)), [(0, .16, .12), (.06, .21, .16), (.26, .20, .16), (.36, .10, .08), (.40, .12, .09)], "linen", n, cap=(True, True))
    return s


def basket(s, c, n):
    s.use("fixed", (.80, .62, .38))
    m = place(np.eye(3), c)
    s.tube(m, [(-.10, .15, .15), (.0, .19, .19), (.17, .225, .225), (.20, .235, .235)], "wicker", s.segments(14, 9, 5), cap=(True, False))
    s.use("fixed", (.5, .4, .26))
    s.tube(m, [(.20, .215, .215), (.12, .20, .20)], "wicker", s.segments(14, 9, 5))
    s.cap([c + vec(.21 * math.cos(a), .21 * math.sin(a), .13) for a in np.linspace(0, 2 * math.pi, 9)[:-1]], "wicker", [[(B["load"], 1)]] * 8, True)


def back_basket(detail):
    s = Part(detail).use("fixed", (.80, .62, .38), B["chest"])
    m = place(turn(x=-6), vec(0, .42, 2.28))
    s.tube(m, [(0, .18, .13), (.10, .23, .17), (.55, .27, .20), (.60, .285, .21)], "wicker", s.segments(14, 9, 5), cap=(True, False))
    s.use("fixed", (.45, .36, .24))
    s.cap([at(m, .26 * math.cos(a), .19 * math.sin(a), .54) for a in np.linspace(0, 2 * math.pi, 11)[:-1]], "wicker", [[(B["chest"], 1)]] * 10, True)
    s.use("third")
    for x in (-1, 1):
        s.sweep([vec(x * .20, .30, 2.80), vec(x * .24, .12, 3.18), vec(x * .25, -.17, 3.06), vec(x * .26, -.26, 2.75), vec(x * .30, .05, 2.45), vec(x * .22, .30, 2.40)], .012, "leather", 4, flat=2.6, bind=[(B["chest"], 1)])
    return s


def projectile(detail, kind):
    """Things that fly: the point looks along +y, which is the direction of flight."""
    s = Part(detail).use("fixed", (.80, .66, .45), 0)
    m = np.eye(4)
    if kind in ("arrow", "arrow_fire", "bolt"):
        long = 1.1 if kind != "bolt" else 1.5
        r = .014 if kind != "bolt" else .028
        s.rod(vec(0, -long, 0), vec(0, 0, 0), r, None, "wood", 5)
        s.use("fixed", (.9, .93, .98))
        s.rod(vec(0, 0, 0), vec(0, .13, 0), r * 2.2, .002, "iron", 4)
        fletching(s, [vec(0, -long, 0), vec(0, -long + .20, 0)], vec(1, 0, 0), vec(0, 0, 1), .06)
        if kind == "arrow_fire":
            s.use("fixed", (1.0, .55, .15))
            s.rod(vec(0, -.22, 0), vec(0, .02, 0), .045, .030, "linen", 6)
    elif kind == "javelin":
        s.rod(vec(0, -1.5, 0), vec(0, .15, 0), .018, None, "wood", 5)
        s.use("fixed", (.9, .93, .98))
        s.rod(vec(0, .15, 0), vec(0, .40, 0), .034, .002, "iron", 4)
    elif kind == "stone":
        s.use("fixed", (.62, .60, .56))
        ball(s, vec(0, 0, 0), vec(.06, .06, .06), "wood", [(0, 1)], 5)
    elif kind == "boulder":
        s.use("fixed", (.62, .60, .56))
        ball(s, vec(0, 0, 0), vec(.22, .22, .22), "wood", [(0, 1)], 6)
    elif kind == "axe":
        s.rod(vec(0, -.45, 0), vec(0, .1, 0), .022, None, "wood", 5)
        s.use("fixed", (.86, .9, .96))
        plate(s, place(turn(x=-90), vec(0, 0, 0)), [(.04, 0), (-.04, 0), (-.2, -.06), (-.22, .08), (-.04, .1), (.04, .1)], .02)
    return s
