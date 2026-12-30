"""Prüft die deutschen Texte in game/texts gegen die Quellen.

Sammelt alle übersetzbaren Texte noch einmal aus den Spieldaten und meldet fehlende
und überzählige Schlüssel, abweichende Platzhalter, unveränderte Texte und Texte,
die noch englisch aussehen. Endet mit Fehlercode 1, wenn etwas fehlt oder ein
Platzhalter nicht stimmt.

Aufruf:  python check.py [--liste]     (--liste zeigt auch die Texte zum Durchsehen)
"""
import collections
import glob
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")).replace("\\", "/") + "/"
DATA = BASE + "data/"
SIM = DATA + "simulation/"
TEXTS = BASE + "game/texts/"
# The source of the original, to find texts that are only named there.
ORIG = os.environ.get("ORIGINAL", "E:/0ad-modern") + "/binaries/data/mods/public/"

# The people who run the lobby have another name here.
RENAMED_TIPS = {"Wildfire Games staff or moderators will never ask you for your password.": "The staff and the moderators of the lobby will never ask you for your password."}


def read(path):
    with open(path, encoding="utf-8-sig") as f:
        return f.read()


def load(path):
    return json.loads(read(path), object_pairs_hook=collections.OrderedDict)


def files(pattern):
    return [f.replace("\\", "/") for f in sorted(glob.glob(pattern, recursive=True))]


class Bag:
    """Texte in Quellreihenfolge, gruppiert; jeder Text gehört der ersten Gruppe."""

    def __init__(self):
        self.items = collections.OrderedDict()

    def add(self, group, text, source):
        if not re.search(r"[^\W\d_]", text):
            return
        # Hier heißt das Spiel anders; nur in einer Jahreszahl bleibt "0 A.D." stehen.
        text = text.replace("0\u00a0A.D. AI", "Zero Aeterna AI")
        text = re.sub(r"\b(play|playing) 0\u00a0A\.D\.$", r"\1 Zero Aeterna.", text)
        self.items.setdefault(text, (group, source))

    def add_xml(self, group, text, source):
        text = text.strip()
        flat = re.sub(r"\s+", " ", text)
        if re.search(r"[\r\n]", text):
            self.add(group, text, source)
            self.add(group, flat, source)
        else:
            self.add(group, text, source)


# --- XML-Vorlagen -----------------------------------------------------------

TEXT_TAGS = ["GenericName", "Tooltip", "DisabledTooltip", "FormationName", "AttackName",
             "StatusName", "ApplierTooltip", "ReceiverTooltip", "History"]
CLASS_TAGS = ["Classes", "VisibleClasses", "RestrictedClasses", "PreferredClasses",
              "HealableClasses", "GarrisonArrowClasses", "RequiredClasses", "UnitClasses",
              "StructureClasses", "EjectClassesOnDestroy", "FromClass", "Category", "List",
              "SortingClasses", "Rank"]


def add_classes(bag, text, source):
    for name in re.split(r"[\s+|]+", text):
        name = name.strip("-!")
        if not re.match(r"^[A-Z][A-Za-z_]*$", name):
            continue
        bag.add("class", name, source)
        if "_" in name:
            bag.add("class", name.replace("_", " "), source)


def collect_templates(bag):
    roots = [(f, ET.parse(f).getroot()) for f in files(SIM + "templates/**/*.xml")]
    for tag in TEXT_TAGS:
        for f, root in roots:
            for node in root.iter(tag):
                if node.text and node.text.strip():
                    bag.add_xml(tag, node.text, f)
    for tag in CLASS_TAGS:
        for f, root in roots:
            for node in root.iter(tag):
                if node.text and len(node) == 0:
                    add_classes(bag, node.text, f)
    for f, root in roots:
        for limits in root.iter("EntityLimits"):
            for part in limits:
                for node in part:
                    if part.tag == "Limits":
                        add_classes(bag, node.tag, f)


# --- JSON-Daten -------------------------------------------------------------

def walk(node, keys, found, key=""):
    if isinstance(node, dict):
        for k, v in node.items():
            walk(v, keys, found, k)
    elif isinstance(node, list):
        for v in node:
            walk(v, keys, found, key)
    elif isinstance(node, str) and key in keys:
        found.append((key, node))


