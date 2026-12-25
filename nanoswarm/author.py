"""
Let another model write the plans, so that no plan carries the habits of the authors of `plans/`.

One call writes a plan about a given topic, and its answers are thrown away. Four more calls solve it with every
interface shown. If three of the four solutions print the same words for every demo, those words are the answers and the
plan is kept as it is. Otherwise it is dropped. Nobody edits a plan or picks between plans.

    python nanoswarm/author.py --model qwen4-35b-a3b-q3 --out plans/qwen --log runs/qwen4-author.jsonl
"""

import argparse
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from merge import Sandbox, imports
from swarm import Plan, ask, prompt, read_files, read_plan

TOPICS = """aquarium bakery beehive brewery campsite cinema farm ferry gym harbour hotel laundry museum observatory
orchard postoffice radio skiing taxi zoo""".split()  # noqa: SIM905

ASK = """Write the plan of a small Python project about this topic: {topic}. Several engineers will build it from \
your plan, one module each.

The project has exactly eight modules. The first two or three stand alone, and every other one uses one, two or three \
earlier modules. Only the standard library is needed, nothing is read from files or typed in, and nothing is random \
or depends on the date. All data, such as names, prices and times, is written in the plan.

Give the plan in this form and write nothing else:

# {topic}
One sentence that says what the project is.

## first
Two or three sentences for a reader who does not program, which say exactly what the module holds or works out, with \
all the numbers and rules that it needs.
interface: one line that tells how other modules call it, with names, arguments and return values
demo: one line that tells what a small script does with the module and what it prints, which is one to four words or \
numbers with a space between them
expect: exactly what the script prints

## second (uses first)
...

Module names are single lowercase English words that are not modules of the Python standard library. The sentences \
of a module never mention functions, arguments or types, because the engineers decide about them. Only the \
interface line does."""

SOLVERS, AGREE = 4, 3


def wellformed(path: Path) -> bool:
    plan = read_plan(path)
    names = plan.modules
    return (
        len(names) == 8
        and not set(names) & sys.stdlib_module_names
        and all(set(plan.uses[m]) <= set(names[:i]) for i, m in enumerate(names))
        and all(plan.text.count(f"\n{part}: ") == 8 for part in ("interface", "demo", "expect"))
        and sum(map(len, plan.uses.values())) >= 6
    )


def answers(files: list[dict[str, str]], modules: list[str], sandbox: Sandbox) -> dict[str, str]:
    """what most solutions print for each demo; a module without a clear answer is left out"""
    out = {}
    for m in modules:
        printed = sandbox([(f, f"demo_{m}") for f in files])
        fair = [" ".join(a["out"].split()) for a, f in zip(printed, files, strict=True)
                if not a["err"] and m in imports(f.get(f"demo_{m}", ""))]  # fmt: skip
        if fair and (best := Counter(fair).most_common(1)[0])[0] and best[1] >= AGREE:
            out[m] = best[0]
    return out


def corrected(plan: Plan, right: dict[str, str]) -> str:
    """the plan with these answers"""
    head, *parts = plan.text.split("\n## ")
    parts = [part.split("\nexpect: ")[0] + f"\nexpect: {right[part.split()[0]]}\n" for part in parts]
    return "\n## ".join([head, *parts])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True)
    ap.add_argument("--url", default="http://127.0.0.1:8137")
    ap.add_argument("--slots", type=int, default=4)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--out", required=True, help="folder for the plans")
    ap.add_argument("--log", required=True, help="jsonl file with every reply; finished calls are skipped")
    ap.add_argument("--judge", action="store_true", help="run the solutions; needs Docker instead of the model")
    a = ap.parse_args()
    out, log = Path(a.out), Path(a.log)
    out.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
    done = {(r["topic"], r["step"]): r["reply"] for r in rows}

    def call(topic: str, step: int, text: str) -> str:
        if (topic, step) not in done:
            reply = ask(a.url, text, step, a.temperature, 6000)
            done[topic, step] = reply["reply"]
            with log.open("a", encoding="utf-8", newline="\n") as f:
                print(json.dumps({"topic": topic, "step": step, "model": a.model} | reply), file=f)
        return done[topic, step]

    def write(topic: str) -> Path | None:
        text = call(topic, 0, ASK.format(topic=topic))
        path = out / f"{topic}.md"
        path.write_text(re.sub(r"^```\w*\n|\n```\s*$", "", text.strip()) + "\n", encoding="utf-8", newline="\n")
        if not wellformed(path):
            path.unlink()
            return None
        plan = read_plan(path)
        for step in range(1, SOLVERS + 1):
            call(topic, step, prompt(plan, plan.modules, 1, plan.modules, "solo"))
        return path

    with ThreadPoolExecutor(a.slots) as pool:
        paths = dict(zip(TOPICS, pool.map(write, TOPICS), strict=True))
    print("well formed:", *(t for t, p in paths.items() if p))
    if not a.judge:
        return
    sandbox = Sandbox()
    for topic, path in paths.items():
        if path:
            plan = read_plan(path)
            solved = [read_files(done[topic, s]) for s in range(1, SOLVERS + 1)]
            right = answers(solved, plan.modules, sandbox)
            wrong = [m for m in right if right[m].split() != plan.expect[m].split()]
            print(f"{topic:12s} {len(right)} of 8 clear, {len(wrong)} other than the author said")
            if len(right) < 8:
                path.unlink()
                continue
            path.write_text(corrected(plan, right), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
