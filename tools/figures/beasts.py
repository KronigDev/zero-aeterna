"""Four-legged animals: their shape, their bones and how they move.

Measures are metres seen from the side: y runs forward, z up. Everything is turned to the space of the figures in the end
(front towards -y, 2.2 units per metre). A shape is a chain of balls that melt into one another.
"""
import math

import numpy as np

from rig import ease, frame, limb, place, soft, turn, unit, vec, wave

UNITS = 2.2
BONES = ("body", "chest", "hips", "neck_a", "neck_b", "head", "jaw", "tail_a", "tail_b", "tail_c", "ears", "trunk_a", "trunk_b", "trunk_c",
         *(f"{leg}_{part}" for leg in ("fr", "fl", "hr", "hl") for part in ("upper", "fore", "cannon", "hoof")))
BONE = {name: i for i, name in enumerate(BONES)}
LEGS = ("fr", "fl", "hr", "hl")
P = lambda x, y, z: vec(x, -y, z)


class Beast:
    """`body`, `neck`, `head`, `jaw`, `trunk`: (y, z, half height, half width) from back to front or from the body outwards;
    `front`, `hind`: (y, z, radius) from the shoulder down to the fetlock; `hoof`: (length, height, half width); `tail`: (y, z, radius)."""

    def __init__(self, name, body, neck, head, front, hind, tail, hoof=(.10, .08, .055), jaw=None, wide=(.13, .14), trunk=(), more=(), melt=0.022, voxel=0.013, size=1.0,
                 eye=None, eye_size=0.020, soles="hoof", gait=None, faces=(2600, 800, 240), cell=512, coat="plain", hollow=(), legs=("fr", "fl", "hr", "hl"), wings=None, lump=0.0, lump_size=0.05):
        front = front or [(body[0][0] * .8, body[0][1], .02), *hind[1:]]
        self.__dict__.update(locals())
        del self.__dict__["self"]
        j = {}
        middle = body[len(body) // 2]
        j["body"] = P(0, *middle[:2])
        j["chest"] = P(0, front[0][0], body[0][1])
        j["hips"] = P(0, hind[0][0], body[-1][1])
        j["neck_a"], j["neck_b"], j["head"] = P(0, *neck[0][:2]), P(0, *neck[len(neck) // 2][:2]), P(0, *neck[-1][:2])
        low = jaw or [head[0], head[-1]]
        j["jaw"] = P(0, *low[0][:2])
        t = list(tail) + [tail[-1]] * 3
        j["tail_a"], j["tail_b"], j["tail_c"] = (P(0, *t[i][:2]) for i in (0, 1, 2))
        j["ears"] = j["head"]
        k = [(p[0], p[1]) for p in trunk] or [head[-1][:2]]
        j["trunk_a"], j["trunk_b"], j["trunk_c"] = (P(0, *k[min(i, len(k) - 1)]) for i in (0, 2, 4))
        for leg in LEGS:
            points, x = (front or hind, wide[0]) if leg[0] == "f" else (hind or front, wide[1])
            sign = -1 if leg[1] == "r" else 1
            for part, p, inside in zip(("upper", "fore", "cannon", "hoof"), points, (0.75, 0.95, 1.0, 1.0)):
                j[f"{leg}_{part}"] = P(sign * x * inside, p[0], p[1])
            foot = points[3]
            j[f"{leg}_tip"] = P(sign * x, foot[0] + hoof[0] * 0.45, 0.0)
        if wings:
            for leg, sign in (("fr", -1), ("fl", 1)):
                j[leg + "_upper"] = P(sign * wings[0][0], *wings[0][1:])
        self.joints = j
        self.rest = self.solve({})

    # Shape ---------------------------------------------------------------------------------------------------------------

    def balls(self):
        """Rounded pieces: (a, b, radii at a, radii at b, bones at a, bones at b); radii are (height, width)."""
        out = []
        one = lambda n: [(n, 1.0)]
        def chain(points, bones, x=0.0):
            for i in range(len(points) - 1):
                a, b = points[i], points[i + 1]
                ra, rb = (a[2], a[3] if len(a) > 3 else a[2]), (b[2], b[3] if len(b) > 3 else b[2])
                out.append((P(x, a[0], a[1]), P(x, b[0], b[1]), ra, rb, bones[i], bones[i + 1]))
        n = len(self.body)
        trunk = [one("chest") if i < n * 0.34 else one("hips") if i > n * 0.66 else one("body") for i in range(n)]
        chain(self.body, trunk)
        m = len(self.neck)
        chain(self.neck, [[("chest", .5), ("neck_a", .5)]] + [one("neck_a" if i < m / 2 else "neck_b") for i in range(1, m - 1)] + [[("neck_b", .4), ("head", .6)]])
        chain(self.head, [one("head")] * len(self.head))
        if self.jaw:
            chain(self.jaw, [one("jaw")] * len(self.jaw))
        if self.trunk:
            chain(self.trunk, [one(("trunk_a", "trunk_a", "trunk_b", "trunk_b", "trunk_c", "trunk_c", "trunk_c")[min(i, 6)]) for i in range(len(self.trunk))])
        chain([(*p[:2], p[2]) for p in self.tail], [one(("tail_a", "tail_b", "tail_c", "tail_c", "tail_c")[min(i, 4)]) for i in range(len(self.tail))])
        for leg in self.legs:
            points = self.front if leg[0] == "f" else self.hind
            tips = [self.joints[f"{leg}_{p}"] for p in ("upper", "fore", "cannon", "hoof")]
            r = [p[2] for p in points]
            root = "chest" if leg[0] == "f" else "hips"
            flat = [1.0 if len(p) < 4 else p[3] for p in points]
            radii = [(a, a * f) for a, f in zip(r, flat)]
            out.append((tips[0], tips[1], radii[0], radii[1], [(root, .55), (leg + "_upper", .45)], one(leg + "_upper")))
            out.append((tips[1], tips[2], (radii[1][0] * .92, radii[1][1] * .92), radii[2], one(leg + "_fore"), one(leg + "_fore")))
            out.append((tips[2], tips[3], (radii[2][0] * .86, radii[2][1] * .86), radii[3], one(leg + "_cannon"), one(leg + "_cannon")))
            tip = self.joints[f"{leg}_tip"]
            length, height, half = self.hoof
            if self.soles == "hoof":
                a, b = tips[3] + vec(0, -length * .15, -tips[3][2] * .45), tip + vec(0, length * .12, height * .42)
                out.append((tips[3], a, radii[3], (half * .72, half * .72), one(leg + "_hoof"), one(leg + "_hoof")))
                out.append((a, b, (half * .80, half * .80), (half * .86, half), one(leg + "_hoof"), one(leg + "_hoof")))
            else:                   # paws and the round feet of elephants
                a, b = tips[3] + vec(0, 0, height * .5 - tips[3][2]), tip + vec(0, length * .05, height * .42)
                out.append((tips[3], a, radii[3], (height * .55, half * .9), one(leg + "_hoof"), one(leg + "_hoof")))
                out.append((a, b, (height * .55, half), (height * .45, half * .95), one(leg + "_hoof"), one(leg + "_hoof")))
        for x, a, b, bone in self.more:
            for sign in ((-1, 1) if x else (1,)):
                name = bone.replace("*", "r" if sign < 0 else "l")
                ra, rb = (a[2], a[3] if len(a) > 3 else a[2]), (b[2], b[3] if len(b) > 3 else b[2])
                xa, xb = x if isinstance(x, tuple) else (x, x)
                out.append((P(sign * xa, a[0], a[1]), P(sign * xb, b[0], b[1]), ra, rb, one(name), one(name)))
        return out

    # Movement ------------------------------------------------------------------------------------------------------------

    def solve(self, pose, seat=None):
        """Matrices of all bones, in units."""
        p = {**STAND, **pose}
        p = {k: np.asarray(v, float) for k, v in p.items()}
        j, out = self.joints, {}
        turned = lambda key: turn(*p[key])
        scale = self.joints["body"][2] if self.legs else 1.0
        body = place(turned("body_r"), j["body"] + p["body"] * scale)
        out["body"] = body
        def child(name, parent, key):
            out[name] = out[parent] @ place(turned(key), j[name] - j[parent])
        child("chest", "body", "chest_r")
        child("hips", "body", "hips_r")
        child("neck_a", "chest", "neck_a")
        child("neck_b", "neck_a", "neck_b")
        child("head", "neck_b", "head_r")
        child("jaw", "head", "jaw_r")
        child("ears", "head", "ears_r")
        child("trunk_a", "head", "trunk_a")
        child("trunk_b", "trunk_a", "trunk_b")
        child("trunk_c", "trunk_b", "trunk_c")
        child("tail_a", "hips", "tail_a")
        child("tail_b", "tail_a", "tail_b")
        child("tail_c", "tail_b", "tail_c")
        loose = float(p["loose"])
        for leg in LEGS:
            if leg not in self.legs:
                # Wings take the place of front legs, everything else just hangs on the body.
                sign = -1 if leg[1] == "r" else 1
                front = leg[0] == "f"
                at, rest_at = out["chest" if front else "hips"], j["chest" if front else "hips"]
                lift, fold = p["wing"], p["wing_tip"]
                upper = at @ place(turn(lift[0], -sign * lift[1], sign * lift[2]) if front else np.eye(3), j[leg + "_upper"] - rest_at)
                out[leg + "_upper"] = upper
                fore = upper @ place(turn(fold[0], -sign * fold[1], sign * fold[2]) if front else np.eye(3), (P(sign * self.wings[1], *self.wings[2]) if self.wings and front else j[leg + "_fore"]) - j[leg + "_upper"])
                out[leg + "_fore"] = fore
                out[leg + "_cannon"], out[leg + "_hoof"] = fore.copy(), fore.copy()
                continue
            a, b, c, d, e = (j[f"{leg}_{k}"] for k in ("upper", "fore", "cannon", "hoof", "tip"))
            parent = out["chest" if leg[0] == "f" else "hips"]
            rest_parent = j["chest" if leg[0] == "f" else "hips"]
            root = (parent @ np.append(a - rest_parent, 1))[:3]
            goal = e + p[leg] * scale
            hoof_r, cannon_r = turn(x=float(p[leg + "_h"])), turn(x=float(p[leg + "_c"]))
            fetlock = goal + hoof_r @ (d - e)
            knee = fetlock + cannon_r @ (c - d)
            if loose > 0:
                m = body.copy()
                in_body = lambda q: (m @ np.append(q - j["body"], 1))[:3]
                fetlock, knee = fetlock * (1 - loose) + in_body(fetlock) * loose, knee * (1 - loose) + in_body(knee) * loose
            across = unit(c - a)
            hint = (b - a) - across * np.dot(b - a, across)
            if loose > 0:
                hint = unit(hint) * (1 - loose) + body[:3, :3] @ unit(hint) * loose
            elbow, reached, _ = limb(root, knee, hint, np.linalg.norm(b - a), np.linalg.norm(c - b))
            fetlock = fetlock + reached - knee
            side = vec(1, 0, 0) if loose == 0 else unit(vec(1, 0, 0) * (1 - loose) + body[:3, 0] * loose)
            def bone(name, start, end, rest_way):
                r = frame(end - start, np.cross(end - start, side)) @ frame(rest_way, np.cross(rest_way, vec(1, 0, 0))).T
                out[f"{leg}_{name}"] = place(r, start)
            bone("upper", root, elbow, b - a)
            bone("fore", elbow, reached, c - b)
            bone("cannon", reached, fetlock, d - c)
            foot = hoof_r if loose == 0 else frame(hoof_r[:, 2] * (1 - loose) + (body[:3, :3] @ hoof_r)[:, 2] * loose, hoof_r[:, 1] * (1 - loose) + (body[:3, :3] @ hoof_r)[:, 1] * loose)
            out[f"{leg}_hoof"] = place(foot, fetlock)
        for m in out.values():
            m[:3, 3] *= UNITS * self.size
        return out


STAND = {"body": (0, 0, 0), "body_r": (0, 0, 0), "chest_r": (0, 0, 0), "hips_r": (0, 0, 0), "neck_a": (0, 0, 0), "neck_b": (0, 0, 0), "head_r": (0, 0, 0), "jaw_r": (0, 0, 0), "ears_r": (0, 0, 0),
         "trunk_a": (0, 0, 0), "trunk_b": (0, 0, 0), "trunk_c": (0, 0, 0), "tail_a": (0, 0, 0), "tail_b": (0, 0, 0), "tail_c": (0, 0, 0), "loose": 0.0, "wing": (0, 0, 0), "wing_tip": (0, 0, 0),
         **{leg: (0, 0, 0) for leg in LEGS}, **{leg + end: 0.0 for leg in LEGS for end in ("_c", "_h")}}


# Movements -------------------------------------------------------------------------------------------------------------


def tread(t, length, lift, stance, fold, front, reach=0.0):
    """One leg during a step: it touches the ground at t = 0 in front. Lengths are shares of the height of the body."""
    t %= 1.0
    if t < stance:
        s = t / stance
        y = -length / 2 + length * s
        cannon = -14 + 14 * s if s < 0.55 else -6.3 + (s - 0.55) / 0.45 * 34
        lifted = max(0.0, (s - 0.82) / 0.18)
        return (0, y + reach, 0.035 * lifted), cannon, 26 * lifted
    s = (t - stance) / (1 - stance)
    y = length / 2 - length * ease(s)
    bow = math.sin(math.pi * s ** 0.85)
    cannon = 27.7 * (1 - s) - 14 * s + fold * bow
    return (0, y + reach, 0.035 * (1 - s) + lift * bow), cannon, 26 * (1 - s) + fold * 0.75 * bow


GAITS = {
    # Times at which the legs (fr, fl, hr, hl) touch the ground, how long they stay, and the way of the body.
    "walk": dict(phases=(.25, .75, .0, .5), stance=.64),
    "pace": dict(phases=(.10, .60, .0, .5), stance=.60),
    "trot": dict(phases=(.5, .0, .0, .5), stance=.44),
    "gallop": dict(phases=(.46, .32, .12, .0), stance=.27),
    "bound": dict(phases=(.50, .42, .06, .0), stance=.25),
    "hop": dict(phases=(.55, .50, .02, .0), stance=.25),
}


def move(kind, length, lift, fold=48.0, bob=0.03, pitch=3.0, neck=0.0, nod=4.0, tail=8.0, low=0.0, sway=0.0, roll=0.0, flex=0.0, hind_fold=0.62, stance=None):
    g = GAITS[kind]
    stance = stance or g["stance"]
    fast = kind in ("gallop", "bound", "hop")
    def pose(t):
        out = {}
        for leg, phase in zip(LEGS, g["phases"]):
            front = leg[0] == "f"
            out[leg], out[leg + "_c"], out[leg + "_h"] = tread(t - phase, length, lift * (1 if front else .85), stance, fold * (1 if front else hind_fold), front)
        if fast:
            up, tilt = -math.cos(2 * math.pi * (t - .22)), math.sin(2 * math.pi * (t - .20))
        else:
            up, tilt = -math.cos(4 * math.pi * t), 0.35 * math.sin(4 * math.pi * t + 0.8)
        out["body"] = (sway * wave(t), 0, bob * up - low)
        out["body_r"] = (pitch * tilt, roll * wave(t, .1), 0)
        out["chest_r"] = (-flex * tilt, 0, 1.5 * wave(t))
        out["hips_r"] = (flex * tilt, 0, -1.5 * wave(t))
        out["neck_a"] = (neck - nod * tilt - nod * .3 * up, 0, 0)
        out["neck_b"] = (neck * .4 - nod * .7 * tilt, 0, 0)
        out["head_r"] = (-neck * .8 + nod * .9 * tilt, 0, 0)
        out["ears_r"] = (3 * wave(t, .3, 2), 0, 0)
        out["tail_a"] = (tail + 5 * wave(t, .1, 1 if fast else 2), 0, 7 * wave(t, .2))
        out["tail_b"] = (tail * .6 + 5 * wave(t, 0, 1 if fast else 2), 0, 9 * wave(t, .05))
        out["tail_c"] = (4 * wave(t, -.1), 0, 9 * wave(t, -.1))
        out["trunk_a"], out["trunk_b"], out["trunk_c"] = (6 * wave(t, .1), 0, 5 * wave(t)), (5 * wave(t), 0, 7 * wave(t, -.1)), (8 * wave(t, -.15), 0, 8 * wave(t, -.2))
        return out
    return pose


def mix(*poses):
    """Adds values of several poses."""
    out = {}
    for p in poses:
        for k, v in p.items():
            out[k] = np.asarray(out.get(k, STAND[k]), float) + np.asarray(v, float)
    return out


def resting(neck=0.0, tail=10.0):
    def pose(t):
        b = wave(t, 0, 2)
        flick = math.exp(-((t - .35) / .05) ** 2) - math.exp(-((t - .45) / .05) ** 2)
        look = math.sin(2 * math.pi * t) * 7
        return {"body": (0, 0, .006 * b), "neck_a": (neck + 1.6 * b + 2.5 * wave(t, .2), 0, look * .5), "neck_b": (0, 0, look), "head_r": (-1.5 * b, 0, look * .4), "ears_r": (10 * flick, 0, 0),
                "tail_a": (2 * b, 0, tail * wave(t, 0, 3)), "tail_b": (0, 0, tail * wave(t, -.05, 3)), "tail_c": (0, 0, tail * wave(t, -.1, 3)),
                "trunk_a": (3 * wave(t, .1), 0, 7 * wave(t)), "trunk_b": (4 * wave(t, 0), 0, 9 * wave(t, -.08)), "trunk_c": (9 * wave(t, .3, 2), 0, 10 * wave(t, -.16))}
    return pose


def feeding(down, mid=12.0, head=-30.0):
    """The mouth on the ground, tearing off grass."""
    def pose(t):
        pull = math.exp(-((t % .25 - .12) / .04) ** 2)
        side = 7 * wave(t)
        return {"neck_a": (down + 1.5 * wave(t, 0, 2), 0, side), "neck_b": (mid - 4 * pull, 0, side * .6), "head_r": (head + 9 * pull, 0, 0), "jaw_r": (7 * abs(wave(t, 0, 4)), 0, 0), "chest_r": (down * .06, 0, 0),
                "body_r": (2.0, 0, 0), "tail_a": (0, 0, 12 * wave(t, 0, 2)), "tail_b": (0, 0, 14 * wave(t, -.08, 2)), "fr": (0, -.05, 0), "fl": (0, .05, 0),
                "trunk_a": (-8 + 6 * wave(t, 0, 2), 0, 0), "trunk_b": (20 * pull, 0, 0), "trunk_c": (60 * pull, 0, 0)}
    return pose


def dying(side=1.0):
    """Falls to its side."""
    fall = {"loose": 1.0, "body": (side * .35, 0, -.76), "body_r": (0, side * 84, 0)}
    lie = {**fall, "neck_a": (18, 0, -side * 6), "neck_b": (4, 0, -side * 8), "head_r": (-8, 0, 0), "tail_a": (-10, 0, 0), "fr": (0, -.10, .10), "fl": (0, -.02, .05), "hr": (0, .08, .08), "hl": (0, .0, .05), "fr_c": 18, "fl_c": 8, "hr_c": 10, "ears_r": (-10, 0, 0), "trunk_a": (10, 0, 0)}
    return [(0.0, {}), (0.22, {"body": (0, 0, -.10), "neck_a": (-22, 0, 0), "head_r": (-14, 0, 0), "fr_c": 10, "fl_c": 10, "jaw_r": (18, 0, 0)}, soft),
            (0.40, {"loose": .35, "body": (side * .1, 0, -.34), "body_r": (7, side * 26, 0), "neck_a": (8, 0, 0), "fr_c": 60, "fl_c": 45, "fr": (0, .1, .10), "fl": (0, .1, .06)}),
            (0.62, {**lie, "neck_a": (-6, 0, 0), "body": (side * .35, 0, -.72)}, lambda t: t * t), (0.72, {**lie, "body": (side * .35, 0, -.735), "neck_a": (10, 0, 0)}), (0.84, lie), (1.0, lie)]


# Animals ---------------------------------------------------------------------------------------------------------------

KINDS = {}


def beast(name, **own):
    own["cell"] = 512 if name in ("rabbit", "chicken", "gull", "tuna", "shark", "walrus", "muskox") else 1024
    KINDS[name] = Beast(name, **own)


# (y, z, half height, half width); y runs forward, 0 lies between the legs.
HORSE = dict(
    body=[(.52, 1.13, .220, .150), (.34, 1.13, .305, .225), (.06, 1.13, .310, .265), (-.24, 1.16, .285, .262), (-.50, 1.22, .270, .245), (-.70, 1.235, .225, .195), (-.80, 1.24, .150, .130)],
    neck=[(.44, 1.27, .240, .125), (.60, 1.46, .205, .098), (.74, 1.67, .160, .082), (.85, 1.87, .118, .070)],
    head=[(.885, 1.93, .092, .074), (.97, 1.86, .118, .086), (1.09, 1.71, .092, .066), (1.215, 1.545, .066, .054), (1.265, 1.480, .064, .057)],
    jaw=[(.925, 1.775, .100, .052), (1.05, 1.62, .062, .042), (1.205, 1.455, .042, .040)],
    front=[(.36, 1.18, .160, .62), (.30, .91, .100, .8), (.355, .50, .058), (.345, .145, .043)],
    hind=[(-.58, 1.24, .225, .62), (-.41, .90, .140, .75), (-.730, .555, .064, .8), (-.718, .150, .046)],
    tail=[(-.885, 1.36, .044), (-.930, 1.28, .034), (-.95, 1.18, .022)], hoof=(.13, .10, .066), wide=(.140, .155),
    more=[(.115, (.40, 1.34, .130, .060), (.28, 1.02, .120, .075), "chest"), (.10, (-.44, 1.32, .150, .085), (-.66, 1.05, .135, .090), "hips"), (.042, (.985, 1.885, .032, .030), (1.05, 1.80, .026, .026), "head")],
    eye=(.080, 1.000, 1.865), eye_size=.022, coat="horse", cell=1024, faces=(2900, 900, 260))


def scaled(base, up=1.0, along=1.0, wide=1.0, **own):
    """A relative with other proportions."""
    out = dict(base)
    r = lambda points: [(p[0] * along, p[1] * up, p[2] * (up + along) / 2, *(q * wide for q in p[3:])) for p in points]
    for k in ("body", "neck", "head", "jaw", "tail"):
        if out.get(k):
            out[k] = r(out[k])
    for k in ("front", "hind"):
        out[k] = [(p[0] * along, p[1] * up, p[2] * wide, *p[3:]) for p in out[k]]
    out["more"] = [((x * wide if not isinstance(x, tuple) else tuple(v * wide for v in x)), r([a])[0], r([b])[0], bone) for x, a, b, bone in out.get("more", ())]
    out["wide"] = tuple(w * wide for w in out["wide"])
    out.update(own)
    return out


def donkey():
    b = scaled(HORSE, .80, .78, .80)
    b["head"] = [(y + .02, z - .06, h * 1.18, w * 1.1) for y, z, h, w in b["head"]]
    b["jaw"] = [(y + .02, z - .06, h * 1.15, w * 1.1) for y, z, h, w in b["jaw"]]
    y, z = .800, 1.434
    return {**b, "eye": (.074, y, z), "coat": "donkey", "cell": 512, "faces": (2200, 750, 230), "eye_size": .019}


CATTLE = dict(
    body=[(.60, .98, .27, .20), (.38, .98, .36, .27), (.05, .96, .37, .33), (-.30, .97, .35, .33), (-.60, 1.03, .30, .28), (-.78, 1.06, .21, .20)],
    neck=[(.62, 1.08, .26, .15), (.80, 1.17, .20, .12), (.94, 1.26, .155, .11)],
    head=[(.98, 1.30, .115, .105), (1.08, 1.24, .125, .110), (1.22, 1.08, .092, .080), (1.33, .945, .072, .076)],
    jaw=[(1.03, 1.12, .085, .060), (1.16, .98, .060, .050), (1.27, .885, .045, .050)],
    front=[(.44, .98, .170, .62), (.40, .68, .098, .85), (.44, .38, .060), (.43, .13, .050)],
    hind=[(-.60, 1.06, .230, .62), (-.44, .70, .140, .78), (-.765, .43, .066, .8), (-.755, .13, .050)],
    tail=[(-.90, 1.26, .042), (-.96, 1.05, .026), (-.965, .75, .020), (-.965, .48, .018)], hoof=(.13, .085, .064), wide=(.165, .175),
    more=[(.13, (.46, 1.18, .13, .06), (.34, .85, .13, .08), "chest"), (.14, (-.50, 1.16, .12, .08), (-.72, .90, .13, .09), "hips")],
    eye=(.108, 1.105, 1.235), eye_size=.021, coat="cattle", cell=512, faces=(2400, 780, 240))


def cattle(up=1.0, hump=0.0, dewlap=0.0, udder=False, **own):
    b = scaled(CATTLE, up, up, up)
    more = list(b["more"])
    if hump:
        more.append((0, (.40 * up, 1.30 * up, hump, hump * .7), (.24 * up, 1.27 * up, hump * .8, hump * .6), "chest"))
    if dewlap:
        more.append((0, (.86 * up, .98 * up, dewlap, .025), (.62 * up, .70 * up, dewlap * 1.1, .03), "neck_a"))
    if udder:
        more.append((0, (-.42 * up, .60 * up, .11, .12), (-.52 * up, .60 * up, .11, .12), "hips"))
    return {**b, "more": more, "eye": (.108 * up, 1.105 * up, 1.235 * up), "eye_size": .021 * up, **own}


CAMEL = dict(
    body=[(.62, 1.42, .28, .20), (.38, 1.43, .37, .29), (.02, 1.47, .36, .33), (-.32, 1.55, .30, .29), (-.58, 1.58, .22, .22), (-.72, 1.56, .16, .16)],
    neck=[(.62, 1.45, .22, .12), (.86, 1.34, .155, .085), (1.08, 1.46, .120, .070), (1.18, 1.72, .098, .062), (1.22, 1.98, .088, .060)],
    head=[(1.24, 2.07, .078, .066), (1.33, 2.09, .092, .076), (1.47, 2.03, .064, .056), (1.585, 1.97, .052, .050)],
    jaw=[(1.29, 1.99, .060, .045), (1.43, 1.95, .040, .038), (1.555, 1.915, .032, .036)],
    front=[(.44, 1.45, .160, .62), (.36, 1.08, .095, .85), (.40, .58, .068), (.385, .16, .046)],
    hind=[(-.52, 1.58, .170, .65), (-.40, 1.12, .125, .75), (-.69, .66, .062, .85), (-.665, .16, .046)],
    tail=[(-.84, 1.60, .030), (-.89, 1.40, .022), (-.90, 1.10, .018)], hoof=(.17, .075, .092), wide=(.17, .16), soles="paw",
    more=[(0, (.02, 1.86, .14, .11), (-.16, 1.86, .13, .11), "body"), (0, (.14, 1.74, .20, .16), (-.26, 1.74, .19, .16), "body"), (.045, (1.36, 2.13, .024, .026), (1.40, 2.11, .020, .022), "head")],
    eye=(.072, 1.375, 2.105), eye_size=.021, coat="camel", cell=1024, faces=(2800, 900, 260))

ELEPHANT = dict(
    body=[(.92, 1.72, .44, .36), (.60, 1.72, .62, .54), (.10, 1.66, .70, .68), (-.42, 1.68, .68, .68), (-.86, 1.74, .56, .56), (-1.12, 1.70, .38, .38)],
    neck=[(.96, 1.96, .44, .34), (1.16, 2.08, .40, .32), (1.32, 2.16, .36, .31)],
    head=[(1.40, 2.26, .32, .29), (1.60, 2.28, .31, .28), (1.76, 2.08, .25, .23), (1.84, 1.86, .19, .18)],
    jaw=[(1.52, 1.86, .16, .13), (1.70, 1.66, .115, .095), (1.84, 1.56, .07, .06)],
    trunk=[(1.84, 1.92, .175, .165), (1.97, 1.66, .145, .135), (2.03, 1.32, .118, .112), (2.05, 1.00, .096, .092), (2.05, .68, .078, .075), (2.07, .42, .064, .062), (2.14, .26, .052, .055)],
    front=[(.70, 1.66, .30, .68), (.70, 1.12, .205, .92), (.72, .58, .165), (.72, .20, .150)],
    hind=[(-.86, 1.62, .36, .62), (-.74, 1.08, .235, .88), (-.86, .56, .155), (-.86, .20, .148)],
    tail=[(-1.42, 1.88, .055), (-1.52, 1.52, .034), (-1.53, 1.05, .022), (-1.53, .72, .020)], hoof=(.05, .15, .185), wide=(.34, .33), soles="paw",
    more=[(.13, (1.52, 2.56, .125, .12), (1.62, 2.44, .13, .12), "head")],
    eye=(.262, 1.74, 2.12), eye_size=.030, coat="elephant", cell=1024, faces=(3000, 950, 280), melt=.040, voxel=.022)


def elephant(african=True, up=1.0, **own):
    b = dict(ELEPHANT)
    if african:                     # hollow back, flat forehead, higher shoulders
        b["body"] = [(.92, 1.78, .46, .36), (.60, 1.80, .64, .54), (.10, 1.66, .66, .66), (-.42, 1.66, .64, .66), (-.86, 1.76, .58, .55), (-1.12, 1.68, .38, .36)]
        b["more"] = [(0, (1.50, 2.52, .10, .16), (1.68, 2.36, .10, .15), "head")]
    return {**b, "size": up, **own}


DEER = dict(
    body=[(.40, .86, .150, .105), (.24, .86, .205, .150), (.00, .865, .200, .170), (-.24, .885, .185, .165), (-.42, .92, .165, .145), (-.54, .93, .115, .105)],
    neck=[(.38, .96, .135, .075), (.52, 1.10, .105, .058), (.61, 1.26, .078, .050)],
    head=[(.63, 1.33, .066, .056), (.70, 1.325, .070, .060), (.80, 1.26, .046, .040), (.89, 1.200, .034, .032)],
    jaw=[(.68, 1.265, .046, .036), (.78, 1.21, .030, .028), (.87, 1.165, .022, .024)],
    front=[(.29, .88, .098, .6), (.24, .66, .055, .8), (.285, .38, .031), (.275, .10, .024)],
    hind=[(-.42, .94, .135, .6), (-.30, .66, .085, .7), (-.535, .43, .034, .8), (-.520, .10, .025)],
    tail=[(-.62, 1.00, .034), (-.665, .92, .034), (-.665, .86, .020)], hoof=(.075, .055, .030), wide=(.085, .09), melt=.014, voxel=.0095,
    eye=(.057, .725, 1.340), eye_size=.0145, coat="deer", cell=512, faces=(2000, 700, 220))


def small(base=DEER, up=1.0, along=1.0, wide=1.0, **own):
    b = scaled(base, up, along, wide)
    e = b["eye"]
    b["eye"] = (e[0] * wide, e[1] * along, e[2] * up)
    b["eye_size"] = b["eye_size"] * (up + wide) / 2
    k = min(up, along, wide)
    b["hoof"] = tuple(v * f for v, f in zip(b["hoof"], (along, up, wide)))
    b["melt"], b["voxel"] = b.get("melt", .022) * k, b.get("voxel", .013) * k
    return {**b, **own}


GOAT = dict(
    body=[(.32, .58, .125, .090), (.18, .575, .175, .130), (-.02, .57, .180, .155), (-.22, .59, .170, .150), (-.36, .62, .145, .125), (-.45, .63, .100, .090)],
    neck=[(.32, .66, .115, .068), (.43, .76, .086, .054), (.50, .85, .066, .050)],
    head=[(.51, .90, .062, .053), (.58, .885, .064, .056), (.67, .80, .043, .040), (.73, .735, .033, .034)],
    jaw=[(.55, .82, .044, .034), (.63, .755, .030, .026), (.70, .70, .022, .024)],
    front=[(.23, .59, .085, .6), (.20, .43, .046, .8), (.225, .25, .029), (.22, .085, .023)],
    hind=[(-.34, .63, .115, .6), (-.25, .44, .070, .75), (-.425, .29, .031, .8), (-.412, .085, .024)],
    tail=[(-.53, .72, .024), (-.575, .74, .022), (-.61, .73, .012)], hoof=(.065, .050, .028), wide=(.082, .085), melt=.012, voxel=.0080,
    eye=(.052, .605, .880), eye_size=.013, coat="goat", cell=512, faces=(1700, 620, 200))

SHEEP = {**GOAT, "coat": "sheep", "lump": .016, "lump_size": .050,
         "body": [(.33, .57, .155, .130), (.18, .565, .205, .175), (-.02, .56, .215, .195), (-.22, .575, .205, .190), (-.38, .60, .175, .160), (-.47, .60, .115, .110)],
         "neck": [(.32, .65, .145, .105), (.42, .73, .115, .085), (.48, .81, .080, .064)],
         "tail": [(-.55, .66, .040), (-.585, .56, .036), (-.59, .48, .024)]}

PIG = dict(
    body=[(.44, .50, .17, .14), (.24, .49, .235, .19), (-.02, .475, .245, .22), (-.28, .49, .235, .22), (-.48, .52, .20, .185), (-.60, .53, .14, .13)],
    neck=[(.42, .54, .20, .15), (.54, .56, .175, .135), (.62, .57, .150, .118)],
    head=[(.64, .575, .130, .108), (.72, .555, .115, .098), (.83, .485, .078, .066), (.93, .440, .058, .052)],
    jaw=[(.68, .46, .080, .070), (.80, .405, .050, .045), (.88, .385, .034, .034)],
    front=[(.33, .48, .115, .65), (.30, .33, .066, .85), (.32, .20, .044), (.315, .085, .036)],
    hind=[(-.46, .52, .155, .62), (-.36, .34, .090, .8), (-.525, .22, .044, .85), (-.512, .085, .036)],
    tail=[(-.72, .62, .020), (-.77, .60, .014), (-.79, .55, .012)], hoof=(.07, .055, .040), wide=(.115, .12), melt=.016, voxel=.0095,
    eye=(.090, .755, .590), eye_size=.012, coat="pig", cell=512, faces=(1700, 620, 200))

CAT = dict(
    body=[(.52, .74, .185, .130), (.34, .74, .235, .165), (.04, .735, .200, .165), (-.28, .75, .185, .160), (-.52, .79, .180, .150), (-.66, .79, .130, .115)],
    neck=[(.52, .84, .170, .115), (.66, .92, .145, .105), (.76, .99, .125, .100)],
    head=[(.79, 1.03, .140, .132), (.88, 1.030, .138, .130), (.99, .965, .092, .088), (1.070, .935, .070, .074)],
    jaw=[(.86, .915, .082, .082), (.97, .875, .056, .060), (1.045, .862, .042, .050)],
    front=[(.40, .76, .145, .6), (.34, .53, .088, .8), (.385, .28, .060), (.375, .105, .054)],
    hind=[(-.54, .80, .175, .6), (-.40, .52, .110, .75), (-.655, .295, .052, .9), (-.622, .10, .050)],
    tail=[(-.76, .86, .038), (-.92, .64, .030), (-1.02, .42, .026), (-1.22, .34, .026)], hoof=(.13, .085, .066), wide=(.125, .125), soles="paw", melt=.020, voxel=.0120,
    eye=(.082, .972, 1.055), eye_size=.0165, coat="lion", cell=512, faces=(2200, 750, 230))

DOG = dict(
    body=[(.36, .52, .140, .095), (.22, .515, .185, .125), (.00, .535, .150, .115), (-.20, .565, .120, .100), (-.36, .58, .125, .100), (-.45, .58, .090, .080)],
    neck=[(.36, .60, .115, .080), (.45, .69, .092, .068), (.51, .77, .078, .062)],
    head=[(.525, .80, .076, .068), (.59, .80, .074, .066), (.68, .765, .044, .040), (.765, .745, .032, .032)],
    jaw=[(.575, .745, .046, .040), (.67, .722, .027, .027), (.745, .708, .020, .024)],
    front=[(.27, .53, .095, .6), (.22, .36, .052, .8), (.25, .20, .034), (.243, .07, .030)],
    hind=[(-.37, .59, .125, .6), (-.27, .38, .070, .75), (-.470, .215, .030, .9), (-.446, .07, .028)],
    tail=[(-.52, .63, .024), (-.62, .58, .022), (-.72, .56, .017), (-.80, .58, .012)], hoof=(.085, .055, .038), wide=(.080, .080), soles="paw", melt=.013, voxel=.0085,
    eye=(.046, .628, .820), eye_size=.0115, coat="dog", cell=512, faces=(1800, 640, 200))

BEAR = dict(
    body=[(.50, .74, .24, .19), (.32, .76, .33, .27), (.02, .72, .33, .31), (-.30, .72, .33, .32), (-.56, .74, .29, .27), (-.72, .72, .20, .19)],
    neck=[(.54, .82, .24, .18), (.70, .86, .205, .165), (.82, .89, .175, .155)],
    head=[(.86, .92, .175, .168), (.95, .915, .165, .158), (1.07, .84, .095, .088), (1.17, .80, .068, .064)],
    jaw=[(.93, .81, .085, .075), (1.04, .765, .050, .050), (1.12, .745, .036, .040)],
    front=[(.40, .74, .190, .68), (.35, .50, .130, .9), (.38, .27, .098), (.37, .11, .090)],
    hind=[(-.56, .74, .230, .65), (-.44, .46, .150, .85), (-.58, .26, .096), (-.54, .11, .088)],
    tail=[(-.86, .84, .050), (-.90, .82, .045), (-.92, .80, .030)], hoof=(.15, .095, .096), wide=(.185, .185), soles="paw", melt=.026, voxel=.0140,
    eye=(.085, 1.020, .925), eye_size=.0140, coat="bear", cell=512, faces=(2100, 740, 220))

for name, own in {
    "horse": HORSE,
    "donkey": donkey(),
    "zebra": {**scaled(HORSE, .88, .86, .90), "coat": "zebra", "eye": (.072, .860, 1.641)},
    "camel": CAMEL,
    "elephant_african": elephant(True), "elephant_asian": elephant(False),
    "cow": cattle(1.0, udder=True), "bull": cattle(1.10, hump=.10, dewlap=.06), "zebu": cattle(1.0, hump=.17, dewlap=.11, coat="zebu"), "sanga": cattle(1.02, hump=.10, dewlap=.07, coat="sanga"),
    "muskox": {**cattle(.95, hump=.20, coat="muskox"), "lump": .010, "lump_size": .05},
    "wildebeest": {**cattle(.98, hump=.10, coat="wildebeest"), "wide": (.13, .13)},
    "deer": DEER, "gazelle": small(DEER, .72, .70, .62, coat="gazelle", faces=(1600, 600, 200)),
    "goat": GOAT, "sheep": SHEEP,
    "pig": PIG, "boar": {**small(PIG, 1.08, .98, .92), "coat": "boar", "head": [(.63, .64, .150, .105), (.72, .61, .130, .092), (.86, .50, .080, .060), (.985, .425, .056, .048)], "jaw": [(.68, .50, .085, .064), (.83, .415, .052, .042), (.94, .375, .034, .032)], "eye": (.083, .765, .640)},
    "lioness": small(CAT, 1.0, .955, 1.03), "lion": {**small(CAT, 1.08, 1.0, 1.10), "coat": "lion"}, "tiger": {**small(CAT, 1.0, .97, 1.04), "coat": "tiger"},
    "bear": BEAR,
    "mastiff": {**small(DOG, 1.05, 1.0, 1.28), "coat": "mastiff"}, "wolfhound": {**small(DOG, 1.12, 1.02, .92), "coat": "wolfhound"},
    "wolf": {**small(DOG, 1.06, 1.02, 1.08), "coat": "wolf", "tail": [(-.55, .67, .030), (-.66, .58, .050), (-.74, .46, .056), (-.79, .32, .022)]},
    "fox": {**small(DOG, .54, .60, .62), "coat": "fox", "tail": [(-.31, .355, .022), (-.42, .33, .044), (-.53, .29, .050), (-.63, .26, .016)], "faces": (1300, 500, 170)},
    "giraffe": dict(
        body=[(.62, 2.45, .30, .20), (.40, 2.44, .42, .28), (.05, 2.36, .40, .33), (-.32, 2.30, .34, .30), (-.60, 2.28, .29, .24), (-.76, 2.24, .20, .16)],
        neck=[(.56, 2.66, .33, .17), (.86, 3.12, .22, .12), (1.10, 3.64, .165, .095), (1.30, 4.16, .130, .080), (1.42, 4.56, .108, .072)],
        head=[(1.46, 4.66, .100, .080), (1.56, 4.65, .115, .090), (1.75, 4.52, .075, .060), (1.93, 4.40, .056, .052)],
        jaw=[(1.53, 4.55, .070, .052), (1.72, 4.43, .046, .042), (1.89, 4.345, .036, .040)],
        front=[(.46, 2.36, .20, .6), (.40, 1.72, .115, .85), (.44, .92, .070), (.43, .20, .054)], hind=[(-.56, 2.26, .24, .58), (-.42, 1.62, .150, .75), (-.71, 1.00, .068, .85), (-.685, .20, .054)],
        tail=[(-.90, 2.30, .036), (-.97, 1.95, .022), (-.98, 1.55, .018), (-.98, 1.25, .018)], hoof=(.17, .13, .082), wide=(.17, .165), melt=.026, voxel=.0185,
        more=[(0, (1.60, 4.76, .04, .05), (1.66, 4.70, .03, .04), "head"), (.13, (.48, 2.60, .16, .08), (.38, 2.16, .16, .09), "chest")], eye=(.086, 1.605, 4.67), eye_size=.023, coat="giraffe", cell=1024, faces=(2900, 900, 260)),
    "hippo": dict(
        body=[(.92, .92, .36, .32), (.62, .90, .50, .46), (.10, .85, .57, .58), (-.45, .86, .55, .57), (-.90, .90, .45, .47), (-1.14, .90, .30, .32)],
        neck=[(.94, 1.00, .38, .32), (1.12, 1.04, .34, .29), (1.26, 1.06, .30, .26)],
        head=[(1.32, 1.08, .26, .23), (1.46, 1.06, .235, .205), (1.70, .97, .19, .175), (1.94, .92, .185, .225)],
        jaw=[(1.42, .86, .17, .16), (1.66, .76, .12, .15), (1.88, .73, .105, .185)],
        front=[(.70, .80, .25, .7), (.66, .52, .165, .95), (.68, .30, .130), (.68, .13, .125)], hind=[(-.88, .84, .30, .66), (-.76, .52, .185, .9), (-.88, .30, .130), (-.86, .13, .125)],
        tail=[(-1.42, 1.02, .05), (-1.48, .84, .04), (-1.49, .70, .03)], hoof=(.06, .12, .150), wide=(.34, .34), soles="paw", melt=.036, voxel=.0185,
        more=[(.115, (1.50, 1.25, .055, .055), (1.55, 1.24, .05, .05), "head"), (.10, (1.96, 1.08, .06, .055), (2.02, 1.05, .05, .05), "head")], eye=(.168, 1.545, 1.262), eye_size=.022, coat="hippo", cell=512, faces=(2100, 740, 220)),
    "rhino": dict(
        body=[(.86, 1.10, .36, .30), (.58, 1.12, .50, .42), (.08, 1.06, .53, .52), (-.44, 1.08, .52, .53), (-.86, 1.14, .44, .43), (-1.08, 1.12, .29, .29)],
        neck=[(.86, 1.26, .38, .27), (1.06, 1.24, .32, .24), (1.24, 1.16, .26, .21)],
        head=[(1.30, 1.14, .23, .19), (1.44, 1.04, .205, .175), (1.66, .80, .145, .125), (1.82, .64, .125, .130)],
        jaw=[(1.40, .86, .13, .11), (1.60, .66, .085, .085), (1.74, .55, .065, .090)],
        front=[(.66, 1.05, .27, .66), (.62, .70, .175, .92), (.65, .38, .130), (.64, .15, .122)], hind=[(-.84, 1.10, .32, .62), (-.70, .70, .200, .85), (-.88, .40, .122), (-.84, .15, .120)],
        tail=[(-1.36, 1.28, .045), (-1.45, 1.00, .030), (-1.46, .76, .024)], hoof=(.07, .13, .145), wide=(.29, .29), soles="paw", melt=.034, voxel=.0185,
        more=[(0, (.66, 1.62, .15, .16), (.44, 1.58, .13, .16), "chest")], eye=(.168, 1.50, 1.055), eye_size=.021, coat="rhino", cell=512, faces=(2300, 780, 230)),
    "crocodile": dict(
        body=[(.78, .30, .13, .20), (.52, .31, .17, .28), (.10, .30, .18, .33), (-.34, .30, .175, .31), (-.72, .31, .15, .23), (-.90, .31, .12, .16)],
        neck=[(.84, .32, .130, .19), (.98, .33, .125, .18), (1.10, .34, .115, .17)],
        head=[(1.16, .355, .100, .165), (1.30, .345, .080, .135), (1.52, .315, .046, .085), (1.76, .305, .046, .075)],
        jaw=[(1.18, .27, .060, .150), (1.42, .255, .036, .095), (1.72, .255, .028, .062)],
        front=[(.58, .30, .095, .9), (.50, .22, .062), (.56, .12, .046), (.60, .05, .042)], hind=[(-.62, .30, .120, .9), (-.46, .22, .080), (-.62, .12, .052), (-.56, .05, .046)],
        tail=[(-1.05, .30, .120), (-1.45, .25, .090), (-1.90, .18, .062), (-2.45, .10, .022)], hoof=(.13, .045, .075), wide=(.40, .40), soles="paw", melt=.018, voxel=.0150,
        more=[(.075, (1.26, .425, .036, .034), (1.32, .410, .030, .030), "head"), (0, (-1.0, .40, .035, .03), (-1.9, .26, .035, .02), "tail_a")], eye=(.098, 1.300, .432), eye_size=.016, coat="crocodile", cell=512, faces=(2200, 760, 220)),
    "walrus": dict(
        body=[(.72, .74, .30, .30), (.46, .64, .42, .42), (.02, .48, .42, .50), (-.48, .36, .32, .42), (-.92, .26, .22, .28), (-1.16, .20, .15, .18)],
        neck=[(.72, .86, .33, .31), (.84, .99, .29, .28), (.92, 1.10, .25, .25)],
        head=[(.95, 1.15, .21, .20), (1.03, 1.14, .19, .185), (1.15, 1.06, .145, .16), (1.23, 1.01, .11, .145)],
        jaw=[(1.02, 1.00, .12, .12), (1.12, .95, .08, .10), (1.18, .93, .06, .08)],
        front=[(.50, .56, .16, .6), (.46, .34, .10, .7), (.52, .16, .075, .8), (.60, .06, .060)], hind=[(-.98, .24, .12, .6), (-1.06, .16, .08), (-1.20, .10, .060), (-1.30, .05, .050)],
        tail=[(-1.22, .20, .10), (-1.30, .16, .07), (-1.36, .12, .04)], hoof=(.26, .050, .125), wide=(.42, .16), soles="paw", melt=.032, voxel=.0180,
        eye=(.162, 1.10, 1.185), eye_size=.018, coat="walrus", cell=512, faces=(1900, 700, 210)),
    "rabbit": dict(
        body=[(.10, .115, .050, .042), (.05, .115, .062, .052), (-.03, .125, .072, .064), (-.10, .120, .074, .070), (-.145, .105, .050, .050)],
        neck=[(.10, .135, .046, .038), (.13, .155, .038, .034), (.15, .172, .034, .031)],
        head=[(.155, .178, .036, .032), (.178, .176, .036, .031), (.205, .163, .025, .023), (.220, .156, .019, .019)],
        jaw=[(.172, .155, .022, .020), (.195, .145, .015, .016), (.212, .142, .011, .012)],
        front=[(.075, .110, .032, .6), (.065, .075, .018), (.080, .042, .012), (.080, .018, .011)], hind=[(-.095, .115, .055, .55), (-.035, .070, .036, .7), (-.120, .040, .014), (-.060, .014, .013)],
        tail=[(-.165, .135, .022), (-.175, .140, .020), (-.180, .143, .012)], hoof=(.035, .016, .013), wide=(.026, .042), soles="paw", melt=.0055, voxel=.0036,
        eye=(.0275, .186, .184), eye_size=.0060, coat="rabbit", cell=512, faces=(900, 380, 140)),
    # Birds: wings take the place of the front legs.
    "chicken": dict(
        body=[(.10, .235, .062, .052), (.05, .225, .080, .068), (-.03, .225, .082, .075), (-.10, .245, .062, .055), (-.15, .265, .036, .032)],
        neck=[(.095, .270, .050, .040), (.125, .315, .034, .029), (.140, .360, .025, .023)],
        head=[(.145, .380, .025, .023), (.158, .384, .025, .022), (.178, .380, .012, .011), (.192, .374, .006, .006)],
        front=None, hind=[(-.02, .205, .052, .6), (.015, .130, .026), (-.02, .075, .0085), (-.012, .018, .0085)],
        tail=[(-.165, .285, .022), (-.195, .310, .016), (-.215, .330, .008)], hoof=(.050, .012, .012), wide=(.0, .038), soles="paw", melt=.007, voxel=.0045, legs=("hr", "hl"), wings=((.060, .055, .255), .085, (-.045, .245)),
        eye=(.0205, .164, .388), eye_size=.0052, coat="chicken", cell=512, faces=(900, 380, 140)),
    "gull": dict(
        body=[(.16, .02, .040, .038), (.08, .01, .062, .058), (-.04, .00, .064, .062), (-.16, .01, .044, .042), (-.24, .02, .022, .026)],
        neck=[(.17, .03, .040, .038), (.205, .042, .036, .034), (.225, .048, .034, .032)],
        head=[(.235, .050, .034, .031), (.258, .050, .032, .029), (.290, .040, .013, .012), (.318, .034, .007, .007)],
        front=None, hind=[(-.10, -.02, .020), (-.12, -.04, .010), (-.16, -.05, .006), (-.19, -.05, .006)],
        tail=[(-.26, .022, .016), (-.29, .022, .012), (-.32, .022, .006)], hoof=(.03, .01, .010), wide=(0, .025), soles="paw", melt=.008, voxel=.0050, legs=(), wings=((.050, .07, .035), .30, (.10, .045)),
        eye=(.0285, .264, .060), eye_size=.0052, coat="gull", cell=512, faces=(700, 300, 110)),
    # Everything that swims.
    "tuna": dict(
        body=[(.42, 0, .110, .075), (.24, 0, .150, .105), (.00, 0, .155, .112), (-.26, 0, .120, .085), (-.50, 0, .070, .048), (-.70, 0, .030, .020)],
        neck=[(.44, 0, .105, .072), (.50, 0, .094, .064), (.56, -.002, .080, .054)], head=[(.58, -.003, .074, .050), (.64, -.006, .058, .038), (.70, -.010, .036, .024), (.735, -.012, .018, .012)],
        front=None, hind=[(-.1, 0, .02), (-.1, -.02, .02), (-.1, -.03, .02), (-.1, -.04, .02)], tail=[(-.74, 0, .018), (-.80, 0, .012), (-.84, 0, .008)], melt=.012, voxel=.0090, legs=(),
        eye=(.034, .645, .012), eye_size=.0120, coat="tuna", cell=512, faces=(700, 300, 110)),
    "shark": dict(
        body=[(.90, 0, .20, .18), (.55, 0, .27, .24), (.05, 0, .28, .25), (-.50, .01, .21, .18), (-.98, .03, .12, .095), (-1.36, .05, .055, .045)],
        neck=[(.94, 0, .19, .18), (1.08, .01, .17, .17), (1.20, .02, .145, .155)], head=[(1.24, .02, .135, .15), (1.38, .02, .105, .125), (1.52, .03, .070, .090), (1.62, .035, .036, .046)], jaw=[(1.22, -.075, .055, .10), (1.34, -.065, .038, .075), (1.42, -.055, .022, .045)],
        front=None, hind=[(-.1, 0, .02), (-.1, -.02, .02), (-.1, -.03, .02), (-.1, -.04, .02)], tail=[(-1.44, .06, .040), (-1.54, .07, .028), (-1.62, .10, .018)], melt=.022, voxel=.0160, legs=(),
        eye=(.108, 1.405, .055), eye_size=.0150, coat="shark", cell=512, faces=(1100, 430, 150)),
    "whale": dict(
        body=[(1.9, 0, .92, .86), (.9, .02, 1.12, 1.04), (-.6, .04, 1.05, .96), (-2.2, .08, .74, .64), (-3.7, .12, .42, .34), (-4.9, .16, .22, .17)],
        neck=[(2.1, 0, .90, .84), (2.7, .0, .82, .78), (3.2, .02, .72, .70)], head=[(3.3, .03, .70, .69), (4.0, .06, .52, .56), (4.7, .10, .34, .40), (5.2, .12, .20, .24)], jaw=[(3.2, -.36, .44, .66), (4.0, -.28, .34, .54), (4.9, -.12, .20, .30)],
        front=None, hind=[(-.1, 0, .02), (-.1, -.02, .02), (-.1, -.03, .02), (-.1, -.04, .02)], tail=[(-5.2, .17, .17), (-5.6, .18, .12), (-5.9, .19, .07)], melt=.085, voxel=.0600, legs=(),
        eye=(.555, 3.72, -.14), eye_size=.045, coat="whale", cell=1024, faces=(1900, 680, 210)),
}.items():
    beast(name, **own)
