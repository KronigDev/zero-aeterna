"""All movements of every animal: name of the kind -> list of clips."""
import functools
import math

import numpy as np

from beasts import GAITS, KINDS, STAND, UNITS, dying, feeding, move, resting
import rig
from rig import soft, wave

Clip = functools.partial(rig.Clip, base=STAND)

CLIPS = {}


def bite(reach=.16, down=14.0):
    """A lunge with open jaws."""
    back = {"body": (0, .05, -.04), "neck_a": (-10, 0, 0), "head_r": (-8, 0, 0), "jaw_r": (4, 0, 0)}
    lunge = {"body": (0, -reach, -.02), "body_r": (4, 0, 0), "neck_a": (down, 0, 0), "head_r": (-10, 0, 0), "jaw_r": (26, 0, 0)}
    shut = {**lunge, "jaw_r": (0, 0, 0), "head_r": (6, 0, 12)}
    return [(0.0, {}), (0.28, back), (0.44, lunge, lambda t: t ** 2), (0.52, shut), (0.70, {**shut, "head_r": (6, 0, -12)})]


def butt(down=34.0, toss=-30.0):
    """Horns down and up again."""
    low = {"body": (0, .06, -.05), "body_r": (3, 0, 0), "neck_a": (down, 0, 0), "head_r": (18, 0, 0)}
    push = {"body": (0, -.18, -.02), "body_r": (2, 0, 0), "neck_a": (down * .8, 0, 0), "head_r": (12, 0, 0)}
    up = {"body": (0, -.12, 0), "neck_a": (toss, 0, 6), "head_r": (-16, 0, 8)}
    return [(0.0, {}), (0.26, low), (0.42, push, lambda t: t ** 2), (0.56, up, soft), (0.75, {"neck_a": (-8, 0, 0)})]


def swipe():
    """A blow with the paw of a big cat or a bear."""
    raised = {"body": (0, .04, .02), "body_r": (-14, 0, 0), "fr": (-.08, -.22, .55), "fr_c": 40, "neck_a": (-6, 0, 0), "jaw_r": (22, 0, 0)}
    hit = {"body": (0, -.12, 0), "body_r": (-3, 0, 0), "fr": (.12, -.42, .22), "fr_c": 10, "neck_a": (6, 0, -8), "jaw_r": (26, 0, 0)}
    return [(0.0, {}), (0.30, raised), (0.45, hit, lambda t: t ** 2), (0.62, {**hit, "fr": (.05, -.15, .02)}), (0.80, {})]


def stomp():
    """An elephant throws up its head and strikes with tusks and trunk."""
    up = {"body": (0, .04, .02), "body_r": (-6, 0, 0), "neck_a": (-14, 0, 0), "head_r": (-12, 0, 0), "trunk_a": (-70, 0, 0), "trunk_b": (-40, 0, 0), "trunk_c": (-40, 0, 0), "ears_r": (0, 0, 0), "jaw_r": (16, 0, 0), "fr": (0, -.10, .22), "fr_c": 20}
    down = {"body": (0, -.10, -.02), "body_r": (5, 0, 0), "neck_a": (16, 0, 10), "head_r": (14, 0, 6), "trunk_a": (-20, 0, 12), "trunk_b": (10, 0, 14), "trunk_c": (20, 0, 14), "fr": (0, -.12, 0)}
    return [(0.0, {}), (0.32, up), (0.48, down, lambda t: t ** 2), (0.64, {**down, "neck_a": (4, 0, -10), "trunk_a": (-26, 0, -14)}), (0.82, {})]


TROT = ("trot", .90, .15, dict(bob=.034, pitch=1.6, nod=3, tail=16, stance=.37))


def clips(name, walk, run, feed=(40, 12, -30), rest=0.0, attack=None, seconds=(1.1, .62), death=1.2, hit=.45, extra=(), trot=TROT, brisk=None):
    """`walk`, `trot` and `run` are (gait, length of a step as a share of the height, lift, other values).
    Units of the game are much faster than real animals walk, so the display chooses the gait by the speed."""
    b = KINDS[name]
    high = b.joints["body"][2] * UNITS * b.size
    out = [Clip("idle", 6.0, resting(rest)), Clip("feed", 4.0, feeding(*feed) if isinstance(feed, tuple) else feed)]
    for label, (gait, length, lift, more), time in (("walk", walk, seconds[0]), ("trot", trot, brisk or (seconds[0] * .28 + seconds[1] * .52)), ("run", run, seconds[1])):
        stance = more.get("stance") or GAITS[gait]["stance"]
        out.append(Clip(label, time, move(gait, length, lift, **more), stride=length * high / stance))
    out.append(Clip("death", death, dying(), loops=False))
    if attack:
        out.append(Clip("melee", 1.0, attack, hit=hit))
    CLIPS[name] = out + list(extra)


