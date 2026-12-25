"""
Do two ways of asking the same model lead to code that fits together? Every half from one group of runs is merged with
every half from another, in both directions.

    python nanoswarm/dialect.py runs/claude-opus-5-6.jsonl runs/opus-told.jsonl runs/opus-part.jsonl

A group is an arm (solo, fork, told, part). A log given as `again=FILE` gets its name put in front of its arms.
"""

import argparse
from collections import defaultdict
from itertools import combinations_with_replacement
from statistics import fmean

import numpy as np

from merge import Run, Sandbox, Team, check, load, read_plans
from swarm import LANGS, Plan, split


def halves(plan: Plan, left: list[Run], right: list[Run]) -> list[Team]:
    """every way to take the first half from one group and the second half from the other, never from the same run"""
    one, two = split(plan, 2, 0)

    def fit(runs: list[Run], mine: list[str]) -> list[Run]:
        return [r for r in runs if set(mine) <= set(r.mine) and all(r.home[m] for m in mine)]

    return [Team(plan, [(one, a), (two, b)]) for a in fit(left, one) for b in fit(right, two) if a is not b]


def interval(values: np.ndarray) -> str:
    """mean over plans, and 95 percent of the means when plans are drawn again"""
    again = values[np.random.default_rng(0).integers(len(values), size=(10000, len(values)))].mean(1)
    low, high = np.percentile(again, [2.5, 97.5])
    return f"{values.mean():.3f} [{low:.3f}, {high:.3f}]"


Groups = dict[str, dict[str, list[Run]]]


def fits(logs: list[str], plans: dict[str, Plan], sandbox: Sandbox) -> tuple[Groups, dict[tuple[str, str, str], float]]:
    """the groups found in some logs, and {(group, group, plan): survival} averaged over both directions"""
    groups: Groups = defaultdict(lambda: defaultdict(list))
    for log in logs:
        name, _, path = log.rpartition("=")
        for r in load(path, plans, sandbox):
            if r.agents <= 2 and not r.pins:
                groups[f"{name} {r.arm}".strip()][r.plan].append(r)
    teams = {}
    for x, y in combinations_with_replacement(groups, 2):
        for p, plan in plans.items():
            both = [halves(plan, groups[x][p], groups[y][p])] + ([halves(plan, groups[y][p], groups[x][p])] * (x != y))
            teams[x, y, p] = both
    check([t for both in teams.values() for ts in both for t in ts], sandbox)
    return groups, {k: fmean(fmean(t.alive for t in ts) for ts in both) for k, both in teams.items() if all(both)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--lang", choices=LANGS, default="python")
    a = ap.parse_args()
    plans = read_plans()
    groups, alive = fits(a.logs, plans, Sandbox(a.lang))
    for name, runs in groups.items():
        demos = [ok for rs in runs.values() for r in rs for ok in r.home.values()]
        print(f"{name:12s} {sum(map(len, runs.values())):4d} runs, demos right at home {fmean(demos):.3f}")

    print("\nsurvival of two halves, mean over plans")
    for x, y in combinations_with_replacement(groups, 2):
        rows = np.array([alive[x, y, p] for p in plans if (x, y, p) in alive])
        print(f"  {x:12s} with {y:12s} {interval(rows)} over {len(rows)} plans")
    print("\nby plan" + "".join(f"{x + '/' + y:>14s}" for x, y in combinations_with_replacement(groups, 2)))
    for p in plans:
        cells = [alive.get((x, y, p)) for x, y in combinations_with_replacement(groups, 2)]
        print(f"{p:11s}" + "".join(f"{'-' if c is None else format(c, '.2f'):>14s}" for c in cells))


if __name__ == "__main__":
    main()
