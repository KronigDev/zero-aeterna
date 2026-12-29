"""Movements of siege engines, wagons and carts together with those who serve them and the animals that draw them."""
import math

import numpy as np

from beast_moves import CLIPS as ANIMAL
from beasts import KINDS, UNITS
from engines import BONES, CART, LEAD, MANGONEL, ONAGER, RAM, SHOUSHE, THROWERS, TOWER, WAGON
from rig import HIP, blend, ease, place, solve, turn, unit, vec, wave
from teams import PEOPLE, STANDING, Joint, Team

EYE = np.eye(3)
WALK = 2.35 / .44           # way of one round of the steps of a person


# Matrices that move points directly --------------------------------------------------------------------------------------


def shift(v):
    return place(EYE, v)


def about(p, x=0.0, y=0.0, z=0.0):
    p = np.asarray(p, float)
    return place(turn(x, y, z), p) @ place(EYE, -p)


def stretch(a0, b0, a1, b1):
    """Moves a rope from a0-b0 to a1-b1 without changing its thickness."""
    def base(a, b):
        d = np.asarray(b, float) - a
        n = float(np.linalg.norm(d))
        if n < 1e-3:
            d, n = vec(0, 1e-3, 0), 1e-3
        z = d / n
        x = unit(np.cross(vec(.31, .22, .92) if abs(z[2]) < .9 else vec(1, .1, 0), z))
        m = np.eye(4)
        m[:3, :3] = np.column_stack((x, np.cross(z, x), d))
        m[:3, 3] = a
        return m
    return base(np.asarray(a1, float), b1) @ np.linalg.inv(base(np.asarray(a0, float), b0))


def hidden(p):
    m = np.eye(4) * 1e-4
    m[:3, 3], m[3, 3] = p, 1
    return m


def still(**bones):
    return {**{n: np.eye(4) for n in BONES}, **bones}


def part(t, a, b):
    """Share of the way from time a to b."""
    return min(max((t - a) / (b - a), 0.0), 1.0)


# People at work -----------------------------------------------------------------------------------------------------------


def at(x, y, facing=0.0, z=0.0):
    """Someone at this place; 0 looks towards -y, 90 towards +x."""
    return place(turn(z=facing), vec(x, y, z))


def foot(clip, t):
    c = PEOPLE[clip]
    return dict(c.pose(t % 1.0 if c.loops else min(t, 1.0)))


def idle(t, rounds=2, phase=0.0, clip="idle.civil"):
    return foot(clip, t * rounds + phase)


def walking(t, rounds, phase=0.0, **more):
    return {**foot("walk.civil", t * rounds + phase), **more}


def mixed(a, b, k):
    return blend(a, b, ease(min(max(k, 0.0), 1.0)))


GRASP = {"ar": (1, 0, 0), "al": (-1, 0, 0), "pr": (0, -.4, -1), "pl": (0, -.4, -1), "er": (-1, .5, -.3), "el": (1, .5, -.3)}
FIRM = {"fr": (-.34, .34, 0), "fl": (.30, -.34, 0), "fr_r": (0, 0, -20), "fl_r": (0, 0, 6), "kr": (-.3, -1, 0), "kl": (.2, -1, 0)}


def winding(s, y=-.75, z=1.9, r=.45, wide=.30):
    """One pull at the spokes of a windlass, s from 0 to 1: hands go down with the spoke and return above."""
    down = ease(part(s, 0, .65)) if s < .65 else 1 - ease(part(s, .65, 1))
    a = math.radians(62 - 124 * down)
    lift = .12 * math.sin(math.pi * part(s, .65, 1))
    hand = vec(0, y + r * (1 - math.cos(a)) * .4 + (.0 if s < .65 else .10 * math.sin(math.pi * part(s, .65, 1))), z + r * math.sin(a) + lift)
    lean = 12 + 26 * down
    return {**GRASP, **FIRM, "hr": hand + vec(-wide, 0, 0), "hl": hand + vec(wide, 0, 0), "spine": (lean * .6, 0, 0), "chest": (lean * .4, 0, 0), "head": (-lean * .5, 0, 0), "pel": (0, .10 - .16 * down, -.10 - .14 * down)}


def held(y, z, wide=.26, lean=0.0):
    """Both hands around something in front."""
    return {**FIRM, "hr": (-wide, y, z), "hl": (wide, y, z), "ar": (.2, -1, .2), "al": (-.2, -1, .2), "pr": (1, 0, .2), "pl": (-1, 0, .2), "er": (-.8, .7, -.4), "el": (.8, .7, -.4), "spine": (lean, 0, 0), "chest": (lean * .5, 0, 0), "head": (-lean * .4, 0, 0), "pel": (0, .05, -.06 - .010 * lean)}


