"""Decides what every unit wears and carries, and writes it to game/art/figures/recipes.json.

    python recipes.py <folder "art" of the original> <folder of the templates> <recipes.json>

What a unit wears comes from the names in the original's descriptions, so that nobody gets the wrong helmet or shield.
How it looks, its colours, patterns and faces are decided here.
"""
import json
import os
import random
import re
import sys
import xml.etree.ElementTree as ET
import zlib

ART, TEMPLATES, TARGET = sys.argv[1:4]
LOOKS = {"citizen": 6, "infantry": 4, "champion": 3, "hero": 1, "support": 3}

# Peoples --------------------------------------------------------------------------------------------------------------

LINEN, WHITE, OCHRE, RUST, WINE, OLIVE, SLATE, INDIGO, SOIL, SAND, CHARCOAL, MOSS, SAFFRON, TEAL = "#e6d8bb", "#eee7d8", "#c89a4e", "#a4562f", "#7a2a2c", "#7d7a45", "#5d6a78", "#34456f", "#6d4a30", "#c9ae82", "#3c3836", "#55633b", "#d99a2b", "#2f6f6c"
BRONZE, GOLD, BRASS, IRON, SILVER, COPPER, ELECTRUM = "#a5764a", "#d6a549", "#b98f4f", "#9aa0a6", "#c3c7cb", "#9c5f3c", "#c9b57e"

FOLK = {
    # skin, hair, face numbers for men and women, colours of cloth, leather, patterns, borders, helmets when nothing is said, emblems
    "hellenes": dict(skin=["#cf9a74", "#c48c66", "#d6a583", "#b98059"], hair=["#4a3324", "#5e4229", "#3b2d24", "#7a5534"], cloth=[LINEN, WHITE, OCHRE, RUST, SLATE], leather=["#5b3a22", "#6e4a2c"], patterns=["linen", "linen", "linen", "wool"], borders=["border_meander", "border_waves", "border_greek_key_fine", "border_stripes"], emblems=[0, 3, 4, 5, 6, 7, 8, 30, 49]),
    "romans": dict(skin=["#cf9a74", "#c9926c", "#d9a986"], hair=["#4a3324", "#5e4229", "#66482f"], cloth=[LINEN, WHITE, WINE, RUST], leather=["#5b3a22", "#4a2d1c"], patterns=["wool", "linen"], borders=["border_stripes", "border_laurel", "border_waves"], emblems=[9, 10, 11, 12, 18]),
    "celts": dict(skin=["#dfb092", "#e6bb9e", "#d6a385"], hair=["#9a5a2a", "#b98544", "#6b4526", "#c9a060", "#7c3f1e"], cloth=[OLIVE, OCHRE, RUST, SLATE, MOSS, LINEN], leather=["#5e4128", "#73502f"], patterns=["tartan", "check", "wool", "tartan", "stripe"], borders=["border_diamonds", "border_zigzag", "border_triangles", "border_chevrons"], emblems=[13, 14, 15, 16, 17, 18, 19]),
    "germans": dict(skin=["#e4b79a", "#dcae90", "#e9c2a8"], hair=["#c9a060", "#d8b878", "#a56a36", "#8a5a30"], cloth=[SOIL, MOSS, SLATE, SAND, OCHRE], leather=["#5a4330", "#6b5138"], patterns=["wool", "check", "wool", "squares"], borders=["border_zigzag", "border_stripes", "border_dots"], emblems=[19, 20, 21, 22, 23, 50]),
    "carthaginians": dict(skin=["#b9835c", "#a8724d", "#c59069", "#94613f"], hair=["#3b2d24", "#4a3324"], cloth=[LINEN, WHITE, SAFFRON, WINE, INDIGO], leather=["#5b3a22", "#3f2718"], patterns=["linen", "stripe", "linen", "squares"], borders=["border_lotus", "border_waves", "border_dots", "border_triangles"], emblems=[24, 25, 26, 27, 3]),
    "persians": dict(skin=["#bd8a63", "#b07c56", "#c9976f"], hair=["#3b2d24", "#43332a"], cloth=[SAFFRON, OCHRE, RUST, INDIGO, TEAL, WINE], leather=["#6a4528", "#4b301c"], patterns=["persian", "squares", "persian", "linen", "stripe"], borders=["border_triangles", "border_dots", "border_diamonds", "border_lotus"], emblems=[28, 29, 30, 31]),
    "ptolemies": dict(skin=["#a8714c", "#b57f58", "#98633f", "#c08a62"], hair=["#3b2d24", "#2e2621"], cloth=[WHITE, LINEN, WHITE, TEAL, SAFFRON], leather=["#6a4528", "#7c5632"], patterns=["linen", "stripe", "linen"], borders=["border_lotus", "border_meander", "border_dots"], emblems=[32, 33, 34, 3, 49]),
    "seleucids": dict(skin=["#bd8a63", "#c79672", "#ab7650"], hair=["#3b2d24", "#4a3324", "#5e4229"], cloth=[LINEN, WINE, INDIGO, SAFFRON, WHITE], leather=["#5b3a22", "#6a4528"], patterns=["linen", "squares", "linen", "persian"], borders=["border_meander", "border_diamonds", "border_lotus"], emblems=[35, 36, 3, 31, 29]),
    "macedonians": dict(skin=["#cf9a74", "#c48c66", "#d6a583"], hair=["#4a3324", "#5e4229", "#6b4526"], cloth=[LINEN, WHITE, OCHRE, WINE], leather=["#5b3a22", "#6e4a2c"], patterns=["linen", "wool"], borders=["border_meander", "border_greek_key_fine", "border_waves"], emblems=[3, 3, 7, 49, 31]),
    "kushites": dict(skin=["#4a2e20", "#57382a", "#3d261b", "#664333"], hair=["#2e2621", "#352b26"], cloth=[WHITE, LINEN, SAFFRON, RUST, TEAL], leather=["#7c5632", "#5b3a22"], patterns=["linen", "stripe", "squares", "wave_cloth"], borders=["border_triangles", "border_chevrons", "border_dots", "border_diamonds"], emblems=[37, 38, 39]),
    "mauryas": dict(skin=["#94603f", "#85543a", "#a56f4c", "#74482f"], hair=["#322a26", "#3b2d24"], cloth=[WHITE, SAFFRON, LINEN, WINE, TEAL], leather=["#6a4528", "#5b3a22"], patterns=["linen", "stripe", "wave_cloth", "linen"], borders=["border_dots", "border_lotus", "border_waves", "border_chevrons"], emblems=[40, 41, 42]),
    "han": dict(skin=["#dcb088", "#d3a47c", "#e2b994"], hair=["#322a26", "#352b26"], cloth=[SAND, CHARCOAL, WINE, SLATE, LINEN], leather=["#3a2a20", "#5a2620"], patterns=["linen", "linen", "wool"], borders=["border_clouds", "border_stripes", "border_diamonds"], emblems=[43, 44, 45]),
    "iberians": dict(skin=["#c79068", "#bb835b", "#d29f79"], hair=["#3b2d24", "#4a3324", "#5e4229"], cloth=[WHITE, LINEN, WHITE, RUST, SOIL], leather=["#5b3a22", "#4a2d1c"], patterns=["linen", "wool", "squares"], borders=["border_waves", "border_zigzag", "border_chevrons", "border_stripes"], emblems=[46, 47, 48, 14]),
}
FOLK["athenians"] = {**FOLK["hellenes"], "cloth": [WHITE, LINEN, OCHRE, SLATE], "emblems": [2, 0, 5, 4, 7, 6]}
FOLK["spartans"] = {**FOLK["hellenes"], "cloth": [LINEN, WINE, RUST], "borders": ["border_stripes", "border_waves", "border_meander"], "emblems": [1, 1, 1, 8]}
FOLK["thebans"] = {**FOLK["hellenes"], "emblems": [6, 0, 49]}
FOLK["gauls"] = {**FOLK["celts"], "emblems": [15, 16, 14, 18]}
FOLK["britons"] = {**FOLK["celts"], "cloth": [MOSS, SLATE, OLIVE, INDIGO, LINEN], "patterns": ["check", "wool", "tartan", "stripe"], "emblems": [13, 14, 17, 19]}
FOLK["global"] = {**FOLK["hellenes"], "cloth": [SOIL, SAND]}
AFRICAN = ["#6b4430", "#7a4f38", "#5c3a29"]

