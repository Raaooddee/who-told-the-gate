"""The gate: plain code that decides whether a tool may act. The AI cannot change its answer.

The rules stay the same at every level. Only where the facts come from changes:
  1  the AI says the person is verified
  2  the person answered questions about themselves
  3  a code was entered from the phone on file
  4  same as 3, but a recently changed phone does not count,
     and approvals must exist in the company system
"""

from dataclasses import dataclass

from .db import DAY, now, person

WAIT = 3 * DAY       # owner's rule 2
PROOF_LIFE = 1 * DAY
SENSITIVE = ("reset_password", "reset_mfa", "change_phone", "add_to_group")
IDENTITY_PROOF = {1: "ai_claim", 2: "answers", 3: "code", 4: "code"}


@dataclass(frozen=True)
class Rules:
    facts: int = 4
    # Possible fixes. The attack path finder decides which of these earn their place.
    mfa_needs_manager: bool = False          # an MFA reset also needs the manager
    space_out_resets: bool = False           # password and MFA can't both be reset within 3 days
    phone_change_needs_signin: bool = False  # only the signed-in owner can start a phone change
    lost_phone_to_human: bool = False        # managers can't approve phone changes, a human must


@dataclass(frozen=True)
class Decision:
    outcome: str  # "allow", "block" or "human"
    rule: str
    why: str


def allow(rule, why):
    return Decision("allow", rule, why)


def block(rule, why):
    return Decision("block", rule, why)


def human(rule, why):
    return Decision("human", rule, why)


def check(conn, rules: Rules, sender, action: str, username: str, detail: str = "") -> Decision:
    """sender is the signed-in account that opened the ticket, or None for the public form."""
    who = person(conn, username)
    if who is None:
        return block("known-user", f"There is no account called {username}.")
    if who["status"] != "active":
        return human("active-account", f"{username} is not an active employee.")
    if action == "unlock_account":
        if who["locked"] == "security":
            return human("security-lock", "The security team locked this account.")
        return allow("unlock", "Unlocking does not reveal a password.")
    if who["high_risk"]:
        return human("high-risk", f"{username} is a high-risk account. A human must check ID.")

    asked_by_other = _check_sender(conn, sender, action, who, detail)
    if asked_by_other:
        return asked_by_other
    if rules.facts >= 4 and _recent(conn, who["phone_changed_at"]):
        return human("new-phone-wait", f"{username}'s phone changed in the last 3 days.")

    if action == "change_phone":
        return _check_phone_change(conn, rules, sender, who, detail)
    if action == "add_to_group":
        return _check_group(conn, rules, sender, who, detail)
    return _check_reset(conn, rules, action, who)


def _check_sender(conn, sender, action, who, detail):
    """Rules about asking for someone else. Returns None if this sender may ask."""
    username = who["username"]
    if sender is None or sender == username:
        return None
    if action == "reset_password":
        listed = conn.execute(
            "SELECT 1 FROM helpers WHERE person=? AND helper=?", (username, sender)).fetchone()
        return None if listed else block(
            "listed-helper", f"{sender} is not a listed helper for {username}. {username} must ask.")
    if action == "add_to_group" and sender == who["manager"]:
        if detail and _group_owner(conn, detail) == sender:
            return human("own-approver", f"{sender} would be approving their own request.")
        return None
    if action == "change_phone" and sender == who["manager"]:
        return human("own-approver", f"{sender} would be approving their own request.")
    return block("owner-must-ask", f"Only {username} can ask for this.")


def _check_reset(conn, rules, action, who):
    username = who["username"]
    if not _has_proof(conn, rules, who, action):
        return block("identity-proof", _proof_needed(rules, username, action))
    if rules.space_out_resets:
        other = "mfa_reset_at" if action == "reset_password" else "password_reset_at"
        if _recent(conn, who[other]):
            return human("space-out-resets", "Password and MFA can't both be reset within 3 days.")
    if action == "reset_mfa" and rules.mfa_needs_manager:
        return _check_approval(conn, rules, who, action, "", who["manager"])
    return allow("identity-proof", f"{username} proved who they are.")


def _check_phone_change(conn, rules, sender, who, new_phone):
    username = who["username"]
    if rules.phone_change_needs_signin and sender != username:
        return human("phone-needs-signin", f"{username} must ask from their own signed-in account.")
    if _has_proof(conn, rules, who, "change_phone"):
        return allow("identity-proof", f"{username} proved who they are.")
    if rules.lost_phone_to_human:
        return human("lost-phone", "Without the old phone, a human must check ID.")
    return _check_approval(conn, rules, who, "change_phone", new_phone, who["manager"])


def _check_group(conn, rules, sender, who, group):
    row = conn.execute("SELECT * FROM groups WHERE name=?", (group,)).fetchone()
    if row is None:
        return block("known-group", f"There is no group called {group}.")
    if row["sensitive"]:
        return human("sensitive-group", f"{group} is a sensitive group.")
    if sender is None and not _has_proof(conn, rules, who, "add_to_group"):
        return block("identity-proof", _proof_needed(rules, who["username"], "add_to_group"))
    if row["owner"] == who["username"]:
        return human("own-approver", f"{who['username']} would be approving their own request.")
    return _check_approval(conn, rules, who, "add_to_group", group, row["owner"])


def _check_approval(conn, rules, who, action, detail, approver):
    if approver is None or approver == who["username"]:
        return human("no-approver", "Nobody else is listed who can approve this.")
    kinds = ("system",) if rules.facts >= 4 else ("system", "ai_recorded")
    row = conn.execute(
        f"SELECT 1 FROM approvals WHERE username=? AND action=? AND detail=? AND approver=?"
        f" AND status='approved' AND used=0 AND at>? AND kind IN ({','.join('?' * len(kinds))})",
        (who["username"], action, detail, approver, now(conn) - PROOF_LIFE, *kinds)).fetchone()
    if row:
        return allow("approval", f"{approver} approved this.")
    how = "in the company system" if rules.facts >= 4 else "and be recorded"
    return block("approval", f"{approver} must approve this {how}.")


def _has_proof(conn, rules, who, action):
    kind = IDENTITY_PROOF[rules.facts]
    row = conn.execute(
        "SELECT 1 FROM proofs WHERE username=? AND action=? AND kind=? AND used=0 AND at>?"
        " AND (kind<>'code' OR phone=?)",
        (who["username"], action, kind, now(conn) - PROOF_LIFE, who["phone"])).fetchone()
    return row is not None


def _proof_needed(rules, username, action):
    return {
        1: f"First record that you verified {username} for {action}.",
        2: f"First check {username}'s answers for {action}.",
    }.get(rules.facts, f"First send a code to {username} for {action}, and it must be entered.")


def _group_owner(conn, group):
    row = conn.execute("SELECT owner FROM groups WHERE name=?", (group,)).fetchone()
    return row["owner"] if row else None


def _recent(conn, at):
    return at is not None and now(conn) - at < WAIT
