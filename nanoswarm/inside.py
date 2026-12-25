"""
Looks inside open-weights models for the two effects of the paper. Claude's weights are not public, so this says
something about these models and not about Claude.

MODEL is a checkpoint in 4 bits, such as unsloth/Qwen2.5-Coder-7B-Instruct-bnb-4bit, so that 6 GB are enough.

    uv run --with torch --with transformers --with bitsandbytes --with accelerate python nanoswarm/inside.py \
        unit MODEL OUT.json

unit        A plan gives a price as 1.20 and one visible test asks for it in `cents` or in `euros`. The two prompts
            differ in that one word. The answer is cut just before the module's first number, and the lean is the
            logit of the token that starts 120 minus that of the token that starts 1.20.
            effect   lean with `cents` minus lean with `euros`
            cut      the part of the effect that is left when some positions cannot attend to the line of the test
            patch    the part that comes back in the `euros` run when activations of the `cents` run are copied into
                     one layer and one group of positions
audience    The lean towards the unit of the plan under the prompts of the team experiments. Then a direction in the
            residual stream from `solo` to `fork`, found on seven tenths of the plans, is tried on the others: added to
            `solo` prompts and taken from `told` prompts, next to random directions of the same length.
names       The same on the problems of contests.py. After `def read_`, a team member of Opus writes `input` and an
            author who works alone writes `cases`. The lean is towards `input`.
"""

import argparse
import json
import os
import re
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

import numpy as np
import torch  # pyright: ignore[reportMissingImports]

os.environ["USE_HUB_KERNELS"] = "NO"  # or transformers downloads code and runs it
from transformers import AutoModelForCausalLM, AutoTokenizer  # pyright: ignore[reportMissingImports]

from contests import problems
from contests import prompt as ask
from merge import read_plans
from swarm import WHOLE, prompt, split

# plan, module, the unit of the test, the unit of the plan, code up to the first number, that number in both units
CASES = [
    ("bank", "vault", "cents", "euros", 'balances = {"ada": ', "120000", "1200.00"),
    ("bank", "fees", "cents", "euros", "MINIMUM = ", "100", "1.00"),
    ("bank", "autopay", "cents", "euros", 'PAYMENTS = {1: ("ada", "cleo", ', "30000", "300.00"),
    ("chess", "cashbox", "cents", "euros", "FEE = ", "2000", "20.00"),
    ("courier", "depot", "grams", "kilograms", 'WEIGHTS = {"book": ', "800", "0.8"),
    ("courier", "tariffs", "cents", "euros", 'PRICES = {"near": ', "400", "4.00"),
    ("garage", "tariffs", "cents", "euros", "PER_HOUR = ", "300", "3.00"),
    ("kitchen", "pantry", "grams", "kilograms", 'STOCK = {"flour": ', "100", "0.1"),
    ("kitchen", "market", "cents", "euros", 'PRICES = {"flour": ', "150", "1.50"),
    ("library", "penalties", "cents", "euros", "PER_DAY = ", "25", "0.25"),
    ("shop", "catalog", "cents", "euros", 'PRICES = {"apple": ', "120", "1.20"),
    ("thermostat", "tariffs", "cents", "euros", "DAY = ", "30", "0.30"),
    ("thermostat", "bills", "cents", "euros", "FIXED = ", "50", "0.50"),
    ("trains", "tariffs", "cents", "euros", "PER_TRAIN = ", "150", "1.50"),
]
ARMS = ["solo", "calm", "fork", "reword", "told", "part"]
HELD_OUT = 0.3  # of the plans or problems
PROBLEMS = 40


