"""#936: Dirigent-Dienst oeffnet keine eigenen Fenster mehr, fertige Auftraege raeumen sich weg.

Spec: docs/specs/fast/dirigent-stand-ohne-fenster-936.md (AC-1 bis AC-6; AC-7 = bestehende
Tests zu #881 bis #922 bleiben gruen).

Vertraege, die diese Tests festlegen (die Spec laesst die Formen offen):
- `stand.json` im Ordner des Dienstes (`dirigent_dienst.ordner()`): Objekt
  {Auftragsschluessel: Eintrag}; Eintrag mit den Feldern
  `vorhaben` (Text), `fertig` (int), `von` (int), `laeuft`, `als_naechstes`,
  `wartet_auf_po` (Issue-Listen, Eintraege `"repo#n"` oder Nummer), `abschluss` (bool),
  `zeitpunkt` (Zeit des Laufs).
- Abmeldung eines erledigten Auftrags: Protokollzeile mit `auftrag` = Schluessel und
  `aktion.art == "abmelden"`.
- Schreibfehler von `stand.json`: Protokollzeile, deren Aktion `stand` nennt und deren
  Ergebnis mit `fehler` beginnt.
- Schliessen alter Bereiche: je Bereich eine Protokollzeile, deren Aktion die ws-ID nennt.

Alles ueber Attrappen: kein echtes herdr/gh, erfundene Repos und Nummern.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import JETZT, _creates, _protokoll, _umgebung  # noqa: E402
from test_dirigent_leiste_922 import SKRIPT, Herdr, _leiste  # noqa: E402

REPO = "repo-alpha"
FELDER = {"vorhaben", "fertig", "von", "laeuft", "als_naechstes", "wartet_auf_po",
          "abschluss", "zeitpunkt"}


def _welt(tmp_path, monkeypatch, status=None, sitzungen=None, plan=None):
    """Dienst mit Attrappen; Abnahme-, Epic- und Abschluss-Lauf ohne Wirkung."""
    import dirigent
    import dirigent_abnahme
    import dirigent_abschluss
    import dirigent_epic
    import dirigent_leiste
    import herdr_bridge
    dd, ordner, log = _umgebung(tmp_path, monkeypatch, status=status or {},
                                sitzungen=sitzungen)
    for var in ("HERDR_WORKSPACE_ID", "HERDR_PANE_ID"):
        monkeypatch.delenv(var, raising=False)
    herdr = Herdr()
    monkeypatch.setattr(dirigent_leiste, "herdr", herdr)
    aufrufe = tmp_path / "leiste.jsonl"
    skript = tmp_path / "unteraufgaben-seitenleiste.sh"
    skript.write_text(SKRIPT.format(python=sys.executable, log=str(aufrufe)))
    skript.chmod(0o755)
    monkeypatch.setattr(dd, "seitenleiste_skript", lambda: skript, raising=False)
    monkeypatch.setattr(dirigent, "plan", lambda *a, **k: [dict(x) for x in plan or []])
    monkeypatch.setattr(herdr_bridge, "start_session_remote", lambda *a, **k: (True, "ok"))
    monkeypatch.setattr(dirigent_abnahme, "lauf", lambda *a, **k: (True, [], set()))
    monkeypatch.setattr(dirigent_epic, "lauf", lambda *a, **k: (True, []))
    monkeypatch.setattr(dirigent_abschluss, "lauf", lambda *a, **k: (True, []))
    return dd, ordner, herdr, aufrufe, log


def _statusabfrage(tabelle: dict):
    """{n: "open" | "closed" | "completed"}; "closed" = nicht geplant (ohne Abnahme erledigt),
    "completed" = geschlossen, aber Abnahme steht aus."""
    def abfrage(repo, n):
        wert = tabelle[int(n)]
        return {"status": "open" if wert == "open" else "closed", "pr_offen": False,
                "labels": [],
                "grund": {"closed": "not_planned", "completed": "completed"}.get(wert)}
    return abfrage


def _stand(ordner: Path) -> dict:
    pfad = ordner / "stand.json"
    assert pfad.is_file(), "stand.json fehlt"
    daten = json.loads(pfad.read_text())
    assert isinstance(daten, dict)
    return daten


def _nr(liste) -> list:
    return [int(str(x).rsplit("#", 1)[-1]) for x in liste]


def _sitzung(n, pane, zustand="arbeitet"):
    return {"issue": n, "rechner": "iMac", "phase": "phase6_implement", "zustand": zustand,
            "seit": JETZT, "pane": pane}


def _epic_soll(teile: dict, pr: "set | None" = None):
    """Epic-Soll ohne Vorgaenger: {n: "open" | "closed"}; `closed` = nicht geplant."""
    def soll(repo, epic):
        return [{"n": n, "status": "closed" if st == "closed" else "open",
                 "grund": "not_planned" if st == "closed" else None,
                 "pr_offen": n in (pr or set()), "labels": [], "vorgaenger": []}
                for n, st in teile.items()]
    return soll


def _keine_bereiche(herdr, aufrufe, log):
    assert herdr.creates() == []
    assert _leiste(aufrufe) == []
    assert _creates(log) == []


# --- AC-1 -------------------------------------------------------------------

def test_ac1_kette_neu_und_laufend_legt_keinen_bereich_an(tmp_path, monkeypatch):
    import dirigent
    dd, ordner, herdr, aufrufe, log = _welt(tmp_path, monkeypatch,
                                            status={888: "open", 889: "open"})
    dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0  # neuer Auftrag
    monkeypatch.setattr(dirigent, "plan", lambda *a, **k: [
        {"art": "starten", "issue": 888, "rechner": "iMac"}])
    assert dd.run(jetzt=JETZT + 60) == 0  # Start: frueher Neuaufbau der Leiste
    monkeypatch.setattr(dd, "ist_sammeln", lambda a, s, j: {
        "sitzungen": [_sitzung(888, "pA")], "claims": [], "erreichbar": {}})
    monkeypatch.setattr(dirigent, "plan", lambda *a, **k: [])
    assert dd.run(jetzt=JETZT + 120) == 0  # laufender Auftrag
    _keine_bereiche(herdr, aufrufe, log)


def test_ac1_epic_legt_keinen_bereich_an(tmp_path, monkeypatch):
    dd, ordner, herdr, aufrufe, log = _welt(tmp_path, monkeypatch, status={50: "open"})
    monkeypatch.setattr(dd, "epic_soll", _epic_soll({51: "open", 52: "open"}))
    dd.auftrag_add(REPO, ["#50"])
    assert dd.run(jetzt=JETZT) == 0
    assert dd.run(jetzt=JETZT + 60) == 0
    _keine_bereiche(herdr, aufrufe, log)


# --- AC-2 -------------------------------------------------------------------

def test_ac2_alte_bereiche_einmal_schliessen_fremde_nie(tmp_path, monkeypatch):
    dd, ordner, herdr, aufrufe, log = _welt(tmp_path, monkeypatch,
                                            status={888: "open", 889: "open"})
    auftrag = dd.auftrag_add(REPO, ["#888", "#889"])
    herdr.bereiche.update({"w1": "Dirigent Kette repo-alpha #888 +1",
                           "w2": "Dirigent Epic repo-beta #5", "w7": "Projekt"})
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / "zustand.json").write_text(json.dumps({"gestartet": {}, "leisten": {
        auftrag["schluessel"]: {"ws": "w1", "pane": "w1-1",
                                "label": "Dirigent Kette repo-alpha #888 +1"},
        "epic:repo-beta#5": {"ws": "w2", "pane": "w2-1", "label": "Dirigent Epic repo-beta #5"},
        "kette:x#1>x#2": {"ws": "w7", "pane": "w7-1", "label": "Projekt"}}}))
    assert dd.run(jetzt=JETZT) == 0
    assert sorted(herdr.closes()) == ["w1", "w2"]
    assert set(herdr.bereiche) == {"w7"}
    zustand = json.loads((ordner / "zustand.json").read_text())
    assert not zustand.get("leisten")
    for ws in ("w1", "w2"):
        zeilen = [z for z in _protokoll(ordner) if ws in json.dumps(z["aktion"])]
        assert len(zeilen) == 1, (ws, zeilen)
    assert not [z for z in _protokoll(ordner) if "w7" in json.dumps(z["aktion"])]
    assert dd.run(jetzt=JETZT + 60) == 0
    assert dd.run(jetzt=JETZT + 120) == 0
    assert sorted(herdr.closes()) == ["w1", "w2"]  # weitere Laeufe schliessen nichts
    assert herdr.creates() == [] and set(herdr.bereiche) == {"w7"}


# --- AC-3 -------------------------------------------------------------------

def test_ac3_stand_je_auftrag_mit_allen_feldern(tmp_path, monkeypatch):
    dd, ordner, _herdr, _aufrufe, _log = _welt(tmp_path, monkeypatch,
                                               status={50: "open", 888: "open", 889: "open"})
    monkeypatch.setattr(dd, "epic_soll", _epic_soll({51: "open"}))
    kette = dd.auftrag_add(REPO, ["#888", "#889"])
    epic = dd.auftrag_add(REPO, ["#50"])
    assert dd.run(jetzt=JETZT) == 0
    stand = _stand(ordner)
    assert set(stand) == {kette["schluessel"], epic["schluessel"]}
    for eintrag in stand.values():
        assert FELDER <= set(eintrag), eintrag
        assert isinstance(eintrag["vorhaben"], str) and eintrag["vorhaben"].strip()
        assert isinstance(eintrag["fertig"], int) and isinstance(eintrag["von"], int)
        for feld in ("laeuft", "als_naechstes", "wartet_auf_po"):
            assert isinstance(eintrag[feld], list)
        assert isinstance(eintrag["abschluss"], bool)
        assert eintrag["zeitpunkt"] == JETZT
    assert not list(ordner.glob(".stand.json*"))  # atomar: keine Reste
    assert dd.run(jetzt=JETZT + 60) == 0
    assert all(e["zeitpunkt"] == JETZT + 60 for e in _stand(ordner).values())


def test_ac3_schreibfehler_nur_protokoll(tmp_path, monkeypatch):
    dd, ordner, _herdr, _aufrufe, _log = _welt(tmp_path, monkeypatch,
                                               status={888: "open", 889: "open"})
    dd.auftrag_add(REPO, ["#888", "#889"])
    (ordner / "stand.json").mkdir(parents=True)  # Ziel nicht ersetzbar
    (ordner / "stand.json" / "x").write_text("")
    assert dd.run(jetzt=JETZT) == 0
    zeilen = [z for z in _protokoll(ordner)
              if "stand" in json.dumps(z["aktion"]) and str(z["ergebnis"]).startswith("fehler")]
    assert zeilen
    assert (ordner / "wartet.json").is_file()  # Lauf lief zu Ende


# --- AC-4 -------------------------------------------------------------------

def test_ac4_epic_zaehlung_laeuft_naechstes_wartet(tmp_path, monkeypatch):
    sitzungen = [_sitzung(52, "pA"), _sitzung(55, "pB", zustand="wartet_auf_dich")]
    plan = [{"art": "melden_wartet", "issue": 55, "rechner": "iMac", "pane": "pB"}]
    dd, ordner, _herdr, _aufrufe, _log = _welt(tmp_path, monkeypatch, status={50: "open"},
                                               sitzungen=sitzungen, plan=plan)
    monkeypatch.setattr(dd, "epic_soll", _epic_soll(
        {51: "closed", 52: "open", 53: "open", 56: "open", 54: "open", 55: "open"}, pr={56}))
    epic = dd.auftrag_add(REPO, ["#50"])
    dd.run(jetzt=JETZT)
    e = _stand(ordner)[epic["schluessel"]]
    assert (e["fertig"], e["von"]) == (1, 6)
    assert sorted(_nr(e["laeuft"])) == [52, 55]
    assert _nr(e["als_naechstes"]) == [53, 54]  # Plan-Reihenfolge, ohne PR-offen/Sitzung
    assert _nr(e["wartet_auf_po"]) == [55]
    assert e["abschluss"] is False


def test_ac4_kette_fertig_nur_mit_abnahme(tmp_path, monkeypatch):
    tabelle = {888: "open", 889: "open", 890: "open"}
    dd, ordner, _herdr, _aufrufe, _log = _welt(tmp_path, monkeypatch, status=tabelle)
    monkeypatch.setattr(dd, "issue_status", _statusabfrage(tabelle))
    kette = dd.auftrag_add(REPO, ["#888", "#889", "#890"])
    assert dd.run(jetzt=JETZT) == 0
    e = _stand(ordner)[kette["schluessel"]]
    assert (e["fertig"], e["von"]) == (0, 3)
    assert _nr(e["als_naechstes"]) == [888] and _nr(e["laeuft"]) == []
    tabelle[888] = "completed"  # geschlossen, Abnahme steht aus: nicht fertig
    tabelle[889] = "closed"  # nicht geplant: erledigt
    dd.run(jetzt=JETZT + 60)
    e = _stand(ordner)[kette["schluessel"]]
    assert (e["fertig"], e["von"]) == (1, 3)


def test_ac4_kette_laufende_sitzung(tmp_path, monkeypatch):
    tabelle = {888: "open", 889: "open", 890: "open"}
    dd, ordner, _herdr, _aufrufe, _log = _welt(tmp_path, monkeypatch, status=tabelle,
                                               sitzungen=[_sitzung(889, "pA")])
    monkeypatch.setattr(dd, "issue_status", _statusabfrage(tabelle))
    kette = dd.auftrag_add(REPO, ["#888", "#889", "#890"])
    assert dd.run(jetzt=JETZT) == 0
    tabelle[888] = "closed"
    assert dd.run(jetzt=JETZT + 60) == 0
    e = _stand(ordner)[kette["schluessel"]]
    assert (e["fertig"], e["von"]) == (1, 3)
    assert _nr(e["laeuft"]) == [889]
    assert _nr(e["als_naechstes"]) == []  # 890 wartet auf 889
    assert _nr(e["wartet_auf_po"]) == []


# --- AC-5 -------------------------------------------------------------------

def _abmeldungen(ordner: Path, schluessel: str) -> list:
    return [z for z in _protokoll(ordner)
            if z.get("auftrag") == schluessel and z["aktion"].get("art") == "abmelden"]


def test_ac5_kette_meldet_sich_ab_wenn_alle_glieder_erledigt(tmp_path, monkeypatch):
    tabelle = {888: "open", 889: "open", 1: "open"}
    dd, ordner, _herdr, _aufrufe, _log = _welt(tmp_path, monkeypatch, status=tabelle)
    monkeypatch.setattr(dd, "issue_status", _statusabfrage(tabelle))
    kette = dd.auftrag_add(REPO, ["#888", "#889"])
    andere = dd.auftrag_add("repo-beta", ["#1", "#2"])
    tabelle[2] = "open"
    assert dd.run(jetzt=JETZT) == 0
    tabelle[888] = "closed"
    assert dd.run(jetzt=JETZT + 30) == 0  # noch nicht fertig: bleibt mit Stand
    assert kette["schluessel"] in {a["schluessel"] for a in dd.auftrag_list()}
    assert _stand(ordner)[kette["schluessel"]]["fertig"] == 1
    assert _abmeldungen(ordner, kette["schluessel"]) == []
    tabelle[889] = "closed"
    assert dd.run(jetzt=JETZT + 60) == 0
    assert [a["schluessel"] for a in dd.auftrag_list()] == [andere["schluessel"]]
    assert set(_stand(ordner)) == {andere["schluessel"]}
    assert len(_abmeldungen(ordner, kette["schluessel"])) == 1
    assert dd.run(jetzt=JETZT + 120) == 0
    assert len(_abmeldungen(ordner, kette["schluessel"])) == 1


def test_ac5_epic_erst_nach_epic_zu_und_ohne_abschluss(tmp_path, monkeypatch):
    import dirigent_abschluss
    tabelle = {50: "open"}
    offen = {"abschluss": False}
    dd, ordner, _herdr, _aufrufe, _log = _welt(tmp_path, monkeypatch, status=tabelle)
    monkeypatch.setattr(dd, "issue_status", _statusabfrage(tabelle))
    monkeypatch.setattr(dirigent_abschluss, "offen", lambda key: offen["abschluss"])
    monkeypatch.setattr(dd, "epic_soll", _epic_soll({51: "closed", 52: "closed"}))
    epic = dd.auftrag_add(REPO, ["#50"])
    key = epic["schluessel"]

    def da() -> bool:
        return key in {a["schluessel"] for a in dd.auftrag_list()}

    dd.run(jetzt=JETZT)  # alle Teile erledigt, Epic offen: bleibt
    assert da() and key in _stand(ordner)
    assert (_stand(ordner)[key]["fertig"], _stand(ordner)[key]["von"]) == (2, 2)
    tabelle[50] = "closed"
    offen["abschluss"] = True  # Abschluss-Sitzung (#919) offen: bleibt
    dd.run(jetzt=JETZT + 60)
    assert da() and _stand(ordner)[key]["abschluss"] is True
    assert _abmeldungen(ordner, key) == []
    offen["abschluss"] = False
    dd.run(jetzt=JETZT + 120)
    assert not da()
    assert key not in _stand(ordner)
    assert len(_abmeldungen(ordner, key)) == 1


# --- AC-6 -------------------------------------------------------------------

def test_ac6_ausfall_laesst_stand_stehen_und_meldet_nicht_ab(tmp_path, monkeypatch):
    tabelle = {888: "open", 889: "open"}
    dd, ordner, _herdr, _aufrufe, _log = _welt(tmp_path, monkeypatch, status=tabelle)
    monkeypatch.setattr(dd, "issue_status", _statusabfrage(tabelle))
    kette = dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    vorher = _stand(ordner)[kette["schluessel"]]
    tabelle.update({888: "closed", 889: "closed"})  # Soll waere fertig ...

    def kaputt(*a, **k):
        raise RuntimeError("Ist nicht erreichbar")
    monkeypatch.setattr(dd, "ist_sammeln", kaputt)  # ... aber Ist scheitert
    assert dd.run(jetzt=JETZT + 60) == 1
    assert _stand(ordner)[kette["schluessel"]] == vorher
    assert kette["schluessel"] in {a["schluessel"] for a in dd.auftrag_list()}
    assert _abmeldungen(ordner, kette["schluessel"]) == []

    def soll_kaputt(repo, n):
        raise RuntimeError("gh nicht erreichbar")
    monkeypatch.setattr(dd, "issue_status", soll_kaputt)
    assert dd.run(jetzt=JETZT + 120) == 1
    assert _stand(ordner)[kette["schluessel"]] == vorher
    assert kette["schluessel"] in {a["schluessel"] for a in dd.auftrag_list()}
