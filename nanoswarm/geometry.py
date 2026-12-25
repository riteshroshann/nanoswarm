"""
The geometry of conventions. Every first half is merged with every second half, which gives one matrix of zeros and
ones per plan. Everything here is read off that matrix; nobody has to look at the code to see what the authors chose.

    python nanoswarm/geometry.py opus=runs/claude-opus-5-6.jsonl opus=runs/opus-told.jsonl opus=runs/opus-part.jsonl

A group is a name and an arm, such as `opus solo`.

dialects    If a fits c and d, and b fits c, does b fit d? Always, if every half speaks one of several dialects and
            halves fit exactly when they speak the same one. Compared with matrices that are shuffled inside each pair
            of groups and keep all row and column sums. In `strict`, a and b have different public interfaces, and so
            have c and d.
ends        how the failed merges end: stopped by the compiler, crashed, or silently wrong
fit         how often a half of one group fits a half of another, mean of both directions
distance    how far mixed teams fall short of the mean of the two pure kinds. With x and y the changes in how often the
            first and the second authors choose each convention, and C the matrix of what fits, this is x'Cy / 2. It is
            zero if only one side moves. It is positive if both move alike, also if both only spread out or concentrate.
below       how far mixed teams fall short of the worse of the two pure kinds. If one group is the other mixed with an
            even choice between all dialects, this is never positive, so a positive value means other conventions.
p           permutation tests: if the group does not matter, its labels can be dealt again, on both sides or on one side
            only. With 20,000 deals p cannot go below 0.00005.
            Solo programs give either a first or a second half here, never both, so that all halves are independent.
"""

import argparse
import re
from collections import defaultdict
from collections.abc import Callable, Iterable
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
    faces: tuple[np.ndarray, np.ndarray]  # equal numbers for halves with equal public interfaces, on each side

    @property
    def fits(self) -> np.ndarray:
        return (self.ends == "works").astype(float)

    def between(self, x: str, y: str) -> np.ndarray:
        """how every merge of a first half from x and a second half from y ended"""
        cells = np.ix_(self.left == x, self.right == y)
        return self.ends[cells][~self.same[cells]]

    def fit(self, x: str, y: str) -> float:
        return float((self.between(x, y) == "works").mean())


def face(run: Run, mine: list[str]) -> str:
    """the names and arguments that other modules can see"""
    lines = [(m, x) for m in mine for x in re.findall(r"^\s*(?:pub fn|def|class) .*", run.files[m], re.MULTILINE)]
    return repr(sorted((m, x.strip()) for m, x in lines if not x.split()[1].startswith("_")))


def tables(
    logs: list[str], plans: dict[str, Plan], sandbox: Sandbox, arms: list[str], cut: int = 0
) -> dict[str, Table]:
    """one table per plan; cut is the number of the random split"""
    runs: dict[str, list[tuple[str, Run]]] = defaultdict(list)
    for log in logs:
        name, _, path = log.rpartition("=")
        for r in load(path, plans, sandbox):
            if r.agents <= 2 and not r.pins and r.arm in arms:
                runs[r.plan].append((f"{name} {r.arm}".strip(), r))
    out, teams = {}, []
    for p, plan in plans.items():
        one, two = split(plan, 2, cut)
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
            (
                np.unique([face(r, split(plans[p], 2, cut)[0]) for _, r in left], return_inverse=True)[1],
                np.unique([face(r, split(plans[p], 2, cut)[1]) for _, r in right], return_inverse=True)[1],
            ),
        )
        for p, (grid, left, right) in out.items()
    }


def closes(fits: np.ndarray, rows: np.ndarray | None = None, cols: np.ndarray | None = None) -> float:
    """
    Of all a, b, c, d where a fits c and d and b fits c, the share where b fits d. Rows and cols are labels; if they are
    given, a and b must differ in theirs, and c and d in theirs.
    """
    apart = [
        np.not_equal.outer(x, x).astype(float)
        for x in (np.arange(n) if x is None else x for x, n in zip((rows, cols), fits.shape, strict=True))
    ]
    three = "ab,cd,ac,ad,bc"
    paths = np.einsum(f"{three}->", *apart, fits, fits, fits, optimize=True)
    closed = np.einsum(f"{three},bd->", *apart, fits, fits, fits, fits, optimize=True)
    return float(closed / paths) if paths else float("nan")


