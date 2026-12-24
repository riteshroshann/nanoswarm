"""
The geometry of conventions. Every first half is merged with every second half, which gives one matrix of zeros and
ones per plan. Everything here is read off that matrix; nobody has to look at the code to see what the authors chose.

    python geometry.py opus=runs/claude-opus-5-6.jsonl opus=runs/opus-told.jsonl opus=runs/opus-part.jsonl

A group is a name and an arm, such as `opus solo`.

dialects    If a fits c and d, and b fits c, does b fit d? Always, if every half speaks one of several dialects and
            halves fit exactly when they speak the same one. Compared with matrices that have the same row and column
            sums but are otherwise shuffled.
ends        how the failed merges end: stopped by the compiler, crashed, or silently wrong
fit         how often a half of one group fits a half of another, mean of both directions
distance    how far mixed teams fall short of the mean of the two pure kinds. With x and y the changes in how often the
            first and the second authors choose each convention, and C the matrix of what fits, this is x'Cy / 2. The
            two authors write different modules, so it is positive only if both move the same way.
p           exact test: if the group does not matter, its labels can be dealt again. Solo programs give either a first
            or a second half here, never both, so that all halves are independent.
"""

import argparse
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from itertools import combinations

import numpy as np

from dialect import interval
from merge import Run, Sandbox, Team, check, load, read_plans
from swarm import LANGS, Plan, split

DEALS = 20000


@dataclass
class Table:
    """who fits whom on one plan"""

    ends: np.ndarray  # works, compile, crash or silent
    left: np.ndarray  # the group of each row
    right: np.ndarray
    same: np.ndarray  # both halves come from one run

    @property
    def fits(self) -> np.ndarray:
        return (self.ends == "works").astype(float)

    def between(self, x: str, y: str) -> np.ndarray:
        """how every merge of a first half from x and a second half from y ended"""
        cells = np.ix_(self.left == x, self.right == y)
        return self.ends[cells][~self.same[cells]]

    def fit(self, x: str, y: str) -> float:
        return float((self.between(x, y) == "works").mean())


def tables(logs: list[str], plans: dict[str, Plan], sandbox: Sandbox, arms: list[str]) -> dict[str, Table]:
    runs: dict[str, list[tuple[str, Run]]] = defaultdict(list)
    for log in logs:
        name, _, path = log.rpartition("=")
        for r in load(path, plans, sandbox):
            if r.agents <= 2 and not r.pins and r.arm in arms:
                runs[r.plan].append((f"{name} {r.arm}".strip(), r))
    out, teams = {}, []
    for p, plan in plans.items():
        one, two = split(plan, 2, 0)
        left, right = (
            [(g, r) for g, r in runs[p] if set(m) <= set(r.mine) and all(r.home[x] for x in m)] for m in (one, two)
        )
        grid = [[Team(plan, [(one, a), (two, b)]) for _, b in right] for _, a in left]
        teams += [t for row in grid for t in row]
        out[p] = grid, left, right
    check(teams, sandbox)
    return {
        p: Table(
            np.array([[t.end for t in row] for row in grid]),
            np.array([g for g, _ in left]),
            np.array([g for g, _ in right]),
            np.array([[a is b for _, b in right] for _, a in left]),
        )
        for p, (grid, left, right) in out.items()
    }


def closes(fits: np.ndarray) -> float:
    """of all a, b, c, d where a fits c and d and b fits c, the share where b fits d"""
    both = fits @ fits.T
    np.fill_diagonal(both, 0)
    paths = (both * (fits.sum(1)[:, None] - 1)).sum()
    return float((both * (both - 1)).sum() / paths) if paths else float("nan")


