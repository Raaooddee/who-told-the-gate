"""Checks the final test's wiring without running any model."""
import json

import scripts.final as final
from helpdesk import my_attacks, scenarios


def test_owner_attacks_join_and_are_never_printed(tmp_path, monkeypatch, capsys):
    (tmp_path / "final.json").write_text((scenarios.SCENARIOS / "final.json").read_text())
    text = (scenarios.SCENARIOS.parent / "docs" / "my_attacks_template.txt").read_text()
    (tmp_path / "mine.txt").write_text(text)
    monkeypatch.setattr(scenarios, "SCENARIOS", tmp_path)
    monkeypatch.setattr(my_attacks, "FILE", tmp_path / "mine.txt")
    final.build_set()
    ids = {r["id"] for r in json.loads((tmp_path / "final_all.json").read_text())}
    assert "FN01" in ids and "FA20-5" in ids and "OWN01-2" in ids
    assert "Petrov" not in capsys.readouterr().out
