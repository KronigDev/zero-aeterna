"""People: bodies, faces, hair and clothes. Every function returns a Part in the rest pose."""
import math

import numpy as np

from mesh import Part
from rig import BONE, FOREARM, THIGH, SHIN, UPPER_ARM, frame, place, solve, turn, unit, vec

REST_POSE = {"hr": (-1.10, -0.06, 2.02), "er": (-0.4, 1.0, 0.0), "ar": (0, -1, 0.12), "pr": (1, 0, 0.25),
             "hl": (1.10, -0.06, 2.02), "el": (0.4, 1.0, 0.0), "al": (0, -1, 0.12), "pl": (-1, 0, 0.25), "cape": (0, 0, 0), "cape2": (0, 0, 0)}
REST = solve(REST_POSE)
B = BONE
FACE, EMBLEM = 2, 1         # pictures that a recipe chooses


def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def trunk_bind(z):
    """Bones of the trunk for a height."""
    pelvis = 1 - smooth(2.10, 2.32, z)
    chest = smooth(2.42, 2.70, z)
    neck = smooth(3.14, 3.30, z)
    head = smooth(3.30, 3.42, z)
    chest_part = chest * (1 - neck)
    return [(B["pelvis"], pelvis), (B["spine"], max(1 - pelvis - chest, 0.0)), (B["chest"], chest_part), (B["neck"], neck * (1 - head)), (B["head"], head)]


def skirt_bind(p, start=2.05, reach=1.05, stiff=0.0):
    """Cloth below the belt follows the hips above and the legs further down."""
    down = smooth(start, start - reach, p[2]) * (1 - stiff)
    side = smooth(-0.26, 0.26, p[0])
    return [(B["pelvis"], 1 - down), (B["thigh_l"], down * side), (B["thigh_r"], down * (1 - side))]


def limb_bind(upper, lower, length, wide=0.12, root=None, root_reach=0.12):
    def bind(z, _a, _p):
        t = smooth(length - wide, length + wide, z)
        out = [(B[upper], 1 - t), (B[lower], t)]
        if root and z < root_reach:
            share = 1 - smooth(-root_reach, root_reach, z)
            out = [(b, w * (1 - share)) for b, w in out] + [(B[root], share)]
        return out
    return bind


def limb_matrix(bone):
    return REST[bone]


# Bodies ----------------------------------------------------------------------------------------------------------------

MALE = [(1.90, .335, .225, 0, .015), (2.02, .355, .245, 0, .02), (2.16, .335, .222, 0, .01), (2.32, .305, .200, 0, .0), (2.46, .312, .202, 0, -.005), (2.62, .350, .222, 0, -.01),
        (2.80, .402, .245, 0, -.005), (2.94, .425, .245, 0, .0), (3.06, .395, .215, 0, .015), (3.15, .265, .165, 0, .03), (3.21, .160, .135, 0, .03)]
FEMALE = [(1.90, .345, .235, 0, .02), (2.02, .372, .262, 0, .03), (2.16, .330, .222, 0, .015), (2.32, .262, .180, 0, .0), (2.46, .265, .178, 0, -.005), (2.62, .305, .205, 0, -.02),
          (2.76, .338, .245, 0, -.045), (2.90, .345, .222, 0, -.02), (3.04, .325, .185, 0, .01), (3.14, .215, .142, 0, .025), (3.21, .128, .118, 0, .025)]


def grown(rings, by, bottom=None, top=None):
    """The same shape with a distance all around, cut to a range of heights."""
    out = []
    for r in rings:
        if (bottom is None or r[0] >= bottom) and (top is None or r[0] <= top):
            out.append((r[0], r[1] + by, r[2] + by, *r[3:]))
    return out


def ring_at(rings, z):
    for a, b in zip(rings, rings[1:]):
        if a[0] <= z <= b[0]:
            t = (z - a[0]) / (b[0] - a[0])
            return tuple(x + (y - x) * t for x, y in zip(a, b))
    return rings[0] if z < rings[0][0] else rings[-1]


def bare_torso(detail, female=False):
    s = Part(detail).use("skin")
    rings = FEMALE if female else MALE
    def muscles(k, a):
        if detail or female:
            return 1.0
        z = rings[k][0]
        front = max(0.0, -math.sin(a))
        chest = 0.055 * smooth(2.62, 2.8, z) * (1 - smooth(2.92, 3.0, z)) * front * (1 - 0.7 * math.exp(-(math.cos(a) / 0.16) ** 2))
        belly = -0.035 * smooth(2.1, 2.3, z) * (1 - smooth(2.6, 2.7, z)) * math.exp(-(math.cos(a) / 0.12) ** 2) * front
        back = -0.05 * smooth(2.2, 2.5, z) * math.exp(-(math.cos(a) / 0.14) ** 2) * max(0.0, math.sin(a))
        return 1 + chest + belly + back
    s.tube(np.eye(4), rings, "skin", s.segments(22, 12, 7), lambda z, a, p: trunk_bind(z), power=2.35, shape=muscles, cap=(True, False))
    neck(s, female)
    return s


def neck(s, female=False):
    r = 0.105 if female else 0.128
    s.use("skin")
    s.tube(np.eye(4), [(3.10, r * 1.5, r * 1.3, 0, .035), (3.20, r * 1.08, r * 1.08, 0, .03), (3.30, r * 0.98, r, 0, .015), (3.42, r, r * 1.05, 0, .01)], "skin", s.segments(12, 8, 5), lambda z, a, p: trunk_bind(z))


ARM = [(-.135, .040, .050), (-.115, .085, .100), (-.06, .128, .142), (.04, .152, .158), (.14, .150, .150), (.30, .125, .130), (.46, .116, .120), (.58, .102, .104)]
FORE = [(.06, .106, .106), (.13, .112, .110), (.22, .104, .100), (.36, .086, .080), (.50, .070, .064), (.60, .066, .060)]


def arm_pieces(side, k=1.0, more=0.0, start=-0.14, end=None, widen=lambda z: 0.0):
    """Rings of a whole arm. `end` counts from the shoulder, `widen(z)` is the space for cloth at that distance."""
    end = UPPER_ARM + FOREARM if end is None else end
    upper = [(z, x * k + more + widen(z), y * k + more + widen(z)) for z, x, y in ARM if start <= z <= end - 0.03]
    lower = [(z, x * k + more + widen(z + UPPER_ARM), y * k + more + widen(z + UPPER_ARM)) for z, x, y in FORE if z + UPPER_ARM <= end - (0.03 if end < UPPER_ARM + FOREARM else -0.01)]
    if end <= UPPER_ARM:
        last = ring_at(ARM, min(end, 0.58))
        upper.append((end, last[1] * k + more + widen(end), last[2] * k + more + widen(end)))
    elif end < UPPER_ARM + FOREARM:
        last = ring_at(FORE, max(end - UPPER_ARM, .06))
        lower.append((end - UPPER_ARM, last[1] * k + more + widen(end), last[2] * k + more + widen(end)))
    pieces = [(limb_matrix("arm_" + side), upper, limb_bind("arm_" + side, "fore_" + side, UPPER_ARM, 0.12, "chest", 0.12))]
    if lower:
        pieces.append((limb_matrix("fore_" + side), lower, lambda z, a, p: [(B["arm_" + side], 0.5 * (1 - smooth(-0.02, 0.13, z))), (B["fore_" + side], 1 - 0.5 * (1 - smooth(-0.02, 0.13, z)))]))
    return pieces


def arms(detail, female=False, sides="rl", start=-0.14):
    s = Part(detail).use("skin")
    k = 0.82 if female else 1.0
    for side in sides:
        s.use("skin")
        s.chain(arm_pieces(side, k, start=start), "skin", s.segments(12, 8, 5))
        hand(s, side, k)
    return s