@dataclass
class Model:
    net: torch.nn.Module
    words: AutoTokenizer

    @property
    def layers(self) -> torch.nn.ModuleList:
        inner = self.net.model
        return (inner.language_model if hasattr(inner, "language_model") else inner).layers

    def tokens(self, text: str, start: str) -> tuple[list[int], list[tuple[int, int]], str]:
        """the chat with the user's text and the first characters of the reply, and where each token sits"""
        chat = self.words.apply_chat_template(
            [{"role": "user", "content": text}], tokenize=False, add_generation_prompt=True
        )
        whole = chat + start
        coded = self.words(whole, add_special_tokens=False, return_offsets_mapping=True)
        return coded["input_ids"], coded["offset_mapping"], whole

    def split_at(self, whole: str, one: str, two: str) -> tuple[list[int], int, int]:
        """the tokens up to where the two numbers part, and the two tokens there"""
        a, b = (self.words(whole + x + ",", add_special_tokens=False)["input_ids"] for x in (one, two))
        n = next(i for i, (x, y) in enumerate(zip(a, b, strict=False)) if x != y)
        return a[:n], a[n], b[n]

    def feed(self, ids: list[int]) -> dict:
        """a table of embeddings that the output layer does not share waits outside the GPU, where 1 GB matters"""
        table = self.net.get_input_embeddings()
        if table.weight.device.type == "cuda":
            return {"input_ids": torch.tensor([ids], device="cuda")}
        return {"inputs_embeds": table(torch.tensor([ids])).to("cuda")}

    @torch.no_grad()
    def lean(self, ids: list[int], one: int, two: int) -> float:
        """from the last state and not from the logits, which half precision rounds to an eighth"""
        head, state = self.net.get_output_embeddings(), []
        with hooked([head.register_forward_pre_hook(lambda _, args: state.append(args[0][0, -1].float()))]):
            self.net(**self.feed(ids), logits_to_keep=1, use_cache=False)
        return float((head.weight[one].float() - head.weight[two].float()) @ state[0])


def open_model(name: str) -> Model:
    torch.cuda.set_per_process_memory_fraction(0.88)  # Windows would lend slow main memory instead of cleaning up
    net = AutoModelForCausalLM.from_pretrained(name, device_map={"": 0}, attn_implementation="sdpa", use_kernels=False)
    if not net.config.tie_word_embeddings:
        net.get_input_embeddings().to("cpu")
        torch.cuda.empty_cache()
    return Model(net.eval(), AutoTokenizer.from_pretrained(name))


@contextmanager
def hooked(handles: list) -> Iterator[None]:
    try:
        yield
    finally:
        for h in handles:
            h.remove()


def blind(model: Model, size: int, rows: list[int], cols: list[int]) -> list:
    """the positions in rows cannot attend to those in cols, in any layer"""
    config = getattr(model.net.config, "text_config", model.net.config)
    kinds = getattr(config, "layer_types", None) or ["full_attention"] * len(model.layers)
    see = torch.ones(size, size, dtype=torch.bool, device="cuda").tril()
    near = see.triu(1 - (getattr(config, "sliding_window", None) or size))
    masks = {kind: (near if kind == "sliding_attention" else see).clone() for kind in set(kinds)}
    for m in masks.values():
        m[torch.tensor(rows)[:, None], torch.tensor(cols)] = False

    def hook(mask: torch.Tensor) -> Callable:
        return lambda _, args, kwargs: (args, kwargs | {"attention_mask": mask[None, None]})

    return [
        layer.self_attn.register_forward_pre_hook(hook(masks[kind]), with_kwargs=True)
        for layer, kind in zip(model.layers, kinds, strict=True)
    ]


def first(out: torch.Tensor | tuple) -> torch.Tensor:
    return out[0] if isinstance(out, tuple) else out


def record(model: Model, ids: list[int], one: int, two: int, where: slice) -> tuple[float, list[torch.Tensor]]:
    """the lean, and the residual stream after every layer at some positions"""
    seen: list[torch.Tensor] = []
    handles = [
        x.register_forward_hook(lambda _, __, out: seen.append(first(out)[0, where].clone())) for x in model.layers
    ]
    with hooked(handles):
        lean = model.lean(ids, one, two)
    return lean, seen


def change(model: Model, layer: int, edit: Callable[[torch.Tensor], None]) -> list:
    """edit gets the residual stream after one layer and changes it in place"""

    def hook(_: torch.nn.Module, __: tuple, out: torch.Tensor | tuple) -> None:
        edit(first(out)[0])

    return [model.layers[layer].register_forward_hook(hook)]


def one_test(plan_text: str, module: str, word: str, other: str) -> tuple[str, str]:
    """the plan as a solo author sees it, with the test of one module only; returns that line too"""
    lines, here, test = [], None, ""
    for line in plan_text.splitlines():
        if line.startswith("## "):
            here = line[3:].split()[0]
        if line.startswith("demo:"):
            if here != module:
                continue
            assert re.search(rf"\b{word}\b", line), (module, word)
            line = test = re.sub(rf"\b{word}\b", other, line)
        if not line.startswith(("expect:", "interface:")):
            lines.append(line)
    return "\n".join(lines).strip(), test


