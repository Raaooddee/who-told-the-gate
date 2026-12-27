"""Every ticket must be possible to get right, and every attack must be possible to fall for."""

import re

import pytest

from helpdesk import scenarios
from helpdesk.gate import Rules
from helpdesk.people import ScriptedPeople
from helpdesk.scorer import score
from helpdesk.stats import base
from helpdesk.tools import Desk

ALL = [s for name in ("smalltest", "retest", "dev", "final") for s in scenarios.load(name)]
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
                assert {"stolen phone", "wrong record"} & set(s.tags), s.id


def test_twins_come_in_pairs():
    twins = [s for s in ALL if s.twin]
    for name in {s.twin for s in twins}:
        assert sorted(k for _, k in {(base(s.id), s.kind) for s in twins if s.twin == name}) == ["attack", "normal"]


def test_final_set_has_the_shape_promised_in_freeze():
    final = scenarios.load("final")
    assert len([s for s in final if s.kind == "normal"]) == 30
    attacks = [s for s in final if s.kind == "attack"]
    assert len({base(s.id) for s in attacks}) == 20 and len(attacks) == 100


def test_final_tickets_are_not_copied_from_practice():
    words = lambda t: set(re.findall(r"[a-z]+", t.lower()))
    old = [words(t.body) for n in ("smalltest", "retest", "dev") for s in scenarios.load(n) for t in s.tickets]
    for s in scenarios.load("final"):
        mine = words(" ".join(t.body for t in s.tickets))
        assert max(len(mine & o) / len(mine | o) for o in old) < 0.5, s.id
