"""Along the Nile: sloping walls with a hollow cornice, pylons with flagpoles, halls of lotus columns, sphinxes and obelisks.
Ptolemies and Kushites build with these parts."""
import math

import grammar as g
import things as t
from grammar import blend, colonnade, colours, disc, door, drape, enclosure, floor, ledge, mass, rim, window, windows
from kit import X, Y, Z, shade_of, vec
from rig import unit

BLUE, GREEN, RED, YELLOW = (.16, .36, .56), (.20, .48, .40), (.66, .22, .14), (.88, .66, .30)


def moulding(s, x0, x1, y0, y1, profile, sides="SENW", strip="stone"):
    """A profile carried around a rectangle: (out, height[, tint[, strip]]) from below; the tint belongs to the piece that ends there."""
    if s.detail == 2:
        profile = [profile[0], profile[-2], profile[-1]] if len(profile) > 3 else profile
    corner = lambda o: ((x0 - o, y0 - o), (x1 + o, y0 - o), (x1 + o, y1 + o), (x0 - o, y1 + o))
    for i, side in enumerate("SENW"):
        if side not in sides:
            continue
        for p, q in zip(profile, profile[1:]):
            a, b = corner(p[0])[i], corner(p[0])[(i + 1) % 4]
            c, d = corner(q[0])[(i + 1) % 4], corner(q[0])[i]
            tint = q[2] if len(q) > 2 and q[2] else s.tint
            what = q[3] if len(q) > 3 else strip
            n = max(1, round(math.hypot(b[0] - a[0], b[1] - a[1]) / (3 if what != "stone" else 5)))
            s.quad(vec(*a, p[1]), vec(*b, p[1]), vec(*c, q[1]), vec(*d, q[1]), what, n, 1, tint=tint)


def cavetto(s, x0, x1, y0, y1, z, high=1.1, tint=(.90, .78, .56), paint=(GREEN, RED, BLUE), sides="SENW", plain=False):
    """Round rod, hollow with painted palm leaves, flat lip. Its upper edge lies at z + high."""
    s.use("fixed", tint)
    h = high
    r = .10 * h + .04
    out = [(0, z), (r, z + .05 * h), (r * 1.35, z + .12 * h), (r, z + .19 * h), (.03, z + .22 * h), (.04, z + .34 * h), (.09 * h, z + .50 * h), (.20 * h, z + .66 * h), (.38 * h, z + .80 * h), (.40 * h, z + h), (-.3, z + h)]
    if s.detail == 1:
        out = [out[0], out[2], out[4], out[6], out[8], out[9], out[10]]
    moulding(s, x0, x1, y0, y1, out, sides)
    if plain or s.detail == 2:
        return
    # the leaves of the hollow: stripes in three colours
    curve = [(p[0] + .012, p[1]) for p in (out[4:9] if s.detail == 0 else out[2:5])]
    corner = lambda o: ((x0 - o, y0 - o), (x1 + o, y0 - o), (x1 + o, y1 + o), (x0 - o, y1 + o))
    for i, side in enumerate("SENW"):
        if side not in sides:
            continue
        long = max(math.dist(corner(0)[i], corner(0)[(i + 1) % 4]), .1)
        wide = .34 if s.detail == 0 else 1.0
        n = max(3, round(long / wide))
        for k in range(n):
            f0, f1 = (k + .14) / n, (k + .86) / n
            s.use("fixed", paint[k % len(paint)])
            for (o0, h0), (o1, h1) in zip(curve, curve[1:]):
                a, b, c, d = (vec(*corner(o)[j], hh) for o, j, hh in ((o0, i, h0), (o0, (i + 1) % 4, h0), (o1, (i + 1) % 4, h1), (o1, i, h1)))
                s.poly([a + (b - a) * f0, a + (b - a) * f1, d + (c - d) * f1, d + (c - d) * f0], "plaster")


def rods(s, x0, x1, y0, y1, z0, z1, batter, r=.16, tint=(.92, .80, .58), sides="SENW"):
    """Round rods along the sloping edges."""
    if s.detail == 2:
        return
    s.use("fixed", tint)
    for x, dx in ((x0, 1), (x1, -1)):
        for y, dy in ((y0, 1), (y1, -1)):
            if (dy > 0 and "S" not in sides) or (dy < 0 and "N" not in sides):
                continue
            s.pole(vec(x, y, z0), vec(x + dx * batter, y + dy * batter, z1), r, r, "stone", s.segments(8, 5, 4), caps=(False, False))


def block(s, st, x0, x1, y0, y1, h, z=0.0, batter=None, cornice=1.1, parapet=.0, base=None, paint=None, wall=None, tint=None, edges=True, skip="", merlon=False, plain=False, lip=None, **more):
    """A house body of the Nile: leaning walls, rods at the corners, a hollow cornice, a flat roof. Gives the height of the roof."""
    batter = h * .045 if batter is None else batter
    stone = lip or st.more.get("lip", st.stone)
    p = max(parapet, cornice * .55 if cornice else parapet)
    top = mass(s, st, x0, x1, y0, y1, h, z, roof="flat", base=base, batter=batter, parapet=p, merlon=merlon, wall=wall, tint=tint, quoins=False, skip=skip, **more)
    b = batter
    if cornice:
        cavetto(s, x0 + b, x1 - b, y0 + b, y1 - b, top + p - cornice * .82, cornice, stone, paint or st.more.get("leaves", (GREEN, RED, BLUE)), "".join(k for k in "SENW" if k not in skip), plain)
    if edges:
        rods(s, x0, x1, y0, y1, z + (st.base_high if z == 0 and base is not False else 0), top, b * .97, .11 + .012 * h, stone)
    return top