W, G = dict(bob=.012, pitch=1.2, nod=4), dict(bob=.055, pitch=5.5, neck=14, nod=6, tail=34, flex=5, fold=70)
clips("horse", ("walk", .74, .11, W), ("gallop", .95, .20, G), (58, 22, -46), seconds=(1.15, .56))
clips("donkey", ("walk", .68, .10, W), ("gallop", .88, .17, dict(bob=.050, pitch=5, neck=12, nod=5, tail=20, flex=4, fold=64)), (58, 22, -46), seconds=(1.05, .60))
clips("zebra", ("walk", .74, .11, W), ("gallop", .95, .20, G), (58, 22, -46), seconds=(1.05, .52))
clips("camel", ("pace", .70, .10, dict(bob=.014, pitch=1.5, nod=6, roll=2)), ("gallop", .95, .18, dict(bob=.050, pitch=5, neck=8, nod=8, tail=20, flex=3, fold=60)), (52, 36, -40), seconds=(1.35, .66), trot=("pace", .92, .17, dict(bob=.036, pitch=2.5, nod=7, roll=3, stance=.40)))
for n in ("elephant_african", "elephant_asian"):
    clips(n, ("walk", .46, .07, dict(bob=.010, pitch=.8, nod=3, roll=1.4, fold=26, hind_fold=.9)), ("walk", .84, .15, dict(bob=.030, pitch=1.8, nod=6, roll=2.0, fold=40, hind_fold=.9, stance=.42)), (6, 2, -4), attack=stomp(), seconds=(1.6, .66), death=1.8, hit=.48, trot=("walk", .74, .12, dict(bob=.022, pitch=1.4, nod=5, roll=2.0, fold=36, hind_fold=.9, stance=.48)), brisk=.92)
for n in ("cow", "bull", "zebu", "sanga", "muskox"):
    clips(n, ("walk", .54, .09, dict(bob=.010, pitch=1, nod=3)), ("gallop", .80, .15, dict(bob=.045, pitch=5, neck=8, nod=5, tail=30, flex=3, fold=60)), (48, 12, -10), attack=butt(), seconds=(1.25, .62))
clips("wildebeest", ("walk", .54, .09, dict(bob=.010, pitch=1, nod=3)), ("gallop", .92, .18, dict(bob=.055, pitch=6, neck=8, nod=5, tail=34, flex=4, fold=66)), (48, 12, -10), attack=butt(), seconds=(1.15, .54))
clips("deer", ("walk", .60, .12, dict(bob=.014, pitch=1.2, nod=5)), ("bound", 1.15, .28, dict(bob=.120, pitch=7, neck=8, nod=5, tail=50, flex=7, fold=78)), (62, 26, -40), seconds=(.95, .54))
clips("gazelle", ("walk", .60, .12, dict(bob=.014, pitch=1.2, nod=5)), ("bound", 1.25, .32, dict(bob=.150, pitch=8, neck=6, nod=5, tail=40, flex=8, fold=80)), (62, 26, -40), seconds=(.80, .48))
clips("goat", ("walk", .58, .11, dict(bob=.014, pitch=1.2, nod=4)), ("bound", .95, .24, dict(bob=.090, pitch=7, neck=6, nod=5, flex=5, fold=70)), (62, 20, -40), attack=butt(40), seconds=(.82, .46))
clips("sheep", ("walk", .54, .10, dict(bob=.014, pitch=1.2, nod=4)), ("bound", .82, .20, dict(bob=.075, pitch=7, neck=6, nod=5, flex=4, fold=64)), (58, 20, -34), seconds=(.82, .46))
clips("pig", ("walk", .56, .10, dict(bob=.014, pitch=1.2, nod=3)), ("gallop", .85, .16, dict(bob=.060, pitch=6, nod=4, flex=4, fold=60)), (24, 8, 4), attack=bite(.2, 8), seconds=(.78, .42))
clips("boar", ("walk", .56, .10, dict(bob=.014, pitch=1.2, nod=3)), ("gallop", .95, .18, dict(bob=.070, pitch=6, nod=4, flex=5, fold=64)), (24, 8, 4), attack=butt(22, -22), seconds=(.80, .42))
for n in ("lion", "lioness", "tiger"):
    clips(n, ("walk", .68, .10, dict(bob=.012, pitch=1.4, nod=3, neck=8, low=.02)), ("bound", 1.30, .22, dict(bob=.075, pitch=7, neck=10, nod=4, tail=46, flex=13, fold=62)), (44, 10, -14), attack=swipe(), seconds=(1.05, .52))
