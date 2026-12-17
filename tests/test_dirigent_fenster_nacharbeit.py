"""#1076: ruhende Vorgaengerin nach Abnahme "nicht erreicht" schliessen.

Spec: docs/specs/modules/dirigent_fenster_nacharbeit.md (AC-1 bis AC-13).

Vertraege, die diese Tests festlegen (zusaetzlich zu #1071):
- `fenster.json`-Eintraege tragen `erstmals` (Zeitpunkt, seit dem das Fenster bekannt ist).
- `dirigent_fenster.merken(repo, n, rechner, pane, jetzt=None)`.

Alles mit erfundenen Daten; kein echtes herdr, kein echtes gh.
"""

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_fenster_1071 import (DIALOG, KEY, NR, PANE, T0, Fenster,  # noqa: E402
                                        bild)
from test_dirigent_registrierung_966 import CLAIM_ID, REPO, _sitzung  # noqa: E402

STUNDE = 3600
SEIT = T0 - 60  # Zeitpunkt des "nicht erreicht"
AKEY = f"{REPO}#{NR}"


def abnahme(f, status="nicht_erreicht", seit=SEIT, key=AKEY):
    eintrag = {"status": status, "versuche": 1}
    if seit is not None:
        eintrag["seit"] = seit
    f.w.ablage({key: eintrag})


def gemerkt(f, jetzt=T0 - STUNDE):
    import dirigent_fenster
    dirigent_fenster.merken(REPO, NR, f.rechner, PANE, jetzt=jetzt)


def vorgaengerin(tmp_path, monkeypatch, **felder) -> Fenster:
    """Offene Aufgabe, "nicht erreicht", ruhendes Fenster von vor dem Wiederoeffnen."""
    f = Fenster(tmp_path, monkeypatch, status="open", **felder)
    gemerkt(f)
    abnahme(f)
    return f


def geschlossen(f) -> list:
    return [a[-1] for a in f.schliessaufrufe()]


def eintrag(f) -> dict:
    return f.zuordnung().get(KEY) or {}


def vermerke(f) -> dict:
    pfad = f.w.ordner / "registrierung.json"
    return json.loads(pfad.read_text()) if pfad.exists() else {}


def kette(f):
    f.status[970] = "closed"  # Fenster-Attrappe: issue_status kennt sonst nur "open"
    f.w.issue(NR)
    f.w.claim(NR, CLAIM_ID)
    f.w.kette(NR)


def schliessen_und_ein_start(f):
    f.w.lauf(T0)
    f.w.lauf(T0 + 600)
    assert geschlossen(f) == [f"ws-{PANE}"]
    f.w.lauf(T0 + 720)
    assert f.w.status(NR, CLAIM_ID) == "freigegeben"
    assert len(f.w.starts(f"#{NR}")) == 1
    f.w.agents("iMac", [_sitzung(NR, f"pnew-{NR}")])  # die gestartete Sitzung meldet sich
    f.w.lauf(T0 + 840)
    f.w.lauf(T0 + 1500)
    assert len(f.w.starts(f"#{NR}")) == 1, "genau ein Start"
    assert geschlossen(f) == [f"ws-{PANE}"], "die Nacharbeitssitzung bleibt"


# --- AC-1 / AC-2: schliessen, freigeben, genau ein Start ------------------------------

def test_tokenlose_vorgaengerin_geschlossen_und_ein_start(tmp_path, monkeypatch):
    f = vorgaengerin(tmp_path, monkeypatch)
    kette(f)
    schliessen_und_ein_start(f)


@pytest.mark.parametrize("erfasst", ["gemerkt", "nur_uebergabe"])
def test_phase8_vorgaengerin_geschlossen_und_ein_start(tmp_path, monkeypatch, erfasst):
    token = {"issue": str(NR), "phase": "phase8_complete"}
    f = Fenster(tmp_path, monkeypatch, status="open", tokens=token)
    kette(f)
    if erfasst == "gemerkt":
        gemerkt(f)
    else:  # Uebergabe-Sitzung: kein merken(), in einer frueheren Phase gesehen
        f.aendern(tokens={"issue": str(NR), "phase": "phase6_implement"},
                  agent_status="working")
        f.w.lauf(T0 - STUNDE)
        assert eintrag(f).get("erstmals") == T0 - STUNDE
        f.aendern(tokens=token)
    abnahme(f)
    schliessen_und_ein_start(f)


# --- AC-3: Schutzregeln aus #1071 ------------------------------------------------------