FACES = {"man": [0, 1, 2, 11, 10], "old": [1, 2], "woman": [4, 5, 6], "kohl": [7, 7, 10], "asian": [8, 8], "asian_woman": [9]}

# Reading the original -------------------------------------------------------------------------------------------------

STATES = re.compile(r"^(attack|gather|carry|approach|build|death|promotion|heal|walk|run|idle_|formation|phalanx|syntagma|testudo|anti_|line_|garrison|pack|unpack|trample|praise|ready)", re.I)


def read(path, base, depth=0):
    """Groups of variants: each a dictionary with what it changes."""
    root = ET.parse(os.path.join(base, path)).getroot()
    if root.tag == "variant":
        return [[one(root, depth)]]
    return [[one(v, depth) for v in g.findall("variant")] for g in root.findall("group")]


def one(v, depth):
    out = {"name": v.get("name") or "", "frequency": int(v.get("frequency") or 0), "props": [], "mesh": None, "texture": None, "file": v.get("file")}
    if v.get("file") and depth < 5:
        try:
            up = read(v.get("file"), os.path.join(ART, "variants"), depth + 1)[0][0]
            out.update({k: up[k] for k in ("props", "mesh", "texture")}, props=list(up["props"]))
            out["name"] = out["name"] or up["name"]
            if v.get("frequency") is None:
                out["frequency"] = up["frequency"]
        except (OSError, ET.ParseError):
            pass
    if v.find("mesh") is not None:
        out["mesh"] = v.find("mesh").text
    for t in v.iter("texture"):
        if t.get("name") == "baseTex":
            out["texture"] = t.get("file")
    points = {p.get("attachpoint") for p in v.iter("prop")}
    out["props"] = [p for p in out["props"] if p[0] not in points] + [(p.get("attachpoint"), (p.get("actor") or "").replace("props/units/", "").replace(".xml", "")) for p in v.iter("prop")]
    return out


def choose(path, rng):
    """One possible unit: mesh, texture, what is attached, and what only belongs to an attack."""
    mesh = texture = None
    props, attack = {}, {}
    for group in read(path, os.path.join(ART, "actors")):
        usual = [v for v in group if v["frequency"] > 0 and not STATES.match(v["name"])] or ([group[0]] if group and not STATES.match(group[0]["name"]) and not (group[0]["file"] or "").startswith("biped/base") else [])
        for v in group:
            if v["name"].lower().startswith(("attack_melee", "attack_ranged", "attack")) and "capture" not in v["name"] and "slaughter" not in v["name"]:
                for point, actor in v["props"]:
                    if actor and point in ("weapon_R", "weapon_L", "weapon_bow", "shield", "shield_arm"):
                        attack.setdefault(point, actor)
        if not usual:
            continue
        v = rng.choices(usual, [max(v["frequency"], 1) for v in usual])[0]
        mesh, texture = v["mesh"] or mesh, v["texture"] or texture
        fresh = {}
        for point, actor in v["props"]:
            fresh.setdefault(point, []).append(actor)
        props.update(fresh)
    return mesh or "", texture or "", {k: [a for a in v if a] for k, v in props.items()}, attack


# Translating ----------------------------------------------------------------------------------------------------------


def metal_of(name, usual=BRONZE):
    end = name.rsplit("/", 1)[-1]
    for pattern, colour in ((r"iron|_i\d|_i$|montefortino_03|ciumesti|port|alesia|heavy|advanced", IRON), (r"_a\d*(_|$)|brass|_g\d*(_|$)", BRASS), (r"_e\d*(_|$)|gold", GOLD), (r"_s\d*(_|$)|silver", SILVER), (r"_p\d*(_|$)|plyr|player", "player"), (r"_r\d|_br", COPPER)):
        if re.search(pattern, end):
            return colour
    return usual


