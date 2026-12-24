"""
Every number and figure of the paper, computed from the logs.

    python results.py      # writes results/survival.json, paper/numbers.tex and paper/*.pdf
"""

import json
from pathlib import Path
from statistics import fmean
from typing import NamedTuple

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

from causes import broken
from dialect import fits
from follow import UNITS as TURNED_UNITS
from follow import WORDS, follow
from geometry import Table, chance, closes, dialects, tables
from law import survival
from merge import Sandbox, check, load, read_plans
from names import borrowed
from rehearse import RULES, meet
from score import teams_of
from units import flips, kept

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
    "OpusNamed": Pair(["opus-named"], "solo-named", "fork-named"),
    "OpusGuess": Pair([OPUS, "opus-guess"], "fork", "guess"),
    "SonnetGuess": Pair([SONNET, "sonnet-guess"], "fork", "guess"),
    "OpusCalm": Pair([OPUS, "opus-calm"], "solo", "calm"),
    "OpusReword": Pair([OPUS, "opus-reword"], "fork", "reword"),
    "OpusFive": Pair([OPUS], plans="five"),
    "OpusPlain": Pair(["opus-plain"], plans="plain"),
    "SonnetFive": Pair([SONNET], plans="five"),
    "SonnetPlain": Pair(["sonnet-plain"], plans="plain"),
}
FIT = {  # the rows of the main figure
    "Opus 5.6": {"Opus": "first cut", "OpusCutB": "second cut", "OpusCutC": "third cut", "Rust": "in Rust"},
    "Other models": {"Sonnet": "Sonnet 5.6", "Haiku": "Haiku 5.5"},
    "Tests written after the code": {"OpusLate": "Opus 5.6", "SonnetLate": "Sonnet 5.6"},
}
WORDED = {  # whose words are the names of functions made of?
    "Opus": ([OPUS], "solo", "fork"),
    "OpusTold": ([OPUS, "opus-told"], "solo", "told"),
    "OpusPart": ([OPUS, "opus-part"], "solo", "part"),
    "OpusBare": (["opus-bare"], "solo-bare", "fork-bare"),
    "Rust": (["opus-rust", "opus-rust-fork"], "solo", "fork"),
    "Sonnet": ([SONNET], "solo", "fork"),
    "SonnetBare": (["sonnet-bare"], "solo-bare", "fork-bare"),
    "Haiku": (["haiku"], "solo", "fork"),
}
MEET = ("Opus", "Sonnet", "Rust")  # where agents who hand in several versions are simulated
UNITS = {  # who stores numbers in the unit of the plan: logs with the original demos, with changed ones and with none
    "Opus": (MODELS["Opus"], ["opus-plain"], ["opus-bare"]),
    "Sonnet": (MODELS["Sonnet"], ["sonnet-plain"], ["sonnet-bare"]),
    "Rust": (["opus-rust", "opus-rust-fork"], [], []),
    "Haiku": (["haiku"], [], []),
}
TURNED = {"Opus": (OPUS, "opus-turned"), "Sonnet": (SONNET, "sonnet-turned")}
BLUE, ORANGE, WRONG, SLATE, INK, GREY = "#1f5490", "#b5541c", "#8f1d3f", "#d6d3cb", "#1a1a1a", "#5c5a55"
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
        ("none", OPUS, False),
        ("signatures", "opus-named", False),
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
                for end in ("silent", "crash"):
                    by_plan[f"{name} {n} {end}"] = {p: fmean(t.end == end for t in some) for p, some in teams.items()}
                dead = [t.end for some in teams.values() for t in some if not t.alive]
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
            **{f"{name}{k}": mean(v) for k, v in pattern.items() if len(v)},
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
        gaps = {
            name: {p: (v["Alone"][p] + v["Team"][p]) / 2 - v["Mixed"][p] for p in v["Mixed"]}
            for name, v in share.items()
            if name in (model, f"{model}Late")
        }
        out[f"{model}LateDistanceGain"] = mean([gaps[f"{model}Late"][p] - gaps[model][p] for p in gaps[f"{model}Late"]])
    both = tables(
        [f"{m}=runs/{PAIRS[m].logs[0]}.jsonl" for m in MODELS], plans["all"], boxes["python"], ["solo", "fork"]
    )

    def far(a: str, b: str) -> np.ndarray:
        return np.array([(t.fit(a, a) + t.fit(b, b) - t.fit(a, b) - t.fit(b, a)) / 2 for t in both.values()])

    prompt = (far("Opus solo", "Opus fork") + far("Sonnet solo", "Sonnet fork")) / 2
    model = (far("Opus solo", "Sonnet solo") + far("Opus fork", "Sonnet fork")) / 2
    return out | {"ChangePrompt": mean(prompt), "ChangeModel": mean(model), "ChangeGap": mean(prompt - model)}


