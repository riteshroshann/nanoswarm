"""
Can agents meet without talking? Each one writes m versions of both halves alone, merges them with each other, and
hands in one version of its own half. Two agents never share a version. Drawn from finished runs; no model is called.

    python nanoswarm/rehearse.py claude-opus-5-6=runs/claude-opus-5-6.jsonl

first   hand in any version
reply   the version that fits most of my own versions of the other half
pair    among my pairs that fit, the one whose two halves fit the most versions; hand in my side of it
search  both hand in all m versions, and whoever merges tries the pairs until one works
"""

import argparse

import numpy as np

from dialect import interval
from geometry import tables
from merge import Sandbox, read_plans
from swarm import LANGS

DRAWS = 3000
RULES = ("first", "reply", "pair", "search")


def choose(fits: np.ndarray, side: int, rule: str, rng: np.random.Generator) -> int:
    """which of my versions of half `side` to hand in, given which of my first halves fit which of my second halves"""
    rows, cols = fits.sum(1), fits.sum(0)
    if rule == "first":
        return 0
    if rule == "reply":
        score = (rows, cols)[side]
        return int(rng.choice(np.flatnonzero(score == score.max())))
    score = fits * rows[:, None] * cols
    best = rng.choice(np.flatnonzero(score == score.max()))
    return int(np.unravel_index(best, score.shape)[side])


def meet(fits: np.ndarray, m: int, rule: str, rng: np.random.Generator) -> float:
    """how often two agents who rehearse on their own hand in halves that fit"""
    won = 0.0
    for _ in range(DRAWS):
        left, right = (rng.permutation(n)[: 2 * m].reshape(2, m) for n in fits.shape)
        if rule == "search":
            won += float(fits[np.ix_(left[0], right[1])].any())
            continue
        i, j = (choose(fits[np.ix_(left[a], right[a])], a, rule, rng) for a in (0, 1))
        won += float(fits[left[0, i], right[1, j]])
    return won / DRAWS


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--arm", default="fork")
    ap.add_argument("--versions", type=int, default=4)
    ap.add_argument("--lang", choices=LANGS, default="python")
    a = ap.parse_args()
    rng = np.random.default_rng(0)
    every = tables(a.logs, read_plans(), Sandbox(a.lang), [a.arm])
    got = {r: np.array([meet(t.fits, a.versions, r, rng) for t in every.values()]) for r in RULES}
    for rule, values in got.items():
        print(f"{rule:6s} {interval(values)}  gain {interval(values - got['first'])}")
    print(f"pair over reply {interval(got['pair'] - got['reply'])}\n")
    for i, p in enumerate(every):
        print(f"{p:11s}" + "".join(f"{got[r][i]:7.2f}" for r in RULES))


if __name__ == "__main__":
    main()