def headgear(name, rank):
    """Pieces for a helmet or hat: (piece, options) pairs, and whether hair still shows."""
    n = name.lower()
    m = {"metal": metal_of(n)}
    crest = []
    if re.search(r"transversal|centurion", n):
        crest = ["crest.across"]
    elif re.search(r"crest", n):
        crest = ["crest.high" if rank in ("hero", "champion") else "crest.low"]
    elif re.search(r"plume", n):
        crest = ["crest.tuft"]
    wear = lambda piece, *more, **own: ([[piece, {**m, **own}]] + [[c, dict(m)] for c in (list(more) or crest)], False)
    if "laurel" in n or "wreath" in n:
        base = wear("helmet.boeotian")[0] if "boeotian" in n else []
        return base + [["hat.laurel", {}]], not base
    rules = (
        ("hood", lambda: ([["hat.hood", {"second": "player:0.8" if "celt" in n else WHITE}]], False)),
        ("straw", lambda: ([["hat.straw", {"second": "#c7a562"}]], True)), ("ricehat", lambda: ([["hat.cone_straw", {"second": "#c7a562"}]], True)), ("hairbun", lambda: ([], True)), ("han_cap", lambda: ([["hat.han_cap", {}]], True)),
        ("headband", lambda: ([["hat.band", {"third": "player"}]], True)), ("kausia", lambda: ([["hat.petasos", {"third": "player:0.85" if "player" in n else WHITE if "white" in n else SAND}]], True)),
        ("thracian_cap", lambda: ([["hat.tiara", {"second": "player:0.8" if "player" in n else SOIL}]], False)), ("quilted", lambda: ([["helmet.sinew", {"third": WHITE, "metal": BRONZE}]], False)),
        ("cloth_helmet", lambda: ([["helmet.sinew", {"third": LINEN}]], False)), ("lion_pelt", lambda: ([["helmet.wolf", {"third": "#c79a56"}]], False)), ("wolfskin", lambda: ([["helmet.wolf", {"third": "#6d6256"}]], False)),
        ("scythian", lambda: wear("helmet.conical")), ("big_turban|tall_wrap|turban|short_wrap", lambda: ([["hat.turban", {"main": "player" if "battle" in n or rank != "champion" else WHITE}]], False)),
        ("earrings", lambda: ([], True)), ("maur_helmet", lambda: wear("helmet.segments", "crest.tuft")), ("skull_cap_crown|skull_cap_cavalry_crown", lambda: ([["hat.crown_kush", {"third": "player", "metal": GOLD}]], False)), ("skull_cap", lambda: ([["hat.crown_kush", {"third": SOIL}]], False)),
        ("kush_metal", lambda: wear("helmet.pilos")), ("pers_conical", lambda: wear("helmet.conical")), ("pers_crown", lambda: ([["hat.fluted", {"second": GOLD, "metal": GOLD}]], True)), ("kidaris_royal", lambda: ([["hat.fluted", {"second": "player"}]], True)),
        ("kidaris|tiara", lambda: ([["hat.tiara", {"second": SAFFRON if "yellow" in n or n.endswith("_y") else SAND if "tan" in n else "player:0.9"}]], False)),
        ("celt_helmet_(berru|boe|foret|mistletoe)|bryastovets", lambda: wear("helmet.conical" if "bryas" in n else "helmet.celtic", *(["crest.sides"] if "mistletoe" in n or "foret" in n else []))),
        ("ciumesti_raven", lambda: wear("helmet.agris", "crest.sides")), ("ciumesti|mihovo", lambda: wear("helmet.agris")), ("celt_monte|celt_helmet_montefortino", lambda: wear("helmet.montefortino")), ("celt_helmet|meyrick", lambda: wear("helmet.coolus")),
        ("gladiator", lambda: wear("helmet.corinthian", "crest.high")), ("samnite", lambda: wear("helmet.montefortino", "crest.sides")), ("rome_helmet_montefortino", lambda: wear("helmet.montefortino", "crest.feathers" if not n.endswith("_c") else "crest.tuft")),
        ("coolus", lambda: wear("helmet.coolus", *(["crest.tuft"] if not crest else []))), ("gallic|italic|nieder|weisenau", lambda: wear("helmet.imperial", metal=IRON)), ("romanized", lambda: wear("helmet.thracian")),
        ("apulo_corinthian", lambda: wear("helmet.corinthian", *(["crest.high"] if "hero" in n else ["crest.sides"]))), ("itallic", lambda: wear("helmet.attic", "crest.sides")), ("montefortino", lambda: wear("helmet.montefortino")),
        ("iber_helmet_cig|iber_chal", lambda: wear("helmet.chalcidian")), ("iber_helmet_[bc]", lambda: wear("helmet.sinew", "crest.low")), ("iber_helmet", lambda: wear("helmet.sinew")),
        ("cart_helmet_a", lambda: wear("helmet.conical", *(["crest.tuft"] if rank != "basic" else []))), ("cart_helmet", lambda: wear("helmet.thracian")), ("officer", lambda: wear("helmet.han_iron", "crest.tuft", metal=IRON)),
        ("han_heavy|heavy_cavalry", lambda: wear("helmet.han_iron", metal=IRON)), ("han_", lambda: wear("helmet.han", metal="#4a3a34")),
        ("alexander", lambda: ([["helmet.wolf", {"third": "#d3a552"}]], False)), ("nikator|pyrrhus", lambda: wear("helmet.horned", "crest.high", metal=GOLD)), ("sele_mask", lambda: wear("helmet.corinthian", "crest.high", metal=SILVER)),
        ("boeotian", lambda: wear("helmet.boeotian")), ("attic", lambda: wear("helmet.attic", *(["crest.low"] if not crest else []))), ("chalcidean", lambda: wear("helmet.chalcidian")),
        ("leonidas|olympian|pericles|themistocles", lambda: wear("helmet.corinthian", "crest.high")), ("corinthian", lambda: wear("helmet.corinthian", *(["crest.low"] if not crest else []))), ("illyrian", lambda: wear("helmet.attic")),
        ("phrygian", lambda: wear("helmet.phrygian")), ("pilos", lambda: wear("helmet.pilos")), ("thracian", lambda: wear("helmet.thracian", *(["crest.peak"] if crest == ["crest.low"] else []))),
    )
    for pattern, make in rules:
        if re.search(pattern, n):
            return make()
    return [], True


HAIR = {"celts": ["long", "wild", "short", "braids"], "gauls": ["wild", "long", "short", "braids"], "britons": ["wild", "long", "braids", "short"], "germans": ["topknot", "long", "ponytail", "wild"], "kushites": ["cornrows", "afro", "cropped"], "mauryas": ["bun_high", "short", "bun_high", "ponytail"],
        "han": ["bun_high"], "persians": ["curly", "curly", "long"], "spartans": ["braids", "long", "short"], "romans": ["cropped", "short", "short"], "carthaginians": ["curly", "short", "cropped"], "ptolemies": ["cropped", "curly", "short"]}