def words() -> dict[str, Cell]:
    """how many function names are made of the words of the plan, in two arms, and the difference"""
    out = {}
    for name, (logs, x, y) in WORDED.items():
        got = borrowed([f"runs/{log}.jsonl" for log in logs])
        one, two = (np.array(list(got[arm].values())) for arm in (x, y))
        out |= {f"{name}WordsAlone": mean(one), f"{name}WordsTeam": mean(two), f"{name}WordsGain": mean(two - one)}
    return out


def blame() -> dict[str, float]:
    """the share of failed mixed merges that has each cause"""
    out, sandbox = {}, Sandbox()
    for name, log, x, y in (("Opus", OPUS, "solo", "fork"), ("OpusLate", "opus-late", "solo-late", "fork-late")):
        dead = broken([f"runs/{log}.jsonl"], x, y, sandbox)
        out |= {
            f"{name}By{cause.title()}": sum(cause in found for found in dead) / len(dead)
            for cause in ("name", "arguments", "shape", "value")
        }
    return out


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
            percent = [("trains", "railcards"), ("garage", "membership")]
            for what, parts in (("words", WORDS), ("units", TURNED_UNITS), ("percent", percent)):
                found = {
                    arm: [new for part in parts for _, new in got[part]]
                    for arm, got in follow([f"runs/{log}.jsonl"]).items()
                }
                out[model][what + demos] = {arm: [sum(v), len(v)] for arm, v in found.items()}
    return out


def look() -> None:
    """the typeface and the quiet frame of every chart; they are drawn as wide as the text, so sizes are true"""
    for file in Path("paper/fonts").glob("*.ttf"):
        font_manager.fontManager.addfont(file)
    mpl.rcParams |= {
        "font.family": "EB Garamond",
        "font.size": 10,
        "text.color": INK,
        "axes.titlesize": 11,
        "axes.titlecolor": INK,
        "axes.edgecolor": INK,
        "axes.linewidth": 0.5,
        "xtick.direction": "in",
        "xtick.major.width": 0.5,
        "legend.fontsize": 10,
        "ytick.alignment": "center",
        "pdf.fonttype": 42,
        "figure.constrained_layout.wspace": 0.08,
    }


def draw_units(count: dict) -> None:
    """the same modules under three prompts that differ only in the test"""
    fig, axes = plt.subplots(1, 2, figsize=(6, 2.6), sharey=True, layout="constrained")
    shown = ("bare", "plan", "other")
    for i_model, (ax, model) in enumerate(zip(axes, MODELS, strict=True)):
        for arm, color, name, side in (("solo", ORANGE, "works alone", -0.18), ("fork", BLUE, "in a blind team", 0.18)):
            y = [count[model][demos][arm][0] / count[model][demos][arm][1] for demos in shown]
            ax.bar([i + side for i in range(3)], y, 0.32, color=color, label=name)
            for i, v in enumerate(y):
                ax.annotate(
                    f"{v:.0%}", (i + side, v), (0, 2), textcoords="offset points", ha="center", color=INK, fontsize=9.5
                )
        ax.set_ylim(0, 1.12)
        ax.set_yticks([0, 0.5, 1], ["0", "50%", "100%"])
        ax.set_xticks(range(3), ["no\ntest", "test in the\nplan\u2019s unit", "test in\nanother unit"])
        frame(ax)
        ax.tick_params(axis="x", length=0)
        heading(ax, i_model, f"{model} 5.6")
    fig.supylabel("code keeps the plan\u2019s unit", fontsize=10, color=INK)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center", ncols=2, frameon=False)
    save(fig, "units", picture=True)


def heading(ax, i: int, text: str, pad: float = 6) -> None:
    ax.set_title(f"({'abcd'[i]}) {text}", loc="left", style="italic", pad=pad)


def frame(ax) -> None:
    """one fine line under the data, with its ticks inside"""
    ax.set_axisbelow(True)
    ax.spines[["top", "left", "right"]].set_visible(False)
    ax.tick_params(colors=INK)
    ax.tick_params(axis="y", length=0)
    ax.tick_params(axis="x", length=3)


def style(ax, labels: list[str]) -> None:
    ax.set_yticks(range(len(labels)), labels)
    ax.invert_yaxis()
    ax.set_xlim(-0.02, 1.02)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1], ["0", "0.25", "0.5", "0.75", "1"])
    frame(ax)


def save(fig, name: str, picture: bool = False) -> None:
    """the chart for the paper, without a date so that the same numbers give the same file, and one for the README"""
    fig.savefig(f"paper/{name}.pdf", metadata={"CreationDate": None})
    if picture:
        fig.savefig(f"paper/{name}.png", dpi=288)