def bending(t, goal_y, goal_z):
    """Lifts something from the ground (t = 0 to .5) and puts it in front (.5 to 1); returns the pose and where the hands are."""
    low, high = held(-.62, .62, .28, 52), held(goal_y, goal_z, .26, 6)
    low["pel"] = (0, .22, -.62)
    if t < .30:
        p = mixed(idle(0), low, t / .30)
    elif t < .72:
        p = mixed(low, high, (t - .30) / .42)
    elif t < .80:
        p = high
    else:
        p = mixed(high, idle(0), (t - .80) / .20)
    return p, (np.asarray(p["hr"], float) + np.asarray(p["hl"], float)) / 2


def slumped(t, side=1.0):
    """Somebody who falls down next to the engine."""
    return foot("death.back" if side > 0 else "death.side", t)


# Teams -------------------------------------------------------------------------------------------------------------------


class Works(Team):
    """People, animals and one machine; `seats` are the places of the people."""

    def __init__(self, name, people=0, animals=()):
        super().__init__(name, ["human"] * people + list(animals) + [list(BONES)])
        self.people, self.animals = people, list(animals)
        self.rest_cart = still()

    def add(self, label, seconds, parts, **more):
        """`parts(t)` returns (list of (pose, seat)), list of animal bones, machine bones."""
        def whole(t):
            men, beasts, bones = parts(t)
            return [solve(p, seat) for p, seat in men] + list(beasts) + [bones]
        self.clips.append(Joint(label, seconds, whole, **more))


TEAMS = []


def wreck(t, pivots=(), log_z=2.45):
    """An engine falls apart: the body sinks and leans, the wheels lie down."""
    s, d = part(t, 0, .55) ** 2, part(t, .45, 1.0)
    lean = place(turn(3 * s, 8 * s, 0), vec(.2 * s, 0, -.75 * s - .12 * d))
    out = still(base=lean, flag=lean, rope=lean, head=lean, slider=lean, crank=lean, arm_r=lean, arm_l=lean, string_r=lean, string_l=lean, ammo=lean)
    out["log"] = shift((.25 * s, -.5 * s, -(log_z - .55) * part(t, .05, .45) ** 2)) @ about((0, 0, log_z), 5 * s, 0, 6 * s)
    for i, y in enumerate(pivots):
        out["axle_" + "abcd"[i]] = shift((.35 * s * (-1) ** i, .4 * s * (1 if y > 0 else -1), -.40 * s)) @ about((0, y, .5), 0, 0, 14 * s * (-1) ** i) @ about((0, y, .95), 0, 24 * s * (-1) ** i, 0)
    return out


def rolling(t, pivots, radius, turns, bob=.02):
    """Wheels turn, the body shakes a little."""
    shake = place(turn(.35 * wave(t, 0, 2), .45 * wave(t, .1), 0), vec(0, 0, bob * abs(wave(t, .05, 2))))
    spin = {"axle_" + "abcd"[i]: about((0, y, radius), 360 * turns * t) for i, y in enumerate(pivots)}
    return {**{n: shake for n in BONES}, **spin}


def fluttering(t, k=2):
    """A flag that moves in the wind: it leans and swings a little around its pole."""
    return .5 * wave(t, 0, k) + .3 * wave(t, .3, k * 2 + 1)


# Rams --------------------------------------------------------------------------------------------------------------------


def swing(way, hang=RAM["ridge"] - .1 - RAM["hang"], top=RAM["ridge"] - .1):
    """Beam and ropes when the beam hangs `way` behind its middle."""
    rise = hang - math.sqrt(max(hang * hang - way * way, .01))
    lean = np.eye(4)            # what hangs lower moves further
    lean[1, 2], lean[1, 3] = -way / hang, way * top / hang
    lean[2, 2], lean[2, 3] = 1 - rise / hang, rise * top / hang
    return {"log": shift((0, way, rise)), "rope": lean}


