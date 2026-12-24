"""
The same experiment on tasks that other people wrote: programming problems from CodeContests, which DeepMind published
with hidden tests (Li et al. 2022, CC BY 4.0). Every problem is cut by one rule. `reader` turns the input into data and
`solver` works out the answer from it. The problem says nothing about how the data should look.

    uv run --with pyarrow python contests.py fetch                                  # contests.json, from a fixed commit
    uv run python contests.py ask solo --model claude-opus-5-6 --out runs/contests.jsonl
    uv run python contests.py ask fork --model claude-opus-5-6 --out runs/contests.jsonl
    uv run python contests.py ask fork --named --model claude-opus-5-6 --out runs/contests-named.jsonl
    uv run python contests.py score runs/contests.jsonl
"""

import argparse
import io
import json
import re
import urllib.request
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from dialect import interval
from geometry import Table, chance
from merge import Sandbox, same
from swarm import ARMS, FORMAT, WHOLE, ask_all, ask_claude, read_files

KINDS = ("solo", "fork", "told", "part")
COMMIT = "802411c3010cb00d1b05bad57ca77365a3c699d6"
SITE = f"https://huggingface.co/datasets/deepmind/code_contests/resolve/{COMMIT}/data/"
PARTS = {
    "valid": "valid-00000-of-00001-5e672c5751f060d3.parquet",  # only for trying out
    "test": "test-00000-of-00001-9c49eeff30aacaa8.parquet",
}
HARDEST = 2000  # Codeforces rating
TESTS = 8
# a problem with many right answers needs its own judge, which the data does not have
MANY = re.compile(
    r"\bany\b[^.]{0,60}\b(answer|solution|them|valid)|(multiple|several) (possible )?(answers|solutions|optimal)", re.I
)

PLAN = """{text}

The program that solves this problem is a project of two modules.

## reader
Reads the input from standard input and turns it into data. It prints nothing.{name}

## solver (uses reader)
Gets the data from the reader, works out the answer and prints it. `python solver.py` runs the whole program."""

NAME = " Its only function for other modules is `read()`, which returns the data."
CHECK = "`python solver.py` must print the right answer for every valid input."

MAIN = """import io, sys
sys.stdin = io.TextIOWrapper(io.BytesIO({text!r}.encode()))
import reader
exec(compile({solver!r}, "solver.py", "exec"), {{"__name__": "__main__"}})
"""


