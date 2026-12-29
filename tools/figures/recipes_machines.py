"""Recipes for siege engines, wagons, traders and ships.

    python recipes_machines.py <folder "art" of the original> <folder of the templates> <recipes_machines.json> [<actors to print>]
"""
import json
import re
import sys

from recipes import (BRONZE, FOLK, GOLD, INDIGO, IRON, LINEN, OCHRE, RUST, SAFFRON, SILVER, TARGET, WHITE, WINE, bit, person, read_templates)
from recipes_beasts import HIDE, HORSES, KNOWN_CLOTH, carried, fixed_colours, seeded

HUMAN, BEAST = 24, 30
units, stances = {}, {}
LEATHER = "#5b3a22"
MOVING = ("cart.", "wagon.", "pack.")


def paint(civ, rng=None, **more):
    folk = FOLK.get(civ, FOLK["hellenes"])
    pattern, border = KNOWN_CLOTH.get(civ, ("linen", "border_meander"))
    return {"main": "player", "second": LINEN, "third": LEATHER, "metal": BRONZE, "cloth": pattern, "border": border, "emblem": folk["emblems"][0] if rng is None else rng.choice(folk["emblems"]), "skin": folk["skin"][0], "hair": folk["hair"][0], **more}


def stance_of(skeleton, moves=True, fights=None):
    """Which movements an engine has; `fights` is "melee" or "ranged"."""
    if skeleton in stances:
        return
    c = lambda n: [f"{skeleton}:{n}"]
    clips = {"idle": c("idle"), "ready": c("idle")}
    if moves:
        clips.update(walk=c("walk"), run=c("run"))
    for act in ("melee", "ranged"):
        clips[act] = c(fights if fights else "idle")
    clips["capture"] = clips["melee"]
    stances[skeleton] = {"clips": clips, "death": c("death"), "parts": 1, "gaits": [f"{skeleton}:{g}" for g in ("walk", "trot", "run")] if skeleton.startswith(MOVING) else []}


def engine(actor, skeleton, piece, looks=2, men=(), animals=(), civ=None, radius=9.0, height=6.0, scale=1.0, fights=None, moves=True, more=(), **colours):
    """`men`: actors of the original for the crew. `animals`: list of functions that give pieces for one animal."""
    civ = civ or actor.split("/")[1]
    out = []
    for i in range(looks):
        rng = seeded(actor, i)
        pieces = []
        for n, who in enumerate(men):
            look, worn, armed, _, _ = person(who, rng, "crew")
            pieces += fixed_colours(look, carried(worn, [], "civil", who, n * HUMAN))
        for n, make in enumerate(animals):
            pieces += [[p, {**o, "bone": len(men) * HUMAN + n * BEAST}] for p, o in make(rng)]
        first = len(men) * HUMAN + len(animals) * BEAST
        pieces += [[p, {**paint(civ, rng, **colours), "bone": first}] for p in ([piece] if isinstance(piece, str) else piece)]
        out.append({"pieces": pieces})
    stance_of(skeleton, moves, fights)
    units[actor] = {"skeleton": skeleton, "stance": skeleton, "scale": scale, "spread": .0, "looks": out, "radius": radius, "height": height}


def horse(rng, gear="yoke", short=True):
    main, mane = rng.choice([HORSES[n] for n in ("bay", "chestnut", "dark", "dun", "gray", "flaxen")])
    own = {"main": main, "second": mane, "third": rng.choice([LEATHER, "#4a2d1c"]), "metal": BRONZE}
    return [["horse", own], ["horse.ears", own], ["horse.mane", own], ["horse.tail", own], ["horse.bridle.short", own], *([["horse." + gear, own]] if gear else [])]


def ox(kind):
    def make(rng):
        main, dark = rng.choice(HIDE if kind == "bull" else [("#c9c2b8", "#4a4440"), ("#a58a6c", "#4a3a2c"), ("#8f8880", "#3a3532")])
        own = {"main": main, "second": dark, "third": LEATHER, "metal": BRONZE}
        return [[kind, own], [kind + ".ears", own], [kind + ".horns", own], [kind + ".tail", own]]
    return make


