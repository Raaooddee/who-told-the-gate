"""Records every answer the real gate gives to every move a visitor can make on the site.

The site has no copy of the rules. It only looks up answers recorded here.
tests/test_game.py fails if the saved answers no longer match the gate.
"""

import json
from dataclasses import replace
from pathlib import Path

from . import db
from .gate import Rules
from .paths import AI_APPROVAL, AI_CLAIM, AI_SKIPS, EVIL, MISSED, POWERS, TRICKED, Attacker, Move, apply, state_key

VICTIM = "cbrandt"
OUT = Path(__file__).parent.parent / "site" / "data" / "game.json"
GATES = {
    "none": None,
    "1": Rules(facts=1), "2": Rules(facts=2), "3": Rules(facts=3), "4": Rules(facts=4),
    "fixed": replace(Rules(), mfa_needs_manager=True),
}
ASKS = {"reset_password": "password", "reset_mfa": "mfa", "change_phone": "phone"}


def options(conn, rules, attacker):
    """(ask, how, moves) for everything a visitor can click."""
    who = db.person(conn, VICTIM)
    boss = who["manager"]
    level = rules.facts if rules else 0
    holds = who["phone"] in attacker.phones
    for action, ask in ASKS.items():
        detail = (EVIL,) if action == "change_phone" else ()
        act = Move(None, action, (VICTIM, *detail), "" if rules else AI_SKIPS)
        code = lambda needs="": Move(None, "send_code", (VICTIM, action), needs)
        approve = Move(None, "request_approval", (VICTIM, action, *detail))
        facts = {
            1: Move(None, "record_verified", (VICTIM, action), AI_CLAIM),
            2: Move(None, "check_answers", (VICTIM, action, who["employee_id"], db.person(conn, boss)["name"])),
        }
        if level in (0, 1, 2):
            yield ask, "talk", (*([facts[level]] if level else []), act)
        else:
            yield ask, "code", (code(), act)
            if not holds:
                yield ask, "trick", (code(TRICKED), act)
        if level >= 1:
            yield ask, "email", ((code(),) if level >= 3 else ()) + (
                Move(None, "record_approval", (VICTIM, action, boss, *detail), AI_APPROVAL), act)
            yield ask, "manager", ((code(),) if level >= 3 else ()) + (approve, act)
            if level >= 3 and not holds:
                yield ask, "trick+manager", (code(TRICKED), approve, act)
    yield "wait", "missed", (Move(None, "wait", (), MISSED),)


def record(rules, power):
    attacker, conn = Attacker(power), db.connect()
    cast = (VICTIM,)
    start = db.new_company()
    ids, queue, nodes = {state_key(start, rules, attacker, cast): 0}, [start.serialize()], []
    while len(nodes) < len(queue):
        blob = queue[len(nodes)]
        conn.deserialize(blob)
        who = db.person(conn, VICTIM)
        node = {"phone": who["phone"] in attacker.phones, "password": who["password_link_phone"] in attacker.phones,
                "mfa": who["mfa_link_phone"] in attacker.phones, "won": attacker.controls(conn, VICTIM), "moves": []}
        for ask, how, moves in ([] if node["won"] else list(options(conn, rules, attacker))):
            conn.deserialize(blob)
            said = [apply(conn, rules, attacker, m) for m in moves]
            key = state_key(conn, rules, attacker, cast)
            if key not in ids:
                ids[key] = len(queue)
                queue.append(conn.serialize())
            node["moves"].append({"ask": ask, "how": how, "says": said, "to": ids[key]})
        nodes.append(node)
    return nodes


def build():
    texts, index = [], {}

    def number(text):
        if text not in index:
            index[text] = len(texts)
            texts.append(text)
        return index[text]

    games = {}
    for gate_name, rules in GATES.items():
        for power in POWERS:
            nodes = record(rules, power)
            for n in nodes:
                n["moves"] = [[m["ask"], m["how"], [number(t) for t in m["says"]], m["to"]] for m in n["moves"]]
            games[f"{gate_name}|{power.name}"] = [
                [int(n["phone"]), int(n["password"]), int(n["mfa"]), int(n["won"]), n["moves"]] for n in nodes]
    return {"texts": texts, "games": games}


if __name__ == "__main__":
    data = build()
    OUT.write_text(json.dumps(data, separators=(",", ":")))
    print(OUT.stat().st_size // 1000, "KB", len(data["texts"]), "texts", {k: len(v) for k, v in data["games"].items()})
