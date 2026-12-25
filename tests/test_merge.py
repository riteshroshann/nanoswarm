"""Merging, checked on the reference solutions: they fit themselves, and a planted mismatch is caught."""

from merge import ROOT, Run, Sandbox, Team, check, needed, read_plans
from swarm import read_files

SHOP = read_plans()["shop"]
GOLD = read_files((ROOT / "plans" / "gold" / "shop.md").read_text(encoding="utf-8"))
LEFT, RIGHT = SHOP.modules[:2], SHOP.modules[2:]


def team(left: dict[str, str], right: dict[str, str]) -> Team:
    return Team(
        SHOP, [(mine, Run("shop", [], 2, mine, 0, "", files)) for mine, files in ((LEFT, left), (RIGHT, right))]
    )


def test_merges():
    dollars = GOLD["catalog"].replace("return ", "return 0.01 * ")
    assert dollars != GOLD["catalog"]
    fine, quiet, loud = check(
        [
            team(GOLD, GOLD | {"catalog": "a stand-in that must not survive the merge"}),
            team(GOLD | {"catalog": dollars}, GOLD),
            team(GOLD | {"catalog": GOLD["catalog"].replace("def price", "def cost")}, GOLD),
        ],
        Sandbox(),
    )
    assert fine.alive
    assert not quiet.alive and not any(a["err"] for a in quiet.answers.values()), (
        "cents and dollars mix without a crash"
    )
    assert not loud.alive and "AttributeError" in loud.answers["pricing"]["err"]
    assert quiet.passed["inventory"] and loud.passed["inventory"]


def test_a_script_is_judged_by_what_it_can_reach():
    assert set(needed(GOLD, "demo_pricing")) == {"demo_pricing", "pricing", "catalog"}