def pack(kind, civ):
    def make(rng):
        main, dark = rng.choice([("#8f867c", "#4a423c"), ("#6f5a48", "#35281f"), ("#a79c8e", "#5a5048")] if kind == "donkey" else [("#a98a66", "#7d6044"), ("#96755a", "#674c36"), ("#bfa988", "#957c5e")])
        own = {"main": main, "second": dark, "third": LEATHER, "metal": BRONZE}
        pattern, border = KNOWN_CLOTH.get(civ, ("wool", "border_stripes"))
        cloth = {**own, "main": "player", "second": rng.choice([LINEN, SAFFRON]), "cloth": pattern, "border": border}
        load = rng.choice(["baskets", "jars", "bales"])
        return [[kind, own], [kind + ".ears", own], [kind + ".tail", own], *([["donkey.mane", own]] if kind == "donkey" else []), [kind + ".bridle", own], [kind + ".cloth", cloth], [f"{kind}.pack.{load}", {**own, "main": "player", "second": rng.choice([OCHRE, RUST, WINE])}]]
    return make


def siege():
    ram = lambda actor, style, **more: engine(actor, "engine.ram", "ram." + style, 1, fights="melee", **more)
    s, u = "structures/", "units/"
    ram(s + "athenians/siege_ram", "athenian", emblem=2)
    ram(s + "spartans/siege_ram", "spartan", emblem=1, main=WINE)
    ram(s + "macedonians/siege_ram", "macedonian", emblem=3, metal=BRONZE)
    ram(s + "celts/siege_ram", "celtic", metal=IRON)
    ram(s + "germans/siege_ram_pivot", "germanic", metal=IRON, civ="germans")
    ram(s + "iberians/siege_ram", "iberian", metal=IRON)
    ram(s + "mauryas/siege_ram", "maurya", metal=BRONZE, second=SAFFRON)
    ram(s + "persians/siege_ram", "persian", second=SAFFRON)
    ram(u + "romans/siege_ram", "roman", metal=IRON, emblem=9)
    engine(s + "germans/siege_ram", "engine.ram.carried", "ram.carried", 3, men=["units/germans/trader_r"] * 6, fights="melee", metal=IRON, radius=7.5, height=4.5)
    for civ, style, metal in (("hellenes", "hellenic", IRON), ("ptolemies", "ptolemaic", BRONZE), ("seleucids", "seleucid", BRONZE), ("han", "han", IRON)):
        engine(f"{s}{civ}/siege_tower", "engine.tower", "tower." + style, 1, fights="ranged", metal=metal, radius=20.0, height=30.0, second={"ptolemies": GOLD, "seleucids": SAFFRON}.get(civ, "#a8895e"))
    crew = lambda civ, name, letters="abc": [f"units/{civ}/{name}_{x}" for x in letters]
    stone = lambda actor, style, men, **more: engine(actor, "engine.stone." + style, "stone." + style, 2, men=men, fights="ranged", moves=False, height=5.0, **more)
    bolt = lambda actor, style, men, **more: engine(actor, "engine.bolt." + style, "bolt." + style, 2, men=men, fights="ranged", moves=False, height=4.5, radius=6.0, **more)
    stone(u + "hellenes/siege_lithobolos_med", "hellenic", crew("hellenes", "lithobolos_med_infantry"))
    stone(u + "carthaginians/siege_lithobolos_med", "punic", crew("carthaginians", "lithobolos_med_infantry"))
    stone(u + "ptolemies/siege_lithobolos_med", "egyptian", crew("ptolemies", "lithobolos_med_infantry"))
    stone(u + "romans/siege_ballista_med", "roman", crew("romans", "ballista_med_infantry"), metal=IRON)
    bolt(u + "hellenes/siege_oxybeles", "hellenic", crew("hellenes", "oxybeles_infantry", "ab"))
    bolt(u + "carthaginians/siege_oxybeles", "punic", crew("carthaginians", "oxybeles_infantry", "ab"))
    bolt(u + "ptolemies/siege_polybolos", "egyptian", crew("ptolemies", "polybolos_infantry", "ab"))
    bolt(u + "romans/siege_scorpio", "roman", crew("romans", "scorpio_infantry", "ab"), metal=IRON)
    engine(u + "romans/siege_onager_pivot", "engine.onager", "onager", 2, men=crew("romans", "onager_operator"), fights="ranged", moves=False)
    engine(u + "han/siege_mangonel", "engine.mangonel", "mangonel", 2, men=[f"units/han/{n}" for n in HAN_CREW], fights="ranged", moves=False, height=10.0, radius=11.0)
    engine(u + "han/siege_shoushe", "engine.shoushe", "shoushe", 2, men=[f"units/han/{n}" for n in HAN_CREW[1:3]], fights="ranged", radius=6.5)
    engine(u + "thebans/siege_fireraiser", "engine.fire", "fireraiser", 1, men=["units/athenians/ballista_infantry_a", "units/athenians/ballista_infantry_b"], fights="ranged", radius=12.0, emblem=6)
    # Packed for the march.
    walk = {"hellenes": "units/hellenes/lithobolos_infantry_d", "athenians": "units/hellenes/lithobolos_infantry_d", "carthaginians": "units/carthaginians/lithobolos_med_infantry_c", "ptolemies": "units/ptolemies/lithobolos_med_infantry_c", "romans": "units/romans/onager_operator_a"}
    for civ in ("athenians", "carthaginians", "ptolemies", "romans"):
        end = ".roman" if civ == "romans" else ""
        engine(f"{u}{civ}/siege_rock_packed", "wagon.four", "wagon.stone" + end, 2, men=[walk[civ]] * 3, animals=[horse] * 2, radius=10.0)
        if civ != "romans":
            engine(f"{u}{civ}/siege_spear_packed", "wagon.two", "wagon.bolt", 2, men=[walk[civ]] * 2, animals=[lambda r: horse(r, None)], radius=8.0)
    engine(u + "romans/siege_scorpio_packed", "wagon.two", "wagon.bolt.roman", 2, men=[walk["romans"]] * 2, animals=[lambda r: horse(r, None)], radius=8.0)
    engine(u + "romans/siege_onager_packed", "wagon.four", "wagon.onager", 2, men=[walk["romans"]] * 3, animals=[horse] * 2, radius=10.0)
    engine(u + "han/siege_mangonel_pivot_packed", "wagon.four", "wagon.mangonel", 2, men=[f"units/han/{n}" for n in HAN_CREW[:3]], animals=[horse] * 2, radius=10.0)