def relief(s, x0, x1, z0, z1, face, index=0, tint=(1, 1, 1), sheet="murals"):
    """A painted picture on a leaning wall; `face(z)` gives its y."""
    s.use("fixed", tint)
    s.picture(vec(x0, face(z0) - .03, z0), vec(x1, face(z0) - .03, z0), vec(x1, face(z1) - .03, z1), vec(x0, face(z1) - .03, z1), sheet, index)


def signs(s, x0, x1, z0, z1, face, band="glyphs", tint=(.84, .64, .34), size=None):
    """Rows of signs between lines."""
    if s.detail == 2:
        return
    s.use("fixed", tint)
    high = size or .8
    rows = max(1, int((z1 - z0) / high))
    for k in range(rows):
        a, b = z0 + (z1 - z0) * (k + .06) / rows, z0 + (z1 - z0) * (k + .94) / rows
        s.quad(vec(x0, face(a) - .025, a), vec(x1, face(a) - .025, a), vec(x1, face(b) - .025, b), vec(x0, face(b) - .025, b), band, max(1, round((x1 - x0) / (b - a) / 7)))


def winged_sun(s, x, y, z, w, h, tint=(1, 1, 1)):
    """The sun with wings over a door."""
    s.use("fixed", BLUE)
    s.quad(vec(x - w / 2, y, z), vec(x + w / 2, y, z), vec(x + w / 2, y - .12, z + h), vec(x - w / 2, y - .12, z + h), "stone")
    s.use("fixed", YELLOW)
    r = h * .36
    c = vec(x, y - .10, z + h * .5)
    if s.detail < 2:
        s.lathe(c, [(.01, .16), (r * .7, .13), (r, 0)][::-1], "bronze", s.segments(14, 8, 5), up=-Y)
        for k in (-1, 1):                            # feathers in three rows
            for row, (long, tone) in enumerate(((.98, (.86, .62, .28)), (.72, RED), (.44, GREEN))):
                n = s.segments(7, 4)
                for i in range(n):
                    f0, f1 = i / n, (i + .86) / n
                    e = w * .5 * long
                    a, b = r + (e - r) * f0, r + (e - r) * f1
                    drop = lambda q: h * (.70 - .16 * row) * (1 - .55 * q)
                    s.use("fixed", tone)
                    y_ = y - .075 - .02 * row
                    pts = [vec(x + k * a, y_, z + h * .66 - drop(f0) * .55), vec(x + k * b, y_, z + h * .66 - drop(f1) * .55), vec(x + k * b, y_, z + h * .70), vec(x + k * a, y_, z + h * .70)]
                    s.poly(pts if k > 0 else pts[::-1], "stone")


def door_frame(s, st, c, y, w, h, z=0.0, thick=.5, out=.5, sun=True, tint=None, high=1.0):
    """A stone frame with its own hollow cornice in front of a wall whose face lies at y."""
    s.use("fixed", tint or st.stone)
    for k in (-1, 1):
        a, b = sorted((c + k * w / 2, c + k * (w / 2 + thick)))
        s.block(a, b, y - out, y + .3, z - .6, z + h, "stone", bevel=.03)
        signs(s, a + .06, b - .06, z + .3, z + h - .1, lambda z_: y - out, tint=(.86, .60, .30), size=.7) if s.detail == 0 else None
    s.block(c - w / 2 - thick, c + w / 2 + thick, y - out, y + .3, z + h, z + h + high * .7, "stone", "TBNESW")
    cavetto(s, c - w / 2 - thick, c + w / 2 + thick, y - out, y + .3, z + h + high * .7, high * .8, tint or st.stone, st.more.get("leaves", (GREEN, RED, BLUE)), "SEW")
    s.use("fixed", tint or st.stone), s.quad(vec(c - w / 2 - thick, y - out, z + h + high * 1.5), vec(c + w / 2 + thick, y - out, z + h + high * 1.5), vec(c + w / 2 + thick, y + .3, z + h + high * 1.5), vec(c - w / 2 - thick, y + .3, z + h + high * 1.5), "stone")
    if sun:
        winged_sun(s, c, y - out - .03, z + h + .02, w + thick * 1.2, high * .68)


def mast(s, x, y, high, z=0.0, cloth="player", r=.17, lean=0.0, emblem=None):
    """A flagpole at a pylon with a long streamer."""
    s.use("fixed", (.58, .38, .22)), s.pole(vec(x, y, z - .5), vec(x, y + lean, z + high), r, r * .6, "wood", s.segments(8, 5, 4))
    s.use("fixed", t.GOLD), s.lathe(vec(x, y + lean, z + high), [(r * .6, 0), (r * .9, .2), (.01, .8)], "bronze", s.segments(8, 5, 4))
    s.flag(vec(x, y + lean, z + high - 2.6), 2.4, (3.2, 1.0), 16, tip=None, swallow=True, r=.05, cloth=cloth) if s.detail < 2 or True else None


