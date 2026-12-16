"""#943: PO-Entscheidungen und Stillstand erreichen den PO, verwaiste Bereiche gehen zu.

Spec: docs/specs/fast/dirigent-po-stillstand-943.md (AC-1 bis AC-7).

Vertraege, die diese Tests festlegen:
- Neues Modul `core/hooks/dirigent_po.py`; Ablage `po.json` im Datenordner des Dienstes.
- PO-Faelle (`abnahme_po`, `epic_po` aus der Wartendenliste) und Stillstand (`stillstand`)
  laufen als Stoerungen ueber `dirigent_stoerung` (Fragesitzung, Label `Frage`, Sonnet).
- `herdr_bridge.kein_agent(pane, machine=None) -> bool | None`: True = Pane da, kein Agent;
  False = Agent da oder Pane weg; None = Lesefehler.
- Verwaiste Bereiche: Protokollzeile `aktion.art == "verwaist_schliessen"` mit `pane`,
  `rechner`, `grund`.

Laeufe ueber `dirigent_dienst.run`; Hilfen aus den #895/#897/#917-Tests.
"""

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import JETZT, _protokoll, _umgebung  # noqa: E402
from test_dirigent_fragesitzung_917 import _pp_attrappe  # noqa: E402
from test_dirigent_stoerung_897 import _fragen, _sitzung, _starts  # noqa: E402

MIN = 60
PO_KEY = "henemm-infra#888"


@pytest.fixture(autouse=True)
def _kein_gh_kommentar(monkeypatch):
    """Issue-Kommentare beim Schliessen nie gegen echtes gh."""
    import dirigent_dienst
    monkeypatch.setattr(dirigent_dienst, "issue_kommentar", lambda repo, n, text: (True, "ok"))


# --- Hilfen -----------------------------------------------------------------

def _po_faelle(monkeypatch, faelle: list):
    """`dirigent_abnahme.lauf` liefert die PO-Faelle (Liste ist veraenderbar)."""
    import dirigent_abnahme as da

    def lauf(schluessel, erreichbar, jetzt):
        return True, [{"issue": k, "rechner": None, "grund": "abnahme_po"} for k in faelle], set()
    monkeypatch.setattr(da, "lauf", lauf)


def _herdr_attrappen(monkeypatch, lesen=("working", ""), kein_agent=False, schliessen=True):
    """pane_lesen, kein_agent, close_pane_workspace; Rueckgabe: Aufrufliste."""
    import herdr_bridge
    aufrufe = []
    zustand = {"lesen": lesen, "kein_agent": kein_agent, "schliessen": schliessen}

    def pl(pane, machine=None):
        aufrufe.append(("lesen", pane, machine))
        return zustand["lesen"]

    def ka(pane, machine=None):
        aufrufe.append(("kein_agent", pane, machine))
        return zustand["kein_agent"]

    def zu(pane, machine=None):
        aufrufe.append(("schliessen", pane, machine))
        return (True, "zu") if zustand["schliessen"] else (False, "zu kaputt")
    monkeypatch.setattr(herdr_bridge, "pane_lesen", pl)
    monkeypatch.setattr(herdr_bridge, "kein_agent", ka)
    monkeypatch.setattr(herdr_bridge, "close_pane_workspace", zu)
    return aufrufe, zustand


def _starts_mit_pane(monkeypatch, scheitern=False) -> list:
    import herdr_bridge
    aufrufe = []

    def start(prompt, cwd, label, machine, model=None, info=None, track=True):
        aufrufe.append({"prompt": prompt, "cwd": cwd, "label": label, "machine": machine,
                        "model": model, "track": track})
        if scheitern:
            return False, "herdr kaputt"
        if info is not None:
            info.update(pane=f"p{len(aufrufe)}", workspace=f"w{len(aufrufe)}")
        return True, "gestartet"
    monkeypatch.setattr(herdr_bridge, "start_session_remote", start)
    return aufrufe


def _stoerungen(ordner) -> dict:
    pfad = ordner / "stoerungen.json"
    return json.loads(pfad.read_text()) if pfad.exists() else {}


def _stillstand_umgebung(tmp_path, monkeypatch, sitzungen=None):
    import dirigent
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                                 sitzungen=sitzungen or [])
    monkeypatch.setattr(dirigent, "plan", lambda *a, **k: [])  # kein Start (z. B. kein Platz)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    return dd, ordner


def _stillstand_fragen(aufrufe) -> list:
    return [a for a in _fragen(aufrufe) if "stillstand" in a["prompt"]]


