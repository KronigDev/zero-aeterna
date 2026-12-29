"""Takes the pictures that belong to the tips of the loading screen, in the game itself.

python tools/tips.py [names...]      without names all of them
Pictures that need a scene of their own get a map in .build/tips, made of the ground of another map and the figures listed here.
"""
import json, math, os, re, subprocess, sys
from collections import OrderedDict
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / ".build" / "tips"
OUT = ROOT / "game" / "art" / "ui" / "tips"
SIZE = (1200, 600)
SCENES = OrderedDict()


def scene(name, map, *steps, player=-1, hud=False, crop=None, wait=2.0, things=(), at=None, clear=0, settings=None, speed=None, light=None):
    SCENES[name] = dict(map=map, steps=steps, player=player, hud=hud, crop=crop, wait=wait, things=list(things), at=at, clear=clear, settings=settings or {}, speed=speed, light=light or {})


def see(name, map, kind, distance=80, tilt=30, turn=35, east=0, north=0, which=0, **more):
    scene(name, map, f"see:{kind},{distance},{tilt},{turn},{east},{north},{which}", **more)


exec((Path(__file__).parent / "tips_scenes.py").read_text("utf8"))


def staged(name, s):
    """Write the map of a scene that does not exist anywhere."""
    base = ROOT / "data" / "maps" / s["map"]
    text = base.with_suffix(".xml").read_text("utf8")
    x0, z0 = s["at"]

    def keep(m):
        kind = re.search(r"<Template>([^<]*)", m[0])[1]
        place = re.search(r'<Position x="([-\d.]+)" z="([-\d.]+)"', m[0])
        near = math.hypot(float(place[1]) - x0, float(place[2]) - z0) < s["clear"]
        owned = re.match(r"(units|structures|gaia/fauna|campaigns|other)", kind)
        return "" if near or owned else m[0]

    text = re.sub(r"\s*<Entity uid.*?</Entity>", keep, text, flags=re.S)
    made = []
    for i, (kind, player, x, z, angle) in enumerate(s["things"]):
        owner = "" if kind.startswith("actor|") else f"<Player>{player}</Player>"
        made.append(f'\n\t\t<Entity uid="{90000 + i}"><Template>{kind}</Template>{owner}<Position x="{x0 + x:.2f}" z="{z0 + z:.2f}"/><Orientation y="{angle:.3f}"/></Entity>')
    text = text.replace("</Entities>", "".join(made) + "\n\t</Entities>")
    settings = {"Name": name, "Description": "", "PlayerData": [{"Civ": c, "AI": ""} for c in s["settings"].pop("civs", ["athen", "pers"])], "RevealMap": True, "VictoryConditions": [], **s["settings"]}
    text = re.sub(r"<ScriptSettings>.*?</ScriptSettings>", lambda _: f"<ScriptSettings><![CDATA[{json.dumps(settings)}]]></ScriptSettings>", text, flags=re.S)
    for tag, value in s["light"].items():
        new = f'<{tag} angle="{value}"/>' if isinstance(value, float) else f'<{tag} r="{value[0]}" g="{value[1]}" b="{value[2]}"/>' if isinstance(value, tuple) else f"<{tag}>{value}</{tag}>"
        text = re.sub(rf"<{tag}[ >].*?(/>|</{tag}>)", new, text, count=1, flags=re.S)
    text = re.sub(r"\s*<Script>.*?</Script>", "", text, flags=re.S)
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / f"{name}.xml").write_text(text, "utf8", newline="\n")
    (RAW / f"{name}.pmp").write_bytes(base.with_suffix(".pmp").read_bytes())
    return f"../../.build/tips/{name}"


def shoot(map, player, names):
    steps = ["wait:1.5"]
    for name in names:
        s = SCENES[name]
        steps += [f"bare:{0 if s['hud'] else 1}", *s["steps"], f"wait:{s['wait']}", f"shot:{name}"]
    speed = SCENES[names[0]]["speed"]
    command = ["sh", "tools/shot.sh", (RAW / "raw").as_posix(), f"--map={map}", f"--player={player}", *([f"--speed={speed}"] if speed else []), "--do=" + ";".join(steps)]
    done = subprocess.run(command, cwd=ROOT, env={**os.environ, "LIMIT": str(60 + 12 * len(names)), "LINES_MAX": "300"}, capture_output=True, text=True, encoding="utf8", errors="replace")
    for line in (done.stdout + done.stderr).splitlines():
        if re.search(r"NOTHING|PROBLEM|SCRIPT ERROR|PRINT", line):
            print("  ", ", ".join(names)[:60], line)


def finish(name):
    raw = RAW / "raw" / f"{name}.png"
    if not raw.exists():
        print("MISSING", name)
        return
    picture = Image.open(raw).convert("RGB")
    w, h = picture.size
    x, y, wide = SCENES[name]["crop"] or (0.0, 0.5 - w / 4 / h, 1.0)          # left, top, width as shares of the screen
    box = (round(x * w), round(y * h), round((x + wide) * w), round(y * h + wide * w / 2))
    OUT.mkdir(parents=True, exist_ok=True)
    picture = picture.crop(box)
    if picture.width > SIZE[0]:
        picture = picture.resize(SIZE, Image.LANCZOS)
    picture.save(OUT / f"{name}.webp", quality=88, method=6)


def biomes():
    """The same random map in four parts of the world, side by side."""
    names = ["generic/temperate", "generic/savanna", "generic/arctic", "generic/sahara"]
    whole = Image.new("RGB", SIZE)
    for i, name in enumerate(names):
        settings = json.dumps({"Biome": name})
        command = ["sh", "tools/shot.sh", (RAW / "raw").as_posix(), "--map=random/mainland", "--random=2,192,3", f"--biome={name}", "--player=-1", f"--do=wait:2;bare:1;look:384,384,150,30,0;wait:2.5;shot:biome_{i}"]
        subprocess.run(command, cwd=ROOT, env={**os.environ, "LIMIT": "90"}, capture_output=True)
        picture = Image.open(RAW / "raw" / f"biome_{i}.png").convert("RGB")
        w, h = picture.size
        wide = SIZE[0] // 4
        part = picture.resize((round(w * SIZE[1] / h), SIZE[1]), Image.LANCZOS)
        left = part.width // 2 - wide // 2
        whole.paste(part.crop((left, 0, left + wide, SIZE[1])), (i * wide, 0))
    whole.save(OUT / "biomes.webp", quality=88, method=6)


if __name__ == "__main__":
    wanted = [n for n in SCENES if not sys.argv[1:] or n in sys.argv[1:]]
    groups = OrderedDict()
    for name in wanted:
        s = SCENES[name]
        (RAW / "raw" / f"{name}.png").unlink(missing_ok=True)
        map = staged(name, s) if s["at"] else s["map"]
        groups.setdefault((map, s["player"], s["speed"]), []).append(name)
    for (map, player, _), names in groups.items():
        shoot(map, player, names)
    for name in wanted:
        finish(name)
    if not sys.argv[1:] or "biomes" in sys.argv[1:]:
        biomes()
    print(len(wanted), "pictures")
