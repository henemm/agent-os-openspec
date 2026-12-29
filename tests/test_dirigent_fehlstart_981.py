"""#981: Nicht angenommener Start gilt als gescheitert.

#1617: Der alte Dirigenten-Dienst ist geloescht; die Datei ist auf die weiterlebenden
Teile zugeschnitten. Unten genannte Vertraege alter Dienst-Module gelten nicht mehr.

Spec: docs/specs/fast/fix-981-dirigent-start-angenommen.md (AC-1 bis AC-5).

AC-1 (Startbefehl des Fernstarts) ist mit #1712 entfernt. AC-2 bis AC-5 laufen ueber den echten Dienstlauf `dirigent_dienst.run()` mit der
Test-Welt aus #966 (Test-gh, Test-herdr je Rechner). Das Test-herdr ist hier erweitert um
`pane read` (Bildschirm aus `FAKE_BILDSCHIRM`) und `workspace list` (Labels der angelegten
Bereiche, wie herdr sie liefert: daran erkennt der Dienst die Nummer einer frisch gestarteten
Sitzung ohne Token).

Vertraege, die diese Tests festlegen:
- Protokollzeile eines Fehlstarts: Aktion `{"art": "fehlstart", "issue": <n>, ...}`, Ergebnis
  beginnt mit `fehler`.
- Stoerung `start_gescheitert` in `stoerungen.json`; die Fragesitzung bekommt den
  Bildschirmauszug (letzte Zeilen, hoechstens 600 Zeichen) im Beleg.
- Aufheben: `dirigent.py fehlstart frei <repo>#<n>` (Exit 0).

Alles mit erfundenen Daten; kein echtes herdr, kein echtes gh.
"""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))


NR = 4711


# --- Hilfen ------------------------------------------------------------------------------


# --- AC-1: Startbefehl schaltet das Plugin fuer die Sitzung ein ---------------------------

# --- AC-2: erster Fehlstart -> fehler, schliessen, neu starten ----------------------------


# --- AC-3: zweiter Fehlstart -> Stoerung, kein dritter Start bis zur Freigabe -------------


# --- AC-4: Sitzung, die schon ein Token trug, bleibt --------------------------------------


# --- AC-5: Frist, Arbeit, Warten und Registrierung schuetzen ------------------------------


# --- Befunde der Gegenpruefung (F001 bis F005) --------------------------------------------


# --- Nachbesserung: voller Befehlsname mit Plugin-Schluessel -----------------------------


def test_started_issue_erkennt_beide_formen():
    import herdr_bridge
    assert herdr_bridge.started_issue(f"/00-intake #{NR}", "") == NR
    assert herdr_bridge.started_issue(f"/agent-os-openspec:00-intake #{NR}", "") == NR
    assert herdr_bridge.started_issue("/agent-os-openspec:01-feature #5", "") is None


# --- Nachbesserung Runde 3: Nutzungslimit (F009) und Freigabe ohne Startsperre (F010) -----


