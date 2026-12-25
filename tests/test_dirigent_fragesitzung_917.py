"""#917: Dirigent-Dienst schliesst erledigte Fragesitzungen selbst.

#1617: Der alte Dirigenten-Dienst ist geloescht; die Datei ist auf die weiterlebenden
Teile zugeschnitten. Unten genannte Vertraege alter Dienst-Module gelten nicht mehr.

Spec: docs/specs/fast/dirigent-fragesitzung-schliessen-917.md (AC-1 bis AC-9).

Vertraege, die diese Tests festlegen:
- `herdr_bridge.pane_lesen(pane, machine=None) -> (status, text) | None`: Status aus
  `agent list`, Text aus `pane read` (letzte ~40 Zeilen); Pane weg -> `("weg", "")`.
- `dirigent_stoerung.aufraeumen(auftrag, aktionen, jetzt, repos) -> bool` (False nur, wenn
  ein Schliessen scheiterte); Eintraege in `stoerungen.json` mit `pane`, `rechner`, `issue`,
  `idle_seit`, nach dem Schliessen `geschlossen`.
- Austauschbare I/O-Stelle `dirigent_dienst.issue_kommentar(repo, n, text) -> (ok, grund)`.
- Protokollzeile `aktion.art == "fragesitzung_schliessen"` mit `grund`.

Alles ueber Attrappen: kein echtes herdr, kein gh.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))


# --- Hilfen -----------------------------------------------------------------


# --- pane_lesen ---------------------------------------------------------------

def _pp_attrappe(monkeypatch, antworten: dict):
    """`_pp_quick`-Attrappe: Schluessel = erstes passendes Wortpaar des argv."""
    import herdr_bridge
    monkeypatch.setattr(herdr_bridge, "_binary", lambda: "/fake/herdr")
    aufrufe = []

    def quick(binary, argv, timeout, with_err=False):
        aufrufe.append(list(argv))
        rest = argv[2:] if argv[:1] == ["--machine"] else argv
        return antworten.get(tuple(rest[:2]))
    monkeypatch.setattr(herdr_bridge, "_pp_quick", quick)
    return aufrufe


def test_pane_lesen_status_und_text(monkeypatch):
    import herdr_bridge
    agents = {"result": {"agents": [{"pane_id": "pX", "agent_status": "working"},
                                    {"pane_id": "pF", "agent_status": "idle"}]}}
    text = "\n".join(f"zeile {i}" for i in range(100))
    aufrufe = _pp_attrappe(monkeypatch, {
        ("pane", "get"): (0, json.dumps({"result": {"pane": {"pane_id": "pF"}}})),
        ("agent", "list"): (0, json.dumps(agents)),
        ("pane", "read"): (0, text)})
    status, gelesen = herdr_bridge.pane_lesen("pF", "iMac")
    assert status == "idle"
    assert gelesen.splitlines()[-1] == "zeile 99"
    assert "zeile 50" not in gelesen and len(gelesen.splitlines()) <= 40
    assert all(a[:2] == ["--machine", "iMac"] for a in aufrufe)


def test_pane_lesen_pane_weg(monkeypatch):
    import herdr_bridge
    _pp_attrappe(monkeypatch, {("pane", "get"): (1, "")})
    assert herdr_bridge.pane_lesen("pF")[0] == "weg"


def test_pane_lesen_fehler_none(monkeypatch):
    import herdr_bridge
    _pp_attrappe(monkeypatch, {})  # jede Abfrage: Zeitlimit/Fehler
    assert herdr_bridge.pane_lesen("pF") is None
    _pp_attrappe(monkeypatch, {
        ("pane", "get"): (0, "{}"), ("agent", "list"): (0, "kaputt")})
    assert herdr_bridge.pane_lesen("pF") is None
    assert herdr_bridge.pane_lesen("pF", "un/gueltig") is None


# --- AC-1 / AC-2 / AC-3: aufraeumen -----------------------------------------


# --- AC-4: Stoerung behoben -------------------------------------------------


# --- AC-5: Kommentar scheitert ----------------------------------------------


# --- AC-6: Pane weg / Lesefehler --------------------------------------------


# --- AC-7: Fragesitzung belegt keinen Platz ---------------------------------


# --- AC-8 / AC-9: ueber run -------------------------------------------------


