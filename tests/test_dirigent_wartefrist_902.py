"""#902: Dirigent respektiert geplantes Warten mit Frist (`waiting "…" --bis <ISO-Zeit>`).

Spec: docs/specs/fast/dirigent-wartefrist-902.md (AC-1 bis AC-9).

Vertraege, die diese Tests festlegen:
- `workflow.cmd_waiting(["<worauf>", "--bis", "<ISO>"])` (aktiver Workflow) speichert
  `waiting_until = {"fuer": <Wartegrund>, "bis": <ISO mit Zeitzone>}`; ungueltig/vergangen:
  `SystemExit(1)`, State unveraendert. `--clear` und `waiting` ohne `--bis` entfernen es.
- herdr-Token `wartet_bis` (in `TOKEN_NAMES`): die ISO-Zeit aus `waiting_until["bis"]`,
  leer ohne Frist oder wenn `fuer != waiting_on`.
- `lage_uebersicht.parse_agents` und `dirigent._ist` reichen `wartet_bis` als String durch.
- `dirigent.plan`: Sitzungsfeld `wartet_bis` (ISO-String), Ist-Feld `geweckt`
  (`{"<rechner>|<pane>": {"bis", "ts"}}`). Arten `melden_geplant` (issue, rechner, pane, bis;
  keine Minuten) und `wecken` (issue, rechner, pane, bis).
- Dienst: `wecken` sendet WECKSATZ per `herdr_bridge.prompt_pane`, vermerkt
  `zustand.json["geweckt"]["<rechner>|<pane>"] = {"bis", "ts"}`.
- `dirigent_stoerung.KLARE_ARTEN` enthaelt beide Arten; `dirigent_wiederholung.schluessel`
  zaehlt `wecken` wie `anstossen`, `melden_geplant` nie.
- `workflow.END_STATE_RULE` (Fusszeilen-Hinweis) nennt `--bis <ISO-Zeit>`.

Schon gruen (Regressionsschutz, AC-7): `test_ac7_*`.
"""

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import JETZT, _protokoll, _umgebung  # noqa: E402
from test_dirigent_stoerung_897 import _fragen, _starts  # noqa: E402

WECKSATZ = ("Die Wartefrist ist abgelaufen. Prüfe den Wartepunkt, hebe den Wartevermerk auf "
            "und setze die Arbeit fort.")
GRUND = "Außenprüfung MTA-STS"
NAME = "wf-902"


def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


BIS_ZUKUNFT = _iso(JETZT + 6 * 3600)
BIS_VORBEI = _iso(JETZT - 60)


def _wartend(bis=BIS_ZUKUNFT, n=5, rechner="iMac", pane="p1", **extra):
    """Sitzung, die bewusst wartet; unveraendert seit 2 h (weit ueber doppelter Schwelle)."""
    return dict({"issue": n, "rechner": rechner, "phase": "phase5_tdd_red", "pane": pane,
                 "zustand": "arbeitet", "seit": JETZT - 7200, "agent_status": "idle",
                 "next": "", "wartet": GRUND, "wartet_bis": bis, "steht_seit": None}, **extra)


def _plan(sitzungen, geweckt=None, jetzt=JETZT, soll=None):
    import dirigent
    ist = {"sitzungen": sitzungen, "claims": [], "erreichbar": {}}
    if geweckt is not None:
        ist["geweckt"] = geweckt
    soll = soll or [{"n": 5, "status": "open"}]
    return dirigent.plan(soll, ist, {"iMac": 0}, jetzt)


def _arten(aktionen, art):
    return [a for a in aktionen if a.get("art") == art]


def _sitzungsarten(aktionen):
    return [a.get("art") for a in aktionen if a.get("art") != "starten"]


# --- AC-1: cmd_waiting --bis ----------------------------------------------------

