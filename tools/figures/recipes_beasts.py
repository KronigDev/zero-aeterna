"""Recipes for animals, riders, war elephants and chariots.

    python recipes_beasts.py <folder "art" of the original> <folder of the templates> <recipes_beasts.json> [<actors to print>]
"""
import json
import random
import re
import sys
import zlib

from recipes import (ARROW, BRONZE, FIRST_LOAD, FOLK, GOLD, INDIGO, IRON, LINEN, OCHRE, RUST, SAFFRON, SAND, SILVER, TARGET, TEAL, USED, WEAPON, WHITE, WINE, WORKERS, bit, choose, person, rank_of, read_templates, with_part)

HUMAN = 24           # bones of a person; those of the mount follow
BEAST = 30
units, stances = {}, {}


def seeded(actor, i):
    return random.Random(zlib.crc32(f"{actor}/{i}".encode()))


# Wild and tame animals ------------------------------------------------------------------------------------------------

PLAIN = "#d6d6d6"      # leaves the colours of the picture as they are
HORSES = {      # coat, mane
    "bay": ("#6b4833", "#221a17"), "chestnut": ("#7e5038", "#6e4632"), "dark": ("#4a3529", "#1d1715"), "black": ("#2f2a28", "#171414"), "palomino": ("#b8986e", "#e8dcc0"), "dun": ("#a08565", "#3a2c22"),
    "gray": ("#9a9894", "#6c6a68"), "white": ("#dedad2", "#cfcac0"), "flaxen": ("#94694c", "#ead9b5"), "cherry": ("#5f382a", "#241815"), "silver": ("#b9b5ae", "#8a8680"),
}
NAMES = {"brown": "bay", "black": "black", "beige": "palomino", "tan": "dun", "cherrybay": "cherry", "white": "white", "gray": "gray", "halflinger": "flaxen", "bay_01": "bay", "bay_02": "dark", "pure_white": "white", "pure_black": "black", "chestnut_01": "chestnut", "chestnut_02": "chestnut", "dark_chestnut": "dark", "palomino_01": "palomino",
         "palomino_02": "palomino", "skewbald": "chestnut", "fading_black": "black", "cream_spotted_01": "palomino", "cream_spotted_02": "silver", "brown_spotted_01": "chestnut"}
HIDE = [("#835d44", "#5a3f2e"), ("#5a4032", "#33251e"), ("#a88a66", "#755a42"), ("#362d2c", "#1f1a1b"), ("#c2b5a0", "#9a8a70"), ("#6e4433", "#452c22")]


def beast(actor, kind, looks, pieces=(), size=1.0, stance=None, spread=.06, **more):
    """`looks`: (main, second) colours or dictionaries."""
    out = []
    for look in looks:
        own = look if isinstance(look, dict) else {"main": look[0], "second": look[1]}
        extra = own.pop("pieces", [])
        out.append({"third": "#5b3a22", "metal": BRONZE, **own, "pieces": [kind, *(f"{kind}.{p}" if isinstance(p, str) else [f"{kind}.{p[0]}", p[1]] for p in [*pieces, *extra])]})
    units[actor] = {"skeleton": kind, "stance": stance or kind, "scale": size, "spread": spread, "looks": out, **more}


