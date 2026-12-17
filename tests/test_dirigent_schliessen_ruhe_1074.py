"""#1074: Sitzungen mit Workflow erst nach zehn Minuten Ruhe schliessen.

Spec: docs/specs/fast/fix-1074-schliessen-erst-nach-ruhe.md (AC-1 bis AC-8).

Der Dienst schliesst bei `schliessen` (geschlossene Aufgabe) nicht mehr sofort, sondern merkt
das Fenster in `fenster.json` vor (`zu`); der Schliesslauf aus #1071 schliesst es nach den
Ruheregeln. Alles mit erfundenen Daten; kein echtes herdr, kein echtes gh.
"""

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_fenster_1071 import KEY, NR, PANE, T0, Fenster, bild  # noqa: E402
from test_dirigent_registrierung_966 import REPO  # noqa: E402

FERTIG = {"issue": str(NR), "phase": "phase8_complete"}
WEITER = 42  # offene Folgeaufgabe, haelt den Auftrag am Leben


def welt(tmp_path, monkeypatch, tokens=None, auftrag="laeuft", **felder) -> Fenster:
    """Sitzung `p41` mit Workflow-Token, Aufgabe #41 geschlossen."""
    f = Fenster(tmp_path, monkeypatch, status="closed", tokens=tokens or FERTIG, **felder)
    f.w.issue(NR, state="closed")
    if auftrag == "laeuft":
        f.status[WEITER] = "open"
        f.w.issue(WEITER)
        f.w.dd.auftrag_add(REPO, [f"#{NR}", f"#{WEITER}"])
    else:  # letzte Aufgabe der Kette: der Auftrag wird abgemeldet
        f.status[970] = "closed"
        f.w.kette(NR)
    return f


def geschlossen(f) -> list:
    return [a[-1] for a in f.schliessaufrufe()]


def laeufe(f, *zeiten):
    return [f.w.lauf(T0 + t) for t in zeiten]


def schliess_zeilen(f) -> list:
    return [z for z in f.w.protokoll() if z["aktion"].get("art") == "schliessen"]


# --- AC-1: arbeitende Sitzung bleibt, Frist beginnt nach der Arbeit neu -----------------

def test_ac1_arbeitende_sitzung_bleibt_frist_neu(tmp_path, monkeypatch):
    f = welt(tmp_path, monkeypatch, agent_status="working")
    laeufe(f, 0, 300, 600, 900, 1200, 1500)
    assert geschlossen(f) == [], "arbeitende Sitzung trotz geschlossener Aufgabe offen"
    f.aendern(tokens=FERTIG)  # Arbeit beendet, ruht
    laeufe(f, 1560, 1860, 2100)
    assert geschlossen(f) == [], "Frist beginnt erst nach dem Ende der Arbeit"
    laeufe(f, 2160)
    assert geschlossen(f) == [f"ws-{PANE}"]


# --- AC-2: Hintergrundlauf ----------------------------------------------------------------

def test_ac2_hintergrundlauf_bleibt(tmp_path, monkeypatch):
    f = welt(tmp_path, monkeypatch)
    f.screen(bild(fuss="  ⏵⏵ auto mode on · 1 shell"))
    laeufe(f, 0, 300, 600, 900, 1200)
    assert geschlossen(f) == []
    f.screen(bild())  # Gegenprobe
    laeufe(f, 1260, 1860)
    assert geschlossen(f) == [f"ws-{PANE}"]


# --- AC-3: offene Frage oder Wartevermerk -------------------------------------------------

@pytest.mark.parametrize("tokens,text", [
    (FERTIG, bild(antwort="❗ Du: bitte entscheiden")),
    (FERTIG, bild(antwort="Soll ich weitermachen?")),
    (dict(FERTIG, wartet="Antwort"), bild()),
], ids=["frage_du", "frage_fragezeichen", "wartevermerk"])
def test_ac3_frage_oder_wartevermerk_bleibt(tmp_path, monkeypatch, tokens, text):
    f = welt(tmp_path, monkeypatch, tokens=tokens)
    f.screen(text)
    laeufe(f, 0, 300, 600, 900, 1200)
    assert geschlossen(f) == []


# --- AC-4: ruhend -> genau einmal geschlossen, Protokoll, Registrierung -------------------