@pytest.fixture
def proj(tmp_path, monkeypatch):
    """tmp-Projekt mit State; herdr still gelegt (Muster wie test_state_write_lock_859)."""
    import hook_utils
    import workflow as wf
    root = tmp_path / "proj"
    (root / ".claude" / "workflows").mkdir(parents=True)
    monkeypatch.setattr(wf, "find_project_root", lambda: root)
    monkeypatch.setattr(wf, "_herdr", lambda *a, **k: None)
    monkeypatch.setattr(wf, "_active_name_quiet", lambda: None)
    monkeypatch.setattr(hook_utils, "get_active_workflow_name", lambda: NAME)
    monkeypatch.delenv("OPENSPEC_ACTIVE_WORKFLOW", raising=False)
    path = root / ".claude" / "workflows" / f"{NAME}.json"
    path.write_text(json.dumps({"name": NAME, "current_phase": "phase6_implement",
                                "last_updated": "2026-12-09T10:00:00"}, indent=2))
    # aktiver Workflow ohne Ref: Form `waiting "<worauf>" --bis <ISO>` wie im Fusszeilen-Hinweis
    monkeypatch.setattr(wf, "_read_active", lambda: (_disk(path), NAME))
    return path


def _disk(path):
    return json.loads(path.read_text())


def _waiting(args):
    import workflow as wf
    wf.cmd_waiting(args)


def test_ac1_waiting_bis_speichert_frist_mit_zeitzone(proj):
    bis = (datetime.now(timezone.utc) + timedelta(days=1)).replace(microsecond=0).isoformat()
    _waiting(["x", "--bis", bis])
    data = _disk(proj)
    assert data.get("waiting_on") == "x"
    frist = data.get("waiting_until")
    assert isinstance(frist, dict) and frist.get("fuer") == "x", data
    gespeichert = datetime.fromisoformat(frist["bis"])
    assert gespeichert.tzinfo is not None
    assert gespeichert == datetime.fromisoformat(bis)


def test_ac1_zeit_ohne_zone_gilt_als_ortszeit(proj):
    lokal = (datetime.now() + timedelta(days=1)).replace(microsecond=0, second=0)
    _waiting(["x", "--bis", lokal.strftime("%Y-%m-%dT%H:%M")])
    frist = _disk(proj).get("waiting_until") or {}
    gespeichert = datetime.fromisoformat(frist["bis"])
    assert gespeichert.tzinfo is not None
    assert gespeichert.timestamp() == lokal.astimezone().timestamp()


@pytest.mark.parametrize("bis", ["morgen früh", "2026-13-45T99:00",
                                 "2020-01-01T07:10:00+01:00"])
def test_ac1_ungueltige_oder_vergangene_zeit_exit1_state_unveraendert(proj, bis, monkeypatch):
    import workflow as wf
    refs, echt = [], wf._status_target

    def ziel(ref):  # `--bis` darf nicht als Workflow-Ref gelten (sonst Exit 1 aus falschem Grund)
        refs.append(ref)
        return echt(ref)
    monkeypatch.setattr(wf, "_status_target", ziel)
    vorher = proj.read_text()
    with pytest.raises(SystemExit) as exc:
        _waiting(["x", "--bis", bis])
    assert exc.value.code == 1
    assert proj.read_text() == vorher
    assert "--bis" not in refs and bis not in refs, refs


# --- AC-2: Frist verfaellt --------------------------------------------------------

def test_ac2_clear_und_waiting_ohne_bis_entfernen_frist(proj):
    bis = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    _waiting(["x", "--bis", bis])
    assert "waiting_until" in _disk(proj)
    _waiting(["y"])
    assert _disk(proj).get("waiting_on") == "y"
    assert "waiting_until" not in _disk(proj)
    _waiting(["x", "--bis", bis])
    _waiting(["--clear"])
    assert "waiting_on" not in _disk(proj) and "waiting_until" not in _disk(proj)


def _data(**fields):
    return dict({"name": "x-902", "workflow_type": "feature", "current_phase": "phase6_implement",
                 "phase_transitions": [], "phase_log": [], "issue_number": "902"}, **fields)


