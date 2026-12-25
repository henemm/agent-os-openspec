"""#943 (Abnahme): Rechnerliste auch aus dem Cron, gestartete Panes werden mitgeprueft.

#1617: Der alte Dirigenten-Dienst ist geloescht; die Datei ist auf die weiterlebenden
Teile zugeschnitten. Unten genannte Vertraege alter Dienst-Module gelten nicht mehr.

Spec: docs/specs/fast/dirigent-cron-rechner-panes.md (AC-1 bis AC-4).
"""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))


# --- AC-1 ---------------------------------------------------------------------

def test_ac1_leere_einstellung_faellt_auf_repo_config_zurueck(tmp_path, monkeypatch):
    import herdr_bridge
    import lage_uebersicht
    monkeypatch.chdir(tmp_path)  # Cron: Home-Verzeichnis, keine Config in Sicht
    monkeypatch.setattr(herdr_bridge, "plan_pane_settings", lambda: {})
    assert "iMac" in lage_uebersicht._machines()


def test_ac1_gefuellte_einstellung_bleibt_unveraendert(monkeypatch):
    import herdr_bridge
    import lage_uebersicht
    monkeypatch.setattr(herdr_bridge, "plan_pane_settings", lambda: {"machines": ["Zed"]})
    assert lage_uebersicht._machines() == ["Zed"]


# --- AC-2 ---------------------------------------------------------------------


# --- AC-3 ---------------------------------------------------------------------


# --- AC-4 ---------------------------------------------------------------------


