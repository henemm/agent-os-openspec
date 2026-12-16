"""#917: Dirigent-Dienst schliesst erledigte Fragesitzungen selbst.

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

from test_dirigent_dienst_895 import JETZT, _ordner, _protokoll, _umgebung  # noqa: E402
from test_dirigent_stoerung_897 import _fragen, _haenger, _sitzung  # noqa: E402

AUFTRAG = {"schluessel": "kette:henemm-infra#888>henemm-infra#889", "art": "kette",
           "repo": "henemm-infra"}
HAENGER = {"art": "melden_haenger", "issue": 888, "rechner": "iMac", "minuten": 600}
KEY = f"{AUFTRAG['schluessel']}|melden_haenger|888"
MIN = 60


# --- Hilfen -----------------------------------------------------------------

def _attrappen(tmp_path, monkeypatch, status=("idle", "zeile 1\nzeile 2"), kommentar=True,
               schliessen=True, rechner="Server"):
    """Datenordner, eigener Rechner, pane_lesen, close_pane_workspace, issue_kommentar.
    Rueckgabe: (Modul dirigent_stoerung, Ordner, Aufrufliste in Reihenfolge)."""
    import dirigent_dienst as dd
    import dirigent_stoerung as ds
    import herdr_bridge
    ordner = _ordner(tmp_path, monkeypatch)
    monkeypatch.setattr(dd, "eigener_rechner", lambda: rechner)
    aufrufe = []

    def lesen(pane, machine=None):
        aufrufe.append(("lesen", pane, machine))
        return status

    def zu(pane, machine=None):
        aufrufe.append(("schliessen", pane, machine))
        return (True, "zu") if schliessen else (False, "zu kaputt")

    def komm(repo, n, text):
        aufrufe.append(("kommentar", repo, n, text))
        return (True, "ok") if kommentar else (False, "gh kaputt")
    monkeypatch.setattr(herdr_bridge, "pane_lesen", lesen)
    # #943: in jeder Pane laeuft ein Agent (kein verwaister Bereich)
    monkeypatch.setattr(herdr_bridge, "kein_agent", lambda pane, machine=None: False)
    monkeypatch.setattr(herdr_bridge, "close_pane_workspace", zu)
    monkeypatch.setattr(dd, "issue_kommentar", komm)
    return ds, ordner, aufrufe


def _ablage(ordner, eintraege: dict):
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / "stoerungen.json").write_text(json.dumps(eintraege))


def _eintrag(**extra):
    return dict({"seit": JETZT - 3600, "pane": "pF", "workspace": "wF", "rechner": "iMac",
                 "issue": "henemm-infra#888"}, **extra)


def _gelesen(ordner) -> dict:
    return json.loads((ordner / "stoerungen.json").read_text())


def _arten(aufrufe, art):
    return [a for a in aufrufe if a[0] == art]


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

def test_ac1_idle_30_min_kommentar_dann_schliessen(tmp_path, monkeypatch):
    ds, ordner, aufrufe = _attrappen(tmp_path, monkeypatch)
    _ablage(ordner, {KEY: _eintrag(idle_seit=JETZT - 31 * MIN)})
    assert ds.aufraeumen(AUFTRAG, [HAENGER], JETZT, {888: "henemm-infra"}) is True
    arten = [a[0] for a in aufrufe if a[0] != "lesen"]
    assert arten == ["kommentar", "schliessen"]
    komm = _arten(aufrufe, "kommentar")[0]
    assert komm[1:3] == ("henemm-infra", 888)
    assert "Fragesitzung vom Dirigenten geschlossen (Grund: 30 min idle)" in komm[3]
    assert "zeile 2" in komm[3] and "```" in komm[3]
    assert _arten(aufrufe, "schliessen")[0][1:] == ("pF", "iMac")
    eintrag = _gelesen(ordner)[KEY]
    assert "pane" not in eintrag and eintrag["geschlossen"] == JETZT
    zeilen = [z for z in _protokoll(ordner)
              if z["aktion"].get("art") == "fragesitzung_schliessen"]
    assert zeilen and zeilen[-1]["ergebnis"] == "ok"
    assert "30 min idle" in json.dumps(zeilen[-1], ensure_ascii=False)


def test_ac1_kommentar_auf_1500_zeichen_gekuerzt(tmp_path, monkeypatch):
    lang = "\n".join("x" * 100 for _ in range(40))
    ds, ordner, aufrufe = _attrappen(tmp_path, monkeypatch, status=("done", lang))
    _ablage(ordner, {KEY: _eintrag(idle_seit=JETZT - 31 * MIN)})
    ds.aufraeumen(AUFTRAG, [HAENGER], JETZT, {})
    text = _arten(aufrufe, "kommentar")[0][3]
    assert len(text) < 1500 + 200


def test_ac2_idle_unter_30_min_bleibt_offen(tmp_path, monkeypatch):
    ds, ordner, aufrufe = _attrappen(tmp_path, monkeypatch)
    _ablage(ordner, {KEY: _eintrag(idle_seit=JETZT - 29 * MIN)})
    assert ds.aufraeumen(AUFTRAG, [HAENGER], JETZT, {}) is True
    assert not _arten(aufrufe, "schliessen") and not _arten(aufrufe, "kommentar")
    eintrag = _gelesen(ordner)[KEY]
    assert eintrag["idle_seit"] == JETZT - 29 * MIN and eintrag["pane"] == "pF"


def test_ac2_erstes_idle_setzt_idle_seit(tmp_path, monkeypatch):
    ds, ordner, aufrufe = _attrappen(tmp_path, monkeypatch)
    _ablage(ordner, {KEY: _eintrag()})
    ds.aufraeumen(AUFTRAG, [HAENGER], JETZT, {})
    assert _gelesen(ordner)[KEY]["idle_seit"] == JETZT
    assert not _arten(aufrufe, "schliessen")


def test_ac3_working_und_blocked_nie_schliessen(tmp_path, monkeypatch):
    for status in ("working", "blocked"):
        ds, ordner, aufrufe = _attrappen(tmp_path / status, monkeypatch, status=(status, "x"))
        _ablage(ordner, {KEY: _eintrag(idle_seit=JETZT - 120 * MIN)})
        assert ds.aufraeumen(AUFTRAG, [HAENGER], JETZT, {}) is True
        assert not _arten(aufrufe, "schliessen"), status
        eintrag = _gelesen(ordner)[KEY]
        assert "idle_seit" not in eintrag and eintrag["pane"] == "pF"


# --- AC-4: Stoerung behoben -------------------------------------------------

def test_ac4_stoerung_behoben_idle_schliesst_sofort(tmp_path, monkeypatch):
    ds, ordner, aufrufe = _attrappen(tmp_path, monkeypatch)
    _ablage(ordner, {KEY: _eintrag()})
    assert ds.aufraeumen(AUFTRAG, [], JETZT, {}) is True
    komm = _arten(aufrufe, "kommentar")
    assert komm and "Grund: Stoerung behoben" in komm[0][3]
    assert _arten(aufrufe, "schliessen")
    assert KEY not in _gelesen(ordner)


def test_ac4_stoerung_behoben_working_wartet(tmp_path, monkeypatch):
    ds, ordner, aufrufe = _attrappen(tmp_path, monkeypatch, status=("working", "x"))
    _ablage(ordner, {KEY: _eintrag()})
    ds.aufraeumen(AUFTRAG, [], JETZT, {})
    assert not _arten(aufrufe, "schliessen")
    assert _gelesen(ordner)[KEY]["pane"] == "pF"
    # behandeln bereinigt eine noch offene Fragesitzung nicht
    ds.behandeln(AUFTRAG, [], JETZT, {})
    assert _gelesen(ordner)[KEY]["pane"] == "pF"


# --- AC-5: Kommentar scheitert ----------------------------------------------

def test_ac5_kommentar_scheitert_trotzdem_schliessen(tmp_path, monkeypatch):
    ds, ordner, aufrufe = _attrappen(tmp_path, monkeypatch, kommentar=False)
    _ablage(ordner, {KEY: _eintrag(idle_seit=JETZT - 31 * MIN)})
    assert ds.aufraeumen(AUFTRAG, [HAENGER], JETZT, {}) is True
    assert _arten(aufrufe, "schliessen")
    assert "gh kaputt" in json.dumps(_protokoll(ordner), ensure_ascii=False)


def test_ac5_ohne_issue_kein_kommentar(tmp_path, monkeypatch):
    ds, ordner, aufrufe = _attrappen(tmp_path, monkeypatch)
    _ablage(ordner, {KEY: _eintrag(issue="", idle_seit=JETZT - 31 * MIN)})
    ds.aufraeumen(AUFTRAG, [HAENGER], JETZT, {})
    assert not _arten(aufrufe, "kommentar") and _arten(aufrufe, "schliessen")


# --- AC-6: Pane weg / Lesefehler --------------------------------------------

def test_ac6_pane_weg_eintrag_bereinigt(tmp_path, monkeypatch):
    ds, ordner, aufrufe = _attrappen(tmp_path, monkeypatch, status=("weg", ""))
    _ablage(ordner, {KEY: _eintrag(idle_seit=JETZT - 31 * MIN)})
    assert ds.aufraeumen(AUFTRAG, [HAENGER], JETZT, {}) is True
    assert not _arten(aufrufe, "schliessen") and not _arten(aufrufe, "kommentar")
    eintrag = _gelesen(ordner)[KEY]  # Stoerung besteht: Eintrag bleibt, ohne Pane
    assert "pane" not in eintrag
    _ablage(ordner, {KEY: _eintrag()})
    ds.aufraeumen(AUFTRAG, [], JETZT, {})
    assert KEY not in _gelesen(ordner)


def test_ac6_lesefehler_laesst_alles_unveraendert(tmp_path, monkeypatch):
    ds, ordner, aufrufe = _attrappen(tmp_path, monkeypatch, status=None)
    _ablage(ordner, {KEY: _eintrag(idle_seit=JETZT - 31 * MIN)})
    vorher = (ordner / "stoerungen.json").read_text()
    assert ds.aufraeumen(AUFTRAG, [], JETZT, {}) is True
    assert not _arten(aufrufe, "schliessen")
    assert _gelesen(ordner) == json.loads(vorher)


def test_ac6_eintraege_ohne_pane_und_fremde_auftraege_unberuehrt(tmp_path, monkeypatch):
    ds, ordner, aufrufe = _attrappen(tmp_path, monkeypatch)
    fremd = "epic:anderes#1|fehler|x"
    _ablage(ordner, {KEY: {"seit": JETZT}, fremd: _eintrag(idle_seit=JETZT - 99 * MIN)})
    ds.aufraeumen(AUFTRAG, [HAENGER], JETZT, {})
    assert not _arten(aufrufe, "lesen")


# --- AC-7: Fragesitzung belegt keinen Platz ---------------------------------

def test_ac7_fragesitzung_zaehlt_nicht_und_ohne_aktion(tmp_path, monkeypatch):
    import dirigent
    frage = _sitzung(888, "iMac", "pF", agent_status="idle", next="/40-tdd-red #888",
                     wartet="", steht_seit=JETZT - 3600)
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                                 sitzungen=[frage])
    _attrappen(tmp_path, monkeypatch, status=("working", "x"), rechner="iMac")
    gesehen_ist = []
    echt = dirigent.plan

    def plan(soll, ist, *a, **k):
        gesehen_ist.append(ist)
        return echt(soll, ist, *a, **k)
    monkeypatch.setattr(dirigent, "plan", plan)
    from test_dirigent_stoerung_897 import _starts
    aufrufe = _starts(monkeypatch)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    ab = _eintrag()
    _ablage(ordner, {f"{dd.auftrag_list()[0]['schluessel']}|fehler|x": ab})
    dd.run(jetzt=JETZT)
    assert gesehen_ist and all(not i["sitzungen"] for i in gesehen_ist)
    assert [a["label"] for a in aufrufe] == ["#888"]  # Platz frei, Start
    arten = [z["aktion"].get("art") for z in _protokoll(ordner)]
    assert "anstossen" not in arten and "melden_haenger" not in arten


# --- AC-8 / AC-9: ueber run -------------------------------------------------

def _starts_mit_pane(monkeypatch) -> list:
    import herdr_bridge
    aufrufe = []

    def start(prompt, cwd, label, machine, model=None, info=None, track=True):
        aufrufe.append({"label": label, "machine": machine, "info": info})
        if isinstance(info, dict):
            info["pane"], info["workspace"] = "pF", "wF"
        return True, "gestartet"
    monkeypatch.setattr(herdr_bridge, "start_session_remote", start)
    return aufrufe


def test_ac8_nach_schliessen_genau_eine_folgesitzung(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                                 sitzungen=[_haenger()], rechner="Server")
    _ds, _o, aufrufe = _attrappen(tmp_path, monkeypatch)
    starts = _starts_mit_pane(monkeypatch)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    assert len(_fragen(starts)) == 1 and isinstance(_fragen(starts)[0]["info"], dict)
    eintrag = next(iter(_gelesen(ordner).values()))
    assert eintrag["pane"] == "pF" and eintrag["rechner"] == "iMac"
    assert eintrag["issue"] == "henemm-infra#888"
    assert dd.run(jetzt=JETZT + 60) == 0  # idle_seit gesetzt
    assert dd.run(jetzt=JETZT + 60 + 31 * MIN) == 0  # 30 min idle -> zu
    assert len(_arten(aufrufe, "schliessen")) == 1
    # #970: ohne Ergebnis geendet, Stoerung besteht -> genau eine Folgesitzung
    assert len(_fragen(starts)) == 2
    eintrag = next(iter(_gelesen(ordner).values()))
    assert eintrag["pane"] == "pF" and eintrag["anlauf"] == 2
    assert dd.run(jetzt=JETZT + 60 + 40 * MIN) == 0
    assert len(_fragen(starts)) == 2
    assert len(_arten(aufrufe, "schliessen")) == 1


def test_ac9_schliessen_scheitert_exit_1_und_erneut(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                                 sitzungen=[_haenger()], rechner="Server")
    _attrappen(tmp_path, monkeypatch, schliessen=False)
    _starts_mit_pane(monkeypatch)
    dd.auftrag_add("henemm-infra", ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    assert dd.run(jetzt=JETZT + 60) == 0
    assert dd.run(jetzt=JETZT + 60 + 31 * MIN) == 1
    zeilen = [z for z in _protokoll(ordner)
              if z["aktion"].get("art") == "fragesitzung_schliessen"]
    assert zeilen and "zu kaputt" in zeilen[-1]["ergebnis"]
    assert next(iter(_gelesen(ordner).values()))["pane"] == "pF"
    _ds, _o, aufrufe = _attrappen(tmp_path, monkeypatch, schliessen=True)
    assert dd.run(jetzt=JETZT + 60 + 32 * MIN) == 0
    assert _arten(aufrufe, "schliessen")
    assert not _arten(aufrufe, "kommentar")  # Kommentar schon beim ersten Versuch gesendet