clips("bear", ("walk", .58, .09, dict(bob=.014, pitch=1.4, nod=4, roll=2, fold=36)), ("bound", .95, .17, dict(bob=.065, pitch=8, neck=8, nod=5, flex=9, fold=54)), (36, 10, -8), attack=swipe(), seconds=(1.2, .60))
for n in ("mastiff", "wolfhound", "wolf", "fox"):
    clips(n, ("walk", .72, .11, dict(bob=.014, pitch=1.2, nod=3, tail=8)), ("bound", 1.40, .24, dict(bob=.085, pitch=7, neck=12, nod=4, tail=36, flex=13, fold=66)), (52, 16, -20), attack=bite(), seconds=(.62, .42))
clips("giraffe", ("pace", .46, .08, dict(bob=.012, pitch=1.0, nod=4)), ("gallop", .70, .13, dict(bob=.035, pitch=4, neck=8, nod=8, tail=24, flex=2, fold=50)), (20, 14, 8), seconds=(1.7, .90))
clips("hippo", ("walk", .50, .08, dict(bob=.012, pitch=1.0, nod=3, fold=26, hind_fold=.9)), ("trot", .66, .12, dict(bob=.030, pitch=1.5, nod=4, fold=30, hind_fold=.9)), (24, 6, 6), attack=bite(.18, 6), seconds=(1.3, .62), death=1.5)
clips("rhino", ("walk", .50, .08, dict(bob=.010, pitch=1.0, nod=3, fold=28, hind_fold=.9)), ("gallop", .72, .13, dict(bob=.040, pitch=4, nod=5, tail=30, flex=2, fold=44)), (18, 4, 2), attack=butt(20, -26), seconds=(1.35, .66), death=1.5)


def slither(length, lift, bend):
    """Lizards bend their whole body from side to side."""
    base = move("trot", length, lift, fold=18, bob=.0, pitch=0, nod=0)
    def pose(t):
        out = base(t)
        s = lambda p: wave(t, p)
        out.update({"chest_r": (0, 0, bend * s(0)), "neck_a": (0, 0, bend * .3 * s(-.1)), "neck_b": (0, 0, 0), "head_r": (0, 0, -bend * .9 * s(0)), "hips_r": (0, 0, -bend * s(.05)), "tail_a": (0, 0, bend * 1.6 * s(.25)), "tail_b": (0, 0, bend * 1.8 * s(.12)), "tail_c": (0, 0, bend * 2.0 * s(.0)), "body_r": (0, 0, 0)})
        return out
    return pose


def basking(t):
    return {"body": (0, 0, .02 * wave(t, 0, 2)), "head_r": (0, 0, 5 * wave(t)), "jaw_r": (10 * max(0, wave(t, .3)) ** 2, 0, 0), "tail_a": (0, 0, 4 * wave(t, .1)), "tail_b": (0, 0, 6 * wave(t)), "tail_c": (0, 0, 8 * wave(t, -.1))}


b = KINDS["crocodile"]
high = b.joints["body"][2] * UNITS
snap = [(0.0, {}), (0.30, {"body": (0, .1, 0), "jaw_r": (38, 0, 0), "head_r": (-10, 0, 0)}), (0.42, {"body": (0, -.7, 0), "jaw_r": (34, 0, 0)}, lambda t: t ** 2), (0.50, {"body": (0, -.6, 0), "jaw_r": (0, 0, 0), "head_r": (0, 0, 14)}), (0.66, {"body": (0, -.3, 0), "head_r": (0, 0, -14)})]
dead = {"loose": 1.0, "body_r": (0, 172, 0), "body": (0, 0, -.45), "tail_a": (0, 0, 18), "head_r": (6, 0, 8)}
CLIPS["crocodile"] = [Clip("idle", 6.0, basking), Clip("feed", 4.0, basking), Clip("walk", 1.3, slither(1.1, .22, 12), stride=1.1 * high / .44), Clip("run", .60, slither(1.9, .30, 14), stride=1.9 * high / .44),
                      Clip("death", 1.4, [(0, {}), (.4, {"jaw_r": (30, 0, 0), "head_r": (-12, 0, 0)}), (.8, dead), (1.0, dead)], loops=False), Clip("melee", .9, snap, hit=.45)]