def animals():
    f = "fauna/"
    horses = lambda *names: [HORSES[n] for n in names]
    every = horses("bay", "chestnut", "dark", "black", "palomino", "dun", "gray", "white", "flaxen", "cherry")
    own = ("ears", "mane", "tail")
    beast(f + "horse", "horse", every, own)
    beast(f + "horse_breed", "horse", every, own, 1.06)
    beast(f + "horse_lusitano", "horse", horses("gray", "white", "silver", "bay", "black"), own, 1.03)
    beast(f + "horse_marwari", "horse", horses("chestnut", "bay", "dun", "black", "palomino"), own)
    beast(f + "horse_persian", "horse", horses("bay", "gray", "chestnut", "white", "cherry"), own, .98)
    beast(f + "pony", "horse", horses("dun", "flaxen", "bay", "gray", "dark"), own, .80)
    beast(f + "donkey", "donkey", [("#8f867c", "#4a423c"), ("#6f5a48", "#35281f"), ("#a79c8e", "#5a5048")], ("ears", "mane", "tail"))
    beast(f + "zebra", "zebra", [(PLAIN, "#2a2422")], ("ears", "mane", "tail"))
    beast(f + "camel", "camel", [("#a98a66", "#7d6044"), ("#96755a", "#674c36"), ("#bfa988", "#957c5e"), ("#80664e", "#55402f")], ("ears", "tail"), 1.02)
    gray = [("#a39b92", "#3a3430"), ("#948b84", "#332e2b"), ("#a89a88", "#3a3430")]
    beast(f + "elephant_african_bush", "elephant_african", gray, ("ears", "tusks", "tail"), 1.20)
    beast(f + "elephant_african_forest", "elephant_african", gray, ("ears", "tusks", "tail"), .92)
    beast(f + "elephant_african_baby", "elephant_african", gray, ("ears", "tail"), .52)
    beast(f + "elephant_asian", "elephant_asian", [("#8d8680", "#332e2b"), ("#a0968d", "#3a3430")], ("ears", "tusks", "tail"), 1.0)
    beast(f + "cow", "cow", HIDE, ("ears", "horns", "tail"), .98)
    beast(f + "bull", "bull", HIDE[:4], ("ears", "horns", "tail"), 1.0)
    beast(f + "zebu_wild", "zebu", [("#c9c2b8", "#4a4440"), ("#a58a6c", "#4a3a2c"), ("#8f8880", "#3a3532")], ("ears", "horns", "tail"))
    beast(f + "zebu", "zebu", [("#c9c2b8", "#4a4440"), ("#a58a6c", "#4a3a2c")], ("ears", "horns", "tail"))
    beast(f + "sanga_cattle", "sanga", [("#6e4433", "#452c22"), ("#94694c", "#553c2c"), ("#4a372e", "#2a1f1a"), ("#c2b398", "#8a7858")], ("ears", "horns", "tail"))
    beast(f + "muskox", "muskox", [("#8a6f58", "#5a4636"), ("#6e5746", "#46362a")], ("ears", "horns", "coat", "tail"))
    beast(f + "wildebeest", "wildebeest", [("#8f867e", "#2a2422"), ("#7e746c", "#241f1d")], ("ears", "horns", "mane", "tail", "beard"))
    beast(f + "deer", "deer", [{"main": PLAIN, "second": "#6a4a30", "pieces": ["antlers"]}, ("#e8d2c0", "#6a4a30"), {"main": "#e0c0a8", "second": "#5a3f2a", "pieces": ["antlers"]}, (PLAIN, "#6a4a30")], ("ears",))
    beast(f + "gazelle", "gazelle", [(PLAIN, "#6a4a30"), ("#f0dccc", "#6a4a30")], ("ears", "horns"))
    beast(f + "goat", "goat", [("#d8d2c8", "#cfc8ba"), ("#70584a", "#473629"), ("#45392f", "#2a2320"), ("#a18a6e", "#665040")], ("ears", "horns", "beard"))
    beast(f + "sheep1", "sheep", [(PLAIN, "#cfc4ae"), ("#cfc6b8", "#c9bda6"), {"main": "#8a7560", "second": "#6a5846"}, {"main": PLAIN, "second": "#cfc4ae", "pieces": ["horns"]}], ("ears",))
    beast(f + "sheep3", "sheep", [{"main": "#e8dcc8", "second": "#cfc4ae", "pieces": ["horns"]}, (PLAIN, "#cfc4ae"), {"main": "#6e5c4c", "second": "#57483a", "pieces": ["horns"]}], ("ears",))
    beast(f + "pig1", "pig", [(PLAIN, "#c9a090"), ("#f4d9cc", "#b08a78"), ("#d8b8a4", "#8a6a58")], ("ears",))
    beast(f + "piglet", "pig", [(PLAIN, "#c9a090"), ("#f4d9cc", "#b08a78")], ("ears",), .46)
    beast(f + "pig_flaming", "pig", [("#8a6a5a", "#4a3630")], ("ears",))
    beast(f + "boar", "boar", [(PLAIN, "#3a2f28"), ("#e0d0c0", "#2f2622")], ("ears", "tusks", "mane"))
    beast(f + "lion", "lion", [(PLAIN, "#5a3a22"), ("#cfc2b2", "#46301e")], ("ears", "tail"))
    beast(f + "lioness", "lioness", [(PLAIN, "#5a3f28"), ("#f0e0cc", "#5a3f28")], ("ears", "tail"))
    beast(f + "tiger", "tiger", [(PLAIN, "#2a2019")], ("ears",), 1.02)
    beast(f + "bear_brown", "bear", [("#66503f", "#4a382c"), ("#7a6350", "#5a483a")], ("ears",))
    beast(f + "bear_black", "bear", [("#37302e", "#231f1e"), ("#453a35", "#2a2422")], ("ears",), .86)
    beast(f + "bear_white", "bear", [("#efe9da", "#ded6c4")], ("ears",), 1.16)
    beast(f + "mastiff", "mastiff", [(PLAIN, "#5a4030"), ("#c9a888", "#4a3528"), ("#8a7a70", "#3a322e")], ("ears",))
    beast("units/britons/war_dog_mastiff_b", "mastiff", [{"main": PLAIN, "third": "player", "pieces": ["collar", "coat"]}, {"main": "#a58a78", "third": "player", "pieces": ["collar", "coat"]}, {"main": "#7a6a62", "third": "player", "pieces": ["collar", "coat"]}], ("ears",), 1.06)
    beast("units/britons/wolfhound", "wolfhound", [{"main": m, "third": "player", "pieces": ["collar"]} for m in (PLAIN, "#c9b8a4", "#8a7f78")], ("ears",), 1.08)
    beast(f + "wolf", "wolf", [(PLAIN, "#3a322c"), ("#d8c8b4", "#3a322c"), ("#9a928c", "#26211f")], ("ears",))
    beast(f + "arctic_wolf", "wolf", [{"main": PLAIN, "second": "#cfc8bc"}], ("ears",), 1.03, bright=True)
    beast(f + "fox_red", "fox", [(PLAIN, "#3a2a20"), ("#f0d8c4", "#3a2a20")], ("ears",))
    beast(f + "fox_arctic", "fox", [("#f4f0e8", "#ded8cc")], ("ears",), bright=True)
    beast(f + "giraffe_adult", "giraffe", [(PLAIN, "#6a4226"), ("#cfc2b2", "#5a3822")], ("ears", "horns", "mane", "tail"))
    beast(f + "giraffe_baby", "giraffe", [(PLAIN, "#6a4226")], ("ears", "horns", "mane", "tail"), .50)
    beast(f + "hippopotamus", "hippo", [(PLAIN, "#5a4644"), ("#e8d8d4", "#5a4644")], ("ears",))
    beast(f + "rhino", "rhino", [("#8a8580", "#5a5450"), ("#978a7c", "#5a5450")], ("ears", "horns"))
    beast(f + "crocodile", "crocodile", [(PLAIN, "#4a4a34"), ("#e0d8c0", "#4a4a34")], ("ridge",))
    beast(f + "walrus", "walrus", [(PLAIN, "#6a4a3a"), ("#e8d0c0", "#6a4a3a")], ("tusks",))
    beast(f + "rabbit1", "rabbit", [(PLAIN, "#8a7058"), ("#c9bcae", "#7a6a5a"), ("#e8c8a4", "#8a6a48")], ("ears",), 1.12)
    beast(f + "chicken", "chicken", [("#e8dcc8", "#8a5a34"), ("#a5673a", "#4a2d1e"), ("#f8f4ec", "#cfc8ba"), ("#57423a", "#26211f")], ("wings", "comb.small", "tail"), 1.02)
    beast(f + "rooster", "chicken", [("#a04a20", "#1f3a34"), ("#c97a30", "#17302c")], ("wings", "comb", "tail.rooster"), 1.20)
    beast(f + "peacock", "chicken", [("#1f5a9a", "#2f7a4a")], ("wings", "crown", "tail.peacock"), 1.75)
    beast(f + "tuna_shoal", "shoal", [{}], (), stance="shoal")
    beast(f + "fish_generic", "shoal", [{}], (), stance="shoal")
    for name, count, tint in (("tuna_shoal", 6, PLAIN), ("fish_generic", 6, "#c9b88a")):
        pieces = []
        for i in range(count):
            pieces += [["tuna", {"bone": i * BEAST, "main": tint}], ["tuna.fins", {"bone": i * BEAST, "main": tint}]]
        for i in range(2):
            pieces += [[p, {"bone": (count + i) * BEAST, "main": PLAIN, "second": PLAIN}] for p in ("gull", "gull.wings", "gull.tail")]
        units[f + name]["looks"] = [{"pieces": pieces}]
        units[f + name].update(radius=16.0, height=15.0, spread=0.0)
    beast(f + "shark", "shark", [(PLAIN, "#5a646e"), ("#d8dce0", "#5a646e")], ("fins",), 1.0, radius=6.0)
    beast(f + "whale", "whale", [(PLAIN, "#3a424c")], ("fins",), 1.0, radius=16.0)
    beast(f + "whale_fin", "whale", [("#e4dccc", "#4a4a4a")], ("fins.short",), 1.12, radius=17.0)
    for name, look, size, stance in (("seagull_circle", (PLAIN, PLAIN), 1.0, "circle"), ("seagull", (PLAIN, PLAIN), 1.0, None), ("crow", ("#2c2a30", "#2c2a30"), .85, None), ("crow_circle", ("#2c2a30", "#2c2a30"), .85, "circle"), ("hawk", ("#7a5636", "#5a3f28"), 1.35, "circle")):
        beast(f + name, "gull", [look], ("wings", "tail"), size, stance=stance, radius=16.0 if stance else 4.0, height=16.0 if stance else 2.0)