# --- AC-1 / AC-2: PO-Fall ---------------------------------------------------------

def test_ac1_ac2_po_fall_eine_sitzung_entprellt_ausgetragen(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / "abnahmen.json").write_text(json.dumps(
        {PO_KEY: {"status": "po", "versuche": 2, "befund": "Release fehlt, Test rot"}}))
    faelle = [PO_KEY]
    _po_faelle(monkeypatch, faelle)
    aufrufe = _starts_mit_pane(monkeypatch)
    herdr, zustand = _herdr_attrappen(monkeypatch, lesen=("working", ""))
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    po = [a for a in _fragen(aufrufe) if "abnahme_po" in a["prompt"]]
    assert len(po) == 1
    prompt = po[0]["prompt"]
    assert po[0]["model"] == "sonnet" and po[0]["track"] is False
    assert PO_KEY in prompt and "Release fehlt, Test rot" in prompt
    assert "AskUserQuestion" in prompt and "Alltagssprache" in prompt
    assert "Empfehlung" in prompt and "technisch" in prompt.lower()
    assert "\n" not in prompt
    # AC-1: Fall besteht -> keine zweite Sitzung
    assert dd.run(jetzt=JETZT + 2 * MIN) == 0
    assert len([a for a in _fragen(aufrufe) if "abnahme_po" in a["prompt"]]) == 1
    # AC-2: Fall erledigt, Sitzung noch aktiv -> bleibt offen
    faelle.clear()
    (ordner / "abnahmen.json").write_text(json.dumps(  # #970: Fall nachweislich beendet
        {PO_KEY: {"status": "erreicht", "versuche": 2, "befund": "vom PO geschlossen"}}))
    assert dd.run(jetzt=JETZT + 4 * MIN) == 0
    assert not [h for h in herdr if h[0] == "schliessen"]
    # Ruhezustand -> geschlossen und ausgetragen
    zustand["lesen"] = ("idle", "fertig")
    assert dd.run(jetzt=JETZT + 6 * MIN) == 0
    assert [h for h in herdr if h[0] == "schliessen"]
    assert not any("abnahme_po" in k for k in _stoerungen(ordner))
    # Wiederkehr -> wieder genau eine Sitzung
    faelle.append(PO_KEY)
    assert dd.run(jetzt=JETZT + 8 * MIN) == 0
    assert len([a for a in _fragen(aufrufe) if "abnahme_po" in a["prompt"]]) == 2


def test_ac1_epic_po_eine_sitzung(tmp_path, monkeypatch):
    import dirigent_epic
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    monkeypatch.setattr(dirigent_epic, "lauf", lambda epics, erreichbar, jetzt: (
        True, [{"issue": "henemm-infra#431", "rechner": None, "grund": "epic_po"}]))
    aufrufe = _starts_mit_pane(monkeypatch)
    _herdr_attrappen(monkeypatch)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    po = [a for a in _fragen(aufrufe) if "epic_po" in a["prompt"]]
    assert len(po) == 1 and "henemm-infra#431" in po[0]["prompt"]
    assert "AskUserQuestion" in po[0]["prompt"]


# --- AC-3 / AC-4: Stillstand ----------------------------------------------------

def test_ac3_stillstand_erst_nach_15_min_genau_eine_sitzung(tmp_path, monkeypatch):
    dd, ordner = _stillstand_umgebung(tmp_path, monkeypatch)
    aufrufe = _starts_mit_pane(monkeypatch)
    _herdr_attrappen(monkeypatch)
    assert dd.run(jetzt=JETZT) == 0
    assert dd.run(jetzt=JETZT + 14 * MIN) == 0
    assert _stillstand_fragen(aufrufe) == []
    assert dd.run(jetzt=JETZT + 15 * MIN) == 0
    assert len(_stillstand_fragen(aufrufe)) == 1
    assert "Klaer" in _stillstand_fragen(aufrufe)[0]["prompt"]
    # AC-4: Stillstand haelt an -> keine weitere
    assert dd.run(jetzt=JETZT + 17 * MIN) == 0
    assert dd.run(jetzt=JETZT + 40 * MIN) == 0
    assert len(_stillstand_fragen(aufrufe)) == 1