@pytest.mark.parametrize("felder,text", [
    ({"agent_status": "working"}, bild()),
    ({}, bild(fuss="  ⏵⏵ auto mode on · 1 shell")),
    ({}, DIALOG),
    ({}, bild(antwort="❗ Du: bitte entscheiden")),
    ({"tokens": {"wartet": "Antwort"}}, bild()),
    ({}, None),
], ids=["arbeitet", "hintergrund", "dialog", "frage", "wartevermerk", "unlesbar"])
def test_schutzregeln_halten_vorgaengerin_offen(tmp_path, monkeypatch, felder, text):
    f = vorgaengerin(tmp_path, monkeypatch, **felder)
    kette(f)
    f.screen(text)
    for t in (0, 600, 1200):
        f.w.lauf(T0 + t)
    assert geschlossen(f) == [] and f.w.starts(f"#{NR}") == []
    f.aendern()  # Gegenprobe: ohne das Hindernis greift die Ausnahme
    f.screen(bild())
    f.w.lauf(T0 + 1320)
    f.w.lauf(T0 + 1920)
    assert geschlossen(f) == [f"ws-{PANE}"]


# --- AC-4 / AC-5: Abgrenzung am Zeitpunkt ---------------------------------------------

@pytest.mark.parametrize("erfasst", ["vom_dienst", "erst_danach"])
def test_nacharbeitssitzung_bleibt(tmp_path, monkeypatch, erfasst):
    f = Fenster(tmp_path, monkeypatch, status="open")
    abnahme(f)
    auftrag = f.w.dd.auftrag_add(REPO, ["#970", f"#{NR}"])
    if erfasst == "vom_dienst":
        gemerkt(f, jetzt=SEIT + 30)
    for t in (0, 600, 1200):
        assert f.lauf(t, [auftrag]) is True
    assert eintrag(f).get("erstmals") == (SEIT + 30 if erfasst == "vom_dienst" else T0)
    assert geschlossen(f) == []


def test_erstmals_gleich_seit_ist_vorgaengerin(tmp_path, monkeypatch):
    f = Fenster(tmp_path, monkeypatch, status="open")
    gemerkt(f, jetzt=SEIT)
    abnahme(f)
    f.ruhen(0, 600)
    assert geschlossen(f) == [f"ws-{PANE}"]


# --- AC-6 bis AC-8: nicht schliessen ---------------------------------------------------

def test_anderes_terminal_bleibt(tmp_path, monkeypatch):
    f = vorgaengerin(tmp_path, monkeypatch)
    auftrag = f.w.dd.auftrag_add(REPO, ["#970", f"#{NR}"])  # Auftrag fuer das Repo
    assert f.lauf(0, [auftrag]) is True
    f.aendern(terminal_id="term-neu")
    for t in (60, 660, 1260):
        assert f.lauf(t, [auftrag]) is True
    assert geschlossen(f) == []
    assert eintrag(f).get("erstmals", 0) > SEIT, "neuer Eintrag, neuer Zeitpunkt"


@pytest.mark.parametrize("fall", [
    {"status": "po"}, {"status": "offen"}, {"key": f"{REPO}#999"},
    {"seit": None}, {"seit": "kaputt"}, None,
], ids=["po", "offen", "andere_aufgabe", "ohne_seit", "seit_kaputt", "kein_eintrag"])
def test_ohne_nicht_erreicht_bleibt(tmp_path, monkeypatch, fall):
    f = Fenster(tmp_path, monkeypatch, status="open")
    gemerkt(f)
    if fall is not None:
        abnahme(f, **fall)
    f.ruhen(0, 600, 1200)
    assert geschlossen(f) == []
    abnahme(f)  # Gegenprobe: mit brauchbarem "nicht erreicht" wird geschlossen
    f.ruhen(1800, 2400)
    assert geschlossen(f) == [f"ws-{PANE}"]


def test_unlesbare_abnahme_bleibt(tmp_path, monkeypatch):
    f = vorgaengerin(tmp_path, monkeypatch)
    (f.w.ordner / "abnahmen.json").write_text("{kaputt")
    f.ruhen(0, 600, 1200)
    assert geschlossen(f) == []
    abnahme(f)
    f.ruhen(1260, 1860)
    assert geschlossen(f) == [f"ws-{PANE}"]


# --- AC-9 / AC-10: das Feld `erstmals` -------------------------------------------------

@pytest.mark.parametrize("weg", ["merken", "rueckfall"])
def test_erstmals_wird_nie_ueberschrieben(tmp_path, monkeypatch, weg):
    f = Fenster(tmp_path, monkeypatch, status="open")
    auftrag = f.w.dd.auftrag_add(REPO, ["#970", f"#{NR}"])
    if weg == "merken":
        gemerkt(f)
        erwartet = T0 - STUNDE
    else:
        assert f.lauf(-600, [auftrag]) is True
        erwartet = T0 - 600
    for t in (0, 600, 1200):
        assert f.lauf(t, [auftrag]) is True
        assert eintrag(f).get("erstmals") == erwartet


