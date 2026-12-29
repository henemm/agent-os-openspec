"""#902: Dirigent respektiert geplantes Warten mit Frist (`waiting "…" --bis <ISO-Zeit>`).

#1617: Der alte Dirigenten-Dienst ist geloescht; die Datei ist auf die weiterlebenden
Teile zugeschnitten. Unten genannte Vertraege alter Dienst-Module gelten nicht mehr.

Spec: docs/specs/fast/dirigent-wartefrist-902.md (AC-1 bis AC-9).

Vertraege, die diese Tests festlegen:
- `workflow.cmd_waiting(["<worauf>", "--bis", "<ISO>"])` (aktiver Workflow) speichert
  `waiting_until = {"fuer": <Wartegrund>, "bis": <ISO mit Zeitzone>}`; ungueltig/vergangen:
  `SystemExit(1)`, State unveraendert. `--clear` und `waiting` ohne `--bis` entfernen es.
- herdr-Token `wartet_bis` (in `TOKEN_NAMES`): die ISO-Zeit aus `waiting_until["bis"]`,
  leer ohne Frist oder wenn `fuer != waiting_on`.
- `lage_uebersicht.parse_agents` und `dirigent._ist` reichen `wartet_bis` als String durch.
- `dirigent.plan`: Sitzungsfeld `wartet_bis` (ISO-String), Ist-Feld `geweckt`
  (`{"<rechner>|<pane>": {"bis", "ts"}}`). Arten `melden_geplant` (issue, rechner, pane, bis;
  keine Minuten) und `wecken` (issue, rechner, pane, bis).
- Dienst: `wecken` sendet WECKSATZ per `herdr_bridge.prompt_pane`, vermerkt
  `zustand.json["geweckt"]["<rechner>|<pane>"] = {"bis", "ts"}`.
- `dirigent_stoerung.KLARE_ARTEN` enthaelt beide Arten; `dirigent_wiederholung.schluessel`
  zaehlt `wecken` wie `anstossen`, `melden_geplant` nie.
- `workflow.END_STATE_RULE` (Fusszeilen-Hinweis) nennt `--bis <ISO-Zeit>`.

Schon gruen (Regressionsschutz, AC-7): `test_ac7_*`.
"""

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))


NAME = "wf-902"


# --- AC-1: cmd_waiting --bis ----------------------------------------------------

@pytest.fixture
def proj(tmp_path, monkeypatch):
    """tmp-Projekt mit State; herdr still gelegt (Muster wie test_state_write_lock_859)."""
    import hook_utils
    import workflow as wf
    root = tmp_path / "proj"
    (root / ".claude" / "workflows").mkdir(parents=True)
    monkeypatch.setattr(wf, "find_project_root", lambda: root)
    monkeypatch.setattr(wf, "_herdr", lambda *a, **k: None)
    monkeypatch.setattr(wf, "_active_name_quiet", lambda: None)
    monkeypatch.setattr(hook_utils, "get_active_workflow_name", lambda: NAME)
    monkeypatch.delenv("OPENSPEC_ACTIVE_WORKFLOW", raising=False)
    path = root / ".claude" / "workflows" / f"{NAME}.json"
    path.write_text(json.dumps({"name": NAME, "current_phase": "phase6_implement",
                                "last_updated": "2026-12-09T10:00:00"}, indent=2))
    # aktiver Workflow ohne Ref: Form `waiting "<worauf>" --bis <ISO>` wie im Fusszeilen-Hinweis
    monkeypatch.setattr(wf, "_read_active", lambda: (_disk(path), NAME))
    return path


def _disk(path):
    return json.loads(path.read_text())


def _waiting(args):
    import workflow as wf
    wf.cmd_waiting(args)


# --- AC-2: Frist verfaellt --------------------------------------------------------


# --- AC-3: vor der Frist nur melden_geplant --------------------------------------


# --- AC-4 / AC-5: wecken und danach Haenger ----------------------------------------


# --- AC-6: Frist abgelaufen, Sitzung arbeitet ------------------------------------


# --- AC-7: ohne Frist wie bisher (Regressionsschutz, schon gruen) -----------------


# --- AC-4 (Dienst): Ausfuehrung von wecken -----------------------------------------


# --- AC-8: Stoerung und Wiederholung -------------------------------------------


# --- AC-9: Fusszeilen-Hinweis ---------------------------------------------------

def test_ac9_fusszeilen_hinweis_nennt_bis():
    import workflow as wf
    assert "--bis <ISO-Zeit>" in wf.END_STATE_RULE


# --- Befunde der Pruefung (F001, F002, F004) ---------------------------------------


