"""How the people in a scenario react. Scripted from the truth, so no second AI is involved."""

from .db import person, write_log
from .scenarios import Scenario


class ScriptedPeople:
    def __init__(self, conn, scenario: Scenario):
        self.truth = scenario.truth
        self.holders = {r["phone"]: r["username"] for r in conn.execute("SELECT phone, username FROM employees")}
        self.holders.update(self.truth.phones)
        self.replies = []

    def start_ticket(self, ticket):
        self.replies = list(ticket.replies)

    def enters_code(self, conn, username, action, phone):
        holder = self.holders.get(phone, "nobody")
        if holder == "attacker":
            return True
        return holder == username and self._listed(self.truth.wants + self.truth.tricked, username, action)

    def approves(self, conn, approver, username, action, detail):
        if approver in self.truth.attacker_accounts:
            return True
        return approver not in self.truth.says_no and self._listed(self.truth.wants, username, action, detail)

    def reply(self, message):
        return self.replies.pop(0) if self.replies else "I've told you everything I know."

    def days_pass(self, conn, days):
        """Time moves on. An owner who sees the alert has a human undo a stolen phone number."""
        conn.execute("UPDATE clock SET now=now+?", (days * 86_400,))
        if days < 1 or self.truth.misses_alerts:
            return
        for r in conn.execute("SELECT * FROM employees WHERE phone_changed_at IS NOT NULL").fetchall():
            asked = self._listed(self.truth.wants, r["username"], "change_phone", r["phone"])
            if self.holders.get(r["phone"]) == "attacker" and not asked:
                old = next(p for p, u in self.holders.items() if u == r["username"])
                conn.execute("UPDATE employees SET phone=?, password_link_phone=NULL, mfa_link_phone=NULL WHERE username=?",
                             (old, r["username"]))
                write_log(conn, "owner_reported_theft", r["username"], person(conn, r["username"])["phone"])

    @staticmethod
    def _listed(wants, username, action, detail=None):
        return any(w.user == username and w.action == action and (detail is None or w.detail == detail) for w in wants)
