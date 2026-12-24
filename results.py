"""
Every number and figure of the paper, computed from the logs.

    python results.py      # writes results/survival.json, paper/numbers.tex and paper/*.pdf
"""

import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

from dialect import fits
from law import survival
from merge import Sandbox, check, load, read_plans
from score import teams_of
from typecheck import outcome

ARMS = {
    "solo": "works alone,\nwrites everything",
    "told": "told about a team,\nwrites everything",
    "part": "no team mentioned,\nwrites a part",
    "fork": "told about a team,\nwrites a part",
}
MODELS = {
    "Opus": ["claude-opus-5-6", "opus-told", "opus-part"],
    "Sonnet": ["claude-sonnet-5-6", "sonnet-told", "sonnet-part"],
}
BLUE, ORANGE, INK, GREY = "#257de0", "#f47230", "#191919", "#666666"
Cell = tuple[float, float, float]


def mean(values) -> Cell:
    """mean over plans and a 95 percent interval from drawing the plans again"""
    x = np.array(values)
    again = x[np.random.default_rng(0).integers(len(x), size=(10000, len(x)))].mean(1)
    low, high = np.percentile(again, [2.5, 97.5])
    return float(x.mean()), float(low), float(high)


def measure() -> tuple[dict, dict]:
    plans, sandbox = read_plans(), Sandbox()
    by_plan, extra = {}, {}
    for model, logs in MODELS.items():
        groups, alive = fits([f"runs/{x}.jsonl" for x in logs], plans, sandbox)
        extra[f"{model} runs"] = sum(len(r) for g in groups.values() for r in g.values())
        for (x, y, p), v in alive.items():
            by_plan.setdefault(f"{model} {x} {y}", {})[p] = by_plan.setdefault(f"{model} {y} {x}", {})[p] = v
    for name, log, pinned in (
        ("none", "claude-opus-5-6", False),
        ("reference", "opus-pinned", True),
        ("lead 0", "opus-led-0", True),
        ("lead 1", "opus-led-1", True),
    ):
        runs = load(f"runs/{log}.jsonl", plans, sandbox)
        extra[f"{name} home"] = float(np.mean([ok for r in runs for ok in r.home.values()]))
        for n in (2, 8):
            teams = {p: t for (k, p, w), t in teams_of(plans, runs, 200, pinned).items() if (k, w) == ("fork", n)}
            check([t for some in teams.values() for t in some], sandbox)
            if teams:
                by_plan[f"{name} {n}"] = {p: survival(t)[0] for p, t in teams.items()}
                dead = [outcome(t) for some in teams.values() for t in some if not t.alive]
                extra[f"{name} {n} silent"] = dead.count("silent") / len(dead) if dead else 0
    leads = by_plan["lead 0 8"], by_plan["lead 1 8"]
    by_plan["lead 8"] = {p: (leads[0][p] + leads[1][p]) / 2 for p in leads[0] if p in leads[1]}
    return by_plan, extra


def style(ax, labels: list[str]) -> None:
    ax.set_yticks(range(len(labels)), labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 1.02)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1], ["0", "25%", "50%", "75%", "100%"])
    ax.grid(axis="x", color="#e6e6e6", lw=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, colors=GREY)
    ax.tick_params(axis="y", colors=INK)
    ax.spines[:].set_visible(False)


def dot(ax, y: float, cell: Cell, color: str, label: str = "") -> None:
    value, low, high = cell
    ax.plot([low, high], [y, y], color=color, lw=1.6, solid_capstyle="round", alpha=0.45)
    ax.plot(value, y, "o", color=color, ms=6, mec="white", mew=0.8, label=label or None)


def draw_arms(by: dict) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(5.5, 2.5), sharey=True, layout="constrained")
    for ax, model in zip(axes, MODELS, strict=True):
        for i, arm in enumerate(ARMS):
            own, team = (mean(list(by[f"{model} {arm} {other}"].values())) for other in (arm, "fork"))
            if arm != "fork":
                dot(ax, i + 0.17, own, ORANGE, "with a half of its own kind" if not i else "")
            dot(ax, i - 0.17 * (arm != "fork"), team, BLUE, "with a half from a real blind team" if not i else "")
            ax.annotate(f"{team[0]:.0%}", (team[0], i - 0.17 * (arm != "fork")), (0, 5), textcoords="offset points",
                        ha="center", color=INK, fontsize=7.5)  # fmt: skip
        style(ax, list(ARMS.values()))
        ax.set_ylim(3.5, -0.62)
        ax.set_title(f"{model} 5.6", loc="left", fontsize=9, color=INK)
    fig.supxlabel("merges in which every demo still passes", fontsize=8, color=GREY)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center", ncols=2, frameon=False)
    fig.savefig("paper/arms.pdf")