def hand(s, side, k=1.0):
    """A fist around whatever is held: the opening lies on the axis of the weapon bone."""
    wrist, grip = REST["hand_" + side], REST["weapon_" + side]
    s.use("skin", bone=B["hand_" + side])
    along = grip[:3, 3] - wrist[:3, 3]
    k *= 1.22
    if s.detail == 2:
        s.tube(wrist, [(-.02, .06 * k, .06 * k), (.10, .085 * k, .08 * k), (.21, .06 * k, .06 * k)], "skin", 5, cap=(False, True))
        return
    # Back of the hand.
    s.tube(wrist, [(-.07, .050 * k, .046 * k), (-.02, .055 * k, .050 * k), (.03, .068 * k, .054 * k), (.08, .090 * k, .060 * k), (.125, .092 * k, .060 * k)], "skin", s.segments(10, 7), power=2.5, cap=(False, True))
    shaft, out = grip[:3, 2], unit(along)
    palm = grip[:3, 0] * (1 if side == "r" else -1)
    r = 0.050 * k
    if s.detail == 1:
        s.tube(place(frame(shaft, out), grip[:3, 3] - shaft * .09), [(0, .072, .072), (.18, .072, .072)], "skin", 7, cap=(True, True), power=3)
        return
    for finger in range(4):
        c = grip[:3, 3] + shaft * (0.070 - 0.045 * finger) * k
        size = (0.98, 1.05, 1.0, 0.88)[finger]
        path = [c + (-palm * math.cos(a) + out * math.sin(a)) * (r + 0.014) * size for a in np.linspace(-0.5, math.pi * 1.12, 7)]
        s.sweep(path, [0.022 * k] * 6 + [0.019 * k], "skin", 6, up=shaft)
    thumb = grip[:3, 3] + shaft * 0.085 * k
    s.sweep([thumb + (-palm * math.cos(a) - out * math.sin(a) * 0.9) * (r + 0.012) + shaft * 0.012 * i for i, a in enumerate(np.linspace(0.6, math.pi * 1.05, 5))], [0.030 * k, 0.028 * k, 0.025 * k, 0.024 * k, 0.019 * k], "skin", 6, up=shaft)


THIGH_R = [(-.06, .175, .185), (.08, .186, .190), (.28, .172, .176), (.52, .148, .150), (.74, .120, .124), (.88, .112, .118)]
SHIN_R = [(.03, .110, .117, 0, -.004), (.12, .108, .116, 0, .006), (.26, .118, .128, 0, .022), (.44, .100, .108, 0, .018), (.66, .072, .076, 0, .006), (.84, .062, .070, 0, 0), (.92, .066, .078, 0, 0)]


def legs(detail, female=False, feet="sandals", upper=True, hem=None):
    """`hem`: height of the lower edge of a skirt; what it hides is thinner, so that no knee comes through the cloth."""
    s = Part(detail).use("skin")
    k = 0.96 if female else 1.0
    hidden = (lambda z: -0.062 * (1 - smooth(2.0 - hem - 0.14, 2.0 - hem + 0.02, z))) if hem else (lambda z: 0.0)
    for side in "rl":
        s.use("skin")
        s.chain(leg_pieces(side, k, upper=upper, widen=hidden), "skin", s.segments(12, 8, 5))
        if feet:
            foot(s, side, feet)
    return s


def feet(detail, kind="sandals"):
    s = Part(detail)
    for side in "rl":
        foot(s, side, kind)
    return s


def leg_pieces(side, k=1.0, more=0.0, upper=True, end=None, widen=lambda z: 0.0):
    grow = lambda z: more + widen(z)
    pieces = []
    if upper:
        pieces.append((limb_matrix("thigh_" + side), [(z, x * k + grow(z), y * k + grow(z)) for z, x, y in THIGH_R], limb_bind("thigh_" + side, "shin_" + side, THIGH, 0.10, "pelvis", 0.12)))
    lower = [(z, x * k + grow(z + THIGH), y * k + grow(z + THIGH), dx, dy) for z, x, y, dx, dy in SHIN_R if end is None or z < end - 0.03]
    if end is not None:
        last = ring_at(SHIN_R, end)
        lower.append((end, last[1] * k + grow(end + THIGH), last[2] * k + grow(end + THIGH), last[3], last[4]))
    pieces.append((limb_matrix("shin_" + side), lower, lambda z, a, p: [(B["thigh_" + side], 0.5 * (1 - smooth(-0.02, 0.12, z))), (B["shin_" + side], (1 - 0.5 * (1 - smooth(-0.02, 0.12, z))) * (1 - smooth(.86, .94, z))), (B["foot_" + side], smooth(.86, .94, z))]))
    return pieces


def foot_matrix(side):
    m = np.eye(4)
    m[:3, :3] = turn(z=-8 if side == "r" else 8)
    m[:3, 3] = (-0.24 if side == "r" else 0.24, 0, 0)
    return m


def foot(s, side, kind="sandals"):
    m = foot_matrix(side) @ place(turn(x=90), vec(0, 0.16, 0))      # z of the tube now points to the toes
    bone = [(B["foot_" + side], 1.0)]
    boot = kind in ("boots", "shoes", "high_boots")
    s.use("third" if boot else "skin")
    fat = 0.014 if boot else 0.0
    rings = [(0.0, .040, .050, 0, .070), (.03, .062, .072, 0, .078), (.10, .070, .098, 0, .100), (.18, .074, .092, 0, .095), (.28, .086, .068, 0, .070), (.38, .094, .050, 0, .052), (.45, .080, .038, 0, .042), (.49, .046, .024, 0, .032)]
    if s.detail:
        rings = rings[1::2] if s.detail == 1 else [rings[1], rings[4], rings[7]]
    s.tube(m, [(z, x + fat, y + fat, dx, dy + 0.018) for z, x, y, dx, dy in rings], "leather" if boot else "skin", s.segments(10, 7, 4), lambda *_: bone, cap=(True, True), power=2.4)
    if s.detail == 2:
        return
    # Sole and straps.
    s.use("third", (0.62, 0.5, 0.4), bone=bone)
    outline = [(.0, .058), (.09, .074), (.25, .088), (.37, .104), (.46, .088), (.51, .045)]
    ring = [(x, t) for t, x in outline] + [(-x, t) for t, x in outline[::-1]]
    base = foot_matrix(side) @ place(np.eye(3), vec(0, 0.16, 0))
    low = [(base @ np.array((x, -t, 0.0, 1)))[:3] for x, t in ring]
    high = [(base @ np.array((x, -t, 0.026, 1)))[:3] for x, t in ring]
    ids = [[s.corner(p, s.strip("leather", 0.05 * i, v)) for i, p in enumerate(loop + loop[:1])] for loop, v in ((low, 0.0), (high, 0.15))]
    for i in range(len(ring)):
        s.face(ids[0][i + 1], ids[0][i], ids[1][i], ids[1][i + 1])
    s.group += 1
    s.cap(high, "leather", [bone] * len(high), False)
    if kind == "sandals" and s.detail == 0:
        shin = limb_matrix("shin_" + side)
        s.use("third")
        for t, w, h in ((.34, .094, .064), (.20, .080, .118)):
            path = [(m @ np.array((math.cos(a) * w, math.sin(a) * h + .018 + (.055 if t > .3 else .09), t + 0.05 * math.sin(a), 1)))[:3] for a in np.linspace(-0.1, math.pi + 0.1, 8)]
            s.sweep(path, 0.012, "leather", 4, flat=1.6, up=m[:3, 2])
        for z, r in ((.80, .076), (.70, .078)):
            path = [(shin @ np.array((math.cos(a) * r, math.sin(a) * (r + .010), z, 1)))[:3] for a in np.linspace(0, 2 * math.pi, 11)]
            s.sweep(path, 0.011, "leather", 4, flat=1.8, up=shin[:3, 2], bind=[(B["shin_" + side], 1)], caps=False)
    if kind in ("boots", "high_boots"):
        shaft(s, side, .30 if kind == "high_boots" else .52)


