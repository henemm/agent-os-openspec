"""#888: Dirigent begrenzt die Plaetze auf die Rechner, auf denen das Repo laufen darf.

Quelle ist die Projekttabelle PROJEKTE aus henemm-infra/scripts/sitzung-starten.sh
(Format `schluessel|Name|iMac-Ordner|Server-Ordner`). Module werden erst im Testkoerper
importiert: fehlende Funktionen sind Test-FAIL, kein Collection-Fehler.
"""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))

PLAETZE = {"iMac": 5, "Server": 2, "MacBook Pro": 4, "MacBook Air": 0}
TABELLE = """
PROJEKTE=(
  # Kommentar
  "gregor|Gregor|/Users/hem/Developer/gregor_zwanzig|/home/hem/gregor_zwanzig"
  "infra|henemm-infra (nur Server)||/home/hem/henemm-infra"
  "meditationstimer|Meditationstimer (nur Server)||/home/hem/Meditationstimer"
  "healthyhabits|Healthy Habits (iOS, iMac)|/Users/hem/Developer/Meditationstimer/Meditationstimer|"
)
"""


def _d():
    import dirigent
    return dirigent


def test_ac1_nur_server_und_alle_rechner():
    d = _d()
    infra = d.ortsplaetze("henemm-infra", PLAETZE, TABELLE)
    assert infra == {"iMac": 0, "Server": 2, "MacBook Pro": 0, "MacBook Air": 0}
    assert d.ortsplaetze("gregor_zwanzig", PLAETZE, TABELLE) == PLAETZE
    assert PLAETZE["iMac"] == 5  # Eingabe bleibt unveraendert


def test_ac2_schnittmenge_bei_mehreren_eintraegen():
    d = _d()
    assert d.ortsplaetze("Meditationstimer", PLAETZE, TABELLE) == {
        "iMac": 5, "Server": 0, "MacBook Pro": 0, "MacBook Air": 0}


def test_ac3_unbekannt_leer_fehlt_unveraendert():
    d = _d()
    assert d.ortsplaetze("anderes-repo", PLAETZE, TABELLE) == PLAETZE
    assert d.ortsplaetze("henemm-infra", PLAETZE, "") == PLAETZE
    assert d.ortsplaetze("henemm-infra", PLAETZE, None) == PLAETZE


def _auftrag(tmp_path, monkeypatch, repo):
    import hook_utils as hu
    d = _d()
    monkeypatch.setenv("HERDR_WORKSPACE_ID", "wA")
    monkeypatch.setattr(d, "_tabelle_text", lambda: TABELLE)
    assert hu.dirigent_uebernehmen(tmp_path, repo, 881, dict(PLAETZE)) is True
    return d


def test_ac4_runde_begrenzt_auch_gespeicherte_plaetze(tmp_path, monkeypatch):
    # #1049: die Ortsregel steht jetzt in der Rechnerdatei (`ohne_repos`), nicht in der Tabelle
    import json
    import os
    from conftest import BISHERIGE_RECHNER
    cfg = {r: dict(w) for r, w in BISHERIGE_RECHNER.items()}
    cfg["iMac"]["ohne_repos"] = ["henemm-infra"]
    (Path(os.environ["OPENSPEC_DIRIGENT_DIR"]) / "rechner.json").write_text(json.dumps(cfg))
    d = _auftrag(tmp_path, monkeypatch, "henemm/henemm-infra")
    gesehen = {}
    monkeypatch.setattr(d, "_soll", lambda root, epic: [])
    monkeypatch.setattr(d, "_ist", lambda root, dd, soll, jetzt: {})
    monkeypatch.setattr(d, "plan", lambda soll, ist, plaetze, jetzt: gesehen.update(p=plaetze) or [])
    d._runde(tmp_path)
    assert gesehen["p"]["iMac"] == 0 and gesehen["p"]["Server"] == 2


def test_ac6_label_ort_imac_erlaubt_imac():
    d = _d()
    infra = d.ortsplaetze("henemm-infra", PLAETZE, TABELLE)
    ist = {"sitzungen": [], "claims": [], "gestartet": {}, "erreichbar": {}}
    soll = [{"n": 1, "status": "open", "labels": [], "pr_offen": False, "vorgaenger": []},
            {"n": 2, "status": "open", "labels": ["ort:imac"], "pr_offen": False, "vorgaenger": []},
            {"n": 3, "status": "open", "labels": [], "pr_offen": False, "vorgaenger": []}]
    start = {a["issue"]: a["rechner"] for a in d.plan(soll, ist, infra, 1000.0, frei=PLAETZE)
             if a["art"] == "starten"}
    assert start == {1: "Server", 2: "iMac"}  # je Rechner ein Start, 3 wartet
    ohne = d.plan(soll[:1] + soll[2:], ist, infra, 1000.0, frei=PLAETZE)
    assert {a["rechner"] for a in ohne if a["art"] == "starten"} == {"Server"}


def test_ac6_label_ort_imac_startet_nur_auf_imac():
    d = _d()
    infra = d.ortsplaetze("henemm-infra", PLAETZE, TABELLE)
    ist = {"sitzungen": [], "claims": [], "gestartet": {}, "erreichbar": {}}
    soll = [{"n": 1, "status": "open", "labels": ["ort:imac"], "pr_offen": False, "vorgaenger": []},
            {"n": 2, "status": "open", "labels": [], "pr_offen": False, "vorgaenger": []},
            {"n": 3, "status": "open", "labels": ["ort:imac"], "pr_offen": False, "vorgaenger": []}]
    start = {a["issue"]: a["rechner"] for a in d.plan(soll, ist, infra, 1000.0, frei=PLAETZE)
             if a["art"] == "starten"}
    assert start == {1: "iMac", 2: "Server"}  # 3 wartet, landet nicht auf einem MacBook


def test_ac5_befehlstext_nennt_ortsregel():
    text = (REPO_ROOT / "core" / "commands" / "dirigent.md").read_text()
    assert "sitzung-starten.sh" in text and "Ortsregel" in text
    skill = (REPO_ROOT / "skills" / "dirigent" / "SKILL.md").read_text()
    assert "Ortsregel" in skill