def draw_fit(shape: dict) -> None:
    """the main result under every condition"""
    fig, ax = plt.subplots(figsize=(6, 4.1), layout="constrained")
    y, places, names = 0.0, [], []
    for title, rows in FIT.items():
        ax.annotate(title, (0, y), (-4, 0), textcoords="offset points", ha="right", va="center", color=INK,
                    fontsize=10.5, style="italic", annotation_clip=False)  # fmt: skip
        for name, label in rows.items():
            y += 1
            alone, mixed, team = (shape[f"{name}{kind}"] for kind in ("Alone", "Mixed", "Team"))
            ax.axhline(y, xmax=0.88, color=SLATE, lw=0.4, zorder=0)
            for (value, low, high), mark, color, size, lift in (
                (alone, "o", ORANGE, 5.5, -0.25),
                (team, "o", BLUE, 5.5, 0.0),
                (mixed, "D", INK, 4.8, 0.25),
            ):
                ax.plot([low, high], [y + lift] * 2, color=color, lw=0.9, alpha=0.8, zorder=1, solid_capstyle="round")
                ax.plot(value, y + lift, mark, color=color, ms=size, mec="white", mew=0.7, zorder=2)
            gap = shape[f"{name}Distance"][0]
            ax.annotate(f"{gap:.2f}", (0.9, y), ha="center", va="center", color=INK, fontsize=10)
            places.append(y)
            names.append(label)
        y += 1.25
    style(ax, names)
    ax.set_yticks(places, names)
    ax.set_ylim(y - 0.6, -0.6)
    ax.annotate("distance", (0.9, 0), ha="center", va="center", color=INK, fontsize=10.5, style="italic")
    ax.set_xlim(-0.01, 0.95)
    ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8], ["0", "0.2", "0.4", "0.6", "0.8"])
    ax.set_xlabel("share of merges in which every test still passes", fontsize=10, color=INK)
    marks = [
        Line2D([], [], ls="", marker=m, color=c, ms=s, mec="white", label=name)
        for m, c, s, name in (
            ("o", ORANGE, 6.5, "both halves written alone"),
            ("o", BLUE, 6.5, "both in a blind team"),
            ("D", INK, 5, "one of each"),
        )
    ]
    fig.legend(handles=marks, loc="outside upper center", ncols=3, frameon=False)
    save(fig, "fit")


def draw_plans(by: dict) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(6, 3.9), sharey=True, layout="constrained")
    order = sorted(by["Opus solo fork"], key=lambda p: by["Opus solo fork"][p] - by["Opus fork fork"][p])
    for i_model, (ax, model) in enumerate(zip(axes, MODELS, strict=True)):
        for i, p in enumerate(order):
            mixed, pure = by[f"{model} solo fork"][p], by[f"{model} fork fork"][p]
            ax.plot([mixed, pure], [i, i], color=GREY, lw=0.6, zorder=1)
            ax.plot(
                pure, i, "o", color=BLUE, ms=8, mec="white", mew=0.7, label=None if i else "team half with team half"
            )
            ax.plot(
                mixed,
                i,
                "D",
                color=INK,
                ms=4.5,
                mec="white",
                mew=0.6,
                label=None if i else "solo half with team half",
            )
        style(ax, order)
        heading(ax, i_model, f"{model} 5.6")
    fig.supxlabel("share of merges in which every test still passes", fontsize=10, color=INK)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center", ncols=2, frameon=False)
    save(fig, "plans")


def draw_contracts(by: dict) -> None:
    """how merges end when the agents share nothing, only signatures, or whole interface lines"""
    rows = {"none": "nothing", "signatures": "signatures only", "reference": "signatures, units\nand return values"}
    fig, axes = plt.subplots(1, 2, figsize=(6, 2.4), sharey=True, layout="constrained")
    for i_size, (ax, n) in enumerate(zip(axes, (2, 8), strict=True)):
        for i, k in enumerate(rows):
            left = 0.0
            silent, crash = (float(np.mean(list(by[f"{k} {n} {end}"].values()))) for end in ("silent", "crash"))
            for value, color, ink in (
                (1 - silent - crash, INK, "white"),
                (crash, SLATE, INK),
                (silent, WRONG, "white"),
            ):
                ax.barh(i, value, left=left, height=0.62, color=color, edgecolor="white", lw=1)
                if value > 0.004:  # a label that does not fit stands above its bar
                    if value > 0.12:
                        x, y, align = left + value / 2, i, "center"
                    else:
                        x, y, align, ink = (
                            (left, i - 0.44, "left", WRONG)
                            if color == WRONG
                            else (left + 0.75 * value, i - 0.44, "right", GREY)
                        )
                    ax.annotate(f"{value:.2f}", (x, y), ha=align, va="center", color=ink, fontsize=9.5)
                left += value
        style(ax, list(rows.values()))
        ax.spines["bottom"].set_visible(False)
        ax.set_xticks([])
        ax.set_ylim(2.45, -0.65)
        heading(ax, i_size, f"{'two' if n == 2 else 'eight'} blind agents")
    marks = [
        Rectangle((0, 0), 1, 1, color=c, label=name)
        for c, name in ((INK, "works"), (SLATE, "crashes"), (WRONG, "wrong answer, no error"))
    ]
    fig.legend(handles=marks, loc="outside upper center", ncols=3, frameon=False)
    save(fig, "contracts", picture=True)


