"""#958: Wartende Teile eines Auftrags stehen im Stand des Auftrags (Epic #894, Nacharbeit #936).

Spec: docs/specs/fast/dirigent-stand-wartet-po-958.md (AC-1 bis AC-5).
Alles ueber Attrappen, erfundene Repos und Nummern.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import JETZT, _protokoll  # noqa: E402
from test_dirigent_stand_936 import (REPO, _epic_soll, _nr, _sitzung, _stand,  # noqa: E402
                                     _welt)


def _po(monkeypatch, modul, issue, grund):
    """Attrappe: Abnahme-/Epic-Lauf meldet `issue` als wartend auf den PO; #970: der Fall
    wartet erst nach der Schlussfrage an den PO (`erschoepft` in `stoerungen.json`)."""
    import dirigent_abnahme
    import dirigent_dienst
    import dirigent_epic
    repo, _, n = issue.rpartition("#")
    pfad = dirigent_dienst.ordner() / "stoerungen.json"
    ablage = json.loads(pfad.read_text()) if pfad.exists() else {}
    ablage[f"po:{repo}|{grund}|{n}"] = {"seit": JETZT, "geschlossen": JETZT, "anlauf": 3,
                                        "erschoepft": JETZT}
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps(ablage))
    eintrag = [{"issue": issue, "rechner": None, "grund": grund}]
    if modul == "abnahme":
        monkeypatch.setattr(dirigent_abnahme, "lauf",
                            lambda *a, **k: (True, list(eintrag), set()))
    else:
        monkeypatch.setattr(dirigent_epic, "lauf", lambda *a, **k: (True, list(eintrag)))


def _epic(tmp_path, monkeypatch, **welt):
    dd, ordner, _herdr, _aufrufe, _log = _welt(tmp_path, monkeypatch, status={50: "open"},
                                               **welt)
    monkeypatch.setattr(dd, "epic_soll", _epic_soll({51: "open", 52: "open"}))
    return dd, ordner, dd.auftrag_add(REPO, ["#50"])


def test_ac1_abnahme_po_teil_steht_einmal_beim_epic(tmp_path, monkeypatch):
    dd, ordner, epic = _epic(tmp_path, monkeypatch)
    _po(monkeypatch, "abnahme", f"{REPO}#51", "abnahme_po")
    assert dd.run(jetzt=JETZT) == 0
    assert _stand(ordner)[epic["schluessel"]]["wartet_auf_po"] == [f"{REPO}#51"]


def test_ac1_sitzung_und_abnahme_po_zusammen_einmal(tmp_path, monkeypatch):
    plan = [{"art": "melden_wartet", "issue": 51, "rechner": "iMac", "pane": "pB"}]
    dd, ordner, epic = _epic(tmp_path, monkeypatch, plan=plan,
                             sitzungen=[_sitzung(51, "pB", zustand="wartet_auf_dich")])
    _po(monkeypatch, "abnahme", f"{REPO}#52", "abnahme_po")
    assert dd.run(jetzt=JETZT) == 0
    assert sorted(_nr(_stand(ordner)[epic["schluessel"]]["wartet_auf_po"])) == [51, 52]
    _po(monkeypatch, "abnahme", f"{REPO}#51", "abnahme_po")  # gleiches Issue doppelt
    assert dd.run(jetzt=JETZT + 60) == 0
    assert _nr(_stand(ordner)[epic["schluessel"]]["wartet_auf_po"]) == [51]


def test_ac1_kette_teil_wartet(tmp_path, monkeypatch):
    dd, ordner, *_ = _welt(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    kette = dd.auftrag_add(REPO, ["#888", "#889"])
    _po(monkeypatch, "abnahme", f"{REPO}#889", "abnahme_po")
    assert dd.run(jetzt=JETZT) == 0
    assert _nr(_stand(ordner)[kette["schluessel"]]["wartet_auf_po"]) == [889]


def test_ac2_epic_po_steht_beim_epic_auftrag(tmp_path, monkeypatch):
    dd, ordner, epic = _epic(tmp_path, monkeypatch)
    _po(monkeypatch, "epic", f"{REPO}#50", "epic_po")
    assert dd.run(jetzt=JETZT) == 0
    assert _stand(ordner)[epic["schluessel"]]["wartet_auf_po"] == [f"{REPO}#50"]


def test_ac3_fremdes_issue_steht_in_keinem_auftrag(tmp_path, monkeypatch):
    dd, ordner, epic = _epic(tmp_path, monkeypatch)
    _po(monkeypatch, "abnahme", f"{REPO}#999", "abnahme_po")
    assert dd.run(jetzt=JETZT) == 0
    assert _stand(ordner)[epic["schluessel"]]["wartet_auf_po"] == []
    assert json.loads((ordner / "wartet.json").read_text())  # die Warteliste kennt es


def test_ac4_wartet_json_einmal_je_lauf_vollstaendig(tmp_path, monkeypatch):
    dd, ordner, _epic_auftrag = _epic(tmp_path, monkeypatch)
    _po(monkeypatch, "abnahme", f"{REPO}#51", "abnahme_po")
    schreibungen = []
    orig = dd._schreiben

    def merken(name, daten):
        schreibungen.append((name, json.loads(json.dumps(daten))))
        orig(name, daten)
    monkeypatch.setattr(dd, "_schreiben", merken)
    assert dd.run(jetzt=JETZT) == 0
    wartet = [d for n, d in schreibungen if n == "wartet.json"]
    assert len(wartet) == 1 and [w["issue"] for w in wartet[0]] == [f"{REPO}#51"]


def test_ac4_soll_ist_ausfall_laesst_wartet_json_stehen(tmp_path, monkeypatch):
    dd, ordner, epic = _epic(tmp_path, monkeypatch)
    _po(monkeypatch, "abnahme", f"{REPO}#51", "abnahme_po")
    assert dd.run(jetzt=JETZT) == 0
    vorher = (ordner / "wartet.json").read_text()
    stand_vorher = _stand(ordner)[epic["schluessel"]]["wartet_auf_po"]

    def kaputt(*a, **k):
        raise RuntimeError("gh")
    monkeypatch.setattr(dd, "epic_soll", kaputt)
    _po(monkeypatch, "abnahme", f"{REPO}#52", "abnahme_po")
    assert dd.run(jetzt=JETZT + 60) == 1
    assert (ordner / "wartet.json").read_text() == vorher
    assert _stand(ordner)[epic["schluessel"]]["wartet_auf_po"] == stand_vorher


def test_ac5_werfender_abnahme_schritt_stand_wird_geschrieben(tmp_path, monkeypatch):
    import dirigent_abnahme
    dd, ordner, epic = _epic(tmp_path, monkeypatch)

    def kaputt(*a, **k):
        raise RuntimeError("boom")
    monkeypatch.setattr(dirigent_abnahme, "lauf", kaputt)
    assert dd.run(jetzt=JETZT) == 1
    assert epic["schluessel"] in _stand(ordner)
    assert any(z["aktion"].get("art") == "abnahme" for z in _protokoll(ordner))


def test_ac5_erledigter_auftrag_bleibt_abgemeldet(tmp_path, monkeypatch):
    from test_dirigent_stand_936 import _statusabfrage
    tabelle = {888: "open", 889: "open"}
    dd, ordner, *_ = _welt(tmp_path, monkeypatch, status=tabelle)
    monkeypatch.setattr(dd, "issue_status", _statusabfrage(tabelle))
    kette = dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    assert kette["schluessel"] in _stand(ordner)
    tabelle.update({888: "closed", 889: "closed"})
    _po(monkeypatch, "abnahme", f"{REPO}#888", "abnahme_po")  # stale Meldung stoert nicht
    assert dd.run(jetzt=JETZT + 60) == 0
    assert kette["schluessel"] not in _stand(ordner)
    assert dd.auftrag_list() == []
