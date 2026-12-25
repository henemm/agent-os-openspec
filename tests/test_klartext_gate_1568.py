"""Klartext-Gate: Technikwörter außer Git (#1568)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core" / "hooks"))
import klartext_gate as k  # noqa: E402
from test_klartext_gate_582 import _stop  # noqa: E402


@pytest.mark.parametrize("satz,wort", [
    ("Beide Auslieferungen sind drin (PR 26 und 33).", "PR 26"),
    ("Alles grün, 1498 Tests laufen durch.", "1498 Tests"),
    ("Tests grün (1498).", "Tests grün (1498)"),
    ("Die Gegenprüfung ist in Ordnung.", "Gegenprüfung"),
    ("Der Adversary fand nichts.", "Adversary"),
    ("Das Briefing liegt vor.", "Briefing"),
    ("Im Arbeitsordner liegt alles.", "Arbeitsordner"),
    ("Die Spec ist freigegeben.", "Spec"),
    ("Jetzt Phase 7.", "Phase 7"),
    ("Geändert in workflow.py.", "workflow.py"),
    ("Siehe docs/specs/x.md", "docs/specs/x.md"),
    ("Die Funktion qa_gate wurde angepasst.", "qa_gate"),
    ("Ruft belegen() auf.", "belegen()"),
])
def test_ac1_ac2_blockt(tmp_path, satz, wort):
    r = _stop(tmp_path, "wie weit?", satz)
    assert r.returncode == 2, satz
    assert wort in r.stderr, r.stderr


@pytest.mark.parametrize("satz", [
    "Der Dienst läuft wieder, Ticket #1568 ist erledigt.",
    "Die Phase ist kurz, der Test klappt.",
    "Das Gate in `workflow.py` und `qa_gate` bleibt.",
    "Drei Tests prüfen das.",
    "Heute um 07:45 Uhr MEZ läuft es an.",
])
def test_ac2_ac3_frei(tmp_path, satz):
    assert _stop(tmp_path, "wie weit?", satz).returncode == 0, satz


def test_ac4_nutzer_fragt_selbst(tmp_path):
    assert _stop(tmp_path, "Wie weit ist die Spec?", "Die Spec ist fertig.").returncode == 0


def test_ac4_abschaltung(tmp_path):
    r = _stop(tmp_path, "x", "1498 Tests.", env={"OPENSPEC_KLARTEXT": "0"})
    assert r.returncode == 0


def test_treffer_vereint_git_und_technik():
    assert k.treffer("Der Branch hat 12 Tests.") == ["12 Tests", "Branch"]


def test_versionszeile_ist_frei(tmp_path):
    r = _stop(tmp_path, "x", "Fertig.\n⚙ PO-Briefing unabhängig erstellt · agent-os-openspec 4.115.0")
    assert r.returncode == 0
