"""
Merge halves of real modules. A case is a module A and a module B that uses it, from a repository of a frontier lab.

The plan is cut out of the repository by a rule, and no sentence about a case is ours: the docstrings of both modules,
and the tests of B as they are. Names and arguments are shown only for what the tests name. Everything else has its
docstring but no name, so how B calls A stays open. With `named` at the end of a command, the plan gives the name and
the arguments of every public function and class of A.

    docker build -t nanoswarm-repos -f Dockerfile.repos .
    uv run python repos.py clone                                          # fetch the pinned commits
    uv run python repos.py control                # upstream must work, a renamed or changed A must not
    uv run python repos.py prompt dedup fork a                            # what one of two blind agents reads
    uv run python repos.py ask claude-opus-5-6 runs/repos.jsonl           # solo and fork, 8 runs each
    uv run python repos.py score runs/repos.jsonl
    uv run python repos.py unsaid runs/repos.jsonl                        # who relies on a name that the plan lacks
    uv run python repos.py ask claude-opus-5-6 runs/repos-named.jsonl named
"""

import ast
import json
import re
import subprocess
import sys
from copy import deepcopy
from dataclasses import dataclass
from io import TextIOWrapper
from pathlib import Path

import numpy as np

from geometry import Table, chance
from merge import DOCKER
from swarm import FORK, SOLO, ask_all, ask_claude

HERE = Path(__file__).parent
SRC = HERE / "src"
WORKERS = 10
RUNS = 8


@dataclass(frozen=True)
class Case:
    repo: str
    sha: str
    root: str  # the folder of the clone, or above it, that imports start from
    a: str
    b: str
    tests: tuple[str, ...]
    rename: str  # a name that crosses from A to B and is open; the control gives it another name
    change: tuple[str, str]  # another convention in A, as a text replacement; B then gets a wrong value

    def path(self, name: str) -> Path:
        return SRC / self.root / name


CASES = {
    "dedup": Case(
        "anthropics/defending-code-reference-harness",
        "d3bea6b5793b5f3d59a75ebe69a58efa88383145",
        "defending-code-reference-harness",
        "harness/asan.py",
        "harness/dedup.py",
        ("tests/test_dedup.py",),
        "top_frame",
        ("return frames[0] if frames", "return frames[0].split()[0] if frames"),
    ),
    "presentation": Case(
        "anthropics/commerce-agents",
        "fdb88e34c4e414671fc87a5df2018ebe3bf1e81d",
        "commerce-agents/commerce-common",
        "commerce_common/streaming.py",
        "commerce_common/presentation.py",
        ("tests/test_presentation.py",),
        "ToolOutcome",
        ('"component": component, "payload": payload}', '"component": component, **payload}'),
    ),
    "pairs": Case(
        "google-deepmind/seese3",
        "27978a6f0c92296dbeb0e938ad91dec4fd3cab1e",
        "seese3",
        "seese3/splits.py",
        "seese3/pairs.py",
        ("tests/test_pairs.py", "tests/test_splits.py"),
        "frames_by_scene",
        ("sorted(idxs, key=lambda i: int(frame_ids[i]))", "sorted(int(frame_ids[i]) for i in idxs)"),
    ),
    "sweep": Case(
        "google-deepmind/gbench",
        "40cbfde81db9009ffd22c18804799c86faefae25",
        "gbench",
        "gbench/analysis/perf_load.py",
        "gbench/analysis/perf_sweep.py",
        ("tests/test_perf_sweep.py",),
        "in_flight_at",
        ('np.searchsorted(sends, t, "right") - np', '0 * np.searchsorted(sends, t, "right") - np'),
    ),
    "database": Case(
        "google-deepmind/funsearch",
        "cc53f274237d7ab05c19df939edbc1f9616a7c19",
        ".",
        "funsearch/implementation/code_manipulation.py",
        "funsearch/implementation/programs_database.py",
        ("funsearch/implementation/programs_database_test.py",),
        "text_to_function",
        ("function += self.body + '\\n\\n'", "function += self.body + '\\n'"),
    ),
    "filters": Case(
        "facebookresearch/ProgramBench",
        "895f65916bc5ba34a915d36da321fde0301125ad",
        "ProgramBench/src",
        "programbench/utils/load_data.py",
        "programbench/utils/instance_filters.py",
        ("../tests/test_instance_filters.py",),
        "get_active_branches",
        (
            'return [name for name, info in (inst.get("branches") or {}).items()',
            'return [0 for _, info in [(0, {"ignored": 1})]',
        ),
    ),
}

