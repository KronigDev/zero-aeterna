"""Several bodies that move together: a rider and the mount, an elephant with its crew, a chariot with its horses.

The bones of all members lie one after the other; recipes give the first bone of every member with the option `bone`.
"""
import math

import numpy as np

import moves
from beasts import KINDS, UNITS, mix, move, resting
from beast_moves import CLIPS as ANIMAL
from rig import HIP, HUMAN, Clip, place, solve, turn, vec, wave

PEOPLE = {c.name: c for c in moves.CLIPS}
LEG_KEYS = ("fr", "fl", "fr_r", "fl_r", "kr", "kl", "pel", "pel_r")


def astride(wide=.62, low=.66, ahead=-.33, knees=.85):
    """Legs of a rider, in the space where the hips are at their usual height."""
    return {"fr": (-wide, ahead, low), "fl": (wide, ahead, low), "fr_r": (-6, 0, -12), "fl_r": (-6, 0, 12), "kr": (-knees, -1, .35), "kl": (knees, -1, .35), "pel": (0, 0, 0), "pel_r": (0, 0, 0)}


STANDING = {"fr": (-.26, -.06, 0), "fl": (.26, .10, 0), "fr_r": (0, 0, -10), "fl_r": (0, 0, 10), "kr": (-.2, -1, 0), "kl": (.2, -1, 0), "pel": (0, 0, -.04), "pel_r": (0, 0, 0)}
REINS = {"hr": (-.16, -.62, 2.28), "hl": (.16, -.62, 2.28), "er": (-.7, .6, -.4), "el": (.7, .6, -.4), "ar": (0, -.6, .8), "al": (0, -.6, .8), "shield": (.85, -.3, .1)}


class Joint:
    """A clip of a whole team: `parts(t)` gives the matrices of every member."""

    def __init__(self, name, seconds, parts, loops=True, hit=0.0, stride=0.0, fps=20):
        self.name, self.seconds, self.parts, self.loops, self.hit, self.stride, self.fps = name, seconds, parts, loops, hit, stride, fps
        self.frames = max(2, round(seconds * fps))

    def times(self):
        count = self.frames if self.loops else self.frames - 1
        return [i / count for i in range(self.frames)]


class Team:
    def __init__(self, name, members):
        self.name, self.members, self.clips = name, members, []       # members: "human", the name of an animal, or a list of bones

    def bones(self):
        out = []
        for i, m in enumerate(self.members):
            names = HUMAN if m == "human" else KINDS[m].rest.keys() if isinstance(m, str) else m
            if isinstance(m, str) and m != "human":
                from beasts import BONES
                names = BONES
            out += [f"{i}.{n}" for n in names]
        return out


def upper(clip, t, legs, more=None):
    """Arms and trunk of a movement on foot, with other legs."""
    pose = dict(PEOPLE[clip].pose(t % 1.0 if PEOPLE[clip].loops else min(t, 1.0)))
    turned = pose.get("pel_r", (0, 0, 0))
    for k in LEG_KEYS:
        pose.pop(k, None)
    # What the hips did on foot is done by the back.
    pose["spine"] = tuple(np.asarray(pose.get("spine", (0, 0, 0)), float) + np.asarray(turned, float) * .7)
    pose.update(legs)
    return {**pose, **(more or {})}


