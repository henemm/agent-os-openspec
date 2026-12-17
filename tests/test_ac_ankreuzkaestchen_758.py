"""Issue #758 — AC-Zeilen mit Ankreuzkaestchen (`- [ ] **AC-1:** …`) erkennen.

Spec: docs/specs/modules/ac-ankreuzkaestchen-758.md
"""

import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
HOOKS = REPO / "core" / "hooks"
sys.path.insert(0, str(HOOKS))

import adversary_dialog  # noqa: E402
import edit_gate  # noqa: E402
import workflow  # noqa: E402
from hook_utils import extract_ac_entries  # noqa: E402

TEXT = "Given ein Ausgangszustand / When etwas passiert / Then ist es belegt"

NUR_KAESTCHEN = f"""# Spec

## Acceptance Criteria

- [ ] **AC-1 (Lieferprobe):** {TEXT}
- [x] **AC-2:** {TEXT}
"""


def _spec(tmp_path, content, name="spec.md"):
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


def test_parse_listet_kaestchen_acs(tmp_path):
    """AC-1: `adversary_dialog.py parse` listet beide Punkte."""
    result = subprocess.run(
        [sys.executable, str(HOOKS / "adversary_dialog.py"), "parse",
         str(_spec(tmp_path, NUR_KAESTCHEN))],
        capture_output=True, text=True, cwd=tmp_path, check=True,
    )
    assert "2 Expected-Behavior-Punkte gefunden" in result.stdout, result.stdout
    assert "AC-1 (Lieferprobe)" in result.stdout
    assert "AC-2" in result.stdout


def test_gemischte_spec_alle_eintraege_in_reihenfolge():
    """AC-2: mit und ohne Kaestchen, alle Schreibweisen, ohne Kaestchen im Ergebnis."""
    content = f"""## Acceptance Criteria

- [ ] **AC-1:** {TEXT}
- **AC-2:** {TEXT}
- [x] **AC-3**: {TEXT}
- [X] AC-4: {TEXT}
- [ ] **AC-S6-1:** {TEXT}
  Fortsetzung der Zeile
"""
    entries = extract_ac_entries(content)

    assert [e[0] for e in entries] == ["AC-1", "AC-2", "AC-3", "AC-4", "AC-S6-1"]
    assert [e[1] for e in entries[:4]] == [TEXT] * 4
    assert entries[4][1] == f"{TEXT} Fortsetzung der Zeile"
    assert entries[0][2] == f"**AC-1:** {TEXT}"
    assert entries[3][2] == f"AC-4: {TEXT}"
    assert not any("[" in raw for _label, _desc, raw in entries)


def test_checkliste_ein_offenes_kaestchen_je_ac(tmp_path):
    """AC-3: genau ein Kaestchen je AC, alle offen (auch bei `[x]` in der Spec)."""
    artifact = adversary_dialog.scaffold_dialog_artifact(
        "wf", str(_spec(tmp_path, NUR_KAESTCHEN)))
    checklist = artifact.split("## Checkliste")[1].split("## Dialog")[0]
    lines = [line for line in checklist.splitlines() if line.strip()]

    assert lines == [
        f"- [ ] **AC-1 (Lieferprobe):** {TEXT}",
        f"- [ ] **AC-2:** {TEXT}",
    ]


def test_nachgelagerter_kaestchen_ac_gekennzeichnet(tmp_path):
    """AC-4: `(nachgelagert)` wird auch mit Kaestchen erkannt."""
    spec = _spec(tmp_path, f"""## Acceptance Criteria

- **AC-1:** {TEXT}
- [ ] **AC-3 (nachgelagert):** {TEXT}
""")
    assert adversary_dialog.deferred_labels(str(spec)) == {"AC-3"}

    artifact = adversary_dialog.scaffold_dialog_artifact("wf", str(spec))
    marked = [line for line in artifact.splitlines()
              if line.endswith(f"— {adversary_dialog.DEFERRED_MARKER}")]
    assert marked == [
        f"- [ ] **AC-3 (nachgelagert):** {TEXT} — {adversary_dialog.DEFERRED_MARKER}"
    ]


@pytest.mark.parametrize("zeile,zu_kurz", [
    (f"- [ ] **AC-1:** {TEXT}", False),
    ("- [ ] **AC-1:** zu kurz", True),
])
def test_gate_und_spec_check_akzeptieren_kaestchen_acs(tmp_path, monkeypatch,
                                                       zeile, zu_kurz):
    """AC-5: Edit-Gate und `spec-check` sehen Kaestchen-ACs, auch zu kurze."""
    content = f"# Spec\n\n## Acceptance Criteria\n\n{zeile}\n"
    _spec(tmp_path, content)
    monkeypatch.setattr(edit_gate, "_root", tmp_path)

    gate = edit_gate._check_acceptance_criteria({"spec_file": "spec.md"})
    ac_findings = [f for f in workflow.check_spec_content(content) if "AC" in f]

    if zu_kurz:
        assert gate and "too short" in gate, gate
        assert any("AC-1 ist zu knapp" in f for f in ac_findings), ac_findings
    else:
        assert gate is None, gate
        assert ac_findings == []


def test_bestandsformate_unveraendert():
    """AC-6: ohne Kaestchen, Unterpunkte und fremde Sektionen wie bisher."""
    content = f"""## Definition of Done

- [ ] AC-9: steht ausserhalb der Sektion und zaehlt nicht

## Acceptance Criteria

- **AC-1:** {TEXT}
  - Test: tests/test_x.py::test_y
  - [ ] **AC-7:** eingerueckt zaehlt nicht
* [ ] **AC-8:** Sternchen-Liste zaehlt nicht
- AC-2: {TEXT}
"""
    assert extract_ac_entries(content) == [
        ("AC-1", TEXT, f"**AC-1:** {TEXT}"),
        ("AC-2", TEXT, f"AC-2: {TEXT}"),
    ]


def test_spec_writer_vorlage_enthaelt_erkennbare_acs():
    """AC-7: Vorlage zeigt nummerierte Eintraege; Generat stimmt ueberein."""
    def abschnitt(path):
        text = path.read_text(encoding="utf-8")
        start = text.index("## Acceptance Criteria")
        return text[start:text.index("## Architektur-Entscheidung", start)]

    vorlage = abschnitt(REPO / "core" / "agents" / "spec-writer.md")
    labels = [label for label, _desc, _raw in extract_ac_entries(vorlage)]

    assert labels[:2] == ["AC-1", "AC-2"], vorlage
    assert abschnitt(REPO / ".claude" / "agents" / "spec-writer.md") == vorlage