def test_ac2_build_report_token_wartet_bis():
    import herdr_bridge
    assert "wartet_bis" in herdr_bridge.TOKEN_NAMES
    frist = {"fuer": GRUND, "bis": BIS_ZUKUNFT}
    rep = herdr_bridge.build_report(_data(waiting_on=GRUND, waiting_until=frist))
    assert rep["tokens"]["wartet_bis"] == BIS_ZUKUNFT
    # anderer Wartegrund (Phasenwechsel, Handoff, Abgleich) -> Frist gilt nicht
    rep = herdr_bridge.build_report(_data(waiting_on="CI läuft", waiting_until=frist))
    assert rep["tokens"]["wartet_bis"] == ""
    rep = herdr_bridge.build_report(_data(waiting_until=frist))
    assert rep["tokens"]["wartet_bis"] == ""
    rep = herdr_bridge.build_report(_data(waiting_on=GRUND))
    assert rep["tokens"]["wartet_bis"] == ""


def test_ac2_parse_agents_gibt_wartet_bis_weiter():
    import lage_uebersicht as lu
    text = json.dumps({"result": {"agents": [
        {"agent_status": "idle", "pane_id": "p1", "cwd": "/x/agent-os-openspec",
         "tokens": {"issue": "5", "wartet": GRUND, "wartet_bis": BIS_ZUKUNFT}},
        {"agent_status": "working", "pane_id": "p2", "cwd": "/x/agent-os-openspec",
         "tokens": {"issue": "6"}}]}})
    a, b = lu.parse_agents(text, "iMac")
    assert a["wartet_bis"] == BIS_ZUKUNFT
    assert b["wartet_bis"] == ""


def test_ac2_ist_reicht_wartet_bis_durch(tmp_path, monkeypatch):
    import dirigent
    import lage_uebersicht as lu
    monkeypatch.delenv("HERDR_PANE_ID", raising=False)
    roh = [{"issue": "5", "machine": "iMac", "status": "idle", "phase": "5/8 TDD RED",
            "pane": "p1", "next": "", "wartet": GRUND, "wartet_bis": BIS_ZUKUNFT},
           {"issue": "6", "machine": "iMac", "status": "working", "phase": "5/8 TDD RED",
            "pane": "p2", "next": "", "wartet": ""}]
    monkeypatch.setattr(lu, "collect_sessions", lambda repo, **k: (list(roh), []))  # #969
    d = {"repo": "agent-os-openspec", "plaetze": {"iMac": 1}, "gestartet_um": {}}
    a, b = dirigent._ist(tmp_path, d, [], JETZT)["sitzungen"]
    assert a["wartet_bis"] == BIS_ZUKUNFT
    assert b["wartet_bis"] == ""


# --- AC-3: vor der Frist nur melden_geplant --------------------------------------

def test_ac3_vor_der_frist_nur_melden_geplant_stabil():
    erst = _plan([_wartend()])
    assert _sitzungsarten(erst) == ["melden_geplant"], erst
    a = _arten(erst, "melden_geplant")[0]
    assert a["issue"] == 5 and a["rechner"] == "iMac" and a["pane"] == "p1"
    assert a["bis"] == BIS_ZUKUNFT
    assert "minuten" not in a
    zweit = _plan([_wartend()], jetzt=JETZT + 1200)
    assert zweit == erst


def test_ac3_vor_der_frist_auch_working_und_done_geplant():
    for status in ("working", "done"):
        aktionen = _plan([_wartend(agent_status=status)])
        assert _sitzungsarten(aktionen) == ["melden_geplant"], (status, aktionen)


def test_ac3_blocked_und_geschlossen_bleiben():
    blocked = _plan([_wartend(agent_status="blocked", zustand="wartet_auf_dich")])
    assert _sitzungsarten(blocked) == ["melden_wartet"], blocked
    zu = _plan([_wartend()], soll=[{"n": 5, "status": "closed"}])
    assert _sitzungsarten(zu) == ["schliessen"], zu


# --- AC-4 / AC-5: wecken und danach Haenger ----------------------------------------

