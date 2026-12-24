"""
The arithmetic of merges: error bars, interfaces, cuts and forecasts.

It was written for a bet that failed: that parts cut from solo programs behave like parts written by a real team. For
Opus they do not (see NOTEBOOK.md). The arithmetic holds for any set of runs, as long as they come from the same arm.
"""

import math
from collections import defaultdict
from itertools import combinations
from statistics import fmean

import numpy as np

from merge import Plan, Run, Team, draw

Edge = tuple[str, str]  # (the module that offers an interface, a module that uses it)


def survival(teams: list[Team]) -> tuple[float, float]:
    """
    Share of teams alive, and its standard error. Teams that share a run are not independent, so the error adds up how
    far each run pulls the mean, over every role it plays. It is blind to conventions that no run has shown yet.
    """
    mean, pull, size = fmean(t.alive for t in teams), defaultdict(float), {}
    for a in range(len(teams[0].shares)):
        given = defaultdict(list)
        for t in teams:
            given[id(t.shares[a][1])].append(t.alive)
        for run, alive in given.items():
            pull[run] += (fmean(alive) - mean) / len(given)
            size[run] = len(given)
    return mean, math.sqrt(sum(p * p * size[r] / max(size[r] - 1, 1) for r, p in pull.items()))


def edges(plan: Plan) -> list[Edge]:
    return [(p, q) for q in plan.modules for p in plan.uses[q]]


def crossed(plan: Plan, shares: list[list[str]]) -> list[Edge]:
    owner = {m: a for a, mine in enumerate(shares) for m in mine}
    return [(p, q) for p, q in edges(plan) if owner[p] != owner[q]]


def pairs(plan: Plan, runs: list[Run], cuts: int, draws: int) -> list[Team]:
    """two programs, mixed by a coin flip per module: the raw material for judging interfaces one by one"""
    rng = np.random.default_rng(0)
    teams = []
    for seed in range(cuts):
        first = [m for m in plan.modules if rng.random() < 0.5]
        rest = [m for m in plan.modules if m not in first]
        if first and rest:
            teams += draw(plan, [(first, runs), (rest, runs)], draws, seed)
    return teams


def fit(teams: list[Team], steps: int = 300) -> dict[Edge, float]:
    """
    How often does each interface hold when its two sides come from different programs?

    A module's own demo is judged only where the demos of everything it uses pass, so blame stays with its direct
    interfaces. If several of them are crossed, a failure is shared out by expectation maximization.
    """
    plan, holds = teams[0].plan, {}
    for user, uses in plan.uses.items():
        if not uses:
            continue
        seen, broke = [], []
        for t in teams:
            owner = {m: a for a, (mine, _) in enumerate(t.shares) for m in mine}
            cut = [owner[p] != owner[user] for p in uses]
            passed = t.passed
            if any(cut) and all(passed[p] for p in uses):
                seen.append(cut)
                broke.append(not passed[user])
        cut, bad = np.array(seen, float).reshape(-1, len(uses)), np.array(broke, float)
        b = np.full(len(uses), 0.5)
        for _ in range(steps if len(bad) else 0):
            some = 1 - np.prod(1 - b * cut, axis=1)  # chance that at least one crossed interface breaks
            blame = cut * b * (bad / np.maximum(some, 1e-12))[:, None]
            b = blame.sum(0) / np.maximum(cut.sum(0), 1e-12)
        holds |= {(p, user): float(1 - x) for p, x in zip(uses, b, strict=True)}
    return holds


def forecast(plan: Plan, holds: dict[Edge, float], shares: list[list[str]], pins: tuple[str, ...] = ()) -> float:
    """a merge is alive when every crossed interface holds; a pinned one always does"""
    return math.prod(holds[e] for e in crossed(plan, shares) if e[0] not in pins)


def cuts(plan: Plan, agents: int) -> list[list[list[str]]]:
    """every way to deal the modules out in equal shares"""

    def deal(left: tuple[str, ...]):
        if not left:
            yield []
            return
        for others in combinations(left[1:], len(plan.modules) // agents - 1):
            share = [left[0], *others]
            for rest in deal(tuple(m for m in left if m not in share)):
                yield [share, *rest]

    return list(deal(tuple(plan.modules)))


def crossing(agents: int, modules: int) -> float:
    """share of interfaces that an equal split puts between two agents: 4/7, 6/7 and 1 for 2, 4 and 8 of 8 modules"""
    return (modules - modules / agents) / (modules - 1)


def bracket(two: float, all_cut: float, agents: int, modules: int) -> tuple[float, float]:
    """
    Where survival with N agents lies if interfaces are independent and modules are dealt at random in equal shares,
    given survival with two agents and with every interface crossed. The mean log survival is proportional to the share
    of crossed interfaces, so a second agent already does 4/7 of the damage that eight agents do to eight modules.
    """
    return all_cut ** crossing(agents, modules), two ** (crossing(agents, modules) / crossing(2, modules))