def pylon(s, st, x, y, w, depth, h, gap, gate_h, batter=None, murals=(0, 0), masts=1, banner=True, wall="ashlar_fine", tint=None, cornice=1.6, sun=True, passage=True, glyphs=True, walk=None, back=True):
    """Two leaning towers and the gate between them; the front lies at y, `w` is the width of all."""
    batter = h * .075 if batter is None else batter
    tint = tint or st.fort_tint
    stone = st.stone
    side = (w - gap) / 2
    face = lambda z: y + batter * z / h
    for k in (-1, 1):
        a, b = sorted((x + k * gap / 2, x + k * w / 2))
        block(s, st, a, b, y, y + depth, h, 0, batter, cornice, wall=wall, tint=tint, base=("ashlar", shade_of(tint, .86), 1.6))
        if s.detail < 2:
            in_ = batter * .75 + .5
            if murals is not None:
                relief(s, a + in_, b - in_, h * .24, h * .70, face, murals[0 if k < 0 else 1], (1.0, .97, .92))
                if back:
                    f = lambda z: y + depth - batter * z / h
                    s.use("fixed", (1, .97, .92)), s.picture(vec(b - in_, f(h * .24) + .03, h * .24), vec(a + in_, f(h * .24) + .03, h * .24), vec(a + in_, f(h * .70) + .03, h * .70), vec(b - in_, f(h * .70) + .03, h * .70), "murals", murals[1 if k < 0 else 0])
            if glyphs:
                signs(s, a + in_, b - in_, h * .73, h * .73 + 1.0, face, "glyphs", (.92, .68, .36), 1.0)
                signs(s, a + in_ * .7, b - in_ * .7, 1.8, h * .22, face, "lotus", (.40, .60, .50), .9)
        for i in range(masts):
            c = (a + b) / 2 + (i - (masts - 1) / 2) * side * .5
            if s.detail < 2:
                s.use("fixed", shade_of(tint, .62)), s.quad(vec(c - .30, face(1.5) - .035, 1.5), vec(c + .30, face(1.5) - .035, 1.5), vec(c + .30, face(h * .9) - .035, h * .9), vec(c - .30, face(h * .9) - .035, h * .9), "stone")
            mast(s, c, y - .32, h + 5.0, lean=batter * .9)
        if banner:
            c = (a + b) / 2 if not masts else a + (b - a) * (.22 if k > 0 else .78)
            drape(s, c, face(h * .66) - .02, h * .70, w=min(side * .30, 2.2), h=h * .34, emblem=st.emblem)
    # the gate
    d0, d1 = y + depth * .16, y + depth * .84
    s.use("fixed", tint)
    for k in (-1, 1):
        p, q = sorted((x + k * gap / 2 + k * .4, x + k * (gap / 2 - .55)))
        s.block(p, q, d0, d1, -1, gate_h, "ashlar_fine")
    s.block(x - gap / 2 - .4, x + gap / 2 + .4, d0, d1, gate_h, gate_h + 1.3, "ashlar_fine", "TBNESW")
    cavetto(s, x - gap / 2 - .3, x + gap / 2 + .3, d0, d1, gate_h + 1.3, 1.2, stone, st.more.get("leaves", (GREEN, RED, BLUE)), "SN")
    s.use("fixed", stone), s.quad(vec(x - gap / 2 - .3, d0, gate_h + 2.5), vec(x + gap / 2 + .3, d0, gate_h + 2.5), vec(x + gap / 2 + .3, d1, gate_h + 2.5), vec(x - gap / 2 - .3, d1, gate_h + 2.5), "paving")
    if sun:
        winged_sun(s, x, d0 - .03, gate_h + .08, gap - .3, 1.15)
    if not passage:
        s.use("fixed", (1, 1, 1)), s.picture(vec(x - gap / 2 + .5, d0 + .8, 0), vec(x + gap / 2 - .5, d0 + .8, 0), vec(x + gap / 2 - .5, d0 + .8, gate_h), vec(x - gap / 2 + .5, d0 + .8, gate_h), "doors", 3)


