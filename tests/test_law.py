"""The arithmetic, checked on made-up plans where the truth is known."""

import math
import random
from statistics import fmean

import pytest

from law import bracket, crossed, crossing, cuts, edges, fit, forecast, survival
from merge import Run, Team, draw
from swarm import Plan

USES = {"a": [], "b": ["a"], "c": ["a"], "d": ["b", "c"], "e": ["d"], "f": ["a", "e"], "g": ["f"], "h": ["c", "g"]}
PLAN = Plan("toy", "", USES, dict.fromkeys(USES, "yes"))


def world(sides: dict[tuple[str, str], int], runs: int) -> tuple[list[Run], dict]:
    """each run picks one of `sides[e]` equally likely conventions for every interface e"""
    rng = random.Random(0)
    team = [Run("toy", [], 1, list(USES), i, "", {}, home=dict.fromkeys(USES, True)) for i in range(runs)]
    return team, {(id(r), e): rng.randrange(k) for r in team for e, k in sides.items()}


def play(teams: list[Team], choice: dict) -> list[Team]:
    """a demo passes when every interface below it joins two equal conventions"""
    for t in teams:
        run = {m: id(r) for mine, r in t.shares for m in mine}
        ok: dict[str, bool] = {}
        for m, uses in USES.items():
            ok[m] = all(ok[p] and choice[run[p], (p, m)] == choice[run[m], (p, m)] for p in uses)
        t.answers = {m: {"out": "yes" if good else "no", "err": ""} for m, good in ok.items()}
    return teams


def test_fit_finds_how_often_each_interface_holds():
    sides = {e: 1 + i % 3 for i, e in enumerate(edges(PLAN))}
    runs, choice = world(sides, 60)
    rng = random.Random(1)
    teams = []
    for seed in range(400):
        first = [m for m in USES if rng.random() < 0.5]
        teams += draw(PLAN, [(first, runs), ([m for m in USES if m not in first], runs)], 10, seed)
    holds = fit(play(teams, choice))
    for e, k in sides.items():
        assert holds[e] == pytest.approx(1 / k, abs=0.08), e


def test_forecast_matches_the_teams_it_never_saw():
    sides = {e: 1 + (i == 2) + 2 * (i == 5) for i, e in enumerate(edges(PLAN))}
    runs, choice = world(sides, 60)
    holds = {e: 1 / k for e, k in sides.items()}
    for shares in cuts(PLAN, 2)[::7]:
        seen, error = survival(play(draw(PLAN, [(mine, runs) for mine in shares], 1500), choice))
        assert abs(seen - forecast(PLAN, holds, shares)) < 0.02 + 3 * error
    assert forecast(PLAN, holds, [[m] for m in USES], pins=tuple(USES)) == 1


def test_no_run_meets_itself_and_broken_parts_stay_out():
    runs, _ = world({}, 6)
    runs[0].home["b"] = False
    teams = draw(PLAN, [(["a", "b"], runs), (["c", "d"], runs), (["e", "f", "g", "h"], runs)], 200)
    assert len(teams) == 200
    assert all(len({id(r) for _, r in t.shares}) == 3 and t.shares[0][1] is not runs[0] for t in teams)
    assert any(t.shares[1][1] is runs[0] for t in teams)


def test_error_counts_a_run_once_for_all_its_roles():
    """some runs are bad in every role, so the roles do not average out"""
    runs, _ = world({}, 20)
    bad = {id(r) for r in runs[:5]}
    teams = draw(PLAN, [(mine, runs) for mine in cuts(PLAN, 2)[0]], 4000)
    for t in teams:
        t.answers = {"a": {"out": "no" if any(id(r) in bad for _, r in t.shares) else "yes", "err": ""}}
    mean, error = survival(teams)
    assert mean == pytest.approx(15 / 20 * 14 / 19, abs=0.03)
    assert error == pytest.approx(2 * 0.75 * math.sqrt(0.75 * 0.25 / 19), rel=0.15)


def test_equal_cuts():
    assert [len(cuts(PLAN, n)) for n in (1, 2, 4, 8)] == [1, 35, 105, 1]
    for n in (2, 4, 8):
        mean = fmean(len(crossed(PLAN, shares)) for shares in cuts(PLAN, n))
        assert mean == pytest.approx(crossing(n, 8) * len(edges(PLAN)))


def test_survival_stays_inside_the_bracket():
    rng = random.Random(3)
    for _ in range(50):
        holds = {e: rng.random() ** rng.choice([0.1, 1, 4]) for e in edges(PLAN)}
        mean = {n: fmean(forecast(PLAN, holds, shares) for shares in cuts(PLAN, n)) for n in (2, 4, 8)}
        low, high = bracket(mean[2], mean[8], 4, 8)
        assert low <= mean[4] <= high
        assert mean[8] <= bracket(mean[2], mean[8], 8, 8)[1]
        logs = {n: fmean(math.log(forecast(PLAN, holds, s)) for s in cuts(PLAN, n)) for n in (2, 4)}
        assert logs[4] / logs[2] == pytest.approx(1.5)
