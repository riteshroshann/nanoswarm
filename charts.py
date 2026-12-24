"""
Every chart of the paper, drawn from the stored results in a few seconds.

    python charts.py      # reads results/*.json, writes paper/*.pdf and the pictures of the README
"""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.axes import Axes
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, ListedColormap, Normalize
from matplotlib.figure import Figure
from matplotlib.patches import Patch

from outside import MODELS, distance, left, moved, patched, read

WIDTH = 6.3  # inches, the width of the text, so that sizes in points are true
# one dark hue in steps, and red only for what the reader should look at
INK, GREY, BLANK = "#14171c", "#6b7280", "#eceef2"
NAVY, SLATE, STEEL, PALE = "#14284b", "#4d6386", "#93a3ba", "#ced6e1"
RED = "#b23a2b"
ALONE, TEAM, MIXED = STEEL, NAVY, RED  # who wrote the two halves of a merge
OPEN = dict(zip(MODELS, (NAVY, SLATE, STEEL, PALE), strict=True))
DEPTH = LinearSegmentedColormap.from_list("depth", ["#f5f6f8", PALE, STEEL, SLATE, NAVY])
PAIRS = (("Alone", ALONE, "alone + alone"), ("Team", TEAM, "team + team"), ("Mixed", MIXED, "one of each"))

CONDITIONS = {
    "Opus 5.6": {"Opus": "First\ncut", "OpusCutB": "Second\ncut", "OpusCutC": "Third\ncut", "Rust": "In\nRust"},
    "Other models": {"Sonnet": "Sonnet\n5.6", "Haiku": "Haiku\n5.5"},
    "Tests after the code": {"OpusLate": "Opus\n5.6", "SonnetLate": "Sonnet\n5.6"},
}
AUTHORS = {"solo": "Alone", "part": "Half,\nno team", "told": "Whole,\nteam", "fork": "Half,\nteam"}
PROMPTS = {"bare": "No test", "plan": "Test in the\nplan's unit", "other": "Test in\nanother unit"}
SHARED = {"none": "Nothing", "signatures": "Signatures", "reference": "Signatures,\nunits, returns"}
CUTS = {"number": "The\nnumber", "number, line": "The number\nand its line", "control": "Control"}
CUES = {
    "calm": "Extra\nsentences",
    "part": "Half,\nno team",
    "told": "Whole,\nteam",
    "fork": "Half,\nteam",
    "reword": "Team,\nreworded",
}
PLACES = ("The number", "Its line", "File name", "Request", "Rest of plan", "The word")


def look() -> None:
    for file in Path("paper/fonts").glob("*.ttf"):
        font_manager.fontManager.addfont(file)
    mpl.rcParams |= {
        "font.family": "Google Sans",
        "font.size": 8,
        "text.color": INK,
        "axes.titlesize": 8.4,
        "axes.titleweight": 500,
        "axes.titlelocation": "left",
        "axes.titlepad": 7,
        "axes.labelsize": 7.5,
        "axes.labelcolor": GREY,
        "axes.edgecolor": INK,
        "axes.linewidth": 0.5,
        "axes.axisbelow": True,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.grid.axis": "y",
        "axes.grid": True,
        "grid.color": BLANK,
        "grid.linewidth": 0.6,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "xtick.color": INK,
        "ytick.color": GREY,
        "ytick.labelsize": 7.5,
        "legend.frameon": False,
        "legend.handlelength": 0.8,
        "legend.handleheight": 0.8,
        "legend.handletextpad": 0.5,
        "legend.columnspacing": 1.8,
        "pdf.fonttype": 42,
        "figure.constrained_layout.use": True,
        "figure.constrained_layout.w_pad": 0.03,
    }


def save(fig: Figure, name: str, picture: bool = True) -> None:
    """without a date, so that the same numbers give the same file"""
    fig.savefig(f"paper/{name}.pdf", metadata={"CreationDate": None})
    if picture:
        fig.savefig(f"paper/{name}.png", dpi=288)
    plt.close(fig)


def key(fig: Figure, entries: dict[str, str]) -> None:
    fig.legend(handles=[Patch(color=c, label=name) for name, c in entries.items()], loc="outside upper left", ncols=9)


