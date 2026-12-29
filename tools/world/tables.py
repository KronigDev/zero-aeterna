"""Writes which pieces every actor of the original gets: recipes_works.json."""
import json
import os

from works import LOOKS, WORKS


def write(target):
    units, problems = {}, 0
    for actor, entry in LOOKS.items():
        looks = []
        for one in entry["looks"]:
            one = dict(one) if isinstance(one, dict) else {"pieces": list(one)}
            for p in one["pieces"]:
                name = p if isinstance(p, str) else p[0]
                if name not in WORKS:
                    print("PROBLEM", actor, "wants", name)
                    problems += 1
            looks.append({"main": "#d6d6d6", "second": "#d6d6d6", "third": "#d6d6d6", **one})
        units[actor] = {"skeleton": "", "stance": "", "scale": entry.get("scale", 1.0), "spread": entry.get("spread", 0.0), "free_turn": entry.get("free_turn", False), "far": entry.get("far", []), "looks": looks}
    with open(os.path.join(target, "recipes_works.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"units": units, "stances": {}}, f, separators=(",", ":"))
    print("RECIPES", len(units), "actors", problems, "problems")
