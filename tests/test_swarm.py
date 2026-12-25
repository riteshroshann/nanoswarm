"""Asking models: replies are read correctly and none that was paid for is lost."""

import json
import sys

import numpy as np
import pytest

import geometry
import rehearse
import swarm
from merge import ROOT, Sandbox


def test_reads_files_inside_and_outside_fences():
    want = {"a": "x = 1\n", "demo_a": "print(1)\n"}
    assert swarm.read_files("```python\n# a.py\nx = 1\n```\n\n**demo_a.py**\n```\nprint(1)\n```") == want
    assert swarm.read_files(" ```python\n# a.py\nx = 1\n```\n```\n# demo_a.py\nprint(1)\n```") == want
    assert swarm.read_files("# a.py\nx = 1\n# demo_a.py\nprint(1)") == want


def test_a_failed_call_stops_the_queue_and_keeps_the_answers(tmp_path, monkeypatch):
    asked = []

    def ask(model, text):
        asked.append(text)
        if len(asked) == 3:
            raise RuntimeError("limit")
        return {"reply": "", "stop": "end", "tokens": 0}

    out = tmp_path / "log.jsonl"
    monkeypatch.setattr(swarm, "ask_claude", ask)
    args = ["solo", str(ROOT / "plans" / "shop.md"), "--claude", "--model", "m", "--slots", "1", "--runs", "50"]
    monkeypatch.setattr(sys, "argv", ["swarm.py", *args, "--out", str(out)])
    with pytest.raises(RuntimeError):
        swarm.main()
    assert len(asked) < 50
    assert len(out.read_text(encoding="utf-8").splitlines()) == 2


def test_arms_and_settings_do_not_share_a_key():
    run = {"plan": "p", "pins": [], "agents": 2, "mine": ["a"], "seed": 0, "model": "m", "temperature": 0.7}
    assert swarm.key(run) == swarm.key(run | {"arm": "fork"})
    assert len({swarm.key(run | x) for x in ({}, {"arm": "part"}, {"model": "n"}, {"temperature": 0})}) == 4


def test_a_noisy_job_cannot_break_the_others():
    noisy = {"m": "import os\nos.write(1, b'noise\\n')\nprint('mine')"}
    first, second = Sandbox()([(noisy, "m"), ({"n": "print(2)"}, "n")])
    assert (first["out"], second["out"]) == ("mine\n", "2\n")


def test_each_arm_changes_only_what_it_should():
    plan = swarm.read_plan(ROOT / "plans" / "shop.md")
    half = plan.modules[:4]
    text = {a: swarm.prompt(plan, plan.modules if a in swarm.WHOLE else half, 2, [], a) for a in swarm.ARMS}
    assert {a for a, t in text.items() if "engineers" in t} == {"fork", "told", "guess", "fork-bare", "fork-named"}
    assert {a for a, t in text.items() if "stand-in" in t} == set(swarm.ARMS) - swarm.WHOLE
    assert "developers" in text["reword"]
    extra = swarm.GUESS.removeprefix(swarm.FORK)
    assert extra.count(".") == 1
    assert text["guess"].replace(extra, "") == text["fork"]
    assert {a for a, t in text.items() if "demo_loyalty.py" in t} == swarm.WHOLE - set(swarm.BARE)
    assert {a for a, t in text.items() if "demo" not in t} == set(swarm.BARE)
    assert {a for a, t in text.items() if "interface:" in t} == set(swarm.NAMED)
    assert "\ninterface: left(product); take(product, quantity)\n" in text["fork-named"]


def test_logs_are_plain_json():
    for path in (ROOT / "runs").glob("*.jsonl"):
        assert all(json.loads(line)["reply"] for line in path.read_text(encoding="utf-8").splitlines())


def test_rust_is_compiled_and_judged():
    """a wrong name stops the compiler, a wrong unit does not"""
    till = "pub fn price() -> u32 { 250 }"
    demo = 'use crate::till;\npub fn main() { println!("{}", till::price()); }'
    good, unit, name = Sandbox("rust")(
        [
            ({"till": source, "demo_till": demo}, "demo_till")
            for source in (till, till.replace("250", "2"), "pub fn x() {}")
        ]
    )
    assert good == {"out": "250\n", "err": ""}
    assert unit == {"out": "2\n", "err": ""}
    assert name["err"].startswith("compile: error[E0425]")
    assert swarm.read_files("```rust\n// till.rs\npub fn price() {}\n```") == {"till": "pub fn price() {}\n"}


def test_geometry_of_two_dialects():
    """two dialects close every rectangle, and a shift that both sides share has a positive distance"""
    speaks = np.array([0] * 8 + [1] * 8)
    names, one = np.where(speaks, "fork", "solo"), np.array(["solo"] * 16)
    ends = np.where(speaks[:, None] == speaks, "works", "crash")
    never, faces = np.zeros((16, 16), bool), (np.arange(16), np.arange(16))
    rng = np.random.default_rng(0)
    table = geometry.Table(ends, names, names, never, faces)
    assert geometry.closes(table.fits) == 1
    assert np.isnan(geometry.closes(table.fits, speaks, speaks))  # different interfaces never fit here
    assert (geometry.shuffled(table, rng) == table.fits).all()  # nothing left to shuffle inside a pair of groups
    loose = geometry.shuffled(geometry.Table(ends, one, one, never, faces), rng)
    assert geometry.closes(loose) < 0.9
    assert (loose.sum(0) == table.fits.sum(0)).all()
    assert geometry.deal(table, "solo", "fork", rng)[0, 0] == 2
    assert max(geometry.chance([table], "solo", "fork", rng)) < 0.001
    table.right = names[::-1]
    assert geometry.deal(table, "solo", "fork", rng)[0, 0] == -2


def test_only_one_side_moves():
    """a prompt that changes the first authors only leaves no distance"""
    left, names = np.array([0] * 8 + [1] * 8), np.array(["solo"] * 8 + ["fork"] * 8)
    ends = np.where(left[:, None] == np.zeros(16), "works", "crash")
    table = geometry.Table(ends, names, names, np.zeros((16, 16), bool), (left, left))
    assert abs(geometry.deal(table, "solo", "fork", np.random.default_rng(0))[0, 0]) < 1e-9


def test_geometry_never_pairs_a_run_with_itself():
    """solo runs may work at home on one side only; the exact test still uses each run on one side"""
    left, right = [0, 1, 2, 3, 8, 9], [2, 3, 9, 10]  # which solo run each half comes from
    names = [np.array(["solo"] * len(runs) + ["fork"] * 4) for runs in (left, right)]
    same = np.zeros((10, 8), bool)
    same[:6, :4] = np.array(left)[:, None] == right
    table = geometry.Table(np.full((10, 8), "works"), names[0], names[1], same, (np.arange(10), np.arange(8)))
    assert abs(geometry.deal(table, "solo", "fork", np.random.default_rng(0))).max() < 1e-9


def test_rehearsing_finds_the_common_dialect():
    """when most halves speak one dialect, agents who rehearse alone meet more often than agents who do not"""
    speaks = np.array([0] * 12 + [1] * 4)
    fits = (speaks[:, None] == speaks).astype(float)
    first, reply, pair, search = (rehearse.meet(fits, 4, r, np.random.default_rng(0)) for r in rehearse.RULES)
    assert abs(first - 0.625) < 0.04
    assert min(reply, pair) > first + 0.1
    assert search > max(reply, pair)
