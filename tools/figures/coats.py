"""Colours of animals: every point of the skin gets its colour from where it lies on the body."""
import math

import numpy as np


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _hash(x, y, z, seed):
    n = (x.astype(np.int64) * 374761393 + y.astype(np.int64) * 668265263 + z.astype(np.int64) * 2147483647 + seed * 1274126177) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65535.0


def noise(p, size, seed=0):
    """Soft noise between 0 and 1; `size` is the length of a wave, one number or one for every axis."""
    q = p / np.asarray(size, float)
    i = np.floor(q)
    f = q - i
    f = f * f * (3 - 2 * f)
    i = i.astype(np.int64)
    out = 0.0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
                out = out + w * _hash(i[:, 0] + a, i[:, 1] + b, i[:, 2] + c, seed)
    return out


def cloudy(p, size, seed=0, octaves=3):
    out, total, k = 0.0, 0.0, 1.0
    for o in range(octaves):
        out = out + k * noise(p, np.asarray(size, float) / 2 ** o, seed + o * 17)
        total += k
        k *= 0.5
    return out / total


def _unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


def eye_pictures(names, size):
    """Four rows of four eyes; the middle of each is what looks out between the lids."""
    kinds = {   # iris, its edge, kind of pupil, its size
        "brown": ((.20, .105, .045), (.05, .028, .018), "bar", .36), "goat": ((.66, .50, .20), (.24, .15, .06), "bar", .30), "lion": ((.74, .50, .15), (.28, .15, .05), "round", .20), "tiger": ((.76, .68, .26), (.30, .24, .08), "round", .20),
        "wolf": ((.80, .60, .22), (.24, .14, .05), "round", .20), "dog": ((.36, .19, .07), (.09, .045, .02), "round", .26), "bear": ((.20, .105, .045), (.05, .03, .02), "round", .30), "pig": ((.36, .25, .16), (.12, .08, .06), "round", .24),
        "elephant": ((.44, .26, .10), (.13, .07, .04), "round", .20), "crocodile": ((.76, .68, .20), (.30, .27, .08), "slit", .62), "hen": ((.86, .46, .09), (.32, .12, .04), "round", .30), "gull": ((.88, .76, .32), (.42, .28, .10), "round", .26),
        "fish": ((.80, .77, .62), (.36, .36, .34), "round", .44), "shark": ((.055, .055, .06), (.02, .02, .022), "round", .4), "rabbit": ((.16, .085, .045), (.04, .022, .016), "round", .5), "hippo": ((.30, .17, .08), (.09, .055, .035), "round", .28)}
    n = size // 4
    colour, normal = np.zeros((size, size, 4), np.float32), np.zeros((size, size, 4), np.float32)
    normal[..., :2], normal[..., 2] = .5, .06
    y, x = np.meshgrid((np.arange(n) + .5) / n * 2 - 1, (np.arange(n) + .5) / n * 2 - 1, indexing="ij")
    r, a = np.sqrt(x * x + y * y), np.arctan2(y, x)
    for i, name in enumerate(names):
        iris, rim, kind, wide = kinds[name]
        threads = .80 + .34 * _hash((a * 26).astype(np.int64), np.zeros_like(a), np.zeros_like(a), 7 + i) * smooth(.1, .5, r)
        c = np.array(iris) * threads[..., None] * (1.16 - .30 * smooth(-.5, .5, -y))[..., None]
        c = c + (np.array(rim) - c) * smooth(.52, .72, r)[..., None]
        white = np.array((.50, .43, .37)) if name not in ("shark", "fish", "hen", "gull") else np.array(rim)
        c = c + (white - c) * smooth(.80, .92, r)[..., None]
        if kind == "bar":
            pupil = 1 - smooth(.86, 1.10, np.sqrt((x / (wide * 1.35)) ** 2 + (y / (wide * .52)) ** 2))
        elif kind == "slit":
            pupil = 1 - smooth(.80, 1.10, np.abs(x) / .085 + (np.abs(y) / wide) ** 2)
        else:
            pupil = 1 - smooth(.88, 1.08, r / wide)
        c = c * (1 - pupil[..., None]) + np.array((.012, .010, .012)) * pupil[..., None]
        c = c * (1 - .72 * smooth(.10, .56, -y))[..., None]                                       # shadow of the lid
        for px, py, pr, k in ((.20, -.30, .150, .92), (-.22, .26, .07, .30)):                         # light of the sky
            c = c + (np.array((.96, .98, 1.0)) - c) * (k * (1 - smooth(.6, 1.1, np.sqrt((x - px) ** 2 + (y - py) ** 2) / pr)))[..., None]
        row, column = i // 4, i % 4
        colour[row * n:(row + 1) * n, column * n:(column + 1) * n, :3] = np.clip(c, 0, 1)
    return np.round(colour * 255).astype(np.uint8), np.round(normal * 255).astype(np.uint8)


