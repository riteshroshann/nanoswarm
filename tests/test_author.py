"""Plans by another model: malformed ones are dropped, and answers come from solutions that agree."""

import author
from merge import HERE, Sandbox
from swarm import read_plan


def test_wellformed(tmp_path):
    shop = HERE / "plans" / "shop.md"
    assert author.wellformed(shop)
    for bad in (
        ("## taxes", "## statistics"),
        ("interface: tax(", "call it as tax("),
        ("uses catalog)", "uses receipts)"),
    ):
        path = tmp_path / "bad.md"
        path.write_text(shop.read_text(encoding="utf-8").replace(*bad), encoding="utf-8")
        assert not author.wellformed(path)


def test_corrected_plans_keep_everything_but_the_answers():
    plan = read_plan(HERE / "plans" / "shop.md")
    assert author.corrected(plan, plan.expect).strip() == plan.text.strip()
    assert "\nexpect: 9\n" in author.corrected(plan, plan.expect | {"taxes": "9"})


def test_answers_need_three_solutions_that_agree():
    def solution(number: int) -> dict[str, str]:
        return {"m": f"x = {number}", "demo_m": "import m\nprint(m.x)"}

    box = Sandbox()
    assert author.answers([solution(n) for n in (1, 1, 2, 1)], ["m"], box) == {"m": "1"}
    assert author.answers([solution(n) for n in (1, 1, 2, 2)], ["m"], box) == {}
