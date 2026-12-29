"""ship.py laesst `Closes #N` unveraendert; `workflow.py nachweis` sagt das Schliessen an (#1570).

`Refs`-Umschreibung bei offenem nachgelagertem AC entfernt (#1712).

Spec: docs/specs/fast/ship-refs-nachgelagert-1570.md
"""
import importlib.util
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tests"))
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
from test_ship_closes_vermerk_906 import FakeGh, env, ship  # noqa: E402,F401

SPEC = ("# Spec\n\n## Acceptance Criteria\n\n- **AC-1:** sofort prüfbar.\n"
        "- **AC-2 (nachgelagert):** erst nach dem Merge belegbar.\n")


@pytest.fixture
def wf_env(env, monkeypatch, tmp_path):
    def setup(gh, evidence=None, spec=SPEC):
        env(gh)
        spec_file = tmp_path / "spec.md"
        spec_file.write_text(spec)
        wf = {"name": "x", "issue": "1570", "spec_file": str(spec_file)}
        if evidence is not None:
            wf["post_merge_evidence"] = evidence
        monkeypatch.setattr(ship, "_shipping_workflow", lambda: wf)
        return gh
    return setup


def test_ac3_ohne_nachgelagertes_ac_wie_bisher(wf_env, capsys):
    gh = wf_env(FakeGh(body="Beschreibung"), spec="## Acceptance Criteria\n\n- **AC-1:** normal.\n")
    assert ship.main(["--merge", "squash"]) == 0
    assert "Closes #1570" in gh.body


def test_ac3_mit_beleg_wie_bisher(wf_env, capsys):
    gh = wf_env(FakeGh(body="Beschreibung"),
                evidence={"AC-2": {"beleg": "im Betrieb gesehen", "at": "x"}})
    assert ship.main(["--merge", "squash"]) == 0
    assert "Closes #1570" in gh.body


def test_ac4_nachweis_sagt_schliessen_an(monkeypatch, tmp_path, capsys):
    import workflow
    spec = tmp_path / "spec.md"
    spec.write_text(SPEC + "- **AC-3 (nachgelagert):** auch später.\n")
    data = {"spec_file": str(spec), "issue": "1570"}
    monkeypatch.setattr(workflow, "_read_active", lambda: (data, "x"))
    monkeypatch.setattr(workflow, "_save_active", lambda d: None)
    monkeypatch.setattr(workflow, "_worktree_first_path", lambda p: Path(p))
    workflow.cmd_nachweis(["AC-2", "im Betrieb gesehen, ok"])
    assert "ISSUE_SCHLIESSEN" not in capsys.readouterr().out
    workflow.cmd_nachweis(["AC-3", "ebenfalls belegt, ok"])
    assert "ISSUE_SCHLIESSEN=#1570" in capsys.readouterr().out