def hauling(length, up):
    """A walrus throws itself forward on its flippers."""
    def pose(t):
        a = math.sin(2 * math.pi * t)
        return {"body": (0, 0, up * max(a, 0)), "body_r": (-9 * max(a, 0) + 3, 0, 0), "neck_a": (8 * a, 0, 0), "hips_r": (8 * a, 0, 0), "tail_a": (-6 * a, 0, 0), "tail_b": (-8 * a, 0, 0),
                "fr": (0, -length * .5 * math.cos(2 * math.pi * t), .10 * max(-a, 0)), "fl": (0, -length * .5 * math.cos(2 * math.pi * t), .10 * max(-a, 0)), "hr": (0, -length * .3 * math.cos(2 * math.pi * t), 0), "hl": (0, -length * .3 * math.cos(2 * math.pi * t), 0)}
    return pose


high = KINDS["walrus"].joints["body"][2] * UNITS
rest = resting(0, 3)
CLIPS["walrus"] = [Clip("idle", 6.0, rest), Clip("feed", 4.0, rest), Clip("walk", 1.2, hauling(.5, .16), stride=1.0 * high), Clip("run", .7, hauling(.7, .22), stride=1.4 * high), Clip("death", 1.2, [(0, {}), (.3, {"neck_a": (-14, 0, 0)}), (.8, {"loose": 1, "body_r": (0, 50, 0), "body": (.3, 0, -.12), "neck_a": (26, 0, 0)}), (1, {"loose": 1, "body_r": (0, 50, 0), "body": (.3, 0, -.12), "neck_a": (30, 0, 0)})], loops=False),
                   Clip("melee", 1.1, [(0, {}), (.3, {"neck_a": (-26, 0, 0), "head_r": (-14, 0, 0), "jaw_r": (16, 0, 0)}), (.45, {"neck_a": (24, 0, 0), "head_r": (22, 0, 0), "body": (0, -.12, 0)}, lambda t: t ** 2), (.65, {"neck_a": (10, 0, 0)})], hit=.45)]


def hop(length, up):
    base = move("hop", length, .35, fold=50, bob=up, pitch=12, nod=6, flex=16)
    return base


high = KINDS["rabbit"].joints["body"][2] * UNITS
CLIPS["rabbit"] = [Clip("idle", 5.0, resting(-6, 0)), Clip("feed", 3.0, feeding(26, 10, -6)), Clip("walk", .62, hop(1.5, .28), stride=1.5 * high / .40), Clip("run", .36, hop(2.8, .55), stride=2.8 * high / .25), Clip("death", .8, dying(), loops=False)]


# Birds -----------------------------------------------------------------------------------------------------------------


def strut(length, lift, bob=.02, lean=0.0, wings=0.0):
    def pose(t):
        out = {}
        for leg, phase in (("hr", 0.0), ("hl", .5)):
            from beasts import tread
            out[leg], out[leg + "_c"], out[leg + "_h"] = tread(t - phase, length, lift, .62, 40, False)
        jerk = ((t * 2) % 1.0)
        forth = -.5 + (jerk / .6 if jerk < .6 else 1 - (jerk - .6) / .4)
        out.update({"body": (0, 0, bob * math.cos(4 * math.pi * t)), "body_r": (lean, 3 * wave(t), 0), "neck_a": (lean + 16 * forth, 0, 0), "neck_b": (-10 * forth, 0, 0), "head_r": (-lean * 2 - 6 * forth, 0, 0), "tail_a": (4 * wave(t, 0, 2), 0, 0), "wing": (0, wings * abs(wave(t, 0, 2)), 0)})
        return out
    return pose


def peck(t):
    k = (t * 4) % 1.0
    down = max(0.0, math.sin(math.pi * min(k / .55, 1))) if t < .75 else 0.0
    return {"body_r": (26 * down, 0, 0), "neck_a": (62 * down, 0, 0), "neck_b": (30 * down, 0, 0), "head_r": (-20 * down, 0, 0), "tail_a": (6 * down, 0, 0)}


def glance(t):
    s = [0, 38, 38, -30, -30, 0, 20][int(t * 7) % 7]
    return {"head_r": (0, 0, s), "neck_a": (2 * wave(t, 0, 3), 0, s * .3), "tail_a": (3 * wave(t, 0, 2), 0, 0)}


high = KINDS["chicken"].joints["body"][2] * UNITS
lying = {"loose": 1.0, "body_r": (0, 86, 0), "body": (.3, 0, -.66), "neck_a": (30, 0, 0), "wing": (0, 20, 0)}
CLIPS["chicken"] = [Clip("idle", 5.0, glance), Clip("feed", 4.0, peck), Clip("walk", .60, strut(.55, .16), stride=.55 * high / .62), Clip("run", .32, strut(.95, .26, .04, 10, 26), stride=.95 * high / .62), Clip("death", .7, [(0, {}), (.35, {"wing": (0, 50, 0), "body": (0, 0, .2)}), (.8, lying), (1, lying)], loops=False)]