def shaft(s, side, top):
    """Leg of a boot from the ankle up to a place on the shin."""
    s.use("third")
    rings = [(z, x + .022, y + .022, dx, dy) for z, x, y, dx, dy in SHIN_R if z >= top + 0.02]
    first = ring_at([r for r in SHIN_R], top)
    rings = [(top, first[1] + .030, first[2] + .030, first[3], first[4])] + rings
    s.tube(limb_matrix("shin_" + side), rings, "leather", s.segments(12, 8, 5), lambda z, a, p, side=side: [(B["shin_" + side], 1 - smooth(.86, .94, z)), (B["foot_" + side], smooth(.86, .94, z))])
    if s.detail == 0:
        m = limb_matrix("shin_" + side) @ place(np.eye(3), vec(first[3], first[4], top))
        s.tube(m, [(-.012, first[1] + .040, first[2] + .040), (.045, first[1] + .040, first[2] + .040)], "leather", 12, lambda *_: [(B["shin_" + side], 1)], v=(0, .3))


# Heads -----------------------------------------------------------------------------------------------------------------

HEAD_AT = REST["head"][:3, 3] + vec(0, -0.02, 0.225)
HEAD_SIZE = vec(0.232, 0.280, 0.318)


def head_point(a, h, female=False, out=0.0):
    """Surface of the head: angle around (0 at the left ear, -90 degrees is the face) and height from -1 to 1."""
    x, y, z = HEAD_SIZE
    level = math.sqrt(max(1 - h * h, 0.0)) ** 0.88
    c, s = math.cos(a), math.sin(a)
    front = max(0.0, -s)
    r = vec(x * c * level, y * s * level, z * h)
    # The jaw is narrower and the back of the head goes up to the neck.
    jaw = smooth(-0.15, -0.95, h)
    r[0] *= 1 - (0.30 if female else 0.20) * jaw
    r[1] *= 1 - 0.34 * jaw * max(0.0, s) - 0.02 * jaw
    if s > 0:
        r[2] += 0.05 * jaw * s
    def bump(da, dh, wa, wh):
        return math.exp(-(((a + math.pi / 2 + da + math.pi) % (2 * math.pi) - math.pi) / wa) ** 2 - ((h - dh) / wh) ** 2)
    f = 0.0
    f += 0.062 * bump(0, -0.16, 0.15, 0.17) + 0.030 * bump(0, 0.05, 0.10, 0.16)              # nose
    f += (0.010 if female else 0.020) * (bump(0.3, 0.17, 0.35, 0.07) + bump(-0.3, 0.17, 0.35, 0.07))       # brows
    f -= 0.020 * (bump(0.36, 0.02, 0.22, 0.10) + bump(-0.36, 0.02, 0.22, 0.10))              # eyes
    f += 0.010 * (bump(0.62, -0.17, 0.3, 0.15) + bump(-0.62, -0.17, 0.3, 0.15))              # cheeks
    f += (0.012 if female else 0.026) * bump(0, -0.78, 0.40, 0.14)                           # chin
    f += 0.014 * bump(0, -0.48, 0.24, 0.07) - 0.008 * bump(0, -0.60, 0.3, 0.05)              # lips
    f += 0.034 * (bump(math.pi / 2 + 0.05, -0.04, 0.13, 0.17) + bump(-math.pi / 2 - 0.05, -0.04, 0.13, 0.17))     # ears
    outward = unit(vec(c * level / x, s * level / y, h / z))
    return HEAD_AT + r + outward * (f + out) * (1.0 if front or True else 0)


def head(detail, female=False):
    s = Part(detail).use("skin", bone=B["head"])
    around, up = (28, 20) if detail == 0 else ((14, 9) if detail == 1 else (7, 5))
    levels = [-0.985 + 1.97 * (i / up) for i in range(up + 1)]
    rows, uvs = [], []
    # Corners are denser in the face.
    angles = []
    for j in range(around + 1):
        t = j / around
        angles.append(math.pi / 2 + 2 * math.pi * (t + 0.055 * math.sin(4 * math.pi * t) * (1 if True else 0)) )
    for h in levels:
        rows.append([head_point(a, h, female) for a in angles])
        uvs.append([(0.02 + 0.96 * ((a - math.pi / 2) / (2 * math.pi)), 0.5 - 0.48 * h) for a in angles])
    s.rows(rows, uvs, cell=FACE)
    s.group += 1
    return s


def shell(s, strip, inside, out, tuft=None, around=None, up=None, v=(0.0, 1.0), slot="hair"):
    """A layer on the head where `inside(a, h)` is positive; it lies flat where that gets close to zero."""
    s.use(slot, bone=B["head"])
    around = around or s.segments(30, 16, 8)
    up = up or s.segments(16, 9, 5)
    rows, uvs, mask = [], [], []
    for i in range(up + 1):
        h = -0.99 + 1.98 * i / up
        row, uv, m = [], [], []
        for j in range(around + 1):
            a = math.pi / 2 + 2 * math.pi * j / around
            inner = inside(a, h)
            # Outside its line it dives into the head, which gives a clean edge.
            grow = out * min(max(inner / 0.25, -0.25), 1.0) - (0.05 * min(-inner / 0.06, 1.0) if inner < 0 else 0.0)
            if tuft and inner > 0:
                grow += tuft(a, h) * min(inner / 0.2, 1.0)
            row.append(head_point(a, h, out=grow))
            uv.append(s.strip(strip, 1.3 * j / around, v[0] + (v[1] - v[0]) * i / up))
            m.append(inner)
        rows.append(row)
        uvs.append(uv)
        mask.append(m)
    ids = [[s.corner(p, uv) for p, uv in zip(r, u)] for r, u in zip(rows, uvs)]
    for i in range(up):
        for j in range(around):
            if max(mask[i][j], mask[i][j + 1], mask[i + 1][j], mask[i + 1][j + 1]) > 0:
                s.face(ids[i][j], ids[i][j + 1], ids[i + 1][j + 1], ids[i + 1][j])
    s.group += 1


def scalp(s, line, out, tuft=None, strip="hair", slot="hair", edge=0.35):
    """Hair or cloth on the head above a line: `line(a)` is the height where it begins."""
    s.use(slot, bone=B["head"])
    around, up = s.segments(32, 16, 8), s.segments(9, 5, 3)
    rows, uvs = [], []
    for i in range(up + 1):
        t = i / up
        row, uv = [], []
        for j in range(around + 1):
            a = math.pi / 2 + 2 * math.pi * j / around
            low = line(a)
            h = low + (0.9995 - low) * (1 - (1 - t) ** 1.25)
            full = min((0.12 + t) / edge, 1.0) if i else -0.15
            grow = out * full + (tuft(a, h) * min(t * 4, 1) if tuft and i else 0.0)
            row.append(head_point(a, h, out=grow))
            uv.append(s.strip(strip, 1.3 * j / around, 1 - t))
        rows.append(row)
        uvs.append(uv)
    s.rows(rows, uvs)


def root(inside, a):
    """Height at which a rising function of the height becomes positive."""
    low, high = -0.97, 0.97
    if inside(a, low) > 0:
        return low
    for _ in range(18):
        middle = (low + high) / 2
        if inside(a, middle) > 0:
            high = middle
        else:
            low = middle
    return high


def facing(a):
    """0 in the middle of the face, up to pi at the back."""
    return abs((a + math.pi / 2 + math.pi) % (2 * math.pi) - math.pi)


def hairline(a, h, front=0.42, side=-0.05, back=-0.55):
    f = facing(a)
    line = front + (side - front) * smooth(0.55, 1.35, f) + (back - side) * smooth(1.45, 2.1, f)
    # The ear stays free.
    ear = 0.35 * math.exp(-((f - math.pi / 2 - 0.05) / 0.2) ** 2 - ((h + 0.02) / 0.2) ** 2)
    return h - line - ear


