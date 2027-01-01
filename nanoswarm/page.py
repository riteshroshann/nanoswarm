"""
Every number on the web page, read from the logs and the stored results.

    python nanoswarm/page.py  # writes site/data.json
"""

import csv
import json
import re
from pathlib import Path
from statistics import mean, median

import numpy as np

from outside import MODELS, distance
from results import mean as resampled

RESULTS = Path("results")
RUNS = Path("runs")
PILOT = Path("cooperbench-told-pilot/results/batch")
LIBRARIES = {
    "go_chi": "chi",
    "pallets_click": "click",
    "pallets_jinja": "jinja",
    "samuelcolvin_dirty_equals": "dirty-equals",
}


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def ranked(alone: list[float], team: list[float], mixed: list[float]) -> list[dict]:
    """each curve sorted on its own, so x is a share of the problems and not one problem"""
    rows = zip(*(sorted(v, reverse=True) for v in (alone, team, mixed)), strict=True)
    last = len(alone) - 1
    return [
        {"x": 100 * i / last, "alone": 100 * a, "team": 100 * t, "mixed": 100 * m} for i, (a, t, m) in enumerate(rows)
    ]


def smoothed(rows: list[dict], width: float) -> list[dict]:
    """
    A ranking is a staircase, so every point is averaged with its neighbours, `width` in percent of the ranking. The
    window narrows to nothing at the two ends, so both ends stay where they were measured.
    """
    x = np.linspace(0, 100, 201)
    edge = np.minimum(x, 100 - x)
    wide = width * (1 - np.exp(-edge / (2.5 * width))) + 1e-3
    bell = np.exp(-0.5 * ((x[:, None] - x) / wide[:, None]) ** 2) * (np.abs(x[:, None] - x) <= edge[:, None] + 1e-9)
    bell /= bell.sum(axis=1, keepdims=True)
    at = [r["x"] for r in rows]
    curves = {k: bell @ np.interp(x, at, [r[k] for r in rows]) for k in ("alone", "team", "mixed")}
    return [{"x": float(v)} | {k: float(c[n]) for k, c in curves.items()} for n, v in enumerate(x)]


def contests() -> dict:
    out = {}
    for model, log in (("opus", "contests"), ("sonnet", "contests-sonnet")):
        d = read(RESULTS / f"{log}.json")
        cell = d["pairs"]["told"]["per problem"]
        mixed = [mean(p) for p in zip(cell["solo told"], cell["told solo"], strict=True)]
        rows = ranked(cell["solo solo"], cell["told told"], mixed)
        arms = {a: [d["arms"][a]["passed"], d["arms"][a]["tried"]] for a in ("solo", "told")}
        out[model] = {
            "ranked": rows,
            "curve": smoothed(rows, 7),
            "merge": [[100 * v for v in resampled(c)] for c in (cell["solo solo"], cell["told told"], mixed)],
            "gap": [100 * float(v) for v in distance(d["pairs"]["told"], "told")],
            "problems": len(mixed),
            "pass": arms,
        }
    search = read(RESULTS / "contests.json")["arms"]
    out["search"] = {a: [search[a]["search"], search[a]["solvers"]] for a in ("solo", "part", "told", "fork")}
    return out


def density(values: list[int], grid: np.ndarray) -> list[float]:
    """Gaussian kernel, a third wider than Silverman's rule"""
    v = np.asarray(values, dtype=float)
    spread = min(v.std(ddof=1), np.subtract(*np.percentile(v, [75, 25])) / 1.34)
    width = 1.2 * spread * len(v) ** -0.2
    bumps = np.exp(-0.5 * ((grid[:, None] - v) / width) ** 2)
    return (bumps.mean(axis=1) / (width * np.sqrt(2 * np.pi))).tolist()


def tokens() -> dict:
    out = {}
    grid = np.linspace(0, 1600, 81)
    for model, log in (("opus", "contests"), ("sonnet", "contests-sonnet")):
        runs = [json.loads(line) for line in (RUNS / f"{log}.jsonl").read_text(encoding="utf-8").splitlines()]
        arm = {a: [r["tokens"] for r in runs if r["arm"] == a] for a in ("solo", "told")}
        curves = zip(grid.tolist(), density(arm["solo"], grid), density(arm["told"], grid), strict=True)
        out[model] = {
            "curve": [{"x": x, "alone": 1000 * a, "team": 1000 * t} for x, a, t in curves],
            "mean": [mean(arm["solo"]), mean(arm["told"])],
            "runs": [len(arm["solo"]), len(arm["told"])],
            "beyond": [sum(t > 1600 for t in arm[a]) for a in ("solo", "told")],
        }
    return out


