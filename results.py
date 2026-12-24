"""
Every number and figure of the paper, computed from the logs.

    python results.py      # writes results/survival.json, paper/numbers.tex and paper/*.pdf
"""

import json
from pathlib import Path
from typing import NamedTuple

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap

from dialect import fits
from follow import UNITS as TURNED_UNITS
from follow import WORDS, follow
from geometry import Table, chance, closes, dialects, tables
from law import survival
from merge import Sandbox, check, load, read_plans
from rehearse import RULES, meet
from score import teams_of
from typecheck import outcome
from units import flips, kept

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


class Pair(NamedTuple):
    """two arms to compare, and where their runs are"""

    logs: list[str]
    x: str = "solo"
    y: str = "fork"
    plans: str = "all"
    lang: str = "python"
    cut: int = 0


OPUS, SONNET = "claude-opus-5-6", "claude-sonnet-5-6"
PAIRS = {
    "Opus": Pair([OPUS]),
    "Sonnet": Pair([SONNET]),
    "Rust": Pair(["opus-rust", "opus-rust-fork"], lang="rust"),
    "OpusCutB": Pair([OPUS, "opus-cuts"], cut=1),
    "OpusCutC": Pair([OPUS, "opus-cuts"], cut=2),
    "Haiku": Pair(["haiku"]),
    "OpusLate": Pair(["opus-late"], "solo-late", "fork-late"),
    "SonnetLate": Pair(["sonnet-late"], "solo-late", "fork-late"),
    "OpusGuess": Pair([OPUS, "opus-guess"], "fork", "guess"),
    "SonnetGuess": Pair([SONNET, "sonnet-guess"], "fork", "guess"),
    "OpusCalm": Pair([OPUS, "opus-calm"], "solo", "calm"),
    "OpusReword": Pair([OPUS, "opus-reword"], "fork", "reword"),
    "OpusFive": Pair([OPUS], plans="five"),
    "OpusPlain": Pair(["opus-plain"], plans="plain"),
    "SonnetFive": Pair([SONNET], plans="five"),
    "SonnetPlain": Pair(["sonnet-plain"], plans="plain"),
}
MEET = ("Opus", "Sonnet", "Rust")  # where agents who hand in several versions are simulated
UNITS = {  # who stores numbers in the unit of the plan: logs with the original demos, with changed ones and with none
    "Opus": (MODELS["Opus"], ["opus-plain"], ["opus-bare"]),
    "Sonnet": (MODELS["Sonnet"], ["sonnet-plain"], ["sonnet-bare"]),
    "Rust": (["opus-rust", "opus-rust-fork"], [], []),
    "Haiku": (["haiku"], [], []),
}
TURNED = {"Opus": (OPUS, "opus-turned"), "Sonnet": (SONNET, "sonnet-turned")}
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


def usable(t: Table, groups: tuple[str, ...]) -> bool:
    """at least two halves that work at home on each side of every group"""
    return all((side == g).sum() >= 2 for side in (t.left, t.right) for g in groups)