def fetch() -> None:
    import pyarrow.parquet as pq  # only needed here

    out = []
    for part, name in PARTS.items():
        with urllib.request.urlopen(SITE + name) as r:
            rows = pq.read_table(io.BytesIO(r.read())).to_pylist()
        for row in rows:
            text = row["description"]
            kinds = [row[f"{kind}_tests"] for kind in ("public", "private", "generated")]
            pairs = [p for t in kinds for p in zip(t["input"], t["output"], strict=True)]
            tests = [(i, o) for i, o in pairs if len(i) < 5000 and len(o) < 900][:TESTS]
            clear = "<image>" not in text and not MANY.search(text) and not row["input_file"]
            if 0 < row["cf_rating"] <= HARDEST and clear and len(tests) >= 3:
                out.append({"part": part, "name": row["name"], "text": text.strip(), "tests": tests})
    Path("contests.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print({part: sum(p["part"] == part for p in out) for part in PARTS})


def problems(part: str) -> dict[str, dict]:
    every = json.loads(Path("contests.json").read_text(encoding="utf-8"))
    return {p["name"]: p for p in every if p["part"] == part}


def prompt(text: str, mine: list[str], arm: str, named: bool = False) -> str:
    files = ", ".join(f"`{m}.py`" for m in mine)
    head = ARMS[arm].format(plan=PLAN.format(text=text, name=NAME if named else ""), files=files, agents=2, demos=CHECK)
    return head + "\n" + FORMAT.format(example="reader")


@dataclass(eq=False)
class Half:
    arm: str
    files: dict[str, str]
    mine: list[str]


def ends(tests: list, merges: list[tuple[str, str]], sandbox: Sandbox) -> list[str]:
    """how every (reader, solver) ended: works, crash or silent"""
    jobs = [
        ({"reader": reader, "main": MAIN.format(text=text, solver=solver)}, "main")
        for reader, solver in merges
        for text, _ in tests
    ]
    answers, out = iter(sandbox(jobs)), []
    for _ in merges:
        got = [(next(answers), want.split()) for _, want in tests]
        right = [
            len(a["out"].split()) == len(want) and all(map(same, a["out"].split(), want)) and not a["err"]
            for a, want in got
        ]
        out.append("works" if all(right) else "crash" if any(a["err"] for a, _ in got) else "silent")
    return out


def tables(log: str, part: str, sandbox: Sandbox) -> dict[str, Table]:
    """every solver that passes with the reader it was written with, against every reader; one table per problem"""
    runs = defaultdict(list)
    for line in Path(log).read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        runs[r["plan"]].append(Half(r["arm"], read_files(r["reply"]), r["mine"]))
    out, tried, passed, names = {}, Counter(), Counter(), defaultdict(Counter)
    for name, problem in problems(part).items():
        whole = [r for r in runs[name] if "solver" in r.mine and {"reader", "solver"} <= set(r.files)]
        home = ends(problem["tests"], [(r.files["reader"], r.files["solver"]) for r in whole], sandbox)
        right = [r for r, end in zip(whole, home, strict=True) if end == "works"]
        # a reader that was written on its own has no test at home
        left = [r for r in runs[name] if r in right or r.mine == ["reader"]]
        left = [r for r in left if "reader" in r.mine and "reader" in r.files]
        tried.update(r.arm for r in whole)
        passed.update(r.arm for r in right)
        for r in left:
            names[r.arm].update(re.findall(r"^def ([a-z]\w*)", r.files["reader"], re.M))
        merges = [(a.files["reader"], b.files["solver"]) for a in left for b in right]
        grid = np.array(ends(problem["tests"], merges, sandbox), dtype="<U7").reshape(len(left), len(right))
        same_run = np.array([[a is b for b in right] for a in left], dtype=bool).reshape(grid.shape)
        faces = np.arange(len(left)), np.arange(len(right))
        out[name] = Table(grid, np.array([r.arm for r in left]), np.array([r.arm for r in right]), same_run, faces)
    for arm in tried:
        print(
            f"{arm}: {passed[arm]} of {tried[arm]} pass at home; functions of the reader: {names[arm].most_common(5)}"
        )
    return out


def score(log: str, part: str) -> None:
    every = tables(log, part, Sandbox())
    for arm in KINDS[1:]:
        full = [
            t for t in every.values() if all((side == g).sum() > 1 for side in (t.left, t.right) for g in ("solo", arm))
        ]
        if not full:
            continue
        print(f"\nsolo and {arm}, {len(full)} problems")
        fit = {(x, y): np.array([t.fit(x, y) for t in full]) for x in ("solo", arm) for y in ("solo", arm)}
        for (x, y), value in fit.items():
            cells = np.concatenate([t.between(x, y) for t in full])
            count = ", ".join(f"{end} {(cells == end).sum()}" for end in ("works", "crash", "silent"))
            print(f"  reader {x}, solver {y}: {interval(value)}  {count}")
        pure, mixed = fit["solo", "solo"] + fit[arm, arm], fit["solo", arm] + fit[arm, "solo"]
        p = chance(full, "solo", arm, np.random.default_rng(0))
        print(f"  distance {interval((pure - mixed) / 2)}  p {' '.join(f'{v:.5f}' for v in p)}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="do", required=True)
    sub.add_parser("fetch")
    ask, judge = sub.add_parser("ask"), sub.add_parser("score")
    for s in (ask, judge):
        s.add_argument("--part", choices=PARTS, default="test")
    ask.add_argument("arm", choices=KINDS)
    ask.add_argument("--model", required=True)
    ask.add_argument("--runs", type=int, default=4)
    ask.add_argument("--slots", type=int, default=8)
    ask.add_argument("--named", action="store_true", help="fix the name of the reader's function")
    ask.add_argument("--limit", type=int, help="only the first problems")
    ask.add_argument("--out", required=True)
    judge.add_argument("log")
    a = ap.parse_args()
    if a.do == "fetch":
        return fetch()
    if a.do == "score":
        return score(a.log, a.part)

    out, done = Path(a.out), set()
    if out.exists():
        old = map(json.loads, out.read_text(encoding="utf-8").splitlines())
        done = {(r["plan"], r["arm"], tuple(r["mine"]), r["seed"], r["model"]) for r in old}
    jobs = []
    for name, problem in list(problems(a.part).items())[: a.limit]:
        for mine in [["reader", "solver"]] if a.arm in WHOLE else [["reader"], ["solver"]]:
            for seed in range(a.runs):
                if (name, a.arm, tuple(mine), seed, a.model) not in done:
                    job = {"plan": name, "arm": a.arm, "mine": mine, "seed": seed, "model": a.model}
                    jobs.append((job, prompt(problem["text"], mine, a.arm, a.named)))
    ask_all(jobs, out, a.slots, lambda _, text: ask_claude(a.model, text))


if __name__ == "__main__":
    main()