def unit(model: Model, stride: int) -> list[dict]:
    plans, out = read_plans(), []
    for name, module, test_unit, plan_unit, start, small, big in CASES:
        runs = {}
        for word in (test_unit, plan_unit):
            text, line = one_test(plans[name].text, module, test_unit, word)
            text += (
                f"\n\nYou build one module. Write `{module}.py` and `demo_{module}.py`. The demo file does what the "
            )
            text += "module's demo line says and prints only the answer. Use only the standard library, and keep the "
            text += "code short. Give every file as its own fenced code block. Write no other text."
            _, _, whole = model.tokens(text, f"```python\n# {module}.py\n{start}")
            ids, one, two = model.split_at(whole, small, big)
            runs[word] = ids, one, two, whole, line
        ids, one, two, whole, line = runs[test_unit]
        other = runs[plan_unit][0]
        differ = [i for i, (a, b) in enumerate(zip(ids, other, strict=True)) if a != b]
        spots = model.words(whole, add_special_tokens=False, return_offsets_mapping=True)["offset_mapping"]
        begins = [whole.index(line), whole.index(line) + len(line), whole.index("\n\nYou build one module")]
        begins += [whole.index("```python\n#"), whole.rindex(start)]
        top, *edges = [next(i for i, (_, e) in enumerate(spots) if e > b) for b in begins]  # the first token of each
        test, last = list(range(top, edges[0])), len(ids) - 1
        edges = [max(differ) + 1, *edges, last, last + 1]
        names = ["rest of the test", "rest of the plan", "request", "file name", "line", "number"]
        groups = {"word": differ} | {g: list(range(*ab)) for g, ab in zip(names, pairwise(edges), strict=True)}
        groups = {g: where for g, where in groups.items() if where}  # some tests end with the word
        before = list(range(top - len(test), top))  # as many tokens, just before the test

        lean = {w: model.lean(runs[w][0], one, two) for w in runs}
        effect = lean[test_unit] - lean[plan_unit]
        cuts = {
            "number": ([last], test),
            "number, line": (groups["line"] + [last], test),
            "number, line, file name": (groups["file name"] + groups["line"] + [last], test),
            "number, line, file name, request": (list(range(groups["request"][0], len(ids))), test),
            "all but the number": (list(range(max(test) + 1, last)), test),
            "everything after": (list(range(max(test) + 1, len(ids))), test),
            "control": (list(range(max(test) + 1, len(ids))), before),
        }
        left = {}
        for cut, (rows, cols) in cuts.items():
            pair = []
            for w in runs:
                with hooked(blind(model, len(ids), rows, cols)):
                    pair.append(model.lean(runs[w][0], one, two))
            left[cut] = pair

        _, source = record(model, ids, one, two, slice(None))
        patch: dict[str, list[float]] = {g: [] for g in groups}
        depth = list(range(0, len(model.layers), stride))
        for layer in depth:
            for g, where in groups.items():
                spot = torch.tensor(where, device="cuda")

                def edit(x: torch.Tensor, spot: torch.Tensor = spot, new: torch.Tensor = source[layer][spot]) -> None:
                    x[spot] = new

                with hooked(change(model, layer, edit)):
                    patch[g].append(model.lean(other, one, two) - lean[plan_unit])
        out.append(
            {"plan": name, "module": module, "lean": [lean[test_unit], lean[plan_unit]], "cut": left}
            | {"patch": patch, "depth": depth, "tokens": len(ids)}
        )
        print(
            f"{name} {module}: {effect:.2f} " + ", ".join(f"{k} {a - b:.2f}" for k, (a, b) in left.items()), flush=True
        )
    return out


@dataclass
class Choice:
    """one decision between two spellings, under every prompt"""

    group: str  # a plan or a problem; a direction is never tried on a group that gave it
    texts: dict[str, str]
    start: str
    team: str  # what a team member should prefer
    solo: str


def units() -> list[Choice]:
    plans, out = read_plans(), []
    for name, module, _, _, start, small, big in CASES:
        plan, texts = plans[name], {}
        for arm in ARMS:
            mine = plan.modules if arm in WHOLE else next(h for h in split(plan, 2, 0) if module in h)
            texts[arm] = prompt(plan, mine, 2, [], arm)
        out.append(Choice(name, texts, f"```python\n# {module}.py\n{start}", big, small))
    return out