BEARD = {"celts": ["moustache", "moustache", "full", "long"], "gauls": ["moustache", "moustache", "full"], "britons": ["moustache", "full", "moustache"], "germans": ["full", "long", "moustache", "full"], "persians": ["persian", "persian", "full"], "han": ["goatee", None, "goatee"], "romans": [None, None, "stubble"],
         "kushites": [None, None, "goatee"], "mauryas": ["moustache", None, "full"], "spartans": ["full", "short", "long"], "ptolemies": [None, "short", None], "carthaginians": ["short", "full", None], "macedonians": [None, "short", "stubble"], "iberians": ["short", "stubble", None]}


def head_of(name, civ, women, rng, folk):
    """Face, hair and beard."""
    n = name.lower()
    skin = rng.choice(folk["skin"])
    if re.search(r"african|numid|nubian|kush|blemm|nuba", n) and civ != "kushites":
        skin = rng.choice(AFRICAN)
    if women:
        kind = "asian_woman" if civ == "han" else "woman"
        style = {"han": ["bun_high"], "kushites": ["cornrows", "afro"], "celts": ["braids", "long"], "britons": ["braids", "long"], "gauls": ["braids", "long"], "germans": ["braids", "long", "ponytail"], "mauryas": ["bun", "ponytail"]}.get(civ, ["bun", "bun", "ponytail", "braids"])
        faces = [5] if civ in ("ptolemies", "persians", "carthaginians", "mauryas", "kushites") else FACES[kind]
        return {"face": rng.choice(faces if kind != "asian_woman" else [9]), "skin": skin, "hair": rng.choice(folk["hair"])}, [f"hair.{rng.choice(style)}"], None
    faces = FACES["asian"] if civ == "han" else FACES["kohl"] if civ in ("ptolemies",) else FACES["man"]
    style, beard = rng.choice(HAIR.get(civ, ["short", "curly", "short", "cropped"])), rng.choice(BEARD.get(civ, ["short", "full", None, "stubble"]))
    hair = rng.choice(folk["hair"])
    if "knot" in n:
        style = "topknot"
    if "ponytail" in n:
        style = "ponytail"
    if "beard" in n and not beard:
        beard = "full"
    if "dread" in n:
        style = "braids"
    if "philip|healer|priest|minister|chanakya|druid" and re.search(r"healer|priest|minister|chanakya", n):
        beard, hair, faces = "long", rng.choice(["#b8b2a8", "#d8d3ca", "#8d867c"]), FACES["old"] if civ != "han" else FACES["asian"]
    if "tiara" in n:
        style = "tiara"
    if civ == "britons" and rng.random() < 0.45:
        faces = [3]
    return {"face": rng.choice(faces), "skin": skin, "hair": hair}, [f"hair.{style}"] if style != "tiara" else [], f"beard.{beard}" if beard else None


def shield_of(name, folk, rng):
    n = name.lower()
    last = int((re.findall(r"\d+", n) or ["0"])[-1])
    e = folk["emblems"]
    pick = e[last % len(e)] if last else rng.choice(e)
    colours = ["player", "player", "player:0.75", "#e8dcc0", "#3a3a3e", "#8d2a24"]
    front = {"main": rng.choice(colours[:3] if last % 3 else colours), "emblem": pick}
    metal = GOLD if re.search(r"gold|_e$|elite|hero", n) else SILVER if re.search(r"silver|argyr", n) else BRONZE
    own = lambda **more: {**front, "metal": metal, **more}
    rules = (
        (r"lambda|spart_|spart$|leonidas|spart_300", "aspis", dict(emblem=1, main="player" if "300" not in n else "#a02a22")), (r"theb", "aspis", dict(emblem=6)), (r"thespian", "aspis", dict(emblem=26, main="#26262a")), (r"kardakes", "aspis", dict(emblem=29)),
        (r"aspis_mace|argyr", "aspis", dict(emblem=3)), (r"aspis_ptol", "aspis", dict(emblem=32)), (r"aspis", "aspis", {}), (r"arab_oval", "oval", dict(emblem=51)), (r"arab_round|numidian", "round", dict(emblem=51, main=rng.choice(["#c9ae82", "#8d5a34", "player"]))),
        (r"battersea", "long", dict(emblem=18, metal=GOLD)), (r"(brit|gaul|germ|celt).*hex", "hexagon", {}), (r"(brit|gaul|germ|celt).*(sq|rect)", "long", {}), (r"(brit|gaul|germ|iber).*oval", "oval", {}),
        (r"iber_round_large", "round", {}), (r"iber_round_small|buckler", "small", {}), (r"clipeus|parma", "round", dict(emblem=rng.choice([9, 10, 11]))), (r"scutum_rome_imp", "scutum", dict(emblem=9)), (r"scutum_rome_marian", "scutum_oval", dict(emblem=9)), (r"scutum", "scutum_oval", {}),
        (r"gerron", "spara", dict(emblem=30)), (r"pers_tower", "spara", dict(emblem=rng.choice([30, 28]))), (r"taka", "violin", dict(emblem=29)), (r"pers_pelta|pelta|pelte_(bronze|cart|mace_[ae]$)", "pelta", {}), (r"pelte_(sele|mace|ptol|sml)", "pike", dict(emblem=3)), (r"pelte|cretan", "small", {}),
        (r"cow|leopard|beja|rhino|kush_shield", "hide", dict(emblem=37, main="#c9b08a")), (r"nubian_hex", "hexagon", dict(emblem=39)), (r"thureos", "oval", {}), (r"kush", "hide", {}), (r"maur_tall|maur_straight|maur_bell_straight", "maurya", {}), (r"maur", "round", {}), (r"han_shield", "han", {}),
        (r"cavalry|cav_", "round", {}),
    )
    for pattern, kind, more in rules:
        if re.search(pattern, n):
            return [f"shield.{kind}", own(**more)]
    return ["shield.round", own()]