class Skin:
    """What a coat may ask: `p` in metres (x, forward, up), the normal `n`, and how near every bone is."""

    def __init__(self, beast, points, normals, near):
        self.b, self.p, self.n = beast, points * (1, -1, 1), normals * (1, -1, 1)
        self.near = near
        x, y, z = self.p.T
        self.x, self.y, self.z = np.abs(x), y, z
        self.legs = sum(near(f"{leg}_{part}") for leg in ("fr", "fl", "hr", "hl") for part in ("fore", "cannon", "hoof"))
        self.low = sum(near(f"{leg}_{part}") for leg in ("fr", "fl", "hr", "hl") for part in ("cannon", "hoof"))
        self.hooves = sum(near(f"{leg}_hoof") for leg in ("fr", "fl", "hr", "hl"))
        self.head = near("head") + near("jaw")
        self.neck = near("neck_a") + near("neck_b")
        self.tail = near("tail_a") + near("tail_b") + near("tail_c")
        self.trunk = near("trunk_a") + near("trunk_b") + near("trunk_c")
        self.belly = smooth(0.25, 0.85, -self.n[:, 2]) * (1 - np.clip(self.legs, 0, 1))
        self.back = smooth(0.35, 0.95, self.n[:, 2])
        self.colour = np.full((len(points), 3), 0.72)
        self.tinted = np.ones(len(points))
        self.rough = np.full(len(points), 0.78)
        self.height = np.zeros(len(points))
        self.size = max(beast.joints["body"][2], 1.2 * max(r[2] for r in beast.body))

    def to(self, share, colour, tinted=None, rough=None):
        """Paint over with a colour; `tinted` says whether the recipe may still change it."""
        share = np.clip(share, 0, 1)
        self.colour += (np.asarray(colour, float) - self.colour) * share[:, None]
        if tinted is not None:
            self.tinted += (tinted - self.tinted) * share
        if rough is not None:
            self.rough += (rough - self.rough) * share

    def dim(self, share, by):
        self.colour *= (1 - np.clip(share, 0, 1) * (1 - by))[:, None]

    def flow(self):
        """The way in which the hair lies: backwards from the nose, along the trunk, down the legs."""
        if hasattr(self, "_flow"):
            return self._flow
        b = self.b
        back = lambda rows: _unit(np.array((0, rows[0][0] - rows[-1][0], rows[0][1] - rows[-1][1])))
        head, throat = back(b.head), back(b.neck)
        tail = -back(b.tail)
        torso = 1 - np.clip(self.legs + self.neck + self.head + self.tail + self.trunk, 0, 1)
        way = torso[:, None] * np.array((0, -1, -.22)) + self.legs[:, None] * np.array((0, -.10, -1)) + self.neck[:, None] * (throat + (0, 0, -.25)) + self.head[:, None] * head + self.tail[:, None] * tail + self.trunk[:, None] * np.array((0, 0, -1.0))
        # On the breast it runs down, under the belly backwards.
        front = np.clip(self.n[:, 1], 0, 1) * (1 - np.clip(self.head, 0, 1))
        way = way * (1 - front * .8)[:, None] + front[:, None] * np.array((0, 0, -.8))
        for i in range(3):
            way[:, i] += (cloudy(self.p, self.size * .22, 150 + i, 2) - .5) * .55
        way -= self.n * (way * self.n).sum(axis=1)[:, None]
        self._flow = way / np.maximum(np.linalg.norm(way, axis=1), 1e-6)[:, None]
        return self._flow

    def strands(self, long, thin, seed=5):
        """Values from 0 to 1 that hardly change along the hair and quickly across it."""
        way = self.flow()
        out = 0.0
        steps = int(np.clip(math.ceil(long / (thin * .62)), 9, 30))       # closer than the hairs are thick, or ripples would run across the coat
        for i in range(steps):
            out = out + noise(self.p + way * (long * ((i + .5) / steps - .5)), thin, seed)
        out = (out - out.mean()) / max(out.std(), 1e-6)
        return np.clip(.5 + out * .23, 0, 1)

    def hairs(self, long, thin, strength, seed=5, depth=1.0):
        """Hairs and locks that follow the way in which they lie."""
        t = self.texel
        fine = self.strands(max(long, 9 * t), max(thin * .8, 1.25 * t), seed)
        locks = self.strands(max(long * 2.2, 26 * t), max(thin * 3.0, 4.2 * t), seed + 40)
        h = fine * .55 + locks * .45
        self.colour *= (1 + (h - .5) * strength * 1.5)[:, None]
        self.height += ((fine - .5) * .55 + (locks - .5) * 1.7) * depth * min(1.0, strength * 2.6)

    def head_at(self):
        """Shares along and above the line of the head."""
        if not hasattr(self, "_at"):
            self._at = self.line.of(self.y, self.z)
        return self._at

    def eyes(self, iris=None, lid=(.075, .055, .048), rim=1.0):
        """Dark skin around the eyeballs; from afar it stands for the whole eye."""
        for centre, r, look, along, _ in self.eyes_at:
            q = np.column_stack((self.x, self.y, self.z)) - centre
            out = q @ look
            up = np.cross(look, along)
            a, u = q @ along / (r * 1.45), q @ up / (r * 1.02)
            d = np.sqrt(a * a + u * u)
            self.to((1 - smooth(1.0, 1.0 + .34 * rim, d)) * (out > -r), lid, 0.0, .35)

    def _marked(self, name):
        """How deep every place lies in what the sculptor marked: 1 in the middle, 0 at its edge, less outside."""
        q = np.column_stack((self.x, self.y, self.z))
        out = np.full(len(q), -9.0)
        for m in self.marks:
            if m[0] != name:
                continue
            if len(m) == 4:                 # a ball
                d = (q - m[1]) @ m[3].T / m[2]
                out = np.maximum(out, 1 - np.sqrt((d * d).sum(axis=1)))
                continue
            points, r = m[1], m[2]
            if len(points) == 1:
                points = np.vstack((points, points + 1e-5))
            for a, b in zip(points, points[1:]):
                t = np.clip((q - a) @ (b - a) / max((b - a) @ (b - a), 1e-12), 0, 1)
                out = np.maximum(out, 1 - np.linalg.norm(q - a - t[:, None] * (b - a), axis=1) / r)
        return out

    def nostrils(self, dark=(.06, .04, .04), *_):
        self.to(smooth(-.45, .15, self._marked("nostril")), dark, 0.0, .5)

    def mouth(self, line=(.05, .035, .03)):
        """A dark line between the lips."""
        self.to(smooth(-.85, -.05, self._marked("mouth")) * .92, line, 0.0, .5)

    def nose(self, colour, rough=.25):
        self.to(smooth(-.30, -.16, self._marked("nose")), colour, 0.0, rough)

    def claws(self, colour=(.12, .10, .08), rough=.35):
        self.to(smooth(-.20, .10, self._marked("claw")), colour, 0.0, rough)

    def nails(self, colour=(.80, .74, .64), rough=.45):
        self.to(smooth(-.16, -.04, self._marked("nail")) * (self.n[:, 2] < .75), colour, 0.0, rough)

    def muzzle(self, start, colour, tinted=0.6, share=1.0):
        """The front of the head, from `start` (0 = back of the head) on."""
        t = self.head_at()[0]
        self.to(smooth(start, start + .22, t) * np.clip(self.head * 1.5, 0, 1) * share, colour, tinted)
        return t

    def around_eyes(self, near=1.6, far=3.0):
        """1 around the eyes, fading out."""
        out = np.zeros(len(self.x))
        for centre, r, *_ in self.eyes_at:
            d = np.linalg.norm(np.column_stack((self.x, self.y, self.z)) - centre, axis=1) / r
            out = np.maximum(out, 1 - smooth(near, far, d))
        return out

    def toes(self, colour, tinted=0.0, rough=.4, top=None):
        """Hooves: horn with fine rings and a light crown."""
        h = (top if top is not None else self.b.hoof[1])
        edge = h * (1 + .05 * np.sin(self.y * 60))
        share = (1 - smooth(edge * .94, edge * 1.02, self.z)) * (self.hooves > .3)
        ring = np.sin(self.z / h * 42 + 3 * noise(self.p, h * .6, 8))
        shade = (.90 + .05 * ring) * (.72 + .42 * smooth(0, h, self.z))
        self.colour += (np.asarray(colour, float) * shade[:, None] - self.colour) * share[:, None]
        self.tinted += (tinted - self.tinted) * share
        self.rough += (rough - self.rough) * share
        self.height *= 1 - share
        self.height += share * ring * .015


