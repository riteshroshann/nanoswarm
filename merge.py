"""
Merge the work of agents who never talked, and see whether it still runs.

A run is one agent's reply: the modules it owns, their demos, and maybe stand-ins for modules it does not own. A merge
takes every module from its owner and drops the stand-ins. It works when each demo prints what the plan expects.
"""

import ast
import functools
import json
import math
import random
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from swarm import Plan, read_files, read_plan

HERE = Path(__file__).parent
DOCKER = [
    "docker",
    "run",
    "--rm",
    "-i",
    "--network",
    "none",
    "--read-only",
    "--cap-drop",
    "ALL",
    "--user",
    "65534",
    "--memory",
    "6g",
    "--pids-limit",
    "512",
]
IMAGE = "python:3.12-slim-bookworm"
WORKERS = 10


@dataclass(eq=False)
class Run:
    plan: str
    pins: list[str]
    agents: int
    mine: list[str]
    seed: int
    model: str
    files: dict[str, str]
    home: dict[str, bool] = field(default_factory=dict)  # does each of my demos pass in my own copy?

    @property
    def alone(self) -> bool:
        return all(self.home.values())


@functools.cache
def imports(source: str) -> frozenset[str]:
    try:
        nodes = list(ast.walk(ast.parse(source)))
    except (SyntaxError, ValueError):
        return frozenset()
    names = {a.name for n in nodes if isinstance(n, ast.Import) for a in n.names}
    return frozenset(names | {n.module for n in nodes if isinstance(n, ast.ImportFrom) and n.module})


def needed(files: dict[str, str], main: str) -> dict[str, str]:
    """the part of a project that a script can reach, so that equal work is done once"""
    reach, todo = {}, [main]
    while todo:
        name = todo.pop()
        if name in files and name not in reach:
            reach[name] = files[name]
            todo += imports(files[name])
    return dict(sorted(reach.items()))


class Sandbox:
    """runs demos in a container and remembers every answer"""

    def __init__(self):
        self.memo: dict[tuple, dict] = {}

    def __call__(self, jobs: list[tuple[dict[str, str], str]]) -> list[dict]:
        keys = [(main, tuple(needed(files, main).items())) for files, main in jobs]
        new = [k for k in dict.fromkeys(keys) if k not in self.memo]
        for i in range(0, len(new), 20000):
            batch = new[i : i + 20000]
            lines = "\n".join(json.dumps({"files": dict(files), "main": main}) for main, files in batch)
            mount = ["-v", f"{HERE / 'sandbox.py'}:/sandbox.py:ro"]
            done = subprocess.run(
                [*DOCKER, *mount, IMAGE, "python", "/sandbox.py", str(WORKERS)],
                input=lines,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=True,
            )
            self.memo.update(zip(batch, map(json.loads, done.stdout.splitlines()), strict=True))
        return [self.memo[k] for k in keys]


def works(plan: Plan, module: str, answer: dict) -> bool:
    """right words in the right order; 86 and 86.0 are the same number"""
    got, want = answer["out"].split(), plan.expect[module].split()
    return not answer["err"] and len(got) == len(want) and all(map(same, got, want))


def same(got: str, want: str) -> bool:
    try:
        return math.isclose(float(got), float(want), abs_tol=1e-6)
    except ValueError:
        return got == want


def load(path: str | Path, plans: dict[str, Plan], sandbox: Sandbox) -> list[Run]:
    """reads a log of replies and checks every run at home"""
    runs = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r["plan"] in plans:
            runs.append(
                Run(r["plan"], r.get("pins", []), r["agents"], r["mine"], r["seed"], r["model"], read_files(r["reply"]))
            )
    jobs = [(r, m) for r in runs for m in r.mine]
    for (r, m), answer in zip(jobs, sandbox([(r.files, f"demo_{m}") for r, m in jobs]), strict=True):
        r.home[m] = works(plans[r.plan], m, answer)
    return runs


def merge(shares: list[tuple[list[str], Run]]) -> dict[str, str]:
    """each owner's modules and demos, and nobody's stand-ins"""
    return {
        name: run.files[name] for mine, run in shares for m in mine for name in (m, f"demo_{m}") if name in run.files
    }


def survivors(
    plan: Plan, pools: list[tuple[list[str], list[Run]]], draws: int, sandbox: Sandbox, seed: int = 0
) -> list[dict[str, bool]]:
    """
    Draw virtual swarms: for each share pick one run whose part passes at home, never the same run twice, merge, and
    report which demos still pass. Blind forks are independent, so this is what a real swarm would have done.
    """
    rng = random.Random(seed)
    pools = [(mine, [r for r in runs if all(r.home.get(m) for m in mine)]) for mine, runs in pools]
    teams = []
    for _ in range(draws * 20):
        team = [(mine, rng.choice(runs)) for mine, runs in pools if runs]
        if len(team) == len(pools) and len({id(r) for _, r in team}) == len(team):
            teams.append(merge(team))
        if len(teams) == draws:
            break
    answers = iter(sandbox([(files, f"demo_{m}") for files in teams for m in plan.modules]))
    return [{m: works(plan, m, next(answers)) for m in plan.modules} for _ in teams]


def read_plans(folder: str | Path = HERE / "plans") -> dict[str, Plan]:
    return {p.stem: read_plan(p) for p in sorted(Path(folder).glob("*.md"))}
