"""Skeletons and movements, made with numbers only.

Everything is in game units with z up; living beings look towards -y, so their right hand is at -x.
A pose does not turn every bone by hand: it says where hands and feet are, and the elbows and knees follow.
"""
import math

import numpy as np

UP = np.array((0.0, 0.0, 1.0))


def vec(*v):
    return np.array(v, dtype=float)


def unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else np.array((0.0, 0.0, 1.0))


def turn(x=0.0, y=0.0, z=0.0):
    """Rotation matrix from degrees: first around x, then y, then z."""
    a, b, c = (math.radians(v) for v in (x, y, z))
    rx = np.array(((1, 0, 0), (0, math.cos(a), -math.sin(a)), (0, math.sin(a), math.cos(a))))
    ry = np.array(((math.cos(b), 0, math.sin(b)), (0, 1, 0), (-math.sin(b), 0, math.cos(b))))
    rz = np.array(((math.cos(c), -math.sin(c), 0), (math.sin(c), math.cos(c), 0), (0, 0, 1)))
    return rz @ ry @ rx


def frame(axis, hint):
    """Rotation whose z axis is `axis` and whose y axis points roughly along `hint`."""
    z = unit(axis)
    x = np.cross(hint, z)
    if np.linalg.norm(x) < 1e-5:
        x = np.cross(vec(1, 0.01, 0), z)
    x = unit(x)
    return np.column_stack((x, np.cross(z, x), z))


def place(rotation, origin):
    m = np.eye(4)
    m[:3, :3] = rotation
    m[:3, 3] = origin
    return m


# People ----------------------------------------------------------------------------------------------------------------

HUMAN = ("pelvis", "spine", "chest", "neck", "head", "arm_r", "fore_r", "hand_r", "arm_l", "fore_l", "hand_l", "thigh_r", "shin_r", "foot_r",
         "thigh_l", "shin_l", "foot_l", "weapon_r", "weapon_l", "shield", "cape_a", "cape_b", "load", "string")
BONE = {name: i for i, name in enumerate(HUMAN)}

HIP = 2.02
UPPER_ARM, FOREARM, HAND = 0.64, 0.60, 0.20
THIGH, SHIN, ANKLE = 0.93, 0.92, 0.17
SHOULDER = vec(0.405, 0.03, 0.445)        # relative to the chest bone, for the left side
HIP_JOINT = vec(0.19, 0.0, -0.02)
CHEST_AT, NECK_AT, HEAD_AT = vec(0, 0.02, 0.38), vec(0, 0.03, 0.57), vec(0, -0.01, 0.15)
SPINE_AT = vec(0, 0.0, 0.22)

# Values of a pose. Positions are in the space of the figure, directions need no certain length.
BASE = {
    "pel": (0, 0, 0), "pel_r": (0, 0, 0), "spine": (0, 0, 0), "chest": (0, 0, 0), "neck": (0, 0, 0), "head": (0, 0, 0),
    "hr": (-0.62, -0.10, 1.95), "er": (-0.5, 0.9, -0.2), "ar": (0.0, -1.0, 0.1), "pr": (1.0, 0.0, 0.0),
    "hl": (0.62, -0.10, 1.95), "el": (0.5, 0.9, -0.2), "al": (0.0, -1.0, 0.1), "pl": (-1.0, 0.0, 0.0),
    "fr": (-0.24, 0.0, 0.0), "fr_r": (0, 0, -8), "kr": (-0.12, -1, 0),
    "fl": (0.24, 0.0, 0.0), "fl_r": (0, 0, 8), "kl": (0.12, -1, 0),
    "shield": (0.85, -0.45, 0.05), "shield_at": (0.0, 0.0, 0.0), "shield_up": (0, 0, 1),
    "cape": (6, 0, 0), "cape2": (4, 0, 0), "load": (0, 0, 0), "load_r": (0, 0, 0), "load_on": 0.0, "string": 0.0,
    # Zero hides what the hand holds, for example a javelin that has just been thrown.
    "on_r": 1.0, "on_l": 1.0,
}


def limb(root, goal, hint, upper, lower):
    """Two bones from `root` towards `goal`; the joint bends towards `hint`. Returns the joint and the reached end."""
    way = goal - root
    distance = min(max(np.linalg.norm(way), abs(upper - lower) + 1e-3), upper + lower - 1e-3)
    along = unit(way)
    side = hint - along * np.dot(hint, along)
    side = unit(side) if np.linalg.norm(side) > 1e-5 else unit(np.cross(along, vec(1, 0, 0)))
    a = (upper * upper - lower * lower + distance * distance) / (2 * distance)
    joint = root + along * a + side * math.sqrt(max(upper * upper - a * a, 0.0))
    return joint, root + along * distance, side


