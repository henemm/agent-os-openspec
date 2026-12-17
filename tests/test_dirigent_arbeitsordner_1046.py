"""#1046: Dirigent erkennt Sitzungen in anderen Arbeitsordnern.

Spec: docs/specs/fast/fix-1046-arbeitsordner.md (AC-1 bis AC-6).

Vertraege, die diese Tests festlegen:
- `dirigent_rechner.ordner_zuordnung(cfg) -> {rechner: {ordnername: issue_repo}}` aus dem
  optionalen Eintrag `"arbeitsordner": {issue_repo: [ordnername, ...]}` je Rechner.
- `lage_uebersicht.collect_sessions` laedt die Zuordnung selbst (`dirigent_rechner.laden`) und
  setzt bei Sitzungen aus eingetragenen Ordnern `repo` auf das Issue-Repo (je Rechner).
- `dirigent_dienst.ist_sammeln` setzt `arbeitsordner`, wenn alle eigenen Repos des Epics
  bei irgendeinem Rechner einen Eintrag haben.
- `dirigent_po._steht`: kein Stillstand, wenn `arbeitsordner`, keine Sitzung und alle offenen,
  nicht zurueckgestellten, eigenen Teile registriert (`claims`).

Alles mit erfundenen Daten; kein echtes herdr, kein echtes gh, rechner.json per monkeypatch.
"""

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_epic_916 import JETZT, MIN  # noqa: E402

ISSUE_REPO = "aufgaben-repo"
ORDNER = "bau-ordner"
ANDERES_REPO = "zweites-repo"
PLAETZE = {"iMac": 5, "Server": 2, "MacBook Pro": 4, "MacBook Air": 0}


def _cfg(**eintraege):
    """Rechner-Konfiguration; `eintraege` = Rechnername -> Wert von `arbeitsordner`."""
    cfg = {"iMac": {"plaetze": 5, "ssh": "imac", "mobil": False},
           "Server": {"plaetze": 2, "ssh": None, "mobil": False}}
    for rechner, wert in eintraege.items():
        cfg.setdefault(rechner, {"plaetze": 1, "ssh": None, "mobil": False})
        cfg[rechner] = dict(cfg[rechner], arbeitsordner=wert)
    return cfg


def _agent(cwd, tokens=None, title=None, pane="p1", status="working"):
    a = {"agent_status": status, "pane_id": pane, "cwd": cwd, "tokens": tokens or {}}
    if title is not None:
        a["title"] = title
    return a


@pytest.fixture(autouse=True)
def _plugin_ordner(tmp_path, monkeypatch):
    """#1046 AC-7: nie die echte Plugin-Datei des Rechners lesen."""
    ordner = tmp_path / "plugin-dirigent"
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(ordner))
    return ordner


def _welt(monkeypatch, je_rechner, cfg):
    """herdr-Attrappe: `je_rechner` = Rechnername -> Agentenliste; rechner.json = `cfg`."""
    import dirigent_rechner
    import lage_uebersicht as lu
    weitere = [r for r in je_rechner if r != lu.LOCAL_MACHINE]
    monkeypatch.setattr(lu, "_binary", lambda: "herdr")
    monkeypatch.setattr(lu, "_machines", lambda: list(weitere))

    def agents(binary, machine):
        name = machine or lu.LOCAL_MACHINE
        text = json.dumps({"result": {"agents": je_rechner.get(name, [])}})
        return lu.parse_agents(text, name)

    monkeypatch.setattr(lu, "_herdr_agents", agents)
    monkeypatch.setattr(lu, "_github_info", lambda numbers, cwd: ({}, set()))
    if cfg is not None:
        monkeypatch.setattr(dirigent_rechner, "laden", lambda pfad=None: cfg)
    monkeypatch.setattr(dirigent_rechner, "bekannte_holen", lambda: set(je_rechner) | {"Server"})
    monkeypatch.delenv("HERDR_PANE_ID", raising=False)