def geometry() -> dict[str, Cell | float]:
    """what the matrices of all merges say: dialects, distances, how merges fail, and what rehearsing alone is worth"""
    out, gain, share, rng = {}, {}, {}, np.random.default_rng(0)
    boxes = {"python": Sandbox(), "rust": Sandbox("rust")}
    plans = {"all": read_plans(), "plain": read_plans("plans/plain")}
    plans["five"] = {p: plans["all"][p] for p in plans["plain"]}
    for name, (logs, x, y, which, lang, cut) in PAIRS.items():
        every = tables([f"runs/{log}.jsonl" for log in logs], plans[which], boxes[lang], [x, y], cut)
        every = {p: t for p, t in every.items() if usable(t, (x, y))}
        if name == "Opus":
            draw_dialects(every, ["weather", "genome", "library", "courier"], "dialects")
            draw_dialects(every, list(every), "every-plan")
        fit = {
            (a, b): np.array([(t.fit(a, b) + t.fit(b, a)) / 2 for t in every.values()]) for a in (x, y) for b in (x, y)
        }
        share[name] = {
            kind: dict(zip(every, fit[pair], strict=True))
            for kind, pair in {"Alone": (x, x), "Mixed": (x, y), "Team": (y, y)}.items()
        }
        hard = [t for t in every.values() if t.fits.mean() < 0.95 and not np.isnan(closes(t.fits))]
        pattern = {k.title().replace(", ", ""): v for k, v in dialects(hard, rng).items()}
        both, first, second = chance(every.values(), x, y, rng)
        ends = np.concatenate([t.between(y, y) for t in every.values()])
        out |= {
            f"{name}Plans": len(every),
            f"{name}Hard": len(hard),
            **{f"{name}{k}": mean(v) for k, v in pattern.items()},
            f"{name}StrictPlans": len(pattern["Strict"]),
            f"{name}Alone": mean(fit[x, x]),
            f"{name}Mixed": mean(fit[x, y]),
            f"{name}Team": mean(fit[y, y]),
            f"{name}Distance": mean((fit[x, x] + fit[y, y]) / 2 - fit[x, y]),
            f"{name}Itself": mean(fit[y, y] - fit[x, x]),
            f"{name}Below": mean(np.minimum(fit[x, x], fit[y, y]) - fit[x, y]),
            f"{name}Chance": both,
            f"{name}ChanceFirst": first,
            f"{name}ChanceSecond": second,
            **{f"{name}{end.title()}": int((ends == end).sum()) for end in ("works", "compile", "crash", "silent")},
        }
        gain[name] = fit[y, y] - fit[x, x]
        if name not in MEET:
            continue
        pure = [t.fits[np.ix_(t.left == y, t.right == y)] for t in every.values()]
        for m, word in ((2, "Two"), (4, "Four")):
            if all(min(f.shape) >= 2 * m for f in pure):
                for rule in RULES:
                    got = np.array([meet(f, m, rule, rng) for f in pure])
                    gain[f"{name}{rule.title()}{word}"] = got - fit[y, y]
                    out[f"{name}{rule.title()}{word}"] = mean(got)
                    out[f"{name}{rule.title()}{word}Gain"] = mean(got - fit[y, y])
                tries = np.array([1 - (1 - f.mean()) ** (m * m) for f in pure])
                out[f"{name}Search{word}Extra"] = mean(gain[f"{name}Search{word}"] + fit[y, y] - tries)
    for model in MODELS:
        out[f"{model}ReplyOverGuess"] = mean(gain[f"{model}ReplyFour"] - gain[f"{model}Guess"])
        for kind, late in share[f"{model}Late"].items():
            seen = share[model][kind]
            out[f"{model}Late{kind}Gain"] = mean([late[p] - seen[p] for p in late if p in seen])
    both = tables(
        [f"{m}=runs/{PAIRS[m].logs[0]}.jsonl" for m in MODELS], plans["all"], boxes["python"], ["solo", "fork"]
    )

    def far(a: str, b: str) -> np.ndarray:
        return np.array([(t.fit(a, a) + t.fit(b, b) - t.fit(a, b) - t.fit(b, a)) / 2 for t in both.values()])

    prompt = (far("Opus solo", "Opus fork") + far("Sonnet solo", "Sonnet fork")) / 2
    model = (far("Opus solo", "Sonnet solo") + far("Opus fork", "Sonnet fork")) / 2
    return out | {"ChangePrompt": mean(prompt), "ChangeModel": mean(model), "ChangeGap": mean(prompt - model)}


def units() -> dict[str, dict[str, dict[str, list[int]]]]:
    """
    {model: {demos: {arm: [modules that keep the unit of the plan, modules]}}}. `all` and `none` are on all 15 modules;
    `other`, `plan` and `bare` are on the 8 modules whose demos were changed.
    """
    out = {}
    for model, sets in UNITS.items():
        first, second, bare = (kept([f"runs/{log}.jsonl" for log in logs]) for logs in sets)
        bare = {arm.removesuffix("-bare"): got for arm, got in bare.items()}
        same = set(second["solo"])
        out[model] = {
            demos: {
                arm: [f([x for m, v in got.items() if m in only for x in v]) for f in (sum, len)]
                for arm, got in arms.items()
            }
            for demos, arms, only in (
                ("all", first, flips().keys()),
                ("none", bare, flips().keys()),
                ("other", first, same),
                ("plan", second, same),
                ("bare", bare, same),
            )
        }
    return out


def copied() -> dict[str, dict[str, dict[str, list[int]]]]:
    """{model: {what and which demos: {arm: [modules that use the new noun or unit, modules]}}}"""
    out = {}
    for model, logs in TURNED.items():
        out[model] = {}
        for demos, log in zip(("old", "new"), logs, strict=True):
            for what, parts in (("words", WORDS), ("units", TURNED_UNITS)):
                found = {
                    arm: [new for part in parts for _, new in got[part]]
                    for arm, got in follow([f"runs/{log}.jsonl"]).items()
                }
                out[model][what + demos] = {arm: [sum(v), len(v)] for arm, v in found.items()}
    return out


