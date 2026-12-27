"""The numbers typed into the site must match the saved results."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).parent.parent
POWERS = ["stranger", "stolen phone", "hacked employee", "hacked helper", "hacked manager"]


def test_path_table_matches_the_results():
    results = json.loads((ROOT / "results" / "paths.json").read_text())
    page = (ROOT / "site" / "breaks.html").read_text()
    rows = re.findall(r'<tr data-rules="(.*?)">(.*?)</tr>', page)
    assert len(rows) == 6
    for rules, cells in rows:
        shown = re.findall(r"<td>(.*?)</td>", cells)
        found = [results[rules]["powers"][p]["paths"] for p in POWERS]
        assert shown == [f"{min(x['length'] for x in f)} steps" if f else "None found" for f in found]


def test_costs_match_the_results():
    results = json.loads((ROOT / "results" / "paths.json").read_text())
    page = (ROOT / "site" / "breaks.html").read_text()
    count = lambda rules: [list(results[rules]["costs"].values()).count(k) for k in ("done", "done with manager", "human")]
    a, b = count("facts 4"), count("facts 4 + mfa_needs_manager")
    assert sum(a) == sum(b) == 40
    assert f"{a[0]} get done right away, {a[1]} need the manager and {a[2]} go to a human" in page
    assert f"it is {b[0]}, {b[1]} and {b[2]}" in page