def test_ac3_aktivitaet_setzt_15_min_zurueck(tmp_path, monkeypatch):
    dd, ordner = _stillstand_umgebung(tmp_path, monkeypatch)
    aufrufe = _starts_mit_pane(monkeypatch)
    _herdr_attrappen(monkeypatch)
    assert dd.run(jetzt=JETZT) == 0
    # arbeitende Sitzung bei Minute 10 -> Uhr zurueck
    monkeypatch.setattr(dd, "ist_sammeln", lambda a, s, j: {
        "sitzungen": [_sitzung(888, "iMac", "pA")], "claims": [], "erreichbar": {}})
    assert dd.run(jetzt=JETZT + 10 * MIN) == 0
    monkeypatch.setattr(dd, "ist_sammeln", lambda a, s, j: {
        "sitzungen": [], "claims": [], "erreichbar": {}})
    assert dd.run(jetzt=JETZT + 12 * MIN) == 0
    assert dd.run(jetzt=JETZT + 26 * MIN) == 0
    assert _stillstand_fragen(aufrufe) == []
    assert dd.run(jetzt=JETZT + 27 * MIN) == 0
    assert len(_stillstand_fragen(aufrufe)) == 1


def test_ac3_wartende_sitzung_ist_kein_stillstand(tmp_path, monkeypatch):
    dd, ordner = _stillstand_umgebung(tmp_path, monkeypatch, sitzungen=[
        _sitzung(888, "iMac", "pA", zustand="wartet_auf_dich")])
    import dirigent
    monkeypatch.setattr(dirigent, "plan", lambda *a, **k: [
        {"art": "melden_wartet", "issue": 888, "rechner": "iMac"}])
    aufrufe = _starts_mit_pane(monkeypatch)
    _herdr_attrappen(monkeypatch)
    for t in (0, 15, 30, 60):
        assert dd.run(jetzt=JETZT + t * MIN) == 0
    assert _stillstand_fragen(aufrufe) == []


def test_ac4_ende_des_stillstands_traegt_stoerung_aus(tmp_path, monkeypatch):
    import dirigent
    dd, ordner = _stillstand_umgebung(tmp_path, monkeypatch)
    aufrufe = _starts_mit_pane(monkeypatch)
    herdr, zustand = _herdr_attrappen(monkeypatch, lesen=("idle", "geklaert"))
    dd.run(jetzt=JETZT)
    dd.run(jetzt=JETZT + 15 * MIN)
    assert len(_stillstand_fragen(aufrufe)) == 1
    assert any("stillstand" in k for k in _stoerungen(ordner))
    monkeypatch.setattr(dirigent, "plan", lambda *a, **k: [
        {"art": "melden_wartet", "issue": 888, "rechner": "iMac"}])
    assert dd.run(jetzt=JETZT + 17 * MIN) == 0
    assert not any("stillstand" in k for k in _stoerungen(ordner))


# --- AC-5: verwaiste Bereiche ---------------------------------------------------

def _verwaist_umgebung(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / "stoerungen.json").write_text(json.dumps({"x|melden_haenger|888": {
        "seit": JETZT - 3600, "pane": "pV", "workspace": "wV", "rechner": "Server",
        "issue": "henemm-infra#888"}}))
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    _starts(monkeypatch)
    return dd, ordner


def test_ac5_verwaister_bereich_im_naechsten_takt_geschlossen(tmp_path, monkeypatch):
    dd, ordner = _verwaist_umgebung(tmp_path, monkeypatch)
    herdr, _z = _herdr_attrappen(monkeypatch, kein_agent=True)
    assert dd.run(jetzt=JETZT) == 0
    assert not [h for h in herdr if h[0] == "schliessen"]
    assert dd.run(jetzt=JETZT + 2 * MIN) == 0
    zu = [h for h in herdr if h[0] == "schliessen"]
    assert zu == [("schliessen", "pV", "Server")]
    zeilen = [z for z in _protokoll(ordner) if z["aktion"].get("art") == "verwaist_schliessen"]
    assert len(zeilen) == 1 and zeilen[0]["ergebnis"] == "ok"
    assert zeilen[0]["aktion"]["pane"] == "pV" and zeilen[0]["aktion"]["rechner"] == "Server"
    assert zeilen[0]["aktion"]["grund"]


def test_ac5_agent_wieder_da_bleibt_offen(tmp_path, monkeypatch):
    dd, ordner = _verwaist_umgebung(tmp_path, monkeypatch)
    herdr, zustand = _herdr_attrappen(monkeypatch, kein_agent=True)
    assert dd.run(jetzt=JETZT) == 0
    zustand["kein_agent"] = False
    assert dd.run(jetzt=JETZT + 2 * MIN) == 0
    zustand["kein_agent"] = True
    assert dd.run(jetzt=JETZT + 4 * MIN) == 0  # neuer erster Befund
    assert not [h for h in herdr if h[0] == "schliessen"]


