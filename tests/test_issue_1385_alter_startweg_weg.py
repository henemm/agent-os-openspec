"""Issue #1385: Der alte Startweg (Arbeitsbereich/Tab/Split) des alten herdr ist entfernt."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "core" / "hooks"))
import herdr_bridge as hb  # noqa: E402

ALTE_HELFER = ["_ss_verified", "_env_args", "_ss_workspace", "_ss_run_workspace",
               "_ss_tab", "_ss_split"]


@pytest.mark.parametrize("name", ALTE_HELFER)
def test_ac1_alte_helfer_entfernt(name):
    assert not hasattr(hb, name)


def test_ac4_bleibende_helfer_da():
    for name in ("_ss_field", "_ss_done", "start_session_remote"):
        assert hasattr(hb, name)


def test_ac3_ohne_app_klarer_fehlschlag(monkeypatch):
    monkeypatch.setattr(hb, "_app_target", lambda: None)
    called = []
    monkeypatch.setattr(hb, "_pp_call", lambda *a, **k: called.append(a))
    monkeypatch.setattr(hb, "_pp_quick", lambda *a, **k: called.append(a))
    ok, reason = hb._start_session("auftrag", "/tmp", label="x", workspace=True)
    assert ok is False and "Herdr-App" in reason
    assert called == []


def test_ac2_mit_app_ziel_startet_ueber_app(monkeypatch):
    monkeypatch.setattr(hb, "_app_target", lambda: ("/bin/hc", "t1"))
    monkeypatch.setattr(hb, "_start_app", lambda *a: (True, "Sitzung gestartet (Herdr-App)"))
    ok, reason = hb._start_session("auftrag", "/tmp", label="x")
    assert ok is True and "Herdr-App" in reason