def solve(pose, seat=None):
    """Matrices of all bones of a person. `seat`: matrix of the mount that carries the hips."""
    p = {k: np.asarray(v, dtype=float) for k, v in {**BASE, **pose}.items()}
    world = np.eye(4) if seat is None else seat
    out = {}
    pelvis = world @ place(turn(*p["pel_r"]), vec(0, 0, HIP) + p["pel"])
    out["pelvis"] = pelvis
    out["spine"] = pelvis @ place(turn(*p["spine"]), SPINE_AT)
    out["chest"] = out["spine"] @ place(turn(*p["chest"]), CHEST_AT)
    out["neck"] = out["chest"] @ place(turn(*p["neck"]), NECK_AT)
    out["head"] = out["neck"] @ place(turn(*p["head"]), HEAD_AT)
    chest = out["chest"]
    turned = world[:3, :3]
    for side, sign in (("r", -1.0), ("l", 1.0)):
        shoulder = (chest @ np.append(SHOULDER * vec(sign, 1, 1), 1))[:3]
        goal = (world @ np.append(p["h" + side], 1))[:3]
        # The shoulder gives way a little when somebody reaches far.
        reach = goal - shoulder
        far = np.linalg.norm(reach) - (UPPER_ARM + FOREARM) * 0.96
        if far > 0:
            shoulder = shoulder + unit(reach) * min(far, 0.16)
        elbow, wrist, bend = limb(shoulder, goal, turned @ p["e" + side], UPPER_ARM, FOREARM)
        out["arm_" + side] = place(frame(elbow - shoulder, -bend), shoulder)
        out["fore_" + side] = place(frame(wrist - elbow, -bend), elbow)
        axis, palm = turned @ p["a" + side], turned @ p["p" + side]
        # The fingers close around the shaft, so the hand stands across it.
        straight = unit(wrist - elbow)
        out["hand_" + side] = place(frame(unit(straight + 0.35 * unit(palm)), palm), wrist)
        grip = wrist + straight * HAND * 0.62
        # The edge of a blade and the head of an axe look away from the forearm (-y), the palm lies on its flat side.
        out["weapon_" + side] = place(frame(axis, -sign * np.cross(axis, palm)) * float(p["on_" + side]), grip)
        if side == "l":
            normal, up = turned @ p["shield"], turned @ p["shield_up"]
            middle = (elbow + wrist) / 2 * 0.35 + wrist * 0.65 + unit(normal) * 0.12 + turned @ p["shield_at"]
            y = -unit(normal)
            x = unit(np.cross(y, up))
            out["shield"] = place(np.column_stack((x, y, np.cross(x, y))), middle)
    for side, sign in (("r", -1.0), ("l", 1.0)):
        hip = (pelvis @ np.append(HIP_JOINT * vec(sign, 1, 1), 1))[:3]
        foot = place(turn(*p["f" + side + "_r"]), p["f" + side] + vec(0, 0, 0))
        ankle = (world @ foot @ np.append(vec(0, 0.02, ANKLE), 1))[:3]
        knee, ankle, bend = limb(hip, ankle, turned @ p["k" + side], THIGH, SHIN)
        out["thigh_" + side] = place(frame(knee - hip, -bend), hip)
        out["shin_" + side] = place(frame(ankle - knee, -bend), knee)
        out["foot_" + side] = place(turned @ foot[:3, :3], ankle)
    out["cape_a"] = chest @ place(turn(-p["cape"][0], p["cape"][1], p["cape"][2]), vec(0, 0.22, 0.46))
    out["cape_b"] = out["cape_a"] @ place(turn(-p["cape2"][0], p["cape2"][1], p["cape2"][2]), vec(0, 0.02, -0.85))
    # Loads hang on the chest or lie in the hands.
    between = (out["weapon_r"][:3, 3] + out["weapon_l"][:3, 3]) / 2
    on_chest = chest @ place(turn(*p["load_r"]), p["load"])
    share = float(p["load_on"])
    out["load"] = place(on_chest[:3, :3], on_chest[:3, 3] * (1 - share) + (between + turned @ p["load"]) * share)
    # Middle of the string of the bow, or whatever moves on a crossbow.
    pulled = float(p["string"])
    bow = out["weapon_l"]
    rest = (bow @ vec(0, 0.42, 0, 1))[:3]
    out["string"] = place(bow[:3, :3], rest * (1 - pulled) + out["weapon_r"][:3, 3] * pulled)
    return out


# Movements -------------------------------------------------------------------------------------------------------------


def blend(a, b, t):
    keys = set(a) | set(b)
    return {k: np.asarray(a.get(k, BASE.get(k, 0.0)), float) * (1 - t) + np.asarray(b.get(k, BASE.get(k, 0.0)), float) * t for k in keys}