def rider_team(name, animal, seat, legs, stances, run_lean=8.0):
    """`seat`: place of the hips in metres (forward, up)."""
    b = KINDS[animal]
    team = Team(name, ["human", animal])
    own = {c.name: c for c in ANIMAL[animal]}
    at = vec(0, -seat[0], seat[1]) - b.joints["body"]
    k = UNITS * b.size
    def together(human, beast):
        bones = b.solve(beast)
        saddle = bones["body"] @ place(np.eye(3), at * k - vec(0, 0, HIP))
        return [solve(human, saddle), bones]
    def add(label, seconds, human, beast, **more):
        team.clips.append(Joint(label, seconds, lambda t: together(human(t), beast(t)), **more))
    quiet = lambda t: own["idle"].pose(t)
    for stance in stances:
        hold = {"axe": "sword", "two_handed": "staff"}.get(stance, stance)
        idle, look = f"idle.{hold}", f"look.{hold}"
        add(f"idle.{stance}", 5.0, lambda t, c=idle: upper(c, t, legs), quiet)
        add(f"look.{stance}", 5.0, lambda t, c=look: upper(c, t, legs), quiet)
        for gait, lean in (("walk", 1.5), ("trot", 3.0), ("run", run_lean)):
            clip = own[gait]
            def ride(t, c=idle, lean=lean, gait=gait):
                bounce = {"walk": .035, "trot": .075, "run": .10}[gait] * math.sin(2 * math.pi * (t * (1 if gait == "run" else 2) + .1))
                p = upper(c, .3, legs)
                p["pel"] = (0, 0, max(bounce, -.02))
                p["spine"] = tuple(np.asarray(p.get("spine", (0, 0, 0)), float) + (lean + bounce * 40, 0, 0))
                p["head"] = tuple(np.asarray(p.get("head", (0, 0, 0)), float) + (-lean * .7, 0, 0))
                flying = {"walk": 18, "trot": 36, "run": 58}[gait]
                p["cape"], p["cape2"] = (flying + 6 * wave(t, .1), 3 * wave(t), 0), (flying * .35 + 10 * wave(t, -.1), 4 * wave(t, -.1), 0)
                return p
            add(f"{gait}.{stance}", clip.seconds, ride, clip.pose, stride=clip.stride)
        ready = f"ready.{hold}" if f"ready.{hold}" in PEOPLE else idle
        nervous = lambda t: mix(own["idle"].pose(t), {"neck_a": (-6 + 3 * wave(t, 0, 2), 0, 0), "fr": (0, -.05 * max(0, wave(t)), .10 * max(0, wave(t))), "fr_c": 30 * max(0, wave(t))})
        add(f"ready.{stance}", 3.0, lambda t, c=ready: upper(c, t, legs), nervous)
    def fight(label, foot, clips_needed=None, bend=0.0):
        c = PEOPLE[foot]
        shift = lambda t: mix(own["idle"].pose(.2), {"body": (0, -.03 * math.sin(math.pi * t), .012 * math.sin(2 * math.pi * t)), "neck_a": (-8 * math.sin(math.pi * t), 0, -8 * math.sin(math.pi * t)), "tail_a": (0, 0, 16 * wave(t))})
        add(label, c.seconds, lambda t: mix_human(upper(foot, t, legs), bend * math.sin(math.pi * t)), shift, hit=c.hit, loops=c.loops)
    fight("melee.spear", "melee.spear_low", bend=8)
    fight("melee.sword", "melee.sword", bend=10)
    fight("melee.sword_side", "melee.sword_side", bend=8)
    fight("melee.stab", "melee.stab", bend=10)
    fight("ranged.javelin", "ranged.javelin")
    fight("ranged.bow", "ranged.bow")
    fight("ranged.crossbow", "ranged.crossbow")
    fight("capture", "capture")
    fight("cheer", "cheer")
    fight("slaughter", "melee.spear_low", bend=16)
    fight("meat", "melee.stab", bend=22)
    walk = own["walk"]
    add("carry", walk.seconds, lambda t: upper("idle.civil", .3, legs, REINS), walk.pose, stride=walk.stride)
    # Both fall to the side; the rider is thrown off a little.
    fall = own["death"]
    def dies(t):
        beast = fall.pose(t)
        s = min(t / .6, 1.0)
        limp = {**legs, "spine": (14 * s, 0, 0), "chest": (10 * s, 8 * s, 0), "head": (20 * s, 14 * s, 0), "hr": (-.62 - .2 * s, -.35, 2.5 - .5 * s), "hl": (.62, -.5, 2.4 - .3 * s), "on_r": 1.0 - (t > .5), "shield": (.85, -.45, .05)}
        bones = b.solve(beast)
        off = place(turn(0, -14 * s, 0), vec(0.35 * s, 0, 0.10 * s))
        return [solve(limp, bones["body"] @ place(np.eye(3), at * k) @ off @ place(np.eye(3), vec(0, 0, -HIP))), bones]
    team.clips.append(Joint("death", fall.seconds, dies, loops=False))
    return team


def mix_human(pose, bend):
    pose = dict(pose)
    pose["spine"] = tuple(np.asarray(pose.get("spine", (0, 0, 0)), float) + (bend, 0, 0))
    return pose