def collect_json(bag, pattern, keys, group):
    parts = []
    for f in files(pattern):
        found = []
        walk(load(f), keys, found)
        parts.append((f, found))
    for wanted in keys:
        for f, found in parts:
            for key, text in found:
                if key == wanted:
                    bag.add(group + "." + key, text, f)


def collect_data(bag):
    d = SIM + "data/"
    collect_json(bag, d + "damage_types/*.json", ["name", "description"], "damage_types")
    collect_json(bag, d + "attack_effects/*.json", ["name", "description"], "attack_effects")
    collect_json(bag, d + "status_effects/*.json",
                 ["statusName", "applierTooltip", "receiverTooltip"], "status_effects")
    for f in files(d + "resources/*.json"):
        res = load(f)
        bag.add("resources", res["name"], f)
        bag.add("resources", res["description"], f)
        for sub in res["subtypes"].values():
            bag.add("resources", sub, f)
    collect_json(bag, d + "settings/*.json",
                 ["Title", "Name", "Tooltip", "Description", "CapTitle", "CapTooltip", "Appendage"],
                 "settings")
    collect_json(bag, d + "settings/victory_conditions/*.json", ["Title", "Description"], "victory")
    collect_json(bag, d + "cheats/*.json", ["Name"], "cheats")
    collect_json(bag, d + "civs/*.json", ["Name", "Description", "History", "Special"], "civs")
    collect_json(bag, d + "civs/*.json", ["AINames"], "civs")
    collect_json(bag, d + "auras/**/*.json", ["auraName", "auraDescription"], "auras")
    collect_json(bag, d + "technologies/**/*.json",
                 ["genericName", "tooltip", "requirementsTooltip", "description"], "technologies")
    for f in files(d + "**/*.json"):
        found = []
        walk(load(f), ["class", "affects"], found)
        for _, text in found:
            add_classes(bag, text, f)


# --- Skripte ----------------------------------------------------------------

STRING = re.compile(r'"((?:[^"\\\n]|\\.)*)"|\'((?:[^\'\\\n]|\\.)*)\'|`((?:[^`\\]|\\.)*)`')


def unescape(text):
    def one(m):
        c = m.group(1)
        if len(c) > 1:
            return chr(int(c[1:], 16))
        return {"n": "\n", "t": "\t", "r": "\r"}.get(c, c)
    return re.sub(r"\\(u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|.)", one, text)


def script_strings(path):
    """Alle Texte aus markForTranslation, markForPluralTranslation usw."""
    code = read(path)
    code = re.sub(r"/\*.*?\*/", "", code, flags=re.S)
    code = re.sub(r"(?m)^\s*(?://|\*).*$", "", code)
    out = []
    call = re.compile(r"\b(?:markFor|translate)(Plural)?(?:Translation)?(WithContext)?\s*\(\s*")
    for m in call.finditer(code):
        wanted = 2 if m.group(1) else 1
        pos, strings = m.end(), []
        while True:
            s = STRING.match(code, pos)
            if not s:
                break
            text = next(g for g in s.groups() if g is not None)
            pos = s.end()
            joined = re.compile(r"\s*\+\s*").match(code, pos)
            strings.append(unescape(text))
            while joined and STRING.match(code, joined.end()):
                s = STRING.match(code, joined.end())
                strings[-1] += unescape(next(g for g in s.groups() if g is not None))
                pos = s.end()
                joined = re.compile(r"\s*\+\s*").match(code, pos)
            comma = re.compile(r"\s*,\s*").match(code, pos)
            if not comma:
                break
            pos = comma.end()
        if m.group(2):
            strings = strings[1:]
        out += strings[:wanted]
    return out


def collect_scripts(bag):
    for pattern in ("simulation/components/**/*.js", "simulation/helpers/**/*.js",
                    "simulation/ai/**/*.js"):
        for f in files(ORIG + pattern):
            if "/tests/" in f:
                continue
            for text in script_strings(f):
                bag.add("scripts", text, f)
    collect_json(bag, ORIG + "simulation/ai/**/*.json", ["name", "description"], "ai")


# --- Karten und Feldzüge ----------------------------------------------------

def map_settings(path):
    m = re.search(r"<ScriptSettings>(.*?)</ScriptSettings>", read(path), re.S)
    if not m:
        return None
    text = re.sub(r"^\s*<!\[CDATA\[|\]\]>\s*$", "", m.group(1))
    return json.loads(text, object_pairs_hook=collections.OrderedDict)