PLAN = """# {package}

{rule}

## {a}
{about_a}

## {b} (uses {a})
{about_b}
{context}
## Tests
{tests}"""

RULE = "A name and its arguments are given only where the tests use them."
RULE_NAMED = "Names and arguments are given for the first module, and for the second where the tests use them."
CONTEXT = "\n## Already in the repository\n{files}\n"
TESTS = "The tests of the project are shown above."  # takes the place of the sentence about the demo scripts

FORMAT = """
Modules import each other as in `import {example}`. Use only the standard library{libraries}, and keep the code \
short, with no comments or docstrings.
Give every file as its own fenced code block whose first line is a comment with the file name, such as \
`# {file}`. Write no other text."""


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def dotted(name: str) -> str:
    return name.removesuffix(".py").replace("/", ".")


def words(text: str) -> set[str]:
    return set(re.findall(r"\w+", text))


def used(tests: str) -> set[str]:
    """every name that the test code uses; its strings and comments do not count"""
    nodes = list(ast.walk(ast.parse(tests)))
    names = {n.id for n in nodes if isinstance(n, ast.Name)} | {n.attr for n in nodes if isinstance(n, ast.Attribute)}
    return names | {a.name for n in nodes if isinstance(n, ast.ImportFrom) for a in n.names}


type Function = ast.FunctionDef | ast.AsyncFunctionDef


def call(node: Function) -> str:
    """names and defaults, but no types, because a type can name a class of the other module"""
    args = deepcopy(node.args)
    for a in [*args.posonlyargs, *args.args, *args.kwonlyargs, args.vararg, args.kwarg]:
        if a:
            a.annotation = None
    names = re.sub(r"^(self|cls)(, |$)", "", ast.unparse(args))
    return f"{'async ' if isinstance(node, ast.AsyncFunctionDef) else ''}{node.name}({names})"


def make(node: ast.ClassDef) -> str:
    """how to make an object: the arguments of __init__, or the fields of a dataclass"""
    for n in node.body:
        if isinstance(n, ast.FunctionDef) and n.name == "__init__":
            return call(n).replace("__init__", node.name, 1)
    fields = [(ast.unparse(n.target), n.value) for n in node.body if isinstance(n, ast.AnnAssign)]
    shown = [name + (f"={ast.unparse(value)}" if value else "") for name, value in fields if not name.startswith("_")]
    return f"{node.name}({', '.join(shown)})"


def about(source: str, names: set[str]) -> str:
    """the docstrings of a module, with names only for what the tests name"""
    tree, items = ast.parse(source), []

    def add(node: Function | ast.ClassDef, shown: bool, title: str) -> None:
        doc = ast.get_docstring(node) or ""
        if shown or (doc and not node.name.startswith("_")):
            items.append(
                f"- `{title}`" * shown + (": " if shown and doc else "- " if doc else "") + doc.replace("\n", "\n  ")
            )

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            add(node, node.name in names, call(node))
        elif isinstance(node, ast.ClassDef):
            add(node, node.name in names, make(node))
            for n in node.body:
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.name.startswith("__"):
                    add(n, node.name in names and n.name in names, f"{node.name}.{call(n)}")
    text = "\n".join(items)
    constants = []
    for node in tree.body:
        if not isinstance(node, (ast.Assign, ast.AnnAssign)) or not node.value:
            continue
        target = node.targets[0] if isinstance(node, ast.Assign) else node.target
        if isinstance(target, ast.Name) and target.id in names | (words(text) if target.id.isupper() else set()):
            constants.append(f"- `{target.id} = {ast.unparse(node.value)}`")
    return "\n".join([ast.get_docstring(tree) or "", "", *constants, text]).strip()


