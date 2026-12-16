"""#972: Dirigent führt die Hänger-Uhr je Sitzung (`rechner|pane`).

Spec: docs/specs/fast/dirigent-uhr-je-sitzung-972.md (AC-1 bis AC-5).
AC-4 und AC-5 sind Regressionsschutz und schon vorher grün.
"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core" / "hooks"))

T0 = 1_800_000_000.0
T1 = T0 + 600


def _sitzung(pane="p1", issue="5", status="idle", wartet="", nxt="/50-implement"):
    return {"issue": issue, "machine": "iMac", "status": status, "phase": "5/8 TDD RED",
            "pane": pane, "next": nxt, "wartet": wartet, "wartet_bis": ""}


def _lauf(tmp_path, monkeypatch, roh, jetzt):
    import dirigent
    import lage_uebersicht as lu
    monkeypatch.delenv("HERDR_PANE_ID", raising=False)
    monkeypatch.setattr(lu, "collect_sessions", lambda repo, **k: ([dict(r) for r in roh], []))
    d = {"repo": "agent-os-openspec", "plaetze": {"iMac": 2}, "gestartet_um": {}}
    return {s["pane"]: s for s in dirigent._ist(tmp_path, d, [], jetzt)["sitzungen"]}


def _state(tmp_path):
    return tmp_path / ".claude" / "auftrag" / "dirigent-seit.state"


@pytest.mark.parametrize("dreh", [False, True])
def test_ac1_ac2_zwei_sitzungen_behalten_ihre_uhren(tmp_path, monkeypatch, dreh):
    roh = [_sitzung("p1", wartet="Freigabe"), _sitzung("p2", wartet="CI")]
    if dreh:
        roh.reverse()
    _lauf(tmp_path, monkeypatch, roh, T0)
    ist = _lauf(tmp_path, monkeypatch, roh, T1)
    for pane in ("p1", "p2"):
        assert ist[pane]["seit"] == T0, pane
        assert ist[pane]["steht_seit"] == T0, pane


def test_ac3_neues_issue_im_selben_pane_startet_uhren_neu(tmp_path, monkeypatch):
    _lauf(tmp_path, monkeypatch, [_sitzung(issue="5")], T0)
    ist = _lauf(tmp_path, monkeypatch, [_sitzung(issue="6")], T1)
    assert ist["p1"]["seit"] == T1
    assert ist["p1"]["steht_seit"] == T1


def test_ac4_alteintrag_je_issue_wird_uebernommen(tmp_path, monkeypatch):
    pfad = _state(tmp_path)
    pfad.parent.mkdir(parents=True)
    pfad.write_text(json.dumps({"5": ["arbeitet", "phase5_tdd_red", T0,
                                      "idle|/50-implement", T0, "|"]}))
    ist = _lauf(tmp_path, monkeypatch, [_sitzung()], T1)
    assert ist["p1"]["seit"] == T0
    assert ist["p1"]["steht_seit"] == T0


def test_ac5_ohne_pane_steht_der_eintrag_unter_dem_issue(tmp_path, monkeypatch):
    roh = [_sitzung(pane=None)]
    _lauf(tmp_path, monkeypatch, roh, T0)
    ist = _lauf(tmp_path, monkeypatch, roh, T1)
    assert ist[None]["seit"] == T0
    assert list(json.loads(_state(tmp_path).read_text())) == ["5"]
