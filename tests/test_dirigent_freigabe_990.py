"""#990: Warten auf die Freigabe ist kein Haenger.

#1617: Der alte Dirigenten-Dienst ist geloescht; die Datei ist auf die weiterlebenden
Teile zugeschnitten. Unten genannte Vertraege alter Dienst-Module gelten nicht mehr.

Spec: docs/specs/fast/fix-990-freigabe-wartet-kein-haenger.md (AC-1 bis AC-5).

Weg: herdr-Antwort -> `lage_uebersicht.parse_agents` (uebernimmt Token `state`) ->
`dirigent._ist` (ruhend + `state=du` + `next` ohne `/` -> `wartet_auf_dich`) -> `dirigent.plan`.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))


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


def test_parse_agents_uebernimmt_state():
    (s,) = _roh(state="du", next="approved")
    assert s["state"] == "du"
    (s,) = _roh(next="approved")
    assert s["state"] == ""


# --- AC-1 / AC-2: ruhend, state=du, Freigabe als next ---------------------------


# --- AC-3: /-Befehl wird weiter angestossen -------------------------------------


# --- AC-4: arbeitend bleibt arbeitend -------------------------------------------


# --- AC-5: ohne state oder state=laeuft wie bisher ------------------------------


