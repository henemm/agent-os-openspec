"""#1075: Sitzung ohne Workflow-Token wird als wartend bzw. haengend gemeldet.

#1617: Der alte Dirigenten-Dienst ist geloescht; die Datei ist auf die weiterlebenden
Teile zugeschnitten. Unten genannte Vertraege alter Dienst-Module gelten nicht mehr.

Spec: docs/specs/fast/fix-1075-wartet-ohne-workflow.md (AC-1 bis AC-7).

Vertraege, die diese Tests festlegen:
- `dirigent._ist` liest fuer Sitzungen ohne Token mit bekannter Aufgabe (Ersatz-Nummer aus
  Pfad/Titel/Bereich, sonst Start-Merker `fenster.json` aus #1071, gleiches Repo) dieselben
  Daten wie fuer andere Sitzungen und fuehrt dieselbe Zustandsuhr.
- `dirigent.plan` erzeugt fuer sie ausschliesslich `melden_*`-Aktionen.
- `dirigent_dienst.ist_sammeln` gibt `besetzt`-Eintraegen das Repo mit.

Alles mit erfundenen Daten; kein echtes herdr, kein echtes gh.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))


N = 919


# --- AC-1: offene Auswahlfrage ohne Token -> genau eine melden_wartet ---------------------


# --- AC-2: arbeitend unterhalb der Obergrenze -> nichts ---------------------------------


# --- AC-3: unveraendert ueber die Schwelle -> melden_steht / melden_haenger ---------------


# --- AC-4: nie anstossen, wecken, schliessen, zweiter Start -----------------------------


# --- AC-5: Aufgabe nur ueber den Start-Merker bekannt -----------------------------------


# --- AC-6 / AC-7: Dienstlauf schreibt Protokoll, wartet.json und stand.json -------------


# --- Gegenpruefung F001: Rest-Pane neben einer Sitzung mit Token --------------------------


# --- Gegenpruefung F002: Workflow abgeschlossen (Registrierung freigegeben, Phase 8) -------

def _kommentar(status, phase, erstellt):
    import issue_claim
    body = issue_claim.build_comment({"token": "abc", "status": status, "session": "w",
                                      "place": "x", "reach": "herdr", "began": "b",
                                      "phase": phase})
    return {"body": body, "authorAssociation": "OWNER", "createdAt": erstellt}


def _gh_issue_mit(monkeypatch, kommentare, state="OPEN"):
    import shutil
    import subprocess
    import lage_uebersicht as lu
    antwort = json.dumps({"title": "t", "state": state, "comments": kommentare})
    monkeypatch.setattr(shutil, "which", lambda name: "gh")
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(
        a, 0, stdout=antwort, stderr=""))
    return lu._gh_issue(N, ".")


def test_f002_freigegeben_in_phase8_heisst_fertig(monkeypatch):
    info = _gh_issue_mit(monkeypatch, [_kommentar("freigegeben", "phase3_spec", "2026-01-01"),
                                       _kommentar("freigegeben", "phase8_complete",
                                                  "2026-01-02")])
    assert info.get("fertig") is True


def test_f002_abgebrochen_oder_neu_aktiv_heisst_nicht_fertig(monkeypatch):
    assert not _gh_issue_mit(monkeypatch, [
        _kommentar("freigegeben", "phase6_implement", "2026-01-01")]).get("fertig")
    assert not _gh_issue_mit(monkeypatch, [
        _kommentar("freigegeben", "phase8_complete", "2026-01-01"),
        _kommentar("aktiv", "phase2_analyse", "2026-01-02")]).get("fertig")
    assert not _gh_issue_mit(monkeypatch, [  # noch eine aktive Registrierung: nicht fertig
        _kommentar("aktiv", "phase6_implement", "2026-01-01"),
        _kommentar("freigegeben", "phase8_complete", "2026-01-02")]).get("fertig")
    assert not _gh_issue_mit(monkeypatch, [
        _kommentar("freigegeben", "phase8_complete", "2026-01-01")], state="CLOSED").get("fertig")


# --- Gegenpruefung F003: Start-Merker mit anderer Fensterkennung ---------------------------