def ram_team():
    w = Works("engine.ram")
    pivots, r = RAM["axles"], RAM["wheel"]
    round_ = 2 * math.pi * r
    w.add("idle", 6.0, lambda t: ([], [], still(**swing(.05 * wave(t)))))
    for gait, seconds in (("walk", .85), ("run", .60)):
        def roll(t):
            b = rolling(t, pivots, r, 1)
            s = swing(.16 * wave(t))
            return [], [], {**b, "log": b["base"] @ s["log"], "rope": b["base"] @ s["rope"]}
        w.add(gait, seconds * 1.0, roll, stride=round_ / seconds)
    def strike(t):
        if t < .42:
            way = 1.55 * ease(t / .42)
        elif t < .55:
            way = 1.55 - 2.75 * part(t, .42, .55) ** 1.8
        else:
            s = part(t, .55, 1.0)
            way = -1.20 * math.cos(1.5 * math.pi * s) * (1 - s) ** 1.2
        jolt = .10 * math.exp(-((t - .57) / .03) ** 2)
        body = shift((0, jolt, 0)) @ about((0, 3.3, 0), -12 * jolt)
        s = swing(way)
        return [], [], still(base=body, flag=body, log=body @ s["log"], rope=body @ s["rope"])
    w.add("melee", 1.5, strike, hit=.55)
    w.add("death", 1.8, lambda t: ([], [], wreck(t, pivots)), loops=False)
    TEAMS.append(w)

    # A trunk carried by six.
    w = Works("engine.ram.carried", 6)
    seats = [at(x, y + .34) for y in (-3.0, .2, 3.4) for x in (-1.02, 1.02)]
    grip = lambda z=1.92: {**GRASP, "hr": (-.24, -.34, z), "hl": (.24, -.34, z)}
    w.add("idle", 4.0, lambda t: ([({**idle(t, 1, i * .37), **grip(1.92 + .02 * wave(t))}, s) for i, s in enumerate(seats)], [], still(log=shift((0, 0, .02 * wave(t))))))
    for gait, clip in (("walk", "walk.civil"), ("run", "run.civil")):
        c = PEOPLE[clip]
        def carry(t, clip=clip):
            up = .05 * abs(wave(t, .1))
            return [({**foot(clip, t + (i % 2) * .5), **grip(1.92 + up)}, s) for i, s in enumerate(seats)], [], still(log=shift((0, 0, up)))
        w.add(gait, c.seconds, carry, stride=c.stride, fps=24)
    def charge(t):
        way = 1.5 * ease(part(t, 0, .38)) - 2.9 * part(t, .38, .52) ** 1.6 + 1.4 * ease(part(t, .56, 1.0))
        men = []
        for i, (x, y) in enumerate(((x, y) for y in (-3.0, .2, 3.4) for x in (-1.02, 1.02))):
            lean = -8 * part(t, 0, .38) + 26 * part(t, .38, .52) - 18 * part(t, .56, 1.0)
            step = {**FIRM, "spine": (lean, 0, 0), "pel": (0, way * .35, -.12), **{k: tuple(np.asarray(v) + (0, way * .65, 0)) for k, v in grip().items() if k in ("hr", "hl")}}
            men.append(({**GRASP, **step}, at(x, y + .34 + way * .35)))
        return men, [], still(log=shift((0, way, 0)))
    w.add("melee", 1.5, charge, hit=.52)
    def dropped(t):
        return [(slumped(t, 1 if i % 2 else -1), at((-1.02, 1.02)[i % 2] * (1 + .4 * t), (-3.0, .2, 3.4)[i // 2] + .34, 25 * (-1) ** i)) for i in range(6)], [], still(log=shift((0, 0, -1.52 * part(t, .05, .35) ** 2)))
    w.add("death", 1.6, dropped, loops=False)
    TEAMS.append(w)


def tower_team():
    w = Works("engine.tower")
    pivots, r = TOWER["axles"], TOWER["wheel"]
    round_ = 2 * math.pi * r
    w.add("idle", 5.0, lambda t: ([], [], still(flag=shift((0, .04 * fluttering(t), 0)))))
    for gait, seconds in (("walk", 1.0), ("run", .7)):
        w.add(gait, seconds, lambda t: ([], [], rolling(t, pivots, r, 1, .03)), stride=round_ / seconds)
    w.add("ranged", 2.0, lambda t: ([], [], still(flag=shift((0, .04 * fluttering(t), 0)))), hit=.5)
    def topple(t):
        s = part(t, 0, .82) ** 2.6
        body = shift((0, 0, -1.2 * part(t, .80, 1.0))) @ about((4.9, 0, .3), 0, 84 * s, 0)
        return [], [], {n: body for n in BONES}
    w.add("death", 3.0, topple, loops=False, fps=16)
    TEAMS.append(w)


# Catapults ---------------------------------------------------------------------------------------------------------------


def torsion(k, wound, loaded, shot=0.0, hand=None, ammo_rest=None, strokes=4.0):
    """Bones of a catapult: `wound` from 0 to 1 is where the slider is, `shot` how far the string has left the claw."""
    pull = wound * (1 - shot)
    m, back = k.m, np.linalg.inv(k.m)
    out = still()
    for side, x in (("r", -1), ("l", 1)):
        angle = (k.drawn - k.slack) * pull
        out["arm_" + side] = m @ about((x * k.gap, 0, 0), z=-x * angle) @ back
        out["string_" + side] = m @ stretch(k.tip(x, 0), k.nock(0), k.tip(x, pull), k.nock(pull)) @ back
    way = k.reach() * wound
    out["slider"] = m @ shift((0, way, 0)) @ back
    drum = vec(0, k.back - k.front - .45, -.16)
    out["crank"] = m @ about(drum, 90 * strokes * wound) @ back
    end = k.nock(0) + vec(0, .45, 0)
    out["rope"] = m @ stretch(drum + vec(0, -.05, .14), end, drum + vec(0, -.05, .14), end + vec(0, min(way, drum[1] - end[1] - .15), 0)) @ back
    if hand is not None:
        out["ammo"] = shift(hand - ammo_rest)
    elif loaded:
        out["ammo"] = m @ shift((0, k.nock(pull)[1] - k.nock(0)[1], 0)) @ back
    else:
        out["ammo"] = hidden((0, 0, -.5))
    return out


def thrower_team(name, k, stone, seconds):
    w = Works(name, 3 if stone else 2)
    drum = (k.m @ vec(0, k.back - k.front - .45, -.16, 1))[:3]
    ammo = (k.m @ np.append(k.nock(0) + (vec(0, -.38, .30) if stone else vec(0, -1.0, .10)), 1))[:3]
    ready = (k.m @ np.append(k.nock(1) + (vec(0, -.38, .30) if stone else vec(0, -1.0, .10)), 1))[:3]
    side = .58 if stone else .0
    winder = [at(x * side, drum[1] + .95) for x in ((-1, 1) if stone else (0,))]
    reach = 1.02 if stone else .85
    loader = at(reach + .35, ready[1], -90)
    count = 4 if stone else 3
    hand_z = float(drum[2])
    r = .50 if stone else .30
    def quiet(t):
        men = [(idle(t, 2, .31 * i), s) for i, s in enumerate(winder)] + [(idle(t, 2, .77), loader)]
        return men, [], torsion(k, 1.0 - 1e-6, False, 1.0, strokes=count)
    w.add("idle", 8.0, quiet, fps=10)
    inv = np.linalg.inv(loader)
    goal = (inv @ np.append(ready, 1))[:3]
    def shoot(t):
        fore = 1 - ease(part(t, .0, .09))                      # the slider goes forward to fetch the string
        s = part(t, .11, .62) * count                             # then it is wound back stroke by stroke
        k_ = int(min(s, count - 1e-6))
        within = s - k_
        wound = fore if t < .10 else (k_ + ease(part(within, 0, .65))) / count
        busy = part(t, .09, .13) * (1 - part(t, .62, .67))
        men = []
        for i, seat in enumerate(winder):
            pull = winding(within if .11 < t < .62 else 0.0, -.80, hand_z, r, .26 if stone else .30)
            men.append((mixed(idle(t, 1, .31 * i), pull, busy), seat))
        load = part(t, .56, .80)
        pose, hands = bending(load, goal[1] * .96, goal[2] + (.02 if stone else 0))
        hand = None
        if 0 < load < 1:
            hand = (loader @ np.append(hands, 1))[:3] if .30 < load < .74 else None
        # He steps back and gives the sign before the shot.
        sign = part(t, .82, .87) * (1 - part(t, .91, .97))
        men.append((mixed(pose, {**idle(t, 1, .77), "hr": (-.55, -.25, 3.55), "er": (-1, .3, 0), "ar": (0, 0, 1)}, sign), loader))
        shot = part(t, .90, .912) if t >= .90 else 0.0
        bones = torsion(k, wound, load >= .74 and t < .905, shot if t >= .90 else (1.0 if t < .10 else 0.0), hand, ammo, count)
        kick = .05 * math.exp(-((t - .915) / .012) ** 2)
        if kick > .001:
            for n in BONES:
                if n not in ("ammo",):
                    bones[n] = about((0, k.back - 1, 0), 9 * kick) @ bones[n]
        return men, [], bones
    w.add("ranged", seconds, shoot, hit=.905, fps=24)
    def broken(t):
        men = [(slumped(t, 1), winder[0]), *([(slumped(t, -1), winder[1])] if stone else []), (slumped(t, 1), loader)]
        b = wreck(t)
        base = b["base"]
        slack = torsion(k, 1.0 - 1e-6, False, 1.0, strokes=count)
        return men, [], {n: (base @ slack[n] if n != "ammo" else slack[n]) for n in BONES}
    w.add("death", 1.6, broken, loops=False)
    TEAMS.append(w)


def onager_team():
    w = Works("engine.onager", 3)
    p, o = ONAGER["pivot"], ONAGER
    winder = [at(-1.02, 4.25), at(1.02, 4.25)]
    top = p + vec(0, 0, o["arm"])
    cup = top + vec(0, .42, .22)        # the stone in the model
    arm = lambda a: about(p, -a)
    lying = (arm(o["drawn"]) @ np.append(cup, 1))[:3]
    loader = at(1.75, lying[1] - .1, -90)
    goal = (np.linalg.inv(loader) @ np.append(lying, 1))[:3]
    a0, b0 = vec(0, 3.2, 1.1), p + vec(0, 0, o["arm"] * .72)
    def bones(angle, turns, loaded, hand=None, kick=0.0):
        m = arm(angle)
        b1 = (m @ np.append(b0, 1))[:3]
        out = still(log=m, rope=stretch(a0, b0, a0, b1), crank=about((0, 3.35, 1.05), 90 * turns), ammo=shift(hand - cup) if hand is not None else m if loaded else hidden((0, 0, -.5)))
        if kick:
            body = about((0, 4.0, 0), 10 * kick)
            for n in ("base", "log", "rope", "crank"):
                out[n] = body @ out[n]
        return out
    crew = lambda t: [(idle(t, 2, .31 * i), s) for i, s in enumerate([*winder, loader])]
    w.add("idle", 8.0, lambda t: (crew(t), [], bones(o["rest"], 0, False)), fps=10)
    def shoot(t):
        s = part(t, .06, .60) * 5
        k_ = int(min(s, 5 - 1e-6))
        within = s - k_
        turns = k_ + ease(part(within, 0, .65))
        angle = o["rest"] + (o["drawn"] - o["rest"]) * turns / 5
        busy = part(t, .03, .08) * (1 - part(t, .60, .66))
        men = [(mixed(idle(t, 1, .31 * i), winding(within if .06 < t < .60 else 0.0, -.80, 1.25, .55, .28), busy), seat) for i, seat in enumerate(winder)]
        load = part(t, .55, .80)
        pose, hands = bending(load, goal[1] * .97, goal[2] + .05)
        hand = (loader @ np.append(hands, 1))[:3] if .30 < load < .74 else None
        sign = part(t, .82, .87) * (1 - part(t, .92, .97))
        men.append((mixed(pose, {**idle(t, 1, .77), "hr": (-.55, -.25, 3.55), "er": (-1, .3, 0), "ar": (0, 0, 1)}, sign), loader))
        kick = 0.0
        if t > .885:
            s = part(t, .885, .905)
            angle = o["drawn"] + (o["rest"] - o["drawn"]) * s ** 1.6
            if t > .905:
                q = part(t, .905, .98)
                angle = o["rest"] + 14 * abs(math.sin(2.5 * math.pi * q)) * (1 - q) ** 1.5
                kick = .16 * math.exp(-((t - .912) / .012) ** 2)
        return men, [], bones(angle, turns, load >= .74 and t < .905, hand, kick)
    w.add("ranged", 5.0, shoot, hit=.905, fps=24)
    def broken(t):
        b = wreck(t)["base"]
        q = bones(o["rest"], 0, False)
        return [(slumped(t, 1 - 2 * (i % 2)), s) for i, s in enumerate([*winder, loader])], [], {n: b @ q[n] if n != "ammo" else q[n] for n in BONES}
    w.add("death", 1.6, broken, loops=False)
    TEAMS.append(w)


def mangonel_team():
    w = Works("engine.mangonel", 5)
    g = MANGONEL
    p = g["pivot"]
    e0, tip0 = p + vec(0, -g["short"], 0), p + vec(0, g["long"], 0)
    spots = [(-1.62, -2.75), (-.52, -2.45), (.52, -2.45), (1.62, -2.75)]
    loader = at(1.5, 2.3, -90)
    def bones(e, sling, hand_y, hand_z, ammo):
        m = about(p, e)
        end, tip = (m @ np.append(e0, 1))[:3], (m @ np.append(tip0, 1))[:3]
        # The pulling ropes reach from the short end to the hands, whatever happens.
        rope = np.eye(4)
        low = e0[2] - 4.25
        k = (end[2] - hand_z) / 4.25
        lean = (end[1] - hand_y) / 4.25
        rope[2, 2], rope[2, 3] = k, hand_z - low * k
        rope[1, 2], rope[1, 3] = lean, hand_y - low * lean - e0[1] * 1.0
        bag = place(turn(x=sling), tip) @ shift(-tip0)
        return still(log=m, rope=rope, slider=bag, ammo=bag if ammo is True else hidden((0, 0, -.5)) if ammo is None else shift(ammo - (tip0 + vec(0, 0, -1.62))))
    def pullers(t, height, phase=0.0):
        """All pull together: `height` of the hands."""
        men = []
        for i, (x, y) in enumerate(spots):
            hang = part(3.1 - height, 0, 1.9)
            xs = (-1.35, -.45, .45, 1.35)[i]
            pose = {**FIRM, "hr": (x - xs - .02, -.62, height + .14), "hl": (x - xs + .04, -.60, height - .14), "ar": (0, 0, 1), "al": (0, 0, 1), "pr": (.6, -1, 0), "pl": (-.6, -1, 0), "er": (-1, .3, -.5), "el": (1, .3, -.5),
                    "spine": (-4 + 26 * hang, 0, 0), "chest": (10 * hang, 0, 0), "head": (-16 + 14 * hang, 0, 0), "pel": (0, .10 + .10 * hang, -.04 - .50 * hang)}
            men.append((mixed(idle(t, 2, .23 * i), pose, 1.0), at(x, y, 180)))
        return men
    hands_y = -2.45 + .62
    rest = g["rest"]
    w.add("idle", 8.0, lambda t: (pullers(t, 3.02 + .03 * wave(t, 0, 2)) + [(idle(t, 2, .6), loader)], [], bones(rest, -90, hands_y, 3.02 + .03 * wave(t, 0, 2), None)), fps=10)
    bag = (bones(rest, -90, 0, 3, None)["slider"] @ np.append(tip0 + vec(0, 0, -1.62), 1))[:3]
    goal = (np.linalg.inv(loader) @ np.append(bag, 1))[:3]
    def shoot(t):
        load = part(t, .18, .60)
        pose, hands = bending(load, -.75, .75)
        hand = (loader @ np.append(hands, 1))[:3] if .30 < load < .80 else None
        ready = part(t, .60, .72)
        if t < .74:                     # sinks back slowly after the last shot
            back = ease(part(t, 0, .16))
            e = g["thrown"] + 14 - (g["thrown"] + 14 - rest) * back
            sling = 150 * (1 - back) - 90 * back
            height = 1.05 + (3.02 - 1.05) * back + .10 * ready
        else:
            s = part(t, .76, .90)
            e = rest + (g["thrown"] + 14 - rest) * (s ** 1.9)
            sling = -90 + 240 * part(s, .15, 1.0) ** 1.6
            height = 3.12 - 2.07 * s ** 1.5
        ammo = hand if hand is not None else True if load >= .80 and t < .885 else None
        men = pullers(t, height)
        men.append((pose if t < .62 else mixed(idle(t, 1, .6), {**idle(t, 1, .6), "hr": (-.55, -.25, 3.55), "er": (-1, .3, 0), "ar": (0, 0, 1)}, part(t, .64, .72) * (1 - part(t, .80, .88))), loader))
        return men, [], bones(e, sling, hands_y, height, ammo)
    w.add("ranged", 5.0, shoot, hit=.885, fps=24)
    def broken(t):
        b = wreck(t)["base"]
        q = bones(rest, -90, hands_y, 1.2, None)
        return [(slumped(t, 1 - 2 * (i % 2)), at(x, y, 180)) for i, (x, y) in enumerate(spots)] + [(slumped(t), loader)], [], {n: b @ q[n] if n != "ammo" else q[n] for n in BONES}
    w.add("death", 1.6, broken, loops=False)
    TEAMS.append(w)


def shoushe_team():
    w = Works("engine.shoushe", 2)
    k = SHOUSHE
    pivot, r = (.9,), 1.1
    seats = [at(-.55, 5.35), at(.55, 5.35)]
    push = {**GRASP, "hr": (-.22, -.72, 1.62), "hl": (.22, -.72, 1.62), "spine": (14, 0, 0)}
    def bones(pull, ammo, turns=0.0, first=None):
        first = np.eye(4) if first is None else first
        out = still(crank=about((0, 2.65, 2.62), 360 * turns))
        for side, x in (("r", -1), ("l", 1)):
            out["arm_" + side] = about((x * .22, k["y"], k["z"]), z=x * 32 * pull)
            out["string_" + side] = stretch(k["tip"](x, 0), k["nock"](0), k["tip"](x, pull), k["nock"](pull))
        out["ammo"] = shift(k["nock"](pull) - k["nock"](0)) if ammo else hidden((0, 0, -.5))
        return {n: first @ m for n, m in out.items()}
    w.add("idle", 6.0, lambda t: ([(idle(t, 1, .4 * i), s) for i, s in enumerate(seats)], [], bones(1.0, True)), fps=10)
    way = 2 * math.pi * r
    for gait, seconds, clip in (("walk", .80, "walk.civil"), ("run", .56, "run.civil")):
        def roll(t, clip=clip):
            q = rolling(t, pivot, r, 1)
            b = bones(1.0, True, 0, q["base"])
            b["axle_a"] = q["axle_a"]
            return [({**foot(clip, t + .5 * i), **push}, s) for i, s in enumerate(seats)], [], b
        w.add(gait, seconds, roll, stride=way / seconds, fps=24)
    def shoot(t):
        s = part(t, .08, .60) * 3
        k_ = int(min(s, 3 - 1e-6))
        within = s - k_
        turns = (k_ + ease(part(within, 0, .65))) / 3
        pull = turns if t < .865 else 1 - part(t, .865, .885)
        busy = part(t, .04, .09) * (1 - part(t, .60, .66))
        winder = mixed(idle(t, 1), winding(within if .08 < t < .60 else 0, -.95, 2.35, .32, .28), busy)
        trigger = {**idle(t, 1), "hr": (-.2, -1.05, 2.35), "spine": (14, 0, 0), "er": (-1, .4, -.4)}
        load = part(t, .60, .72) * (1 - part(t, .76, .84))
        other = mixed(idle(t, 1, .4), held(-1.05, 2.55, .22, 22), load)
        if t > .76:
            winder = mixed(winder, trigger, part(t, .78, .84) * (1 - part(t, .92, .98)))
        b = bones(pull, .70 < t < .870, turns)
        if t < .02:
            b = bones(0, False)
        return [(winder, seats[0]), (other, seats[1])], [], b
    w.add("ranged", 2.0, shoot, hit=.87, fps=24)
    def broken(t):
        q = wreck(t, pivot)
        b = bones(0, False, 0, q["base"])
        b["axle_a"] = q["axle_a"]
        return [(slumped(t, 1 - 2 * i), s) for i, s in enumerate(seats)], [], b
    w.add("death", 1.6, broken, loops=False)
    TEAMS.append(w)


def fire_team():
    w = Works("engine.fire", 2)
    pivots, r = (-3.6, 3.4), .95
    seats = [at(-.62, 8.25), at(.62, 8.25)]
    pump = lambda t, i: {**GRASP, **FIRM, "hr": (-.20, -.85, 2.74 + .20 * wave(t, 0, 2)), "hl": (.20, -.85, 2.74 + .20 * wave(t, 0, 2)), "spine": (10 - 10 * wave(t, 0, 2), 0, 0), "pel": (0, 0, -.12 + .06 * wave(t, 0, 2))}
    bellows = lambda t: still(log=shift((0, 0, .20 * wave(t, 0, 2))))
    w.add("idle", 6.0, lambda t: ([(idle(t, 1, .4 * i), s) for i, s in enumerate(seats)], [], still()), fps=10)
    w.add("ranged", 2.0, lambda t: ([(pump(t, i), s) for i, s in enumerate(seats)], [], bellows(t)), hit=.3)
    w.add("melee", 2.0, lambda t: ([(pump(t, i), s) for i, s in enumerate(seats)], [], bellows(t)), hit=.3)
    push = {**GRASP, "hr": (-.22, -.85, 2.62), "hl": (.22, -.85, 2.62), "spine": (14, 0, 0)}
    for gait, seconds, clip in (("walk", .72, "walk.civil"), ("run", .52, "run.civil")):
        w.add(gait, seconds, lambda t, clip=clip: ([({**foot(clip, t + .5 * i), **push}, s) for i, s in enumerate(seats)], [], rolling(t, pivots, r, 1)), stride=2 * math.pi * r / seconds, fps=24)
    w.add("death", 1.6, lambda t: ([(slumped(t, 1 - 2 * i), s) for i, s in enumerate(seats)], [], wreck(t, pivots, 2.6)), loops=False)
    TEAMS.append(w)


# Wagons and pack animals ----------------------------------------------------------------------------------------------------


def mouth_of(b, bones):
    """Where a rope is tied to the halter."""
    k = UNITS * b.size
    x, y, z = b.eye
    m = bones["head"] @ np.linalg.inv(b.rest["head"])
    return (m @ np.append(vec(.05, -(y + .13), z - .27) * k, 1))[:3]


def drawn(name, animal, spots, people, wheels=(), radius=1.0, leads=0, spokes=2, sitting=None, roll=None):
    """Animals at `spots` (x, y) before a cart; `people` (x, y) walk along. The first `leads` people hold a rope."""
    b = KINDS[animal]
    own = {c.name: c for c in ANIMAL[animal]}
    w = Works(name, len(people), [animal] * len(spots))
    def beasts(clip, t, phases=True):
        out = []
        for i, (x, y) in enumerate(spots):
            c = own[clip]
            pose = c.pose((t + .27 * i) % 1.0 if c.loops else t)
            out.append({n: shift((x, y, 0)) @ m for n, m in b.solve(pose).items()})
        return out
    def with_rope(men, herd, bones):
        if leads:
            pose, seat = men[0]
            body = solve(pose, seat)
            hand = body["weapon_l"][:3, 3] / 1.0
            bones = {**bones, "rope": stretch(*LEAD, hand, mouth_of(b, herd[0]))}
        return men, herd, bones
    hold = {"hl": (.55, -.42, 2.30), "el": (.8, .6, -.4), "al": (.2, -.9, .3)} if leads else {}
    seats = [at(x, y) if len(p) == 2 else at(x, y, p[2]) for p in people for x, y in [p[:2]]]
    def stay(t):
        men = [({**idle(t, 2, .37 * i), **(hold if i < leads else {})}, s) for i, s in enumerate(seats)]
        if sitting:
            men[0] = ({**idle(t, 2), **sitting[0]}, sitting[1])
        return with_rope(men, beasts("idle", t), still())
    w.add("idle", 6.0, stay, fps=12)
    for gait in ("walk", "trot", "run"):
        c = own[gait]
        way = c.stride * c.seconds
        turns = round(way / (2 * math.pi * radius) * spokes) / spokes or 1 / spokes
        on_foot = "run.civil" if gait == "run" else "walk.civil"
        steps = max(1, round(way / (WALK if gait != "run" else 2.75 / .31)))
        def go(t, gait=gait, turns=turns, steps=steps, on_foot=on_foot):
            men = [({**foot(on_foot, t * steps + .37 * i), **(hold if i < leads else {})}, s) for i, s in enumerate(seats)]
            if sitting:
                men[0] = ({**idle(.3), **sitting[0], "spine": (6 + 2 * wave(t, 0, 2), 0, 0)}, shift((0, 0, .02 * abs(wave(t, 0, 2)))) @ sitting[1])
            return with_rope(men, beasts(gait, t), rolling(t, wheels, radius, turns, .025))
        w.add(gait, c.seconds, go, stride=c.stride, fps=24)
    fall = own["death"]
    def dies(t):
        men = [(slumped(t, 1 - 2 * (i % 2)), s) for i, s in enumerate(seats)]
        if sitting:
            men[0] = ({**idle(.3), **sitting[0], "spine": (50 * part(t, 0, .6), 10 * t, 0), "head": (26 * part(t, 0, .6), 0, 0)}, sitting[1])
        return men, beasts("death", t), {**wreck(t, wheels), "rope": hidden((0, 0, -.5))}
    w.add("death", fall.seconds, dies, loops=False)
    TEAMS.append(w)


SITTING = {"fr": (-.24, -.82, 1.10), "fl": (.24, -.82, 1.10), "fr_r": (12, 0, -8), "fl_r": (12, 0, 8), "kr": (-.2, -1, .6), "kl": (.2, -1, .6), "pel": (0, 0, 0), "pel_r": (0, 0, 0), "hr": (-.20, -.66, 2.42), "hl": (.20, -.66, 2.42), "ar": (0, -.7, .7), "al": (0, -.7, .7), "er": (-.8, .6, -.3), "el": (.8, .6, -.3)}

ram_team()
tower_team()
for _name, _k in THROWERS.items():
    thrower_team("engine." + _name, _k, _name.startswith("stone"), 5.0 if _name.startswith("stone") else 3.0 if "roman" not in _name else 2.0)
onager_team()
mangonel_team()
shoushe_team()
fire_team()
drawn("cart.horse", "horse", [(0, -2.25)], [(1.45, -3.6)], (CART["axle"],), CART["radius"], leads=1)
drawn("cart.zebu", "zebu", [(-1.05, -2.6), (1.05, -2.6)], [(0, 0)], (CART["axle"],), CART["radius"], sitting=(SITTING, at(0, .85, 0, 2.0 - HIP)))
drawn("cart.hearse", "horse", [(0, -2.25)], [], (CART["axle"],), CART["radius"])
drawn("wagon.two", "horse", [(0, -2.25)], [(-1.95, 1.6), (1.95, 3.2)], (CART["axle"],), CART["radius"])
drawn("wagon.four", "horse", [(-1.02, -2.5), (1.02, -2.5)], [(-2.1, .8), (2.1, 2.4), (-.5, 8.0)], WAGON["axles"], WAGON["radius"])
drawn("wagon.oxen", "bull", [(-1.15, -2.8), (1.15, -2.8)], [(2.35, -2.4)], WAGON["axles"], WAGON["radius"])
drawn("pack.donkey", "donkey", [(-.35, .9)], [(.55, -1.9)], leads=1)
drawn("pack.camel", "camel", [(-.40, 1.0)], [(.65, -2.5)], leads=1)