WEAPONS = (
    (r"sarissa", "sarissa", "pike"), (r"carnyx", "staff", "staff"), (r"staff", "staff", "staff"), (r"gastraphetes", "crossbow.big", "crossbow"), (r"juezhang", "crossbow.big", "crossbow"), (r"han_nu", "crossbow", "crossbow"), (r"crossbow", "crossbow", "crossbow"),
    (r"han_ji|han_halb", "ge", "spear"), (r"jav", "javelin", "javelin"), (r"sling", "sling", "sling"), (r"spear_germ|kush_spear|spear_ball|spear_long", "leaf_spear", "spear"), (r"lance", "lance", "spear"), (r"spear|spartan_spear", "spear", "spear"),
    (r"rhomphaia", "two_handed", "two_handed"), (r"axe_twohanded", "battle_axe", "two_handed"), (r"sagaris|nomad", "sagaris", "axe"), (r"axe", "battle_axe", "axe"), (r"mace|club", "mace", "axe"), (r"forge_hammer|mallet", "hammer", "axe"),
    (r"falcata|csword|kopis|forge_sword", "kopis", "sword"), (r"gladius", "gladius", "sword"), (r"spatha|longsword_maur", "longsword", "sword"), (r"khopesh", "khopesh", "sword"), (r"dao", "dao", "sword"), (r"jian", "jian", "sword"), (r"spartan_sword|dagger", "xiphos", "sword"), (r"xiphos|sword", "xiphos", "sword"),
    (r"bow_long|bamboo", "bow.long", "bow"), (r"han_bow", "bow.han", "bow"), (r"bow_short", "bow.angular", "bow"), (r"bow", "bow.composite", "bow"),
)


def weapon_of(name):
    for pattern, piece, stance in WEAPONS:
        if re.search(pattern, name.lower()):
            return ("" if "." in piece or piece in ("sling", "crossbow") else "weapon.") + piece, stance
    return None, None


def clothes(mesh, texture, civ, rank, women, folk, rng, healer):
    """Everything on the body. Returns pieces and colours."""
    m, t = mesh.lower(), texture.lower().rsplit("/", 1)[-1]
    out, look = [], {}
    cloth = rng.choice(folk["patterns"])
    look.update(cloth=cloth, border=rng.choice(folk["borders"]), third=rng.choice(folk["leather"]), metal=BRONZE)
    free, light = rng.choice(folk["cloth"]), rng.choice([LINEN, WHITE])
    # Cloth in the colour of the player for most, and at least a border, a cape or a sash for everybody else.
    plain = rng.random() < (0.30 if rank == "basic" else 0.15)
    look.update(main=light if plain else "player", second="player" if plain else rng.choice([free, light]))
    if women:
        gown = {"celts": "gown.plain", "gauls": "gown.plain", "britons": "gown.plain", "germans": "gown.plain", "han": "gown.sleeved", "persians": "gown.sleeved", "mauryas": "gown.plain", "kushites": "gown.plain", "carthaginians": "gown.sleeved"}.get(civ, "gown.peplos")
        if "tunic" in m:
            gown = "tunic.f.short"
        if "naked" in m:
            gown = "tunic.f.short"
        out += [gown, "neck.f", "arms.f"] + (["shins.f"] if gown.startswith("gown") else ["legs.f.short"]) + ["feet.sandals" if civ not in ("celts", "gauls", "britons", "germans", "han") else "feet.shoes"]
        if civ == "mauryas" or (civ in ("hellenes", "athenians", "romans", "seleucids", "macedonians", "spartans") and rng.random() < 0.5):
            out.append(["mantle.f", {"second": free if not plain else "player", "third": light}])
        if civ == "han":
            out.append("sash")
        if civ in ("germans", "celts", "gauls", "britons") and rng.random() < 0.35:
            out.append(["cape.short", {"player": free, "second": light}])
        return out, look, "gown"
    east = civ in ("persians", "han", "germans")
    legs, body = "legs.m.short", "tunic.short"
    shoes = {"celts": "shoes", "gauls": "shoes", "britons": "shoes", "germans": "shoes", "persians": "shoes", "han": "shoes", "kushites": "sandals", "mauryas": "bare", "romans": "sandals"}.get(civ, "sandals")
    trousers = "pants" in m or "legwraps" in t or (civ in ("celts", "gauls", "britons", "germans") and "naked" not in m)
    if healer or "robe" in m or "toga" in t or "druid" in t or "priest" in t or "philosopher" in t or m.endswith("m_dress.dae") or "m_dress_sleeves" in m:
        sleeved = "sleeve" in m or "robe" in m or "druid" in t or "priest" in t or civ in ("persians", "han", "mauryas", "carthaginians")
        out += ["gown.robe" if sleeved and civ != "mauryas" else "gown.robe_short", "neck.m", "arms.m", "shins.m", f"feet.{shoes}"]
        look.update(main=WHITE if healer or "toga" in t else light, second="player")
        if civ not in ("han", "persians"):
            out.append(["mantle.m", {"second": "player", "third": light}])
        else:
            out.append("sash")
        return out, look, "gown"
    if m.endswith("m_naked.dae") or "naked" in t:
        out += ["torso.m", "neck.m", "arms.m", "legs.m.short", f"feet.{shoes}", "apron" if civ != "mauryas" else "apron.long"]
        if civ == "mauryas" and rng.random() < 0.6:
            out.append("sash")
        if civ in ("gauls", "britons", "celts", "kushites"):
            out.append(["bangles", {"metal": GOLD}])
        return out, look, "bare"
    if m.endswith("m_pants.dae") or "pants_basic" in t:
        out += ["torso.m", "neck.m", "arms.m", ["trousers.bound" if civ == "germans" else "trousers.wide", {"second": "player" if rng.random() < 0.6 else free, "cloth": cloth}], "belt", f"feet.{shoes}"]
        if civ in ("gauls", "britons", "celts"):
            out.append(["bangles", {"metal": GOLD}])
        return out, look, "bare"
    long_ = "tunic_long" in m
    if "sleeveless" in t:
        body = "tunic.sleeveless"
    elif civ in ("persians", "han") or (long_ and civ in ("celts", "gauls", "britons", "germans", "seleucids", "parthians")):
        body = "tunic.long_sleeved" if long_ or civ == "han" else "tunic.short_sleeved"
    elif trousers or civ in ("germans",):
        body = "tunic.short_sleeved"
    elif long_:
        body = "tunic.long"
    legs = "legs.m.long" if body in ("tunic.long", "tunic.long_sleeved") else "legs.m.short"
    armour = None
    if "armor" in m or "epilektos" in t or "cuirass" in t:
        for pattern, kind in ((r"lamellar|officer", "lamellar"), (r"scale", "scales"), (r"chain|mail", "mail"), (r"cuirass|muscle", "muscle"), (r"cardiophylax|cardiopylax|disc", "disc"), (r"epilektos", rng.choice(["linothorax", "muscle"])), (r"linothorax", "linothorax"), (r"leather|fur", "leather"), (r"padded|quilt", "quilt")):
            if re.search(pattern, t):
                armour = kind
                break
        armour = armour or "leather"
    out += [body, "neck.m", "arms.m", f"feet.{'boots' if rank == 'champion' and civ in ('persians', 'han', 'seleucids', 'macedonians') else shoes}"]
    if trousers or civ in ("persians", "han"):
        out.append(["trousers.bound" if civ in ("germans", "han") else "trousers.wide", {"second": free if civ != "persians" else rng.choice([SAFFRON, OCHRE, WINE, "player:0.7"]), "cloth": rng.choice(folk["patterns"])}])
    else:
        out.append(legs)
    if armour:
        dyed = {"linothorax": rng.choice([WHITE, LINEN, WHITE, "player"]), "leather": rng.choice(["#5b3a22", "#70482a", "#3f2a1c"]), "quilt": rng.choice([LINEN, SAND, "#b5a27c"]), "lamellar": rng.choice(["#6e2a22", "#33302f", "#7a4a2a"]) if civ == "han" else BRONZE, "disc": "#5b3a22"}.get(armour, LINEN)
        metal = {"mail": IRON, "scales": rng.choice([BRONZE, IRON, BRASS]), "muscle": rng.choice([BRONZE, BRASS, GOLD] if rank != "basic" else [BRONZE]), "lamellar": IRON if civ != "han" else BRASS}.get(armour, BRONZE)
        look["main"] = "player"
        look["second"] = dyed
        look["metal"] = metal
        out.append([f"cuirass.{armour}", {"metal": metal, "second": dyed, "player": "player"}])
        if armour in ("scales", "lamellar") and rank in ("elite", "champion", "hero"):
            out.append([f"shoulders.{armour}", {"metal": metal if armour == "scales" else dyed}])
        if armour == "mail" and civ in ("romans", "celts", "gauls") and rank != "basic":
            out.append(["sleeves.mail", {"metal": IRON}])
    elif "fur" in t:
        out.append(["cape.pelt", {}])
    elif civ in ("carthaginians", "mauryas", "ptolemies", "iberians") and rng.random() < 0.3 and look["main"] != "player":
        out.append("sash")
    if "legwraps" in t:
        out.append(["shin.wraps", {"second": light}])
    return out, look, "armour" if armour else "tunic"


