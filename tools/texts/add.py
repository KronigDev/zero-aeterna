"""Adds or replaces texts of the interface: python add.py < lines of "key | English | German" """
import json
import os
import sys

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../game/texts/interface.json")
texts = json.load(open(path, encoding="utf8"))
new = 0
for line in sys.stdin.buffer.read().decode("utf8").splitlines():
    if not line.strip():
        continue
    parts = [p.strip().replace("\\n", "\n") for p in line.split(" | ")]
    assert len(parts) == 3, line
    new += parts[0] not in texts
    texts[parts[0]] = parts[1:]
json.dump(texts, open(path, "w", encoding="utf8", newline="\n"), ensure_ascii=False, indent="\t")
print(new, "new,", len(texts), "texts")
