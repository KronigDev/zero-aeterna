"""Which ship of ours stands for which one of the original, and its colours."""
from recipes import BRONZE, GOLD, IRON, LINEN, OCHRE, RUST, SAFFRON, WHITE, WINE
from ship_teams import SKELETON
from ships import APART, SHIPS

S = "structures/"
CREAM, TEAL, PITCHY = "#e6d6b0", "#2f7f86", "#2a2422"
FLEET = [           # actor, ship, people, colours
    *[(f"{S}{folk}/trireme", f"trireme.{style}", folk, more) for folk, style, more in (
        ("athenians", "athenian", dict(emblem=2, second=CREAM)), ("spartans", "spartan", dict(emblem=1, second=CREAM)), ("macedonians", "macedonian", dict(emblem=3, second=GOLD)),
        ("ptolemies", "ptolemaic", dict(emblem=10, second=TEAL)), ("seleucids", "seleucid", dict(emblem=35, second=SAFFRON)), ("carthaginians", "punic", dict(emblem=24, second="#7a3a78")),
        ("persians", "persian", dict(emblem=28, second=SAFFRON)), ("romans", "roman", dict(emblem=10, second=GOLD)), ("pirates", "pirate", dict(emblem=0, second=WINE, metal=IRON)))],
    *[(f"{S}{folk}/trireme_ram", f"trireme_ram.{style}", folk, more) for folk, style, more in (
        ("athenians", "athenian", dict(second=CREAM)), ("spartans", "spartan", dict(second=CREAM)), ("macedonians", "macedonian", dict(second=GOLD)), ("ptolemies", "ptolemaic", dict(second=TEAL)),
        ("seleucids", "seleucid", dict(second=SAFFRON)), ("carthaginians", "punic", dict(second="#7a3a78")), ("persians", "persian", dict(second=SAFFRON)), ("romans", "roman", dict(second=GOLD)))],
    (S + "athenians/pentekonter_scout", "scout.athenian", "athenians", dict(emblem=2, second=CREAM)), (S + "spartans/pentekonter_scout", "scout.spartan", "spartans", dict(emblem=1, second=CREAM)),
    (S + "macedonians/pentekonter_scout", "scout.macedonian", "macedonians", dict(emblem=3, second=GOLD)), (S + "carthaginians/bireme_scout", "scout.punic", "carthaginians", dict(emblem=24, second="#7a3a78")),
    (S + "persians/bireme_scout", "scout.persian", "persians", dict(emblem=28, second=SAFFRON)), (S + "romans/bireme_scout", "scout.roman", "romans", dict(emblem=10, second=GOLD)),
    (S + "kushites/scout", "bireme.ptolemaic", "kushites", dict(emblem=33, second=GOLD)), (S + "ptolemies/bireme", "bireme.ptolemaic", "ptolemies", dict(emblem=33, second=TEAL)), (S + "pirates/bireme", "scout.pirate", "pirates", dict(emblem=0, second=WINE, metal=IRON)),
    *[(f"{S}{folk}/quinquereme", f"quinquereme.{style}", folk, more) for folk, style, more in (
        ("ptolemies", "ptolemaic", dict(emblem=10, second=TEAL)), ("seleucids", "seleucid", dict(emblem=35, second=SAFFRON)), ("carthaginians", "punic", dict(emblem=24, second="#7a3a78")), ("romans", "roman", dict(emblem=10, second=GOLD)))],
    (S + "hellenes/merchant", "merchant.hellenic", "hellenes", dict(emblem=35, second=CREAM)), (S + "ptolemies/merchant_ship", "merchant.nile", "ptolemies", dict(emblem=33, second=TEAL)),
    (S + "romans/merchantman", "merchant.roman", "romans", dict(emblem=10, second=GOLD)), (S + "carthaginians/merchant_ship", "merchant.punic", "carthaginians", dict(emblem=24, second="#7a3a78")),
    (S + "persians/merchant", "merchant.persian", "persians", dict(emblem=28, second=SAFFRON)), (S + "pirates/merchant", "merchant.pirate", "pirates", dict(emblem=0, second=WINE, metal=IRON)),
    (S + "iberians/merchant", "merchant.iberian", "iberians", dict(emblem=31, second=OCHRE, metal=IRON)), (S + "celts/merchant_ship", "merchant.celtic", "celts", dict(emblem=13, second=OCHRE, metal=IRON)),
    (S + "germans/ship_karvi", "merchant.germanic", "germans", dict(emblem=20, second=OCHRE, metal=IRON)), (S + "germans/ship_knarr", "merchant.germanic", "germans", dict(emblem=21, second=OCHRE, metal=IRON)),
    (S + "mauryas/merchant_ship", "merchant.maurya", "mauryas", dict(emblem=40, second=SAFFRON)), (S + "han/merchant_ship", "merchant.han", "han", dict(emblem=43, second=GOLD, metal=IRON)),
    (S + "celts/warship", "warship.celtic", "celts", dict(emblem=15, second=OCHRE, metal=IRON)), (S + "celts/warship_light", "warship.celtic", "celts", dict(emblem=14, second=OCHRE, metal=IRON)),
    (S + "celts/skiff", "scout.celtic", "celts", dict(emblem=13, second=OCHRE, metal=IRON)), (S + "iberians/warship", "warship.iberian", "iberians", dict(emblem=31, second=OCHRE, metal=IRON)),
    (S + "iberians/fireship", "fireship", "iberians", dict(second=RUST, metal=IRON)), (S + "iberians/fireship_fire", "fireship", "iberians", dict(second=RUST, metal=IRON)),
    (S + "germans/ship_arrow", "warship.germanic", "germans", dict(emblem=20, second=OCHRE, metal=IRON)), (S + "germans/ship_snekkja", "warship.germanic", "germans", dict(emblem=16, second=OCHRE, metal=IRON)),
    (S + "germans/ship_scout", "scout.germanic", "germans", dict(emblem=20, second=OCHRE, metal=IRON)), (S + "viking/longship", "longship", "germans", dict(emblem=14, second=GOLD, metal=IRON)),
    (S + "kushites/trireme", "trireme.kushite", "kushites", dict(emblem=33, second=GOLD)), (S + "mauryas/trireme", "trireme.maurya", "mauryas", dict(emblem=40, second=SAFFRON)),
    (S + "mauryas/bireme", "bireme.maurya", "mauryas", dict(emblem=41, second=SAFFRON)), (S + "han/trireme", "trireme.han", "han", dict(emblem=44, second=GOLD, metal=IRON)),
    (S + "han/bireme", "bireme.han", "han", dict(emblem=44, second=GOLD, metal=IRON)), (S + "han/towership", "towership.han", "han", dict(emblem=44, second=GOLD, metal=IRON)),
    *[(f"{S}{folk}/fishing_boat", f"fishing.{style}", folk, more) for folk, style, more in (
        ("hellenes", "hellenic", dict(emblem=35, second=CREAM)), ("ptolemies", "hellenic", dict(emblem=33, second=TEAL)), ("kushites", "hellenic", dict(emblem=33, second=GOLD)),
        ("celts", "celtic", dict(emblem=13, second=OCHRE, metal=IRON)), ("germans", "germanic", dict(emblem=20, second=OCHRE, metal=IRON)))],
    (S + "persians/fishship", "fishing.persian", "persians", dict(second=SAFFRON)), (S + "iberians/fishing_ship", "fishing.iberian", "iberians", dict(second=OCHRE, metal=IRON)),
    (S + "mauryas/fishing_ship", "fishing.maurya", "mauryas", dict(second=SAFFRON)), (S + "han/fishing_ship", "fishing.han", "han", dict(second=GOLD, metal=IRON)),
    (S + "elven_bireme", "elven", "hellenes", dict(emblem=31, second=WHITE, metal="#d5dbe2")), ("units/global/plane", "plane", "hellenes", dict(second=WHITE)),
]


def ships(units, stances, paint):
    for actor, name, folk, more in FLEET:
        skeleton, hull = SKELETON[name], SHIPS[name]["hull"]
        c = lambda n: [f"{skeleton}:{n}"]
        if skeleton not in stances:
            clips = {"idle": c("idle"), "ready": c("idle"), "walk": c("walk"), "run": c("run"), "ranged": c("ranged" if name == "plane" else "idle"), "melee": c("idle" if name == "plane" else "melee"), "capture": c("idle")}
            if name.startswith("fishing"):
                clips["fish"] = c("fish")
            stances[skeleton] = {"clips": clips, "death": c("death"), "parts": 1, "gaits": [f"{skeleton}:walk", f"{skeleton}:run"]}
        own = {**paint(folk if folk != "pirates" else "hellenes"), **more}
        units[actor] = {"skeleton": skeleton, "stance": skeleton, "scale": 1.0, "spread": .0, "looks": [{"pieces": [[n, own] for n in ([name, name + ".crew"] if name in APART else [name])]}],
                        "radius": hull.long / 2 + 4, "height": 15.0 if "fishing" not in name else 8.0}