def test_ac4_frist_abgelaufen_steht_einmal_wecken():
    for status in ("idle", "done"):
        aktionen = _plan([_wartend(bis=BIS_VORBEI, agent_status=status)])
        assert _sitzungsarten(aktionen) == ["wecken"], (status, aktionen)
        w = _arten(aktionen, "wecken")[0]
        assert w["issue"] == 5 and w["rechner"] == "iMac" and w["pane"] == "p1"
        assert w["bis"] == BIS_VORBEI


def test_ac4_geweckt_unter_5_min_kein_zweites_wecken():
    aktionen = _plan([_wartend(bis=BIS_VORBEI)],
                     {"iMac|p1": {"bis": BIS_VORBEI, "ts": JETZT - 60}})
    assert not _arten(aktionen, "wecken"), aktionen
    assert not _arten(aktionen, "melden_haenger"), aktionen
    assert not _arten(aktionen, "melden_steht"), aktionen


def test_ac4_neue_frist_wird_neu_geweckt():
    alt = _iso(JETZT - 86400)
    aktionen = _plan([_wartend(bis=BIS_VORBEI)], {"iMac|p1": {"bis": alt, "ts": JETZT - 600}})
    assert _sitzungsarten(aktionen) == ["wecken"], aktionen


def test_ac5_geweckt_seit_5_min_haenger_ohne_zweites_wecken():
    # seit kurz unveraendert: die alte Schwelle allein meldet hier nichts
    bis = _iso(JETZT - 600)
    aktionen = _plan([_wartend(bis=bis, seit=JETZT - 120)],
                     {"iMac|p1": {"bis": bis, "ts": JETZT - 301}})
    assert not _arten(aktionen, "wecken"), aktionen
    assert len(_arten(aktionen, "melden_haenger")) == 1, aktionen


# --- AC-6: Frist abgelaufen, Sitzung arbeitet ------------------------------------

def test_ac6_arbeitet_nach_frist_schwelle_ab_fristablauf():
    # phase5_tdd_red: Schwelle 20 min; Sitzung unveraendert seit 2 h
    kurz = _plan([_wartend(bis=_iso(JETZT - 5 * 60), agent_status="working")])
    assert _sitzungsarten(kurz) == [], kurz
    lang = _plan([_wartend(bis=_iso(JETZT - 21 * 60), agent_status="working")])
    assert _sitzungsarten(lang) == ["melden_steht"], lang
    assert _arten(lang, "melden_steht")[0]["minuten"] == 21
    # #967: arbeitende Sitzung erst nach der Obergrenze (180 min) als Haenger
    sehr_lang = _plan([_wartend(bis=_iso(JETZT - 41 * 60), agent_status="working")])
    assert _sitzungsarten(sehr_lang) == ["melden_steht"], sehr_lang
    ueber = _plan([_wartend(bis=_iso(JETZT - 181 * 60), agent_status="working",
                            seit=JETZT - 200 * 60)])
    assert _sitzungsarten(ueber) == ["melden_haenger"], ueber


# --- AC-7: ohne Frist wie bisher (Regressionsschutz, schon gruen) -----------------

def _ohne(**extra):
    s = _wartend(**extra)
    s.pop("wartet_bis")
    return s


def test_ac7_ohne_wartet_bis_wie_bisher():
    assert _sitzungsarten(_plan([_ohne()])) == ["melden_haenger"]
    assert _sitzungsarten(_plan([_ohne(seit=JETZT - 25 * 60)])) == ["melden_steht"]
    assert _sitzungsarten(_plan([_ohne(seit=JETZT - 60)])) == []


@pytest.mark.parametrize("wert", ["", None, "morgen früh", "2026-13-45T99:00", 42])
def test_ac7_unlesbare_frist_wie_bisher(wert):
    aktionen = _plan([_wartend(bis=wert)])
    assert _sitzungsarten(aktionen) == ["melden_haenger"], aktionen


# --- AC-4 (Dienst): Ausfuehrung von wecken -----------------------------------------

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