def test_bestandseintrag_ohne_erstmals_bleibt(tmp_path, monkeypatch):
    f = Fenster(tmp_path, monkeypatch, status="open")
    f.w.ordner.mkdir(parents=True, exist_ok=True)
    (f.w.ordner / "fenster.json").write_text(json.dumps(
        {"fenster": {KEY: {"repo": REPO, "n": NR, "terminal": f"term-{PANE}",
                           "ruhe": None}}, "projekte": []}))
    abnahme(f, seit=T0 - STUNDE)
    f.ruhen(0)
    assert eintrag(f).get("erstmals") == T0
    f.ruhen(600, 1200)
    assert geschlossen(f) == [] and eintrag(f).get("erstmals") == T0


# --- AC-11 / AC-12: Vermerk nach dem Schliessen ----------------------------------------

def test_neuer_vermerk_nach_schliessen(tmp_path, monkeypatch):
    import dirigent_registrierung
    f = vorgaengerin(tmp_path, monkeypatch)
    dirigent_registrierung.vormerken(REPO, NR, T0 - 25 * STUNDE)
    f.ruhen(0, 600)
    assert geschlossen(f) == [f"ws-{PANE}"]
    assert vermerke(f).get(AKEY, {}).get("ts") == T0 + 600


def test_schliessen_scheitert_neuer_versuch(tmp_path, monkeypatch):
    f = vorgaengerin(tmp_path, monkeypatch)
    kette(f)
    monkeypatch.setenv("FAKE_FAIL_CLOSE", "1")
    f.w.lauf(T0)
    assert f.w.lauf(T0 + 600) == 1
    assert len(f.schliessaufrufe()) == 1
    assert AKEY not in vermerke(f) and f.w.starts(f"#{NR}") == []
    assert KEY in f.zuordnung()
    monkeypatch.delenv("FAKE_FAIL_CLOSE")
    f.w.lauf(T0 + 720)
    assert len(f.schliessaufrufe()) == 2
    assert vermerke(f).get(AKEY, {}).get("ts") == T0 + 720


# --- AC-13: Sitzung mit Token in anderer Phase ----------------------------------------

@pytest.mark.parametrize("phase", ["phase6_implement", "phase7_validate", "8/8 SHIP"])
def test_token_sitzung_andere_phase_unberuehrt(tmp_path, monkeypatch, phase):
    f = vorgaengerin(tmp_path, monkeypatch, tokens={"issue": str(NR), "phase": phase})
    f.ruhen(0, 600, 1200)
    assert geschlossen(f) == [] and f.abfragen == []
    assert eintrag(f).get("ruhe") is None
    assert eintrag(f).get("erstmals") == T0 - STUNDE


# --- Gegenpruefung F001 / F002: aus dem Token erfasste Eintraege ------------------------

@pytest.mark.parametrize("abnahme_status", [None, "nicht_erreicht"])
def test_f001_po_bereich_ohne_nummer_nach_token_bleibt(tmp_path, monkeypatch, abnahme_status):
    status = "closed" if abnahme_status is None else "open"
    f = Fenster(tmp_path, monkeypatch, status=status,
                tokens={"issue": str(NR), "phase": "phase6_implement"})
    f.labels({f"ws-{PANE}": "PO-Notizen"})
    auftrag = f.w.dd.auftrag_add(REPO, ["#970", f"#{NR}"])
    assert f.lauf(-STUNDE, [auftrag]) is True
    assert eintrag(f).get("n") == NR, "Vorbedingung: aus dem Token erfasst"
    if abnahme_status:
        abnahme(f)
    f.aendern()  # Token verschwindet, Sitzung ruht
    for t in (0, 600, 1200):
        assert f.lauf(t, [auftrag]) is True
    assert geschlossen(f) == []


def test_f002_token_wechsel_fuehrt_nummer_nach(tmp_path, monkeypatch):
    f = Fenster(tmp_path, monkeypatch, status="open",
                tokens={"issue": str(NR), "phase": "phase6_implement"})
    auftrag = f.w.dd.auftrag_add(REPO, ["#970", f"#{NR}"])
    assert f.lauf(-STUNDE, [auftrag]) is True
    f.aendern(tokens={"issue": "999", "phase": "phase6_implement"})
    assert f.lauf(-600, [auftrag]) is True
    assert eintrag(f).get("n") == 999 and eintrag(f).get("erstmals") == T0 - STUNDE
    f.status[999] = "closed"
    f.labels({f"ws-{PANE}": "#999 Andere"})
    f.aendern()  # tokenlos, Bereich #999
    for t in (0, 600):
        assert f.lauf(t, [auftrag]) is True
    assert geschlossen(f) == [f"ws-{PANE}"]
