"""Vorschlag für das nächste Ticket folgt der Backlog-Reihenfolge (#1266, AC-7).

Spec: docs/specs/fast/backlog-reihenfolge-1266.md, Abschnitt 8. Kein Netz.

Vertrag, den dieser Test festlegt:
- `next_suggestion._reihenfolge_datei(gh, root, deadline) -> str | None` liefert den Text von
  `backlog-reihenfolge.json` (privates Daten-Repo, Zweig `backlog-reihenfolge`) oder None, wenn sie fehlt.
  Sie ist die injizierbare Datenquelle (hier per monkeypatch ersetzt, wie `_gh_json`). Wirft sie, ist der
  Text kein JSON-Objekt oder ohne Einträge des eigenen Repos: Verhalten wie bisher, kein Fehler.
- `fetch` nimmt die Reihenfolge in die Rohdaten auf (Cache-fähig, JSON), die Teile der einsortierten Epics des
  eigenen Repos holt es über `_gh_json(gh, "issues/<E>/sub_issues?per_page=100", ...)` (höchstens 10 Epics).
- `choose`: Stufe Epic-Geschwister nimmt das erste freie Unter-Issue in GitHub-Reihenfolge (nicht mehr
  Meilenstein/Priorität). Direkt danach die Stufe `source == "reihenfolge"`: nur Einsortiertes des eigenen Repos
  (Einträge "repo#nr", Repo = letzter Teil von `repository_url` der erledigten Aufgabe), erst die Epics in Folge
  mit je ihrem ersten freien Teil, dann „Ohne Epic“ in Folge; mit Spur nur Issues dieser Spur.
  Begründung: "steht im Backlog oben: <Titel>".
"""
import json
import shutil
import sys
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parents[1] / "core" / "hooks"
sys.path.insert(0, str(HOOKS))

URL = "https://api.github.com/repos/henemm/shop"
DONE = 5


def gi(n, titel, *labels, state="open", offen=None):
    i = {"number": n, "title": titel, "state": state, "labels": [{"name": x} for x in labels],
         "milestone": None, "body": "", "repository_url": URL}
    if offen is not None:
        i["sub_issues_summary"] = {"total": offen + 1, "completed": 1}
    return i


OFFEN = [gi(10, "Hoch wichtig", "priority:high"), gi(11, "Unten einsortiert", "priority:low", "spur:zahlung"),
         gi(12, "Oben einsortiert", "priority:low"), gi(20, "Bezahlen", "epic", offen=2),
         gi(21, "Teil eins"), gi(22, "Teil zwei", "priority:low")]
TEILE_20 = [gi(23, "Teil null", state="closed"), gi(21, "Teil eins"), gi(22, "Teil zwei", "priority:low")]


def antworten(done=DONE, parent=None, geschwister=None):
    a = {f"issues/{done}": gi(done, "Fertig", state="closed"), "issues?state=open&per_page=100": OFFEN,
         "milestones?state=open": [], "pulls?state=open&per_page=100": [], "issues/20/sub_issues?per_page=100": TEILE_20}
    if parent is not None:
        a[f"issues/{done}/parent"] = parent
        a[f"issues/{parent['number']}/sub_issues?per_page=100"] = geschwister
    return a


def datei(epics=(), ohne=()):
    return json.dumps({"version": 1, "epics": list(epics), "ohneEpic": list(ohne)})


def wirft(*_a, **_k):
    raise RuntimeError("Daten-Repo nicht erreichbar")


VORHER = (10, "priority", "wichtigste offene Aufgabe: Hoch wichtig")
FAELLE = {
    # Datei vorhanden: oberstes freies Einsortiertes, auch vor höherer Priorität (#10); fremdes Repo zählt nicht
    "ohne_epic_vor_prioritaet": (datei(ohne=["lager#10", "shop#12", "shop#11"]), [], None,
                                 (12, "reihenfolge", "steht im Backlog oben: Oben einsortiert")),
    "geschlossen_ignoriert": (datei(ohne=["shop#99", "shop#11", "shop#12"]), [], None,
                              (11, "reihenfolge", "steht im Backlog oben: Unten einsortiert")),
    # Epics zuerst, je Epic das erste freie Teil (#23 zu, #21 belegt)
    "epic_erstes_freies_teil": (datei(epics=["shop#20"], ohne=["shop#12"]), [21], None,
                                (22, "reihenfolge", "steht im Backlog oben: Teil zwei")),
    # mit Spur nur Issues dieser Spur
    "spur": (datei(ohne=["shop#12", "shop#11"]), [], "zahlung",
             (11, "reihenfolge", "steht im Backlog oben: Unten einsortiert")),
    # ohne nutzbare Datei: wie bisher
    "datei_fehlt": (None, [], None, VORHER),
    "unlesbar": ("{kaputt", [], None, VORHER),
    "kein_objekt": ("[]", [], None, VORHER),
    "leer": (datei(), [], None, VORHER),
    "nur_fremdes_repo": (datei(epics=["lager#20"], ohne=["lager#12"]), [], None, VORHER),
    "lesen_wirft": (wirft, [], None, VORHER),
}