def draw_dialects(every: dict[str, Table], show: list[str], name: str) -> None:
    """the raw merges of some plans; runs that fit the same partners stand next to each other"""
    high = len(show) // 4
    fig, axes = plt.subplots(high, 4, figsize=(6, 0.4 + 1.5 * high), layout="constrained")
    for i, (ax, p) in enumerate(zip(axes.flat, show, strict=True)):
        t = every[p]
        rows, cols = (by_dialect(m, side == "fork") for m, side in ((t.fits, t.left), (t.fits.T, t.right)))
        ax.imshow(t.fits[np.ix_(rows, cols)], cmap=ListedColormap(["#efede7", INK]), vmin=0, vmax=1)
        ends = []
        for side, line, edge in ((t.left, ax.axhline, ax.axvspan), (t.right, ax.axvline, ax.axhspan)):
            n, alone = len(side), int((side == "solo").sum())
            line(alone - 0.5, color="white", lw=2.5)
            for low, end, color in ((0, alone, ORANGE), (alone, n, BLUE)):  # a coloured edge says who wrote it
                edge(-1.9, -1.1, 1 - end / n if edge == ax.axvspan else low / n,
                     1 - low / n if edge == ax.axvspan else end / n, color=color, lw=0, clip_on=False)  # fmt: skip
            ends.append([alone / 2 - 0.5, (alone + n) / 2 - 0.5])
        ax.set(xlim=(-0.5, len(cols) - 0.5), ylim=(len(rows) - 0.5, -0.5))
        ax.set_yticks(ends[0], ["alone", "team"] if i % 4 == 0 else ["", ""])
        ax.set_xticks(ends[1], ["alone", "team"] if i >= len(show) - 4 else ["", ""])
        ax.tick_params(length=0, colors=INK)
        ax.tick_params(axis="y", pad=8)
        ax.spines[:].set_visible(False)
        ax.set_title(p, loc="left", style="italic", pad=11)
    fig.supxlabel("second half", fontsize=10, color=INK)
    fig.supylabel("first half", fontsize=10, color=INK)
    save(fig, name, picture=name == "dialects")


def by_dialect(fits: np.ndarray, team: np.ndarray) -> list[int]:
    """solo runs first; inside an arm the halves with the most partners first, and equal rows together"""
    return sorted(range(len(fits)), key=lambda i: (team[i], -fits[i].sum(), tuple(-fits[i])))


def signed(x: float) -> str:
    """two decimals and a real minus sign; adding zero turns -0.0 into 0.0"""
    return f"{round(x, 2) + 0.0:.2f}".replace("-", r"\ensuremath{-}")


def numbers(by: dict, extra: dict, shape: dict, count: dict, taken: dict) -> str:
    """LaTeX macros, so that no number in the text is typed by hand"""
    out = {}

    def put(name: str, cell: Cell) -> None:
        value, low, high = (signed(x) for x in cell)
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
                    "signatures 2": "SigTwo", "signatures 8": "SigEight",
                    "none 8 crash": "NoneEightCrash", "none 8 silent": "NoneEightWrong",
                    "signatures 8 crash": "SigEightCrash", "signatures 8 silent": "SigEightWrong",
                    "lead 8": "LeadEight", "lead 0 8": "LeadA", "lead 1 8": "LeadB"}.items():  # fmt: skip
        put(name, mean(list(by[k].values())))
    for k, name in {"none": "", "signatures": "Sig"}.items():
        out |= {f"{name}Silent{word}": f"{extra[f'{k} {n} silent']:.0%}" for n, word in ((2, "Two"), (8, "Eight"))}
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
    look()
    by_plan, extra = measure()
    shape, count, taken = geometry() | words() | blame(), units(), copied()
    out = json.dumps(
        {"by plan": by_plan, "extra": extra, "geometry": shape, "units": count, "copied": taken},
        indent=1,
        allow_nan=False,
    )
    Path("results/survival.json").write_text(out, encoding="utf-8", newline="\n")
    Path("paper/numbers.tex").write_text(numbers(by_plan, extra, shape, count, taken), encoding="utf-8", newline="\n")
    draw_fit(shape)
    draw_plans(by_plan)
    draw_contracts(by_plan)
    draw_units(count)
    print({k: round(v, 3) for k, v in extra.items()})


if __name__ == "__main__":
    main()