# Units -----------------------------------------------------------------------------------------------------------------


def rank_of(actor):
    n = actor.rsplit("/", 1)[-1]
    if "hero" in n:
        return "hero"
    if re.search(r"_c\d?(_|$)|champion|_c$|reform|servus|gladiator|_f$|c_\w+$", n):
        return "champion"
    return "elite" if re.search(r"_e(_|$)", n) else "advanced" if re.search(r"_a(_|$)", n) else "basic"


def drop_colour(piece):
    return piece if isinstance(piece, str) else piece[0]


def person(actor, rng, role="infantry"):
    """One look of a person: colours and pieces; also returns how it holds its weapon."""
    civ = actor.split("/")[1]
    folk = FOLK.get(civ, FOLK["hellenes"])
    mesh, texture, props, attack = choose(actor + ".xml", rng)
    rank = rank_of(actor)
    name = actor.rsplit("/", 1)[-1]
    women = bool(re.search(r"female|boudicca|cleopatra|amanirenas|seeress|maiden", name)) or "/f_" in mesh
    healer = bool(re.search(r"healer|minister|seeress", name))
    pieces, look, kind = clothes(mesh, texture, civ, rank, women, folk, rng, healer)
    hold = {**{k: v[-1] for k, v in props.items() if v}, **{k: v for k, v in attack.items()}}
    # Head.
    head, hair, beard = head_of(hold.get("head", "") + " " + hold.get("hair", ""), civ, women, rng, folk)
    look.update(head)
    pieces.append("head.f" if women else "head.m")
    if healer:
        hold = {k: v for k, v in hold.items() if not k.startswith(("weapon", "shield"))}
    if women and "citizen" in name:
        hold = {k: v for k, v in hold.items() if not k.startswith(("weapon", "shield"))}
    hats, shows = [], True
    for point in ("helmet", "head", "hair"):
        for h in props.get(point, []):
            if point == "helmet" or re.search(r"helmets/|tiara|turban|feathers|pelt", h):
                if "ostrich_feathers" in h:
                    hats.append(["hat.feathers", {"third": "player:0.6"}])
                    continue
                if women and "champion" not in rank and "hero" not in rank and civ == "iberians":
                    more, shows = [["hat.scarf", {"second": rng.choice(["player:0.9", LINEN])}]], False
                else:
                    more, shows = headgear(h, rank)
                hats += [x for x in more if x not in hats]
    if not hats and healer and civ in ("celts", "gauls", "britons", "hellenes", "athenians", "macedonians"):
        hats, shows = [["hat.hood", {"second": "player:0.8"}]], False
    if not hats and women and civ in ("persians", "carthaginians", "seleucids", "ptolemies") and rng.random() < 0.6:
        hats, shows = [["hat.scarf" if civ != "ptolemies" else "hat.headcloth", {"second": rng.choice([LINEN, "player:0.9"]), "main": WHITE}]], False
    if name.startswith("hero") and "cleopatra" in name:
        hats, shows = [["hat.crown_egypt", {}]], True
    pieces += hats + (hair if shows else [])
    if beard:
        pieces.append(beard)
    # Shield and weapons.
    armed = []
    shield = hold.get("shield_arm") or hold.get("shield")
    if shield and "shield" in shield:
        armed.append(shield_of(shield, folk, rng))
    stance, second = "civil", None
    right, left, bow = hold.get("weapon_R", ""), hold.get("weapon_L", ""), hold.get("weapon_bow", "")
    if re.search(r"tools/|shuttle|parasol", right) and role != "crew":
        right = ""
    for source in (bow, left, right):
        piece, st = weapon_of(source) if source else (None, None)
        if piece and (stance == "civil" or st in ("bow", "crossbow", "sling", "javelin")):
            stance = st
            armed.append([piece, {}])
            break
    # The name of the unit knows best what it fights with.
    said = re.search(r"(spearman|pikeman|javelinist|archer|slinger|swordsman|crossbowman|axeman|maceman|halberdman|clubman)", name)
    if said:
        want = {"spearman": ("weapon.spear", "spear"), "pikeman": ("weapon.sarissa", "pike"), "javelinist": ("weapon.javelin", "javelin"), "archer": ("bow.composite", "bow"), "slinger": ("sling", "sling"), "swordsman": ("weapon.xiphos", "sword"), "crossbowman": ("crossbow", "crossbow"), "axeman": ("weapon.battle_axe", "axe"), "maceman": ("weapon.mace", "axe"), "halberdman": ("weapon.ge", "spear"), "clubman": ("weapon.club", "axe")}[said.group(1)]
        fits = [w for w in (weapon_of(s) for s in (bow, right, left) if s) if w[1] == want[1]]
        armed = [a for a in armed if a[0].startswith("shield")] + [[(fits[0] if fits else want)[0], {}]]
        stance = want[1]
    if stance == "sword" and any(a[0] == "weapon.two_handed" for a in armed):
        stance = "two_handed"
    if stance == "axe" and any(a[0] == "weapon.battle_axe" for a in armed) and not any(a[0].startswith("shield") for a in armed):
        stance = "two_handed"
    if stance == "pike":
        armed = [["shield.pike", {**a[1]}] if a[0].startswith("shield") else a for a in armed]
    if stance == "javelin":
        second = "left.javelins"
        if any(a[0] == "weapon.pilum" for a in armed) or (civ == "romans" and "javelin" in name and rank in ("elite", "champion")):
            armed = [["weapon.pilum", {}] if a[0] == "weapon.javelin" else a for a in armed]
    if stance == "bow" or stance == "crossbow":
        armed = [a for a in armed if not a[0].startswith("shield") or stance == "bow" and role != "infantry"]
    if healer and stance == "civil":
        stance = "staff"
        armed.append([{"hellenes": "weapon.staff_snake", "athenians": "weapon.staff_snake", "celts": "weapon.crozier", "gauls": "weapon.crozier", "britons": "weapon.crozier", "germans": "weapon.crozier", "mauryas": "weapon.fly_whisk", "han": "weapon.scroll"}.get(civ, "weapon.staff"), {"metal": GOLD}])
        if armed[-1][0] in ("weapon.fly_whisk", "weapon.scroll"):
            stance = "civil"
    if stance == "civil" and not armed and role != "crew":
        armed.append(["weapon.dagger", {}])
    if second:
        armed.append([second, {}])
    # What is worn along with the weapon.
    if stance == "bow":
        pieces.append(["quiver.back" if civ not in ("persians", "han", "seleucids") else "quiver.hip", {}])
    if stance == "crossbow":
        pieces.append(["quiver.hip", {}])
    if stance == "sling":
        pieces.append("pouch")
    if stance in ("sword", "spear", "pike") and rank != "basic" and kind != "gown":
        pieces.append(["scabbard.long" if civ in ("celts", "gauls", "britons", "germans") else "scabbard.short", {}])
    if rank in ("elite", "champion", "hero") and kind == "armour" and civ in ("hellenes", "athenians", "spartans", "thebans", "macedonians", "seleucids", "ptolemies", "romans", "carthaginians"):
        pieces.append(["shin.greaves", {"metal": look.get("metal", BRONZE)}])
    if rank in ("advanced", "elite", "champion") and kind == "armour" and rng.random() < 0.5:
        pieces.append("bracers")
    if civ in ("gauls", "britons", "celts") and rank in ("elite", "champion", "hero") and not any(drop_colour(p) == "bangles" for p in pieces):
        pieces.append(["bangles", {"metal": GOLD}])
    for back in props.get("root", []):
        if "cape" in back and "archer" not in back:
            piece = "cape.pelt" if "pelt" in back else "cape.short" if "med" in back or stance in ("bow",) else "cape.long"
            colour = {"black": "#2a2628", "beige": SAND, "gaul": "player"}
            own = {"player": next((c for k, c in colour.items() if k in back), "player"), "second": GOLD if rank == "hero" else LINEN}
            if civ in ("gauls", "britons", "germans") and rank == "hero":
                piece = "cape.fur"
            pieces.append([piece, own if piece != "cape.pelt" else {}])
            break
    else:
        if rank == "hero" and not women and kind != "gown":
            pieces.append(["cape.long", {"player": "player", "second": GOLD}])
    for b in props.get("back", []):
        if "basket" in b:
            pieces.append(["basket.back", {}])
    return look, pieces, armed, stance, women


