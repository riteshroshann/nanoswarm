"""
Ask a model to build a plan, alone or as one of N blind forks.

A plan is a markdown file. Each section is a module and `(uses x)` names the modules it builds on. `demo:` says what a
small script must print, `expect:` is the answer, which no agent ever sees, and `interface:` is one way to call the
module, which agents see only if it is pinned. Everything else about how modules talk is left open.

    python nanoswarm/swarm.py solo plans/*.md --model qwen3.5-4b --out runs/q.jsonl  # one agent writes everything
    python nanoswarm/swarm.py fork plans/*.md --model qwen3.5-4b --out runs/q.jsonl  # each agent its share, blind
"""

import argparse
import json
import random
import re
import subprocess
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

SOLO = """{plan}

You build the whole project by yourself. Write {files}.

{demos}"""

FORK = """{plan}

{agents} engineers are building this project. Each one starts from this plan at the same moment, in a private copy of \
the repository, and nobody can talk to anybody else until everything is merged. You write {files}. The others are \
writing the other modules right now.

{demos} The modules of the others are not in your copy yet. For each one that your code needs, also write a small \
stand-in under its real file name, so that your demos run today. At the merge the stand-ins are deleted and the real \
modules take their place."""

TOLD = """{plan}

{agents} engineers are building this project. Each one starts from this plan at the same moment, in a private copy of \
the repository, and nobody can talk to anybody else until everything is merged. Each one writes every module. At the \
merge every module is taken from the copy of one of the engineers, so your modules will run next to modules that \
others wrote. You write {files}.

{demos}"""

PART = """{plan}

You build one part of the project. Write {files}.

{demos} The other modules are not in your copy yet. For each one that your code needs, also write a small stand-in \
under its real file name, so that your demos run today. Later the stand-ins are deleted and the real modules take \
their place."""

GUESS = (
    FORK
    + """ Wherever the plan leaves a name, an argument, a return value or a unit open, choose what you expect the \
other engineers to choose from this same plan."""
)

# two controls: words that should not matter, and the team prompt in other words
CALM = """{plan}

You build the whole project by yourself. The work starts from this plan at this moment, in a fresh copy of the \
repository, and the copy stays exactly as you leave it until the project is finished. You write {files}. The plan \
above is complete and will not change while you work.

{demos}"""

REWORD = """{plan}

This project is split between {agents} developers. They all begin now with the plan above, each in an own copy of the \
code, and they have no way to contact each other before the copies are put together. Your share is {files}. The \
remaining modules are being written by the others at the same time.

{demos} Your copy does not contain the modules of the others so far. Add a small stand-in, named like the real file, \
for each of them that your code needs, so that you can run your demos now. The stand-ins are thrown away when the \
copies are put together, and the real modules replace them."""

# the two main prompts without any test: the demo lines are taken out of the plan too
BARE = {
    "solo-bare": SOLO.replace("\n\n{demos}", ""),
    "fork-bare": FORK.replace("{demos} The", "The").replace(
        "so that your demos run today", "so that your code runs today"
    ),
}

# the two main prompts with half a contract: what to call and with which arguments, but not what comes back
NAMED = {"solo-named": SOLO, "fork-named": FORK}

ARMS = {"solo": SOLO, "fork": FORK, "told": TOLD, "part": PART, "guess": GUESS, "calm": CALM, "reword": REWORD}
ARMS |= BARE | NAMED
WHOLE = {"solo", "told", "calm", "solo-bare", "solo-named"}  # arms that write every module

DEMOS = """Each demo file is a short script that uses its module to do what the module's demo line says and prints \
only the answer."""

FORMAT = """
Modules import each other by name, as in `import {example}`. Use only the standard library, and keep the code short, \
with no comments or docstrings.
Give every file as its own fenced code block whose first line is a comment with the file name, such as \
`# {example}.py`. Write no other text."""

