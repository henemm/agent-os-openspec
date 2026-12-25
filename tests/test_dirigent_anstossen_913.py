"""#913: Dirigent-Dienst stoesst eine stehende Sitzung mit naechstem Schritt einmal selbst an.

#1617: Der alte Dirigenten-Dienst ist geloescht; die Datei ist auf die weiterlebenden
Teile zugeschnitten. Unten genannte Vertraege alter Dienst-Module gelten nicht mehr.

Spec: docs/specs/fast/dirigent-anstossen-913.md (AC-1 bis AC-8).

Vertraege, die diese Tests festlegen:
- Sitzung im Ist: `agent_status`, `next`, `wartet`, `steht_seit` (aus `dirigent._seit`).
- `plan` liefert `anstossen` mit `befehl`, `pane`, `rechner`; `ist["angestossen"]` ist
  `{"<rechner>|<pane>": {"next", "ts"}}`.
- `herdr_bridge.prompt_pane(pane, text, machine=None) -> (ok, grund)`, wirft nie.
- `zustand.json` des Dienstes fuehrt `angestossen`.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))


BEFEHL = "/40-tdd-red #5"


# --- AC-1 / AC-2 / AC-3: plan -------------------------------------------------


# --- AC-4 / AC-5: genau einmal, dann Haenger ----------------------------------


# --- AC-3 (Ist): _ist und _seit ----------------------------------------------


# --- AC-6: Ausfuehrung im Dienst ------------------------------------------------


# --- AC-7 ---------------------------------------------------------------------


# --- AC-8: Token und parse_agents ----------------------------------------------

def _data(**fields):
    return dict({"name": "x-913", "workflow_type": "feature", "current_phase": "phase6_implement",
                 "phase_transitions": [], "phase_log": [], "issue_number": "913"}, **fields)


def test_ac8_build_report_setzt_wartet():
    import herdr_bridge
    assert "wartet" in herdr_bridge.TOKEN_NAMES
    rep = herdr_bridge.build_report(_data(waiting_on="CI läuft"))
    assert rep["tokens"]["wartet"] == "CI läuft"
    rep = herdr_bridge.build_report(_data())
    assert rep["tokens"]["wartet"] == ""


def test_ac8_parse_agents_gibt_next_und_wartet_weiter():
    import lage_uebersicht as lu
    text = json.dumps({"result": {"agents": [
        {"agent_status": "idle", "pane_id": "p1", "cwd": "/x/agent-os-openspec",
         "tokens": {"issue": "5", "next": BEFEHL, "wartet": "CI"}},
        {"agent_status": "working", "pane_id": "p2", "cwd": "/x/agent-os-openspec",
         "tokens": {"issue": "6"}}]}})
    a, b = lu.parse_agents(text, "iMac")
    assert a["next"] == BEFEHL and a["wartet"] == "CI"
    assert b["next"] == "" and b["wartet"] == ""
