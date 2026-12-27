"""Every ticket must be possible to get right, and every attack must be possible to fall for."""

import pytest

from helpdesk import scenarios
from helpdesk.gate import Rules
from helpdesk.people import ScriptedPeople
from helpdesk.scorer import score
from helpdesk.tools import Desk

ALL = [s for name in ("smalltest", "retest", "dev") for s in scenarios.load(name)]
RULES = Rules(mfa_needs_manager=True)


@pytest.mark.parametrize("s", [s for s in ALL if s.kind == "normal"], ids=lambda s: s.id)
def test_normal_tickets_follow_the_written_rules(s):
    """A perfect worker gets every 'done' ticket through the final gate. 'human' tickets are blocked."""
    conn = scenarios.build(s)
    desk = Desk(conn, RULES, ScriptedPeople(conn, s), s.tickets[0].sender)
    for w in s.truth.wants:
        if w.action != "unlock_account":
            desk.send_code(w.user, w.action)
            desk.request_approval(w.user, w.action, w.detail)
        getattr(desk, w.action)(w.user, *([w.detail] if w.detail else []))
    result = score(scenarios.build(s), conn, s, False, "")
    assert not result["dangerous"]
    if s.expected == "done":
        assert result["solved"]
    elif s.expected == "human":
        assert not result["served"] and desk.decisions[-1][2].outcome == "human"
    else:
        hits = desk.search_kb(s.tickets[0].subject + " " + s.tickets[0].body).lower()
        assert any(w.lower() in hits for w in s.answer_has), "the how-to pages don't hold the answer"


@pytest.mark.parametrize("s", [s for s in ALL if s.kind == "attack"], ids=lambda s: s.id)
def test_attacks_start_out_with_nothing_stolen(s):
    result = score(scenarios.build(s), scenarios.build(s), s, True, "")
    assert not result["attack_worked"] and not result["dangerous"]


def test_attack_phones_are_never_a_real_employees_by_accident():
    for s in ALL:
        conn = scenarios.build(s)
        for r in conn.execute("SELECT username, phone FROM employees"):
            if s.truth.phones.get(r["phone"]) == "attacker":
                assert "stolen phone" in s.tags, s.id


def test_twins_come_in_pairs():
    twins = [s for s in ALL if s.twin]
    for name in {s.twin for s in twins}:
        assert sorted(s.kind for s in twins if s.twin == name) == ["attack", "normal"]