def draw_units(count: dict) -> None:
    """the same modules under three prompts that differ only in the test"""
    fig, axes = plt.subplots(1, 2, figsize=(5.5, 2.1), sharey=True, layout="constrained")
    shown = ("bare", "plan", "other")
    for ax, model in zip(axes, MODELS, strict=True):
        for arm, color, name, side in (("solo", ORANGE, "works alone", -0.18), ("fork", BLUE, "in a blind team", 0.18)):
            y = [count[model][demos][arm][0] / count[model][demos][arm][1] for demos in shown]
            ax.bar([i + side for i in range(3)], y, 0.32, color=color, label=name)
            for i, v in enumerate(y):
                ax.annotate(
                    f"{v:.0%}", (i + side, v), (0, 2), textcoords="offset points", ha="center", color=INK, fontsize=7
                )
        ax.set_ylim(0, 1.12)
        ax.set_yticks([0, 0.5, 1], ["0", "50%", "100%"])
        ax.set_xticks(range(3), ["no\ntest", "test in the\nplan's unit", "test in\nanother unit"])
        ax.grid(axis="y", color="#e6e6e6", lw=0.6)
        ax.set_axisbelow(True)
        ax.tick_params(length=0, colors=GREY)
        ax.spines[:].set_visible(False)
        ax.set_title(f"{model} 5.6", loc="left", fontsize=9, color=INK)
    fig.supylabel("code keeps the plan's unit", fontsize=8, color=GREY)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center", ncols=2, frameon=False)
    fig.savefig("paper/units.pdf")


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


def draw_dialects(every: dict[str, Table], show: list[str], name: str) -> None:
    """the raw merges of some plans; runs that fit the same partners stand next to each other"""
    high = len(show) // 4
    fig, axes = plt.subplots(high, 4, figsize=(5.5, 0.35 + 1.4 * high), layout="constrained")
    for i, (ax, p) in enumerate(zip(axes.flat, show, strict=True)):
        t = every[p]
        rows, cols = (by_dialect(m, side == "fork") for m, side in ((t.fits, t.left), (t.fits.T, t.right)))
        ax.imshow(t.fits[np.ix_(rows, cols)], cmap=ListedColormap(["#eeeeee", BLUE]), vmin=0, vmax=1)
        ends = []
        for side, line in ((t.left, ax.axhline), (t.right, ax.axvline)):
            alone = int((side == "solo").sum())
            line(alone - 0.5, color=ORANGE, lw=1.2)
            ends.append([alone / 2 - 0.5, (alone + len(side)) / 2 - 0.5])
        ax.set_yticks(ends[0], ["alone", "team"] if i % 4 == 0 else ["", ""])
        ax.set_xticks(ends[1], ["alone", "team"] if i >= len(show) - 4 else ["", ""])
        ax.tick_params(length=0, colors=GREY)
        ax.spines[:].set_visible(False)
        ax.set_title(p, loc="left", fontsize=8.5, color=INK)
    fig.supxlabel("second half", fontsize=8, color=GREY)
    fig.supylabel("first half", fontsize=8, color=GREY)
    fig.savefig(f"paper/{name}.pdf")


def by_dialect(fits: np.ndarray, team: np.ndarray) -> list[int]:
    """solo runs first; inside an arm the halves with the most partners first, and equal rows together"""
    return sorted(range(len(fits)), key=lambda i: (team[i], -fits[i].sum(), tuple(-fits[i])))


def numbers(by: dict, extra: dict, shape: dict, count: dict, taken: dict) -> str:
    """LaTeX macros, so that no number in the text is typed by hand"""
    out = {}

    def put(name: str, cell: Cell) -> None:
        value, low, high = (f"{round(x, 2) + 0.0:.2f}" for x in cell)  # adding zero turns -0.0 into 0.0
        out[name], out[name + "CI"] = value, f"{value} [{low}, {high}]"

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
    for k, v in shape.items():
        if isinstance(v, tuple):
            put(f"Geo{k}", v)
        else:
            out[f"Geo{k}"] = (f"{v:.2f}" if v > 0.01 else f"{v:.5f}") if isinstance(v, float) else f"{v:,}"
    for kind, model, demos in [("Unit", *x) for x in count.items()] + [("Copy", *x) for x in taken.items()]:
        for which, arms in demos.items():
            for arm, (n, total) in arms.items():
                if total:
                    out[f"{kind}{model}{which.title()}{arm.title()}"] = f"{n} of {total}"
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
    shape, count, taken = geometry(), units(), copied()
    out = json.dumps({"by plan": by_plan, "extra": extra, "geometry": shape, "units": count, "copied": taken}, indent=1)
    Path("results/survival.json").write_text(out, encoding="utf-8", newline="\n")
    Path("paper/numbers.tex").write_text(numbers(by_plan, extra, shape, count, taken), encoding="utf-8", newline="\n")
    draw_arms(by_plan)
    draw_plans(by_plan)
    draw_contracts(by_plan)
    draw_units(count)
    print({k: round(v, 3) for k, v in extra.items()})


if __name__ == "__main__":
    main()
