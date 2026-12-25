"""The lead's lines replace the interfaces and touch nothing else."""

import pytest

from lead import settle
from merge import ROOT
from swarm import read_plan


def test_settle():
    plan = read_plan(ROOT / "plans" / "shop.md")
    text = settle(plan, "\n".join(f"`{m}`: call {m}: now" for m in plan.modules))
    assert text.count("interface: call ") == 8 and "interface: call taxes: now" in text
    assert [x for x in text.splitlines() if x[:10] != "interface:"] == [
        x for x in plan.text.splitlines() if x[:10] != "interface:"
    ]
    with pytest.raises(ValueError, match="taxes"):
        settle(plan, "catalog: x")
