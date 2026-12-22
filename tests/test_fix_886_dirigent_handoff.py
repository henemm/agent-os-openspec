"""Issue #886: Ein Start ist nicht immer eine Uebergabe.

`start_session(..., handoff=False)` setzt im Startbefehl der Herdr-App keinen
`OPENSPEC_HANDOFF_PREV_PANE=...`; Standard bleibt unveraendert. Der Dirigent startet damit
Geschwister, die ihn nicht als Vorgaengerin schliessen. #1385: nur noch der Weg ueber die
neue Herdr-App (Stub aus tests/test_herdr_app_uebergabe_1116.py).
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import herdr_bridge as hb  # noqa: E402
from test_herdr_app_uebergabe_1116 import ENV_KEY, ICH, App  # noqa: E402


@pytest.fixture
def app(monkeypatch, tmp_path):
    app = App(tmp_path / "p", auftrag=False)
    for key, value in app.umwelt().items():
        monkeypatch.setenv(key, value)
    for key in ("HERDR_WORKSPACE_ID", ENV_KEY):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(hb, "_record_started", lambda *a, **k: None)
    return app


def _argv(app):
    starts = app.calls("herdr-app")
    assert len(starts) == 1, app.calls()
    assert starts[0][1:3] == ["do", "space.new"], starts
    return json.loads(starts[0][3])["argv"]


def test_handoff_false_setzt_keinen_vermerk(app):
    ok, reason = hb.start_session("p", app.proj, label="#1", workspace=True, handoff=False)
    assert ok, reason
    argv = _argv(app)
    assert argv[argv.index("claude"):] == ["claude", "p"], argv
    assert not any(ENV_KEY in a for a in argv), argv
    assert not any(ENV_KEY in a for call in app.calls() for a in call), app.calls()


def test_standard_setzt_vermerk_unveraendert(app):
    ok, reason = hb.start_session("p", app.proj, label="#1", workspace=True)
    assert ok, reason
    argv = _argv(app)
    assert argv[:2] == ["env", f"{hb.HANDOFF_ENV}={ICH}"], argv
    assert argv[2:] == ["claude", "p"], argv


def test_dirigent_anleitung_ruft_mit_handoff_false():
    text = (ROOT / "core" / "commands" / "dirigent.md").read_text()
    assert "handoff=False" in text


def test_workflow_handoff_uebergibt_nie_handoff_false():
    text = (ROOT / "core" / "hooks" / "workflow.py").read_text()
    assert "handoff=False" not in text