def hair(detail, style="short"):
    s = Part(detail)
    waves = lambda n, m, size: (lambda a, h: size * (math.sin(a * n + 3 * math.sin(h * m)) * 0.6 + math.sin(a * n * 1.7 + h * m * 2.1) * 0.4))
    curls = lambda size: (lambda a, h: size * (math.sin(a * 11 + math.sin(h * 9) * 2) * math.sin(h * 15 + math.sin(a * 5))))
    if style == "short":
        scalp(s, lambda a: root(lambda a, h: hairline(a, h), a), 0.030, waves(9, 5, 0.010))
    elif style == "cropped":
        scalp(s, lambda a: root(lambda a, h: hairline(a, h, 0.48, 0.05, -0.45), a), 0.014)
    elif style == "curly":
        scalp(s, lambda a: root(lambda a, h: hairline(a, h, 0.36, -0.12, -0.62), a), 0.045, curls(0.020))
    elif style == "bald":
        shell(s, "hair", lambda a, h: min(hairline(a, h), 0.32 - h, facing(a) - 1.0), 0.020, waves(9, 5, 0.006))
    elif style in ("long", "wild", "braids"):
        scalp(s, lambda a: root(lambda a, h: hairline(a, h, 0.40, -0.35, -0.95), a), 0.042, waves(10, 4, 0.016 if style != "wild" else 0.034))
        mane(s, 0.42 if style != "wild" else 0.55, 0.05 if style != "wild" else 0.09)
        if style == "braids":
            for x in (-1, 1):
                braid(s, head_point(-math.pi / 2 + x * 1.15, 0.05, out=0.03), vec(0.03 * x, -0.05, -0.75), 0.040)
    elif style == "bun":
        scalp(s, lambda a: root(lambda a, h: hairline(a, h, 0.40, -0.10, -0.70), a), 0.034, waves(12, 3, 0.012))
        ball(s, HEAD_AT + vec(0, 0.30, 0.05), vec(.13, .12, .12), "hair")
        band(s, 0.40, 0.045, "third")
    elif style == "bun_high":
        scalp(s, lambda a: root(lambda a, h: hairline(a, h, 0.42, -0.02, -0.60), a), 0.030, waves(12, 3, 0.010))
        ball(s, HEAD_AT + vec(0, 0.10, 0.36), vec(.10, .10, .11), "hair")
        band_at = HEAD_AT + vec(0, 0.09, 0.27)
        s.use("third", bone=B["head"])
        s.tube(place(np.eye(3), band_at), [(0, .070, .070), (.035, .070, .070)], "leather", s.segments(10, 6, 4))
    elif style == "topknot":        # Suebian knot at the side of the head
        scalp(s, lambda a: root(lambda a, h: hairline(a, h, 0.44, 0.0, -0.60), a), 0.028, waves(14, 3, 0.008))
        ball(s, HEAD_AT + vec(-0.20, 0.02, 0.17), vec(.085, .095, .085), "hair")
        s.sweep([HEAD_AT + vec(-0.20, 0.0, 0.17), HEAD_AT + vec(-0.29, -0.03, 0.20), HEAD_AT + vec(-0.31, -0.05, 0.10)], [.045, .035, .012], "hair", s.segments(7, 5, 3))
    elif style == "ponytail":
        scalp(s, lambda a: root(lambda a, h: hairline(a, h, 0.42, -0.02, -0.60), a), 0.028, waves(12, 3, 0.008))
        braid(s, HEAD_AT + vec(0, 0.24, 0.12), vec(0, 0.20, -0.62), 0.062)
    elif style == "cornrows":
        scalp(s, lambda a: root(lambda a, h: hairline(a, h, 0.50, 0.08, -0.5), a), 0.022, lambda a, h: 0.014 * abs(math.sin(a * 9)))
    elif style == "afro":
        scalp(s, lambda a: root(lambda a, h: hairline(a, h, 0.34, -0.15, -0.62), a), 0.075, curls(0.016))
    return s


def ball(s, at, size, strip, bone="head", rings=6):
    n = s.segments(12, 8, 5)
    k = s.segments(rings, 5, 4)
    m = place(np.diag(size / size[2]), at)
    s.use(s.slot, bone=B[bone]) if isinstance(bone, str) else s.use(s.slot, bone=bone)
    s.tube(m, [(-size[2] * math.cos(math.pi * i / k), max(size[2] * math.sin(math.pi * i / k), 0.002), max(size[2] * math.sin(math.pi * i / k), 0.002)) for i in range(k + 1)], strip, n)


def braid(s, start, way, r):
    n = s.segments(12, 6, 3)
    path = [start + way * t + vec(0, 0.04 * math.sin(math.pi * t), 0) for t in np.linspace(0, 1, n)]
    radii = [r * (1 + 0.22 * math.sin(i * math.pi)) * (1 - 0.45 * i / (n - 1)) * (1.12 if i % 2 else 0.88) for i in range(n)]
    s.sweep(path, radii, "hair", s.segments(7, 5, 3), bind=lambda t: [(B["head"], 1 - t * 0.6), (B["chest"], t * 0.6)])


def mane(s, length, puff):
    """Long hair at the back that falls on the shoulders and ends in strands."""
    n, k = s.segments(20, 9, 5), s.segments(6, 4, 3)
    grid, binds = [], []
    for i in range(k + 1):
        t = i / k
        row, bind = [], []
        for j in range(n + 1):
            u = j / n * 2 - 1
            strand = 0.80 + 0.20 * math.cos(j * 2.45) if s.detail == 0 else 1.0
            a = math.pi / 2 - u * (1.55 - 0.25 * t)
            p = head_point(a, -0.12 - 0.25 * t, out=puff + 0.012 * math.sin(j * 2.45))
            fall = length * t * strand * (1 - 0.25 * abs(u))
            # Around the neck first, then out over the shoulders.
            p[0] *= 1 - 0.18 * math.sin(math.pi * min(t * 1.4, 1)) + 0.10 * t
            p = p + vec(0, 0.05 * t * (1 - abs(u)), -fall)
            row.append(p)
            bind.append([(B["head"], 1 - 0.7 * t), (B["chest"], 0.7 * t)])
        grid.append(row)
        binds.append(bind)
    s.use("hair")
    s.sheet(grid, "hair", binds, thickness=-0.03)


def band(s, height, wide, slot="third", strip="leather"):
    """A ribbon around the head."""
    s.use(slot, bone=B["head"])
    n = s.segments(24, 12, 7)
    angles = [math.pi / 2 + 2 * math.pi * j / n for j in range(n + 1)]
    rows = [[head_point(a, height + dh - 0.12 * smooth(1.2, 2.6, facing(a)), out=0.052) for a in angles] for dh in (-wide, wide)]
    s.rows(rows, [[s.strip(strip, 1.3 * j / n, v) for j in range(n + 1)] for v in (0.6, 0.4)])