GESCHWISTER = [gi(23, "Teil null", state="closed"), gi(21, "Teil eins"), gi(24, "Erst dieser", "priority:low"),
               gi(22, "Teil zwei", "priority:high")]
# Given #21 erledigt, Eltern #20 mit Teilen [#23 zu, #21, #24 niedrig, #22 hoch] / Then #24 (Unter-Issue-Reihenfolge,
# nicht Priorität), und Epic-Geschwister gehen der Backlog-Reihenfolge vor
FAELLE["epic_geschwister_nach_reihenfolge"] = (datei(ohne=["shop#12"]), [], None,
                                               (24, "epic", "gleiche Sammelaufgabe: Erst dieser"))
ANTWORTEN = {"epic_geschwister_nach_reihenfolge": {"done": 21, "parent": gi(20, "Bezahlen", "epic", offen=2),
                                                   "geschwister": GESCHWISTER}}


@pytest.mark.parametrize("fall", list(FAELLE))
def test_oberstes_zuerst(monkeypatch, tmp_path, fall):  # AC-7
    import next_suggestion as ns
    quelle, claimed, spur, (n, source, reason) = FAELLE[fall]
    art = ANTWORTEN.get(fall, {})
    a, done = antworten(**art), art.get("done", DONE)

    def gh_json(_gh, path, _root, _deadline):
        if path in a:
            return a[path]
        raise ns._NotFound(path)

    monkeypatch.setattr(shutil, "which", lambda name: "gh")
    monkeypatch.setattr(ns, "_gh_json", gh_json)
    monkeypatch.setattr(ns, "_reihenfolge_datei", quelle if callable(quelle) else (lambda *_a, **_k: quelle))
    raw = ns.fetch(tmp_path, done, timeout_s=5)
    assert raw is not None, fall
    erg = ns.choose(json.loads(json.dumps(raw)), done, claimed, spur=spur)  # über den Cache: nur JSON
    assert erg is not None, fall
    assert (erg["n"], erg["source"], erg["reason"]) == (n, source, reason), fall


def test_ohne_epic_mit_eltern_uebersprungen():  # F-1: inzwischen einem Epic zugeordnet
    import next_suggestion as ns
    zugeordnet = {**gi(12, "Oben einsortiert"), "parent_issue_url": URL + "/issues/20"}
    raw = {"done": gi(DONE, "Fertig", state="closed"), "parent": None, "sub_issues": [],
           "issues": [zugeordnet, gi(11, "Unten einsortiert")], "milestones": [], "pulls": [],
           "reihenfolge": {"epics": [], "ohneEpic": [12, 11], "teile": {}}}
    erg = ns.choose(raw, DONE, [])
    assert (erg["n"], erg["source"]) == (11, "reihenfolge"), erg


def test_geschlossene_epics_zaehlen_nicht_zum_limit(monkeypatch, tmp_path):  # F-2a
    import next_suggestion as ns
    zu = [f"shop#{100 + k}" for k in range(10)]  # zehn geschlossene Epics vorne
    abgefragt = []

    def gh_json(_gh, path, _root, _deadline):
        abgefragt.append(path)
        return TEILE_20 if path == "issues/20/sub_issues?per_page=100" else []

    monkeypatch.setattr(ns, "_gh_json", gh_json)
    monkeypatch.setattr(ns, "_reihenfolge_datei", lambda *_a, **_k: datei(epics=zu + ["shop#20"]))
    reihe = ns._fetch_reihenfolge("gh", tmp_path, 1e18, gi(DONE, "Fertig", state="closed"), OFFEN)
    assert reihe["epics"] == [20] and "20" in reihe["teile"], reihe
    assert abgefragt == ["issues/20/sub_issues?per_page=100"], abgefragt
