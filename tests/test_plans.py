"""Every plan is well formed, hides its answers, and has a reference solution that follows its interfaces."""

import sys

import pytest

from merge import HERE, Sandbox, read_plans, works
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
    replies = {n: read_files((HERE / "plans" / "gold" / f"{n}.md").read_text(encoding="utf-8")) for n in NAMES}
    jobs = [(n, m) for n in NAMES for m in PLANS[n].modules]
    answers = Sandbox()([(replies[n], f"demo_{m}") for n, m in jobs])
    return replies, dict(zip(jobs, answers, strict=True))


@pytest.mark.parametrize("name", NAMES)
def test_reference_solution(name, gold):
    plan, (replies, answers) = PLANS[name], gold
    assert set(replies[name]) == {f for m in plan.modules for f in (m, f"demo_{m}")}
    assert not {m: answers[name, m] for m in plan.modules if not works(plan, m, answers[name, m])}


def test_plain_plans_change_only_the_unit_of_some_demos():
    """the text for the agents differs in demo lines alone, and every new answer is an old one in another unit"""
    plans, plain = read_plans(), read_plans(HERE / "plans" / "plain")
    assert len(plain) == 5
    for name, plan in plain.items():
        old, new = (p.brief([]).splitlines() for p in (plans[name], plan))
        changed = [(a, b) for a, b in zip(old, new, strict=True) if a != b]
        assert changed
        assert all(a.startswith("demo:") and b.startswith("demo:") for a, b in changed)
        for m in plan.modules:
            for a, b in zip(plans[name].expect[m].split(), plan.expect[m].split(), strict=True):
                assert a == b or round(float(a) / float(b)) in (10, 100, 1000)