def test_ac4_ruhend_einmal_geschlossen_protokoll_registrierung(tmp_path, monkeypatch):
    f = welt(tmp_path, monkeypatch)
    laeufe(f, 0)
    assert geschlossen(f) == [], "nicht mehr sofort geschlossen"
    assert schliess_zeilen(f) == [], "Vormerken ohne Protokolleintrag"
    assert f.zuordnung().get(KEY, {}).get("zu"), "Fenster ist zum Schliessen vorgemerkt"
    assert laeufe(f, 120, 420, 720) == [0, 0, 0]
    assert geschlossen(f) == [f"ws-{PANE}"]
    zeilen = schliess_zeilen(f)
    assert len(zeilen) == 1 and zeilen[0]["ergebnis"] == "ok"
    assert zeilen[0]["aktion"]["issue"] == NR and zeilen[0]["aktion"]["pane"] == PANE
    vermerke = json.loads((f.w.ordner / "registrierung.json").read_text())
    assert f"{REPO}#{NR}" in vermerke, "Registrierung zur Freigabe vorgemerkt (#966)"
    assert KEY not in f.zuordnung()
    laeufe(f, 840, 1440)
    assert geschlossen(f) == [f"ws-{PANE}"], "genau einmal"


# --- AC-5: Auftrag inzwischen abgemeldet --------------------------------------------------

def test_ac5_auftrag_abgemeldet_trotzdem_geschlossen(tmp_path, monkeypatch):
    f = welt(tmp_path, monkeypatch, auftrag="letzte")
    laeufe(f, 0)
    assert f.w.dd.auftrag_list() == [], "Vorbedingung: Auftrag abgemeldet"
    assert geschlossen(f) == []
    laeufe(f, 120, 720)
    assert geschlossen(f) == [f"ws-{PANE}"]


# --- AC-6: andere offene Aufgabe oder wieder geoeffnet ------------------------------------

def test_ac6_andere_offene_aufgabe_bleibt(tmp_path, monkeypatch):
    f = welt(tmp_path, monkeypatch, auftrag="letzte")
    laeufe(f, 0)
    f.status[43] = "open"
    f.w.issue(43)
    f.aendern(tokens={"issue": "43", "phase": "phase6_implement"})
    laeufe(f, 120, 720, 1320)
    assert geschlossen(f) == []
    assert not f.zuordnung().get(KEY, {}).get("zu"), "Vormerkung entfaellt"


def test_ac6_wieder_geoeffnet_bleibt(tmp_path, monkeypatch):
    f = welt(tmp_path, monkeypatch, auftrag="letzte")
    laeufe(f, 0)
    f.status[NR] = "open"
    f.w.issue(NR)
    laeufe(f, 120, 720, 1320)
    assert geschlossen(f) == []


# --- AC-7: Schliessen scheitert -> Exit 1, Protokoll, neuer Versuch -----------------------

def test_ac7_schliessen_scheitert_neuer_versuch(tmp_path, monkeypatch):
    f = welt(tmp_path, monkeypatch, auftrag="letzte")
    laeufe(f, 0, 120)
    monkeypatch.setenv("FAKE_FAIL_CLOSE", "1")
    assert f.w.lauf(T0 + 720) == 1
    zeilen = schliess_zeilen(f)
    assert zeilen and zeilen[-1]["ergebnis"].startswith("fehler")
    assert KEY in f.zuordnung()
    monkeypatch.delenv("FAKE_FAIL_CLOSE")
    assert f.w.lauf(T0 + 840) == 0
    assert len(f.schliessaufrufe()) == 2, "ein gescheiterter, ein erfolgreicher Aufruf"
    assert geschlossen(f)[-1] == f"ws-{PANE}"


# --- AC-8: Bereichsname nennt eine fruehere Aufgabe ---------------------------------------

@pytest.mark.parametrize("gemerkt", [False, True], ids=["nur_name", "merken_alte_nummer"])
def test_ac8_frueherer_name_wird_geschlossen(tmp_path, monkeypatch, gemerkt):
    f = welt(tmp_path, monkeypatch)
    f.labels({f"ws-{PANE}": "#40 Vorgaenger"})
    if gemerkt:  # Start durch den Dienst fuer #40, dieselbe Sitzung uebernahm #41
        import dirigent_fenster
        dirigent_fenster.merken(REPO, 40, f.rechner, PANE, jetzt=T0 - 3600)
    laeufe(f, 0, 120, 720)
    assert geschlossen(f) == [f"ws-{PANE}"]


def test_token_verloren_eintrag_bleibt(tmp_path, monkeypatch):
    f = welt(tmp_path, monkeypatch, auftrag="letzte")
    f.labels({f"ws-{PANE}": "#40 Vorgaenger"})
    laeufe(f, 0)
    f.aendern(tokens={})  # Sitzung verliert ihr Token
    laeufe(f, 120, 720)
    assert geschlossen(f) == [f"ws-{PANE}"]