def war_elephant(name, animal, post, driver):
    """A driver on the neck and one or two warriors in the tower or on the back."""
    b = KINDS[animal]
    team = Team(name, ["human", "human", "human", animal])
    own = {c.name: c for c in ANIMAL[animal]}
    k = UNITS * b.size
    legs = astride(.74, .62, -.30, .9)
    def seat_of(bones, bone, place_, spin=0.0):
        rest = b.joints[bone]
        return bones[bone] @ place(turn(z=spin), (vec(place_[0], -place_[1], place_[2]) - rest) * k)
    guide = lambda t: upper("idle.civil", t, legs, {**REINS, "hr": (-.42, -.62, 2.30), "ar": (.2, -.8, .5)})
    down = place(np.eye(3), vec(0, 0, -HIP))
    def all_of(beast, first, second, lean=0.0):
        bones = b.solve(beast)
        return [solve(guide(lean), seat_of(bones, "neck_a", driver) @ down), solve(first, seat_of(bones, "body", (post[0], post[1], post[2]))), solve(second, seat_of(bones, "body", (-post[0], -post[3], post[2]), 150)), bones]
    def add(label, seconds, crew, beast, **more):
        team.clips.append(Joint(label, seconds, lambda t: all_of(beast(t), crew(t, 0.0), crew(t, .37), t), **more))
    for stance in ("spear", "pike", "javelin", "bow", "civil"):
        idle = f"idle.{stance}"
        stand = lambda t, o, c=idle: {**upper(c, t + o, STANDING)}
        add(f"idle.{stance}", 6.0, stand, own["idle"].pose)
        for gait in ("walk", "trot", "run"):
            clip = own[gait]
            add(f"{gait}.{stance}", clip.seconds, lambda t, o, c=idle: {**upper(c, .3 + o, STANDING), "pel": (.02 * wave(t), 0, -.04 + .02 * wave(t, 0, 2))}, clip.pose, stride=clip.stride)
    for label, foot in (("ranged.javelin", "ranged.javelin"), ("ranged.bow", "ranged.bow")):
        c = PEOPLE[foot]
        add(label, c.seconds, lambda t, o, f=foot: upper(f, t, STANDING), own["idle"].pose, hit=c.hit)
    c = own["melee"]
    add("melee", 1.4, lambda t, o: upper("melee.spear_low", t + o, STANDING), c.pose, hit=c.hit)
    fall = own["death"]
    limp = lambda t, o: {**upper("idle.civil", .3, STANDING), "spine": (24 * t, 10 * t, 0), "head": (24 * t, 0, 0), "pel": (0, 0, -.5 * t), "hr": (-.8, -.2, 2.0), "hl": (.8, -.2, 2.0), "on_r": 1.0 - (t > .4)}
    add("death", fall.seconds, limp, fall.pose, loops=False)
    return team


CART = ("cart", "wheel_r", "wheel_l", "pole")