# --- AC-6: Fehlerpfade -------------------------------------------------------------

def test_ac6_lesefehler_schliesst_nie_und_exit_1(tmp_path, monkeypatch):
    dd, ordner = _verwaist_umgebung(tmp_path, monkeypatch)
    herdr, _z = _herdr_attrappen(monkeypatch, kein_agent=None)
    assert dd.run(jetzt=JETZT) == 1
    assert dd.run(jetzt=JETZT + 2 * MIN) == 1
    assert not [h for h in herdr if h[0] == "schliessen"]
    assert any(z["aktion"].get("art") == "verwaist_pruefen" and "fehler" in z["ergebnis"]
               for z in _protokoll(ordner))


def test_ac6_schliessen_scheitert_exit_1_und_neuer_versuch(tmp_path, monkeypatch):
    dd, ordner = _verwaist_umgebung(tmp_path, monkeypatch)
    herdr, zustand = _herdr_attrappen(monkeypatch, kein_agent=True, schliessen=False)
    assert dd.run(jetzt=JETZT) == 0
    assert dd.run(jetzt=JETZT + 2 * MIN) == 1
    assert any(z["aktion"].get("art") == "verwaist_schliessen" and "zu kaputt" in z["ergebnis"]
               for z in _protokoll(ordner))
    zustand["schliessen"] = True
    assert dd.run(jetzt=JETZT + 4 * MIN) == 0
    assert len([h for h in herdr if h[0] == "schliessen" and h[1] == "pV"]) == 2


def test_ac6_start_scheitert_exit_1_auftraege_unberuehrt(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    _po_faelle(monkeypatch, [PO_KEY])
    aufrufe = _starts_mit_pane(monkeypatch, scheitern=True)
    _herdr_attrappen(monkeypatch)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 1
    starten = [z for z in _protokoll(ordner) if z["aktion"].get("art") == "starten"]
    assert starten  # Start des Auftrags lief trotzdem
    assert any(z["aktion"].get("art") == "fragesitzung" and "fehler" in z["ergebnis"]
               for z in _protokoll(ordner))
    n = len([a for a in _fragen(aufrufe) if "abnahme_po" in a["prompt"]])
    assert dd.run(jetzt=JETZT + 2 * MIN) == 1
    assert len([a for a in _fragen(aufrufe) if "abnahme_po" in a["prompt"]]) == n + 1


def test_ac6_modulfehler_bricht_lauf_nicht(tmp_path, monkeypatch):
    import dirigent_po
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    _starts(monkeypatch)

    def kaputt(*a, **k):
        raise RuntimeError("kaputt")
    monkeypatch.setattr(dirigent_po, "_ablage", kaputt)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 1
    assert any(z["aktion"].get("art") == "starten" for z in _protokoll(ordner))


# --- AC-7: Ruhezustand ---------------------------------------------------------------

def test_ac7_ohne_faelle_startet_und_schliesst_nichts(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                                 sitzungen=[_sitzung(888, "iMac", "pA")])
    aufrufe = _starts_mit_pane(monkeypatch)
    herdr, _z = _herdr_attrappen(monkeypatch)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    for t in (0, 15, 30, 60):
        assert dd.run(jetzt=JETZT + t * MIN) == 0
    assert _fragen(aufrufe) == []
    assert not [h for h in herdr if h[0] in ("schliessen", "kein_agent")]


# --- herdr_bridge.kein_agent ------------------------------------------------------------

def test_kein_agent(monkeypatch):
    import herdr_bridge
    get = (0, json.dumps({"result": {"pane": {"pane_id": "pF"}}}))
    agents = (0, json.dumps({"result": {"agents": [{"pane_id": "pX", "agent": "claude"}]}}))
    _pp_attrappe(monkeypatch, {("pane", "get"): get, ("agent", "list"): agents})
    assert herdr_bridge.kein_agent("pF", "iMac") is True
    assert herdr_bridge.kein_agent("pX") is False
    _pp_attrappe(monkeypatch, {("pane", "get"): (1, "")})
    assert herdr_bridge.kein_agent("pF") is False  # Pane weg: Sache der Module
    _pp_attrappe(monkeypatch, {})
    assert herdr_bridge.kein_agent("pF") is None
    _pp_attrappe(monkeypatch, {("pane", "get"): get, ("agent", "list"): (0, "kaputt")})
    assert herdr_bridge.kein_agent("pF") is None
    assert herdr_bridge.kein_agent("pF", "un/gueltig") is None
