"""
A lead reads the plan and settles the interfaces before the team starts. Its lines replace the ones in the plan file.

    python nanoswarm/lead.py plans/*.md --model claude-opus-5-6 --out runs/led-0
    python nanoswarm/swarm.py fork runs/led-0/*.md --pin all --claude \
        --model claude-opus-5-6 --out runs/opus-led-0.jsonl
"""

import argparse
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from swarm import Plan, ask_claude, read_plan

LEAD = """{plan}

You lead {agents} engineers who will build this project. Each one writes some of the modules, all at the same moment, \
and nobody can talk to anybody else until everything is merged. Before they start, settle how the modules talk to each \
other. For each module write one line that tells its callers everything they need.

Answer with exactly {count} lines, one for each module in the order of the plan, each in the form `module: interface`. \
Write no other text."""


def settle(plan: Plan, reply: str) -> str:
    """the plan with the lead's interface lines in place of its own"""
    lines = dict(re.findall(r"^[\s*`-]*(\w+)[*`]*: *(.+)$", reply, re.M))
    if missing := [m for m in plan.modules if m not in lines]:
        raise ValueError(f"{plan.name}: the lead left out {missing}")
    text, module = [], ""
    for line in plan.text.splitlines():
        if line.startswith("## "):
            module = line[3:].split()[0]
        text.append(f"interface: {lines[module]}" if line.startswith("interface:") else line)
    return "\n".join(text) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plans", nargs="+")
    ap.add_argument("--model", required=True)
    ap.add_argument("--agents", type=int, default=8)
    ap.add_argument("--out", required=True, help="folder for the settled plans; finished ones are skipped")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    def write(plan: Plan) -> None:
        text = LEAD.format(plan=plan.brief([]), agents=a.agents, count=len(plan.modules))
        settled = settle(plan, ask_claude(a.model, text)["reply"])
        (out / f"{plan.name}.md").write_text(settled, encoding="utf-8", newline="\n")

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(write, [read_plan(p) for p in a.plans if not (out / Path(p).name).exists()]))


if __name__ == "__main__":
    main()
