"""scripts/token_tag.py (#1249): gewichtete Tagessumme und Anteile."""
import importlib.util
from datetime import datetime, timezone
from pathlib import Path

_s = importlib.util.spec_from_file_location("token_tag", Path(__file__).resolve().parent.parent / "scripts" / "token_tag.py")
tt = importlib.util.module_from_spec(_s)
_s.loader.exec_module(tt)


def _r(model, actor, **kw):
    base = dict(input=0, cache_create=0, cache_read=0, output=0, model=model, actor=actor, session=("d", "S"),
                ts=datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc))
    return {**base, **kw}


def test_gewichtung_und_anteile():
    recs = [_r("claude-opus-5-5", "main", input=100, cache_create=80, cache_read=1000, output=10),
            _r("claude-sonnet-5-5", "developer-agent", output=50)]
    d = tt.je_tag(recs)["2026-12-18"]
    assert d["gew"] == 100 + 100 + 100 + 50 + 250  # 600
    assert d["opus"] == round(350 / 600, 3) and d["agent"] == round(250 / 600, 3)
    assert d["sitzungen"] == 1


def test_lange_sitzung_gezaehlt():
    recs = [_r("claude-sonnet-5-5", "main") for _ in range(tt.LANG)]
    assert tt.je_tag(recs)["2026-12-18"]["lang"] == 1


def test_platzhalter_ohne_modellaufruf_zaehlen_nicht_1582():
    """REPL-Werkzeugaufrufe stehen als `<synthetic>`-Eintraege ohne Token im Verlauf (#1582)."""
    recs = [_r("<synthetic>", "main") for _ in range(tt.LANG)] + [_r("claude-sonnet-5-5", "main")]
    assert tt.je_tag(recs)["2026-12-18"]["lang"] == 0