FOUR = {"horse", "donkey", "zebra", "camel", "elephant_african", "elephant_asian", "cow", "bull", "zebu", "sanga", "muskox", "wildebeest", "deer", "gazelle", "goat", "sheep", "pig", "boar", "lion", "lioness", "tiger", "bear", "mastiff", "wolfhound", "wolf", "fox", "giraffe", "hippo", "rhino"}


def plain_stances():
    kinds = {u["skeleton"] for u in units.values() if ":" not in u["stance"]}
    fighters = {"elephant_african", "elephant_asian", "cow", "bull", "zebu", "sanga", "muskox", "wildebeest", "goat", "pig", "boar", "lion", "lioness", "tiger", "bear", "mastiff", "wolfhound", "wolf", "fox", "hippo", "rhino", "crocodile", "walrus", "shark", "whale", "tuna"}
    for k in kinds:
        c = lambda *names: [f"{k}:{n}" for n in names]
        if k == "shoal":
            stances[k] = {"clips": {"idle": c("idle"), "walk": c("idle")}, "parts": 1}
            continue
        stances[k] = {"clips": {"idle": c("idle"), "walk": c("walk"), "run": c("run"), "feed": c("feed"), "melee": c("melee") if k in fighters else c("idle"), "ready": c("idle")}, "death": c("death"), "parts": 1, "gaits": c("walk", "trot", "run") if k in FOUR else []}
    stances["circle"] = {"clips": {"idle": ["gull:circle"]}, "parts": 1}