def horse(s):
    s.hairs(.09, .005, .15, depth=.45)
    big = cloudy(s.p, .35, 3)
    s.colour *= (.90 + .22 * big)[:, None]
    # Legs grow dark towards the hooves, the belly and the inside of the thighs are lighter.
    s.dim(s.low * smooth(.46, .22, s.z / s.size), .34)
    s.to(s.belly * .45, (.86, .80, .74))
    s.colour *= (1 + .10 * s.back - .06 * smooth(.2, .8, s.neck))[:, None]
    t, u = s.head_at()
    s.dim(smooth(.74, .92, t) * np.clip(s.head * 1.5, 0, 1), .42)
    s.to(smooth(.93, 1.04, t) * np.clip(s.head * 1.5, 0, 1) * .55, (.52, .42, .40), .6)
    s.dim(s.around_eyes(1.4, 2.8), .62)
    s.rough[:] = .52
    s.toes((.24, .19, .15))
    s.nostrils((.05, .035, .035))
    s.mouth()
    s.eyes()


def base(s, colour, long=.08, thin=.006, strength=.24, tinted=1.0, clouds=.16, depth=1.0):
    """The usual fur: one colour with fine hairs and soft spots."""
    s.colour[:] = colour
    s.tinted[:] = tinted
    s.hairs(long, thin, strength, depth=depth)
    s.colour *= (1 - clouds / 2 + clouds * cloudy(s.p, s.size * .3, 3))[:, None]


def face(s, nose=None, hooves=(.20, .16, .13), iris=(.16, .08, .03), nostrils=.012, up=.010, rough=.4):
    s.nostrils(nose or (.06, .04, .04))
    s.mouth()
    if hooves is not None:
        s.toes(hooves, rough=rough)
    s.eyes(iris)


def fall(s, start, width):
    """0 behind `start` of the head, 1 in front of it; counts along the head."""
    return smooth(start, start + width, s.head_at()[0]) * np.clip(s.head * 1.5, 0, 1)


def donkey(s):
    base(s, (.62, .58, .54))
    s.to(s.belly, (.86, .83, .78), .6)
    s.to(fall(s, .62, .18), (.90, .87, .82), .3)
    s.to(s.around_eyes(1.5, 2.7), (.90, .87, .82), .3)
    s.to((1 - smooth(.010, .022, s.x)) * s.back, (.26, .22, .20), .6)
    s.to((1 - smooth(.012, .024, np.abs(s.y - .285))) * smooth(.80, 1.0, s.z) * (1 - np.clip(s.neck, 0, 1)), (.28, .24, .21), .6)
    s.dim(s.low * .8, .55)
    face(s, (.10, .08, .08))


def bands(s, value, wide, sharp=.12):
    """1 on dark stripes: `value` counts them."""
    f = np.abs((value % 1.0) - .5) * 2
    return 1 - smooth(wide - sharp, wide + sharp, f)


def zebra(s):
    base(s, (.90, .87, .82), strength=.12, clouds=.06, tinted=0.0)
    k = .115
    wave = .020 * np.sin(s.z * 17 + s.y * 5) + .03 * (cloudy(s.p, .25, 9) - .5)
    trunk = (s.y + wave) / k
    # Towards the hips the stripes bend and lie along the body.
    turned_ = smooth(-.18, -.52, s.y) * (1 - np.clip(s.low, 0, 1))
    flank = trunk * (1 - turned_ * .55) + (s.z * .9 + s.y * .35) / k * turned_ * .75
    neck = np.clip(s.neck + s.head, 0, 1)
    a, b = np.array(s.b.neck[0][:2]), np.array(s.b.neck[-1][:2])
    way = (b - a) / np.linalg.norm(b - a)
    along = ((s.y - a[0]) * way[0] + (s.z - a[1]) * way[1] + wave) / (k * .72)
    legs = np.clip(s.legs, 0, 1)
    dark = bands(s, flank, .52) * (1 - neck) * (1 - legs) + bands(s, along, .50) * np.clip(s.neck, 0, 1) + bands(s, (s.z + wave * .5) / .062, .50) * legs
    dark = dark * (1 - s.belly * .85)
    t, u = s.head_at()
    face_ = bands(s, (t * 1.0 + s.x * 2.4) / .085 + .25 * np.sin(u * 16), .48)
    dark = dark * (1 - smooth(.35, .65, s.head)) + face_ * smooth(.35, .65, s.head)
    s.to(dark, (.075, .065, .065), 0.0)
    s.to(fall(s, .80, .14), (.10, .085, .085), 0.0)
    s.to((1 - smooth(.012, .022, s.x)) * s.back, (.08, .07, .07), 0.0)
    face(s, (.03, .03, .03), (.13, .12, .12))