def test_ac4_ac5_ac8_dienst_weckt_einmal(tmp_path, monkeypatch):
    dd, ordner = _dienst(tmp_path, monkeypatch, [_wartend(bis=BIS_VORBEI)])
    prompts, starts = _prompts(monkeypatch), _starts(monkeypatch)
    dd.run(jetzt=JETZT)
    assert prompts == [{"pane": "p1", "text": WECKSATZ, "machine": None}]
    assert _zustand(ordner)["geweckt"]["iMac|p1"] == {"bis": BIS_VORBEI, "ts": JETZT}
    zeilen = [z for z in _protokoll(ordner) if z["aktion"].get("art") == "wecken"]
    assert len(zeilen) == 1 and zeilen[0]["ergebnis"] == "ok"
    assert not _fragen(starts)  # AC-8: wecken ist klar
    dd.run(jetzt=JETZT + 60)
    assert len(prompts) == 1
    dd.run(jetzt=JETZT + 400)  # AC-5: Haenger an die Fragesitzung, kein zweites Wecken
    assert len(prompts) == 1
    assert len(_fragen(starts)) == 1


def test_ac4_fremder_rechner_mit_machine(tmp_path, monkeypatch):
    dd, _ordner = _dienst(tmp_path, monkeypatch,
                          [_wartend(bis=BIS_VORBEI, rechner="MacBook Pro", pane="m1")])
    prompts = _prompts(monkeypatch)
    _starts(monkeypatch)
    dd.run(jetzt=JETZT)
    assert prompts == [{"pane": "m1", "text": WECKSATZ, "machine": "MacBook Pro"}]


def test_ac4_sendefehler_protokolliert_und_wiederholt(tmp_path, monkeypatch):
    dd, ordner = _dienst(tmp_path, monkeypatch, [_wartend(bis=BIS_VORBEI)])
    prompts = _prompts(monkeypatch, scheitern=True)
    _starts(monkeypatch)
    dd.run(jetzt=JETZT)
    assert "iMac|p1" not in (_zustand(ordner).get("geweckt") or {})
    zeilen = [z for z in _protokoll(ordner) if z["aktion"].get("art") == "wecken"]
    assert zeilen and "herdr kaputt" in zeilen[-1]["ergebnis"]
    dd.run(jetzt=JETZT + 120)
    assert len(prompts) == 2


def test_ac3_dienst_vor_der_frist_keine_fragesitzung(tmp_path, monkeypatch):
    dd, ordner = _dienst(tmp_path, monkeypatch, [_wartend()])
    prompts, starts = _prompts(monkeypatch), _starts(monkeypatch)
    dd.run(jetzt=JETZT)
    assert not prompts and not _fragen(starts)
    zeilen = [z for z in _protokoll(ordner) if z["aktion"].get("art") == "melden_geplant"]
    assert len(zeilen) == 1


# --- AC-8: Stoerung und Wiederholung -------------------------------------------

def test_ac8_neue_arten_sind_klar():
    import dirigent_stoerung
    for art in ("melden_geplant", "wecken"):
        assert art in dirigent_stoerung.KLARE_ARTEN
        assert not dirigent_stoerung.ist_unklar({"art": art, "issue": 5})


def test_ac8_wiederholung_zaehlt_wecken_nie_melden_geplant():
    import dirigent_wiederholung as dw
    geplant = {"art": "melden_geplant", "issue": 5, "rechner": "iMac", "pane": "p1",
               "bis": BIS_ZUKUNFT}
    assert dw.schluessel(geplant, "ok") is None
    assert dw.schluessel(geplant, "fehler: x") is None
    wecken = {"art": "wecken", "issue": 5, "rechner": "iMac", "pane": "p1", "bis": BIS_VORBEI}
    anstoss = {"art": "anstossen", "issue": 5, "rechner": "iMac", "pane": "p1"}
    assert dw.schluessel(wecken, "ok") == "wecken|iMac|p1"
    assert dw.schluessel(anstoss, "ok") == "anstossen|iMac|p1"


