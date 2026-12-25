"""
The numbers of the two later parts of the paper: tasks that other people wrote, and open models from inside.

    python nanoswarm/outside.py  # reads results/*.json, writes paper/outside.tex
"""

import json
from pathlib import Path

import numpy as np

from results import Cell, mean, signed

MODELS = {"coder": "Qwen2.5-Coder 7B", "gemma": "Gemma 3 4B", "phi": "Phi-4-mini", "llama": "Llama 3.2 3B"}
PLACES = ("number", "line", "file name", "request", "rest of the plan", "word")  # of a prompt and its answer


def read(name: str) -> dict:
    return json.loads(Path(f"results/{name}.json").read_text(encoding="utf-8"))


def distance(pair: dict, arm: str) -> Cell:
    fit = {k: np.array(v) for k, v in pair["per problem"].items()}
    return mean((fit["solo solo"] + fit[f"{arm} {arm}"] - fit[f"solo {arm}"] - fit[f"{arm} solo"]) / 2)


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


def main() -> None:
    free, named = read("contests"), read("contests-named")
    out = {}

    def put(name: str, cell: Cell) -> None:
        out[name] = signed(cell[0])
        out[f"{name}CI"] = f"{signed(cell[0])} [{signed(cell[1])}, {signed(cell[2])}]"

    for prefix, log in (("Out", free), ("OutNamed", named), ("OutSonnet", read("contests-sonnet"))):
        for arm, pair in log["pairs"].items():
            put(f"{prefix}{arm.title()}Distance", distance(pair, arm))
            for cell, name in ((f"{arm} {arm}", "Pure"), (f"{arm} solo", "Reader"), (f"solo {arm}", "Solver")):
                put(f"{prefix}{arm.title()}{name}", mean(pair["per problem"][cell]))
        put(f"{prefix}Solo", mean(log["pairs"]["fork"]["per problem"]["solo solo"]))
    unit = {m: read(f"inside/{m}-unit")["unit"] for m in MODELS}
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