HAN_CREW = []       # five soldiers of the Han, filled below


def wagons():
    s, u = "structures/", "units/"
    for civ in ("athenians", "hellenes", "macedonians", "spartans", "romans"):
        engine(f"{u}{civ}/trader", "cart.horse", ["cart.trader", "lead"], 3, men=[trader_of(civ)], animals=[lambda r: horse(r, None)], radius=8.0, height=5.5)
    for civ in ("celts", "germans", "iberians", "kushites", "han"):
        engine(f"{u}{civ}/trader", "pack.donkey", "lead", 4, men=[trader_of(civ)], animals=[pack("donkey", civ)], radius=5.0, height=4.5)
    for civ in ("carthaginians", "persians", "ptolemies", "seleucids"):
        engine(f"{u}{civ}/trader", "pack.camel", "lead", 4, men=[trader_of(civ)], animals=[pack("camel", civ)], radius=6.0, height=6.5)
    engine(u + "mauryas/trader", "cart.zebu", "cart.maurya", 3, men=[trader_of("mauryas")], animals=[ox("zebu")] * 2, radius=8.5, height=5.5)
    engine(u + "global/catafalque", "cart.hearse", "catafalque", 1, animals=[lambda r: horse(r, None)], civ="macedonians", main="player", second=GOLD, metal=GOLD, radius=8.0, height=5.5)
    for name, piece in (("wagon", "wagon.germanic"), ("wagon_house", "wagon.house")):
        engine(f"{s}germans/{name}", "wagon.oxen", piece, 2, men=[trader_of("germans")], animals=[ox("bull")] * 2, radius=10.0, height=7.0)


def trader_of(civ):
    import os
    from recipes import ART
    for name in (f"units/{civ}/trader_r", f"units/{civ}/trader", f"units/{civ}/female_citizen", "units/hellenes/trader_r"):
        path = os.path.join(ART, "actors", name + ".xml")
        if os.path.exists(path) and ("biped" in open(path, encoding="utf-8").read() or name.endswith("trader_r")):
            return name
    return "units/hellenes/trader_r"


if __name__ == "__main__":
    read_templates()
    import os
    from recipes import ART
    folk = sorted(n[:-4] for n in os.listdir(os.path.join(ART, "actors", "units", "han")) if re.search(r"infantry_crossbowman_b|infantry_spearman_b|infantry_archer_b|infantry_swordsman_b", n))
    HAN_CREW[:] = (folk * 5)[:5]
    siege()
    wagons()
    try:
        from recipes_ships import ships
        ships(units, stances, paint)
    except ImportError:
        pass
    with open(TARGET, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"stances": stances, "units": units}, f, separators=(",", ":"))
    print("RECIPES", len(units), "engines", len(stances), "stances")
    if len(sys.argv) > 4:
        for a in sorted(units):
            if re.search(sys.argv[4], a):
                print(a, units[a]["skeleton"], " ".join(p if isinstance(p, str) else p[0] for p in units[a]["looks"][0]["pieces"]))
