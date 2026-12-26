"""Issue #1674: Nachweise (`docs/artifacts/`) und ADRs (`docs/adr/`) sind kein App-Code.

Die Zeilengrenze zaehlte vom Workflow erzeugte Nachweise und Architektur-Entscheidungen
als Produktivcode (henemm/buha#173: 474/250 bei rund 305 Zeilen App-Code). Die PO-Regel
meint "+-250 Zeilen App-Code". Muster: tests/test_loc_framework_docs_294.py.
"""

import re
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_gate_coverage import _run_split_loc_check  # noqa: E402

MAX_LOC = 250

# Nachweise und ADRs: jede Gruppe allein liegt ueber der Grenze, damit ein
# "None" (kein Block) wirklich das Ausklammern beweist.
ARTIFACT_LINES = {
    "docs/artifacts/fix-x/adversary-dialog.md": 180,
    "docs/artifacts/fix-x/test-run-output.txt": 140,
}  # Summe 320 > 250
ADR_LINES = {
    "docs/adr/0042-loc-gate.md": 260,
}  # 260 > 250

# Gegenprobe-Code: genau eine Datei, nichts sonst im Diff. Erwartete Meldung
# leitet sich allein hieraus ab: Produktiv CODE_LINES/MAX_LOC = 300/250 (nicht 301,
# da keine weitere Zeile uebriger Doku oder Code mitlaeuft).
CODE_LINES = 300


def _numstat(lines: dict) -> str:
    return "".join(f"{n}\t0\t{path}\n" for path, n in lines.items())


def _check_without_project_config(tmp_path, monkeypatch, numstat: str):
    """Ruft _check_loc_delta ohne jeden scope_guard-Eintrag auf (Defaults greifen)."""
    import config_loader
    import edit_gate

    monkeypatch.setattr(config_loader, "load_config", lambda: {})
    orig_root = edit_gate._root
    edit_gate._root = tmp_path
    try:
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout=numstat)
            return edit_gate._check_loc_delta({}, {"name": "wf"})
    finally:
        edit_gate._root = orig_root


def test_ac1_artifacts_not_counted_without_project_config(tmp_path, monkeypatch):
    """AC-1: docs/artifacts/ geht ohne Projekt-Config nicht in prod_total ein."""
    result = _check_without_project_config(tmp_path, monkeypatch, _numstat(ARTIFACT_LINES))
    assert result is None, result


def test_ac2_adr_not_counted_without_project_config(tmp_path, monkeypatch):
    """AC-2: docs/adr/ geht ohne Projekt-Config nicht in prod_total ein."""
    result = _check_without_project_config(tmp_path, monkeypatch, _numstat(ADR_LINES))
    assert result is None, result


def test_ac1_ac2_project_excludes_keep_defaults(tmp_path, monkeypatch):
    """AC-1/AC-2: eigener (leerer) loc_exclude_patterns-Eintrag laesst die Defaults stehen."""
    cfg = {"max_loc_delta": MAX_LOC, "loc_exclude_patterns": []}
    numstat = _numstat({**ARTIFACT_LINES, **ADR_LINES})
    assert _run_split_loc_check(tmp_path, monkeypatch, numstat, cfg) is None


def test_ac3_code_next_to_evidence_still_blocks(tmp_path, monkeypatch):
    """AC-3: App-Code ueber der Grenze blockt unveraendert, Nachweise zaehlen nicht mit."""
    cfg = {"max_loc_delta": MAX_LOC, "loc_exclude_patterns": []}
    numstat = (_numstat({**ARTIFACT_LINES, **ADR_LINES})
               + _numstat({"core/hooks/edit_gate.py": CODE_LINES}))
    blocked = _run_split_loc_check(tmp_path, monkeypatch, numstat, cfg)
    assert blocked is not None
    assert f"Produktiv {CODE_LINES}/{MAX_LOC}" in blocked, blocked


def test_ac4_other_docs_still_count(tmp_path, monkeypatch):
    """AC-4: uebrige Doku (docs/foo.md) bleibt Produktivcode."""
    cfg = {"max_loc_delta": MAX_LOC, "loc_exclude_patterns": []}
    blocked = _run_split_loc_check(
        tmp_path, monkeypatch, _numstat({"docs/foo.md": CODE_LINES}), cfg)
    assert blocked is not None and f"Produktiv {CODE_LINES}/{MAX_LOC}" in blocked, blocked


def test_ac4_nested_same_named_dirs_still_count(tmp_path, monkeypatch):
    """AC-4: gleichnamige Ordner tiefer im Baum (src/docs/artifacts/) bleiben Produktivcode."""
    cfg = {"max_loc_delta": MAX_LOC, "loc_exclude_patterns": []}
    blocked = _run_split_loc_check(
        tmp_path, monkeypatch, _numstat({"src/docs/artifacts/x.py": CODE_LINES}), cfg)
    assert blocked is not None and f"Produktiv {CODE_LINES}/{MAX_LOC}" in blocked, blocked


def test_ac5_opt_out_counts_evidence_again(tmp_path, monkeypatch):
    """AC-5: exclude_framework_docs: false zaehlt Nachweise und ADRs wieder mit."""
    cfg = {"max_loc_delta": MAX_LOC, "loc_exclude_patterns": [],
           "exclude_framework_docs": False}
    lines = {**ARTIFACT_LINES, **ADR_LINES}
    expected = sum(lines.values())  # 180 + 140 + 260 = 580
    blocked = _run_split_loc_check(tmp_path, monkeypatch, _numstat(lines), cfg)
    assert blocked is not None and f"Produktiv {expected}/{MAX_LOC}" in blocked, blocked


def test_finish_measurement_uses_same_defaults(monkeypatch):
    """workflow.py misst loc_delta_final ueber get_scope_loc_config — gleiche Regel."""
    import config_loader
    monkeypatch.setattr(config_loader, "load_config", lambda: {})
    _, excludes = config_loader.get_scope_loc_config()
    for path in [*ARTIFACT_LINES, *ADR_LINES]:
        assert any(re.search(p, path) for p in excludes), path
    for path in ["docs/foo.md", "src/docs/artifacts/x.py", "src/docs/adr/y.md"]:
        assert not any(re.search(p, path) for p in excludes), path