def _wt(ordner=ORDNER, name="x"):
    return f"~/{ordner}/.claude/worktrees/{name}"


def _sammeln(repo=ISSUE_REPO):
    import lage_uebersicht as lu
    alle: list = []
    sitzungen, _ = lu.collect_sessions(repo, alle=alle)
    return sitzungen, alle


# --- AC-1: Sitzung im eingetragenen Ordner zaehlt fuer das Issue-Repo ----------------

def test_ac1_ordner_zuordnung_aus_rechner_cfg():
    import dirigent_rechner
    cfg = _cfg(Server={ISSUE_REPO: [ORDNER]})
    z = dirigent_rechner.ordner_zuordnung(cfg)
    assert z["Server"] == {ORDNER: ISSUE_REPO}
    assert not z.get("iMac")


def test_ac1_sitzung_mit_token_zaehlt_fuer_issue_repo(monkeypatch):
    _welt(monkeypatch, {"Server": [_agent(_wt(), tokens={"issue": "88"})]},
          _cfg(Server={ISSUE_REPO: [ORDNER]}))
    sitzungen, alle = _sammeln()
    assert len(sitzungen) == 1
    assert sitzungen[0]["repo"] == ISSUE_REPO
    assert str(sitzungen[0]["issue"]) == "88"
    assert alle[0]["repo"] == ISSUE_REPO  # auch in `alle`


def test_ac1_sitzung_mit_ersatznummer_zaehlt(monkeypatch):
    _welt(monkeypatch, {"Server": [_agent(_wt(name="issue-88"))]},
          _cfg(Server={ISSUE_REPO: [ORDNER]}))
    sitzungen, _ = _sammeln()
    assert [s["issue_ersatz"] for s in sitzungen] == [88]
    assert sitzungen[0]["repo"] == ISSUE_REPO


def test_ac1_sitzung_auf_anderem_rechner_mit_eintrag(monkeypatch):
    _welt(monkeypatch, {"Server": [], "iMac": [_agent(_wt(), tokens={"issue": "88"})]},
          _cfg(iMac={ISSUE_REPO: [ORDNER]}))
    sitzungen, _ = _sammeln()
    assert [(s["machine"], s["repo"]) for s in sitzungen] == [("iMac", ISSUE_REPO)]


def test_ac1_ist_blockiert_doppelstart(tmp_path, monkeypatch):
    import dirigent
    _welt(monkeypatch, {"Server": [_agent(_wt(name="issue-88"))]},
          _cfg(Server={ISSUE_REPO: [ORDNER]}))
    soll = [{"n": 88, "status": "open", "labels": [], "pr_offen": False, "vorgaenger": []}]
    d = {"repo": ISSUE_REPO, "plaetze": dict(PLAETZE),
         "gestartet_um": {"88": {"rechner": "Server", "ts": JETZT - 10 * MIN}}}
    ist = dirigent._ist(tmp_path, d, soll, JETZT)
    starts = [a["issue"] for a in dirigent.plan(soll, ist, PLAETZE, JETZT) if a["art"] == "starten"]
    assert 88 not in starts


def test_ac1_dienst_ist_sammeln_sieht_sitzung(tmp_path, monkeypatch):
    import dirigent_dienst as dd
    _welt(monkeypatch, {"Server": [_agent(_wt(), tokens={"issue": "88"})]},
          _cfg(Server={ISSUE_REPO: [ORDNER]}))
    monkeypatch.setattr(dd, "repo_ordner", lambda repo: str(tmp_path))
    soll = [{"n": 88, "status": "open", "labels": [], "repo": ISSUE_REPO}]
    ist = dd.ist_sammeln({"repo": ISSUE_REPO}, soll, JETZT)
    assert [s["issue"] for s in ist["sitzungen"]] == [88]


# --- AC-2: Eintrag gilt nur fuer seinen Rechner ------------------------------------