def ease(t):
    return t * t * (3 - 2 * t)


class Clip:
    """A movement: keys are (share of the time, pose[, how the way there goes])."""

    def __init__(self, name, seconds, keys, base=None, loops=True, hit=0.0, stride=0.0, fps=20, seat=None):
        self.name, self.seconds, self.loops, self.hit, self.stride, self.fps = name, seconds, loops, hit, stride, fps
        self.frames = max(2, round(seconds * fps))
        self.base = base or {}
        self.keys, self.seat = keys, seat

    def pose(self, t):
        """Pose at a share of the time between 0 and 1."""
        if callable(self.keys):
            return {**self.base, **self.keys(t)}
        keys = [(k[0], {**self.base, **k[1]}, k[2] if len(k) > 2 else ease) for k in self.keys]
        if self.loops:
            keys = keys + [(keys[0][0] + 1.0, keys[0][1], keys[0][2])]
            if t < keys[0][0]:
                t += 1.0
        for (t0, a, _), (t1, b, way) in zip(keys, keys[1:]):
            if t0 <= t <= t1:
                return blend(a, b, way((t - t0) / max(t1 - t0, 1e-6)))
        return keys[-1][1]

    def times(self):
        count = self.frames if self.loops else self.frames - 1
        return [i / count for i in range(self.frames)]


def snap(t):
    """Slow start, sudden end: the way a stroke goes."""
    return t ** 2.6


def drop(t):
    return t * t


def soft(t):
    return 1 - (1 - t) ** 2


def wave(t, phase=0.0, k=1):
    return math.sin(2 * math.pi * (k * t + phase))


def step(t, length, lift, stance=0.56, side=-1.0, width=0.2, toe=26.0):
    """Place and turn of a foot during a walk. The foot touches the ground at t = 0 in front."""
    t %= 1.0
    if t < stance:
        s = t / stance
        y = -length / 2 + length * s
        pitch = -14 * (1 - s / 0.18) if s < 0.18 else (toe * ((s - 0.62) / 0.38) ** 1.6 if s > 0.62 else 0.0)
        z = 0.02 if pitch <= 0 else 0.30 * math.sin(math.radians(pitch)) + 0.02
    else:
        s = (t - stance) / (1 - stance)
        y = length / 2 - length * ease(s)
        z = lift * math.sin(math.pi * s ** 0.8) + 0.30 * math.sin(math.radians(toe)) * (1 - s)
        pitch = toe * 1.5 * (1 - s) ** 0.8 * (1 if s < 0.8 else (1 - s) / 0.2) - 14 * max(0.0, s - 0.6) / 0.4
    return (side * width, y, z), (pitch, 0, side * 5)


def walk(length=2.3, lift=0.34, bob=0.09, lean=6.0, swing=0.55, arms=True, twist=9.0, hands=1.95, stance=0.56, toe=26.0, cape=22.0, low=0.13):
    """Walking if both feet are ever on the ground together (`stance` above one half), otherwise running."""
    rise = 1.0 if stance > 0.5 else -1.0
    def pose(t):
        fr, fr_r = step(t, length, lift, stance, -1.0, toe=toe)
        fl, fl_r = step(t + 0.5, length, lift, stance, 1.0, toe=toe)
        c = math.cos(2 * math.pi * t)
        out = {
            "pel": (-0.05 * wave(t, 0.0), -0.02, -low + rise * bob * math.cos(4 * math.pi * (t - stance / 2))), "pel_r": (lean * 0.4, 2.5 * wave(t), -twist * 0.6 * c),
            "spine": (lean * 0.3, -2 * wave(t), twist * 0.5 * c), "chest": (lean * 0.3, 0, twist * 0.9 * c), "head": (-lean * 0.8, 0, -twist * 0.8 * c),
            "fr": fr, "fr_r": fr_r, "fl": fl, "fl_r": fl_r,
            "cape": (cape + 5 * wave(t, 0.1, 2), 3 * wave(t), 0), "cape2": (cape * 0.5 + 9 * wave(t, -0.1, 2), 4 * wave(t, -0.1), 0),
        }
        if arms:
            for side, sign in (("r", -1.0), ("l", 1.0)):
                # Arms swing against the legs; in front they are higher.
                s = (c if side == "r" else -c)
                out["h" + side] = (sign * (0.60 - 0.12 * max(0.0, -s)), -0.12 + swing * s, hands + 0.22 * swing * max(0.0, -s) + 0.05 * abs(s))
                out["e" + side] = (sign * 0.35, 1.0, -0.35)
        return out
    return pose


def over(function, more):
    """The same movement with other values, given as a pose or a function of the time."""
    def pose(t):
        base = function(t)
        extra = more(t) if callable(more) else more
        return {**base, **extra}
    return pose
