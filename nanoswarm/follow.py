"""
What does code take over from its test, the words or the value? The demos in `plans/turned` differ from the original
ones in ten nouns that the plan does not use, and in four units. For every arm: how many modules define a name with the
noun of the demo, and how many write their numbers down in the unit of the demo.

    python nanoswarm/follow.py runs/claude-opus-5-6.jsonl  # the original demos, for comparison
    python nanoswarm/follow.py runs/opus-turned.jsonl
"""

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

from swarm import read_files
from units import numbers

WORDS = {  # the noun of the original demo, and the one of the changed demo
    ("shop", "pricing"): ("subtotal", "gross"),
    ("shop", "offers"): ("discount", "rebate"),
    ("shop", "taxes"): ("tax", "levy"),
    ("shop", "inventory"): ("left", "stock"),
    ("chess", "awards"): ("prize", "payout"),
    ("genome", "freezer"): ("dna", "sequence"),
    ("playlist", "discography"): ("length", "duration"),
    ("playlist", "opinions"): ("average", "mean"),
    ("dungeon", "bestiary"): ("health", "hit_points|hp"),
    ("election", "roster"): ("party", "faction"),
}
UNITS = {  # the numbers of the plan, and the same in the unit of the changed demo
    ("trains", "walkways"): ({3, 8, 5, 4}, {180, 480, 300, 240}),
    ("trains", "railcards"): ({25, 40}, {0.25, 0.4}),
    ("garage", "membership"): ({25, 50}, {0.25, 0.5}),
    ("robot", "dustiness"): ({5, 2}, {5000, 2000}),
}


def takes(source: str, part: tuple[str, str]) -> tuple[bool, bool]:
    """does a module use the noun or unit of the original demo, and does it use the one of the changed demo?"""
    if part in WORDS:
        names = " ".join(re.findall(r"^(?:def|class) (\w+)", source, re.M)).lower()
        old, new = (bool(re.search(word, names)) for word in WORDS[part])
    else:
        old, new = (want <= numbers(source) for want in UNITS[part])
    return old, new


def follow(logs: list[str]) -> dict[str, dict[tuple[str, str], list[tuple[bool, bool]]]]:
    out: dict[str, dict[tuple[str, str], list[tuple[bool, bool]]]] = defaultdict(lambda: defaultdict(list))
    for log in logs:
        for line in Path(log).read_text(encoding="utf-8").splitlines():
            run = json.loads(line)
            if run["agents"] > 2 or run.get("pins"):
                continue
            arm, files = run.get("arm", "solo" if run["agents"] == 1 else "fork"), read_files(run["reply"])
            for part in [*WORDS, *UNITS]:
                if part[0] == run["plan"] and part[1] in run["mine"] and part[1] in files:
                    out[arm][part].append(takes(files[part[1]], part))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("logs", nargs="+")
    for arm, modules in follow(ap.parse_args().logs).items():
        for title, parts in (("nouns", WORDS), ("units", UNITS)):
            found = {p: modules[p] for p in parts if p in modules}
            every = [x for runs in found.values() for x in runs]
            old, new = (sum(x[i] for x in every) for i in (0, 1))
            print(f"{arm:9s} {title}: {old:3d} original, {new:3d} changed, of {len(every)}")
            print("    " + ", ".join(f"{p} {m} {sum(x[1] for x in v)}/{len(v)}" for (p, m), v in found.items()))


if __name__ == "__main__":
    main()
