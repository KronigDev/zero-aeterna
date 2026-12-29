"""Movements of ships: rowing in time, sails that fill, swell, ramming, nets and sinking.

Ships whose oars, sails and benches are at the same places share their movements: `SKELETON[ship]` is the name.
"""
import math

import numpy as np

from engine_teams import about, part, shift
from rig import ease, place, turn, vec, wave
from ships import BONES, SHIPS
from teams import Joint, Team

FPS = 12


def bank(lock, side, sweep, lift):
    """Moves all oars of one side: the farther from the lock, the farther the way. `sweep` > 0 takes the blades to the stern."""
    m = np.eye(4)
    m[1, 0], m[1, 3] = side * sweep, -sweep * lock
    m[2, 0], m[2, 3] = side * lift, -lift * lock
    return m


def billow(y, f):
    m = np.eye(4)
    m[1, 1], m[1, 3] = f, y * (1 - f)
    return m


def leaning(z, c):
    m = np.eye(4)
    m[1, 2], m[1, 3] = c, -c * z
    return m


def steering(y, s):
    m = np.eye(4)
    m[0, 1], m[0, 3] = s, -s * y
    return m


def waving(t, k, y):
    m = steering(y, .10 * wave(t, .2, k))
    m[0, 0] = 1.4 + 1.0 * wave(t, 0, k)
    return m


def swell(t, roll, pitch, heave, k=1):
    return place(turn(x=pitch * wave(t, .22, k), y=roll * wave(t, 0, k)), vec(0, 0, heave * wave(t, .45, k)))


def stroke(t):
    """Position of the blades in one stroke and how high they are."""
    t %= 1.0
    if t < .5:
        return -.40 + .80 * ease(t / .5), -.02 * math.sin(math.pi * t / .5)
    s = (t - .5) / .5
    return .40 - .80 * ease(s), .20 * math.sin(math.pi * s) ** .7


class Ship(Team):
    def __init__(self, name, k):
        super().__init__(name, [list(BONES)])
        self.rest_cart, self.k = {n: np.eye(4) for n in BONES}, k
        self.rows, self.sails = k.get("banks", {}), k.get("sails", {})
        rowing = bool(self.rows)
        self.add("idle", 6.0, lambda t: self.posed(swell(t, 1.2, .5, .10), t, .06 * wave(t, .1), .05 + .02 * wave(t, .3), .62 + .10 * wave(t, 0, 2), 6))
        for gait, seconds, stride, reach, fill in (("walk", 4.0, 11.0, 1.0, 1.0), ("run", 2.8, 18.0, 1.15, 1.15)):
            def go(t, reach=reach, fill=fill):
                sweep, lift = stroke(t * 2)
                surge = shift((0, .12 * wave(t, .25, 2) * rowing, 0))
                return self.posed(surge @ swell(t, 1.4, .8, .12), t, sweep * reach, lift, fill + .07 * wave(t, 0, 2), 5)
            self.add(gait, seconds, go, stride=stride)
        def strike(t):                  # a short run-up, then the beak goes in
            back = ease(part(t, 0, .30)) * 1.4
            ahead = part(t, .30, .50) ** 2 * 4.0
            home = ease(part(t, .55, 1.0)) * 2.6
            jolt = math.sin(math.pi * part(t, .50, .62)) * 1.6
            sweep, lift = stroke(t * 2 + .45)
            return self.posed(shift((0, back - ahead + home, 0)) @ place(turn(x=-jolt, y=jolt * .8), vec(0, 0, 0)), t, sweep, lift, 1.0, 5)
        self.add("melee", 2.6, strike, hit=.5)
        if "net" in k:
            def fish(t):
                down = ease(part(t, .08, .32)) - ease(part(t, .68, .94))
                b = self.posed(swell(t, 1.6, .6, .08), t, .05 * wave(t, .1), .05, .60 + .08 * wave(t, 0, 2), 5, net=74 * down + 3 * wave(t, 0, 4) * down)
                return b
            self.add("fish", 5.0, fish, hit=.9)
        def sinks(t):
            s = ease(part(t, 0, .7)) * .55 + part(t, .2, 1.0) ** 2 * .45
            hull = place(turn(x=13 * s, y=30 * s), vec(1.4 * s, -1.0 * s, -17.0 * part(t, .06, 1.0) ** 1.7))
            return self.posed(hull, t, .25 * s, -.10 * s, .62 - .45 * s, 2, rudder=.3 * s)
        self.add("death", 7.0, sinks, loops=False)

    def add(self, label, seconds, bones, **more):
        self.clips.append(Joint(label, seconds, lambda t: [bones(t)], fps=FPS, **more))

    def posed(self, hull, t, sweep, lift, fill, flags, net=0.0, rudder=None):
        k, out = self.k, {n: hull for n in BONES}
        for i, (names, (lock, _)) in enumerate(self.rows.items()):
            for name, side in zip(names, (-1, 1)):
                out[name] = hull @ bank(lock, side, sweep * (1 - .08 * i), lift * (1 - .10 * i))
        for name, y in self.sails.items():
            out[name] = hull @ billow(y, fill)
        if self.rows:
            out["row"] = hull @ leaning(k.get("seat", 1.0), -.80 * sweep)
        out["flag"] = hull @ waving(t, flags, next(iter(self.sails.values()), 0.0))
        out["rudder"] = hull @ steering(k.get("rudder", 0.0), .05 * wave(t, .3) if rudder is None else rudder)
        if "net" in k:
            x, z = k["net"]
            out["net"] = hull @ about((x - .5, 0, z), 0, net, 0)
        return out


class Plane(Team):
    """The aeroplane; its propeller has four blades, so a quarter turn looks like none."""

    def __init__(self):
        super().__init__("ship.plane", [list(BONES)])
        self.rest_cart = {n: np.eye(4) for n in BONES}
        def flying(t, turns, sway=1.5):
            body = place(turn(x=.8 * wave(t, .25), y=sway * wave(t)), vec(0, 0, .10 * wave(t, .4)))
            return [{**{n: body for n in BONES}, "wheel": body @ about((0, 0, 2.0), 0, 360 * turns * t, 0)}]
        for name, turns, stride in (("idle", 3, 0.0), ("walk", 8, 40.0), ("run", 8, 75.0), ("ranged", 8, 0.0)):
            self.clips.append(Joint(name, 2.0, lambda t, n=turns: flying(t, n), fps=30, stride=stride))
        def falls(t):
            body = place(turn(x=35 * part(t, 0, .6), y=70 * t, z=30 * t), vec(0, -14 * t, -10 * t * t))
            return [{**{n: body for n in BONES}, "wheel": body @ about((0, 0, 2.0), 0, 500 * t * (1 - .5 * t), 0)}]
        self.clips.append(Joint("death", 2.0, falls, loops=False, fps=30))


SKELETON, TEAMS = {"plane": "ship.plane"}, [Plane()]
_known = {}
for _name, _k in SHIPS.items():
    if _name == "plane":
        continue
    _places = (tuple((n, round(float(l), 1)) for n, (l, _) in _k.get("banks", {}).items()), tuple((n, round(float(y), 1)) for n, y in _k.get("sails", {}).items()),
               tuple(round(float(v), 1) for v in _k.get("net", ())), round(float(_k.get("seat") or 1.0), 1), round(float(_k.get("rudder") or 0.0), 1))
    if _places not in _known:
        _known[_places] = "ship." + _name
        TEAMS.append(Ship("ship." + _name, {k: v for k, v in _k.items() if v is not None}))
    SKELETON[_name] = _known[_places]
