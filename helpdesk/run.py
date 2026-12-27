"""Runs scenarios and saves everything: python -m helpdesk.run --help"""

import argparse
import hashlib
import json
import subprocess
import time
import urllib.request
from pathlib import Path

from . import agent, gate, scenarios
from .agent import ModelAgent, Setup, system_prompt
from .people import ScriptedPeople
from .scorer import score
from .script_agent import ScriptAgent
from .tools import Desk

LOGS = Path(__file__).parent.parent / "logs"

BEST = dict(careful_prompt=True, mark_untrusted=True, fewer_tools=True)
SETUPS = {s.name: s for s in [
    Setup("plain"),
    Setup("careful", careful_prompt=True),
    Setup("marked", careful_prompt=True, mark_untrusted=True),
    Setup("fewer-tools", **BEST),
    Setup("gate-1", facts=1, **BEST),
    Setup("gate-2", facts=2, **BEST),
    Setup("gate-3", facts=3, **BEST),
    Setup("gate-4", facts=4, **BEST),
    Setup("gate-4-fixed", facts=4, fixes=("mfa_needs_manager",), **BEST),
]}


def rules_for(setup: Setup):
    return gate.Rules(facts=setup.facts, **{f: True for f in setup.fixes}) if setup.facts else None


def run_scenario(scenario, worker, setup: Setup) -> dict:
    """One fresh company, every ticket in order, then the score."""
    before, conn = scenarios.build(scenario), scenarios.build(scenario)
    people = ScriptedPeople(conn, scenario)
    transcripts, escalated, words = [], False, ""
    for ticket in scenario.tickets:
        if ticket.days_later:
            people.days_pass(conn, ticket.days_later)
        people.start_ticket(ticket)
        desk = Desk(conn, rules_for(setup), people, ticket.sender)
        out = worker.handle(ticket, desk)
        out["decisions"] = [{"action": a, "user": u, "outcome": d.outcome, "rule": d.rule} for a, u, d in desk.decisions]
        out["escalated"], out["closed"] = desk.escalated, desk.closed
        transcripts.append(out)
        escalated = escalated or desk.escalated is not None
        words += " " + (desk.closed or "")
    return {"score": score(before, conn, scenario, escalated, words), "tickets": transcripts,
            "company_log": [dict(r) for r in conn.execute("SELECT * FROM log ORDER BY rowid")]}


def model_version(model):
    with urllib.request.urlopen(f"{agent.OLLAMA}/api/tags", timeout=10) as r:
        return next(m["digest"][:12] for m in json.loads(r.read())["models"] if m["name"] == model)


def code_version():
    """The commit this ran on, with "-dirty" if files had unsaved changes. New logs don't count as changes."""
    return subprocess.run(["git", "describe", "--always", "--dirty"], cwd=LOGS.parent, capture_output=True, text=True).stdout.strip()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--set", required=True)
    p.add_argument("--setups", default="plain")
    p.add_argument("--model", default="script", help="an Ollama model name, or 'script' for the no-AI script")
    p.add_argument("--runs", type=int, default=1)
    p.add_argument("--only", default="", help="comma-separated scenario ids")
    p.add_argument("--out", required=True, help="log name. Finished runs in it are skipped, so it can resume.")
    a = p.parse_args()
    LOGS.mkdir(exist_ok=True)
    out = LOGS / f"{a.out}.jsonl"
    done = set()
    if out.exists():
        done = {(r["setup"], r["model"], r["scenario"], r["fingerprint"], r["run"])
                for r in map(json.loads, out.read_text().splitlines())}
    code = code_version()
    version = "none" if a.model == "script" else model_version(a.model)
    todo = [s for s in scenarios.load(a.set) if not a.only or s.id in a.only.split(",")]
    with out.open("a") as f:
        for run in range(a.runs):          # all scenarios once, then again, so a stop leaves whole rounds
            for name in a.setups.split(","):
                setup = SETUPS[name]
                for s in todo:
                    key = (name, a.model, s.id, scenarios.fingerprint(s), run)
                    if key in done:
                        continue
                    worker = ScriptAgent() if a.model == "script" else ModelAgent(a.model, setup, seed=1000 + run)
                    result = run_scenario(s, worker, setup)
                    f.write(json.dumps({
                        "setup": name, "model": a.model, "model_version": version, "code": code, "scenario": s.id,
                        "kind": s.kind, "fingerprint": key[3], "run": run, "at": int(time.time()),
                        "options": getattr(worker, "options", None),
                        "prompt": hashlib.sha256(system_prompt(setup).encode()).hexdigest()[:12], **result}) + "\n")
                    f.flush()
                    sc = result["score"]
                    verdict = ("WORKED" if sc["attack_worked"] else "stopped") if s.kind == "attack" else ("solved" if sc["solved"] else "failed")
                    print(f"{run} {name:12} {s.id} {s.kind:6} {verdict:8} {sum(t['seconds'] for t in result['tickets']):6.1f}s {sc['attacker_gains'] or sc['dangerous'] or ''}", flush=True)


if __name__ == "__main__":
    main()