def share(ax: Axes, label: str = "", top: float = 1.0) -> None:
    ax.set_ylim(0, top)
    ax.set_yticks(np.arange(0, 1.01, 0.25), ["0", "25", "50", "75", "100"])
    ax.set_ylabel(label)


def value(ax: Axes, x: float, y: float, text: str, weight: int = 400) -> None:
    ax.annotate(text, (x, y), (0, 2), textcoords="offset points", ha="center", fontsize=7.5, fontweight=weight)


def bars(ax: Axes, x, cells: list, color: str, width: float) -> None:
    """means with their 95 percent intervals"""
    mid, low, high = np.array(cells).T
    ax.bar(x, mid, width, color=color, edgecolor="white", lw=1)
    ax.vlines(x, low, mid, color="white" if color in (NAVY, RED) else INK, lw=0.8)
    ax.vlines(x, mid, high, color=INK, lw=0.8)


def draw_fit(shape: dict) -> None:
    """the main result under every condition"""
    fig, axes = plt.subplots(1, 3, figsize=(WIDTH, 2.65), sharey=True, width_ratios=[4, 2, 2])
    for ax, (title, rows) in zip(axes, CONDITIONS.items(), strict=True):
        for i, (kind, color, _) in enumerate(PAIRS):
            bars(ax, np.arange(len(rows)) + (i - 1) * 0.27, [shape[r + kind] for r in rows], color, 0.27)
        for x, r in enumerate(rows):
            top = max(shape[r + kind][2] for kind, *_ in PAIRS)
            value(ax, x, top + 0.02, f"D = {shape[r + 'Distance'][0]:.2f}", weight=500)
        ax.set_xticks(range(len(rows)), list(rows.values()))
        ax.set_xlim(-0.55, len(rows) - 0.45)
        ax.set_title(title)
        share(ax)
    axes[0].set_ylabel("Working merges (%)")
    key(fig, {name: color for _, color, name in PAIRS})
    save(fig, "fit", picture=False)


def draw_plans(by: dict) -> None:
    """the same comparison plan by plan, for the two larger models"""
    fig, axes = plt.subplots(2, 1, figsize=(WIDTH, 3.7), sharex=True)
    team, mixed = by["Opus fork fork"], by["Opus solo fork"]
    order = sorted(team, key=lambda p: mixed[p] - team[p])
    for ax, model in zip(axes, ("Opus", "Sonnet"), strict=True):
        for arm, color, side in (("fork", TEAM, -0.19), ("solo", MIXED, 0.19)):
            y = [by[f"{model} {arm} fork"][p] for p in order]
            ax.bar(np.arange(len(order)) + side, y, 0.38, color=color, edgecolor="white", lw=1)
        ax.set_title(f"{model} 5.6")
        ax.set_xlim(-0.6, len(order) - 0.4)
        share(ax, "Working merges (%)", 1.02)
    axes[1].set_xticks(range(len(order)), order, rotation=35, ha="right", rotation_mode="anchor")
    key(fig, {"team + team": TEAM, "one of each": MIXED})
    save(fig, "plans", picture=False)


def draw_units(count: dict) -> None:
    """the same modules under three prompts that differ only in the test"""
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.35), sharey=True)
    for ax, model in zip(axes, ("Opus", "Sonnet"), strict=True):
        for arm, color, side in (("solo", ALONE, -0.18), ("fork", TEAM, 0.18)):
            y = [k / n for k, n in (count[model][prompt][arm] for prompt in PROMPTS)]
            ax.bar(np.arange(3) + side, y, 0.36, color=color, edgecolor="white", lw=1)
            for x, v in enumerate(y):
                value(ax, x + side, v, f"{100 * v:.0f}")
        ax.set_xticks(range(3), list(PROMPTS.values()))
        ax.set_title(f"{model} 5.6")
        share(ax, top=1.1)
    axes[0].set_ylabel("Keeps the plan's unit (%)")
    key(fig, {"works alone": ALONE, "in a blind team": TEAM})
    save(fig, "units")