# --- AC-9: Fusszeilen-Hinweis ---------------------------------------------------

def test_ac9_fusszeilen_hinweis_nennt_bis():
    import workflow as wf
    assert "--bis <ISO-Zeit>" in wf.END_STATE_RULE


# --- Befunde der Pruefung (F001, F002, F004) ---------------------------------------

def _ist_lauf(tmp_path, monkeypatch, roh, jetzt):
    import dirigent
    import lage_uebersicht as lu
    monkeypatch.delenv("HERDR_PANE_ID", raising=False)
    monkeypatch.setattr(lu, "collect_sessions", lambda repo, **k: ([dict(r) for r in roh], []))
    d = {"repo": "agent-os-openspec", "plaetze": {"iMac": 1}, "gestartet_um": {}}
    return dirigent._ist(tmp_path, d, [], jetzt)


def _roh(status, wartet="", bis="", nxt=""):
    return [{"issue": "5", "machine": "iMac", "status": status, "phase": "5/8 TDD RED",
             "pane": "p1", "next": nxt, "wartet": wartet, "wartet_bis": bis}]


@pytest.mark.parametrize("status,nxt", [("working", ""), ("idle", "/50-implement")])
def test_f001_vermerk_aufgehoben_uhr_beginnt_neu(tmp_path, monkeypatch, status, nxt):
    import dirigent
    t0 = JETZT
    bis = _iso(t0 + 3600)
    _ist_lauf(tmp_path, monkeypatch, _roh("idle", GRUND, bis), t0)
    t1 = t0 + 3660
    ist = _ist_lauf(tmp_path, monkeypatch, _roh("idle", GRUND, bis), t1)
    aktionen = dirigent.plan([{"n": 5, "status": "open"}], ist, {"iMac": 0}, t1)
    assert _sitzungsarten(aktionen) == ["wecken"], aktionen
    t2 = t1 + 60
    ist = _ist_lauf(tmp_path, monkeypatch, _roh(status, nxt=nxt), t2)
    ist["geweckt"] = {"iMac|p1": {"bis": bis, "ts": t1}}
    aktionen = dirigent.plan([{"n": 5, "status": "open"}], ist, {"iMac": 0}, t2)
    arten = _sitzungsarten(aktionen)
    assert not [a for a in arten if a.startswith("melden_") or a == "anstossen"], aktionen


def test_f001_alteintrag_ohne_vermerk_setzt_uhr_nicht_zurueck(tmp_path, monkeypatch):
    pfad = tmp_path / ".claude" / "auftrag" / "dirigent-seit.state"
    pfad.parent.mkdir(parents=True)
    pfad.write_text(json.dumps({"5": ["arbeitet", "phase5_tdd_red", JETZT - 7200, None, None]}))
    ist = _ist_lauf(tmp_path, monkeypatch, _roh("working", GRUND, BIS_ZUKUNFT), JETZT)
    assert ist["sitzungen"][0]["seit"] == JETZT - 7200


@pytest.mark.parametrize("bis", ["9999-12-31T23:59", "0001-01-01T00:00"])
def test_f002_randjahre_ohne_zone_exit1_ohne_traceback(proj, bis, monkeypatch):
    import time
    monkeypatch.setenv("TZ", "CET-1")
    time.tzset()
    try:
        vorher = proj.read_text()
        with pytest.raises(SystemExit) as exc:
            _waiting(["x", "--bis", bis])
        assert exc.value.code == 1
        assert proj.read_text() == vorher
    finally:
        monkeypatch.undo()
        time.tzset()


@pytest.mark.parametrize("art", ["melden_geplant", "wecken"])
def test_f004_geplantes_warten_ist_kein_stillstand(art):
    import dirigent_po
    soll = [{"n": 5, "status": "open"}]
    ist = {"sitzungen": [], "gestartet": {}}
    assert dirigent_po._steht(soll, ist, []) is True
    assert dirigent_po._steht(soll, ist, [{"art": art, "issue": 5}]) is False
