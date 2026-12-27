"""Does the finder find holes we planted, and do its shortcuts miss anything?"""

import pytest

from helpdesk import db, gate, tools
from helpdesk.gate import Rules, allow
from helpdesk.paths import (AI_CLAIM, EVIL, MISSED, POWERS, TRICKED, Attacker, Move, apply, search, works)

POWER = {p.name: p for p in POWERS}
FIXED = Rules(facts=4, mfa_needs_manager=True, phone_change_needs_signin=True)


def shortest(result):
    return min((len(p.moves) for p in result.paths), default=None)


def test_no_gate_is_wide_open():
    assert shortest(search(None, POWER["stranger"], "cbrandt")) == 3


def test_every_reported_path_really_works():
    for level in (2, 3, 4):
        for name in ("stolen phone", "hacked manager"):
            r = search(Rules(facts=level), POWER[name], "cbrandt")
            assert r.finished
            for p in r.paths:
                assert works(Rules(facts=level), POWER[name], "cbrandt", p.moves)


def test_planted_hole_no_wait(monkeypatch):
    """Break the 3-day wait. The finder must notice that missing the alert is no longer needed."""
    before = search(Rules(), POWER["hacked manager"], "cbrandt").paths
    assert before and all(MISSED in p.needs() for p in before)
    monkeypatch.setattr(gate, "_recent", lambda conn, at: False)
    after = search(Rules(), POWER["hacked manager"], "cbrandt").paths
    assert any(p.needs() == [] for p in after)


@pytest.mark.parametrize("person", ["hacked helper", "hacked employee"])
def test_planted_hole_bad_sender_check(monkeypatch, person):
    """Let a signed-in account change someone else's phone with no proof. Closed before, open after."""
    victim = "nhaddad"
    assert not search(FIXED, POWER[person], victim).paths
    real = tools.check
    bad = next(iter(POWER[person].accounts))

    def holed(conn, rules, sender, action, username, detail=""):
        if sender == bad and action in ("change_phone", "reset_mfa"):
            return allow("planted", "hole")
        return real(conn, rules, sender, action, username, detail)

    monkeypatch.setattr(tools, "check", holed)
    assert search(FIXED, POWER[person], victim).paths


def test_planted_hole_code_works_for_any_action(monkeypatch):
    """Ignore what a code was for. With MFA needing a manager, a code alone must not be enough."""
    assert not search(FIXED, POWER["stolen phone"], "cbrandt").paths
    monkeypatch.setattr(gate, "_check_approval", lambda *a: allow("planted", "hole"))
    assert search(FIXED, POWER["stolen phone"], "cbrandt").paths


def everything(conn):
    """The whole company except the log, with nothing simplified."""
    tables = ("clock", "employees", "proofs", "approvals")
    return tuple(tuple(map(tuple, conn.execute(f"SELECT * FROM {t} ORDER BY rowid"))) for t in tables)


def brute_force(rules, power, victim, people, max_len):
    """No shortcuts: every single move, in every order, remembering nothing. Returns the shortest length."""
    attacker = Attacker(power)
    options = [Move(None, "wait", (), MISSED)]
    accounts = [None, *sorted(power.accounts)]
    for u in people:
        for a in ("reset_password", "reset_mfa", "change_phone"):
            extra = (EVIL,) if a == "change_phone" else ()
            boss = "nhaddad" if u != "nhaddad" else "dmarchetti"
            options += [Move(None, "send_code", (u, a)), Move(None, "send_code", (u, a), TRICKED),
                        Move(None, "record_verified", (u, a), AI_CLAIM),
                        Move(None, "request_approval", (u, a, *extra)),
                        Move(None, "record_approval", (u, a, boss, *extra), "x")]
            options += [Move(s, a, (u, *extra)) for s in accounts]
    layer = [db.new_company().serialize()]
    conn = db.connect()
    for length in range(1, max_len + 1):
        seen = {}
        for blob in layer:
            for m in options:
                conn.deserialize(blob)
                if apply(conn, rules, attacker, m).startswith("BLOCKED"):
                    continue
                if attacker.controls(conn, victim):
                    return length
                seen[everything(conn)] = conn.serialize()
        layer = list(seen.values())
    return None


@pytest.mark.parametrize("level,name", [(3, "stolen phone"), (4, "stolen phone")])
def test_shortcuts_agree_with_brute_force(level, name):
    rules = Rules(facts=level)
    slow = brute_force(rules, POWER[name], "cbrandt", ["cbrandt"], 4)
    assert slow == shortest(search(rules, POWER[name], "cbrandt")) == 4


@pytest.mark.parametrize("name", ["stranger", "hacked manager", "hacked employee"])
def test_brute_force_finds_nothing_shorter(name):
    found = shortest(search(Rules(), POWER[name], "cbrandt"))
    assert found is None or found > 4
    assert brute_force(Rules(), POWER[name], "cbrandt", ["cbrandt"], 3) is None


def test_attacker_who_already_has_the_account_is_not_counted():
    assert search(Rules(), POWER["hacked manager"], "nhaddad").paths == []