def flying(beats, high_, low_=-20.0, glide=0.0):
    def pose(t):
        k = beats * t
        a = math.sin(2 * math.pi * k)
        share = 1.0 - glide * (1 if t > .45 else 0)
        up = (low_ + (high_ - low_) * (a * .5 + .5)) * share + 7 * (1 - share)
        tip = (-28 * math.cos(2 * math.pi * k)) * share - 6 * (1 - share)
        return {"wing": (0, up, 0), "wing_tip": (0, tip, 0), "body": (0, 0, -.10 * a * share), "body_r": (0, 6 * wave(t), 0), "tail_a": (3 * wave(t), 0, 0), "head_r": (0, 0, 6 * wave(t, .2))}
    return pose


CLIPS["gull"] = [Clip("idle", 6.0, flying(8, 44, -26, 1.0)), Clip("feed", 6.0, flying(8, 44, -26, 1.0)), Clip("walk", .8, flying(2, 44, -26), stride=3.0), Clip("run", .6, flying(2, 50, -30), stride=5.0), Clip("death", .8, [(0, {}), (1, {"wing": (0, -50, 0), "body_r": (0, 120, 0)})], loops=False)]


def circling(radius, height, seconds, beats, glide):
    """A bird that draws circles in the sky."""
    fly = flying(beats, 40, -24, glide)
    def pose(t):
        a = 2 * math.pi * t
        out = dict(fly(t))
        out["body"] = (radius * math.cos(a), radius * math.sin(a), height + .8 * wave(t, .1, 2))
        # The bird looks towards -y; it flies along the circle and leans into the curve.
        out["body_r"] = (3 * wave(t, .3, 2), 16, math.degrees(a) + 180)
        return out
    return Clip("circle", seconds, pose)


CLIPS["gull"].append(circling(5.5, 6.0, 14.0, 26, 1.0))


# Swimmers --------------------------------------------------------------------------------------------------------------


def swimming(amount, axis=2, roll=0.0, rise=0.0, deep=0.0):
    """A wave that runs from the head to the tail: sideways for fish, up and down for whales."""
    def pose(t):
        out = {}
        for key, k, phase in (("head_r", -.25, .10), ("neck_a", -.20, .05), ("chest_r", .30, .0), ("hips_r", .55, -.12), ("tail_a", 1.0, -.25), ("tail_b", 1.5, -.35), ("tail_c", 1.2, -.42)):
            r = [0, 0, 0]
            r[axis] = amount * k * wave(t, phase)
            out[key] = tuple(r)
        out["body_r"] = (rise * wave(t, .1), roll * wave(t), 0) if axis == 0 else (0, roll * wave(t), amount * .12 * wave(t, .2))
        out["body"] = (0, 0, rise * .02 * wave(t) - deep)
        return out
    return pose


for n, amount, slow, fast, axis, deep in (("tuna", 13, 1.0, .5, 2, .22), ("shark", 11, 1.8, .9, 2, .40), ("whale", 8, 4.5, 2.6, 0, .75)):
    b = KINDS[n]
    long = (b.body[0][0] - b.body[-1][0]) * UNITS
    belly = {"body_r": (0, 170, 0), "body": (0, 0, -.1)}
    CLIPS[n] = [Clip("idle", slow * 2, swimming(amount * .6, axis, deep=deep)), Clip("feed", slow * 2, swimming(amount * .6, axis, deep=deep)), Clip("walk", slow, swimming(amount, axis, deep=deep), stride=long * .8), Clip("run", fast, swimming(amount * 1.4, axis, deep=deep), stride=long * 1.0), Clip("death", 2.0, [(0, {"body": (0, 0, -deep)}), (.6, belly), (1, belly)], loops=False),
                Clip("melee", 1.0, [(0, {"body": (0, 0, -deep)}), (.3, {"body": (0, 0, -deep), "jaw_r": (24, 0, 0), "head_r": (-8, 0, 0)}), (.45, {"body": (0, 0, -deep), "head_r": (6, 0, 10)}), (.6, {"body": (0, 0, -deep), "head_r": (0, 0, -12)})], hit=.45)]

# Until here strides are the way of one round; the display wants the speed at which a movement looks right.
for _clips in CLIPS.values():
    for _c in _clips:
        _c.stride /= _c.seconds
