"""
Whose words does a module use for its functions? A public function takes its name from the plan if every word of the
name occurs, up to its ending, in the sentences about that module. The demo line does not count, and names that the plan
gives in backticks are left out. The share is a mean over functions, then modules, then plans.

    python nanoswarm/names.py runs/claude-opus-5-6.jsonl
    python nanoswarm/names.py runs/opus-bare.jsonl --arms solo-bare fork-bare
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

ENDINGS = ("ings", "ing", "ied", "ies", "ed", "es", "s", "e")
FUNCTION = re.compile(r"^(?:pub fn|def) ([a-z]\w*)", re.MULTILINE)


def stem(word: str) -> str:
    end = next((e for e in ENDINGS if word.endswith(e) and len(word) - len(e) >= 2), "")
    return word.removesuffix(end)


def sentences() -> dict[tuple[str, str], tuple[set[str], set[str]]]:
    """for every module the stems in its sentences, and the names that the plan gives away"""
    out = {}
    for name, plan in read_plans().items():
        for part in plan.text.split("\n## ")[1:]:
            text = part.split("\ninterface:")[0]
            stems = {stem(w) for w in re.findall(r"[a-z]+", text.lower())}
            out[name, part.split()[0]] = stems, set(re.findall(r"`(\w+)`", text))
    return out


def borrowed(logs: list[str]) -> dict[str, dict[str, float]]:
    """{arm: {plan: share of names made of the words of the plan}}, on modules that every arm has functions for"""
    seen: dict[str, dict[tuple[str, str], list[bool]]] = defaultdict(lambda: defaultdict(list))
    plan = sentences()
    for log in logs:
        for line in Path(log).read_text(encoding="utf-8").splitlines():
            run = json.loads(line)
            if run["agents"] > 2 or run.get("pins"):
                continue
            arm, files = run.get("arm", "solo" if run["agents"] == 1 else "fork"), read_files(run["reply"])
            for module in run["mine"]:
                stems, given = plan[run["plan"], module]
                for name in FUNCTION.findall(files.get(module, "")):
                    if name not in given:
                        seen[arm][run["plan"], module].append({stem(w) for w in name.split("_") if w} <= stems)
    shared = set.intersection(*(set(modules) for modules in seen.values()))
    return {
        arm: {
            p: float(np.mean([np.mean(modules[k]) for k in sorted(shared) if k[0] == p]))
            for p in sorted({p for p, _ in shared})
        }
        for arm, modules in seen.items()
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--arms", nargs=2, default=["solo", "fork"])
    a = ap.parse_args()
    got = borrowed(a.logs)
    x, y = (np.array(list(got[arm].values())) for arm in a.arms)
    print(f"{a.arms[0]} {interval(x)}  {a.arms[1]} {interval(y)}  difference {interval(y - x)}")
    print(f"higher on {(y > x + 1e-9).sum()} plans, lower on {(y < x - 1e-9).sum()}, of {len(x)}")


if __name__ == "__main__":
    main()