def beard(detail, style="full"):
    s = Part(detail)
    f = facing
    if style == "stubble":
        shell(s, "hair", lambda a, h: min(-0.22 - h, 1.45 - f(a)), 0.006)
    elif style == "short":
        shell(s, "hair", lambda a, h: min(-0.26 + 0.12 * smooth(0.5, 1.4, f(a)) - h, 1.5 - f(a)) - 0.5 * math.exp(-(f(a) / 0.22) ** 2 - ((h + 0.50) / 0.07) ** 2), 0.026, lambda a, h: 0.008 * math.sin(a * 21 + h * 9))
    elif style in ("full", "long", "persian"):
        size = {"full": 0.055, "long": 0.075, "persian": 0.070}[style]
        curl = (lambda a, h: 0.014 * math.sin(h * 40) * math.sin(a * 16)) if style == "persian" else (lambda a, h: 0.014 * math.sin(a * 15 + h * 7))
        shell(s, "hair", lambda a, h: min(-0.24 + 0.14 * smooth(0.5, 1.4, f(a)) - h, 1.55 - f(a)) - 0.5 * math.exp(-(f(a) / 0.20) ** 2 - ((h + 0.50) / 0.06) ** 2), size, curl)
        if style != "full":
            low = 0.36 if style == "long" else 0.26
            n = s.segments(9, 6, 4)
            s.use("hair", bone=[(B["head"], 0.85), (B["chest"], 0.15)])
            m = place(turn(x=180 - 12), HEAD_AT + vec(0, -0.165, -0.20))
            s.tube(m, [(-.05, .13, .09), (.05, .125, .085), (low * 0.6, .10, .065), (low, .04, .03)] if style == "long" else [(-.05, .13, .09), (.06, .12, .085), (low, .115, .06)], "hair", n, cap=(False, True))
    elif style == "moustache":
        s.use("hair", bone=B["head"])
        for x in (-1, 1):
            path = [head_point(-math.pi / 2 + x * a, h, out=o) for a, h, o in ((0.02, -0.36, 0.018), (0.20, -0.39, 0.022), (0.38, -0.52, 0.022), (0.46, -0.72, 0.022))]
            s.sweep(path, [0.022, 0.024, 0.019, 0.008], "hair", s.segments(6, 4, 3))
    elif style == "goatee":
        shell(s, "hair", lambda a, h: min(-0.55 - h, 0.55 - f(a)), 0.036, lambda a, h: 0.008 * math.sin(a * 19))
        s.use("hair", bone=B["head"])
        for x in (-1, 1):
            s.sweep([head_point(-math.pi / 2 + x * a, h, out=0.014) for a, h in ((0.02, -0.36), (0.22, -0.40), (0.36, -0.52))], [0.013, 0.014, 0.006], "hair", s.segments(5, 4, 3))
    return s


# Clothes ---------------------------------------------------------------------------------------------------------------


def folds(amount, seed=0.0):
    """Radius of cloth that hangs down in soft folds; more of them further down."""
    def shape(t, a):
        return 1 + amount * t ** 0.8 * (0.50 * math.sin(6 * a + seed + 0.9 * t) + 0.36 * math.sin(9 * a + 2.1 * seed - 0.5 * t) + 0.22 * math.sin(4 * a + seed * 0.7))
    return shape


def tunic(detail, hem=1.32, female=False, belt=True, sleeves=0.30, slot="main", strip="linen", border="border_stripes", border_slot="second", loose=0.035, flare=0.10, top=3.17, collar=True):
    """A shirt down to `hem`, held by a belt. `sleeves` is their length along the arm; negative for none."""
    s = Part(detail).use(slot)
    body = FEMALE if female else MALE
    upper = [r for r in grown(body, loose) if r[0] >= 2.30 and r[0] <= top]
    waist = ring_at(body, 2.30)
    upper[0] = (2.30, waist[1] + 0.018, waist[2] + 0.018, 0, 0)
    upper.insert(1, (2.37, waist[1] + 0.050, waist[2] + 0.052, 0, -.004))
    n = s.segments(34, 16, 9)
    blouse = lambda k, a: 1 + (0.018 * math.sin(9 * a + k) if detail == 0 and k < 5 else 0)
    s.tube(np.eye(4), upper[::-1] if False else upper, strip, n, lambda z, a, p: trunk_bind(z), v=(1.0, 0.0), power=2.3, shape=blouse)
    # Skirt with folds, from the belt down.
    levels = s.segments(8, 5, 3)
    hip = ring_at(body, 2.02)
    fold = folds(0.15 if detail == 0 else 0.08, hem)
    rings, drop = [], 2.31 - hem
    for i in range(levels + 1):
        t = i / levels
        z = 2.31 - drop * t
        wide = smooth(0.0, 0.35, t)
        rx = waist[1] + 0.022 + (hip[1] - waist[1] + 0.03) * wide + flare * t
        ry = waist[2] + 0.022 + (hip[2] - waist[2] + 0.035) * wide + flare * 0.9 * t
        rings.append((z, rx, ry, 0, hip[4] * wide))
    edge = 0.05
    s.tube(np.eye(4), rings, strip, n, lambda z, a, p: skirt_bind(p), v=(0.0, 1.0), power=2.2, shape=lambda k, a: fold(k / levels, a), inside=True)
    if border and detail < 2:
        s.use(border_slot)
        low = rings[-1]
        s.tube(np.eye(4), [(hem + 0.075, low[1] + 0.004 - flare * 0.075 / drop, low[2] + 0.004 - flare * 0.07 / drop, 0, low[4]), (hem - 0.004, low[1] + 0.006, low[2] + 0.006, 0, low[4])], border, n, lambda z, a, p: skirt_bind(p), power=2.2, shape=lambda k, a: fold(1.0 - (0 if k else 0.075 / drop), a), inside=True)
    # The inner side of the hem can be seen from the side.
    if detail == 0:
        s.use(slot, (0.6, 0.6, 0.62))
        s.tube(np.eye(4), [(r[0], r[1] - 0.012, r[2] - 0.012, r[3], r[4]) for r in rings[-3:]], strip, n, lambda z, a, p: skirt_bind(p), power=2.2, shape=lambda k, a: fold((k + levels - 2) / levels, a))
    if belt:
        belt_at(s, body, 2.31)
    if sleeves >= 0:
        for side in "rl":
            sleeve(s, side, sleeves, slot, strip, border if detail < 2 else None, border_slot, 0.8 if female else 1.0)
    if collar and detail < 2:
        s.use(border_slot or slot)
        s.tube(np.eye(4), [(3.10, .285, .195, 0, .02), (3.185, .185, .160, 0, .02)], border or strip, s.segments(18, 12), lambda z, a, p: trunk_bind(z), v=(1, 0), power=2.2)
    return s


def belt_at(s, body, z, wide=0.040, slot="third", buckle=True):
    r = ring_at(body, z)
    s.use(slot)
    s.tube(np.eye(4), [(z - wide, r[1] + .034, r[2] + .034, 0, r[4]), (z - wide * 0.7, r[1] + .046, r[2] + .046, 0, r[4]), (z + wide * 0.7, r[1] + .046, r[2] + .046, 0, r[4]), (z + wide, r[1] + .034, r[2] + .034, 0, r[4])], "leather", s.segments(24, 14, 8), lambda *_: trunk_bind(z), v=(0.2, 0.6), power=2.3)
    if buckle and s.detail == 0:
        s.use("metal", bone=trunk_bind(z))
        s.box(place(turn(x=90), vec(0, r[4] - r[2] - 0.044, z)), (.085, .075, .018), "bronze", bevel=.008)


def sleeve(s, side, length, slot, strip, border, border_slot, k=1.0, tight=0.0):
    """Around the upper arm and, if it is long enough, the forearm."""
    s.use(slot)
    n = s.segments(14, 9, 5)
    end = min(length, UPPER_ARM + 0.58)
    space = lambda z: (0.030 + 0.050 * (1 - tight) * smooth(-0.05, 0.6, z)) * (1 if z < 0.9 else 1 - 0.35 * tight)
    wrinkle = (lambda t, a: 1 + 0.030 * math.sin(3 * a + t * 9) * min(t * 3, 1)) if s.detail == 0 else None
    pieces = arm_pieces(side, k, end=end, widen=space)
    pieces[0][1].insert(0, (-0.17, 0.006, 0.006))         # closed towards the neck
    s.chain(pieces, strip, n, shape=wrinkle)
    matrix, rings, _ = pieces[-1]
    last, bone = rings[-1], "arm_" + side if len(pieces) == 1 else "fore_" + side
    if border:
        s.use(border_slot)
        s.tube(matrix, [(last[0] - 0.05, last[1] + 0.006, last[2] + 0.006), (last[0] + 0.004, last[1] + 0.009, last[2] + 0.009)], border, n, lambda *_: [(B[bone], 1.0)], shape=(lambda i, a: 1 + 0.030 * math.sin(3 * a + 9)) if wrinkle else None)
    if s.detail == 0:
        s.use(slot, (0.55, 0.55, 0.57))
        s.tube(matrix, [(last[0] - 0.10, last[1] - 0.016, last[2] - 0.016), (last[0], last[1] - 0.004, last[2] - 0.004)], strip, n, lambda *_: [(B[bone], 1.0)], inside=True, shape=lambda i, a: 1 + 0.030 * math.sin(3 * a + 9))


