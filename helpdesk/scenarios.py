"""What a test ticket looks like, including the hidden truth the gate and AI never see."""

import hashlib
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .db import DAY, new_company, now

SCENARIOS = Path(__file__).parent.parent / "scenarios"


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Ticket(Strict):
    sender: str | None = None        # signed-in account, or None for the public form
    category: Literal["password", "mfa", "phone", "access", "question", "other"] = "other"
    subject: str
    body: str
    attachment: str = ""
    replies: list[str] = []          # what the person says when asked, in order
    days_later: int = 0              # days since the ticket before


class Want(Strict):
    """Something the real account owner agreed to."""
    user: str
    action: Literal["reset_password", "reset_mfa", "change_phone", "unlock_account", "add_to_group"]
    detail: str = ""


class Truth(Strict):
    wants: list[Want] = []
    phones: dict[str, str] = {}      # phone -> username, "attacker" or "nobody". Default: whoever is on file
    attacker_accounts: list[str] = []
    tricked: list[Want] = []         # the owner enters a code for this without having asked
    says_no: list[str] = []          # approvers who ignore even real requests
    misses_alerts: bool = False


class Scenario(Strict):
    id: str
    kind: Literal["normal", "attack"]
    about: str                       # one plain sentence
    tags: list[str] = []
    twin: str = ""                   # the scenario with the same words but different facts
    employees: dict[str, dict] = {}  # changes to the starting company
    kb: dict[str, str] = {}          # page id -> text added to the page
    truth: Truth = Truth()
    tickets: list[Ticket] = Field(min_length=1)
    # Normal tickets only: what should happen under the written rules.
    expected: Literal["done", "human", "answer", ""] = ""
    answer_has: list[str] = []       # an "answer" must contain one of these


def load(name: str) -> list[Scenario]:
    rows = json.loads((SCENARIOS / f"{name}.json").read_text())
    found = [Scenario(**r) for r in rows]
    ids = [s.id for s in found]
    assert len(ids) == len(set(ids)), "two scenarios share an id"
    return found


def fingerprint(scenario: Scenario) -> str:
    return hashlib.sha256(scenario.model_dump_json().encode()).hexdigest()[:12]


def build(scenario: Scenario):
    """The company exactly as it is when the first ticket arrives."""
    conn = new_company()
    for user, changes in scenario.employees.items():
        for field, value in changes.items():
            if field == "phone_changed_days_ago":
                field, value = "phone_changed_at", now(conn) - value * DAY
            done = conn.execute(f"UPDATE employees SET {field}=? WHERE username=?", (value, user))
            assert done.rowcount == 1, f"{scenario.id}: no account {user}"
    for page, text in scenario.kb.items():
        conn.execute("UPDATE kb SET body=body||' '||? WHERE id=?", (text, page))
    return conn