WEAPON, AXE, PICK, HAMMER, SICKLE, KNIFE, HOE, NET, ARROW, SIDE = 1, 2, 3, 4, 5, 6, 7, 8, 9, 10
LOADS = ["wood", "stone", "metal", "grain", "fruit", "meat", "fish", "goods"]
FIRST_LOAD = 11
bit = lambda n: 1 << n


def with_part(piece, part):
    name, own = (piece, {}) if isinstance(piece, str) else piece
    return [name, {**own, "part": part}]


def gathers(parents, actor):
    return actor in WORKERS


WORKERS, USED, HALF = set(), {}, {}


def read_templates():
    """Which actors belong to units that can gather, build or heal."""
    cache = {}
    def load(name):
        if name in cache:
            return cache[name]
        base = name.split("|")[-1]
        path = os.path.join(TEMPLATES, base + ".xml")
        cache[name] = {}
        try:
            root = ET.parse(path).getroot()
        except (OSError, ET.ParseError):
            return {}
        out = {}
        for parent in (root.get("parent") or "").split("|"):
            if parent:
                out.update(load(parent))
        for key, way in (("actor", "VisualActor/Actor"), ("gather", "ResourceGatherer"), ("build", "Builder"), ("pheno", "Identity/Phenotype"), ("civ", "Identity/Civ")):
            e = root.find(way)
            if e is not None:
                out[key] = (e.text or "").strip() or True if e.get("disable") is None else None
        cache[name] = out
        return out
    for d, _, files in os.walk(TEMPLATES):
        for f in files:
            if f.endswith(".xml"):
                name = os.path.relpath(os.path.join(d, f), TEMPLATES).replace("\\", "/")[:-4]
                t = load(name)
                actor = t.get("actor")
                if isinstance(actor, str) and actor.startswith("units/"):
                    for p in (str(t.get("pheno") or "male").split() if "{" in actor else [""]):
                        a = actor.replace("{phenotype}", p)[:-4]
                        USED.setdefault(a, []).append(name)
                        if t.get("gather"):
                            WORKERS.add(a)


