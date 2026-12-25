"""
What breaks a merge? Every demo that stops or prints a wrong answer names one cause. A merge can have several.

name        it uses a function, class or constant that the other half calls something else
arguments   it passes other arguments than the function takes
shape       it gets something that it cannot use, such as a tuple where it expects a number
value       it runs to the end and prints a wrong answer

    python nanoswarm/causes.py runs/claude-opus-5-6.jsonl --arms solo fork
"""

import argparse
import re
from collections import Counter

from dialect import halves
from merge import Sandbox, Team, check, load, read_plans, works


def causes(team: Team) -> set[str]:
    found = set()
    for module, answer in team.answers.items():
        error = answer["err"]
        if works(team.plan, module, answer):
            continue
        if not error:
            found.add("value")
        elif re.search(r"cannot import name|module '\w+' has no attribute", error):
            found.add("name")
        elif re.search(r"TypeError: .*argument", error):
            found.add("arguments")
        else:
            found.add("shape")
    return found


def broken(logs: list[str], x: str, y: str, sandbox: Sandbox) -> list[set[str]]:
    """the causes of every failed merge between a half from arm x and a half from arm y, in both directions"""
    plans = read_plans()
    runs = [r for log in logs for r in load(log, plans, sandbox) if r.agents <= 2 and not r.pins]
    teams = []
    for name, plan in plans.items():
        one, two = ([r for r in runs if (r.plan, r.arm) == (name, arm)] for arm in (x, y))
        teams += halves(plan, one, two) + (halves(plan, two, one) if x != y else [])
    return [causes(t) for t in check(teams, sandbox) if not t.alive]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--arms", nargs=2, default=["solo", "fork"])
    a = ap.parse_args()
    x, y = a.arms
    dead = broken(a.logs, x, y, Sandbox())
    print(f"{len(dead)} failed merges")
    for cause, n in Counter(c for found in dead for c in found).most_common():
        print(f"  {cause:10s} {n / len(dead):.2f}, alone {sum(found == {cause} for found in dead) / len(dead):.2f}")


if __name__ == "__main__":
    main()