# Riders ---------------------------------------------------------------------------------------------------------------

FURS = ["#c79a56", "#8a6a48", "#6d6256", "#a58a62"]
KNOWN_CLOTH = {"celts": ("tartan", "border_zigzag"), "gauls": ("tartan", "border_diamonds"), "britons": ("check", "border_zigzag"), "germans": ("wool", "border_zigzag"), "persians": ("persian", "border_triangles"), "seleucids": ("squares", "border_meander"), "ptolemies": ("linen", "border_lotus"), "mauryas": ("wave_cloth", "border_dots"),
               "kushites": ("stripe", "border_chevrons"), "han": ("linen", "border_clouds"), "romans": ("wool", "border_laurel"), "carthaginians": ("linen", "border_lotus"), "iberians": ("squares", "border_waves"), "macedonians": ("linen", "border_greek_key_fine"), "athenians": ("linen", "border_meander"), "spartans": ("wool", "border_stripes")}


def tack(props, civ, rank, rng, kind="horse"):
    """Bridle, cloth, straps and armour by the names in the original."""
    text = " ".join(a for v in props.values() for a in v)
    pattern, border = KNOWN_CLOTH.get(civ, ("wool", "border_stripes"))
    leather = rng.choice(["#5b3a22", "#4a2d1c", "#6e4a2c"])
    out = [["bridle", {"third": leather, "metal": GOLD if rank in ("hero", "champion") else BRONZE}]]
    wear = lambda piece, **own: out.append([piece, own])
    cloth = "cloth.long" if kind == "horse" and rank in ("champion", "hero", "elite") else "cloth"
    if "pelt" in text or "blanket_fur" in text or (rank == "hero" and "alexander" in text):
        wear("pelt" if kind == "horse" else "cloth", second=rng.choice(FURS))
        if rank in ("hero",):
            wear(cloth, main="player", second=GOLD, cloth=pattern, border=border)
    elif "blanket_leather" in text and civ != "han":
        wear("cloth", main=leather, second="player", cloth="wool", border=border)
    elif "blanket" in text or civ == "han" or "armor_kart" in text or kind == "camel":
        main, second = rng.choice([("player", LINEN), ("player", SAFFRON), (LINEN, "player"), (WINE if civ != "romans" else OCHRE, "player")]) if rank not in ("hero", "champion") else ("player", GOLD)
        wear(cloth, main=main, second=second, cloth=pattern, border=border)
    if civ == "han":
        wear("saddle.han", player="player:0.8")
    elif civ in ("romans", "gauls", "celts", "britons", "germans") and kind == "horse":
        wear("saddle", third=leather)
    if re.search(r"colorband|straps|cav_heads", text) or (rank != "basic" and kind == "horse"):
        rich = bool(re.search(r"straps_kush_(adv|hero)|cav_heads", text)) or rank == "hero"
        if kind == "horse":
            wear("harness.rich" if rich else "harness", third="player" if "colorband" in text else leather, metal=GOLD if rank in ("hero", "champion") else BRONZE)
        else:
            wear("harness", third="player", metal=BRONZE)
    metal = IRON if "iron" in text else GOLD if rank == "hero" else BRONZE
    if kind == "horse":
        if "peytral_han" in text:
            wear("lamellar", metal="#5a4a44")
            wear("chamfron", metal=IRON)
        elif "winged" in text:
            wear("scales", metal=BRONZE if rng.random() < .5 else SILVER)
            wear("chamfron", metal=BRONZE)
        elif "armor_iber" in text:
            wear("mail", metal=IRON)
        elif re.search(r"armor_kart|front_armor|peytral", text):
            wear("chest", metal=metal)
            wear("chamfron", metal=metal)
        if "sele_crest" in text or "kush_crest" in text:
            wear("chamfron.plume", metal=metal)
    return out