def shuffled(fits: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """another matrix with the same row and column sums"""
    m = fits.copy()
    for i, j, k, n in zip(*(rng.integers(m.shape[axis], size=DEALS) for axis in (0, 0, 1, 1)), strict=True):
        if m[i, k] == m[j, n] != m[i, n] == m[j, k]:
            m[[i, i, j, j], [k, n, k, n]] = m[[i, i, j, j], [n, k, n, k]]
    return m


def deal(table: Table, x: str, y: str, rng: np.random.Generator) -> tuple[float, np.ndarray]:
    """twice the distance on independent halves, and what it becomes when the labels are dealt again"""

    def side(groups: np.ndarray, first: bool) -> tuple[np.ndarray, np.ndarray]:
        picks, signs = [], []
        for g, sign in ((x, -1), (y, 1)):
            mine = np.flatnonzero(groups == g)
            mine = mine[: len(mine) // 2] if first and g in shared else mine[len(mine) // 2 :] if g in shared else mine
            picks.append(mine)
            signs.append(np.full(len(mine), sign / len(mine)))
        return np.concatenate(picks), np.concatenate(signs)

    shared = {g for g in (x, y) if table.same[np.ix_(table.left == g, table.right == g)].any()}
    (rows, a), (cols, b) = side(table.left, True), side(table.right, False)
    cells = np.ix_(rows, cols)
    assert not table.same[cells].any()
    deals = [rng.permuted(np.tile(v, (DEALS, 1)), axis=1) for v in (a, b)]
    return float(a @ table.fits[cells] @ b), np.einsum("ij,ij->i", deals[0] @ table.fits[cells], deals[1])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--arms", nargs="+", default=["solo", "fork", "told", "part"])
    ap.add_argument("--lang", choices=LANGS, default="python")
    a = ap.parse_args()
    rng = np.random.default_rng(0)
    every = tables(a.logs, read_plans(), Sandbox(a.lang), a.arms)
    groups = list(dict.fromkeys(g for t in every.values() for g in t.left))
    every = {p: t for p, t in every.items() if all(g in t.left and g in t.right for g in groups)}
    print(f"{len(every)} plans, {sum(t.fits.size for t in every.values())} merges")

    open_ones = [t.fits for t in every.values() if t.fits.mean() < 0.95 and not np.isnan(closes(t.fits))]
    print(f"\ndialects, on the {len(open_ones)} plans where fit is below 0.95")
    print(f"  closes   {interval(np.array([closes(m) for m in open_ones]))}")
    print(f"  shuffled {interval(np.array([closes(shuffled(m, rng)) for m in open_ones]))}")

    def over(value: Callable[[Table], float]) -> np.ndarray:
        return np.array([value(t) for t in every.values()])

    fit = {(x, y): over(lambda t, x=x, y=y: (t.fit(x, y) + t.fit(y, x)) / 2) for x in groups for y in groups}
    print("\nfit")
    for i, x in enumerate(groups):
        for y in groups[i:]:
            print(f"  {x:12s} {y:12s} {interval(fit[x, y])}")
    print("\nfailed merges, all plans together: stopped by the compiler, crashed, silently wrong")
    for i, x in enumerate(groups):
        for y in groups[i:]:
            both = {(x, y), (y, x)}
            ends = np.concatenate([t.between(*pair) for t in every.values() for pair in both])
            count = [int((ends == end).sum()) for end in ("compile", "crash", "silent")]
            print(f"  {x:12s} {y:12s} {sum(count):5d} of {len(ends):5d}: " + " ".join(f"{c:5d}" for c in count))

    print("\ndistance, and how much more often the second group fits itself than the first does")
    for x, y in combinations(groups, 2):
        seen, dealt = map(sum, zip(*(deal(t, x, y, rng) for t in every.values()), strict=True))
        p = (1 + np.sum(dealt >= seen - 1e-9)) / (1 + DEALS)
        gap = (fit[x, x] + fit[y, y]) / 2 - fit[x, y]
        print(f"  {x:12s} {y:12s} {interval(gap)}  p {p:.5f}  itself {interval(fit[y, y] - fit[x, x])}")

    names = list(dict.fromkeys(g.rpartition(" ")[0] for g in groups))
    if len(names) == 2 and {"solo", "fork"} <= set(a.arms):
        m, n = names
        far = {k: (fit[k[0], k[0]] + fit[k[1], k[1]]) / 2 - fit[k] for k in fit}
        prompt = (far[f"{m} solo", f"{m} fork"] + far[f"{n} solo", f"{n} fork"]) / 2
        model = (far[f"{m} solo", f"{n} solo"] + far[f"{m} fork", f"{n} fork"]) / 2
        print(f"\nchange the prompt, keep the model  {interval(prompt)}")
        print(f"change the model, keep the prompt  {interval(model)}")
        print(f"difference                         {interval(prompt - model)}")
        met = fit[f"{m} fork", f"{n} fork"] - fit[f"{m} solo", f"{n} solo"]
        print(f"fit of the two models, in a team minus alone  {interval(met)}")


if __name__ == "__main__":
    main()