def collect_maps(bag):
    maps = []
    for kind in ("tutorials", "skirmishes", "scenarios"):
        maps += [(f, map_settings(f)) for f in files(DATA + "maps/" + kind + "/*.xml")]
    for key in ("Name", "Description"):
        for f, settings in maps:
            if settings and isinstance(settings.get(key), str):
                bag.add("maps." + key, settings[key], f)
    for f, settings in maps:
        for player in (settings or {}).get("PlayerData", []):
            if isinstance(player, dict) and player.get("Name"):
                bag.add("maps.PlayerName", player["Name"], f)
    collect_json(bag, ORIG + "maps/random/*.json", ["Name", "Title", "Description"], "random")
    collect_json(bag, ORIG + "maps/random/rmbiome/**/*.json", ["Title", "Description"], "biomes")
    collect_json(bag, ORIG + "campaigns/*.json", ["Name", "Description"], "campaigns")
    for root in (DATA, ORIG):
        for f in files(root + "maps/**/*.js"):
            if "/tests/" in f or "/tutorials/" in f:
                continue
            for text in script_strings(f):
                bag.add("mapscripts", text, f)


def collect_all():
    bag = Bag()
    collect_templates(bag)
    collect_data(bag)
    collect_scripts(bag)
    collect_maps(bag)
    return bag.items


# --- Einführungen, Tasten, Optionen, Tipps, Handbuch ------------------------

def collect_tutorials():
    out = collections.OrderedDict()
    for f in files(ORIG + "maps/tutorials/*.js"):
        bag = Bag()
        for text in script_strings(f):
            bag.add("tutorial", text, f)
        out[os.path.basename(f)[:-3]] = bag.items
    return out


def collect_hotkeys():
    out = {"categories": Bag(), "names": Bag(), "tooltips": Bag()}
    for f in files(ORIG + "gui/hotkeys/spec/*.json"):
        spec = load(f)
        for cat in spec.get("categories", {}).values():
            out["categories"].add("categories", cat["name"], f)
            if cat.get("desc"):
                out["tooltips"].add("tooltips", cat["desc"], f)
        for key in spec.get("mapped_hotkeys", {}).values():
            for hotkey in key.values():
                out["names"].add("names", hotkey["name"], f)
                if hotkey.get("desc"):
                    out["tooltips"].add("tooltips", hotkey["desc"], f)
    return {k: v.items for k, v in out.items()}


def collect_options():
    bag = Bag()
    collect_json(bag, ORIG + "gui/options/options.json", ["label", "tooltip"], "options")
    return bag.items


# --- Prüfung ----------------------------------------------------------------

PLACEHOLDER = re.compile(r"%\(\w+\)|%[sdf]\b|%hotkey:[\w.]+%|\[/?[a-z]+(?:=[^\]]*)?\]|\n|<[^>]+>")
ENGLISH = re.compile(r"\b(the|and|with|your|you|of|for|from|are|is|be|this|that|will|can|to|by|"
                     r"units?|structures?|soldiers?|buildings?|health|damage|rate|time|cost|each|"
                     r"attack|speed|range|resources?|training|technology|player|enemy|allies)\b", re.I)


def placeholders(text):
    # Zwei Geschichtstexte enthalten in den Daten "\\n" als zwei Zeichen; es steht für einen Umbruch.
    return sorted(PLACEHOLDER.findall(text.replace("\\n", "\n")))


def key_placeholders(key, source):
    """Bei XML-Texten mit Zeilenumbruch zählt der Umbruch nicht, wenn es die flache Fassung gibt."""
    found = placeholders(key)
    if "\n" in key and re.sub(r"\s+", " ", key) in source:
        found = [p for p in found if p != "\n"]
    return found