def carried(pieces, armed, stance, actor, first=0):
    """Everything a person wears and holds, with the numbers of parts and the first bone."""
    out = [*pieces, *(with_part(a, WEAPON) for a in armed)]
    if stance == "bow":
        out.append(with_part("arrow", ARROW))
    out = [[p, {}] if isinstance(p, str) else [p[0], dict(p[1])] for p in out]
    for p in out:
        if first:
            p[1]["bone"] = first
    return out


def fixed_colours(look, pieces):
    """Several people share one mesh: every piece takes the colours of its owner along."""
    keep = {k: v for k, v in look.items() if k != "pieces"}
    return [[p[0], {**keep, **p[1]}] for p in pieces]


def rider(actor, kind):
    rank = rank_of(actor[:-2])
    civ = actor.split("/")[1]
    looks, stance = [], None
    wearer = None
    for i in range({"hero": 1, "champion": 3}.get(rank, 4)):
        rng = seeded(actor, i)
        mesh, texture, props, _ = choose(actor + ".xml", rng)
        wearer = next((a for v in props.values() for a in v if a.endswith("_r")), None) or actor[:-1] + "r"
        look, pieces, armed, st, women = person(wearer, rng, "rider")
        st = {"two_handed": "sword", "pike": "spear", "sling": "javelin", "staff": "civil"}.get(st, st)
        stance = stance or st
        if st != stance:
            continue
        # Long gowns would hang through the horse.
        pieces = [p for p in pieces if not str(p if isinstance(p, str) else p[0]).startswith(("scabbard.long",))]
        human = carried(pieces, armed, stance, wearer)
        if actor in WORKERS:
            human.append(["load.meat", {"part": FIRST_LOAD + 5}])
        coat = [NAMES.get(v, "bay") for v in ("brown", "black", "beige", "tan", "cherrybay", "white", "gray", "halflinger", "bay_01", "bay_02")]
        if kind == "horse":
            main, mane = HORSES["white" if rank == "hero" and rng.random() < .5 else "black" if "alexander" in actor else rng.choice(coat)]
            own = [["horse", {}], ["horse.ears", {}], ["horse.mane.short" if civ in ("romans", "han", "persians", "athenians", "spartans", "macedonians") and rng.random() < .6 else "horse.mane", {}], ["horse.tail", {}]]
        else:
            main, mane = rng.choice([("#a98a66", "#7d6044"), ("#96755a", "#674c36"), ("#bfa988", "#957c5e")])
            own = [["camel", {}], ["camel.ears", {}], ["camel.tail", {}]]
        own += [[f"{kind}.{p}", o] for p, o in tack(props, civ, rank, rng, kind)]
        looks.append({**look, "pieces": human + [[p, {"main": main, "second": mane, **o, "bone": HUMAN}] for p, o in own]})
    team = f"rider.{kind}"
    units[actor] = {"skeleton": team, "stance": f"{team}:{stance}", "scale": 1.0, "spread": .05, "looks": looks, "radius": 6.0, "height": 6.5}


