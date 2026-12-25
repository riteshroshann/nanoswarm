"""
Tests after the code. The modules come from finished runs whose authors saw no test (`solo-bare`, `fork-bare`). They
are fixed now, and one more call writes the demos for them. The new log holds both and can be merged like any other.

    python nanoswarm/late.py runs/opus-bare.jsonl --model claude-opus-5-6 --out runs/opus-late.jsonl
"""

import argparse
import json
from pathlib import Path

from merge import read_plans
from swarm import DEMOS, FORMAT, ask_all, ask_claude, key, read_files

LATE = """{plan}

The following files are finished and will not change.

{code}

Now write {files}. {demos}"""


def blocks(files: dict[str, str]) -> str:
    return "\n\n".join(f"```python\n# {name}.py\n{source}```" for name, source in files.items())


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--model", required=True)
    ap.add_argument("--slots", type=int, default=16, help="requests in flight")
    ap.add_argument("--out", required=True, help="jsonl file, appended to; finished runs are skipped")
    a = ap.parse_args()
    out, plans = Path(a.out), read_plans()
    done = {key(json.loads(x)) for x in out.read_text(encoding="utf-8").splitlines()} if out.exists() else set()
    code, jobs = {}, []
    for line in (x for log in a.logs for x in Path(log).read_text(encoding="utf-8").splitlines()):
        run = json.loads(line)
        job = {k: run[k] for k in ("plan", "pins", "agents", "mine", "seed", "model", "temperature")}
        job["arm"] = run["arm"].replace("bare", "late")
        if key(job) in done:
            continue
        code[key(job)] = blocks(read_files(run["reply"]))
        plan, files = plans[run["plan"]], ", ".join(f"`demo_{m}.py`" for m in run["mine"])
        text = LATE.format(plan=plan.brief([]), code=code[key(job)], files=files, demos=DEMOS)
        jobs.append((job, text + "\n" + FORMAT.format(example=plan.modules[0])))

    def answer(job: dict, text: str) -> dict:
        got = ask_claude(a.model, text)
        demos = {n: s for n, s in read_files(got["reply"]).items() if n.startswith("demo_")}
        return got | {"reply": code[key(job)] + "\n\n" + blocks(demos)}

    ask_all(jobs, out, a.slots, answer)


if __name__ == "__main__":
    main()