def shuffled(table: Table, rng: np.random.Generator) -> np.ndarray:
    """another matrix with the same row and column sums inside every pair of groups"""
    m = table.fits
    for x in np.unique(table.left):
        for y in np.unique(table.right):
            rows, cols = np.flatnonzero(table.left == x), np.flatnonzero(table.right == y)
            for i, j, k, n in zip(*(rng.choice(side, DEALS) for side in (rows, rows, cols, cols)), strict=True):
                if m[i, k] == m[j, n] != m[i, n] == m[j, k]:
                    m[[i, i, j, j], [k, n, k, n]] = m[[i, i, j, j], [n, k, n, k]]
    return m


def deal(table: Table, x: str, y: str, rng: np.random.Generator) -> np.ndarray:
    """
    Twice the distance on independent halves, then what it becomes when the labels are dealt again. One row each for
    labels dealt again on both sides, on the first side and on the second side.
    """
    rows, cols, a, b = [], [], [], []
    for g, sign in ((x, -1), (y, 1)):
        left, right = np.flatnonzero(table.left == g), np.flatnonzero(table.right == g)
        same = table.same[np.ix_(left, right)]
        if same.any():  # half of the runs give a first half, starting with those that have no usable second half
            keep = np.argsort(same.any(1), kind="stable")[: len(left) // 2]
            left, right = left[keep], right[~same[keep].any(0)]
        rows += [*left]
        cols += [*right]
        a += [sign / len(left)] * len(left)
        b += [sign / len(right)] * len(right)
    cells = np.ix_(rows, cols)
    assert not table.same[cells].any()
    fits, one, two = table.fits[cells], np.array(a), np.array(b)
    ones, twos = (rng.permuted(np.tile(v, (DEALS, 1)), axis=1) for v in (one, two))
    seen = one @ fits @ two
    dealt = np.einsum("ij,ij->i", ones @ fits, twos), ones @ fits @ two, twos @ fits.T @ one
    return np.array([[seen, *d] for d in dealt])


def chance(every: Iterable[Table], x: str, y: str, rng: np.random.Generator) -> list[float]:
    """exact p over all plans together: both sides, first side only, second side only"""
    total = sum((deal(t, x, y, rng) for t in every), np.zeros((3, 1 + DEALS)))
    return [float((row >= row[0] - 1e-9).mean()) for row in total]


def dialects(every: list[Table], rng: np.random.Generator) -> dict[str, np.ndarray]:
    """how often rectangles close, per plan, for the real matrices and for shuffled ones"""
    mixed = [shuffled(t, rng) for t in every]
    out = {
        "closes": np.array([closes(t.fits) for t in every]),
        "shuffled": np.array([closes(m) for m in mixed]),
        "strict": np.array([closes(t.fits, *t.faces) for t in every]),
        "strict, shuffled": np.array([closes(m, *t.faces) for t, m in zip(every, mixed, strict=True)]),
    }
    for real, mix in (("closes", "shuffled"), ("strict", "strict, shuffled")):
        seen = ~np.isnan(out[real]) & ~np.isnan(out[mix])  # a matrix without three working corners says nothing
        out |= {k: out[k][seen] for k in (real, mix)}
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--arms", nargs="+", default=["solo", "fork", "told", "part"])
    ap.add_argument("--plans", default="plans")
    ap.add_argument("--lang", choices=LANGS, default="python")
    ap.add_argument("--cut", type=int, default=0, help="which random split of the plans")
    a = ap.parse_args()
    rng = np.random.default_rng(0)
    every = tables(a.logs, read_plans(a.plans), Sandbox(a.lang), a.arms, a.cut)
    groups = list(dict.fromkeys(g for t in every.values() for g in t.left))
    every = {p: t for p, t in every.items() if all(g in t.left and g in t.right for g in groups)}
    print(f"{len(every)} plans, {sum(t.fits.size for t in every.values())} merges")

    hard = [t for t in every.values() if t.fits.mean() < 0.95 and not np.isnan(closes(t.fits))]
    print(f"\ndialects, on the {len(hard)} plans where fit is below 0.95")
    for name, value in dialects(hard, rng).items():
        print(f"  {name:16s} {interval(value)} over {len(value)} plans")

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

    print("\ndistance, below, p (both sides, first, second), and how much more the second group fits itself")
    for x, y in combinations(groups, 2):
        p = " ".join(f"{v:.5f}" for v in chance(every.values(), x, y, rng))
        gap = (fit[x, x] + fit[y, y]) / 2 - fit[x, y]
        below = np.minimum(fit[x, x], fit[y, y]) - fit[x, y]
        print(f"  {x:12s} {y:12s} {interval(gap)}  {interval(below)}  p {p}  {interval(fit[y, y] - fit[x, x])}")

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
