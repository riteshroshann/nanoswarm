"""
The numbers and figures of the two later parts of the paper: tasks that other people wrote, and open models from inside.

    python outside.py      # reads results/*.json, writes paper/outside.tex, paper/outside.pdf and paper/inside.pdf
"""

import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

from results import BLUE, GREY, INK, ORANGE, SLATE, Cell, mean, save

ARMS = {
    "solo": "works alone",
    "part": "writes one half,\nhears of nobody",
    "told": "writes everything,\nhears of a team",
    "fork": "blind team",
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


def main() -> None:
    mpl.rcParams |= {"font.family": "Arial", "font.size": 8, "pdf.fonttype": 42}
    free, named = read("contests"), read("contests-named")
    out = {}

    def put(name: str, cell: Cell) -> None:
        out[name] = f"{cell[0]:.2f}"
        out[f"{name}CI"] = f"{cell[0]:.2f} [{cell[1]:.2f}, {cell[2]:.2f}]"

    for prefix, log in (("Out", free), ("OutNamed", named)):
        for arm, pair in log["pairs"].items():
            put(f"{prefix}{arm.title()}Distance", distance(pair, arm))
            for cell, name in ((f"{arm} {arm}", "Pure"), (f"{arm} solo", "Reader"), (f"solo {arm}", "Solver")):
                put(f"{prefix}{arm.title()}{name}", mean(pair["per problem"][cell]))
        put(f"{prefix}Solo", mean(log["pairs"]["fork"]["per problem"]["solo solo"]))
    draw_outside(free, named)
    text = "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in out.items())
    Path("paper/outside.tex").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