def camel(s):
    base(s, (.78, .74, .68), .10, .008, .30)
    s.dim(smooth(1.62, 1.95, s.z) * (np.abs(s.y + .06) < .42) * .5, .80)
    s.to(s.belly * .6, (.88, .84, .78))
    s.dim(s.around_eyes(1.3, 2.4), .62)
    s.to(smooth(.9, .4, s.z) * .25, (.90, .86, .80))
    face(s, (.10, .07, .06), (.34, .27, .21), rough=.8)


def cracks(s, size, depth, seed=21):
    """Skin with folds and cracks, as elephants have it."""
    warp = np.column_stack([noise(s.p, size * 3, seed + i) - .5 for i in range(3)]) * size * 1.6
    q = (s.p + warp) / size
    i = np.floor(q).astype(np.int64)
    first = np.full(len(q), 9.0)
    second = np.full(len(q), 9.0)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                cell = i + (a, b, c)
                h = [_hash(cell[:, 0], cell[:, 1], cell[:, 2], seed + 7 * k) for k in range(3)]
                d = np.sqrt(((cell + np.column_stack(h) - q) ** 2).sum(axis=1))
                second = np.where(d < first, first, np.minimum(second, d))
                first = np.minimum(first, d)
    lines = 1 - smooth(.02, .16, second - first)
    s.colour *= (1 - lines * depth * .28)[:, None]
    s.height -= lines * depth * 1.6
    return lines


def elephant(s):
    base(s, (.66, .63, .60), .3, .03, .10)
    s.rough[:] = .88
    cracks(s, .036, .20)
    cracks(s, .085, .10, 27)
    cracks(s, .26, .20, 31)
    t = np.clip(s.trunk, 0, 1)
    s.to(t * smooth(.9, .3, s.z) * .35 * (cloudy(s.p, .10, 4) > .45), (.86, .66, .60))
    s.to(smooth(1.0, .2, s.z) * .30 * cloudy(s.p, .5, 7), (.62, .50, .38), .5)
    s.to(s.back * .28 * cloudy(s.p, .6, 8), (.66, .54, .42), .5)
    s.to(s.around_eyes(1.2, 2.6) * .6, (.34, .30, .27), .6)
    s.nails((.84, .78, .68))
    s.mouth()
    s.eyes((.22, .13, .05), (.12, .10, .09))


def cattle(s):
    """White is where the recipe has no say, so that every herd is spotted differently in colour."""
    base(s, (.76, .74, .71), .06, .006, .22)
    q = s.p + np.column_stack([cloudy(s.p, .30, 90 + i, 2) - .5 for i in range(3)]) * .34 + s.flow() * (s.strands(.05, .007, 93) - .5)[:, None] * .035
    spots = cloudy(q * (1.0, .8, 1.0), .50, 13, 3)
    white = smooth(.530, .542, spots) * (1 - np.clip(s.head, 0, 1)) * (1 - smooth(.2, .6, np.clip(s.legs, 0, 1)))
    blaze = (1 - smooth(.030, .050, s.x)) * np.clip(s.head * 1.4, 0, 1) * smooth(.2, .7, s.n[:, 1] + s.n[:, 2])
    s.to(np.maximum(np.maximum(white, blaze), smooth(.40, .32, s.z / s.size + .10 * (cloudy(s.p, .12, 94, 2) - .5)) * .92), (.88, .85, .79), 0.0)
    s.to(fall(s, .84, .12), (.62, .46, .42), 0.0, .45)
    s.to(np.maximum(smooth(-.10, .02, s._marked("udder")), (np.abs(s.y + .50) < .10) * (s.x < .10) * (s.z < .55) * (s.legs < .3)), (.86, .62, .55), 0.0)
    face(s, (.14, .08, .08), (.20, .17, .15), nostrils=.018)


def zebu(s):
    base(s, (.80, .78, .75), .06, .006, .20)
    s.dim(smooth(1.15, 1.45, s.z) * (np.abs(s.y - .3) < .4) * .6, .55)
    s.dim(np.clip(s.head + s.neck, 0, 1) * .4, .72)
    s.to(s.belly * .6, (.92, .89, .84))
    s.to(fall(s, .80, .14), (.16, .13, .13), 0.0, .45)
    face(s, (.05, .04, .04), (.16, .14, .13), nostrils=.018)


def sanga(s):
    base(s, (.72, .69, .66), .06, .006, .24)
    q = s.p + s.flow() * (s.strands(.05, .007, 95) - .5)[:, None] * .03
    s.to(smooth(.545, .565, cloudy(q, .20, 41, 3)) * .92 * smooth(1.35, .75, s.z), (.90, .86, .78), 0.0)
    s.to(s.belly * .9 * smooth(.40, .50, cloudy(q, .2, 42, 3)), (.92, .88, .81), 0.0)
    s.to(fall(s, .84, .12), (.40, .28, .26), 0.0, .45)
    face(s, (.08, .05, .05), (.18, .15, .13), nostrils=.018)


def muskox(s):
    base(s, (.42, .33, .26), .26, .016, .60, clouds=.30)
    s.to(s.back * smooth(-.35, .1, .15 - np.abs(s.y + .1)) * .7, (.72, .60, .46), .5)
    s.to(s.low, (.70, .62, .52), .5)
    s.to(fall(s, .62, .20) * .8, (.62, .56, .50), .5)
    face(s, (.10, .08, .07), (.16, .14, .13), nostrils=.016)


def wildebeest(s):
    base(s, (.56, .52, .50), .06, .006, .20)
    s.to(bands(s, (s.y + .02 * np.sin(s.z * 14)) / .085, .30) * smooth(-.15, .25, s.y) * (1 - np.clip(s.legs + s.head, 0, 1)) * .75, (.24, .21, .20), .5)
    s.to(np.clip(s.head * 1.3, 0, 1) * .92, (.15, .13, .13), .3)
    s.dim(s.low * .3, .7)
    face(s, (.03, .03, .03), (.14, .12, .12), nostrils=.016)


