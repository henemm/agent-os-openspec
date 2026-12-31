"""Kontext frueher frisch (#1766): Wachstumsbudget 60k, Hinweis alle 20k, Grundkontext aus
dem Anfang des Transcripts statt aus der ersten (oft spaeten) Hook-Messung."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core" / "hooks"))

import herdr_kontext  # noqa: E402
import hook_utils  # noqa: E402


def _zeile(tokens: int, sidechain: bool = False) -> str:
    return json.dumps({"type": "assistant", "isSidechain": sidechain,
                       "message": {"usage": {"cache_read_input_tokens": tokens}}}) + "\n"


@pytest.fixture
def messen(tmp_path, monkeypatch):
    def _messen(*zeilen, config=None):
        settings = hook_utils.context_budget_settings({"context_budget": config or {}})
        monkeypatch.setattr(herdr_kontext, "context_budget_settings", lambda: settings)
        tr = tmp_path / "t.jsonl"
        tr.write_text("".join(zeilen))
        return herdr_kontext._messung({"session_id": "s1", "transcript_path": str(tr)},
                                      tmp_path, ansagen=True)
    return _messen


def test_richtwert_60k_ueber_grundkontext():
    s = hook_utils.context_budget_settings({})
    assert hook_utils.effective_context_threshold(s, 63_000) == 123_000


def test_alter_wert_mit_einer_konfigzeile(messen):
    m = messen(_zeile(63_000), _zeile(130_000), config={"growth_tokens": 75_000})
    assert m[1] == 138_000 and m[2] == 0


def test_spaete_erste_messung_nimmt_grundkontext_vom_anfang(messen):
    m = messen(_zeile(9_000, sidechain=True), _zeile(63_000), _zeile(141_000))
    assert m[1] == 123_000, "Grundkontext ist die erste Antwort, nicht die erste Messung"
    assert m[3] is True, "Hinweis faellt sofort"


def test_ueberhoerter_hinweis_kommt_nach_20k_wieder(messen):
    assert messen(_zeile(63_000), _zeile(124_000))[3] is True
    assert messen(_zeile(63_000), _zeile(140_000))[3] is False
    assert messen(_zeile(63_000), _zeile(144_000))[3] is True


def test_token_tag_zeigt_anteil_ueber_160k():
    """Messgroesse fuer die Auswertung: Anteil der Hauptsitzungen mit ueber 160k Kontext."""
    import importlib.util
    from datetime import datetime, timezone
    spec = importlib.util.spec_from_file_location(
        "token_tag", Path(__file__).resolve().parent.parent / "scripts" / "token_tag.py")
    tt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tt)
    ts = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)

    def rec(sid, ctx, actor="main"):
        return {"ts": ts, "session": sid, "actor": actor, "model": "opus", "input": 0,
                "cache_create": 0, "cache_read": ctx, "output": 0}

    tage = tt.je_tag([rec("a", 50_000), rec("a", 170_000), rec("b", 90_000),
                      rec("b", 300_000, actor="agent")])
    v = next(iter(tage.values()))
    assert v["ueber160k"] == 0.5
    assert "50 %" in tt.render(tage, {}, None, False)
