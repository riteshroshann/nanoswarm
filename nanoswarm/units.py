"""
Whose unit does a module use? A plan gives some numbers in one unit (8.5 degrees, 0.25) and the demo asks for another
(tenths of a degree, cents). A module keeps the unit of the plan if most of its numbers appear in the code as the plan
writes them. The modules come from the original plans, so that runs on `plans/plain` are counted on the same ones.

    python nanoswarm/units.py runs/claude-opus-5-6.jsonl runs/opus-told.jsonl
"""

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

from dialect import interval
from merge import read_plans
from swarm import read_files

NUMBER = re.compile(r"(?<![\w.])\d+(?:_\d+)*(?:\.\d+)?")


def numbers(text: str) -> set[float]:
    return {float(x.replace("_", "")) for x in NUMBER.findall(text)}


def flips() -> dict[tuple[str, str], set[float]]:
    """modules with decimal numbers in the text and a demo that asks for cents, grams or tenths, and those numbers"""
    out = {}
    for name in read_plans():
        for part in Path(f"plans/{name}.md").read_text(encoding="utf-8").split("\n## ")[1:]:
            text, demo = part.split("\ninterface:")[0], part.split("\ndemo:")[1]
            decimals = {float(x) for x in re.findall(r"(?<![\w.])\d+\.\d+", text)}
            if decimals and re.search("cents|grams|tenths", demo):
                out[name, part.split()[0]] = decimals
    return out


def kept(logs: list[str]) -> dict[str, dict[tuple[str, str], list[bool]]]:
    """for every arm and module: does each run keep the unit of the plan?"""
    out: dict[str, dict[tuple[str, str], list[bool]]] = defaultdict(lambda: defaultdict(list))
    wanted = flips()
    for log in logs:
        for line in Path(log).read_text(encoding="utf-8").splitlines():
            run = json.loads(line)
            if run["agents"] > 2 or run.get("pins"):
                continue
            arm, files = run.get("arm", "solo" if run["agents"] == 1 else "fork"), read_files(run["reply"])
            for (plan, module), decimals in wanted.items():
                if plan == run["plan"] and module in run["mine"] and module in files:
                    out[arm][plan, module].append(len(decimals & numbers(files[module])) > len(decimals) / 2)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("logs", nargs="+")
    for arm, modules in kept(ap.parse_args().logs).items():
        every = [x for runs in modules.values() for x in runs]
        plans = defaultdict(list)
        for (plan, _), runs in modules.items():
            plans[plan] += runs
        print(f"{arm:7s} {sum(every):4d} of {len(every):4d}, mean over {len(plans)} plans "
              f"{interval(np.array([np.mean(v) for v in plans.values()]))}")  # fmt: skip
        print("        " + ", ".join(f"{p} {m} {np.mean(v):.2f}" for (p, m), v in modules.items()))


if __name__ == "__main__":
    main()