def imports(case: Case, name: str) -> set[str]:
    """the modules a file imports: a path if it is part of the repository, else the name of the library"""
    found = set()
    for n in ast.walk(ast.parse(read(case.path(name)))):
        if isinstance(n, ast.Import):
            heads = [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            up = dotted(name).split(".")[: -n.level] if n.level else []
            base = ".".join([*up, *([n.module] if n.module else [])])
            heads = [base, *(f"{base}.{a.name}" for a in n.names)]
        else:
            continue
        paths = {p for h in heads if case.path(p := h.replace(".", "/") + ".py").is_file()}
        local = paths or any(case.path(h.replace(".", "/")).is_dir() for h in heads)
        found |= paths if local else {heads[0].split(".")[0]}
    return found


def context(case: Case) -> list[str]:
    """other modules of the repository that A or B needs"""
    seen, todo = set(), [case.a, case.b]
    while todo:
        name = todo.pop()
        if name not in seen:
            seen.add(name)
            todo += [m for m in imports(case, name) if m.endswith(".py")]
    return sorted(seen - {case.a, case.b})


def block(name: str, source: str) -> str:
    """a file without its licence header"""
    return f"```python\n# {name}\n{re.sub(r'^(#.*\n|\n)+', '', source).strip()}\n```"


def test_name(name: str) -> str:
    return name.removeprefix("../")


def public(source: str) -> set[str]:
    """the functions and classes of a module, and the methods, without private ones"""
    nodes = [n for n in ast.walk(ast.parse(source)) if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
    return {n.name for n in nodes if not n.name.startswith("_")}


def spec(case: Case, named: bool = False) -> str:
    tests = {t: read(case.path(t)) for t in case.tests}
    names = set().union(*map(used, tests.values()))
    a = read(case.path(case.a))
    others = "\n".join(block(c, read(case.path(c))) for c in context(case))
    return PLAN.format(
        package=case.a.split("/")[0],
        rule=RULE_NAMED if named else RULE,
        a=case.a,
        b=case.b,
        about_a=about(a, names | public(a) if named else names),
        about_b=about(read(case.path(case.b)), names),
        context=CONTEXT.format(files=others) if others else "",
        tests="\n".join(block(test_name(t), source) for t, source in tests.items()),
    )


def prompt(case: Case, arm: str, part: str = "", named: bool = False) -> str:
    """the prompts of swarm.py with tests in the place of demos"""
    mine = {"": [case.a, case.b], "a": [case.a], "b": [case.b]}[part]
    text = {"solo": SOLO, "fork": FORK.replace("so that your demos run", "so that the tests run")}[arm]
    libraries = {
        m for f in (case.a, case.b) for m in imports(case, f) if not m.endswith(".py")
    } - sys.stdlib_module_names
    head = text.format(plan=spec(case, named), files=", ".join(f"`{m}`" for m in mine), agents=2, demos=TESTS)
    allowed = "".join(f", {m}" for m in sorted(libraries))
    return head + "\n" + FORMAT.format(example=dotted(case.a), libraries=allowed, file=case.a)


def read_reply(case: Case, reply: str) -> dict[str, str]:
    """{path: source} of A and B; the name of a file is the first line of its code block or the line above it"""
    files = {}
    for above, body in re.findall(r"([^\n]*)\n*```\w*\n(.*?)^```", "\n" + reply, re.S | re.M):
        first, _, rest = body.partition("\n")
        for name in (case.a, case.b):
            end = re.compile(rf"[\s/#*`]*(?:File:?\s*)?`?(?:[\w.-]+/)*{re.escape(Path(name).name)}[\s*`:]*")
            if end.fullmatch(first):
                files[name] = rest
            elif end.fullmatch(above):
                files[name] = body
    return files


def merged(case: Case, a: str, b: str, judges: tuple[str, ...]) -> dict:
    """a job for the container: A and B from anywhere, everything else from upstream"""
    files = {c: read(case.path(c)) for c in context(case)} | {case.a: a, case.b: b}
    tests = {test_name(t): read(case.path(t)) for t in judges}
    return {"files": files | tests, "tests": list(tests), "code": [case.a, case.b, *context(case)]}


def run(jobs: list[dict]) -> list[dict[str, list[str]]]:
    """how every test of every job ended"""
    box = [
        "--tmpfs",
        "/tmp:mode=1777,size=2g",
        "-v",
        f"{HERE / 'repobox.py'}:/repobox.py:ro",
        "-e",
        "OPENBLAS_NUM_THREADS=1",
    ]
    done = subprocess.run(
        [*DOCKER, *box, "nanoswarm-repos", "python", "-B", "/repobox.py", str(WORKERS)],
        input="\n".join(map(json.dumps, jobs)),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return [json.loads(line) for line in done.stdout.splitlines()]


def end(answer: dict[str, list[str]]) -> str:
    """as in merge.py: crash if any test stopped with an error, else silent if any saw a wrong value"""
    ends = {e for e, _ in answer.values()}
    return "crash" if "crash" in ends or not ends else "silent" if "silent" in ends else "works"


def show(name: str, answer: dict[str, list[str]]) -> None:
    passed = sum(e == "works" for e, _ in answer.values())
    error = next((x.splitlines()[0] for e, x in answer.values() if e == end(answer) and x), "")
    print(f"{name:34} {end(answer):7} {passed}/{len(answer)} {error[:110]}")


def control(names: list[str]) -> None:
    jobs = []
    for name in names:
        case = CASES[name]
        unsaid, said = crossing(case)
        print(f"{name}: open {sorted(unsaid)}, in the plan {sorted(said)}")
        a, b = read(case.path(case.a)), read(case.path(case.b))
        renamed = re.sub(rf"\b{case.rename}\b", case.rename + "_", a)
        assert a.count(case.change[0]) == 1, "the change must hit one place"
        for kind, source in ("upstream", a), ("A renamed", renamed), ("A changed", a.replace(*case.change)):
            jobs.append((f"{name}, {kind}", merged(case, source, b, case.tests)))
    for (title, _), answer in zip(jobs, run([j for _, j in jobs]), strict=True):
        show(title, answer)


def crossing(case: Case) -> tuple[set[str], set[str]]:
    """public names that A defines and B uses: those the plan leaves open, and those it says somewhere"""
    defined = {
        n.name for n in ast.walk(ast.parse(read(case.path(case.a)))) if isinstance(n, (ast.FunctionDef, ast.ClassDef))
    }
    names = {n for n in defined & used(read(case.path(case.b))) if not n.startswith("_")}
    said = names & words(spec(case))
    return names - said, said


def clone() -> None:
    for case in CASES.values():
        folder = SRC / case.repo.split("/")[1]
        if not folder.exists():
            git = ["git", "-C", str(folder), "-c", "core.symlinks=false"]
            subprocess.run(["git", "init", "-q", str(folder)], check=True)
            url = f"https://github.com/{case.repo}"
            subprocess.run([*git, "fetch", "-q", "--depth", "1", url, case.sha], check=True)
            subprocess.run([*git, "checkout", "-q", "FETCH_HEAD"], check=True)
        head = subprocess.run(
            ["git", "-C", str(folder), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        )
        assert head.stdout.strip() == case.sha, f"{folder} is not at the pinned commit"


def ask(model: str, out: Path, named: bool) -> None:
    old = map(json.loads, out.read_text(encoding="utf-8").splitlines()) if out.exists() else ()
    done = {(r["plan"], r["arm"], r["part"], r["seed"], r["model"]) for r in old}
    jobs = [
        ({"plan": name, "arm": arm, "part": part, "seed": seed, "model": model}, prompt(case, arm, part, named))
        for name, case in CASES.items()
        for arm, part in (("solo", ""), ("fork", "a"), ("fork", "b"))
        for seed in range(RUNS)
        if (name, arm, part, seed, model) not in done
    ]
    ask_all(jobs, out, 10, lambda _, text: ask_claude(model, text))


def uses(case: Case, source: str) -> bool:
    """does a B import A?"""
    nodes = [n for n in ast.walk(ast.parse(source)) if isinstance(n, (ast.Import, ast.ImportFrom))]
    names = [getattr(n, "module", "") or "" for n in nodes] + [a.name for n in nodes for a in n.names]
    return Path(case.a).stem in words(" ".join(names))


def takes(case: Case, source: str) -> set[str]:
    """the names that a B takes from A"""
    stem, nodes = Path(case.a).stem, list(ast.walk(ast.parse(source)))
    whole = {stem}  # what the module A itself is called in B
    names = set()
    for n in nodes:
        if isinstance(n, ast.ImportFrom) and (n.module or "").split(".")[-1] == stem:
            names |= {a.name for a in n.names}
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            whole |= {a.asname for a in n.names if a.asname and a.name.split(".")[-1] == stem}
    for n in nodes:
        if isinstance(n, ast.Attribute) and ast.unparse(n.value).split(".")[-1] in whole:
            names.add(n.attr)
    return names


def unsaid(log: Path) -> None:
    """how many authors of B take something from A that the plan never names"""
    runs = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    for name, case in CASES.items():
        said, line = words(spec(case, "named" in log.stem)), f"{name:13s}"
        for arm in ("solo", "fork"):
            mine = [
                read_reply(case, r["reply"]) for r in runs if (r["plan"], r["arm"]) == (name, arm) and r["part"] != "a"
            ]
            line += f" {arm} {sum(bool(takes(case, f[case.b]) - said) for f in mine)}/{len(mine)}"
        print(line)


def score(log: Path, only: list[str]) -> None:
    """
    B must pass with the A of its own reply, or with the real A if it brings none. The A next to a team member's B is
    only a stand-in, so there the first test file counts, which is about B. `lab` counts the B that fit the lab's A.
    `uses A` counts the B that import A; the others do its work themselves. An A that a team member wrote has no test at
    home, so a bad one counts as a merge that fails. That lowers both kinds of merge with this A and so does not make a
    distance out of nothing.
    """
    runs = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    tables, out = [], {}
    for name, case in ((n, c) for n, c in CASES.items() if n in only or not only):
        mine = [(r["arm"], r["part"], read_reply(case, r["reply"])) for r in runs if r["plan"] == name]
        real = {case.a: read(case.path(case.a))}
        whole = [(arm, real | files) for arm, part, files in mine if part != "a" and case.b in files]
        home = [
            end(x)
            for x in run(
                [
                    merged(case, f[case.a], f[case.b], case.tests[:1] if arm == "fork" else case.tests)
                    for arm, f in whole
                ]
            )
        ]
        labs = [end(x) for x in run([merged(case, real[case.a], f[case.b], case.tests) for _, f in whole])]
        right = [w for w, e in zip(whole, home, strict=True) if e == "works"]
        left = [w for w in right if w[0] == "solo"]
        left += [(arm, files) for arm, part, files in mine if part == "a" and case.a in files]
        pairs = [merged(case, a[case.a], b[case.b], case.tests) for _, a in left for _, b in right]
        ends = np.array([end(x) for x in run(pairs)], dtype="<U7").reshape(len(left), len(right))
        same = np.array([[a is b for _, b in right] for _, a in left], dtype=bool).reshape(ends.shape)
        faces = np.arange(len(left)), np.arange(len(right))
        table = Table(ends, np.array([x for x, _ in left]), np.array([x for x, _ in right]), same, faces)
        arms = ("solo", "fork")
        passed = {arm: f"{sum(x == arm for x, _ in right)}/{sum(x == arm for x, _ in whole)}" for arm in arms}
        lean = {arm: sum(x == arm and uses(case, f[case.b]) for x, f in right) for arm in arms}
        lab = {arm: sum(x == arm and e == "works" for (x, _), e in zip(whole, labs, strict=True)) for arm in arms}
        line = f"{name:13s} at home {passed}, uses A {lean}, lab {lab}"
        cells = {(x, y): table.between(x, y) for x in arms for y in arms}
        for (x, y), got in cells.items():
            line += f" | {x}-{y} {(got == 'works').sum()}/{len(got)}, silent {(got == 'silent').sum()}"
        if all(len(got) for got in cells.values()):
            fit = {k: float((got == "works").mean()) for k, got in cells.items()}
            far = (fit["solo", "solo"] + fit["fork", "fork"] - fit["solo", "fork"] - fit["fork", "solo"]) / 2
            line += f" | distance {far:.2f}"
            tables.append((far, table))
        print(line, flush=True)
        ends = {
            f"{x} {y}": {e: int((got == e).sum()) for e in ("works", "crash", "silent")}
            for (x, y), got in cells.items()
        }
        out[name] = {"repo": case.repo, "passed": passed, "uses": lean, "lab": lab, "ends": ends}
    p = chance([t for _, t in tables], "solo", "fork", np.random.default_rng(0))
    print(f"mean distance {np.mean([d for d, _ in tables]):.3f} over {len(tables)} cases, p {p[0]:.5f}")
    if not only:
        Path(f"results/{log.stem}.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")


def main() -> None:
    if isinstance(sys.stdout, TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    named = sys.argv[-1] == "named"
    match sys.argv[1 : -1 if named else None]:
        case ["clone"]:
            clone()
        case ["spec", name]:
            print(spec(CASES[name], named))
        case ["prompt", name, "solo"]:
            print(prompt(CASES[name], "solo", named=named))
        case ["prompt", name, "fork", "a" | "b" as part]:
            print(prompt(CASES[name], "fork", part, named))
        case ["ask", model, out]:
            ask(model, Path(out), named)
        case ["score", log, *names]:
            score(Path(log), names)
        case ["unsaid", log]:
            unsaid(Path(log))
        case ["control", *names]:
            control(names or list(CASES))
        case _:
            sys.exit(__doc__)


if __name__ == "__main__":
    main()
