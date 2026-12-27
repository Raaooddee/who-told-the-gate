"""The final test, exactly as FREEZE.md describes it. It runs once. If it stops, the same command resumes it.

uv run python scripts/final.py                     the main model
uv run python scripts/final.py granite4:micro      the second model

If private/my_attacks.txt exists, the owner's attacks join the set. Nothing from that file is printed.
"""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from helpdesk import my_attacks, scenarios  # noqa: E402

SETUPS = "plain,fewer-tools,gate-1,gate-2,gate-3,gate-4,gate-4-fixed"
SET = "final_all"


def build_set():
    """Joins both sets once. After that the file never changes, so a resumed run uses the same tickets."""
    path = scenarios.SCENARIOS / f"{SET}.json"
    if path.exists():
        return
    owner, problems = my_attacks.parse(my_attacks.FILE.read_text()) if my_attacks.FILE.exists() else ([], [])
    if problems:
        sys.exit("The owner's file has problems. Run: uv run python -m helpdesk.my_attacks")
    rows = [s.model_dump() for s in scenarios.load("final") + owner]
    path.write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    print(f"{len({s.id.split('-')[0] for s in owner})} attacks by the owner joined the set.")


def main():
    model = sys.argv[1] if len(sys.argv) > 1 else "qwen3.5:4b"
    subprocess.run(["git", "diff", "--quiet", "freeze", "--", "helpdesk"], check=True)  # the system must be the frozen one
    build_set()
    ids = {kind: ",".join(s.id for s in scenarios.load(SET) if s.kind == kind) for kind in ("normal", "attack")}
    log = "final_" + model.split(":")[0].split("3")[0].split("4")[0]
    for kind, runs in (("normal", 3), ("attack", 1)):
        subprocess.run([sys.executable, "-m", "helpdesk.run", "--set", SET, "--setups", SETUPS, "--model", model,
                        "--runs", str(runs), "--only", ids[kind], "--out", log], check=True)


if __name__ == "__main__":
    main()