def deer(s):
    base(s, (.58, .41, .28), .05, .0045, .26, tinted=.3)
    s.to(np.maximum(s.belly, (1 - smooth(.055, .095, np.sqrt(s.x ** 2 + (s.z - .90) ** 2 * .6))) * (s.y < -.48)), (.90, .84, .74), 0.0)
    s.to((1 - smooth(.008, .020, s.x)) * s.back * .7, (.34, .22, .14), .3)
    s.to(smooth(.55, .15, s.z) * np.clip(s.legs, 0, 1) * .45, (.40, .29, .20), .3)
    s.to(fall(s, .45, .3) * (s.n[:, 2] < -.2), (.90, .85, .77), 0.0)
    s.to(fall(s, .93, .05), (.08, .06, .06), 0.0, .3)
    face(s, (.03, .02, .02), (.12, .10, .09), nostrils=.009, up=.006)


def gazelle(s):
    base(s, (.78, .56, .34), .04, .0035, .20, tinted=.2)
    top = s.b.body[3][1]
    s.to(smooth(top - .010, top - .035, s.z) * (1 - np.clip(s.legs + s.neck + s.head, 0, 1)), (.93, .89, .82), 0.0)
    line = top + .016 + .020 * np.sin((s.y + .3) * 5)
    s.to((1 - smooth(.012, .030, np.abs(s.z - line))) * smooth(-.34, -.22, s.y) * smooth(.26, .16, s.y) * (1 - np.clip(s.legs + s.neck, 0, 1)), (.24, .15, .10), 0.0)
    s.to((s.y < -.33) * (s.x < .06) * (1 - s.back), (.94, .90, .84), 0.0)
    s.to(fall(s, .3, .3) * (s.n[:, 2] < 0), (.93, .89, .82), 0.0)
    s.to((1 - smooth(.006, .012, np.abs(s.x - .024))) * fall(s, .15, .2) * (s.n[:, 2] > -.3), (.22, .14, .10), 0.0)
    face(s, (.03, .02, .02), (.12, .10, .09), nostrils=.007, up=.005)


def goat(s):
    base(s, (.78, .75, .71), .10, .006, .36)
    s.to(smooth(.53, .60, cloudy(s.p, .34, 15, 2)), (.90, .87, .81), 0.0)
    s.dim((1 - smooth(.012, .026, s.x)) * s.back * .7, .45)
    s.dim(s.low * .6, .55)
    s.to((1 - smooth(.012, .024, np.abs(s.x - .036))) * np.clip(s.head * 1.4, 0, 1) * smooth(.0, .5, s.n[:, 1] + s.n[:, 2]), (.90, .87, .80), 0.0)
    face(s, (.10, .06, .06), (.22, .18, .15), (.55, .42, .14), nostrils=.008, up=.006)


def sheep(s):
    wool = smooth(.32, .40, s.z / s.size) * (1 - np.clip(s.head * 1.2, 0, 1)) * (1 - np.clip(s.low, 0, 1))
    s.colour[:] = (.80, .75, .66)
    curls = noise(s.p, .030, 11) * .6 + noise(s.p, .014, 12) * .4
    s.colour *= (.70 + .46 * curls * wool + .30 * (1 - wool))[:, None]
    s.height += curls * wool * 3.0
    s.to(smooth(.44, .30, s.z) * wool * .4, (.52, .44, .34), .5)
    s.to(1 - wool, (.30, .24, .20), .6)
    s.rough[:] = .95
    face(s, (.06, .05, .05), (.14, .12, .11), (.50, .38, .14), nostrils=.008, up=.006)


def pig(s):
    base(s, (.86, .70, .63), .03, .003, .10, tinted=.8, clouds=.10)
    s.rough[:] = .55
    s.to(smooth(.42, .10, s.z) * .35 * cloudy(s.p, .2, 5), (.45, .33, .24), .3)
    s.to(smooth(.60, .66, cloudy(s.p, .42, 19, 2)) * .85, (.26, .21, .20), .2)
    s.to(fall(s, .93, .05), (.86, .58, .54), .5, .35)
    face(s, (.22, .10, .09), (.36, .28, .23), nostrils=.012, up=.006)


def boar(s):
    base(s, (.40, .32, .26), .09, .006, .62, tinted=.4, clouds=.25)
    s.dim(s.back * (1 - smooth(.02, .08, s.x)), .55)
    s.to(fall(s, .35, .3) * .5, (.60, .50, .40), .4)
    s.dim(s.low * .7, .5)
    s.to(fall(s, .93, .05), (.24, .17, .16), 0.0, .35)
    face(s, (.05, .03, .03), (.12, .10, .09), nostrils=.012, up=.006)


def cat(s, main, light, tinted=.3):
    base(s, main, .05, .005, .15, tinted=tinted, depth=.7)
    t, u = s.head_at()
    h = np.clip(s.head * 1.5, 0, 1)
    s.to(np.maximum(s.belly, np.clip(s.low, 0, 1) * (s.n[:, 1] < .1) * .4), light, 0.0)
    s.to(h * smooth(-.24, -.36, u) * smooth(.30, .50, t), light, 0.0)                         # chin and lower cheeks
    pads = h * smooth(.70, .80, t) * smooth(-.15, -.21, u) * smooth(.035, .055, s.x / s.line.L)
    s.to(pads, tuple(min(v * 1.06, .95) for v in light), 0.0)
    s.to(s.around_eyes(1.3, 2.6) * (u < -.115), light, 0.0)
    s.to(s.around_eyes(1.2, 2.8) * (u > -.10) * .7, light, 0.0)
    dots = (np.sin((t - u * .3) * 95) > .35) * (np.sin(u * 105) > .45) * pads
    s.to(dots * .75, (.16, .10, .08), 0.0)
    line = (1 - smooth(.008, .020, np.abs(s.x / s.line.L - .155 + (t - .60) * .10))) * smooth(.60, .66, t) * smooth(.84, .74, t) * h * (u > -.24) * (u < -.09)
    s.to(line * .55, (.20, .13, .09), 0.0)                                                      # dark line from the eye to the nose
    s.nose((.36, .21, .185), .4)
    s.nostrils((.09, .04, .04))
    s.mouth((.10, .06, .05))
    s.claws((.80, .74, .62))