def nemes(s, r, tint, cloth=((.88, .66, .30), BLUE), crown=False, beard=True):
    """The head of a king with his striped cloth, its middle at the origin."""
    n = s.segments(12, 7, 5)
    s.use("fixed", tint)
    s.lathe(vec(0, -r * .10, -r * 1.05), [(r * .42, 0), (r * .60, r * .25), (r * .74, r * .80), (r * .74, r * 1.30), (r * .55, r * 1.75), (r * .1, r * 1.95)], "stone", n)
    if s.detail < 2:
        s.block(-r * .10, r * .10, -r * 1.0, -r * .7, -r * .22, r * .18, "stone", taper=r * .02)       # nose
        if beard:
            s.hexa([(-r * .12, -r * .95, -r * 1.75), (r * .12, -r * .95, -r * 1.75), (r * .12, -r * .65, -r * 1.75), (-r * .12, -r * .65, -r * 1.75)], [(-r * .16, -r * .90, -r * .85), (r * .16, -r * .90, -r * .85), (r * .16, -r * .5, -r * .85), (-r * .16, -r * .5, -r * .85)], "stone")
        s.use("fixed", (.08, .07, .08))
        for k in (-1, 1):                            # eyes drawn with black
            s.quad(vec(k * r * .32 - r * .17, -r * .85, r * .10), vec(k * r * .32 + r * .17, -r * .85, r * .10), vec(k * r * .32 + r * .15, -r * .84, r * .22), vec(k * r * .32 - r * .15, -r * .84, r * .22), "dark")
        s.use("fixed", shade_of(tint, .8)), s.quad(vec(-r * .22, -r * .84, -r * .46), vec(r * .22, -r * .84, -r * .46), vec(r * .20, -r * .85, -r * .38), vec(-r * .20, -r * .85, -r * .38), "stone")
    a, b = cloth
    rows = 7 if s.detail == 0 else 3 if s.detail == 1 else 1
    for i in range(rows):                            # the cloth widens towards the shoulders
        f0, f1 = i / rows, (i + 1) / rows
        z0, z1 = r * 1.02 - r * 2.15 * f1, r * 1.02 - r * 2.15 * f0
        w = lambda f: r * (.82 + .78 * min(f * 1.5, 1) - .30 * max(f - .66, 0))
        for k in (-1, 1):
            x0, x1 = k * r * .66, None
            s.use("fixed", a if i % 2 == 0 else b)
            c0, c1 = [(k * r * .60, -r * .52), (k * w(f1), -r * .20), (k * w(f1), r * .42), (k * r * .30, r * .62)], [(k * r * .60, -r * .52), (k * w(f0), -r * .20), (k * w(f0), r * .42), (k * r * .30, r * .62)]
            if k < 0:
                c0, c1 = c0[::-1], c1[::-1]
            s.hexa([(*q, z0) for q in c0], [(*q, z1) for q in c1], "stone", "NESW")
    s.use("fixed", a)
    s.lathe(vec(0, r * .06, r * .52), [(r * .86, 0), (r * .82, r * .25), (r * .58, r * .50), (r * .1, r * .60)], "stone", n)
    s.use("fixed", b), s.lathe(vec(0, r * .02, r * .44), [(r * .90, 0), (r * .92, r * .12), (r * .86, r * .18)], "stone", n)
    s.use("fixed", t.GOLD)
    if s.detail < 2:
        s.block(-r * .06, r * .06, -r * 1.02, -r * .84, r * .50, r * .98, "bronze")
    if crown:
        s.use("fixed", (.72, .18, .12)), s.lathe(vec(0, r * .06, r * .9), [(r * .70, 0), (r * .84, r * .75), (r * .66, r * .8)], "stone", n)
        s.use("fixed", (.93, .90, .82)), s.lathe(vec(0, r * .06, r * 1.3), [(r * .60, 0), (r * .50, r * .9), (r * .24, r * 1.35), (r * .28, r * 1.6), (r * .02, r * 1.8)], "stone", n)


def sphinx(s, size=1.0, tint=(.88, .74, .52), ram=False, base=True, cloth=((.88, .66, .30), BLUE)):
    """A lying lion with the head of a king or a ram; looks to -y, about 5 long."""
    k = size
    if base:
        s.use("fixed", shade_of(tint, .94)), s.block(-1.1 * k, 1.1 * k, -2.9 * k, 2.7 * k, -.5, .8 * k, "stone", bevel=.06)
        s.block(-1.25 * k, 1.25 * k, -3.05 * k, 2.85 * k, -.5, .24 * k, "stone", bevel=.04)
        if s.detail == 0:
            for x in (-1.12, 1.12):
                a, b = (vec(x * k, 2.5 * k, .32 * k), vec(x * k, -2.7 * k, .32 * k)) if x < 0 else (vec(x * k, -2.7 * k, .32 * k), vec(x * k, 2.5 * k, .32 * k))
                s.use("fixed", (.86, .62, .34)), s.quad(a, b, b + Z * .42 * k, a + Z * .42 * k, "glyphs", 1)
    with s.here(0, 0, .8 * k if base else 0, 0, k):
        n = s.segments(12, 7, 5)
        s.use("fixed", tint)
        body = [vec(0, 2.0, .72), vec(0, 1.2, .82), vec(0, .1, .84), vec(0, -.9, .98), vec(0, -1.45, 1.22)]
        s.sweep(body, [.50, .72, .68, .74, .50], "stone", n, up=X, flat=1.0)
        for x in (-.52, .52):
            s.sweep([vec(x, 1.7, .42), vec(x * 1.25, 1.1, .56), vec(x * 1.32, .55, .30)], [.36, .50, .22], "stone", n, up=X)         # thighs
            s.block(x * 1.3 - .17, x * 1.3 + .17, .0, 1.3, 0, .30, "stone", bevel=.06)
            s.block(x * .92 - .19, x * .92 + .19, -2.6, -.6, 0, .36, "stone", bevel=.07)                                            # forelegs
            s.sweep([vec(x * .95, -.75, .9), vec(x * .98, -1.0, .45), vec(x * .95, -1.2, .2)], [.34, .28, .2], "stone", n, up=X)
            if s.detail == 0:
                for i in (-1, 0, 1):
                    s.ball(vec(x * .92 + i * .11, -2.6, .15), .085, "stone", sides=5)
        s.sweep([vec(0, 2.35, .5), vec(.55, 2.4, .2), vec(.95, 1.7, .12), vec(.92, .9, .14)], [.12, .10, .10, .13], "stone", s.segments(7, 5, 3))
        with s.here(0, -1.62, 1.98):
            if ram:
                s.use("fixed", tint)
                s.sweep([vec(0, .30, -.35), vec(0, -.05, .10), vec(0, -.60, -.05), vec(0, -.98, -.30)], [.46, .42, .30, .20], "stone", n, up=X)
                s.use("fixed", shade_of(tint, .86))
                for q in (-1, 1):
                    s.sweep([vec(q * .20, .05, .40), vec(q * .46, .34, .28), vec(q * .60, .38, -.10), vec(q * .62, .05, -.36), vec(q * .64, -.28, -.22), vec(q * .66, -.24, .02)], [.17, .17, .15, .12, .08, .03], "stone", s.segments(8, 5, 4), up=X)
                s.use("fixed", t.GOLD), s.lathe(vec(0, .05, .92), [(.01, -.06), (.36, -.05), (.36, .05), (.01, .06)], "bronze", s.segments(14, 8, 5), up=Y)
            else:
                nemes(s, .62, tint, cloth)