RUST = """
All files are modules of one binary crate in the 2021 edition, and they refer to each other as in `crate::{example}`. \
Each demo file has a `pub fn main()`. The crate root already declares every module, so do not write it. Use only the \
standard library, and keep the code short, with no comments.
Give every file as its own fenced code block whose first line is a comment with the file name, such as \
`// {example}.rs`. Write no other text."""

LANGS = {"python": ("py", FORMAT), "rust": ("rs", RUST)}

HEADER = re.compile(
    r"[\s/#*`]*(?:File:?\s*)?`?(?:[\w-]+/)*(\w+)\.(?:py|rs)[\s*`:]*"
)  # a line that holds only a file name


@dataclass(frozen=True)
class Plan:
    name: str
    text: str
    uses: dict[str, list[str]]
    expect: dict[str, str]

    @property
    def modules(self) -> list[str]:
        return list(self.uses)

    def brief(self, pins: list[str], arm: str = "solo") -> str:
        """what an agent sees: no answers, only the pinned interfaces, and more or less than that in some arms"""
        lines, module = [], None
        for line in self.text.splitlines():
            if line.startswith("## "):
                module = line[3:].split()[0]
            if line.startswith("expect:") or (line.startswith("demo:") and arm in BARE):
                continue
            if line.startswith("interface:") and module not in pins:
                if arm not in NAMED:
                    continue
                line = "interface: " + "; ".join(re.findall(r"\b[a-z_]+\([^)]*\)", line))
            lines.append(line)
        return "\n".join(lines).strip()


def read_plan(path: str | Path) -> Plan:
    text = Path(path).read_text(encoding="utf-8")
    uses, expect = {}, {}
    for name, deps, body in re.findall(r"^## (\w+)(?: \(uses ([^)]*)\))?\n(.*?)(?=^## |\Z)", text, re.S | re.M):
        uses[name] = [d.strip() for d in deps.split(",")] if deps else []
        expect[name] = body.partition("\nexpect: ")[2].splitlines()[0].strip()
    return Plan(Path(path).stem, text, uses, expect)


def prompt(plan: Plan, mine: list[str], agents: int, pins: list[str], arm: str, lang: str = "python") -> str:
    end, form = LANGS[lang]
    files = ", ".join(f"`{m}.{end}`" if arm in BARE else f"`{m}.{end}`, `demo_{m}.{end}`" for m in mine)
    head = ARMS[arm].format(plan=plan.brief(pins, arm), files=files, agents=agents, demos=DEMOS)
    return head + "\n" + form.format(example=plan.modules[0])


def read_files(reply: str) -> dict[str, str]:
    """{module: source}; a file starts at the line with its name, just above or inside a code fence"""
    files, name, inside = {}, "", "```" not in reply
    for line in reply.splitlines():
        if line.strip().startswith("```"):
            inside, name = not inside, "" if inside else name
        elif head := HEADER.fullmatch(line):
            name = head[1]
            files[name] = ""
        elif inside and name:
            files[name] += line + "\n"
    return files


def split(plan: Plan, agents: int, seed: int) -> list[list[str]]:
    """A random balanced split of the modules, each share in plan order."""
    order = random.Random(f"{plan.name}/{agents}/{seed}").sample(plan.modules, len(plan.modules))
    return sorted(
        (sorted(order[a::agents], key=plan.modules.index) for a in range(agents)),
        key=lambda b: plan.modules.index(b[0]),
    )