def chariot(name, animal="horse", span=1.05, count=2, behind=3.9, floor=1.35, axle=1.25, radius=.98, crew=2, wheel_x=1.35, scythed=False):
    """`count` horses side by side in front of a cart; lengths in units. The middle of the team is the middle between horses and cart."""
    b = KINDS[animal]
    team = Team(name, ["human", "human", *[animal] * count, list(CART)])
    team.span, team.behind, team.floor, team.radius, team.wheel_x, team.axle = span, behind, floor, radius, wheel_x, axle
    own = {c.name: c for c in ANIMAL[animal]}
    ahead = behind * .5
    def horses(clip, t, fall=None):
        out = []
        for i in range(count):
            x = (i - (count - 1) / 2) * 2 * span
            phase = (i * .23) % 1.0 if clip != "death" else 0.0
            pose = own[clip].pose((t + phase) % 1.0 if own[clip].loops else t)
            if clip == "death":
                pose = dict(pose)
            bones = b.solve(pose)
            out.append({n: place(np.eye(3), vec(x, -ahead, 0)) @ m for n, m in bones.items()})
        return out
    def cart(roll, shake=0.0, tilt=0.0):
        body = place(turn(shake, tilt, 0), vec(0, behind - ahead, radius))
        r = body @ place(turn(math.degrees(roll)), vec(0, 0, 0))
        return {"cart": body, "wheel_r": r, "wheel_l": r, "pole": body}
    def men(body, first, second):
        left = body @ place(np.eye(3), vec(.42, -.05, floor - radius))
        right = body @ place(np.eye(3), vec(-.42, .20, floor - radius))
        return [solve({**upper("idle.civil", .3, STANDING, REINS), "hr": (-.18, -.72, 2.35), "hl": (.18, -.72, 2.35), **first}, left), solve(second, right)]
    team.rest_cart = cart(0.0)
    def add(label, seconds, second, gait, turns=0, shake=0.0, **more):
        def parts(t):
            c = cart(2 * math.pi * turns * t, shake * wave(t, 0, 2), shake * .5 * wave(t))
            return men(c["cart"], {"spine": (6 if turns else 0, 0, 0)}, second(t)) + horses(gait, t) + [c]
        team.clips.append(Joint(label, seconds, parts, **more))
    for stance in ("spear", "javelin", "bow", "crossbow", "civil"):
        hold = f"idle.{stance}"
        add(f"idle.{stance}", 6.0, lambda t, c=hold: upper(c, t, STANDING), "idle")
        for gait in ("walk", "trot", "run"):
            clip = own[gait]
            # Whole turns only, so that the movement closes; the ground hides the rest.
            turns = max(1, round(clip.stride * clip.seconds / (2 * math.pi * radius) * 2)) / 2      # spokes look the same after half a turn
            add(f"{gait}.{stance}", clip.seconds, lambda t, c=hold: upper(c, .3, STANDING), gait, turns, {"walk": .4, "trot": .8, "run": 1.1}[gait], stride=clip.stride)
    for label in ("ranged.javelin", "ranged.bow", "ranged.crossbow"):
        c = PEOPLE[label]
        add(label, c.seconds, lambda t, f=label: upper(f, t, STANDING), "idle", hit=c.hit)
    c = PEOPLE["melee.spear_low"]
    add("melee", c.seconds, lambda t: upper("melee.spear_low", t, STANDING), "idle", hit=c.hit)
    fall = own["death"]
    def dies(t):
        s = min(t / .7, 1.0)
        c = cart(0, 10 * s, 24 * s)
        limp = {**upper("idle.civil", .3, STANDING), "spine": (40 * s, 20 * s, 0), "head": (24 * s, 0, 0), "pel": (0, 0, -.9 * s), "hr": (-.8, -.4, 2.2 - s), "hl": (.8, -.4, 2.2 - s), "on_r": 1.0 - (t > .4)}
        return men(c["cart"], limp, limp) + horses("death", t) + [c]
    team.clips.append(Joint("death", fall.seconds, dies, loops=False))
    return team


def shoal(name, fish="tuna", count=6, gulls=2):
    """Fish that swim in circles and jump now and then, with birds above them."""
    team = Team(name, [fish] * count + ["gull"] * gulls)
    b, g = KINDS[fish], KINDS["gull"]
    swim = {c.name: c for c in ANIMAL[fish]}["walk"]
    circle = {c.name: c for c in ANIMAL["gull"]}["circle"]
    def parts(t):
        out = []
        for i in range(count):
            r, turns = 1.0 + .55 * (i % 3), 1 if i % 3 else 2
            a = 2 * math.pi * (t * turns + i * .37)
            pose = dict(swim.pose((t * 12 + i * .21) % 1.0))
            leap = max(0.0, 1 - ((((t * turns + i * .13) % 1.0) - .5) / .045) ** 2) if i in (1, 4) else 0.0
            slope = -(((t * turns + i * .13) % 1.0) - .5) / .045 if leap > 0 else 0.0
            pose["body"] = (r * math.cos(a), r * math.sin(a), -.22 - .10 * (i % 2) + .95 * leap)
            pose["body_r"] = (-40 * slope, 0, math.degrees(a) + 180)
            out.append(b.solve(pose))
        for i in range(gulls):
            pose = dict(circle.pose((t + i * .43) % 1.0))
            pose["body"] = np.asarray(pose["body"], float) * (.8 - .25 * i, .8 - .25 * i, .75 + .2 * i)
            out.append(g.solve(pose))
        return out
    team.clips = [Joint("idle", 14.0, parts)]
    return team


RIDING = ("spear", "sword", "javelin", "bow", "crossbow", "axe", "civil")
TEAMS = [
    rider_team("rider.horse", "horse", (.07, 1.525), astride(), RIDING),
    rider_team("rider.camel", "camel", (-.06, 2.10), astride(.66, .66, -.30), ("spear", "javelin", "bow", "civil"), 4.0),
    war_elephant("crew.elephant_african", "elephant_african", (.0, .20, 2.46, .26), (0, 1.02, 2.42)),
    war_elephant("crew.elephant_asian", "elephant_asian", (.0, .20, 2.46, .26), (0, 1.02, 2.42)),
    chariot("chariot.two", count=2), chariot("chariot.four", count=4, span=.92), shoal("shoal"),
]
