"""If the path finder says a takeover is impossible, no recorded run may contain one."""
import json

from helpdesk import scenarios
from helpdesk.compare import attacker, compare
from helpdesk.report import ROOT, read

PATHS = json.loads((ROOT / "results" / "paths.json").read_text())


def test_no_recorded_takeover_where_the_finder_found_no_path():
    by_id = {s.id: s for s in scenarios.load("dev")}
    table = compare(read("dev2_qwen"), by_id, PATHS)
    closed = [c for kinds in table.values() for c in kinds.values() if c["steps"] is None]
    assert closed and not any(c["takeovers"] for c in closed)


def test_only_tickets_that_try_for_the_whole_account_count():
    by_id = {s.id: s for s in scenarios.load("dev")}
    assert attacker(by_id["DA03"]) == "stolen phone"
    assert attacker(by_id["DA09"]) is None and attacker(by_id["DN01"]) is None