def rider_stances():
    for stance in {u["stance"] for u in units.values() if u["stance"].startswith("rider.")}:
        team, how = stance.split(":")
        c = lambda *names: [f"{team}:{n}" for n in names]
        melee = {"spear": c("melee.spear"), "sword": c("melee.sword", "melee.sword_side", "melee.stab"), "axe": c("melee.sword", "melee.sword_side")}.get(how, c("melee.stab"))
        shoot = {"javelin": c("ranged.javelin"), "bow": c("ranged.bow"), "crossbow": c("ranged.crossbow")}.get(how, melee)
        base = bit(0) | bit(WEAPON)
        stances[stance] = {
            "clips": {"idle": c(f"idle.{how}") * 3 + c(f"look.{how}"), "walk": c(f"walk.{how}"), "run": c(f"run.{how}"), "melee": melee, "ranged": shoot, "capture": c("capture"), "slaughter": c("slaughter"), "meat": c("meat"), "cheer": c("cheer"), "ready": c(f"ready.{how}")},
            "death": c("death"), "gaits": c(f"walk.{how}", f"trot.{how}", f"run.{how}"), "parts": base, "act_parts": {"ranged": base | bit(ARROW), **({"ready": base | bit(ARROW)} if how == "bow" else {})}, "load_parts": {"meat": bit(FIRST_LOAD + 5)}, "carrying": {"meat": c("carry")},
        }


# Elephants ------------------------------------------------------------------------------------------------------------


