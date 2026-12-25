"""
Does the unit in a visible test split the two authors? Word problems about money from GSM8K (Cobbe et al. 2021, MIT),
which other people wrote, become plans of two modules. The names and the order of the amounts are fixed, so that the
unit is all that the plan leaves open. Each problem is written twice, with tests in dollars, the unit of the text, and
with tests in cents. Nothing else differs.

    uv run python nanoswarm/money.py fetch  # writes plans/money/{dollars,cents}/*.md, from a fixed commit
    uv run python nanoswarm/swarm.py solo plans/money/cents/*.md --runs 8 --claude \
        --model claude-opus-5-6 --out runs/cents.jsonl
    uv run python nanoswarm/money.py score opus  # runs/{dollars,cents}.jsonl; for sonnet runs/sonnet-*.jsonl
"""

import argparse
import json
import re
import urllib.request
from decimal import Decimal
from pathlib import Path

import numpy as np

from dialect import interval
from geometry import chance, tables
from merge import Sandbox, read_plans
from swarm import read_files

COMMIT = "3101c7d5072418e28b9008a6636bde82a006892c"
SITE = "https://raw.githubusercontent.com/openai/grade-school-math/{}/grade_school_math/data/{}.jsonl"
AMOUNT = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)(?!\d*\s?(?:million|thousand|k\b))")
UNITS = {"dollars": 1, "cents": 100}
LOGS = {"opus": "runs/{}.jsonl", "sonnet": "runs/sonnet-{}.jsonl"}
HOME = Path("plans/money")
KINDS = ("solo", "fork")

# code that converts, and looks at the size or the type of a number: it guesses which unit the colleague has used
SIZE = re.compile(r"[<>]=?\s*\d|isinstance\(|%\s*1\b|is_integer|to_integral")

PLAN = """# {name}

{text}

## prices
Holds the amounts of money that the problem states, in this order: {amounts}. Its only function for other modules is \
`amounts()`, which returns them as a list.
demo: print the first amount in {unit}
expect: {first}

## answer (uses prices)
Works out the answer to the problem from the amounts in `prices`. Its only function is `answer()`, which returns it.
demo: print the answer in {unit}
expect: {answer}
"""


def plain(x: Decimal) -> str:
    return f"{x.normalize():f}"


def problem(text: str, solution: str) -> tuple[list[str], Decimal] | None:
    """the amounts and the answer, if the answer is money and at least one amount is not a whole number of dollars"""
    steps, _, last = solution.partition("####")
    answer = last.strip().replace(",", "")
    amounts = [a.replace(",", "") for a in AMOUNT.findall(text)]
    lines = steps.strip().splitlines()
    money = lines and re.search(rf"\$\s?(?:<<[^>]*>>)?\s?{re.escape(answer)}(?![\d.]*\d)", lines[-1].replace(",", ""))
    split = any(Decimal(a) % 1 for a in amounts)
    clear = not re.search(r"\bcents?\b|%|percent|¢", text, re.I)
    if money and split and clear and len(amounts) >= 2:
        return amounts, Decimal(answer)
    return None


def fetch(part: str, limit: int | None, home: Path) -> None:
    with urllib.request.urlopen(SITE.format(COMMIT, part)) as r:
        rows = [json.loads(line) for line in r]
    found = [(n, row["question"], p) for n, row in enumerate(rows) if (p := problem(row["question"], row["answer"]))]
    for n, text, (amounts, answer) in found[:limit]:
        for unit, times in UNITS.items():
            path = home / unit / f"gsm{n}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            plan = PLAN.format(
                name=path.stem,
                text=text.strip(),
                amounts=", ".join(f"${x}" for x in amounts),
                unit=unit,
                first=plain(Decimal(amounts[0]) * times),
                answer=plain(answer * times),
            )
            path.write_text(plan, encoding="utf-8", newline="\n")
    print(len(found), "problems")


def guesses(log: str) -> dict[str, str]:
    """how many authors of `answer` guess the unit of `prices` while the program runs"""
    code: dict[str, list[str]] = {"solo": [], "fork": []}
    for line in Path(log).read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if "answer" in r["mine"]:
            code[r["arm"]].append(read_files(r["reply"]).get("answer", ""))
    return {arm: f"{sum('100' in x and bool(SIZE.search(x)) for x in some)}/{len(some)}" for arm, some in code.items()}


def score(model: str, home: Path) -> None:
    out, far, rng = {}, {}, np.random.default_rng(0)
    for unit in UNITS:
        log = LOGS[model].format(unit)
        every = tables([log], read_plans(home / unit), Sandbox(), ["solo", "fork"])
        full = {p: t for p, t in every.items() if all((s == g).sum() > 1 for s in (t.left, t.right) for g in KINDS)}
        fit = {(x, y): np.array([t.fit(x, y) for t in full.values()]) for x in KINDS for y in KINDS}
        gap = (fit["solo", "solo"] + fit["fork", "fork"] - fit["solo", "fork"] - fit["fork", "solo"]) / 2
        far[unit] = dict(zip(full, gap, strict=True))
        count = {
            f"{x} {y}": {
                e: sum(int((t.between(x, y) == e).sum()) for t in full.values()) for e in ("works", "crash", "silent")
            }
            for x, y in fit
        }
        p = chance(full.values(), "solo", "fork", rng)[0]
        out[unit] = {
            "fit": {f"{x} {y}": dict(zip(full, map(float, v), strict=True)) for (x, y), v in fit.items()},
            "ends": count,
            "guesses": guesses(log),
            "p": p,
        }
        print(f"\ntests in {unit}, {len(full)} problems, distance {interval(gap)}, p {p:.5f}")
        for (x, y), v in fit.items():
            print(f"  prices {x}, answer {y}: {interval(v)}  {count[f'{x} {y}']}")
        print("  authors of `answer` who guess the unit:", out[unit]["guesses"])
    both = [p for p in far["cents"] if p in far["dollars"]]
    print("\ncents minus dollars", interval(np.array([far["cents"][p] - far["dollars"][p] for p in both])))
    path = Path("results") / f"money-{model}.json"
    path.write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="do", required=True)
    gets, judge = sub.add_parser("fetch"), sub.add_parser("score")
    gets.add_argument("--part", choices=("test", "train"), default="test", help="train is only for trying out")
    gets.add_argument("--limit", type=int)
    gets.add_argument("--home", type=Path, default=HOME)
    judge.add_argument("model", choices=LOGS)
    a = ap.parse_args()
    if a.do == "fetch":
        fetch(a.part, a.limit, a.home)
    else:
        score(a.model, HOME)


if __name__ == "__main__":
    main()
