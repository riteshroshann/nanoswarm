"""One broken merge of each kind, really run."""

from causes import causes
from merge import Run, Sandbox, Team, check
from swarm import Plan

PLAN = Plan("toy", "", {"till": [], "shop": ["till"]}, {"till": "3", "shop": "3"})


def test_causes():
    till = {"till": "def price(): return 3", "demo_till": "import till\nprint(till.price())"}
    calls = {"price()": set(), "cost()": {"name"}, "price('rice')": {"arguments"}, "price()[0]": {"shape"},
             "price() * 100": {"value"}}  # fmt: skip
    teams = []
    for call in calls:
        shop = {"shop": f"import till\ndef pay(): return till.{call}", "demo_shop": "import shop\nprint(shop.pay())"}
        shares = [
            (["till"], Run("toy", [], 2, ["till"], 0, "", till)),
            (["shop"], Run("toy", [], 2, ["shop"], 0, "", shop)),
        ]
        teams.append(Team(PLAN, shares))
    assert [causes(t) for t in check(teams, Sandbox())] == list(calls.values())