def test_ac2_gleiche_sitzung_nur_auf_rechner_mit_eintrag(monkeypatch):
    agent = _agent(_wt(), tokens={"issue": "88"})
    _welt(monkeypatch, {"Server": [agent], "iMac": [dict(agent, pane_id="p2")]},
          _cfg(Server={ISSUE_REPO: [ORDNER]}))
    sitzungen, alle = _sammeln()
    assert [s["machine"] for s in sitzungen] == ["Server"]
    imac = [a for a in alle if a["machine"] == "iMac"]
    assert imac and imac[0]["repo"] == ORDNER


def test_ac2_eintrag_anderer_rechner_ordnet_nicht_zu(monkeypatch):
    _welt(monkeypatch, {"Server": [_agent(_wt(), tokens={"issue": "88"})]},
          _cfg(iMac={ISSUE_REPO: [ORDNER]}))
    sitzungen, _ = _sammeln()
    assert sitzungen == []


# --- AC-3: alle Teile registriert -> kein Stillstand ---------------------------------

def _teil(n, status="open", labels=(), **extra):
    return dict({"n": n, "status": status, "labels": list(labels), "repo": ISSUE_REPO}, **extra)


def test_ac3_alle_registriert_kein_stillstand():
    import dirigent_po
    soll = [_teil(5), _teil(6), _teil(7, labels=["status:deferred"]), _teil(4, status="closed")]
    ist = {"sitzungen": [], "gestartet": {}, "claims": [5, 6], "arbeitsordner": True}
    assert dirigent_po._steht(soll, ist, []) is False


def test_ac3_fremde_teile_zaehlen_nicht():
    import dirigent_po
    soll = [_teil(5), dict(_teil(9), repo=ANDERES_REPO, fremd=True)]
    ist = {"sitzungen": [], "gestartet": {}, "claims": [5], "arbeitsordner": True}
    assert dirigent_po._steht(soll, ist, []) is False


def test_ac3_ist_sammeln_meldet_arbeitsordner(tmp_path, monkeypatch):
    import dirigent_dienst as dd
    _welt(monkeypatch, {"Server": []}, _cfg(iMac={ISSUE_REPO: [ORDNER]}))
    monkeypatch.setattr(dd, "repo_ordner", lambda repo: str(tmp_path))
    soll = [_teil(5), dict(_teil(9), repo=ANDERES_REPO, fremd=True)]
    ist = dd.ist_sammeln({"repo": ISSUE_REPO}, soll, JETZT)
    assert ist["arbeitsordner"] is True


# --- AC-4: ein Teil nicht registriert -> Stillstand wie bisher -----------------------

def test_ac4_ein_teil_nicht_registriert_steht():
    import dirigent_po
    soll = [_teil(5), _teil(6)]
    ist = {"sitzungen": [], "gestartet": {}, "claims": [5], "arbeitsordner": True}
    assert dirigent_po._steht(soll, ist, []) is True


def test_ac4_registrierter_zurueckgestellter_teil_zaehlt_nicht():
    # Nur Zurueckgestelltes offen ist seit #1044 nie Stillstand; hier ein weiterer offener Teil.
    import dirigent_po
    soll = [_teil(7, labels=["status:deferred"]), _teil(8)]
    ist = {"sitzungen": [], "gestartet": {}, "claims": [7], "arbeitsordner": True}
    assert dirigent_po._steht(soll, ist, []) is True


def test_ac4_ist_sammeln_ohne_eintrag_fuer_eigenes_repo(tmp_path, monkeypatch):
    import dirigent_dienst as dd
    _welt(monkeypatch, {"Server": []}, _cfg(iMac={ISSUE_REPO: [ORDNER]}))
    monkeypatch.setattr(dd, "repo_ordner", lambda repo: str(tmp_path))
    soll = [_teil(5), dict(_teil(9), repo=ANDERES_REPO)]
    ist = dd.ist_sammeln({"repo": ISSUE_REPO}, soll, JETZT)
    assert not ist.get("arbeitsordner")


