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


def test_verwerfen_meldung_nennt_das_einschraenkende_wort():
    import phase_listener as pl  # noqa: PLC0415
    msg = "approved - aber das ist auch wieder so ein Fall"
    notice = pl._discard_notice(msg, pl.APPROVAL_PHRASES)
    assert notice and "'aber'" in notice and "approved" in notice