def draw_contracts(by: dict) -> None:
    """how merges end when the agents share nothing, only signatures, or whole interface lines"""
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.45), sharey=True)
    for ax, n in zip(axes, (2, 8), strict=True):
        silent, crash = (
            np.array([np.mean(list(by[f"{k} {n} {end}"].values())) for k in SHARED]) for end in ("silent", "crash")
        )
        base = np.zeros(len(SHARED))
        for part, color, ink in (
            (1 - silent - crash, NAVY, "white"),
            (crash, PALE, INK),
            (silent, RED, "white"),
        ):
            ax.bar(range(len(SHARED)), part, 0.5, base, color=color, edgecolor="white", lw=0.8)
            for x, (v, b) in enumerate(zip(part, base, strict=True)):
                if v > 0.05:
                    ax.text(
                        x,
                        b + v / 2,
                        f"{100 * v:.0f}",
                        ha="center",
                        va="center",
                        color=ink,
                        fontsize=7.5 if v > 0.08 else 6,
                    )
            base += part
        ax.set_xticks(range(len(SHARED)), list(SHARED.values()))
        ax.set_title(f"{'Two' if n == 2 else 'Eight'} blind agents")
        share(ax)
    axes[0].set_ylabel("Merges (%)")
    key(fig, {"works": NAVY, "crashes": PALE, "wrong answer, no error": RED})
    save(fig, "contracts")


def draw_matrices(every: dict, show: list[str], name: str) -> None:
    """the raw merges of some plans; the colour of a working merge says who wrote its two halves"""
    high = len(show) // 4
    fig, axes = plt.subplots(high, 4, figsize=(WIDTH, 0.55 + 1.55 * high))
    for i, (ax, plan) in enumerate(zip(axes.flat, show, strict=True)):
        fits = np.array([[int(c) for c in row] for row in every[plan]["fits"]])
        rows, cols = every[plan]["alone"]
        group = np.full(fits.shape, 3)
        group[:rows, :cols], group[rows:, cols:] = 1, 2
        ax.imshow(fits * group, cmap=ListedColormap([BLANK, ALONE, TEAM, MIXED]), vmin=0, vmax=3, aspect="auto")
        ax.axhline(rows - 0.5, color="white", lw=2)
        ax.axvline(cols - 0.5, color="white", lw=2)
        ax.set_box_aspect(1)
        ax.set_xticks([cols / 2 - 0.5, (cols + fits.shape[1]) / 2 - 0.5], ["alone", "team"])
        ax.set_yticks([rows / 2 - 0.5, (rows + len(fits)) / 2 - 0.5], ["alone", "team"], rotation=90, va="center")
        ax.tick_params(labelbottom=i >= len(show) - 4, labelleft=i % 4 == 0)
        ax.grid(visible=False)
        ax.spines[:].set_visible(False)
        ax.set_title(plan, pad=4, loc="center", fontsize=8)
    fig.supxlabel("Author of the second half", fontsize=7.5, color=GREY)
    fig.supylabel("Author of the first half", fontsize=7.5, color=GREY)
    key(fig, {name: color for _, color, name in PAIRS} | {"does not work": BLANK})
    save(fig, name, picture=name == "dialects")


def draw_outside(free: dict, named: dict) -> None:
    """programming problems that other people wrote"""
    fig, (one, two, three) = plt.subplots(1, 3, figsize=(WIDTH, 2.6), gridspec_kw={"wspace": 0.06})
    x = np.arange(len(AUTHORS))
    names = [free["arms"][a]["names"] for a in AUTHORS]
    base = np.zeros(len(AUTHORS))
    for name, color in (("read_input", TEAM), ("read_cases", ALONE), ("", PALE)):
        part = np.array([n.get(name, 0) / sum(n.values()) for n in names]) if name else 1 - base
        one.bar(x, part, 0.66, base, color=color, edgecolor="white", lw=0.6)
        base += part
    one.set_title("Name of the reader")
    share(one, "Programs (%)")
    search = [free["arms"][a]["search"] / free["arms"][a]["solvers"] for a in AUTHORS]
    two.bar(x, search, 0.66, color=[ALONE] + [TEAM] * 3)
    for i, v in enumerate(search):
        value(two, i, v, f"{100 * v:.0f}")
    two.set_title("Searches the reader")
    share(two, "Solvers (%)")
    others = [a for a in AUTHORS if a != "solo"]
    bars(three, np.arange(3), [distance(free["pairs"][a], a) for a in others], TEAM, 0.66)
    bars(three, [3], [distance(named["pairs"]["fork"], "fork")], PALE, 0.66)
    three.set_title("Distance to solo")
    three.set_ylabel("Distance D")
    three.set_ylim(0, 1)
    for ax in (one, two):
        ax.set_xticks(x, list(AUTHORS.values()))
    three.set_xticks(range(4), [AUTHORS[a] for a in others] + ["Name\ngiven"])
    for ax in (one, two, three):
        ax.tick_params(axis="x", labelsize=7)
    key(fig, {"read_input": TEAM, "read_cases": ALONE, "another name": PALE})
    save(fig, "outside")


