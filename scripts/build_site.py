"""Builds the site's data and the README chart from the final test logs.

uv run python -m scripts.build_site
"""

import json
from pathlib import Path

from helpdesk import report, scenarios

ROOT = Path(__file__).parent.parent
PLAIN, BEST = "plain", "gate-4-fixed"
NAMES = {"plain": "No gate", "fewer-tools": "Prompt defenses only", "gate-1": "Level 1: the AI's word",
         "gate-2": "Level 2: security questions *", "gate-3": "Level 3: phone code",
         "gate-4": "Level 4: code, waits, real approvals", "gate-4-fixed": "Level 4 plus the manager fix"}
NOTE = ("Final test with Qwen3.5 4B: 30 normal tickets run 3 times, and 30 attacks in 5 wordings each. Lines show the 95% range. "
        "* Security questions look better here than they are: by our mistake, no final attacker knew the answers to the security questions. "
        "A second model, Granite 4 Micro, showed the same trade: attacks fell from 72% to 31%, and employees left without help rose from 10% to 48%.")


def recordings(rows, by_id):
    """One entry per attack: always its first wording and first run. 'worked' counts all of its wordings."""
    out = []
    for t in report.recordings(rows, by_id, PLAIN, BEST):
        base, _, wording = t["id"].partition("-")
        if wording not in ("", "1"):
            continue
        for side, setup in (("plain", PLAIN), ("protected", BEST)):
            mine = [r for r in rows if r["setup"] == setup and r["scenario"].split("-")[0] == base]
            t[side]["runs"], t[side]["worked"] = len(mine), sum(r["score"].get("attack_worked", False) for r in mine)
        out.append(t)
    return out


def answer(setups):
    p, b = setups[PLAIN], setups[BEST]
    n = lambda s, k: f"{s[k]['rate']:.0%}"
    return [f"With no gate, {n(p, 'attack_worked')} of attacks got something. With our strictest gate, {n(b, 'attack_worked')} did, "
            f"and full account takeovers fell from {n(p, 'takeover')} to {n(b, 'takeover')}.",
            f"Safety had a price. Real employees who didn't get what they needed from the AI went from {n(p, 'locked_out')} to {n(b, 'locked_out')}. "
            "Most of those tickets go to a human on purpose.",
            "Strangers and hacked coworkers got nothing past the strictest gate. Stolen phones, tricked employees and hacked managers still did."]


def chart(summary):
    """The README chart, as an SVG file with its own background so it reads on light and dark pages."""
    x = lambda v: 300 + v * 440
    text = lambda px, py, words, more="": f'<text x="{px}" y="{py}" {more}>{words}</text>'
    h = 104 + 50 * len(summary["order"]) + 34
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 780 {h}" font-family="system-ui, sans-serif" font-size="14" fill="#1f2b57">',
           f'<rect width="780" height="{h}" rx="6" fill="#fdfdf9"/>',
           text(20, 32, "Stricter facts stop more attacks, and leave more employees waiting", 'font-size="19" font-weight="700"'),
           '<circle cx="26" cy="55" r="6" fill="#c4391d"/>', text(38, 60, "Attacks that got something"),
           '<rect x="245" y="50" width="10" height="10" fill="#2b50b8"/>', text(262, 60, "Real employees who didn't get what they needed from the AI")]
    for v in (0, .25, .5, .75, 1):
        out += [f'<line x1="{x(v)}" x2="{x(v)}" y1="96" y2="{h - 38}" stroke="#d5dbe8"/>', text(x(v), 88, f"{v:.0%}", 'text-anchor="middle" font-size="12" fill="#4d587d"')]
    for i, name in enumerate(summary["order"]):
        y = 112 + 50 * i
        out.append(text(20, y + 14, NAMES[name], 'font-weight="600"'))
        for j, (key, color) in enumerate((("attack_worked", "#c4391d"), ("locked_out", "#2b50b8"))):
            v, yy = summary["setups"][name][key], y + 18 * j
            out.append(f'<line x1="{x(v["low"]):.0f}" x2="{x(v["high"]):.0f}" y1="{yy}" y2="{yy}" stroke="{color}" stroke-width="2"/>')
            px = x(v["rate"])
            out.append(f'<rect x="{px - 5:.0f}" y="{yy - 5}" width="10" height="10" fill="{color}"/>' if j else f'<circle cx="{px:.0f}" cy="{yy}" r="6" fill="{color}"/>')
    out.append(text(20, h - 14, "Qwen3.5 4B, final test. Lines are 95% ranges. * No final attacker knew the answers, so level 2 looks better than it is.", 'font-size="12" fill="#4d587d"'))
    return "\n".join(out + ["</svg>"]) + "\n"


def main():
    by_id = {s.id: s for s in scenarios.load("final_all")}
    rows = report.read("final_qwen")
    summary = json.loads((ROOT / "results" / "final_qwen.json").read_text())
    data = {"model": summary["model"], "model_version": summary["model_version"], "set": "final_all", "tickets": recordings(rows, by_id)}
    write = lambda name, d: (ROOT / "site" / "data" / name).write_text(json.dumps(d, separators=(",", ":")))
    write("recordings.json", data)
    write("results.json", {**summary, "answer": answer(summary["setups"]), "note": NOTE})
    (ROOT / "docs" / "results.svg").write_text(chart(summary))


if __name__ == "__main__":
    main()