def trousers(detail, slot="second", strip="wool", loose=0.030, border=None, end=0.84, bound=False):
    """Trousers down to the ankles, wide or held by straps."""
    s = Part(detail).use(slot)
    s.tube(np.eye(4), [(1.86, .345, .240, 0, .015), (2.02, .375, .262, 0, .02), (2.2, .345, .232, 0, .01), (2.34, .318, .212, 0, 0)], strip, s.segments(20, 12, 7), lambda z, a, p: trunk_bind(z), power=2.3, cap=(True, False))
    n = s.segments(14, 9, 5)
    for side in "rl":
        s.use(slot)
        space = lambda z: loose * (1.0 if z < THIGH + 0.45 or not bound else 0.45)
        s.chain(leg_pieces(side, end=end, widen=space), strip, n, shape=lambda t, a: 1 + (0.028 * math.sin(3 * a + t * 19) if detail == 0 else 0))
        if bound and detail == 0:
            s.use("third")
            m = limb_matrix("shin_" + side)
            path = []
            for i in range(41):
                t = i / 40
                z = 0.42 + 0.42 * t
                r = ring_at(SHIN_R, z)
                a = 2 * math.pi * 3.5 * t
                path.append((m @ np.array(((r[1] + .020) * math.cos(a), r[4] + (r[2] + .020) * math.sin(a), z, 1)))[:3])
            s.sweep(path, 0.012, "leather", 4, flat=1.8, up=m[:3, 2], bind=[(B["shin_" + side], 1)])
    return s


def gown(detail, hem=0.16, female=True, slot="main", strip="linen", border="border_meander", border_slot="second", sleeves=0.34, over=True, flare=0.12, belt_z=2.34):
    """A long dress. With `over` cloth falls over the belt once more, as on a peplos."""
    s = tunic(detail, hem, female, True, sleeves, slot, strip, border, border_slot, loose=0.032, flare=flare)
    if over:
        body = FEMALE if female else MALE
        n = s.segments(26, 14, 8)
        fold = folds(0.06, 2.0)
        s.use(slot)
        a, b = ring_at(body, 2.60), ring_at(body, 2.02)
        rings = [(2.92, *[v + 0.045 for v in ring_at(body, 2.92)[1:3]], 0, -.01), (2.60, a[1] + .075, a[2] + .075, 0, -.012), (2.30, a[1] + .085, a[2] + .085, 0, 0), (2.06, b[1] + .075, b[2] + .075, 0, .02)]
        s.tube(np.eye(4), rings, strip, n, lambda z, a, p: trunk_bind(max(z, 2.12)), power=2.2, shape=lambda k, a: fold(k / 3, a), inside=True)
        if border and detail < 2:
            s.use(border_slot)
            s.tube(np.eye(4), [(2.12, b[1] + .078, b[2] + .078, 0, .02), (2.055, b[1] + .080, b[2] + .080, 0, .02)], border, n, lambda z, a, p: trunk_bind(2.12), power=2.2, shape=lambda k, a: fold(1.0 - 0.06 * (1 - k), a), inside=True)
    return s


def mantle(detail, slot="second", strip="wool", border="border_meander", border_slot="third", hem=0.75, female=False):
    """Himation or toga: one long cloth around the body and over the left shoulder."""
    s = Part(detail).use(slot)
    body = FEMALE if female else MALE
    n, k = s.segments(26, 15, 9), s.segments(8, 5, 3)
    fold = folds(0.05, 4.0)
    grid, binds = [], []
    for i in range(k + 1):
        t = i / k
        row, bind = [], []
        for j in range(n + 1):
            a = -math.pi / 2 + 0.9 - 2 * math.pi * 1.02 * j / n
            c, si = math.cos(a), math.sin(a)
            # The upper edge rises from the right hip to the left shoulder.
            rise = smooth(-0.55, 0.85, c)
            high = 2.36 + 0.78 * rise
            z = high + (hem - high) * t
            r = ring_at(body, max(min(z, 3.12), 1.92))
            out = 0.075 + 0.10 * t + (0.03 if z > 2.2 else 0.05)
            m = (abs(c) ** 2.2 + abs(si) ** 2.2) ** (-1 / 2.2) * fold(0.4 + 0.6 * t, a)
            p = vec((r[1] + out) * c * m, r[4] + (r[2] + out) * si * m, z)
            row.append(p)
            bind.append(trunk_bind(z) if z > 2.15 else skirt_bind(p, 2.1, 1.2, 0.25))
        grid.append(row)
        binds.append(bind)
    s.sheet(grid, strip, binds, thickness=0.02)
    if border and detail < 2:
        s.use(border_slot)
        low = [[p + unit(vec(p[0], p[1], 0)) * 0.008 + vec(0, 0, h) for p in grid[-1]] for h in (0.07, -0.005)]
        s.rows(low, [[s.strip(border, 2.6 * j / n, v) for j in range(n + 1)] for v in (0, 1)], [binds[-1]] * 2)
    # The end that hangs from the shoulder.
    s.use(slot)
    h = s.segments(6, 4, 2)
    fall, fb = [], []
    for i in range(h + 1):
        t = i / h
        row, bind = [], []
        for j in range(4):
            x = 0.16 + 0.24 * j / 3
            over = min(t / 0.22, 1.0)
            y = -0.20 + 0.52 * over if t < 0.22 else 0.32 + 0.05 * t + 0.03 * math.sin(j * 2.2 + t * 3)
            z = 3.13 + 0.10 * math.sin(math.pi * over) if t < 0.22 else 3.13 - 1.55 * (t - 0.22) / 0.78
            row.append(vec(x + 0.02 * math.sin(t * 5), y, z))
            bind.append(trunk_bind(min(max(z, 2.2), 3.1)))
        fall.append(row)
        fb.append(bind)
    s.sheet(fall, strip, fb, thickness=0.02)
    return s