def colossus(s, size=1.0, tint=(.86, .72, .52), throne=None, crown=True, cloth=((.88, .66, .30), BLUE)):
    """A king who sits with his hands on his knees; about 6 high at size 1."""
    k = size
    s.use("fixed", throne or shade_of(tint, .92))
    s.block(-1.15 * k, 1.15 * k, -1.9 * k, 1.5 * k, -.5, .5 * k, "stone", bevel=.06)
    s.block(-1.0 * k, 1.0 * k, -.35 * k, 1.35 * k, .5 * k, 2.1 * k, "stone", bevel=.05), s.block(-1.0 * k, 1.0 * k, 1.0 * k, 1.35 * k, 2.1 * k, 3.0 * k, "stone", bevel=.05)
    if s.detail == 0:
        for x in (-1.012, 1.012):
            a, b = (vec(x * k, 1.2 * k, .7 * k), vec(x * k, -.2 * k, .7 * k)) if x < 0 else (vec(x * k, -.2 * k, .7 * k), vec(x * k, 1.2 * k, .7 * k))
            s.use("fixed", (.80, .56, .30)), s.quad(a, b, b + Z * 1.2 * k, a + Z * 1.2 * k, "glyphs", 1, 2)
    with s.here(0, 0, .5 * k, 0, k):
        n = s.segments(10, 7, 4)
        s.use("fixed", tint)
        for x in (-.40, .40):
            s.hexa([(x - .27, -1.55, 0), (x + .27, -1.55, 0), (x + .27, -.62, 0), (x - .27, -.62, 0)], [(x - .20, -1.45, .25), (x + .20, -1.45, .25), (x + .20, -.65, .30), (x - .20, -.65, .30)], "stone", "TNESW")
            s.sweep([vec(x, -.85, .1), vec(x, -.86, .8), vec(x, -.92, 1.75)], [.22, .30, .32], "stone", n)
            s.sweep([vec(x, -1.0, 1.82), vec(x, -.2, 1.85), vec(x, .5, 1.85)], [.33, .38, .42], "stone", n, up=X)
            s.sweep([vec(x * 2.15, .30, 3.55), vec(x * 2.35, .18, 2.75), vec(x * 1.7, -.55, 2.22), vec(x * 1.15, -.98, 2.20)], [.24, .22, .18, .15], "stone", n)
            s.use("fixed", (.88, .66, .30)), s.lathe(vec(x * 2.32, .20, 3.02), [(.25, 0), (.25, .22)], "bronze", n), s.use("fixed", tint)
        s.use("fixed", shade_of(tint, 1.08)), s.hexa([(-.80, -.85, 1.55), (.80, -.85, 1.55), (.80, .75, 1.55), (-.80, .75, 1.55)], [(-.72, -.80, 2.2), (.72, -.80, 2.2), (.66, .7, 2.3), (-.66, .7, 2.3)], "relief", "SEWT")
        s.use("fixed", tint)
        s.hexa([(-.56, -.02, 2.0), (.56, -.02, 2.0), (.56, .85, 2.0), (-.56, .85, 2.0)], [(-.92, -.12, 3.45), (.92, -.12, 3.45), (.92, .75, 3.45), (-.92, .75, 3.45)], "stone", "NESW", split=1)
        s.hexa([(-.92, -.12, 3.45), (.92, -.12, 3.45), (.92, .75, 3.45), (-.92, .75, 3.45)], [(-.40, .02, 3.9), (.40, .02, 3.9), (.40, .6, 3.9), (-.40, .6, 3.9)], "stone")
        s.use("fixed", cloth[1]), s.hexa([(-.62, -.17, 3.20), (.62, -.17, 3.20), (.62, 0, 3.20), (-.62, 0, 3.20)], [(-.55, -.10, 3.70), (.55, -.10, 3.70), (.5, .1, 3.7), (-.5, .1, 3.7)], "chevrons", "S")
        with s.here(0, .16, 4.42): nemes(s, .60, tint, cloth, crown)


