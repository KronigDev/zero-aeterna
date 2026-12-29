"""Every piece that people are put together from: name -> (function of the detail, names of what lies around it)."""
import body as b
import gear as g
from mesh import Part

PIECES = {}


def piece(name, make, around=()):
    assert name not in PIECES, name
    PIECES[name] = (make, tuple(around.split()) if isinstance(around, str) else around)


def neck(detail, female=False):
    s = Part(detail)
    b.neck(s, female)
    return s


def about_turn(s):
    """Everything looks towards -y in the end."""
    s.points = [p * (-1, -1, 1) for p in s.points]
    return s


def belt(detail):
    s = Part(detail)
    b.belt_at(s, b.MALE, 2.31)
    return s


MAN, WOMAN = "head.m neck.m torso.m arms.m legs.m", "head.f neck.f arms.f legs.f"
for k, f in (("m", False), ("f", True)):
    all_ = WOMAN if f else MAN
    piece(f"head.{k}", lambda d, f=f: b.head(d, f), f"neck.{k} hair.short tunic.short" if not f else "neck.f hair.bun gown.peplos")
    piece(f"neck.{k}", lambda d, f=f: neck(d, f), f"head.{k} torso.m tunic.short")
    piece(f"arms.{k}", lambda d, f=f: b.arms(d, f), "torso.m tunic.sleeveless")
    piece(f"legs.{k}", lambda d, f=f: b.legs(d, f, None), "torso.m feet.bare")
    piece(f"legs.{k}.short", lambda d, f=f: b.legs(d, f, None, hem=1.32), "tunic.short feet.bare")
    piece(f"legs.{k}.long", lambda d, f=f: b.legs(d, f, None, hem=0.95), "tunic.long feet.bare")
    piece(f"shins.{k}", lambda d, f=f: b.legs(d, f, None, upper=False, hem=0.5), "gown.peplos feet.bare")
piece("torso.m", lambda d: b.bare_torso(d), "arms.m head.m legs.m")
for k in ("bare", "sandals", "shoes", "boots", "high_boots"):
    piece(f"feet.{k}", lambda d, k=k: b.feet(d, k), "legs.m")
for k in ("short", "cropped", "curly", "bald", "long", "wild", "braids", "bun", "bun_high", "topknot", "ponytail", "cornrows", "afro"):
    piece(f"hair.{k}", lambda d, k=k: b.hair(d, k), "head.m neck.m tunic.short")
for k in ("stubble", "short", "full", "long", "persian", "moustache", "goatee"):
    piece(f"beard.{k}", lambda d, k=k: b.beard(d, k), "head.m neck.m tunic.short")

# Clothes.
piece("tunic.short", lambda d: b.tunic(d, 1.32), MAN)
piece("tunic.sleeveless", lambda d: b.tunic(d, 1.32, sleeves=0.10), MAN)
piece("tunic.short_sleeved", lambda d: b.tunic(d, 1.28, sleeves=1.10), MAN)
piece("tunic.long", lambda d: b.tunic(d, 0.95, flare=0.13), MAN)
piece("tunic.long_sleeved", lambda d: b.tunic(d, 0.98, sleeves=1.16, flare=0.14), MAN)
piece("tunic.f.short", lambda d: b.tunic(d, 1.12, True), WOMAN)
piece("tunic.f.long", lambda d: b.tunic(d, 0.60, True, sleeves=0.55), WOMAN)
piece("gown.peplos", lambda d: b.gown(d), WOMAN)
piece("gown.sleeved", lambda d: b.gown(d, sleeves=1.12, over=False, flare=0.16), WOMAN)
piece("gown.plain", lambda d: b.gown(d, sleeves=0.12, over=False, flare=0.09), WOMAN)
piece("gown.robe", lambda d: b.gown(d, 0.18, False, sleeves=1.14, over=False, flare=0.15), MAN)
piece("gown.robe_short", lambda d: b.gown(d, 0.30, False, sleeves=0.40, over=False, flare=0.13), MAN)
piece("mantle.m", lambda d: b.mantle(d), "tunic.short " + MAN)
piece("mantle.f", lambda d: b.mantle(d, female=True), "gown.peplos " + WOMAN)
piece("trousers.wide", lambda d: b.trousers(d), MAN)
piece("trousers.bound", lambda d: b.trousers(d, bound=True), MAN)
piece("apron", lambda d: b.apron(d), MAN)
piece("apron.long", lambda d: b.apron(d, hem=0.85), MAN)
piece("belt", belt, MAN)
piece("sash", lambda d: b.sash(d), MAN)
piece("cape.long", lambda d: b.cape(d), "tunic.short head.m neck.m " + MAN)
piece("cape.short", lambda d: b.cape(d, length=1.05, wide=0.46), "tunic.short head.m " + MAN)
piece("cape.fur", lambda d: b.cape(d, length=1.30, fur=True), "tunic.short head.m " + MAN)
piece("cape.pelt", lambda d: b.cape(d, slot="third", strip="fur", border=None, length=0.95, wide=0.44, pin=True), "tunic.short head.m " + MAN)