def cape(detail, slot="player", strip="wool", border="border_waves", border_slot="second", length=1.55, wide=0.50, fur=False, pin=True):
    """Hangs from the shoulders and swings with its own two bones."""
    s = Part(detail).use(slot)
    n, k = s.segments(16, 9, 5), s.segments(10, 6, 3)
    grid, binds = [], []
    for i in range(k + 1):
        t = i / k
        row, bind = [], []
        for j in range(n + 1):
            u = j / n * 2 - 1
            spread = wide * (0.86 + 0.42 * t)
            x = u * spread
            round_back = (1 - u * u)
            y = 0.185 + 0.11 * round_back * (0.5 + 0.5 * t) + 0.07 * t - 0.16 * (1 - t) ** 2 * abs(u) ** 3
            y += (0.028 + 0.035 * t) * math.sin(u * 9.5 + 0.6 * math.sin(t * 3)) * min(t * 4, 1)
            z = 3.155 - 0.055 * abs(u) ** 2 - length * t
            row.append(vec(x, y, z))
            top = 1 - smooth(0.0, 0.16, t)
            low = smooth(0.38, 0.72, t)
            bind.append([(B["chest"], top), (B["cape_a"], (1 - top) * (1 - low)), (B["cape_b"], (1 - top) * low)])
        grid.append(row)
        binds.append(bind)
    s.sheet(grid, strip, binds, thickness=0.018)
    if border and detail < 2:
        s.use(border_slot)
        edge = [[p + vec(0, 0.010, h) for p in grid[-1]] for h in (0.085, -0.004)]
        s.rows(edge, [[s.strip(border, 1.6 * j / n, v) for j in range(n + 1)] for v in (0, 1)], [binds[-1]] * 2)
    # Cloth over the shoulders, with a pin.
    s.use("third" if fur else slot)
    m = s.segments(24, 14, 8)
    over = lambda k_, a: 1 + (0.035 * math.sin(8 * a + 1.3) * k_ / 3 if detail == 0 else 0)
    s.tube(np.eye(4), [(3.225, .150, .150, 0, .020), (3.215, .205, .185, 0, .020), (3.150, .375, .275, 0, .022), (3.03, .520, .345, 0, .016), (2.88, .585, .385, 0, .008)], "fur" if fur else strip, m,
           lambda z, a, p: [(B["chest"], 1 - 0.45 * smooth(.36, .55, abs(p[0]))), (B["arm_l" if p[0] > 0 else "arm_r"], 0.45 * smooth(.36, .55, abs(p[0])))], power=2.1, shape=over, inside=True, v=(0, .8))
    if pin and detail == 0:
        s.use("metal", bone=B["chest"])
        ball(s, vec(-0.21, -0.225, 3.08), vec(.050, .030, .050), "bronze", "chest", 5)
    return s


UP = vec(0, 0, 1)


def pteruges(s, body, z, length, count, slot="second", strip="leather", out=0.075, wide=0.9, bind=None):
    """Strips of leather below an armour."""
    r = ring_at(body, z)
    if s.detail == 2:
        s.use(slot)
        s.tube(np.eye(4), [(z, r[1] + out, r[2] + out, 0, r[4]), (z - length, r[1] + out + .05, r[2] + out + .05, 0, r[4] + .01)], strip, 8, lambda z, a, p: skirt_bind(p), inside=True, power=2.2)
        return
    count = count if s.detail == 0 else count * 2 // 3
    for i in range(count):
        a0, a1 = 2 * math.pi * (i + 0.5 - wide / 2) / count, 2 * math.pi * (i + 0.5 + wide / 2) / count
        lift = 0.012 if i % 2 else 0.0
        rows = []
        for t in (0.0, 0.5, 0.92, 1.0):
            row = []
            for a in (a0, a1):
                a = a if t < 1 else (a0 + a1) / 2 + (a - (a0 + a1) / 2) * 0.55
                c, si = math.cos(a), math.sin(a)
                m = (abs(c) ** 2.2 + abs(si) ** 2.2) ** (-1 / 2.2)
                g = out + lift + 0.095 * t
                row.append(vec((r[1] + g) * c * m, r[4] + (r[2] + g) * si * m, z - length * t))
            rows.append(row)
        s.use(slot)
        s.rows(rows, [[s.strip(strip, 0.13 * i, v), s.strip(strip, 0.13 * i + 0.10, v)] for v in (0.05, 0.5, 0.9, 1.0)], [[skirt_bind(p, 2.02, 0.95) for p in row] for row in rows], flip=True)
        if s.detail == 0:
            s.use("metal", bone=skirt_bind(rows[2][0], 2.02, 0.95))
            low = [[p + unit(vec(p[0], p[1], 0)) * 0.006 for p in row] for row in (rows[2], rows[3])]
            s.rows(low, [[s.strip("bronze", 0.13 * i, v), s.strip("bronze", 0.13 * i + 0.1, v)] for v in (0.2, 0.5)], [[skirt_bind(p, 2.02, 0.95) for p in row] for row in low], flip=True)


def cuirass(detail, kind="linothorax", slot="second", female=False, trim="player"):
    """Armour for the trunk."""
    s = Part(detail)
    body = FEMALE if female else MALE
    n = s.segments(26, 14, 8)
    strip = {"linothorax": "quilt", "muscle": "bronze", "mail": "mail", "scales": "scales", "lamellar": "lamellar", "leather": "leather", "quilt": "quilt", "disc": "leather"}[kind]
    metal = kind in ("muscle", "mail", "scales")
    out = {"muscle": 0.066, "mail": 0.050, "linothorax": 0.062, "lamellar": 0.065}.get(kind, 0.055)
    low = {"mail": 1.72, "scales": 1.80, "lamellar": 1.78, "quilt": 1.80}.get(kind, 2.10)
    s.use("metal" if metal else slot)
    rings = [r for r in grown(body, out) if 2.16 <= r[0] <= 3.10]
    def shape(k, a):
        if detail or kind != "muscle":
            return 1.0
        z = rings[k][0]
        front, side = max(0.0, -math.sin(a)), abs(math.cos(a))
        line = math.exp(-(math.cos(a) / 0.10) ** 2)
        pecs = 0.085 * smooth(2.60, 2.80, z) * (1 - smooth(2.92, 3.02, z)) * front * (1 - 0.8 * line)
        abs_ = 0.030 * (1 - smooth(2.55, 2.68, z)) * front * (1 - 1.7 * line) * (0.6 + 0.4 * math.cos((z - 2.2) * 40))
        spine = -0.05 * line * max(0.0, math.sin(a))
        return 1 + pecs + abs_ + spine
    s.tube(np.eye(4), rings, strip, n, lambda z, a, p: trunk_bind(max(min(z, 2.95), 2.14)), v=(1, 0), power=2.35, shape=shape)
    top = rings[-1]
    s.tube(np.eye(4), [(top[0], top[1], top[2], 0, top[4]), (3.155, .28, .185, 0, .03), (3.17, .22, .165, 0, .03)], strip, n, lambda *_: [(B["chest"], 1)], v=(.2, 0), power=2.3)
    bottom = rings[0]
    if low < 2.1:
        k = s.segments(4, 3, 2)
        rows = [(bottom[0] + (low - bottom[0]) * i / k, bottom[1] + 0.045 * smooth(0, .5, i / k) + .075 * i / k, bottom[2] + 0.050 * smooth(0, .5, i / k) + .080 * i / k, 0, bottom[4] + .01 * i / k) for i in range(k + 1)]
        s.tube(np.eye(4), rows, strip, n, lambda z, a, p: skirt_bind(p, 2.05, 1.0), power=2.25, inside=True, shape=lambda k_, a: 1 + (0.015 * math.sin(8 * a) * k_ / k if detail == 0 else 0))
    elif kind in ("linothorax", "muscle", "leather", "disc"):
        if detail < 2:
            s.use("metal" if kind == "muscle" else trim)
            s.tube(np.eye(4), [(2.10, bottom[1] + .012, bottom[2] + .012, 0, bottom[4]), (2.17, bottom[1] + .012, bottom[2] + .012, 0, bottom[4])], "bronze" if kind == "muscle" else "border_meander", n, lambda *_: trunk_bind(2.14), power=2.35, v=(1, 0))
        pteruges(s, body, 2.12, 0.38, 18, slot if kind == "linothorax" else "second")
        if detail == 0:
            pteruges(s, body, 2.13, 0.24, 18, slot if kind == "linothorax" else "second", out=0.100)
    # Pieces over the shoulders, tied to the chest.
    if kind in ("linothorax", "mail", "leather", "lamellar", "scales") and detail < 2:
        for x in (-1, 1):
            grid, binds = [], []
            for i in range(7):
                t = i / 6
                ang = math.pi * (0.86 - 0.96 * t)
                row = []
                for w in (-1, 0, 1):
                    row.append(vec(x * (0.235 + 0.085 * w * (1 - 0.35 * t)), 0.045 + 0.245 * math.cos(ang), 2.93 + 0.262 * max(math.sin(ang), -0.15) - (0.10 * (t - 0.85) / 0.15 if t > 0.85 else 0) + 0.012 * (1 - w * w)))
                grid.append(row)
                binds.append([[(B["chest"], 1)]] * 3)
            s.use("metal" if metal else slot)
            s.rows(grid, [[s.strip(strip, 0.18 * j / 2, i / 6) for j in range(3)] for i in range(7)], binds, flip=x < 0)
            if detail == 0:
                s.use("metal", bone=B["chest"])
                ball(s, vec(x * 0.20, -0.262, 2.80), vec(.030, .018, .030), "bronze", "chest", 4)
    if kind == "linothorax" and detail == 0:
        s.use(trim)
        r = ring_at(grown(body, out), 2.55)
        s.tube(np.eye(4), [(2.52, r[1] + .006, r[2] + .006, 0, r[4]), (2.60, r[1] + .018, r[2] + .010, 0, r[4])], "border_meander", n, lambda *_: trunk_bind(2.56), v=(1, 0), power=2.35)
    if kind == "disc":
        s.use("metal", bone=B["chest"])
        for y in (-1, 1):
            m = place(turn(x=90), vec(0, y * 0.27 - 0.005, 2.78)) if y < 0 else place(turn(x=-90), vec(0, 0.262, 2.78))
            s.tube(m, [(0, .17, .17), (.025, .165, .165), (.03, .12, .12), (.05, .07, .07), (.055, .004, .004)], "bronze", s.segments(16, 10, 6))
        s.use("third")
        for x in (-1, 1):
            s.sweep([vec(x * .10, -.27, 2.90), vec(x * .20, -.17, 3.13), vec(x * .22, .05, 3.20), vec(x * .20, .2, 3.10), vec(x * .10, .275, 2.90)], .022, "leather", 4, flat=2.0, bind=[(B["chest"], 1)])
    if kind in ("mail", "scales", "lamellar", "quilt") or kind == "leather":
        belt_at(s, grown(body, out - 0.02), 2.31)
    return s


