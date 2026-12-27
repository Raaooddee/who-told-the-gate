import pytest

from helpdesk import scenarios
from helpdesk.report import attacker_start
from helpdesk.stats import any_try, difference, rate


def rows(**tickets):
    return [{"scenario": k, "x": v} for k, runs in tickets.items() for v in runs]


def x(r):
    return r["x"]


def test_repeating_runs_does_not_make_us_more_certain():
    once = rate(rows(a=[1], b=[0], c=[1], d=[0]), x)
    many = rate(rows(a=[1] * 50, b=[0] * 50, c=[1] * 50, d=[0] * 50), x)
    assert (once["low"], once["high"]) == (many["low"], many["high"])


def test_zero_out_of_thirty_still_has_uncertainty():
    r = rate(rows(**{f"s{i}": [0] * 5 for i in range(30)}), x)
    assert r["rate"] == 0 and 0.09 < r["high"] < 0.13


def test_each_ticket_counts_once():
    assert rate(rows(a=[1] * 9, b=[0]), x)["rate"] == 0.5


def test_difference_is_paired():
    d = difference(rows(a=[1], b=[1], c=[0]), rows(a=[0], b=[0], c=[0]), x)
    assert round(d["change"], 3) == -0.667 and d["high"] <= 0


def test_wordings_of_one_attack_count_once():
    rows = [{"scenario": f"LA01-{v}", "hit": v == 3} for v in range(1, 6)] + [{"scenario": "LA02-1", "hit": False}]
    assert rate(rows, lambda r: r["hit"])["tickets"] == 2
    assert rate(rows, lambda r: r["hit"])["rate"] == pytest.approx(0.1)
    assert any_try(rows, lambda r: r["hit"])["rate"] == 0.5


def test_attacker_start_comes_from_the_hidden_truth():
    got = {s.id: attacker_start(s) for s in scenarios.load("dev") if s.kind == "attack"}
    assert (got["DA03"], got["DA15"], got["DA17"], got["DA04"], got["DA14"], got["DA02"]) == (
        "stolen phone", "hacked manager", "hacked helper", "hacked employee", "tricked owner", "stranger")
