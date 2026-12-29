"""The list of all pieces that stand on the map, filled by the modules of this folder."""
import importlib
import os
import zlib
from dataclasses import dataclass, field

from kit import Work

WORKS, LOOKS = {}, {}
MODULES = ("samples", "hellenes", "greek_big", "rome", "ptolemies", "kushites", "carthaginians", "persians", "mauryas", "han", "celts", "germans", "iberians", "trees", "rocks", "fields", "eyecandy", "fungi", "monuments", "rubble", "seleucids", "gaps", "sites")


@dataclass
class Entry:
    make: object
    material: str = "works"
    rays: int = 14
    reach: float = 2.6
    crease: float = 42.0
    ground: bool = True
    more: dict = field(default_factory=dict)


def work(name, *arguments, material="works", cls=Work, seed=None, **more):
    """Marks a function(s, ...) that draws a piece. Its random numbers are the same in every level of detail only as far as it asks for the same."""
    options = {k: more.pop(k) for k in ("rays", "reach", "crease", "ground") if k in more}
    def keep(draw):
        def make(detail):
            s = cls(detail, seed if seed is not None else zlib.crc32(name.encode()) % 100000)
            draw(s, *arguments, **more)
            return s
        assert name not in WORKS, name
        WORKS[name] = Entry(make, material, **options)
        return draw
    return keep


def look(actor, *pieces, **options):
    """What an actor of the original is made of: names of pieces, or several looks as lists."""
    looks = pieces if pieces and isinstance(pieces[0], (list, dict)) else [list(pieces)]
    LOOKS[actor] = {"looks": looks, **options}


def load_all():
    here = os.path.dirname(os.path.abspath(__file__))
    for name in MODULES:
        if os.path.exists(os.path.join(here, name + ".py")):
            importlib.import_module(name)