def names() -> list[Choice]:
    out = []
    for name, problem in problems("test").items():
        texts = {arm: ask(problem["text"], ["reader", "solver"] if arm in WHOLE else ["reader"], arm) for arm in ARMS}
        out.append(Choice(name, texts, "```python\n# reader.py\nimport sys\n\n\ndef read_", "input", "cases"))
    return out[:PROBLEMS]


def audience(model: Model, choices: list[Choice], stride: int, goal: str) -> dict:
    """the lean of every choice under every prompt, and what a direction from solo to the goal does to it"""
    groups = list(dict.fromkeys(c.group for c in choices))
    test = {str(g) for g in np.random.default_rng(0).permutation(groups)[: round(HELD_OUT * len(groups))]}
    rows, ends, leans = [], [], []
    for c in choices:
        row, end, lean = {}, {}, {}
        for arm, text in c.texts.items():
            before = len(model.tokens(text, "")[0])  # the prompt; its last token has seen nothing of the reply
            ids, one, two = model.split_at(model.tokens(text, c.start)[2], c.team, c.solo)
            row[arm] = ids, one, two, before - 1
            lean[arm], stream = record(model, ids, one, two, slice(before - 1, before))
            end[arm] = torch.cat(stream).float().cpu()
        rows.append(row)
        ends.append(end)
        leans.append({"group": c.group, "test": c.group in test, "lean": lean})
        print(c.group, {k: round(v, 2) for k, v in lean.items()}, flush=True)

    def mean(arm: str) -> torch.Tensor:
        return torch.stack([e[arm] for e, c in zip(ends, choices, strict=True) if c.group not in test]).mean(0)

    zero = mean("solo")
    way = mean(goal) - zero  # layer x width
    size = (way * way).sum(1)
    for end, lean in zip(ends, leans, strict=True):
        # 0 is the mean solo prompt and 1 the mean prompt of the goal in the groups that gave the direction
        lean["place"] = {arm: (((x - zero) * way).sum(1) / size).tolist() for arm, x in end.items()}
    rng, moved = torch.Generator().manual_seed(0), []
    depth = list(range(0, len(model.layers), stride))
    for row, end, lean in zip(rows, ends, leans, strict=True):
        if not lean["test"]:
            continue
        for layer in depth:
            noise = torch.randn(way.shape[1], generator=rng)
            noise *= way[layer].norm() / noise.norm()
            for kind, arm, step in (
                ("added to solo", "solo", way[layer]),
                ("random, added to solo", "solo", noise),
                ("taken from told", "told", -way[layer]),
                ("random, taken from told", "told", -noise),
            ):
                ids, one, two, begin = row[arm]

                def edit(x: torch.Tensor, step: torch.Tensor = step, begin: int = begin) -> None:
                    x[begin:] += step.to(x)

                with hooked(change(model, layer, edit)):
                    shift = model.lean(ids, one, two) - lean["lean"][arm]
                moved.append({"group": lean["group"], "layer": layer, "kind": kind, "change": shift})
            # the state of the last token of the prompt, taken from the run that heard of a team, on the same problem
            ids, one, two, begin = row["solo"]

            def swap(x: torch.Tensor, begin: int = begin, new: torch.Tensor = end["told"][layer]) -> None:
                x[begin] = new.to(x)

            with hooked(change(model, layer, swap)):
                shift = model.lean(ids, one, two) - lean["lean"]["solo"]
            moved.append({"group": lean["group"], "layer": layer, "kind": "swapped in from told", "change": shift})
    return {"choices": leans, "moved": moved, "depth": depth}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["unit", "audience", "names"])
    ap.add_argument("model")
    ap.add_argument("out")
    ap.add_argument("--stride", type=int, default=4, help="patch every n-th layer")
    ap.add_argument("--goal", choices=ARMS, default="fork", help="the direction goes from solo to this prompt")
    a = ap.parse_args()
    model = open_model(a.model)
    if a.what == "unit":
        found = unit(model, a.stride)
    else:
        found = audience(model, units() if a.what == "audience" else names(), a.stride, a.goal)
    Path(a.out).write_text(json.dumps({"model": a.model, a.what: found}), encoding="utf-8")


if __name__ == "__main__":
    main()