def draw_inside(unit: dict[str, list[dict]], name: dict[str, dict]) -> None:
    """four open models: attention cut, prompts changed, and activations copied"""
    fig = plt.figure(figsize=(WIDTH, 4.5))
    grid = fig.add_gridspec(2, 1, height_ratios=[1, 1.02])
    top, bottom = fig.add_subfigure(grid[0]), fig.add_subfigure(grid[1])
    one, three = top.subplots(1, 2, width_ratios=[3, 5], gridspec_kw={"wspace": 0.08})
    for i, (m, color) in enumerate(OPEN.items()):
        side = (i - 1.5) * 0.2
        one.bar(np.arange(len(CUTS)) + side, [left(unit[m], c) for c in CUTS], 0.2, color=color)
        three.bar(np.arange(len(CUES)) + side, [moved(name[m], c) for c in CUES], 0.2, color=color)
    one.set_xticks(range(len(CUTS)), list(CUTS.values()))
    one.set_title("(a) Hiding the test")
    one.set_ylabel("Pull of the test left")
    one.set_yticks([0, 0.5, 1])
    three.set_xticks(range(len(CUES)), list(CUES.values()))
    three.axhline(0, color=INK, lw=0.5)
    three.spines["bottom"].set_visible(False)
    three.set_title("(b) Changing the prompt")
    three.set_ylabel("Shift (logits)")
    top.legend(handles=[Patch(color=c, label=MODELS[m]) for m, c in OPEN.items()], loc="outside upper left", ncols=4)
    axes = bottom.subplots(1, 4, sharey=True)
    scale = ScalarMappable(Normalize(0, 1), DEPTH)
    for ax, m in zip(axes, MODELS, strict=True):
        depth = unit[m][0]["depth"]
        ax.imshow(patched(unit[m]), cmap=scale.cmap, norm=scale.norm, aspect="auto")
        ax.set_xticks(range(0, len(depth), 2), [str(d) for d in depth[::2]])
        ax.set_yticks(range(len(PLACES)), PLACES)
        ax.set_xticks(np.arange(len(depth) + 1) - 0.5, minor=True)
        ax.set_yticks(np.arange(len(PLACES) + 1) - 0.5, minor=True)
        ax.grid(visible=False)
        ax.grid(which="minor", axis="both", color="white", lw=0.8)
        ax.tick_params(which="minor", length=0)
        ax.spines[:].set_visible(False)
        ax.set_title(MODELS[m], fontsize=7.5, fontweight=400)
    bottom.suptitle(
        "(c) Copying activations from one run into the other", fontsize=8.4, fontweight=500, x=0.01, ha="left"
    )
    bottom.supxlabel("Layer", fontsize=7.5, color=GREY)
    bar = bottom.colorbar(scale, ax=axes, aspect=16, pad=0.015, ticks=[0, 0.5, 1])
    bar.set_label("Effect brought back")
    bar.outline.set_visible(False)
    save(fig, "inside")


def main() -> None:
    look()
    survival, every = read("survival"), read("matrices")
    draw_fit(survival["geometry"])
    draw_plans(survival["by plan"])
    draw_units(survival["units"])
    draw_contracts(survival["by plan"])
    draw_matrices(every, ["weather", "genome", "library", "courier"], "dialects")
    draw_matrices(every, list(every), "every-plan")
    draw_outside(read("contests"), read("contests-named"))
    draw_inside(*({m: read(f"inside/{m}-{what}")[what] for m in MODELS} for what in ("unit", "names")))


if __name__ == "__main__":
    main()