def compare(name, source, target, report):
    missing = [k for k in source if k not in target]
    extra = [k for k in target if k not in source]
    broken = [k for k in source if k in target and
              key_placeholders(k, source) != placeholders(target[k])]
    empty = [k for k in source if k in target and not target[k].strip()]
    same = [k for k in source if target.get(k) == k]
    english = [k for k in source if k in target and target[k] != k and
               len(ENGLISH.findall(target[k])) >= 2]
    print(f"{name}: {len(target)} Texte, {len(missing)} fehlen, {len(extra)} überzählig, "
          f"{len(broken)} Platzhalter falsch, {len(empty)} leer, {len(same)} unverändert, "
          f"{len(english)} englisch verdächtig")
    for title, keys, always in (("FEHLT", missing, True), ("ÜBERZÄHLIG", extra, True),
                                ("PLATZHALTER", broken, True), ("LEER", empty, True),
                                ("ENGLISCH?", english, True), ("GLEICH", same, False)):
        if always or report:
            for k in keys:
                print(f"   {title}: {k[:150]!r}" + (f" -> {target[k][:150]!r}"
                                                    if k in target and title != "GLEICH" else ""))
    return bool(missing or broken or empty)


def tip_source():
    """Alle Tipps des Originals."""
    out = []
    for category in load(ORIG + "gui/reference/tips/tipfiles.json"):
        for tip in category["files"]:
            name = tip["textFile"][:-4]
            lines = read(ORIG + "gui/reference/tips/texts/" + name + ".txt").split("\n")
            lines = [RENAMED_TIPS.get(l.strip(), l.strip()) for l in lines if l.strip()]
            out.append({"name": name, "category": category["name"], "image": tip["imageFiles"],
                        "en": {"title": lines[0], "text": lines[1:]}})
    return out


def check_tips(tips):
    errors = []
    source = tip_source()
    if [t["name"] for t in tips] != [t["name"] for t in source]:
        errors.append("Liste der Tipps stimmt nicht mit der Quelle überein")
    for want, have in zip(source, tips):
        for key, value in want.items():
            if have.get(key) != value:
                errors.append(f"{want['name']}: {key} weicht von der Quelle ab")
        german = have.get("de", {})
        if not german.get("title") or len(german.get("text", [])) != len(want["en"]["text"]):
            errors.append(f"{want['name']}: Titel oder Absätze fehlen")
    return len(tips), errors


def shape(node, path=""):
    """Aufbau eines Abschnitts: alles außer den Texten, dazu die Platzhalter jedes Textes."""
    if isinstance(node, list):
        return [shape(n, path) for n in node]
    if isinstance(node, dict):
        return {k: v if k == "type" else shape(v, k) for k, v in node.items()}
    return placeholders(node) if node.strip() else "LEER"


def check_manual(manual):
    errors = []
    known = set()
    for f in files(ORIG + "gui/hotkeys/spec/*.json"):
        for group in load(f).get("mapped_hotkeys", {}).values():
            known.update(group)
    text = json.dumps(manual)
    for name in sorted(set(re.findall(r"%hotkey:([\w.]+)%", text)) - known):
        errors.append(f"unbekannte Taste {name}")
    if len(manual["en"]) != len(manual["de"]):
        errors.append("ungleiche Zahl von Abschnitten")
    for en, de in zip(manual["en"], manual["de"]):
        if shape(en) != shape(de):
            errors.append(f"Abschnitt {en['title']!r} ist anders aufgebaut als {de['title']!r}")
    return len(manual["en"]), errors


def main():
    report = "--liste" in sys.argv
    bad = False
    data = collect_all()
    bad |= compare("data_de.json", data, load(TEXTS + "data_de.json"), report)
    tutorials = load(TEXTS + "tutorials.json")
    for name, source in collect_tutorials().items():
        bad |= compare("tutorials.json/" + name, source, tutorials.get(name, {}), report)
    hotkeys = load(TEXTS + "hotkeys_de.json")
    for part, source in collect_hotkeys().items():
        bad |= compare("hotkeys_de.json/" + part, source, hotkeys.get(part, {}), report)
    bad |= compare("options_de.json", collect_options(), load(TEXTS + "options_de.json"), report)
    for name, (count, errors) in (("tips.json", check_tips(load(TEXTS + "tips.json"))),
                                  ("manual.json", check_manual(load(TEXTS + "manual.json")))):
        print(f"{name}: {count} Einträge, {len(errors)} Fehler")
        for error in errors:
            print("   FEHLER: " + error)
        bad |= bool(errors)
    print("NICHT IN ORDNUNG" if bad else "ALLES IN ORDNUNG")
    return bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(1 if main() else 0)
