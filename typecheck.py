"""
Does a type checker see a broken merge before anything runs?

    python typecheck.py runs/claude-opus-5-6.jsonl

Real blind teams are merged and run. Then basedpyright reads the same files without running them.
"""

import argparse
import json
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path

import numpy as np

from merge import Sandbox, Team, check, load, read_plans
from score import teams_of


def outcome(team: Team) -> str:
    """silent: every wrong demo still runs to the end and prints an answer"""
    wrong = [team.answers[m] for m, ok in team.passed.items() if not ok]
    return "works" if not wrong else "crashes" if any(a["err"] for a in wrong) else "silent"


def flagged(teams: list[Team]) -> list[bool]:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        for i, t in enumerate(teams):
            (root / str(i)).mkdir()
            for name, source in t.files.items():
                (root / str(i) / f"{name}.py").write_text(source, encoding="utf-8")
        (root / "pyrightconfig.json").write_text('{"typeCheckingMode": "standard"}')
        command = ["uv", "run", "basedpyright", "-p", str(root), "--outputjson"]
        report = json.loads(subprocess.run(command, capture_output=True, text=True, encoding="utf-8").stdout)
    assert report["summary"]["filesAnalyzed"] == sum(len(t.files) for t in teams)
    bad = {Path(d["file"]).parent.name for d in report["generalDiagnostics"] if d["severity"] == "error"}
    return [str(i) in bad for i in range(len(teams))]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("log")
    ap.add_argument("--each", type=int, default=10, help="distinct merges per plan and width")
    a = ap.parse_args()
    plans, sandbox = read_plans(), Sandbox()
    teams = []
    for (kind, _, _), some in teams_of(plans, load(a.log, plans, sandbox), 200).items():
        if kind == "fork":
            teams += list({tuple(t.files.items()): t for t in some}.values())[: a.each]
    hits = defaultdict(lambda: defaultdict(list))
    for t, hit in zip(teams, flagged(check(teams, sandbox)), strict=True):
        hits[outcome(t)][t.plan.name].append(hit)
    rng = np.random.default_rng(0)
    for kind, by in sorted(hits.items()):
        n, k = (np.array([f(v) for v in by.values()]) for f in (len, sum))
        again = rng.integers(len(n), size=(10000, len(n)))
        low, high = np.percentile(k[again].sum(1) / n[again].sum(1), [2.5, 97.5])
        print(
            f"{kind:8s} flagged {k.sum()} of {n.sum()}: {k.sum() / n.sum():.3f} [{low:.3f}, {high:.3f}], {len(n)} plans"
        )


if __name__ == "__main__":
    main()