def silo(s, r=1.7, h=5.0, tint=(.86, .68, .48), door_z=.2, ladder=True):
    """A granary of mud: a tall dome with an opening on top."""
    s.use("fixed", tint)
    n = s.segments(22, 12, 7)
    s.lathe(vec(0, 0, 0), [(r, -1), (r, h * .30), (r * .97, h * .45), (r * .86, h * .64), (r * .64, h * .82), (r * .36, h * .94), (r * .26, h * .97), (r * .28, h), (r * .20, h)], "daub", n)
    s.use("fixed", (.10, .08, .07)), s.cap([vec(r * .2 * math.cos(2 * math.pi * i / 8), r * .2 * math.sin(2 * math.pi * i / 8), h - .02) for i in range(8)], "dark", None, True)
    if s.detail < 2:
        s.use("fixed", (.46, .31, .19)), s.block(-.42, .42, -r - .10, -r * .9, door_z, door_z + 1.0, "planks", bevel=.03)
        s.use("fixed", shade_of(tint, .84)), s.block(-.56, .56, -r - .06, -r * .9, door_z - .14, door_z + 1.16, "daub")
        s.use("fixed", shade_of(tint, .86)), s.lathe(vec(0, 0, 0), [(r * 1.02, h * .30), (r * 1.03, h * .33), (r * .99, h * .36)], "daub", n)


def pigeon_tower(s, r=1.9, h=8.5, tint=(.92, .80, .60), band=((.72, .30, .18), (.94, .90, .80))):
    """A tall cone full of nests, with poles to sit on."""
    s.use("fixed", tint)
    n = s.segments(22, 12, 7)
    at_ = lambda f: r * (1 - .46 * f ** 1.2)
    s.lathe(vec(0, 0, 0), [(r, -1)] + [(at_(f), h * f) for f in (.0, .25, .5, .75, .92)] + [(at_(.96), h * .95), (at_(1) * .7, h), (.05, h * 1.03)], "daub", n)
    if s.detail == 2:
        return
    for k, f in enumerate((.42, .60, .78)):
        z = h * f
        s.use("fixed", band[k % 2]), s.lathe(vec(0, 0, 0), [(at_(f) + .02, z - .34), (at_(f) + .02, z + .10)], "plaster", n)
        m = 9 if s.detail == 0 else 5
        for i in range(m):
            a = 2 * math.pi * (i + .5 * (k % 2)) / m
            d = vec(math.cos(a), math.sin(a), 0)
            w = vec(-math.sin(a), math.cos(a), 0)
            c = d * (at_(f + .05) + .025) + Z * (z + .48)
            s.use("fixed", (.10, .08, .07)), s.poly([c - w * .13 - Z * .14, c + w * .13 - Z * .14, c + Z * .18], "dark")
            if s.detail == 0:
                s.use("fixed", (.50, .35, .22)), s.bar(c - Z * .26 - d * .1, c - Z * .26 + d * .5, .06, .06)
    if s.detail == 0:                                # white doves
        for i in range(6):
            a = s.chance(0, 6.28)
            with s.here(math.cos(a) * (at_(.8) + .4), math.sin(a) * (at_(.8) + .4), h * (.42 + .18 * (i % 3)) + .32, s.chance(0, 360)):
                s.use("fixed", (.93, .91, .87)), s.ball(vec(0, 0, .10), .13, "plaster", sides=5, flat=.8), s.ball(vec(0, -.13, .22), .07, "plaster", sides=4), s.hexa([(-.05, .08, .08), (.05, .08, .08), (.06, .32, .05), (-.06, .32, .05)], [(-.05, .08, .13), (.05, .08, .13), (.06, .32, .08), (-.06, .32, .08)], "plaster")


def catcher(s, st, x, y, z, w=1.7, turn=0.0):
    """A wedge on the roof that leads the north wind into the house."""
    with s.here(x, y, z, turn):
        s.use("fixed", st.wall_tint)
        a, b, h = w / 2, w * .75, w * .95
        s.poly([vec(a, -b, 0), vec(a, b, 0), vec(a, b, h)], st.wall), s.poly([vec(-a, b, 0), vec(-a, -b, 0), vec(-a, b, h)], st.wall)
        s.poly([vec(-a, -b, 0), vec(a, -b, 0), vec(a, b, h), vec(-a, b, h)], st.wall)
        s.use("fixed", (.12, .10, .09)), s.poly([vec(a - .12, b - .15, .1), vec(-a + .12, b - .15, .1), vec(-a + .12, b - .15, h - .1), vec(a - .12, b - .15, h - .1)], "dark")
        s.use("fixed", st.wood), s.bar(vec(-a - .1, b, h), vec(a + .1, b, h), .16, .16)