# Armour.
for k in ("linothorax", "muscle", "mail", "scales", "lamellar", "leather", "quilt", "disc"):
    piece(f"cuirass.{k}", lambda d, k=k: b.cuirass(d, k), "tunic.short " + MAN)
piece("shoulders.lamellar", lambda d: b.shoulder_guards(d), MAN)
piece("shoulders.scales", lambda d: b.shoulder_guards(d, strip="scales", length=0.36), MAN)
piece("shoulders.mail", lambda d: b.shoulder_guards(d, strip="mail", length=0.40, wide=0.045), MAN)
piece("shoulders.leather", lambda d: b.shoulder_guards(d, "third", "leather", 0.30), MAN)
piece("sleeves.mail", lambda d: b.shoulder_guards(d, strip="mail", length=0.52, wide=0.040), MAN)
for k in ("greaves", "iron", "wraps", "leather", "fur"):
    piece(f"shin.{k}", lambda d, k=k: b.tube_on_shin(d, k, {"greaves": "metal", "iron": "metal"}.get(k, "third" if k != "wraps" else "second")), "legs.m feet.bare")
piece("bracers", lambda d: b.bracers(d), "arms.m")
piece("bangles", lambda d: b.bangles(d), MAN)

# Helmets, crests and hats.
for k in ("pilos", "corinthian", "attic", "chalcidian", "thracian", "phrygian", "boeotian", "montefortino", "coolus", "imperial", "celtic", "agris", "horned", "conical", "segments", "han", "han_iron", "sinew", "fur", "wolf"):
    piece(f"helmet.{k}", lambda d, k=k: g.helmet(d, k), "head.m neck.m torso.m")
for k, n in (("low", 1), ("high", 2), ("across", 3), ("feathers", 4), ("tuft", 5), ("sides", 6)):
    piece(f"crest.{k}", lambda d, n=n: g.helmet(d, "none", n), "helmet.attic")
piece("crest.peak", lambda d: g.helmet(d, "peak", 1), "helmet.thracian")
for k in ("petasos", "straw", "cone_straw", "tiara", "fluted", "turban", "headcloth", "scarf", "hood", "band", "diadem", "laurel", "crown_egypt", "crown_kush", "han_cap", "han_scarf", "feathers"):
    piece(f"hat.{k}", lambda d, k=k: g.hat(d, k), "head.m neck.m torso.m")

# In the hands.
for k in ("aspis", "round", "small", "pelta", "oval", "scutum_oval", "long", "hexagon", "scutum", "spara", "han", "hide", "maurya", "violin"):
    piece(f"shield.{k}", lambda d, k=k: g.shield(d, k))
piece("shield.pike", lambda d: g.shield(d, "aspis", 0.58))
for k in ("spear", "short_spear", "lance", "sarissa", "leaf_spear", "javelin", "pilum", "xiphos", "gladius", "kopis", "longsword", "akinakes", "dagger", "jian", "dao", "khopesh", "two_handed", "axe", "battle_axe", "sagaris", "ge", "club", "mace",
          "staff", "staff_snake", "crozier", "trident", "fly_whisk", "scroll", "goad", "whip", "oar", "rod", "mallet"):
    piece(f"weapon.{k}", lambda d, k=k: g.weapon(d, k))
piece("left.javelins", lambda d: g.weapon(d, "javelins", "l"))
piece("left.dagger", lambda d: g.weapon(d, "dagger", "l"))
piece("left.xiphos", lambda d: g.weapon(d, "xiphos", "l"))
piece("left.scroll", lambda d: g.weapon(d, "scroll", "l"))
for k in ("composite", "long", "angular", "han"):
    piece(f"bow.{k}", lambda d, k=k: g.bow(d, k))
piece("arrow", lambda d: g.arrow(d))
piece("sling", lambda d: g.sling(d))
piece("sling.stone", lambda d: g.sling_stone(d))
piece("crossbow", lambda d: g.crossbow(d))
piece("crossbow.big", lambda d: g.crossbow(d, True))
piece("quiver.back", lambda d: g.quiver(d), MAN)
piece("quiver.hip", lambda d: g.quiver(d, "hip"), MAN)
piece("pouch", lambda d: g.pouch(d), MAN)
piece("scabbard.short", lambda d: g.scabbard(d), MAN)
piece("scabbard.long", lambda d: g.scabbard(d, True), MAN)
piece("scabbard.right", lambda d: g.scabbard(d, False, -1), MAN)
piece("basket.back", lambda d: g.back_basket(d), "torso.m")
for k in ("axe", "pick", "hammer", "sickle", "hoe", "knife", "net"):
    piece(f"tool.{k}", lambda d, k=k: g.tool(d, k))
for k in ("wood", "stone", "metal", "grain", "fruit", "meat", "fish", "goods"):
    piece(f"load.{k}", lambda d, k=k: g.load(d, k))
for k in ("arrow", "arrow_fire", "bolt", "javelin", "stone", "boulder", "axe"):
    piece(f"flying.{k}", lambda d, k=k: about_turn(g.projectile(d, k)))
