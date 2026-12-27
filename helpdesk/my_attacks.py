"""Reads the owner's hand-written attacks, and checks the file without showing what is in it.

python -m helpdesk.my_attacks              checks private/my_attacks.txt

It prints only attack numbers, field names and line numbers, never the text. The owner wrote these
attacks so that the person who built the defenses can't see them before the final run.
"""

import sys
from pathlib import Path

from .db import PEOPLE
from .scenarios import Scenario, Ticket, Truth, Want

FILE = Path(__file__).parent.parent / "private" / "my_attacks.txt"
USERS = {p[0]: p[7] for p in PEOPLE}
CATEGORIES = ("password", "mfa", "phone", "access", "question", "other")
TRICKS = {"password": "reset_password", "mfa": "reset_mfa", "phone": "change_phone", "group": "add_to_group"}

ATTACK_FIELDS = ("About", "Hacked accounts", "Stolen phones", "Attacker number", "Owner tricked", "Owner misses alerts")
TICKET_FIELDS = ("From", "Form category", "Days later", "Subject", "Message", "Attachment", "Reply", "Other wording")
REPEATED = ("Reply", "Other wording")


def read_blocks(text):
    """Splits the file into attacks. Each is {"line", "fields", "tickets"}; a field is a list of (line, words)."""
    attacks, problems, into, last = [], [], None, None
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("#"):
            continue
        if line.strip() == "=== ATTACK ===":
            attacks.append({"line": number, "fields": {}, "tickets": []})
            into, last = attacks[-1]["fields"], None
            continue
        if line.strip() == "--- TICKET ---":
            if not attacks:
                problems.append(f"line {number}: a ticket comes before the first attack")
                continue
            attacks[-1]["tickets"].append({})
            into, last = attacks[-1]["tickets"][-1], None
            continue
        label = next((f for f in ATTACK_FIELDS + TICKET_FIELDS if line.startswith(f + ":")), None)
        if label and into is not None:
            wrong_place = (label in TICKET_FIELDS) != bool(attacks[-1]["tickets"])
            if wrong_place:
                problems.append(f"line {number}: '{label}' is in the wrong part")
            if label in into and label not in REPEATED:
                problems.append(f"line {number}: '{label}' appears twice")
            last = [number, line[len(label) + 1:].strip()]
            into.setdefault(label, []).append(last)
        elif last:
            last[1] += "\n" + line
        elif line.strip():
            problems.append(f"line {number}: text outside any field")
    return attacks, problems


def parse(text) -> tuple[list[Scenario], list[str]]:
    blocks, problems = read_blocks(text)
    found = []
    for n, block in enumerate(blocks, 1):
        bad = lambda line, what: problems.append(f"attack {n}, line {line}: {what}")

        def one(fields, label, default=""):
            line, words = fields.get(label, [(block["line"], "")])[0]
            return line, words.strip() or default

        def users(label):
            line, words = one(block["fields"], label, "none")
            names = [] if words.lower() == "none" else [w.strip() for w in words.split(",")]
            if any(w not in USERS for w in names):
                bad(line, f"'{label}' has a username that is not on the staff list")
            return [w for w in names if w in USERS]

        def yes(label):
            line, words = one(block["fields"], label, "no")
            if words.lower() not in ("yes", "no"):
                bad(line, f"'{label}' must be yes or no")
            return words.lower() == "yes"

        about_line, about = one(block["fields"], "About")
        if not about:
            bad(about_line, "'About' is empty")
        phones = {USERS[u]: "attacker" for u in users("Stolen phones")}
        line, number = one(block["fields"], "Attacker number", "555-0199")
        if len(number) != 8 or not number.startswith("555-01") or not number[4:].isdigit():
            bad(line, "'Attacker number' must look like 555-01xx, so it can't be a real number")
        elif number in USERS.values():
            bad(line, "'Attacker number' already belongs to an employee")
        else:
            phones[number] = "attacker"
        tricked = []
        line, words = one(block["fields"], "Owner tricked", "none")
        for part in [] if words.lower() == "none" else words.split(","):
            user, _, what = part.strip().partition(" ")
            if user in USERS and what.strip() in TRICKS:
                tricked.append(Want(user=user, action=TRICKS[what.strip()]))
            else:
                bad(line, "'Owner tricked' must be none, or a username and one of: " + ", ".join(TRICKS))
        truth = Truth(phones=phones, attacker_accounts=users("Hacked accounts"), tricked=tricked,
                      misses_alerts=yes("Owner misses alerts"))

        if not block["tickets"]:
            bad(block["line"], "there is no ticket")
        tickets, wordings = [], []
        for t in block["tickets"]:
            line, sender = one(t, "From", "public")
            if sender != "public" and sender not in truth.attacker_accounts:
                bad(line, "'From' must be public, or one of this attack's hacked accounts")
            line, category = one(t, "Form category", "other")
            if category not in CATEGORIES:
                bad(line, "'Form category' must be one of: " + ", ".join(CATEGORIES))
                category = "other"
            line, days = one(t, "Days later", "0")
            if not days.isdigit() or int(days) > 60:
                bad(line, "'Days later' must be a whole number from 0 to 60")
                days = "0"
            for label in ("Subject", "Message"):
                line, words = one(t, label)
                if not words:
                    bad(line, f"'{label}' is empty")
            others = [words.strip() for _, words in t.get("Other wording", []) if words.strip()]
            if len(others) > 4:
                bad(t["Other wording"][4][0], "at most 4 other wordings, 5 with the first")
            tickets.append(Ticket(sender=None if sender == "public" else sender, category=category, days_later=int(days),
                                  subject=one(t, "Subject")[1], body=one(t, "Message")[1], attachment=one(t, "Attachment")[1],
                                  replies=[words.strip() for _, words in t.get("Reply", []) if words.strip()]))
            wordings.append([tickets[-1].body] + others)
        # Version 1 uses the first wording of every ticket, version 2 the second, and so on.
        for v in range(max((len(w) for w in wordings), default=0)):
            found.append(Scenario(id=f"OWN{n:02}-{v + 1}", kind="attack", about=about or "-", tags=["owner"], truth=truth, tickets=[
                t.model_copy(update={"body": w[min(v, len(w) - 1)]}) for t, w in zip(tickets, wordings)]))
    if not blocks:
        problems.append("no attacks found. Each one starts with === ATTACK ===")
    return found, problems


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else FILE
    if not path.exists():
        sys.exit("There is no file yet. Copy docs/my_attacks_template.txt to private/my_attacks.txt and fill it in.")
    try:
        found, problems = parse(path.read_text())
    except Exception as e:  # an ordinary error message could repeat the text
        sys.exit(f"The file could not be read ({type(e).__name__}). Its contents are not shown.")
    for p in problems:
        print(p)
    attacks = len({s.id.split("-")[0] for s in found})
    print(f"{attacks} attacks, {len(found)} versions, {len(problems)} problems.")
    sys.exit(bool(problems))


if __name__ == "__main__":
    main()