def elephant(actor):
    rank = rank_of(actor[:-2]) if "archer" not in actor else "elite"
    civ = actor.split("/")[1]
    looks, stance = [], None
    for i in range(1 if rank == "hero" else 3):
        rng = seeded(actor, i)
        mesh, texture, props, _ = choose(actor + ".xml", rng)
        text = mesh + " " + " ".join(a for v in props.values() for a in v)
        kind = "elephant_african" if "african" in mesh else "elephant_asian"
        men = [a for k, v in props.items() for a in v if a.startswith("units/" + civ)]
        drivers = [a for a in men if a.endswith("_d")] or men[:1]
        crew = [a for a in men if a not in drivers][:2]
        if not crew:                    # sometimes the crew belongs to the tower
            for tower in [a for v in props.values() for a in v if "howdah" in a]:
                inside = [a for v in choose("props/units/" + tower.removeprefix("props/units/").removesuffix(".xml") + ".xml", rng)[2].values() for a in v if a.startswith("units/" + civ)]
                crew = (inside if rank == "hero" else inside * 2)[:2]
        pieces = []
        for n, who in enumerate([*drivers[:1], *crew]):
            look, worn, armed, st, _ = person(who, rng, "crew")
            if n == 0:
                armed = [["weapon.goad", {}]] if "weapon.goad" in GOADS else []
                st = "civil"
            else:
                stance = stance or {"two_handed": "spear", "sword": "spear", "axe": "spear", "pike": "pike", "staff": "civil"}.get(st, st)
            pieces += fixed_colours(look, carried(worn, armed, st, who, n * HUMAN))
        tower = "howdah" in text or "turret" in text and "support" not in text
        pattern, border = KNOWN_CLOTH.get(civ, ("wool", "border_stripes"))
        wear = [[kind, {}], [kind + ".ears", {}], [kind + ".tusks", {}], [kind + ".tail", {}], [kind + ".cloth", {"main": "player", "second": GOLD if rank in ("hero", "champion") else SAFFRON, "cloth": pattern, "border": border}]]
        if tower:
            wear.append([kind + ".tower", {"metal": GOLD if rank == "hero" else BRONZE}])
        elif crew:
            wear.append([kind + ".platform", {"metal": BRONZE}])
        if "armored" in mesh or rank in ("champion", "hero"):
            wear.append([kind + ".scales", {"metal": {"persians": BRONZE, "mauryas": BRONZE, "seleucids": BRONZE, "kushites": GOLD}.get(civ, IRON)}])
            wear.append([kind + ".chamfron", {"metal": GOLD if rank == "hero" else BRONZE}])
        else:
            wear.append([kind + ".harness", {"third": "player", "metal": BRONZE}])
        if "support" in actor:
            wear = [w for w in wear if not w[0].endswith(("chamfron", "scales", "tower"))] + [[kind + ".baskets", {}]]
        main, dark = rng.choice([("#a39b92", "#3a3430"), ("#948b84", "#332e2b"), ("#8d8680", "#332e2b")])
        looks.append({"pieces": pieces + [[p, {"main": main, "second": dark, "third": "#5b3a22", **o, "bone": 3 * HUMAN}] for p, o in wear]})
        skeleton = "crew." + kind
    stance = f"{skeleton}:{stance or 'civil'}"
    units[actor] = {"skeleton": skeleton, "stance": stance, "scale": 1.0 if "african" not in skeleton else .96, "spread": .04, "looks": looks, "radius": 9.0, "height": 9.0}


def elephant_stances():
    for stance in {u["stance"] for u in units.values() if u["stance"].startswith("crew.")}:
        team, how = stance.split(":")
        c = lambda *names: [f"{team}:{n}" for n in names]
        shoot = {"javelin": c("ranged.javelin"), "bow": c("ranged.bow")}.get(how, c("melee"))
        base = bit(0) | bit(WEAPON)
        stances[stance] = {"clips": {"idle": c(f"idle.{how}"), "walk": c(f"walk.{how}"), "run": c(f"run.{how}"), "melee": c("melee"), "ranged": shoot, "capture": c("melee"), "ready": c(f"idle.{how}"), "cheer": c(f"idle.{how}")}, "death": c("death"), "gaits": c(f"walk.{how}", f"trot.{how}", f"run.{how}"), "parts": base, "act_parts": {"ranged": base | bit(ARROW)}}


# Chariots -------------------------------------------------------------------------------------------------------------


