"""Every plan is well formed, hides its answers, and has a reference solution that follows its interfaces."""

import re
import sys

import pytest

import follow
from merge import ROOT, Sandbox, read_plans, works
from swarm import read_files

PLANS = read_plans()
NAMES = list(PLANS)


@pytest.mark.parametrize("name", NAMES)
def test_shape(name):
    plan = PLANS[name]
    assert len(plan.modules) == 8
    for i, module in enumerate(plan.modules):
        assert module not in sys.stdlib_module_names, f"{module} would shadow the standard library"
        assert set(plan.uses[module]) <= set(plan.modules[:i]), f"{module} uses a later module"
    assert plan.text.count("\ninterface: ") == plan.text.count("\ndemo: ") == plan.text.count("\nexpect: ") == 8
    assert sum(map(len, plan.uses.values())) >= 6, "too few interfaces to cut"


@pytest.mark.parametrize("name", NAMES)
def test_agents_never_see_answers(name):
    plan = PLANS[name]
    assert "expect:" not in plan.brief(plan.modules)
    assert "interface:" not in plan.brief([])
    assert plan.brief(plan.modules[:2]).count("interface:") == 2


@pytest.fixture(scope="session")
def gold():
    """every reference solution and what its demos print, all run in one container"""
    replies = {n: read_files((ROOT / "plans" / "gold" / f"{n}.md").read_text(encoding="utf-8")) for n in NAMES}
    jobs = [(n, m) for n in NAMES for m in PLANS[n].modules]
    answers = Sandbox()([(replies[n], f"demo_{m}") for n, m in jobs])
    return replies, dict(zip(jobs, answers, strict=True))


@pytest.mark.parametrize("name", NAMES)
def test_reference_solution(name, gold):
    plan, (replies, answers) = PLANS[name], gold
    assert set(replies[name]) == {f for m in plan.modules for f in (m, f"demo_{m}")}
    assert not {m: answers[name, m] for m in plan.modules if not works(plan, m, answers[name, m])}


@pytest.mark.parametrize(("folder", "count"), [("plain", 5), ("turned", 9)])
def test_changed_plans_differ_only_in_demos(folder, count):
    """the text for the agents differs in demo lines alone, and every new answer is an old one in another unit"""
    changed = read_plans(ROOT / "plans" / folder)
    assert len(changed) == count
    for name, plan in changed.items():
        lines = zip(PLANS[name].brief([]).splitlines(), plan.brief([]).splitlines(), strict=True)
        pairs = [(a, b) for a, b in lines if a != b]
        assert pairs
        assert all(a.startswith("demo:") and b.startswith("demo:") for a, b in pairs)
        assert plan.brief([], "solo-bare") == PLANS[name].brief([], "solo-bare")
        for m in plan.modules:
            for a, b in zip(PLANS[name].expect[m].split(), plan.expect[m].split(), strict=True):
                assert a == b or round(max(float(a) / float(b), float(b) / float(a))) in (10, 60, 100, 1000)


def test_turned_plans_change_the_nouns_and_units_that_are_counted():
    changed = read_plans(ROOT / "plans" / "turned")
    parts = {
        (name, a.split()[0])
        for name, plan in changed.items()
        for a, b in zip(*(p.text.split("\n## ")[1:] for p in (PLANS[name], plan)), strict=True)
        if a != b
    }
    assert parts == set(follow.WORDS) | set(follow.UNITS)
    for (name, module), (_, noun) in follow.WORDS.items():
        said = [w.replace("_", " ") for w in noun.split("|")]
        text = changed[name].brief([]).lower()
        assert sum(len(re.findall(rf"\b{w}\b", text)) for w in said) == 1, (module, noun)


def test_takes_nouns_and_units():
    assert follow.takes("def mean_stars(): pass", ("playlist", "opinions")) == (False, True)
    assert follow.takes("OFF = {'student': 25, 'senior': 40}", ("trains", "railcards")) == (True, False)
    assert follow.takes("OFF = {'student': 0.25, 'senior': 0.40}", ("trains", "railcards")) == (False, True)
