"""
Score the runs: does each model pass alone, do its programs fit each other, and do real blind teams do as badly?

    python nanoswarm/score.py runs/claude-opus-5-6.jsonl
    python nanoswarm/score.py runs/opus-rust.jsonl --lang rust
"""

import argparse
from collections import defaultdict
from pathlib import Path
from statistics import fmean

import numpy as np

from law import survival
from merge import Run, Sandbox, Team, check, draw, load, read_plans
from swarm import LANGS, split

WIDTHS = 2, 4, 8


def teams_of(plans: dict, runs: list[Run], draws: int, pinned: bool = False) -> dict[tuple, list[Team]]:
    """{(kind, plan, width): teams}, spliced from solo runs and replayed from blind forks on the same first split"""
    solo, fork = defaultdict(list), defaultdict(list)
    for r in runs:
        if bool(r.pins) == pinned:
            (solo[r.plan] if r.agents == 1 else fork[r.plan, r.agents, tuple(r.mine)]).append(r)
    teams = {}
    for name, plan in plans.items():
        for n in WIDTHS:
            shares = split(plan, n, 0)
            teams["splice", name, n] = draw(plan, [(s, solo[name]) for s in shares], draws)
            teams["fork", name, n] = draw(plan, [(s, fork[name, n, tuple(s)]) for s in shares], draws)
    return {k: v for k, v in teams.items() if v}


def mean(values: list[float]) -> str:
    """mean over plans with a 95 percent interval from resampling plans"""
    x = np.array(values)
    low, high = np.percentile(x[np.random.default_rng(0).integers(len(x), size=(10000, len(x)))].mean(1), [2.5, 97.5])
    return f"{x.mean():.3f} [{low:.3f}, {high:.3f}]"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--draws", type=int, default=200, help="merges per plan, width and kind")
    ap.add_argument("--lang", choices=LANGS, default="python")
    ap.add_argument("--pinned", action="store_true", help="score the runs that saw the interfaces, not the others")
    a = ap.parse_args()
    plans, sandbox = read_plans(), Sandbox(a.lang)
    for log in a.logs:
        runs = load(log, plans, sandbox)
        teams = teams_of(plans, runs, a.draws, a.pinned)
        check([t for ts in teams.values() for t in ts], sandbox)
        alive = {k: survival(ts) for k, ts in teams.items()}
        print(f"\n{Path(log).stem}")
        for kind, some in ("solo", [r for r in runs if r.agents == 1]), ("fork", [r for r in runs if r.agents > 1]):
            if some:
                known = {f for p in plans.values() for m in p.modules for f in (m, f"demo_{m}")}
                extra = sum(bool(set(r.files) - known) for r in some)
                demos = fmean(ok for r in some for ok in r.home.values())
                print(f"  {kind}: {len(some)} runs, demos right at home {demos:.3f}, runs with helper files {extra}")
        print(f"  {'plan':11s}" + "".join(f"   splice {n}      fork {n}  " for n in WIDTHS))
        for name in plans:
            cells = [alive.get((kind, name, n)) for n in WIDTHS for kind in ("splice", "fork")]
            print(f"  {name:11s}" + "".join(f"  {c[0]:.2f} ± {c[1]:.2f}" if c else "       -     " for c in cells))
        for n in WIDTHS:
            for kind in "splice", "fork":
                if some := [v[0] for (k, _, w), v in alive.items() if (k, w) == (kind, n)]:
                    print(f"  {kind} {n}: {mean(some)} over {len(some)} plans")
            both = [p for p in plans if ("splice", p, n) in alive and ("fork", p, n) in alive]
            if both:
                gap = [alive["splice", p, n][0] - alive["fork", p, n][0] for p in both]
                print(f"  splice minus fork {n}: {mean(gap)}, mean size of the miss {fmean(map(abs, gap)):.3f}")
        failed = [t.answers[m] for ts in teams.values() for t in ts for m, ok in t.passed.items() if not ok]
        if failed:
            print(f"  failed demos {len(failed)}, wrong without a crash {fmean(not f['err'] for f in failed):.3f}")


if __name__ == "__main__":
    main()
