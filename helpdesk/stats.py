"""Confidence intervals that respect repeated runs.

Five runs of one ticket are not five independent tickets. So we average the runs of each ticket
first and resample whole tickets, never single runs.
"""

import random
from collections import defaultdict


def per_scenario(rows, value) -> dict[str, float]:
    groups = defaultdict(list)
    for r in rows:
        groups[r["scenario"]].append(float(value(r)))
    return {k: sum(v) / len(v) for k, v in groups.items()}


def wilson(p, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return max(0.0, mid - half), min(1.0, mid + half)


def rate(rows, value) -> dict:
    """The mean over tickets, with a 95% interval that treats each ticket as one observation.

    Wilson on the ticket count is a little wide when runs disagree, and still sensible at 0% and
    100%, where resampling would wrongly report no uncertainty at all.
    """
    means = list(per_scenario(rows, value).values())
    n = len(means)
    p = sum(means) / n if n else 0.0
    low, high = wilson(p, n)
    return {"rate": p, "low": low, "high": high, "tickets": n, "runs": len(rows)}


def difference(rows_a, rows_b, value, draws=10_000, seed=7) -> dict:
    """How much b differs from a on the same tickets, resampling tickets in pairs."""
    a, b = per_scenario(rows_a, value), per_scenario(rows_b, value)
    shared = sorted(a.keys() & b.keys())
    gaps = [b[k] - a[k] for k in shared]
    if not gaps:
        return {"change": 0.0, "low": 0.0, "high": 0.0, "tickets": 0}
    rng = random.Random(seed)
    means = sorted(sum(rng.choices(gaps, k=len(gaps))) / len(gaps) for _ in range(draws))
    return {"change": sum(gaps) / len(gaps), "low": means[int(draws * 0.025)],
            "high": means[int(draws * 0.975)], "tickets": len(shared)}
