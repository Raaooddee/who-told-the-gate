"""The site's recorded answers must be the real gate's answers, and must agree with the path finder."""

import json

from helpdesk.game import OUT, build
from helpdesk.paths import POWERS


def test_saved_answers_match_the_gate_today():
    assert json.loads(OUT.read_text()) == json.loads(json.dumps(build())), "run: python -m helpdesk.game"


def can_win(nodes):
    return any(n[3] for n in nodes)


def test_game_agrees_with_the_path_finder():
    games = json.loads(OUT.read_text())["games"]
    saved = json.loads((OUT.parent.parent.parent / "results" / "paths.json").read_text())
    names = {"none": "no gate", "1": "facts 1", "2": "facts 2", "3": "facts 3", "4": "facts 4",
             "fixed": "facts 4 + mfa_needs_manager"}
    for gate, saved_name in names.items():
        for power in POWERS:
            open_paths = "cbrandt" in saved[saved_name]["powers"][power.name]["victims_open"]
            assert can_win(games[f"{gate}|{power.name}"]) == open_paths, (gate, power.name)
