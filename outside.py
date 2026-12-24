"""
The numbers and figures of the two later parts of the paper: tasks that other people wrote, and open models from inside.

    python outside.py      # reads results/*.json, writes paper/outside.tex, paper/outside.pdf and paper/inside.pdf
"""

import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from results import BLUE, GREY, INK, ORANGE, SLATE, Cell, mean, save

ARMS = {
    "solo": "works alone",
    "part": "writes one half,\nhears of nobody",
    "told": "writes everything,\nhears of a team",
    "fork": "blind team",
}


MODELS = {"coder": "Qwen2.5-Coder 7B", "gemma": "Gemma 3 4B", "phi": "Phi-4-mini", "llama": "Llama 3.2 3B"}
MARKS = dict(zip(MODELS, "osD^", strict=True))
CUTS = {"number": "from the number", "number, line": "and its line of code", "control": "control: other text"}
CUES = {
    "calm": "two more sentences",
    "part": "writes one half",
    "told": "hears of a team",
    "fork": "blind team",
    "reword": "team, reworded",
}
PLACES = {
    "number": "the number",
    "line": "its line of code",
    "file name": "the file name",
    "request": "the request",
    "rest of the plan": "rest of the plan",
    "word": "the word",
}


def read(name: str) -> dict:
    return json.loads(Path(f"results/{name}.json").read_text(encoding="utf-8"))


def distance(pair: dict, arm: str) -> Cell:
    fit = {k: np.array(v) for k, v in pair["per problem"].items()}
    return mean((fit["solo solo"] + fit[f"{arm} {arm}"] - fit[f"solo {arm}"] - fit[f"{arm} solo"]) / 2)


def bare(ax, title: str) -> None:
    ax.set_title(title, loc="left", fontsize=8, fontweight="bold", color=INK, pad=8)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, colors=GREY)
    ax.tick_params(axis="y", colors=INK)
    ax.set_axisbelow(True)


def draw_outside(free: dict, named: dict) -> None:
    fig, (one, two, three) = plt.subplots(
        1, 3, figsize=(5.5, 2.15), layout="constrained", sharey=True, width_ratios=[1.2, 0.7, 1.15]
    )
    for y, arm in enumerate(ARMS):
        color = ORANGE if arm == "solo" else BLUE
        told = free["arms"][arm]
        total, names = sum(told["names"].values()), told["names"]
        left = 0.0
        for name, shade in (("read_input", BLUE), ("read_cases", ORANGE), ("", SLATE)):
            part = names.get(name, 0) / total if name else 1 - left
            one.barh(y, max(part - 0.012, 0), left=left, height=0.52, color=shade)
            left += part
        share = told["search"] / told["solvers"]
        two.barh(y, share, height=0.52, color=color)
        two.text(share + 0.04, y, f"{share:.0%}", va="center", color=INK, fontsize=8)
        if arm != "solo":
            for pair, lift, mark in ((free, 0, "o"), (named, 0.27, "D")):
                if arm in pair["pairs"]:
                    value, low, high = distance(pair["pairs"][arm], arm)
                    three.plot([low, high], [y + lift] * 2, color=BLUE, lw=1.4, alpha=0.45, solid_capstyle="round")
                    three.plot(value, y + lift, mark, color=BLUE, ms=5.5 if mark == "o" else 4.6, mec="white", mew=0.7)
                    note = f"{value:.2f}" + (" with the name given" if mark == "D" else "")
                    three.annotate(
                        note, (high, y + lift), (4, 0), textcoords="offset points", va="center", fontsize=7.5
                    )
    one.set_yticks(range(len(ARMS)), list(ARMS.values()))
    one.invert_yaxis()
    bare(one, "Name of the function")
    one.set_xlim(0, 1)
    one.set_xticks([])
    for x, name, color in ((0, "read_input", BLUE), (0.42, "read_cases", ORANGE), (0.85, "other", GREY)):
        one.annotate(name, (x, -0.1), xycoords="axes fraction", color=color, fontsize=7.5, fontweight="bold", va="top")
    bare(two, "Looks inside")
    two.set_xlim(0, 1.25)
    two.set_xticks([])
    bare(three, "Distance to solo")
    three.set_xlim(0, 1.12)
    three.set_xticks([0, 0.5, 1], ["0", "0.5", "1"])
    three.grid(axis="x", color="#e6e6e6", lw=0.6)
    save(fig, "outside", picture=True)


def left(cases: list[dict], cut: str) -> float:
    """the part of the effect that survives a cut, over all modules"""
    whole = sum(a - b for a, b in (c["lean"] for c in cases))
    return sum(a - b for a, b in (c["cut"][cut] for c in cases)) / whole