# --- AC-5: ohne oder mit kaputtem Eintrag unveraendert -------------------------------

def test_ac5_ohne_eintrag_keine_zuordnung(monkeypatch):
    _welt(monkeypatch, {"Server": [_agent(_wt(), tokens={"issue": "88"}),
                                   _agent(_wt(ISSUE_REPO), tokens={"issue": "89"}, pane="p2")]},
          _cfg())
    sitzungen, alle = _sammeln()
    assert [str(s["issue"]) for s in sitzungen] == ["89"]
    assert alle[0]["repo"] == ORDNER


def test_ac5_ohne_eintrag_stillstand_wie_bisher():
    import dirigent_po
    soll = [_teil(5)]
    ist = {"sitzungen": [], "gestartet": {}, "claims": [5]}
    assert dirigent_po._steht(soll, ist, []) is True


def test_ac5_falsche_typen_werden_ignoriert():
    import dirigent_rechner
    cfg = _cfg(Server=[ORDNER], iMac={ISSUE_REPO: ORDNER},
               **{"MacBook Pro": {ISSUE_REPO: [1, None, ORDNER], ANDERES_REPO: "kaputt"}})
    cfg["MacBook Air"] = "kein dict"
    z = dirigent_rechner.ordner_zuordnung(cfg)
    assert not z.get("Server")
    assert not z.get("iMac")
    assert z["MacBook Pro"] == {ORDNER: ISSUE_REPO}


def test_ac5_kaputter_eintrag_bricht_nicht_ab(monkeypatch):
    _welt(monkeypatch, {"Server": [_agent(_wt(ISSUE_REPO), tokens={"issue": "89"})]},
          _cfg(Server="kaputt"))
    sitzungen, _ = _sammeln()
    assert [str(s["issue"]) for s in sitzungen] == ["89"]


# --- AC-6: Ordnername unter zwei Repos -> keine Zuordnung ----------------------------

def test_ac6_doppelter_ordnername_wird_weggelassen():
    import dirigent_rechner
    cfg = _cfg(Server={ISSUE_REPO: [ORDNER, "eigener-ordner"], ANDERES_REPO: [ORDNER]})
    z = dirigent_rechner.ordner_zuordnung(cfg)
    assert z["Server"] == {"eigener-ordner": ISSUE_REPO}


def test_ac6_doppelter_ordner_ordnet_keinem_repo_zu(monkeypatch):
    _welt(monkeypatch, {"Server": [_agent(_wt(), tokens={"issue": "88"})]},
          _cfg(Server={ISSUE_REPO: [ORDNER], ANDERES_REPO: [ORDNER]}))
    assert _sammeln(ISSUE_REPO)[0] == []
    assert _sammeln(ANDERES_REPO)[0] == []


# --- AC-7: arbeitsordner aus der Plugin-Datei ----------------------------------------

def _plugin_datei(ordner, inhalt):
    ordner.mkdir(parents=True, exist_ok=True)
    pfad = ordner / "rechner.json"
    pfad.write_text(inhalt if isinstance(inhalt, str) else json.dumps(inhalt), encoding="utf-8")
    return pfad


def test_ac7_plugin_datei_wirkt_ohne_henemm_infra(tmp_path, monkeypatch, _plugin_ordner):
    import dirigent_rechner
    leer = tmp_path / "home"
    leer.mkdir()
    monkeypatch.setenv("HOME", str(leer))
    _plugin_datei(_plugin_ordner, {"Server": {"arbeitsordner": {ISSUE_REPO: [ORDNER]}}})
    _welt(monkeypatch, {"Server": [_agent(_wt(), tokens={"issue": "88"})]}, None)
    assert dirigent_rechner.arbeitsordner_zuordnung() == {"Server": {ORDNER: ISSUE_REPO}}
    sitzungen, _ = _sammeln()
    assert [s["repo"] for s in sitzungen] == [ISSUE_REPO]
    # #1049: Datei nur mit arbeitsordner, ohne henemm-infra -> nur der eigene Rechner, 1 Platz
    assert dirigent_rechner.plaetze(dirigent_rechner.laden()) == \
        {dirigent_rechner.systemname(): 1}