def mane_share(s):
    """Where the long hair of a male lion grows: everywhere around the face, over the shoulders and down the breast."""
    t, u = s.head_at()
    a, c = np.array(s.b.neck[0][:2]), np.array(s.b.neck[-1][:2])
    along = ((s.y - a[0]) * (c - a)[0] + (s.z - a[1]) * (c - a)[1]) / ((c - a) @ (c - a))
    rough = cloudy(s.p, .09, 44) - .5
    behind = smooth(-.34, -.14, along + .14 * rough) * (1 - np.clip(s.low * 1.4, 0, 1)) * (1 - smooth(.35, .75, np.clip(s.legs, 0, 1)))
    face = 1 - smooth(.92, 1.22, np.sqrt((s.x / s.line.L / .37) ** 2 + ((u + .20) / (.24 + .06 * smooth(.45, .8, t))) ** 2) + .25 * rough)
    return behind * (1 - face * smooth(.12, .27, t + .10 * rough))


def lion(s):
    cat(s, (.70, .54, .36), (.88, .80, .67))
    if s.b.name == "lion":
        hair = mane_share(s)
        t = s.head_at()[0]
        near = smooth(-.55, .10, t)          # golden around the face, dark on breast and shoulders
        s.height *= 1 - hair
        locks = s.strands(.16, .011, 61)
        tone = np.array((.30, .17, .09)) + (np.array((.62, .42, .22)) - np.array((.30, .17, .09))) * near[:, None]
        s.colour += (tone * (.55 + .95 * locks)[:, None] - s.colour) * hair[:, None]
        s.tinted *= 1 - hair * .6
        s.height += hair * (locks - .5) * 3.2
    s.eyes()


def tiger_stripes(s, gap=.098):
    """Every stripe has its own bow, length and thickness, many are split in the middle; they taper to both ends."""
    out = np.zeros(len(s.y))
    v = np.clip((s.z - .50) / .46, 0, 1)                     # 0 at the belly, 1 on the back
    side = (s.p[:, 0] > 0) * 1.0                             # both sides differ
    slant = .10 * (v - .5) ** 2 - .05 * v
    fine = .020 * (cloudy(s.p, .10, 23) - .5)
    row = (s.y + slant) / gap
    for shift in (-1, 0, 1):
        i = np.floor(row) + shift
        r = [_hash(i, side, i * 0, 300 + k) for k in range(7)]
        at = (i + .5 + .34 * (r[0] - .5)) * gap
        low, high = .02 + .34 * r[1] ** 1.5, 1.06 - .16 * r[2] ** 2
        middle = np.clip((v - low) / np.maximum(high - low, .2), 0, 1)
        body = np.sin(math.pi * np.clip(middle * .86 + .10, 0, 1)) ** .55 * (v > low) * (v < high + .1)
        wave = .016 * np.sin(v * (5 + 5 * r[3]) + 6.28 * r[4])
        d = s.y + slant + fine + wave - at
        half = gap * (.13 + .09 * r[5]) * body
        split = (r[6] > .55) * gap * .20 * np.sin(math.pi * np.clip((middle - .25) / .5, 0, 1)) ** 2
        d = np.where(split > 0, np.abs(np.abs(d) - split), np.abs(d))
        half = half * np.where(split > 0, 1 - .45 * np.clip(split / (gap * .20), 0, 1), 1)
        out = np.maximum(out, (1 - smooth(half * .8, half * 1.15 + .001, d)) * (half > .001))
    return out


def tiger(s):
    cat(s, (.76, .47, .24), (.90, .86, .78))
    wander = .035 * np.sin(s.z * 13 + s.y * 4) + .05 * (cloudy(s.p, .12, 23) - .5)
    body = tiger_stripes(s)
    legs = bands(s, (s.z + wander * .5) / .085, .26, .10)
    tail = bands(s, (s.y - s.z) / .075, .40, .10)
    l, t, h = np.clip(s.legs, 0, 1), np.clip(s.tail, 0, 1), np.clip(s.head, 0, 1)
    dark = body * (1 - l) * (1 - t) * (1 - h) + legs * l * (s.z > .16) + tail * t
    t_, u_ = s.head_at()
    q = s.x / s.line.L
    ring = np.sqrt((t_ - .80) ** 2 + (u_ + .22) ** 2 * .7 + (q * .75) ** 2)
    dark = np.maximum(dark, bands(s, ring / .105 + .12 * np.sin(q * 30), .30, .1) * h * smooth(.34, .40, ring) * (1 - s.around_eyes(1.2, 1.9)))
    s.to(dark * (.35 + .65 * (1 - s.belly)) * (1 - smooth(-.30, -.16, s._marked("nose"))), (.08, .06, .05), 0.0)
    s.eyes((.68, .55, .16))


def bear(s):
    base(s, (.78, .74, .70), .12, .009, .46, clouds=.24)
    s.dim(np.clip(s.low, 0, 1) * .5, .62)
    s.to(fall(s, .55, .25) * .5, (.86, .80, .72))
    s.dim(s.around_eyes(1.3, 3.0), .6)
    s.nose((.055, .045, .045))
    s.nostrils((.02, .015, .015))
    s.claws((.16, .12, .09))
    s.mouth()
    s.eyes((.12, .06, .03))


def dog_face(s, iris=(.32, .18, .06)):
    s.nose((.045, .038, .038))
    s.nostrils((.015, .012, .012))
    s.mouth()
    s.claws((.10, .08, .07))
    s.eyes(iris)


def mastiff(s):
    base(s, (.80, .62, .42), .035, .004, .16, tinted=.7)
    s.to(fall(s, .30, .22), (.14, .11, .10), 0.0)
    s.to(s.belly * .6, (.88, .76, .60), .4)
    s.dim(s.around_eyes(1.3, 2.6), .45)
    dog_face(s)


def wolfhound(s):
    base(s, (.60, .57, .54), .10, .007, .56, tinted=.7, clouds=.25)
    s.to(s.belly * .5 + fall(s, .4, .3) * .4, (.78, .74, .68), .5)
    dog_face(s)


