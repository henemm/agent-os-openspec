"""Grüne Ampel ohne offene Frage: der PO wird nicht um Freigabe gebeten (#1348).

Nachgestellt am Hauptstand 4.106.1:
- Punkt 2/3: `auto-approve` = human bei grünem Briefing (z. B. Spec nach dem Briefing
  geändert) setzte den Schritt „approved“ für den PO; das ist eine Claude-Aufgabe.
- Punkt 4: „approved - aber …“ gilt wegen „aber“ nicht als Freigabe; die Meldung
  nannte das Wort nicht.
- Punkt 1: Befehlstext und Leitstand-Anweisung nennen `auto-approve` statt Stichwort.
"""
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

import test_spec_ampel_470 as t470  # noqa: E402

FIX_STEP = "Auto-Freigabe offen: Grund aus `workflow.py auto-approve` beheben, dann wiederholen"


def _human_project(tmp_path, monkeypatch):
    proj = t470._project(tmp_path)
    spec = proj / t470.REL_SPEC
    spec.write_text(spec.read_text().replace("Ein Feature, das etwas tut.",
                                             "Ein Feature, das etwas anderes tut."))
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proj))
    monkeypatch.setenv("HOME", str(proj / "_home"))
    import config_loader, hook_utils, workflow  # noqa: PLC0415,E401

    def fresh():
        for mod in (config_loader, hook_utils):
            for obj in vars(mod).values():
                clear = getattr(obj, "cache_clear", None)
                if callable(clear):
                    clear()
        return t470._state(proj)

    verdict, _ = t470._auto_approve(proj)
    assert verdict == "human"
    return proj, workflow, fresh


def test_gruen_human_ist_claude_aufgabe_nicht_po(tmp_path, monkeypatch):
    proj, workflow, fresh = _human_project(tmp_path, monkeypatch)
    data = fresh()
    assert workflow.next_step(data) == workflow.AUTO_FIX_STEP
    assert workflow.next_step(data).startswith("Auto-")
    assert not workflow.awaiting_human_approval(data)
    note = workflow.status_note(data) or ""
    assert "❗" not in note
    assert workflow.end_state(data)["kind"] == "waiting"


def test_neues_briefing_hebt_den_fix_schritt_auf(tmp_path, monkeypatch):
    proj, workflow, fresh = _human_project(tmp_path, monkeypatch)
    res = t470._cli(["set-briefing", t470.REL_BRIEFING], proj)
    assert res.returncode == 0, res.stderr
    assert workflow.next_step(fresh()) == workflow.AUTO_APPROVAL_STEP


def test_rote_ampel_bleibt_beim_po(tmp_path, monkeypatch):
    proj = t470._project(tmp_path, ampel="rot")
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proj))
    monkeypatch.setenv("HOME", str(proj / "_home"))
    import workflow  # noqa: PLC0415
    assert workflow.next_step(t470._state(proj)) == workflow.APPROVAL_STEP


def test_manueller_modus_gruen_gibt_selbst_frei(tmp_path, monkeypatch):
    proj = t470._project(tmp_path, mode="manual")
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proj))
    monkeypatch.setenv("HOME", str(proj / "_home"))
    import workflow  # noqa: PLC0415
    assert workflow.next_step(t470._state(proj)) == workflow.AUTO_APPROVAL_STEP  # #1497


def test_verwerfen_meldung_nennt_das_einschraenkende_wort():
    import phase_listener as pl  # noqa: PLC0415
    msg = "approved - aber das ist auch wieder so ein Fall"
    notice = pl._discard_notice(msg, pl.APPROVAL_PHRASES)
    assert notice and "'aber'" in notice and "approved" in notice


def test_befehlstext_und_leitstand_nennen_auto_approve():
    cmd = (REPO_ROOT / "core/commands/30-write-spec.md").read_text()
    assert "Ampel grün" in cmd and "den PO nicht um `approved` bitten" in cmd
    assert "Keine offene Frage, nur Bestätigung" not in cmd  # #1497
    lei = (REPO_ROOT / "core/agents/leitstand.md").read_text()
    assert "Grüne Ampel ohne offene Frage" in lei and "auto-approve" in lei