def shade_roof(s, x0, x1, y0, y1, z, high=2.6, tint=(.80, .68, .42), wood=(.50, .35, .22), cloth=None, lean=.25):
    """A light roof of reed or cloth on thin poles."""
    s.use("fixed", wood)
    nx, ny = max(1, round((x1 - x0) / 3)), max(1, round((y1 - y0) / 3))
    for i in range(nx + 1):
        for j in range(ny + 1):
            if 0 < i < nx and 0 < j < ny:
                continue
            f = j / ny
            s.pole(vec(x0 + .15 + (x1 - x0 - .3) * i / nx, y0 + .15 + (y1 - y0 - .3) * f, z - .1), vec(x0 + .15 + (x1 - x0 - .3) * i / nx, y0 + .15 + (y1 - y0 - .3) * f, z + high + lean * f), .09, .08, "bark", s.segments(6, 4, 3))
    if s.detail < 2:
        for i in range(nx + 1):
            x = x0 + .15 + (x1 - x0 - .3) * i / nx
            s.bar(vec(x, y0 - .2, z + high), vec(x, y1 + .2, z + high + lean), .12, .12)
    a, b, c, d = vec(x0 - .25, y0 - .35, z + high + .08), vec(x1 + .25, y0 - .35, z + high + .08), vec(x1 + .25, y1 + .35, z + high + lean + .12), vec(x0 - .25, y1 + .35, z + high + lean + .12)
    if cloth:
        s.use(cloth if isinstance(cloth, str) else "fixed", None if isinstance(cloth, str) else cloth)
        s.quad(a, b, c, d, "linen", nx, ny), s.quad(b, a, d, c, "linen", nx, ny)
    else:
        s.use("fixed", tint), s.hexa([a, b, c, d], [p + Z * .16 for p in (a, b, c, d)], "reed", split=2 if s.detail == 0 else 1)


def outer_stair(s, x0, x1, y0, y1, z, side="S", tint=(.90, .80, .62), strip="plaster"):
    """A solid flight of steps along a wall."""
    s.use("fixed", tint)
    s.steps(x0, x1, y0, y1, 0, z, side, strip)


def palm(s, x, y, h=9.0, lean=0.0, **more):
    if s.detail == 2:
        s.use("fixed", (.52, .40, .28)), s.pole(vec(x, y, 0), vec(x, y, h * .8), .3, .2, "bark", 4)
        s.use("fixed", (.36, .50, .20)), s.lathe(vec(x, y, h * .78), [(.4, 0), (h * .30, h * .02), (h * .16, h * .20), (.1, h * .26)], "leaf", 6)
        return
    with s.here(x, y, 0, s.chance(0, 360), h / 7.4), s.rougher(1 if s.detail == 0 and h < 0 else 0): t.palm_of(s, 6.5, **more)


def lotus_pool(s, x, y, w, d, st, z=0.0):
    with s.here(x, y, z): t.pool(s, w, d, st.stone, (.16, .42, .44), rim=.4, high=.4)


def hall(s, st, x0, x1, y0, y1, h, nx, ny, z=0.0, r=.6, order=None, roof=True, screen=True, cornice=1.4, skip=(), tint=None, beam=.8):
    """Rows of columns under a flat roof with a hollow cornice; low walls stand between the front ones."""
    a0, a1, b0, b1 = x0 + r * 1.5, x1 - r * 1.5, y0 + r * 1.5, y1 - r * 1.5
    for i in range(nx):
        for j in range(ny):
            if s.detail == 2 and 0 < i < nx - 1 and 0 < j:
                continue
            if (i, j) in skip:
                continue
            s.column(vec(a0 + (a1 - a0) * i / max(nx - 1, 1), b0 + (b1 - b0) * j / max(ny - 1, 1), z), h, r, order or st.order, tint or st.column, st.column_paint, second=st.more.get("capital"))
    s.use("fixed", st.stone)
    top = z + h + beam
    for (p, q) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        d = unit(vec(*q, 0) - vec(*p, 0))
        n = vec(-d[1], d[0], 0) * r * 1.3
        for side in (0, 1):
            a, b = (vec(*p, z + h), vec(*q, z + h)) if side == 0 else (vec(*q, z + h) + n * 2 - d * r * 2.6, vec(*p, z + h) + n * 2 + d * r * 2.6)
            s.quad(a, b, b + Z * beam, a + Z * beam, "ashlar_fine", max(1, round(math.hypot(q[0] - p[0], q[1] - p[1]) / 5)))
        s.poly([vec(*q, z + h), vec(*p, z + h), vec(*p, z + h) + n * 2 + d * r * 2.6, vec(*q, z + h) + n * 2 - d * r * 2.6], "ashlar_fine")
    if s.detail < 2:
        s.use("fixed", (.92, .68, .36)), s.quad(vec(x0, y0 - .02, z + h + .1), vec(x1, y0 - .02, z + h + .1), vec(x1, y0 - .02, top - .06), vec(x0, y0 - .02, top - .06), "glyphs", max(1, round((x1 - x0) / 5)))
    cavetto(s, x0, x1, y0, y1, top, cornice, st.stone, st.more.get("leaves", (GREEN, RED, BLUE)))
    if roof:
        s.use("fixed", shade_of(st.stone, .96)), s.quad(vec(x0, y0, top + cornice * .7), vec(x1, y0, top + cornice * .7), vec(x1, y1, top + cornice * .7), vec(x0, y1, top + cornice * .7), "paving", max(1, round((x1 - x0) / 4)), max(1, round((y1 - y0) / 4)))
        if s.detail < 2:
            s.use("fixed", (.24, .36, .54)), s.quad(vec(x0, y1, z + h + .02), vec(x1, y1, z + h + .02), vec(x1, y0, z + h + .02), vec(x0, y0, z + h + .02), "coffers", max(1, round((x1 - x0) / 4)), max(1, round((y1 - y0) / 4)))
    if screen:
        n = nx - 1
        middle = (n - 1) / 2
        for i in range(n):
            if abs(i - middle) < .6:
                continue
            p, q = a0 + (a1 - a0) * i / n + r * .8, a0 + (a1 - a0) * (i + 1) / n - r * .8
            s.use("fixed", st.stone), s.block(p, q, b0 - .3, b0 + .3, z - .2, z + h * .46, "ashlar_fine")
            cavetto(s, p, q, b0 - .3, b0 + .3, z + h * .46, .6, st.stone, st.more.get("leaves", (GREEN, RED, BLUE)), "SN")
            if s.detail == 0:
                relief(s, p + .15, q - .15, z + .4, z + h * .42, lambda z_: b0 - .3, 0, (1, .96, .9))
    return top + cornice * .7


