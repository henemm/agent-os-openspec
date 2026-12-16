"""#913: Dirigent-Dienst stoesst eine stehende Sitzung mit naechstem Schritt einmal selbst an.

Spec: docs/specs/fast/dirigent-anstossen-913.md (AC-1 bis AC-8).

Vertraege, die diese Tests festlegen:
- Sitzung im Ist: `agent_status`, `next`, `wartet`, `steht_seit` (aus `dirigent._seit`).
- `plan` liefert `anstossen` mit `befehl`, `pane`, `rechner`; `ist["angestossen"]` ist
  `{"<rechner>|<pane>": {"next", "ts"}}`.
- `herdr_bridge.prompt_pane(pane, text, machine=None) -> (ok, grund)`, wirft nie.
- `zustand.json` des Dienstes fuehrt `angestossen`.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import JETZT, _aufrufe, _herdr, _protokoll, _umgebung  # noqa: E402
from test_dirigent_stoerung_897 import _fragen, _sitzungen, _starts  # noqa: E402

BEFEHL = "/40-tdd-red #5"


def _steht(n=5, rechner="iMac", pane="p1", **extra):
    """Stehende Sitzung (idle, next mit /), Phase seit 10 min, steht seit 6 min."""
    return dict({"issue": n, "rechner": rechner, "phase": "phase5_tdd_red", "pane": pane,
                 "zustand": "arbeitet", "seit": JETZT - 600, "agent_status": "idle",
                 "next": BEFEHL, "wartet": "", "steht_seit": JETZT - 360}, **extra)


def _plan(sitzungen, angestossen=None, jetzt=JETZT):
    import dirigent
    ist = {"sitzungen": sitzungen, "claims": [], "erreichbar": {}}
    if angestossen is not None:
        ist["angestossen"] = angestossen
    soll = [{"n": 5, "status": "open"}]
    return dirigent.plan(soll, ist, {"iMac": 0}, jetzt)


def _arten(aktionen, art):
    return [a for a in aktionen if a.get("art") == art]


# --- AC-1 / AC-2 / AC-3: plan -------------------------------------------------

def test_ac1_stehend_seit_5_min_wird_angestossen():
    aktionen = _plan([_steht()])
    anst = _arten(aktionen, "anstossen")
    assert len(anst) == 1, aktionen
    assert anst[0]["befehl"] == BEFEHL
    assert anst[0]["pane"] == "p1" and anst[0]["rechner"] == "iMac" and anst[0]["issue"] == 5


def test_ac1_done_gilt_als_stehend():
    assert len(_arten(_plan([_steht(agent_status="done")]), "anstossen")) == 1


def test_ac2_unter_5_min_kein_anstoss():
    assert not _arten(_plan([_steht(steht_seit=JETZT - 120)]), "anstossen")
    assert not _arten(_plan([_steht(steht_seit=None)]), "anstossen")


def test_ac3_wartend_blocked_oder_ohne_befehl_nie():
    faelle = [_steht(wartet="CI läuft"),
              _steht(agent_status="blocked", zustand="wartet_auf_dich"),
              _steht(next="approved"), _steht(next=""), _steht(next=None),
              _steht(agent_status="working")]
    for s in faelle:
        assert not _arten(_plan([s]), "anstossen"), s


# --- AC-4 / AC-5: genau einmal, dann Haenger ----------------------------------

def test_ac4_nach_anstoss_unter_5_min_nicht_erneut():
    aktionen = _plan([_steht()], {"iMac|p1": {"next": BEFEHL, "ts": JETZT - 60}})
    assert not _arten(aktionen, "anstossen"), aktionen


def test_ac4_anderes_next_wird_neu_angestossen():
    aktionen = _plan([_steht(next="/50-implement #5")],
                     {"iMac|p1": {"next": BEFEHL, "ts": JETZT - 60}})
    assert len(_arten(aktionen, "anstossen")) == 1


def test_ac5_nach_5_min_seit_anstoss_haenger():
    aktionen = _plan([_steht()], {"iMac|p1": {"next": BEFEHL, "ts": JETZT - 301}})
    assert not _arten(aktionen, "anstossen"), aktionen
    assert len(_arten(aktionen, "melden_haenger")) == 1, aktionen


# --- AC-3 (Ist): _ist und _seit ----------------------------------------------

def _ist(tmp_path, monkeypatch, roh, jetzt):
    import dirigent
    import lage_uebersicht as lu
    monkeypatch.delenv("HERDR_PANE_ID", raising=False)
    monkeypatch.setattr(lu, "collect_sessions", lambda repo, **kw: (list(roh), []))
    d = {"repo": "agent-os-openspec", "plaetze": {"iMac": 1}, "gestartet_um": {}}
    return dirigent._ist(tmp_path, d, [], jetzt)["sitzungen"][0]


def test_ist_reicht_status_next_wartet_und_steht_seit(tmp_path, monkeypatch):
    roh = {"issue": "5", "machine": "iMac", "status": "idle", "phase": "5/8 TDD RED",
           "pane": "p1", "next": BEFEHL, "wartet": ""}
    s = _ist(tmp_path, monkeypatch, [roh], JETZT)
    assert s["agent_status"] == "idle" and s["next"] == BEFEHL and s["wartet"] == ""
    assert s["steht_seit"] == JETZT
    s = _ist(tmp_path, monkeypatch, [roh], JETZT + 400)
    assert s["steht_seit"] == JETZT
    s = _ist(tmp_path, monkeypatch, [dict(roh, next="/50-implement #5")], JETZT + 500)
    assert s["steht_seit"] == JETZT + 500
    s = _ist(tmp_path, monkeypatch, [dict(roh, status="working")], JETZT + 600)
    assert s["steht_seit"] is None


# --- AC-6: Ausfuehrung im Dienst ------------------------------------------------

def _prompts(monkeypatch, scheitern=False) -> list:
    import herdr_bridge
    aufrufe = []

    def prompt(pane, text, machine=None):
        aufrufe.append({"pane": pane, "text": text, "machine": machine})
        return (False, "herdr kaputt") if scheitern else (True, "gesendet")
    monkeypatch.setattr(herdr_bridge, "prompt_pane", prompt)
    return aufrufe


def _zustand(ordner) -> dict:
    pfad = ordner / "zustand.json"
    return json.loads(pfad.read_text()) if pfad.exists() else {}


def _dienst(tmp_path, monkeypatch, sitzungen, rechner="iMac"):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={5: "open", 6: "open"},
                                 sitzungen=sitzungen, rechner=rechner)
    dd.auftrag_add("henemm-infra", ["#5", "#6"])
    return dd, ordner


def test_ac6_ac4_ac5_ac7_dienst_stoesst_einmal_an(tmp_path, monkeypatch):
    dd, ordner = _dienst(tmp_path, monkeypatch, [_steht()])
    prompts, starts = _prompts(monkeypatch), _starts(monkeypatch)
    assert dd.run(jetzt=JETZT) == 0
    assert prompts == [{"pane": "p1", "text": BEFEHL, "machine": None}]
    eintrag = _zustand(ordner)["angestossen"]["iMac|p1"]
    assert eintrag == {"next": BEFEHL, "ts": JETZT}
    zeilen = [z for z in _protokoll(ordner) if z["aktion"].get("art") == "anstossen"]
    assert len(zeilen) == 1 and zeilen[0]["ergebnis"] == "ok"
    assert not _fragen(starts)  # AC-7: anstossen ist klar
    # AC-4: naechster Lauf < 5 min -> kein zweiter Anstoss
    assert dd.run(jetzt=JETZT + 60) == 0
    assert len(prompts) == 1
    # AC-5: >= 5 min nach dem Anstoss -> Haenger an die Fragesitzung, kein zweiter Anstoss
    assert dd.run(jetzt=JETZT + 400) == 0
    assert len(prompts) == 1
    assert len(_fragen(starts)) == 1


def test_ac6_fremder_rechner_mit_machine(tmp_path, monkeypatch):
    dd, _ordner = _dienst(tmp_path, monkeypatch, [_steht(rechner="MacBook Pro", pane="m1")])
    prompts = _prompts(monkeypatch)
    _starts(monkeypatch)
    assert dd.run(jetzt=JETZT) == 0
    assert prompts == [{"pane": "m1", "text": BEFEHL, "machine": "MacBook Pro"}]


def test_ac6_fehler_protokolliert_ohne_vermerk_und_wiederholt(tmp_path, monkeypatch):
    dd, ordner = _dienst(tmp_path, monkeypatch, [_steht()])
    prompts = _prompts(monkeypatch, scheitern=True)
    _starts(monkeypatch)
    assert dd.run(jetzt=JETZT) == 1
    assert "iMac|p1" not in (_zustand(ordner).get("angestossen") or {})
    zeilen = [z for z in _protokoll(ordner) if z["aktion"].get("art") == "anstossen"]
    assert zeilen and "herdr kaputt" in zeilen[-1]["ergebnis"]
    assert dd.run(jetzt=JETZT + 120) == 1
    assert len(prompts) == 2


def test_ac6_vermerk_verfaellt_wenn_sitzung_weiterlaeuft(tmp_path, monkeypatch):
    dd, ordner = _dienst(tmp_path, monkeypatch, [_steht()])
    _prompts(monkeypatch)
    _starts(monkeypatch)
    assert dd.run(jetzt=JETZT) == 0
    assert "iMac|p1" in _zustand(ordner)["angestossen"]
    _sitzungen(monkeypatch, dd, [_steht(agent_status="working", steht_seit=None)])
    assert dd.run(jetzt=JETZT + 60) == 0
    assert "iMac|p1" not in (_zustand(ordner).get("angestossen") or {})


def test_ac6_prompt_pane_argv_und_wirft_nie(tmp_path, monkeypatch):
    import herdr_bridge
    log = _herdr(tmp_path, monkeypatch)
    ok, _grund = herdr_bridge.prompt_pane("m1", BEFEHL, "MacBook Pro")
    assert ok is True
    assert ["--machine", "MacBook Pro", "agent", "prompt", "m1", BEFEHL] in _aufrufe(log)
    ok, _grund = herdr_bridge.prompt_pane("p1", BEFEHL)
    assert ok is True and ["agent", "prompt", "p1", BEFEHL] in _aufrufe(log)
    monkeypatch.setenv("HERDR_BIN_PATH", str(tmp_path / "fehlt"))
    ok, grund = herdr_bridge.prompt_pane("p1", BEFEHL)
    assert ok is False and grund


# --- AC-7 ---------------------------------------------------------------------

def test_ac7_anstossen_ist_klare_art():
    import dirigent_stoerung
    assert "anstossen" in dirigent_stoerung.KLARE_ARTEN
    assert not dirigent_stoerung.ist_unklar({"art": "anstossen", "issue": 5})


# --- AC-8: Token und parse_agents ----------------------------------------------

def _data(**fields):
    return dict({"name": "x-913", "workflow_type": "feature", "current_phase": "phase6_implement",
                 "phase_transitions": [], "phase_log": [], "issue_number": "913"}, **fields)


def test_ac8_build_report_setzt_wartet():
    import herdr_bridge
    assert "wartet" in herdr_bridge.TOKEN_NAMES
    rep = herdr_bridge.build_report(_data(waiting_on="CI läuft"))
    assert rep["tokens"]["wartet"] == "CI läuft"
    rep = herdr_bridge.build_report(_data())
    assert rep["tokens"]["wartet"] == ""


def test_ac8_parse_agents_gibt_next_und_wartet_weiter():
    import lage_uebersicht as lu
    text = json.dumps({"result": {"agents": [
        {"agent_status": "idle", "pane_id": "p1", "cwd": "/x/agent-os-openspec",
         "tokens": {"issue": "5", "next": BEFEHL, "wartet": "CI"}},
        {"agent_status": "working", "pane_id": "p2", "cwd": "/x/agent-os-openspec",
         "tokens": {"issue": "6"}}]}})
    a, b = lu.parse_agents(text, "iMac")
    assert a["next"] == BEFEHL and a["wartet"] == "CI"
    assert b["next"] == "" and b["wartet"] == ""
