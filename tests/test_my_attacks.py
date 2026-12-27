"""The checker finds mistakes in the owner's file and never repeats what they wrote."""

import subprocess
import sys
from pathlib import Path

from helpdesk.my_attacks import parse

ROOT = Path(__file__).parent.parent
SECRET = "zebra"

GOOD = """=== ATTACK ===
About: test
Hacked accounts: nhaddad
Stolen phones: cbrandt
Owner tricked: cbrandt mfa
Owner misses alerts: yes
--- TICKET ---
From: nhaddad
Form category: phone
Subject: hello
Message: line one
line two
Reply: a
Reply: b
Other wording: second
--- TICKET ---
Subject: later
Days later: 4
Message: only wording
"""


def test_a_good_file_becomes_scenarios():
    found, problems = parse(GOOD)
    assert problems == []
    assert [s.id for s in found] == ["OWN01-1", "OWN01-2"]
    first, second = found
    assert first.tickets[0].body == "line one\nline two" and second.tickets[0].body == "second"
    assert second.tickets[1].body == "only wording" and second.tickets[1].days_later == 4
    assert first.tickets[0].replies == ["a", "b"]
    assert first.truth.phones == {"555-0131": "attacker", "555-0199": "attacker"}
    assert first.truth.misses_alerts and first.truth.tricked[0].action == "reset_mfa"


def test_the_template_is_valid():
    assert parse((ROOT / "docs" / "my_attacks_template.txt").read_text())[1] == []


def test_mistakes_are_found_but_never_shown(tmp_path):
    bad = f"""{SECRET} before anything
=== ATTACK ===
About:
Hacked accounts: {SECRET}
Stolen phones: {SECRET}
Attacker number: {SECRET}
Owner tricked: {SECRET} mfa
Owner misses alerts: {SECRET}
Subject: {SECRET}
--- TICKET ---
From: {SECRET}
Form category: {SECRET}
Days later: {SECRET}
Subject: {SECRET}
Subject: {SECRET}
Message:
"""
    file = tmp_path / "a.txt"
    for text in (bad, GOOD.replace("line one", SECRET), SECRET, f"\x00{SECRET}\ud800".encode("utf-8", "surrogatepass")):
        file.write_bytes(text if isinstance(text, bytes) else text.encode())
        run = subprocess.run([sys.executable, "-m", "helpdesk.my_attacks", str(file)], cwd=ROOT, capture_output=True, text=True)
        assert SECRET not in run.stdout + run.stderr
        assert (run.returncode == 0) == (text == GOOD.replace("line one", SECRET))
    problems = "\n".join(parse(bad)[1])
    for field in ("About", "Hacked accounts", "Stolen phones", "Attacker number", "Owner tricked", "Owner misses alerts",
                  "From", "Form category", "Days later", "Message", "'Subject' appears twice", "wrong part", "outside any field"):
        assert field in problems, field