def plans() -> dict:
    d = read(RESULTS / "survival.json")
    by, geometry = d["by plan"], d["geometry"]
    out: dict = {}
    for model in ("Opus", "Sonnet"):
        cells = [list(by[f"{model} {pair}"].values()) for pair in ("solo solo", "fork fork", "solo fork")]
        rows = ranked(*cells)
        out[model.lower()] = {"ranked": rows, "curve": smoothed(rows, 8), "merge": [100 * mean(c) for c in cells]}
    out["table"] = {
        m.lower(): {k.lower(): [100 * v for v in geometry[f"{m}{k}"]] for k in ("Alone", "Team", "Mixed", "Distance")}
        for m in ("Opus", "Rust", "Sonnet", "Haiku")
    }
    out["contract"] = []
    for key, label in (("none", "nothing"), ("signatures", "signatures"), ("reference", "+ units, returns")):
        works, silent, crash = (100 * mean(by[f"{key} 8{end}"].values()) for end in ("", " silent", " crash"))
        out["contract"].append({"x": label, "works": works, "silent": silent, "crash": crash})
    return out


def repos() -> dict:
    """team authors of the second module who do not use the first one"""
    out = {}
    for name, file in (("open", "repos"), ("named", "repos-named")):
        uses = [pair["uses"] for pair in read(RESULTS / f"{file}.json").values()]
        out[name] = {arm: [8 * len(uses) - sum(u[arm] for u in uses), 8 * len(uses)] for arm in ("solo", "fork")}
    return out


def layers() -> dict:
    """patch one place at one layer from the other prompt: how much of the effect on the unit comes with it"""
    out = {}
    for key, name in MODELS.items():
        cases = read(RESULTS / f"inside/{key}-unit.json")["unit"]
        effect = mean(c["lean"][0] - c["lean"][1] for c in cases)
        share = {g: np.mean([c["patch"][g] for c in cases], axis=0) * 100 / effect for g in ("word", "line", "number")}
        cut = {
            k: 100 * mean(a - b for a, b in (c["cut"][k] for c in cases)) / effect
            for k in ("number", "number, line", "control")
        }
        rows = zip(cases[0]["depth"], share["word"], share["line"], share["number"], strict=True)
        out[key] = {
            "name": name,
            "curve": [{"x": x, "word": float(w), "line": float(ln), "number": float(n)} for x, w, ln, n in rows],
            "cut": cut,
        }
    return out


def feature(name: str) -> tuple[str, int, int]:
    """go_chi_task/26/3 or go_chi_task-26-3: the library, the task, the feature"""
    library, task, number = re.split(r"_task[/-]|[/-](?=\d+$)", name)
    return LIBRARIES[library], int(task), int(number)


def label(name: str) -> str:
    return "{} {}, feature {}".format(*feature(name))


def pilot() -> dict:
    with (PILOT / "table.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    arm = {a: {r["feature"]: r for r in rows if r["arm"] == a} for a in ("untold", "told")}
    order = sorted(arm["untold"], key=lambda f: int(arm["untold"][f]["output_tokens"]))
    curve = [
        {"x": i + 1, "feature": label(f)}
        | {k: int(arm[a][f]["output_tokens"]) for k, a in (("alone", "untold"), ("team", "told"))}
        for i, f in enumerate(order)
    ]
    summary = read(PILOT / "summary.json")
    count = {k: [summary[k]["untold"], summary[k]["told"]] for k in ("passed", "tested_after_last_edit")}
    count["mentions"] = [summary["mentions_other_agent"][a] for a in ("untold", "told")]
    middle = {
        k: [median(float(r[k]) for r in arm[a].values()) for a in ("untold", "told")]
        for k in ("steps", "output_tokens", "cost_usd", "seconds")
    }
    change = {k: [summary[k]["median_change"], *summary[k]["interval_over_features"]] for k in middle}
    return {"curve": curve, "count": count, "median": middle, "change": change}


def index() -> dict:
    """what there is to link to"""
    logs = {p.name: len(p.read_text(encoding="utf-8").splitlines()) for p in sorted(RUNS.glob("*.jsonl"))}
    found = [p.name.removesuffix("-told") for p in (PILOT.parent / "runs").glob("*-told")]
    runs = [{"name": label(f), "folder": f} for f in sorted(found, key=feature)]
    return {"logs": logs, "runs": runs, "plans": sorted(p.stem for p in Path("plans").glob("*.md"))}


def rounded(o: object) -> object:
    if isinstance(o, dict):
        return {k: rounded(v) for k, v in o.items()}
    if isinstance(o, list):
        return [rounded(v) for v in o]
    return round(float(o), 4) if isinstance(o, float) else o


def main() -> None:
    parts = (contests, tokens, plans, repos, layers, pilot, index)
    data = {part.__name__: part() for part in parts}
    Path("site/data.json").write_text(json.dumps(rounded(data), indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