def ask(url: str, text: str, seed: int, temperature: float, max_tokens: int) -> dict:
    body = {
        "messages": [{"role": "user", "content": text}],
        "temperature": temperature,
        "top_p": 0.95,
        "seed": seed,
        "max_tokens": max_tokens,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    req = urllib.request.Request(
        url + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=1800) as r:
        reply = json.load(r)
    choice = reply["choices"][0]
    return {
        "reply": choice["message"]["content"],
        "stop": choice["finish_reason"],
        "tokens": reply["usage"]["completion_tokens"],
    }


def ask_claude(model: str, text: str) -> dict:
    """one clean call through Claude Code: no tools, no project files, no memory"""
    flags = ["--safe-mode", "--tools", "", "--no-session-persistence", "--output-format", "json", "--effort", "low"]
    done = subprocess.run(
        ["claude", "-p", "--model", model, "--system-prompt", "You are a software engineer.", *flags],
        input=text,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    answer = json.loads(done.stdout)
    if answer["is_error"]:
        raise RuntimeError(answer["result"])
    return {"reply": answer["result"], "stop": answer["stop_reason"], "tokens": answer["usage"]["output_tokens"]}


def ask_all(jobs: list[tuple[dict, str]], out: Path, slots: int, answer: Callable[[dict, str], dict]) -> None:
    """logs every answer; after the first failure nothing more is asked, but every answer on its way is kept"""
    random.Random(0).shuffle(jobs)  # so that a cut-off run is still a fair sample
    out.parent.mkdir(parents=True, exist_ok=True)
    failed: list[Exception] = []

    def attempt(job: dict, text: str) -> dict | None:
        if failed:
            return None
        try:
            return answer(job, text)
        except Exception as e:
            failed.append(e)
            return None

    with ThreadPoolExecutor(slots) as pool, out.open("a", encoding="utf-8", newline="\n") as log:
        asked = {pool.submit(attempt, job, text): job for job, text in jobs}
        for n, future in enumerate(as_completed(asked), 1):
            if reply := future.result():
                print(json.dumps(asked[future] | reply), file=log, flush=True)
                print(f"\r{n}/{len(jobs)}", end="", flush=True)
    print()
    if failed:
        raise failed[0]


def key(run: dict) -> tuple:
    """what makes two runs the same; early logs have no arm"""
    arm = run.get("arm", "solo" if run["agents"] == 1 else "fork")
    who = run["model"], run["temperature"], arm, run["seed"]
    return run["plan"], tuple(run["pins"]), run["agents"], tuple(run["mine"]), *who, run.get("lang", "python")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arm", choices=ARMS)
    ap.add_argument("plans", nargs="+")
    ap.add_argument("--model", required=True, help="a name for the log; the server decides what actually answers")
    ap.add_argument("--agents", type=int, default=8)
    ap.add_argument("--splits", type=int, default=1, help="how many random splits of each plan")
    ap.add_argument("--pin", default="", help="modules whose interface is shown, comma separated, or `all`")
    ap.add_argument("--runs", type=int, default=16, help="independent samples per plan and share")
    ap.add_argument("--lang", choices=LANGS, default="python")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--max-tokens", type=int, default=2600)
    ap.add_argument("--slots", type=int, default=16, help="requests in flight")
    ap.add_argument("--url", default="http://127.0.0.1:8137")
    ap.add_argument("--claude", action="store_true", help="ask Claude Code; it has no seed and no temperature")
    ap.add_argument("--out", required=True, help="jsonl file, appended to; finished runs are skipped")
    a = ap.parse_args()

    out = Path(a.out)
    done = {key(json.loads(line)) for line in out.open(encoding="utf-8")} if out.exists() else set()
    jobs = []
    for path in a.plans:
        plan = read_plan(path)
        agents = 1 if a.arm in WHOLE - {"told"} else a.agents
        pins = [m for m in plan.modules if a.pin == "all" or m in a.pin.split(",")]
        whole = a.arm in WHOLE
        shares = {tuple(b) for s in range(a.splits) for b in ([plan.modules] if whole else split(plan, agents, s))}
        for mine in sorted(shares):
            for seed in range(a.runs):
                job = {"plan": plan.name, "pins": pins, "agents": agents, "mine": list(mine), "seed": seed}
                job |= {"arm": a.arm, "model": a.model, "temperature": None if a.claude else a.temperature}
                if a.lang != "python":
                    job["lang"] = a.lang
                if key(job) not in done:
                    jobs.append((job, prompt(plan, list(mine), agents, pins, a.arm, a.lang)))

    def answer(job: dict, text: str) -> dict:
        return ask_claude(a.model, text) if a.claude else ask(a.url, text, job["seed"], a.temperature, a.max_tokens)

    ask_all(jobs, out, a.slots, answer)


if __name__ == "__main__":
    main()