def patched(cases: list[dict]) -> np.ndarray:
    """the part of the effect that comes back, for every group of positions and layer"""
    whole = sum(a - b for a, b in (c["lean"] for c in cases))
    zero = [0.0] * len(cases[0]["depth"])
    return np.array([np.sum([c["patch"].get(g, zero) for c in cases], axis=0) / whole for g in PLACES])


def moved(found: dict, arm: str) -> float:
    """how much further the model leans towards the name of the team than under solo, in logits"""
    return float(np.mean([c["lean"][arm] - c["lean"]["solo"] for c in found["choices"]]))


def draw_inside(unit: dict[str, list[dict]], name: dict[str, dict]) -> None:
    fig, (one, two, three) = plt.subplots(
        1, 3, figsize=(5.5, 2.35), layout="constrained", width_ratios=[0.8, 1.05, 1.05]
    )
    colors = dict(zip(MODELS, (BLUE, ORANGE, GREY, INK), strict=True))
    for lift, (m, mark) in zip((-0.24, -0.08, 0.08, 0.24), MARKS.items(), strict=True):
        style = {"marker": mark, "ls": "", "ms": 5, "mec": "white", "mew": 0.6, "color": colors[m]}
        one.plot([left(unit[m], c) for c in CUTS], np.arange(len(CUTS)) + lift, label=MODELS[m], **style)
        three.plot([moved(name[m], a) for a in CUES], np.arange(len(CUES)) + lift, **style)
    for ax, title, rows in ((one, "Left after a cut", CUTS), (three, "Shift in name", CUES)):
        ax.set_yticks(range(len(rows)), list(rows.values()))
        ax.invert_yaxis()
        bare(ax, title)
        ax.grid(axis="x", color="#e6e6e6", lw=0.6)
    one.set_xlim(-0.08, 1.4)
    one.set_xticks([0, 0.5, 1], ["0", "0.5", "1"])
    one.set_xlabel("share of the effect", fontsize=7.5, color=GREY)
    three.axvline(0, color=GREY, lw=0.8, zorder=0)
    three.set_xlim(-3.1, 1.2)
    three.set_xticks([-2, 0], ["\u22122", "0"])
    three.set_xlabel("logits", fontsize=7.5, color=GREY)
    grid = patched(unit["coder"])
    two.imshow(grid, cmap=LinearSegmentedColormap.from_list("ink", ["#f1f3f5", INK]), vmin=0, vmax=1, aspect="auto")
    for (y, x), v in np.ndenumerate(grid):
        if v > 0.095:
            text = "1" if v > 0.95 else f"{v:.1f}".lstrip("0")
            two.text(x, y, text, ha="center", va="center", fontsize=6.5, color="white" if v > 0.5 else INK)
    two.set_yticks(range(len(PLACES)), list(PLACES.values()))
    two.set_xticks(range(0, grid.shape[1], 2), [str(d) for d in unit["coder"][0]["depth"][::2]])
    bare(two, "Brought back by a patch")
    two.set_xlabel("layer of Qwen2.5-Coder", fontsize=7.5, color=GREY)
    fig.legend(loc="outside lower center", ncols=4, frameon=False, fontsize=7.5, handletextpad=0.1)
    save(fig, "inside", picture=True)


def main() -> None:
    mpl.rcParams |= {"font.family": "Arial", "font.size": 8, "pdf.fonttype": 42}
    free, named = read("contests"), read("contests-named")
    out = {}

    def put(name: str, cell: Cell) -> None:
        out[name] = f"{cell[0]:.2f}"
        out[f"{name}CI"] = f"{cell[0]:.2f} [{cell[1]:.2f}, {cell[2]:.2f}]"

    for prefix, log in (("Out", free), ("OutNamed", named), ("OutSonnet", read("contests-sonnet"))):
        for arm, pair in log["pairs"].items():
            put(f"{prefix}{arm.title()}Distance", distance(pair, arm))
            for cell, name in ((f"{arm} {arm}", "Pure"), (f"{arm} solo", "Reader"), (f"solo {arm}", "Solver")):
                put(f"{prefix}{arm.title()}{name}", mean(pair["per problem"][cell]))
        put(f"{prefix}Solo", mean(log["pairs"]["fork"]["per problem"]["solo solo"]))
    draw_outside(free, named)
    unit = {m: read(f"inside/{m}-unit")["unit"] for m in MODELS}
    name = {m: read(f"inside/{m}-names")["names"] for m in MODELS}
    draw_inside(unit, name)
    for m in MODELS:
        for cut, label in (
            ("number", "Number"),
            ("number, line", "Line"),
            ("all but the number", "Before"),
            ("control", "Control"),
        ):
            out[f"Cut{m.title()}{label}"] = f"{left(unit[m], cut):.2f}"
    text = "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in out.items())
    Path("paper/outside.tex").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