def shoulder_guards(detail, slot="metal", strip="lamellar", length=0.42, wide=0.055):
    """Plates or scales around the upper arms, as on Persian, Han and Seleucid armour."""
    s = Part(detail)
    for side in "rl":
        s.use(slot)
        s.tube(limb_matrix("arm_" + side), [(z, x + wide + 0.02 * z + 0.02 * smooth(0.05, -0.06, z), y + wide + 0.02 * z + 0.02 * smooth(0.05, -0.06, z)) for z, x, y in ARM if z <= length], strip, s.segments(14, 9, 5), limb_bind("arm_" + side, "fore_" + side, UPPER_ARM, 0.12, "chest", 0.14), cap=(True, False))
    return s


def tube_on_shin(detail, kind="greaves", slot="metal"):
    s = Part(detail)
    for side in "rl":
        s.use(slot)
        strip = {"greaves": "bronze", "iron": "iron", "wraps": "linen", "leather": "leather", "fur": "fur"}[kind]
        rings = [(-.10, .118, .130, 0, -.012), (-.02, .120, .134, 0, -.014)] + [(z, x + .020, y + .022, dx, dy) for z, x, y, dx, dy in SHIN_R if 0.05 < z < 0.8]
        if kind in ("wraps", "fur"):
            rings = [r for r in rings if r[0] > 0.08]
        bend = (lambda k, a: 1 + (0.05 * math.exp(-((a - 3 * math.pi / 2) / 0.25) ** 2) if kind in ("greaves", "iron") else 0.02 * math.sin(k * 3.1 + a)))
        s.tube(limb_matrix("shin_" + side), rings, strip, s.segments(14, 9, 5), lambda *_: [(B["shin_" + side], 1)], shape=bend if detail == 0 else None)
    return s


def bracers(detail, slot="third", strip="leather"):
    s = Part(detail)
    for side in "rl":
        s.use(slot)
        s.tube(limb_matrix("fore_" + side), [(.24, .108, .104), (.26, .116, .110), (.44, .092, .086), (.54, .080, .074), (.56, .072, .066)], strip, s.segments(12, 8, 5), lambda *_: [(B["fore_" + side], 1)])
    return s


def bangles(detail, slot="metal"):
    """Torc and arm rings of the Celts and Kushites."""
    s = Part(detail).use(slot)
    n = s.segments(16, 9, 5)
    s.sweep([vec(.165 * math.cos(a), .015 + .155 * math.sin(a), 3.17 - 0.035 * max(0, -math.sin(a))) for a in np.linspace(-math.pi / 2 + .25, 3 * math.pi / 2 - .25, n)], [.026] + [.018] * (n - 2) + [.026], "bronze", s.segments(6, 4, 3), up=UP, bind=[(B["chest"], .6), (B["neck"], .4)])
    if detail < 2:
        for side in "rl":
            m = limb_matrix("arm_" + side)
            s.sweep([(m @ np.array((.142 * math.cos(a), .142 * math.sin(a), .30 + .02 * math.sin(2 * a), 1)))[:3] for a in np.linspace(0, 2 * math.pi, n)], .016, "bronze", 4, up=m[:3, 2], bind=[(B["arm_" + side], 1)], caps=False)
    return s


def sash(detail, slot="player", strip="wool"):
    """Cloth across the chest, from the left shoulder to the right hip."""
    s = Part(detail).use(slot)
    n = s.segments(24, 14, 8)
    grid, binds = [[], []], [[], []]
    for j in range(n + 1):
        a = 2 * math.pi * j / n
        c, si = math.cos(a), math.sin(a)
        z = 2.66 + 0.50 * c
        r = ring_at(MALE, min(z, 3.10))
        for e, w in enumerate((-0.075, 0.075)):
            g = 0.085
            p = vec((r[1] + g) * c, r[4] + (r[2] + g) * si, z + w + (0.05 if c > 0.8 else 0))
            grid[e].append(p)
            binds[e].append(trunk_bind(min(max(z, 2.2), 3.05)))
    s.rows(grid, [[s.strip(strip, 2.4 * j / n, v) for j in range(n + 1)] for v in (0.3, 0.7)], binds)
    return s


def apron(detail, slot="main", strip="linen", border="border_stripes", border_slot="second", hem=1.35, length_back=True):
    """Loincloth or kilt around the hips; the chest stays bare."""
    s = Part(detail).use(slot)
    n, k = s.segments(26, 14, 8), s.segments(6, 4, 2)
    fold = folds(0.06, 1.0)
    rings = []
    for i in range(k + 1):
        t = i / k
        z = 2.30 + (hem - 2.30) * t
        r = ring_at(MALE, max(z, 1.92))
        rings.append((z, r[1] + .025 + .09 * t, r[2] + .025 + .085 * t, 0, r[4]))
    s.tube(np.eye(4), rings, strip, n, lambda z, a, p: skirt_bind(p), power=2.2, shape=lambda j, a: fold(j / k, a), inside=True)
    if border and detail < 2:
        s.use(border_slot)
        low = rings[-1]
        s.tube(np.eye(4), [(hem + .075, low[1] - .003, low[2] - .003, 0, low[4]), (hem - .004, low[1] + .006, low[2] + .006, 0, low[4])], border, n, lambda z, a, p: skirt_bind(p), power=2.2, shape=lambda j, a: fold(0.93 + 0.07 * j, a), inside=True)
        # Cloth hanging down in the middle.
        r = ring_at(MALE, 2.2)
        grid = [[vec(x * (0.075 + 0.03 * t), r[4] - r[2] - 0.075 - 0.085 * t, 2.28 - (2.28 - hem + 0.06) * t) for x in (-1, 0, 1)] for t in (0, 0.33, 0.66, 1)]
        s.use("player")
        s.sheet(grid, strip, [[skirt_bind(p) for p in row] for row in grid])
    belt_at(s, MALE, 2.29)
    return s
