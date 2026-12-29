"""Trial pieces to look at the kit."""
from kit import X, Y, Z, vec
import things as t
from works import look, work


@work("sample/pots")
def pots(s):
    t.vases(s, 6, 3.0, 1.2)
    with s.here(2.6, 0): t.pot(s)
    with s.here(3.8, 0): t.barrel(s)
    with s.here(5.0, 0): t.crate(s, content="apples")
    with s.here(6.2, 0): t.basket(s)
    with s.here(7.6, 0): t.sacks(s)
    with s.here(9.6, 0): t.bale(s)
    with s.here(-4.4, 0): t.firewood(s)


@work("sample/trade")
def trade(s):
    t.stall(s)
    with s.here(5, 0): t.cart(s)
    with s.here(9, 0): t.well(s, roof="tiles")
    with s.here(-4, 0): t.anvil(s)
    with s.here(-6.5, 0): t.hearth(s)
    with s.here(-9.5, 0): t.spear_rack(s)
    with s.here(-12, 0): t.armour_stand(s)


@work("sample/gods")
def gods(s):
    with s.here(-7): t.statue(s, t.NAKED, "idle.spear")
    with s.here(-4): t.statue(s, t.GODDESS, "idle.civil")
    with s.here(-1): t.statue(s, t.WARRIOR, "idle.spear", tint=t.BRONZE, strip="bronze")
    with s.here(2.5): t.pedestal(s, 1.4, 3.6, 1.2)
    with s.here(2.5, 0, 1.2): t.animal(s, "lion")
    with s.here(6.5): t.rider(s)
    with s.here(10.5): t.altar(s)
    with s.here(13.5): t.tripod(s)
    with s.here(-10): t.obelisk(s)
    with s.here(-13): t.stele(s)


@work("sample/columns")
def columns(s):
    for i, order in enumerate(("doric", "ionic", "corinthian", "tuscan", "lotus", "papyrus", "palm", "persian", "bell", "wood", "minoan")):
        s.column(vec((i - 5) * 2.6, 0, 0), 6.5, .5, order)


@work("sample/roofs")
def roofs(s):
    for i, kind in enumerate(("tiles", "thatch", "shingles", "reed")):
        x = (i - 1.5) * 9
        s.use("fixed", (.92, .86, .74))
        o = [dict(s=2, z=2.2, w=.9, h=1.2, shutters=True, look=("windows", 1)), dict(s=4.6, z=.3, w=1.3, h=2.4, look=("doors", 1), steps=1)]
        for a, b, n in (((x - 3, -3), (x + 3, -3), 1), ((x + 3, -3), (x + 3, 4), 0), ((x + 3, 4), (x - 3, 4), 0), ((x - 3, 4), (x - 3, -3), 0)):
            s.wall(a, b, 0, 4.4, ("plaster", "daub", "planks", "mudbrick")[i], o if n else ())
        s.use("fixed", [(.80, .46, .31), (.80, .66, .40), (.56, .46, .36), (.76, .64, .40)][i])
        s.gable_roof(x - 3, x + 3, -3, 4, 4.4, 2.2 if i == 0 else 3.4, "y", kind, wall=("plaster", "daub", "planks", "mudbrick")[i], wall_tint=(.92, .86, .74))


@work("sample/rounds")
def rounds(s):
    s.use("fixed", (.86, .78, .62))
    s.lathe(vec(-8, 0, 0), [(4, 0), (4, 3)], "daub", s.segments(24, 14, 8))
    s.use("fixed", (.80, .66, .40))
    s.cone_roof(vec(-8, 0, 0), 4, 3, 4.6)
    s.use("fixed", (.80, .46, .31))
    s.hip_roof(-2, 5, -3, 3, 4, 2.4)
    s.use("fixed", (.42, .42, .44))
    s.hip_roof(8, 16, -3, 3, 4, 3.0, "grey", 1.1, sag=.35, lift=.7)
    s.use("fixed", (.80, .66, .40))
    s.vault(19, 25, -4, 4, 4, 3.2, pointed=.6)
    s.use("fixed", (.80, .76, .66))
    for i, kind in enumerate(("square", "capped", "round", "steps", "swallow", "point")):
        s.merlons((-10 + i * 6, -9), (-5 + i * 6, -9), 0, kind)
    s.flag(vec(27, -4, 0), 6, part=0), s.flag(vec(30, -4, 0), 6, hang=True, size=(1.6, 2.4), emblem=5)


for n in ("pots", "trade", "gods", "columns", "roofs", "rounds"):
    look("sample/" + n, "sample/" + n)
