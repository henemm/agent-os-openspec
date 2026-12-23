"""Grüne Ampel gibt die Spec in jedem Modus selbst frei (#1497)."""
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

import test_spec_ampel_470 as t470  # noqa: E402

MODI = ["manual", "auto"]


def test_manual_gruen_auto_approve_done(tmp_path):
    """AC-1: manual + grün + gültige Spec -> done, spec_approved gesetzt."""
    proj = t470._project(tmp_path, mode="manual")
    verdict, res = t470._auto_approve(proj)
    assert verdict == "done", res.stdout
    assert t470._state(proj)["spec_approved"] is True
    assert "❗" not in res.stdout


@pytest.mark.parametrize("mode", MODI)
def test_rot_bleibt_human(tmp_path, mode):
    """AC-2: rote Ampel -> human, State unverändert, in jedem Modus."""
    t470._assert_human_unchanged(t470._project(tmp_path, mode=mode, ampel="rot"))


@pytest.mark.parametrize("mode", MODI)
def test_geaenderte_spec_bleibt_human(tmp_path, mode):
    """AC-2: Spec nach dem Briefing geändert -> human, in jedem Modus."""
    proj = t470._project(tmp_path, mode=mode)
    spec = proj / t470.REL_SPEC
    spec.write_text(spec.read_text().replace("Ein Feature, das etwas tut.",
                                             "Ein Feature, das etwas anderes tut."))
    t470._assert_human_unchanged(proj)


@pytest.mark.parametrize("mode", MODI)
def test_geaendertes_briefing_bleibt_human(tmp_path, mode):
    """AC-2: Briefing nach Registrierung geändert -> human, in jedem Modus."""
    proj = t470._project(tmp_path, mode=mode)
    b = proj / t470.REL_BRIEFING
    b.write_text(b.read_text() + "\nNachtrag.\n")
    t470._assert_human_unchanged(proj)


def test_set_briefing_manual_gruen_meldet_nicht_an_leitstand(tmp_path, monkeypatch):
    """AC-3: manual + grün -> kein Leitstand-Aufruf; rot -> Aufruf."""
    calls = []
    for ampel, erwartet in (("gruen", 0), ("rot", 1)):
        proj = t470._project(tmp_path / ampel, mode="manual", ampel=ampel, register=False)
        monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proj))
        monkeypatch.setenv("HOME", str(proj / "_home"))
        monkeypatch.setenv("OPENSPEC_ACTIVE_WORKFLOW", t470.WF)
        monkeypatch.chdir(proj)
        import config_loader, hook_utils, workflow  # noqa: PLC0415,E401
        for mod in (config_loader, hook_utils):
            for obj in vars(mod).values():
                clear = getattr(obj, "cache_clear", None)
                if callable(clear):
                    clear()
        calls.clear()
        monkeypatch.setattr(workflow, "_leitstand_melden", lambda data=None: calls.append(1))
        workflow.cmd_set_briefing([t470.REL_BRIEFING])
        assert len(calls) == erwartet, (ampel, calls)


def test_texte_ohne_bestaetigungsbitte():
    """AC-4: kein Plugin-Text bittet bei grüner Ampel um `approved`."""
    dateien = [*(REPO_ROOT / "core/commands").glob("*.md"),
               *(REPO_ROOT / "core/agents").glob("*.md"),
               REPO_ROOT / "docs/bedienung.md"]
    for f in dateien:
        assert "Keine offene Frage, nur Bestätigung" not in f.read_text(), f
