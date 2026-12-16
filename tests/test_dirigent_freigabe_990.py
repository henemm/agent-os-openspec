"""#990: Warten auf die Freigabe ist kein Haenger.

Spec: docs/specs/fast/fix-990-freigabe-wartet-kein-haenger.md (AC-1 bis AC-5).

Weg: herdr-Antwort -> `lage_uebersicht.parse_agents` (uebernimmt Token `state`) ->
`dirigent._ist` (ruhend + `state=du` + `next` ohne `/` -> `wartet_auf_dich`) -> `dirigent.plan`.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))

JETZT = 1_000_000.0
MIN = 60
FREIGABE_LANG = "Du: Freigabe der Spec (docs/specs/fast/x.md)"


def _herdr(status="idle", **tokens):
    """herdr `agent list`-Antwort mit einer Sitzung zu Issue #5."""
    tok = dict({"issue": "5", "phase": "phase3_spec"}, **tokens)
    tok = {k: v for k, v in tok.items() if v is not None}
    agent = {"agent_status": status, "cwd": "/home/x/agent-os-openspec", "pane_id": "p1",
             "workspace_id": "w1", "tokens": tok}
    return json.dumps({"result": {"agents": [agent]}})


def _roh(status="idle", **tokens):
    import lage_uebersicht as lu
    return lu.parse_agents(_herdr(status, **tokens), "iMac")


def _ist(tmp_path, monkeypatch, roh, jetzt):
    import dirigent
    import lage_uebersicht as lu
    monkeypatch.delenv("HERDR_PANE_ID", raising=False)
    monkeypatch.setattr(lu, "collect_sessions", lambda repo, **k: ([dict(r) for r in roh], []))
    monkeypatch.setattr(lu, "hintergrund_laeuft", lambda pane, machine: False)
    d = {"repo": "agent-os-openspec", "plaetze": {"iMac": 1}, "gestartet_um": {}}
    return dirigent._ist(tmp_path, d, [], jetzt)


def _arten(tmp_path, monkeypatch, roh, minuten):
    """Zwei Runden im Abstand `minuten` (Uhren laufen), dann Plan; Aktionen zu Issue #5."""
    import dirigent
    _ist(tmp_path, monkeypatch, roh, JETZT - minuten * MIN)
    ist = _ist(tmp_path, monkeypatch, roh, JETZT)
    aktionen = dirigent.plan([{"n": 5, "status": "open"}], ist, {"iMac": 1}, JETZT)
    return [a["art"] for a in aktionen if a.get("issue") == 5]


def test_parse_agents_uebernimmt_state():
    (s,) = _roh(state="du", next="approved")
    assert s["state"] == "du"
    (s,) = _roh(next="approved")
    assert s["state"] == ""


# --- AC-1 / AC-2: ruhend, state=du, Freigabe als next ---------------------------

def test_ac1_freigabe_approved_nur_melden_wartet(tmp_path, monkeypatch):
    arten = _arten(tmp_path, monkeypatch, _roh(state="du", next="approved"), 41)
    assert arten == ["melden_wartet"], arten


def test_ac2_freigabe_lange_schreibweise_done_nur_melden_wartet(tmp_path, monkeypatch):
    roh = _roh("done", state="du", next=FREIGABE_LANG)
    arten = _arten(tmp_path, monkeypatch, roh, 41)
    assert arten == ["melden_wartet"], arten


# --- AC-3: /-Befehl wird weiter angestossen -------------------------------------

def test_ac3_befehl_als_next_wird_angestossen(tmp_path, monkeypatch):
    roh = _roh(state="du", next="/50-implement #5")
    arten = _arten(tmp_path, monkeypatch, roh, 6)
    assert arten == ["anstossen"], arten


# --- AC-4: arbeitend bleibt arbeitend -------------------------------------------

def test_ac4_arbeitend_mit_state_du_arbeitet(tmp_path, monkeypatch):
    (s,) = _ist(tmp_path, monkeypatch, _roh("working", state="du", next="approved"),
                JETZT)["sitzungen"]
    assert s["zustand"] == "arbeitet"


# --- AC-5: ohne state oder state=laeuft wie bisher ------------------------------

def test_ac5_ohne_state_wie_bisher_haenger(tmp_path, monkeypatch):
    arten = _arten(tmp_path, monkeypatch, _roh(next="approved"), 41)
    assert arten == ["melden_haenger"], arten


def test_ac5_state_laeuft_wie_bisher(tmp_path, monkeypatch):
    roh = _roh(state="läuft", next="approved")
    assert _arten(tmp_path, monkeypatch, roh, 41) == ["melden_haenger"]
    assert _arten(tmp_path / "b", monkeypatch, roh, 25) == ["melden_steht"]


def test_blocked_bleibt_wartend(tmp_path, monkeypatch):
    arten = _arten(tmp_path, monkeypatch, _roh("blocked", next="approved"), 41)
    assert arten == ["melden_wartet"], arten