def test_ac7_plugin_datei_gilt_allein_plaetze_aus_laden(tmp_path, monkeypatch, _plugin_ordner):
    import dirigent_dienst as dd
    import dirigent_rechner
    _plugin_datei(_plugin_ordner, {"Server": {"plaetze": 9}})  # ohne arbeitsordner
    _welt(monkeypatch, {"Server": [_agent(_wt(), tokens={"issue": "88"})]},
          _cfg(Server={ISSUE_REPO: [ORDNER]}))
    monkeypatch.setattr(dd, "repo_ordner", lambda repo: str(tmp_path))
    assert dirigent_rechner.arbeitsordner_zuordnung() == {}
    assert _sammeln()[0] == []
    ist = dd.ist_sammeln({"repo": ISSUE_REPO}, [_teil(88)], JETZT)
    assert not ist["arbeitsordner"]
    assert ist["plaetze"]["Server"] == 2


def test_ac7_plugin_datei_setzt_arbeitsordner_im_dienst(tmp_path, monkeypatch, _plugin_ordner):
    import dirigent_dienst as dd
    _plugin_datei(_plugin_ordner, {"iMac": {"arbeitsordner": {ISSUE_REPO: [ORDNER]}}})
    _welt(monkeypatch, {"Server": [], "iMac": []}, _cfg())
    monkeypatch.setattr(dd, "repo_ordner", lambda repo: str(tmp_path))
    ist = dd.ist_sammeln({"repo": ISSUE_REPO}, [_teil(5)], JETZT)
    assert ist["arbeitsordner"] is True
    assert ist["plaetze"]["iMac"] == 5


def test_ac7_ohne_plugin_datei_rueckfall(monkeypatch):
    import dirigent_rechner
    _welt(monkeypatch, {"Server": []}, _cfg(Server={ISSUE_REPO: [ORDNER]}))
    assert dirigent_rechner.arbeitsordner_zuordnung() == {"Server": {ORDNER: ISSUE_REPO}}


@pytest.mark.parametrize("inhalt", ["{kaputt", "[1, 2]", ""])
def test_ac7_kaputte_plugin_datei_rueckfall(monkeypatch, _plugin_ordner, inhalt):
    import dirigent_rechner
    _plugin_datei(_plugin_ordner, inhalt)
    _welt(monkeypatch, {"Server": [_agent(_wt(), tokens={"issue": "88"})]},
          _cfg(Server={ISSUE_REPO: [ORDNER]}))
    assert dirigent_rechner.arbeitsordner_zuordnung() == {"Server": {ORDNER: ISSUE_REPO}}
    assert [s["repo"] for s in _sammeln()[0]] == [ISSUE_REPO]


# --- F002: nur offene, nicht zurueckgestellte Teile bestimmen die eigenen Repos --------

def test_f002_geschlossener_oder_zurueckgestellter_teil_ohne_eintrag(tmp_path, monkeypatch):
    import dirigent_dienst as dd
    _welt(monkeypatch, {"Server": []}, _cfg(Server={ISSUE_REPO: [ORDNER]}))
    monkeypatch.setattr(dd, "repo_ordner", lambda repo: str(tmp_path))
    soll = [_teil(5), dict(_teil(6, status="closed"), repo=ANDERES_REPO),
            dict(_teil(7, labels=["status:deferred"]), repo=ANDERES_REPO)]
    ist = dd.ist_sammeln({"repo": ISSUE_REPO}, soll, JETZT)
    assert ist["arbeitsordner"] is True