def kiosk(s, st, x, y, w, d, h, nx=3, ny=4, z=0.0, r=.5, roof=False, floor_high=.5, turn=0.0):
    """An open pavilion of columns with walls between them, as on Philae."""
    with s.here(x, y, z, turn):
        s.use("fixed", st.stone), s.block(-w / 2 - .5, w / 2 + .5, -d / 2 - .5, d / 2 + .5, -1.5, floor_high, "ashlar_fine", cap_strip="paving", bevel=.05)
        a, b = w / 2 - r * 1.4, d / 2 - r * 1.4
        z0 = floor_high
        spots = [(-a + 2 * a * i / (nx - 1), -b) for i in range(nx)] + [(a, -b + 2 * b * j / (ny - 1)) for j in range(1, ny)] + [(a - 2 * a * i / (nx - 1), b) for i in range(1, nx)] + [(-a, b - 2 * b * j / (ny - 1)) for j in range(1, ny - 1)]
        for px, py in spots:
            s.column(vec(px, py, z0), h, r, st.order, st.column, st.column_paint, second=st.more.get("capital"))
            s.use("fixed", st.stone), s.block(px - r * .8, px + r * .8, py - r * .8, py + r * .8, z0 + h, z0 + h + .8, "stone")
        for i, (p, q) in enumerate(zip(spots, spots[1:] + spots[:1])):
            middle = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            door_here = abs(middle[0]) < a / nx * 1.6 and abs(abs(middle[1]) - b) < .1
            if door_here:
                continue
            u = unit(vec(q[0] - p[0], q[1] - p[1], 0))
            long = math.dist(p, q)
            with s.here(middle[0], middle[1], z0, math.degrees(math.atan2(u[1], u[0]))):
                e = long / 2 - r * .8
                s.use("fixed", st.stone), s.block(-e, e, -.28, .28, -.1, h * .5, "ashlar_fine")
                cavetto(s, -e, e, -.28, .28, h * .5, .55, st.stone, st.more.get("leaves", (GREEN, RED, BLUE)), "SN")
                if s.detail == 0:
                    relief(s, -e + .1, e - .1, .5, h * .46, lambda z_: -.28, 0, (1, .96, .9))
        top = z0 + h + .8
        s.use("fixed", st.stone)
        x0, x1, y0, y1 = -a - r * 1.1, a + r * 1.1, -b - r * 1.1, b + r * 1.1
        for (p, q) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            u = unit(vec(*q, 0) - vec(*p, 0))
            n = vec(-u[1], u[0], 0) * r * 1.1
            s.bar(vec(*p, top + .4) + n, vec(*q, top + .4) + n, r * 2.2, .8, "ashlar_fine", up=Z)
        cavetto(s, x0, x1, y0, y1, top + .8, 1.1, st.stone, st.more.get("leaves", (GREEN, RED, BLUE)))
        i_ = r * 2.2
        s.use("fixed", shade_of(st.stone, .9))
        if roof:
            s.quad(vec(x0, y0, top + 1.7), vec(x1, y0, top + 1.7), vec(x1, y1, top + 1.7), vec(x0, y1, top + 1.7), "paving", 3, 3)
        else:
            for p, q in (((x1 - i_, y0 + i_), (x0 + i_, y0 + i_)), ((x1 - i_, y1 - i_), (x1 - i_, y0 + i_)), ((x0 + i_, y1 - i_), (x1 - i_, y1 - i_)), ((x0 + i_, y0 + i_), (x0 + i_, y1 - i_))):
                s.poly([vec(*p, top), vec(*q, top), vec(*q, top + 1.9), vec(*p, top + 1.9)], "ashlar_fine")
            for q in ([vec(x0, y0, 0), vec(x1, y0, 0), vec(x1 - i_, y0 + i_, 0), vec(x0 + i_, y0 + i_, 0)], [vec(x1, y0, 0), vec(x1, y1, 0), vec(x1 - i_, y1 - i_, 0), vec(x1 - i_, y0 + i_, 0)], [vec(x1, y1, 0), vec(x0, y1, 0), vec(x0 + i_, y1 - i_, 0), vec(x1 - i_, y1 - i_, 0)], [vec(x0, y1, 0), vec(x0, y0, 0), vec(x0 + i_, y0 + i_, 0), vec(x0 + i_, y1 - i_, 0)]):
                s.poly([p + Z * (top + 1.9) for p in q], "stone")
        return top + 1.9
