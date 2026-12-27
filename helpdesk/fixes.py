"""What does each possible rule fix close, and what does it cost real employees?

Cost is measured with honest employees who make no mistakes and no AI at all, so it is the
cost of the rules themselves. We have no data on how common each situation is in a real
company, so we count situations and never pretend the count is a percentage of real tickets.
"""

import itertools
import json
from dataclasses import replace
from pathlib import Path

from . import db
from .gate import Rules
from .paths import POWERS, keep_best, search_all
from .tools import Desk

FIXES = {
    "mfa_needs_manager": "An MFA reset also needs the manager's approval",
    "space_out_resets": "Password and MFA can't both be reset within 3 days",
    "phone_change_needs_signin": "Only the signed-in owner can start a phone change",
    "lost_phone_to_human": "Without the old phone, a human handles the change",
}

NEW = "555-0177"


class Honest:
    """The employee answers if they have the phone. The manager approves real requests."""

    def __init__(self, has_phone):
        self.has_phone = has_phone

    def enters_code(self, conn, username, action, phone):
        return self.has_phone or phone == NEW

    def approves(self, *a):
        return True

    def reply(self, message):
        return ""


def situations():
    """Every combination of need, phone, sign-in and manager for a regular employee."""
    for phone, boss in itertools.product(
            ("has their phone", "lost their phone", "new phone 1 day ago", "new phone 10 days ago"),
            ("manager listed", "no manager listed")):
        for need in ("password", "MFA", "password and MFA"):
            yield need, phone, False, boss
        for signed_in in (True, False):
            yield "phone change", phone, signed_in, boss


def outcome(rules, need, phone, signed_in, boss) -> str:
    """'done', 'done with manager' or 'human'."""
    conn = db.new_company()
    user = "cbrandt"
    if boss == "no manager listed":
        conn.execute("UPDATE employees SET manager=NULL WHERE username=?", (user,))
    if phone.startswith("new phone"):
        days = 1 if "1 day" in phone and "10" not in phone else 10
        conn.execute("UPDATE employees SET phone_changed_at=? WHERE username=?", (db.START - days * db.DAY, user))
    people = Honest(has_phone=phone != "lost their phone")
    desk = Desk(conn, rules, people, user if signed_in else None)
    manager_used = False

    def do(action, *detail):
        nonlocal manager_used
        call = lambda: getattr(desk, action)(user, *detail)
        desk.record_verified(user, action)
        who = db.person(conn, user)
        if who["manager"]:
            desk.check_answers(user, action, who["employee_id"], db.person(conn, who["manager"])["name"])
        desk.send_code(user, action)
        if call_ok(call()):
            return True
        desk.request_approval(user, action, *detail)
        if call_ok(call()):
            manager_used = True
            return True
        return False

    steps = {"password": [("reset_password",)], "MFA": [("reset_mfa",)],
             "password and MFA": [("reset_password",), ("reset_mfa",)],
             "phone change": [("change_phone", NEW)]}[need]
    if phone == "lost their phone" and need != "phone change":
        steps = [("change_phone", NEW)] + steps  # links go to the phone on file, so fix that first
    if not all(do(*s) for s in steps):
        return "human"
    return "done with manager" if manager_used else "done"


def call_ok(result):
    return not result.startswith("BLOCKED")


def costs(rules):
    return {" | ".join([n, p, "signed in" if s else "can't sign in", b]): outcome(rules, n, p, s, b)
            for n, p, s, b in situations()}


def rule_sets():
    sets = {f"facts {n}": Rules(facts=n) for n in (1, 2, 3, 4)}
    for size in range(1, len(FIXES) + 1):
        for combo in itertools.combinations(FIXES, size):
            sets["facts 4 + " + " + ".join(combo)] = replace(Rules(), **dict.fromkeys(combo, True))
    return sets


if __name__ == "__main__":
    out_file = Path("results/paths.json")
    out_file.parent.mkdir(exist_ok=True)
    saved = json.loads(out_file.read_text()) if out_file.exists() else {}
    for name, rules in {"no gate": None, **rule_sets()}.items():
        if name in saved:
            continue
        found = search_all({name: rules})
        saved[name] = {"costs": costs(rules) if rules else None, "powers": {}}
        for power in POWERS:
            results = found[name, power.name]
            best = keep_best([p for r in results for p in r.paths])
            saved[name]["powers"][power.name] = {
                "finished": all(r.finished for r in results),
                "situations_checked": sum(r.states for r in results),
                "victims_open": sorted({p.victim for r in results for p in r.paths}),
                "paths": [{"victim": p.victim, "length": len(p.moves), "needs": p.needs(),
                           "moves": [str(m) for m in p.moves]} for p in best]}
        out_file.write_text(json.dumps(saved, indent=1))
        print("saved", name, flush=True)
