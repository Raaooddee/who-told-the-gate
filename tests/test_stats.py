from helpdesk.stats import difference, rate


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