def dog(s):
    mastiff(s)


def wolf(s):
    base(s, (.68, .60, .52), .09, .006, .40, tinted=.8, clouds=.25)
    t, u = s.head_at()
    h = np.clip(s.head * 1.5, 0, 1)
    s.dim(s.back * .7 * smooth(.30, .62, cloudy(s.p, .16, 6)), .42)
    s.to(np.maximum(s.belly * .8, np.clip(s.legs, 0, 1) * .5), (.86, .81, .74), .5)
    s.dim(h * smooth(-.16, -.02, u) * smooth(.60, .30, t) * .8, .55)                                 # dark forehead
    s.to(h * smooth(-.15, -.27, u) * smooth(.02, .30, t), (.92, .89, .84), .2)                          # light cheeks and throat
    s.to(np.clip(s.neck, 0, 1) * smooth(.1, -.5, s.n[:, 2]) * .7, (.90, .86, .80), .3)
    s.to(s.around_eyes(1.2, 2.3) * (u > -.07), (.90, .87, .81), .2)
    s.dim(h * smooth(.055, .02, s.x / s.line.L) * smooth(.40, .55, t) * .7, .55)                        # bridge of the nose
    s.dim(np.clip(s.tail, 0, 1) * smooth(.45, .34, s.z / 1.0) * .8, .35)
    dog_face(s)


def fox(s):
    base(s, (.70, .41, .24), .06, .004, .26, tinted=.85)
    t, u = s.head_at()
    h = np.clip(s.head * 1.5, 0, 1)
    s.to(np.maximum(s.belly, h * smooth(-.17, -.25, u) * smooth(.05, .30, t)), (.95, .92, .87), 0.0)
    s.to(np.clip(s.neck, 0, 1) * smooth(-.1, -.5, s.n[:, 2]) * .95, (.95, .92, .87), 0.0)
    s.to(s.low * .95, (.09, .07, .06), .3)
    s.to(np.clip(s.tail, 0, 1) * smooth(.205, .165, s.z), (.95, .92, .87), 0.0)
    s.to(h * smooth(.62, .74, t) * smooth(.095, .07, s.x / s.line.L) * smooth(-.24, -.17, u) * (1 - smooth(.07, .03, s.x / s.line.L)) * .5, (.24, .14, .10), .2)
    dog_face(s)


def giraffe(s):
    base(s, (.93, .84, .66), .05, .005, .10, tinted=.15, clouds=.08)
    size = .24 - .10 * np.clip(s.legs + s.neck * .55, 0, 1)
    q = (s.p + np.column_stack([noise(s.p, .30, 60 + i) - .5 for i in range(3)]) * .10) / size[:, None]
    i = np.floor(q).astype(np.int64)
    first, second = np.full(len(q), 9.0), np.full(len(q), 9.0)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                cell = i + (a, b, c)
                h = [_hash(cell[:, 0], cell[:, 1], cell[:, 2], 90 + 7 * k) for k in range(3)]
                d = np.sqrt(((cell + np.column_stack(h) - q) ** 2).sum(axis=1))
                second = np.where(d < first, first, np.minimum(second, d))
                first = np.minimum(first, d)
    patch = smooth(.09, .15, second - first) * smooth(.75, 1.15, s.z) * (1 - s.belly * .8) * (1 - fall(s, .05, .35))
    s.to(patch, np.array((.52, .28, .12)), .15)
    s.colour *= (1 - patch * .22 * (1 - first))[:, None]
    face(s, (.10, .07, .06), (.24, .19, .16), nostrils=.014)


def hippo(s):
    base(s, (.50, .41, .41), .3, .03, .06, tinted=.3, depth=.2)
    s.rough[:] = .30
    cracks(s, .10, .14)
    cracks(s, .035, .10, 33)
    t, u = s.head_at()
    h = np.clip(s.head * 1.5, 0, 1)
    pink = np.maximum(np.maximum(s.belly * .7, h * smooth(-.24, -.38, u) * .85), h * smooth(.95, 1.04, t) * .6)
    s.to(np.maximum(pink, s.around_eyes(1.3, 3.4) * .9), (.82, .58, .53), .3)
    s.to(np.clip(s.neck, 0, 1) * smooth(.0, -.6, s.n[:, 2]) * .5, (.80, .56, .52), .3)
    s.to(h * smooth(.62, .85, t) * ((np.sin(t * 60 + u * 9) * np.sin(s.x * 120)) > .62) * .5, (.24, .17, .17), 0.0)     # bristles
    s.nails((.62, .48, .42))
    s.nostrils((.10, .06, .06))
    s.mouth((.16, .08, .08))
    s.eyes(None, (.24, .15, .14))


def rhino(s):
    base(s, (.62, .60, .57), .3, .03, .07, tinted=.4, depth=.2)
    s.rough[:] = .85
    cracks(s, .034, .26)
    cracks(s, .11, .16, 34)
    s.to(smooth(.9, .15, s.z) * .35 * cloudy(s.p, .5, 7), (.56, .44, .33), .3)
    s.to(s.back * .30 * cloudy(s.p, .4, 9), (.66, .56, .45), .3)
    s.to(s.around_eyes(1.2, 3.0) * .5, (.34, .30, .28), .3)
    s.nails((.46, .41, .36))
    s.nostrils((.10, .08, .08))
    s.mouth((.14, .11, .10))
    s.eyes(None, (.16, .13, .12))