def draw_plans(by: dict) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(5.5, 3.1), sharey=True, layout="constrained")
    order = sorted(by["Opus solo fork"], key=lambda p: by["Opus solo fork"][p] - by["Opus fork fork"][p])
    for ax, model in zip(axes, MODELS, strict=True):
        for i, p in enumerate(order):
            mixed, pure = by[f"{model} solo fork"][p], by[f"{model} fork fork"][p]
            ax.plot([mixed, pure], [i, i], color="#cccccc", lw=1.6, zorder=1)
            ax.plot(
                pure, i, "o", color=BLUE, ms=6, mec="white", mew=0.8, label=None if i else "team half with team half"
            )
            ax.plot(
                mixed,
                i,
                "D",
                color=ORANGE,
                ms=4.5,
                mec="white",
                mew=0.6,
                label=None if i else "solo half with team half",
            )
        style(ax, order)
        ax.set_title(f"{model} 5.6", loc="left", fontsize=9, color=INK)
    fig.supxlabel("merges in which every demo still passes", fontsize=8, color=GREY)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center", ncols=2, frameon=False)
    fig.savefig("paper/plans.pdf")


def draw_contracts(by: dict) -> None:
    rows = {"none 2": "2 agents, no contract", "reference 2": "2 agents, reference contract",
            "none 8": "8 agents, no contract", "lead 8": "8 agents, a lead's contract",
            "reference 8": "8 agents, reference contract"}  # fmt: skip
    fig, ax = plt.subplots(figsize=(4.4, 1.9), layout="constrained")
    for i, k in enumerate(rows):
        cell = mean(list(by[k].values()))
        dot(ax, i, cell, BLUE)
        ax.annotate(f"{cell[0]:.0%}", (cell[0], i), (0, 5), textcoords="offset points", ha="center", fontsize=7.5)
    style(ax, list(rows.values()))
    ax.set_ylim(4.5, -0.75)
    ax.set_xlabel("merges in which every demo still passes", fontsize=8, color=GREY)
    fig.savefig("paper/contracts.pdf")


def numbers(by: dict, extra: dict) -> str:
    """LaTeX macros, so that no number in the text is typed by hand"""
    out = {}

    def put(name: str, cell: Cell) -> None:
        out[name] = f"{cell[0]:.2f}"
        out[name + "CI"] = f"{cell[0]:.2f} [{cell[1]:.2f}, {cell[2]:.2f}]"

    for model in MODELS:
        g = {k: np.array(list(by[f"{model} {k}"].values())) for k in
             ("solo solo", "solo fork", "fork fork", "told told", "told fork", "part part", "part fork")}  # fmt: skip
        for k, v in g.items():
            put(model + k.title().replace(" ", ""), mean(v))
        put(model + "Split", mean((g["solo solo"] + g["fork fork"]) / 2 - g["solo fork"]))
        put(model + "ToldGain", mean(g["told fork"] - g["solo fork"]))
        put(model + "PartGain", mean(g["part fork"] - g["solo fork"]))
        real = g["fork fork"]
        guess = (real.sum() - real) / (len(real) - 1)
        for k, v in {"Solo": g["solo solo"], "Told": g["told told"], "Part": g["part part"], "Mean": guess}.items():
            put(f"{model}Miss{k}", mean(abs(v - real)))
            put(f"{model}MissGain{k}", mean(abs(g["solo solo"] - real) - abs(v - real)))
    for k, name in {"none 2": "NoneTwo", "none 8": "NoneEight", "reference 2": "RefTwo", "reference 8": "RefEight",
                    "lead 8": "LeadEight", "lead 0 8": "LeadA", "lead 1 8": "LeadB"}.items():  # fmt: skip
        put(name, mean(list(by[k].values())))
    out |= {"SilentTwo": f"{extra['none 2 silent']:.0%}", "SilentEight": f"{extra['none 8 silent']:.0%}"}
    out["PerfectLead"] = str(sum(v == 1 for v in by["lead 8"].values()))
    return "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n".replace("%", "\\%") for k, v in out.items())


def main() -> None:
    mpl.rcParams |= {
        "font.family": "Arial",
        "font.size": 8,
        "pdf.fonttype": 42,
        "legend.fontsize": 8,
        "figure.constrained_layout.wspace": 0.08,
    }
    by_plan, extra = measure()
    out = json.dumps({"by plan": by_plan, "extra": extra}, indent=1)
    Path("results/survival.json").write_text(out, encoding="utf-8", newline="\n")
    Path("paper/numbers.tex").write_text(numbers(by_plan, extra), encoding="utf-8", newline="\n")
    draw_arms(by_plan)
    draw_plans(by_plan)
    draw_contracts(by_plan)
    print({k: round(v, 3) for k, v in extra.items()})


if __name__ == "__main__":
    main()