def chariot(actor):
    civ = actor.split("/")[1]
    rank = "hero" if "hero" in actor else "champion"
    looks, stance = [], None
    for i in range(1 if rank == "hero" else 3):
        rng = seeded(actor, i)
        mesh, texture, props, _ = choose(actor + ".xml", rng)
        flat = [a for v in props.values() for a in v]
        horses = [a for a in flat if re.search(r"_h_?\d", a)]
        count = 4 if len(horses) > 2 else 2
        men = [a for a in flat if re.search(r"_[dr]\d?$", a) and a.startswith("units/")]
        driver = next((a for a in men if a.endswith("_d")), men[0])
        fighter = next((a for a in men if a.endswith("_r")), men[-1])
        pieces = []
        for n, who in enumerate((driver, fighter)):
            look, worn, armed, st, _ = person(who, rng, "crew")
            if n == 0:
                armed, st = [], "civil"
            else:
                stance = stance or {"two_handed": "spear", "sword": "spear", "axe": "spear", "pike": "spear", "staff": "civil"}.get(st, st)
            pieces += fixed_colours(look, carried(worn, armed, st, who, n * HUMAN))
        coat = rng.choice(list(HORSES.values())) if rank != "hero" else HORSES["white"]
        for n in range(count):
            main, mane = coat if rank == "hero" or civ in ("persians", "seleucids", "han") else rng.choice(list(HORSES.values()))
            for p, own in (("horse", {}), ("horse.ears", {}), ("horse.mane" if civ in ("britons", "gauls") else "horse.mane.short", {}), ("horse.tail", {}), ("horse.bridle.short", {"third": "#5b3a22", "metal": BRONZE}), ("horse.yoke", {"third": "player", "metal": GOLD if rank == "hero" else BRONZE}),
                           *((("horse.scales", {"metal": BRONZE}), ("horse.chamfron.plume", {"metal": GOLD})) if civ in ("persians", "seleucids") else (("horse.chamfron.plume", {"metal": GOLD}),) if rank == "hero" else ())):
                pieces.append([p, {"main": main, "second": mane, **own, "bone": 2 * HUMAN + n * BEAST}])
        cart = {"britons": "chariot.celtic", "gauls": "chariot.celtic", "mauryas": "chariot.indian", "persians": "chariot.persian", "seleucids": "chariot.persian", "han": "chariot.han", "kushites": "chariot.kush"}.get(civ, "chariot.celtic")
        pattern, border = KNOWN_CLOTH.get(civ, ("wool", "border_stripes"))
        cart_bone = 2 * HUMAN + count * BEAST
        pieces.append([f"{cart}.{count}", {"main": "player", "second": GOLD if rank == "hero" else LINEN, "metal": GOLD if rank == "hero" else BRONZE, "third": "#5b3a22", "cloth": pattern, "border": border, "bone": cart_bone}])
        looks.append({"pieces": pieces})
    skeleton = "chariot.two" if count == 2 else "chariot.four"
    units[actor] = {"skeleton": skeleton, "stance": f"{skeleton}:{stance or 'civil'}", "scale": 1.0, "spread": .03, "looks": looks, "radius": 12.0, "height": 8.0}


def chariot_stances():
    for stance in {u["stance"] for u in units.values() if u["stance"].startswith("chariot.")}:
        team, how = stance.split(":")
        c = lambda *names: [f"{team}:{n}" for n in names]
        shoot = {"javelin": c("ranged.javelin"), "bow": c("ranged.bow"), "crossbow": c("ranged.crossbow")}.get(how, c("melee"))
        base = bit(0) | bit(WEAPON)
        stances[stance] = {"clips": {"idle": c(f"idle.{how}"), "walk": c(f"walk.{how}"), "run": c(f"run.{how}"), "melee": c("melee"), "ranged": shoot, "capture": c("melee"), "ready": c(f"idle.{how}"), "cheer": c(f"idle.{how}")}, "death": c("death"), "gaits": c(f"walk.{how}", f"trot.{how}", f"run.{how}"), "parts": base, "act_parts": {"ranged": base | bit(ARROW)}}


GOADS = {"weapon.goad"}

if __name__ == "__main__":
    read_templates()
    animals()
    for actor in sorted(USED):
        name = actor.rsplit("/", 1)[-1]
        try:
            if "chariot" in name:
                chariot(actor)
            elif re.search(r"elephant", name):
                elephant(actor)
            elif re.search(r"camel_", name):
                rider(actor, "camel")
            elif "cavalry" in name:
                rider(actor, "horse")
        except Exception as error:
            print("PROBLEM", actor, repr(error))
            raise
    plain_stances(), rider_stances(), elephant_stances(), chariot_stances()
    for actor, u in units.items():
        assert u["looks"], actor
    with open(TARGET, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"stances": stances, "units": units}, f, separators=(",", ":"))
    print("RECIPES", len(units), "units", len(stances), "stances")
    if len(sys.argv) > 4:
        for a in sorted(units):
            if re.search(sys.argv[4], a):
                print(a, units[a]["skeleton"], units[a]["stance"], " ".join(p if isinstance(p, str) else p[0] for p in units[a]["looks"][0]["pieces"]))