def crocodile(s):
    base(s, (.47, .44, .33), .1, .02, .14, tinted=.25, clouds=.45)
    s.to(smooth(.45, .7, cloudy(s.p, .16, 77, 3)) * .5, (.36, .38, .27), .2)
    s.rough[:] = .55
    k = .062
    row = np.floor(s.y / k)
    a = np.abs((s.y / k) % 1.0 - .5) * 2
    b = np.abs((s.p[:, 0] / k + .5) % 1.0 - .5) * 2
    plate = np.maximum(smooth(.70, .96, a), smooth(.70, .96, b))
    top = smooth(-.25, .25, s.n[:, 2])
    s.colour *= (1 - plate * .45 * top)[:, None]
    s.height -= plate * top * 1.6
    s.dim(bands(s, s.y / .42 + .15 * cloudy(s.p, .2, 3), .40, .2) * top * .8, .50)
    s.to(smooth(.0, -.5, s.n[:, 2]), (.84, .80, .62), .2)
    s.mouth((.10, .08, .06))
    m, t = s._marked("mouth"), s.head_at()[0]
    s.to((np.sin(t * 125) > -.1) * (m > -2.3) * (m < -.45) * (t > .30), (.94, .91, .78), 0.0, .3)              # teeth beside the slit
    s.nostrils((.08, .07, .05))
    s.eyes(None, (.20, .20, .12))


def walrus(s):
    base(s, (.50, .41, .36), .3, .03, .16, tinted=.15)
    s.rough[:] = .6
    cracks(s, .040, .12)
    cracks(s, .15, .10, 35)
    s.dim(s.back * .4 * cloudy(s.p, .3, 36), .70)
    s.to(s.belly * .5, (.76, .54, .44), .3)
    t, u = s.head_at()
    snout = smooth(.66, .80, t) * smooth(-.10, -.20, u) * np.clip(s.head * 1.5, 0, 1)
    s.to(snout, (.82, .68, .56), .2)
    s.to(snout * ((np.sin(s.x * 190) * np.sin(s.z * 190)) > .60), (.26, .18, .14), 0.0)
    s.nostrils((.08, .05, .045))
    s.mouth()
    s.eyes((.20, .10, .06))


def rabbit(s):
    base(s, (.64, .53, .42), .020, .0018, .46, tinted=.7, clouds=.25)
    s.to(np.maximum(s.belly, np.clip(s.tail, 0, 1)), (.93, .90, .84), .1)
    s.to(fall(s, .5, .3) * (s.n[:, 2] < 0), (.92, .88, .82), .2)
    s.to(s.around_eyes(1.25, 1.9), (.90, .84, .76), .3)
    s.nose((.62, .42, .38), .5)
    s.nostrils((.22, .10, .09))
    s.mouth((.25, .14, .12))
    s.eyes((.10, .05, .03))


def feathers(s, size, strength=.35, seed=71):
    """Small overlapping feathers in rows."""
    row = s.y / size + (s.z / size) * .35
    k = np.floor(row)
    a = np.arctan2(s.p[:, 0], s.z - s.size) * s.size / size * 1.1 + .5 * (k % 2)
    x, y = (a % 1.0) - .5, row % 1.0
    edge = smooth(.30, .52, np.sqrt((x * 1.05) ** 2 + (y - .55) ** 2 * .8))
    s.colour *= (1 - edge * strength + .10 * _hash(np.floor(a), k, k * 0, seed))[:, None]
    s.height -= edge * 1.4


def chicken(s):
    base(s, (.80, .77, .74), .03, .003, .16)
    feathers(s, .017)
    s.dim(np.clip(s.tail, 0, 1), .5)
    legs = np.clip(s.legs, 0, 1)
    s.to(legs, (.86, .62, .22), 0.0, .5)
    t, u = s.head_at()
    h = np.clip(s.head * 1.5, 0, 1)
    s.to(h * smooth(.26, .36, t) * smooth(.62, .56, t) * smooth(.02, -.04, u) * smooth(-.42, -.32, u), (.76, .16, .12), 0.0, .6)       # red bare face
    s.to(smooth(.58, .63, t) * smooth(-.44, -.36, u) * (s.head > .3), (.90, .70, .28), 0.0, .35)
    s.mouth((.30, .16, .08))
    s.claws()
    s.eyes(None, (.62, .14, .10))


def gull(s):
    base(s, (.93, .92, .90), .03, .003, .08, tinted=.9, clouds=.05)
    feathers(s, .022, .12)
    s.to(s.back * (s.y < .15) * .8, (.62, .65, .70), .9)
    t = s.head_at()[0]
    s.to(smooth(.50, .54, t) * (s.head > .3), (.92, .68, .16), 0.0, .35)
    s.to((np.abs(t - .90) < .05) * (s.head_at()[1] < -.215) * (s.head > .3), (.80, .16, .10), 0.0, .35)
    s.to((s.z < -.040) * (np.abs(s.y + .17) < .05), (.88, .62, .24), 0.0, .5)
    s.mouth((.35, .20, .08))
    s.eyes(None, (.66, .30, .10))


def swimmer(s, back, belly, line=0.0, spread=.10):
    s.colour[:] = back
    s.tinted[:] = .4
    s.rough[:] = .22
    r = s.b.body[len(s.b.body) // 2][2]
    k = s.z / r + .12 * np.sin(s.y * 6 / r * .12)
    s.to(smooth(line + spread, line - spread, k), belly, .1)
    s.colour *= (.93 + .14 * cloudy(s.p, r * .8, 3))[:, None]


def tuna(s):
    swimmer(s, (.16, .27, .42), (.86, .89, .90), .05, .22)
    n = _hash(np.floor(s.y / .014), np.floor(s.z / .014), s.y * 0, 4)
    s.colour *= (.92 + .16 * n)[:, None]
    s.mouth()
    s.eyes((.85, .80, .55), (.60, .62, .62))


def shark(s):
    swimmer(s, (.38, .43, .48), (.88, .89, .88), -.12, .14)
    s.mouth((.30, .10, .10))
    s.eyes((.02, .02, .02))


def whale(s):
    swimmer(s, (.24, .28, .34), (.74, .76, .76), -.42, .10)
    s.to(smooth(.72, .80, cloudy(s.p, .5, 33)) * .7, (.80, .80, .76), 0.0, .8)
    s.mouth((.08, .09, .10))
    s.eyes((.05, .04, .04))


COATS = {k: v for k, v in list(globals().items()) if callable(v) and k in (
    "horse donkey zebra camel elephant cattle zebu sanga muskox wildebeest deer gazelle goat sheep pig boar lion tiger bear mastiff wolfhound dog wolf fox giraffe hippo rhino crocodile walrus rabbit chicken gull tuna shark whale").split()}