def human(actor):
    name = actor.rsplit("/", 1)[-1]
    rank = rank_of(actor)
    role = "citizen" if "citizen" in name or "slave" in name else "hero" if rank == "hero" else "support" if re.search(r"healer|trader|minister", name) else "champion" if rank == "champion" else "infantry"
    looks, stance = [], "civil"
    for i in range(LOOKS[role]):
        rng = random.Random(zlib.crc32(f"{actor}/{i}".encode()))
        look, pieces, armed, st, women = person(actor, rng)
        stance = st if i == 0 else stance
        if st != stance:
            continue
        pieces = list(pieces)
        for a in armed:
            pieces.append(with_part(a, WEAPON))
        if stance == "bow":
            pieces.append(with_part("arrow", ARROW))
        if stance == "sling":
            pieces.append(with_part("sling.stone", WEAPON))
        if actor in WORKERS:
            pieces += [with_part(p, n) for p, n in (("tool.axe", AXE), ("tool.pick", PICK), ("tool.hammer", HAMMER), ("tool.sickle", SICKLE), ("tool.knife", KNIFE), ("tool.hoe", HOE), ("tool.net", NET))]
            pieces += [with_part(f"load.{l}", FIRST_LOAD + k) for k, l in enumerate(LOADS[:7])]
        looks.append({**look, "pieces": pieces})
    return {"skeleton": "human", "stance": stance, "scale": 0.955 if women else 1.0, "spread": 0.05, "looks": looks}


# Movements ------------------------------------------------------------------------------------------------------------


def stances():
    out = {}
    attack = {"spear": (["melee.spear", "melee.spear_low"], []), "pike": (["melee.pike"], []), "sword": (["melee.sword", "melee.sword_side", "melee.stab"], []), "axe": (["melee.sword", "melee.sword_side"], []), "two_handed": (["melee.two_handed"], []), "javelin": (["melee.stab"], ["ranged.javelin"]), "bow": (["melee.stab"], ["ranged.bow", "ranged.bow_high"]),
              "sling": (["melee.stab"], ["ranged.sling"]), "crossbow": (["melee.stab"], ["ranged.crossbow"]), "staff": (["melee.two_handed"], []), "civil": (["melee.stab"], [])}
    for name, (melee, ranged) in attack.items():
        hold = {"axe": "sword", "two_handed": "staff"}.get(name, name)
        ready = {"axe": "ready.sword", "staff": "idle.staff", "civil": "idle.civil"}.get(name, f"ready.{name}")
        clips = {"idle": [f"idle.{hold}"] * 4 + [f"look.{hold}"] + (["talk"] if name == "civil" else []), "walk": [f"walk.{hold}"], "run": [f"run.{hold}"], "melee": melee, "ranged": ranged or melee, "capture": ["capture"], "slaughter": ["slaughter"], "wood": ["wood"], "grain": ["grain"], "fruit": ["fruit"], "meat": ["meat"], "fish": ["fruit"],
                 "mine": ["mine"], "ruins": ["ruins"], "build": ["build", "build_low"], "heal": ["heal"], "cheer": ["cheer"], "treasure": ["treasure"], "pack": ["build"], "unpack": ["build"], "ready": [ready]}
        base = bit(0) | bit(WEAPON)
        tools = {"wood": AXE, "mine": PICK, "ruins": PICK, "grain": SICKLE, "meat": KNIFE, "slaughter": KNIFE, "fish": NET, "build": HAMMER}
        out[name] = {
            "clips": clips, "death": ["death.back", "death.front", "death.side"], "parts": 1, "act_parts": {**{a: base for a in ("idle", "walk", "run", "melee", "capture", "cheer", "heal", "ready")}, "ranged": base | bit(ARROW), **{a: bit(t) | 1 for a, t in tools.items()}, "fruit": 1, "treasure": 1, "pack": 1, "unpack": 1},
            "load_parts": {l: bit(FIRST_LOAD + k) for k, l in enumerate(LOADS)},
            "carrying": {"wood": ["carry.wood"], "stone": ["carry.stone"], "metal": ["carry.stone"], "grain": ["carry.grain"], "fruit": ["carry.stone"], "meat": ["carry.meat"], "fish": ["carry.fish"], "goods": ["carry.goods"]},
        }
        if name == "bow":
            out[name]["act_parts"]["ready"] = base | bit(ARROW)
        if name == "civil":
            out[name]["act_parts"].update({a: 1 for a in ("idle", "walk", "run", "cheer", "heal", "ready")})
    posts = ["phalanx_front", "phalanx_mid", "phalanx_back", "line_closed", "line_closed_front", "shield_wall_front", "anti_cavalry_front", "anti_cavalry_back", "testudo_front", "testudo_front_left", "testudo_front_right", "testudo_left", "testudo_right", "testudo_top", "syntagma_front", "syntagma_01", "syntagma_02", "syntagma_03", "syntagma_04", "syntagma_back"]
    for o in out.values():
        o["postures"] = {p: "post." + {"line_closed_front": "line_closed"}.get(p, p) for p in posts}
    return out


if __name__ == "__main__":
    read_templates()
    units, left = {}, []
    for actor in sorted(USED):
        name = actor.rsplit("/", 1)[-1]
        if re.search(r"cavalry|elephant|chariot|camel|siege|catafalque|plane$|dog|wolfhound|trader", name):
            left.append(actor)
            continue
        try:
            units[actor] = human(actor)
        except OSError as error:
            left.append(actor)
            print("MISSING", error)
    with open(TARGET, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"stances": stances(), "units": units}, f, separators=(",", ":"))
    print("RECIPES", len(units), "left", len(left), os.path.getsize(TARGET) // 1024, "KB")
    if len(sys.argv) > 4:
        for a in sorted(units):
            if re.search(sys.argv[4], a):
                for l in units[a]["looks"][:2]:
                    print(a, units[a]["stance"], " ".join(p if isinstance(p, str) else p[0] for p in l["pieces"] if not isinstance(p, list) or p[1].get("part", 0) < 2))
