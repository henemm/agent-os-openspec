"""#1745: context und Stop-Hook entscheiden gleich; handoff --same --start sichert selbst;
jede Stop-Entscheidung steht im kontext.log."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_herdr_kontext_1178 import (CLEAR_KEYS, SID, _block, _same_start, _wf_welt,  # noqa: E402
                                     hook, sichere_stand, stop_payload, welt)  # noqa: F401

WACHSTUM = 60_000  # Baseline 20.000 + 40.000 Wachstum, Schwelle 100.000 nicht erreicht


def test_growth_rule_is_logged_and_never_clears_by_itself(welt):
    welt.usage(SID, tokens=WACHSTUM, baseline=20_000)
    sichere_stand(welt)
    res = hook(welt, "stop", stop_payload(welt, tokens=WACHSTUM))
    assert res.stdout.strip() == "" and welt.tasten() == []
    assert "Wachstumsregel erreicht" in welt.log_text() and "nichts zu tun" in welt.log_text()


def test_under_everything_logs_decision(welt):
    welt.usage(SID, tokens=30_000, baseline=20_000)
    res = hook(welt, "stop", stop_payload(welt, tokens=30_000))
    assert res.stdout.strip() == "" and welt.tasten() == []
    assert "unter Schwelle" in welt.log_text() and "nichts zu tun" in welt.log_text()


def test_context_and_stop_hook_share_one_criterion(tmp_path):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core" / "hooks"))
    import herdr_kontext
    s = {"enabled": True, "threshold": 100_000, "growth": 40_000}
    assert herdr_kontext.kontext_grund(s, 150_000, 20_000) == "schwelle"
    assert herdr_kontext.kontext_grund(s, 60_000, 20_000) == "wachstum"
    assert herdr_kontext.kontext_grund(s, 30_000, 20_000) == ""
    assert herdr_kontext.kontext_grund({**s, "enabled": False}, 150_000, 20_000) == ""


def test_handoff_same_start_without_stand_saves_itself_and_continues(tmp_path):
    welt, proj, env = _wf_welt(tmp_path, mit_workflow=False)
    res = _same_start(proj, env)
    assert "STARTED=yes" in res.stdout, res.stdout
    assert CLEAR_KEYS in welt.hc_args() and len(welt.sends()) == 1
    assert "selbst gesichert" in welt.log_text()
