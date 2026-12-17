"""#1075: Sitzung ohne Workflow-Token wird als wartend bzw. haengend gemeldet.

Spec: docs/specs/fast/fix-1075-wartet-ohne-workflow.md (AC-1 bis AC-7).

Vertraege, die diese Tests festlegen:
- `dirigent._ist` liest fuer Sitzungen ohne Token mit bekannter Aufgabe (Ersatz-Nummer aus
  Pfad/Titel/Bereich, sonst Start-Merker `fenster.json` aus #1071, gleiches Repo) dieselben
  Daten wie fuer andere Sitzungen und fuehrt dieselbe Zustandsuhr.
- `dirigent.plan` erzeugt fuer sie ausschliesslich `melden_*`-Aktionen.
- `dirigent_dienst.ist_sammeln` gibt `besetzt`-Eintraegen das Repo mit.

Alles mit erfundenen Daten; kein echtes herdr, kein echtes gh.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import dirigent  # noqa: E402
import dirigent_dienst  # noqa: E402

from test_dirigent_doppelstart_938 import REPO, PLAETZE, _agent, _soll  # noqa: E402
from test_dirigent_doppelstart_938 import _herdr as _herdr_938  # noqa: E402
from test_dirigent_dienst_895 import JETZT, _protokoll  # noqa: E402

N = 919
PFAD = f"~/{REPO}/.claude/worktrees/issue-{N}"
MIN = 60
ECHTER_PLAN = dirigent.plan
ECHTES_IST_SAMMELN = dirigent_dienst.ist_sammeln
VERBOTEN = {"anstossen", "wecken", "schliessen"}


def _herdr(tmp_path, monkeypatch, agents):
    import lage_uebersicht as lu
    _herdr_938(monkeypatch, agents)
    monkeypatch.setattr(lu, "bildschirm", lambda *a, **k: None)
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(tmp_path / "daten"))


def _ist(tmp_path, jetzt, soll):
    d = {"repo": REPO, "plaetze": dict(PLAETZE), "gestartet_um": {}}
    return dirigent._ist(tmp_path, d, soll, jetzt)


def _plan(tmp_path, jetzt, soll=None):
    soll = soll or _soll(N)
    return dirigent.plan(soll, _ist(tmp_path, jetzt, soll), PLAETZE, jetzt)


def _fuer(aktionen, n=N):
    """#1061: `melden_ohne_kennung` kommt zusaetzlich (eigene Tests in
    test_dirigent_ohne_kennung_1061.py) und zaehlt hier nicht."""
    return [a for a in aktionen if a.get("issue") == n
            and a.get("art") != "melden_ohne_kennung"]


# --- AC-1: offene Auswahlfrage ohne Token -> genau eine melden_wartet ---------------------

def test_ac1_fragende_sitzung_ohne_token_wird_gemeldet(tmp_path, monkeypatch):
    _herdr(tmp_path, monkeypatch, [_agent(PFAD, tokens={"state": "du"}, pane="p1")])
    aktionen = _fuer(_plan(tmp_path, JETZT))
    assert [a["art"] for a in aktionen] == ["melden_wartet"]
    assert aktionen[0]["pane"] == "p1"


def test_ac1_blockierte_sitzung_ohne_token_wird_gemeldet(tmp_path, monkeypatch):
    _herdr(tmp_path, monkeypatch, [_agent(PFAD, pane="p1", status="blocked")])
    assert [a["art"] for a in _fuer(_plan(tmp_path, JETZT))] == ["melden_wartet"]


def test_ac1_titelnummer_reicht(tmp_path, monkeypatch):
    agent = _agent(f"~/{REPO}", tokens={"state": "du"}, title=f"#{N} Frage", pane="p2")
    _herdr(tmp_path, monkeypatch, [agent])
    assert [a["art"] for a in _fuer(_plan(tmp_path, JETZT))] == ["melden_wartet"]


# --- AC-2: arbeitend unterhalb der Obergrenze -> nichts ---------------------------------

def test_ac2_arbeitende_sitzung_ohne_token_still(tmp_path, monkeypatch):
    _herdr(tmp_path, monkeypatch, [_agent(PFAD, pane="p1", status="working")])
    assert _fuer(_plan(tmp_path, JETZT)) == []
    assert _fuer(_plan(tmp_path, JETZT + 60 * MIN)) == []


# --- AC-3: unveraendert ueber die Schwelle -> melden_steht / melden_haenger ---------------

def test_ac3_ruhende_sitzung_ohne_token_steht_dann_haengt(tmp_path, monkeypatch):
    _herdr(tmp_path, monkeypatch, [_agent(PFAD, pane="p1", status="idle")])
    schwelle = dirigent.SCHWELLE_STANDARD_MIN * MIN
    assert _fuer(_plan(tmp_path, JETZT)) == []
    steht = _fuer(_plan(tmp_path, JETZT + schwelle + MIN))
    assert [a["art"] for a in steht] == ["melden_steht"]
    haengt = _fuer(_plan(tmp_path, JETZT + 2 * schwelle + MIN))
    assert [a["art"] for a in haengt] == ["melden_haenger"]


def test_ac3_arbeitende_sitzung_ueber_obergrenze_haengt(tmp_path, monkeypatch):
    _herdr(tmp_path, monkeypatch, [_agent(PFAD, pane="p1", status="working")])
    assert _fuer(_plan(tmp_path, JETZT)) == []
    spaeter = _fuer(_plan(tmp_path, JETZT + dirigent.OBERGRENZE_S + MIN))
    assert [a["art"] for a in spaeter] == ["melden_haenger"]


# --- AC-4: nie anstossen, wecken, schliessen, zweiter Start -----------------------------

def _nie_verboten(aktionen):
    arten = [a["art"] for a in _fuer(aktionen)]
    assert not VERBOTEN & set(arten), arten
    assert "starten" not in arten
    assert all(art.startswith("melden_") for art in arten), arten


def test_ac4_stehender_befehl_wird_nicht_angestossen(tmp_path, monkeypatch):
    agent = _agent(PFAD, tokens={"next": "/50-implement"}, pane="p1", status="idle")
    _herdr(tmp_path, monkeypatch, [agent])
    for t in (0, 6, 12, 25, 40):
        _nie_verboten(_plan(tmp_path, JETZT + t * MIN))


def test_ac4_abgelaufene_frist_wird_nicht_geweckt(tmp_path, monkeypatch):
    agent = _agent(PFAD, tokens={"wartet_bis": "1970-01-01T00:00:00+00:00"}, pane="p1")
    _herdr(tmp_path, monkeypatch, [agent])
    for t in (0, 6, 30):
        _nie_verboten(_plan(tmp_path, JETZT + t * MIN))


def test_ac4_geschlossene_aufgabe_kein_schliessen_keine_meldung(tmp_path, monkeypatch):
    _herdr(tmp_path, monkeypatch, [_agent(PFAD, tokens={"state": "du"}, pane="p1")])
    soll = [dict(s, status="closed") for s in _soll(N)]
    assert _fuer(_plan(tmp_path, JETZT, soll)) == []
    assert _fuer(_plan(tmp_path, JETZT + 60 * MIN, soll)) == []


def test_ac4_arbeitend_und_wartend_ohne_zweiten_start(tmp_path, monkeypatch):
    for status, tokens in (("working", {}), ("idle", {"state": "du"}), ("done", {})):
        _herdr(tmp_path, monkeypatch, [_agent(PFAD, tokens=tokens, pane="p1", status=status)])
        _nie_verboten(_plan(tmp_path, JETZT))


# --- AC-5: Aufgabe nur ueber den Start-Merker bekannt -----------------------------------

def _merker(tmp_path, repo, pane="p7"):
    import lage_uebersicht as lu
    daten = tmp_path / "daten"
    daten.mkdir(parents=True, exist_ok=True)
    (daten / "fenster.json").write_text(json.dumps({"fenster": {
        f"{lu.LOCAL_MACHINE}|{pane}": {"repo": repo, "n": N, "terminal": None}}}))


def test_ac5_start_merker_belegt_und_meldet(tmp_path, monkeypatch):
    _herdr(tmp_path, monkeypatch, [_agent(f"~/{REPO}", tokens={"state": "du"}, pane="p7")])
    _merker(tmp_path, REPO)
    aktionen = _fuer(_plan(tmp_path, JETZT))
    assert [a["art"] for a in aktionen] == ["melden_wartet"]


def test_ac5_start_merker_fremdes_repo_zaehlt_nicht(tmp_path, monkeypatch):
    _herdr(tmp_path, monkeypatch, [_agent(f"~/{REPO}", tokens={"state": "du"}, pane="p7")])
    _merker(tmp_path, "anderes-repo")
    assert [a["art"] for a in _fuer(_plan(tmp_path, JETZT))] == ["starten"]


# --- AC-6 / AC-7: Dienstlauf schreibt Protokoll, wartet.json und stand.json -------------

def test_ac6_ist_sammeln_gibt_besetzt_das_repo_mit(tmp_path, monkeypatch):
    _herdr(tmp_path, monkeypatch, [_agent(PFAD, tokens={"state": "du"}, pane="p1")])
    monkeypatch.setattr(dirigent_dienst, "repo_ordner", lambda repo: str(tmp_path))
    soll = [dict(s, repo=REPO) for s in _soll(N)]
    ist = dirigent_dienst.ist_sammeln({"repo": REPO}, soll, JETZT)
    assert [(b.get("repo"), b.get("issue")) for b in ist["besetzt"]] == [(REPO, N)]


def _dienstlauf(tmp_path, monkeypatch):
    from test_dirigent_stand_936 import _welt
    dd, ordner, *_ = _welt(tmp_path, monkeypatch, status={N: "open", N + 1: "open"})
    _herdr_938(monkeypatch, [_agent(PFAD, tokens={"state": "du"}, pane="p1")])
    import lage_uebersicht as lu
    monkeypatch.setattr(lu, "bildschirm", lambda *a, **k: None)
    monkeypatch.setattr(dirigent, "plan", ECHTER_PLAN)
    monkeypatch.setattr(dd, "ist_sammeln", ECHTES_IST_SAMMELN)
    monkeypatch.setattr(dd, "repo_ordner", lambda repo: str(tmp_path))
    auftrag = dd.auftrag_add(REPO, [f"#{N}", f"#{N + 1}"])  # Kette (ein Glied waere ein Epic)
    rc = dd.run(jetzt=JETZT)
    assert rc == 0
    return ordner, auftrag


def test_ac6_dienstlauf_protokoll_und_wartet_json(tmp_path, monkeypatch):
    ordner, _auftrag = _dienstlauf(tmp_path, monkeypatch)
    zeilen = [z for z in _protokoll(ordner)
              if z["aktion"].get("art") == "melden_wartet" and z["aktion"].get("issue") == N]
    assert len(zeilen) == 1
    wartet = json.loads((ordner / "wartet.json").read_text())
    assert [w["issue"] for w in wartet] == [f"{REPO}#{N}"]


def test_ac7_dienstlauf_stand_json_wartet_auf_po(tmp_path, monkeypatch):
    ordner, auftrag = _dienstlauf(tmp_path, monkeypatch)
    stand = json.loads((ordner / "stand.json").read_text())
    assert stand[auftrag["schluessel"]]["wartet_auf_po"] == [f"{REPO}#{N}"]


# --- Gegenpruefung F001: Rest-Pane neben einer Sitzung mit Token --------------------------

def _mit_token(repo, n=N, pane="pT"):
    return {"issue": n, "repo": repo, "rechner": "iMac", "phase": "phase6_implement",
            "pane": pane, "agent_status": "working", "next": "", "wartet": "",
            "wartet_bis": "", "hintergrund": False, "zustand": "arbeitet", "seit": JETZT}


def _rest(zustand="arbeitet", status="idle", repo=REPO, pane="pR"):
    return {"issue": N, "repo": repo, "rechner": "iMac", "phase": None, "pane": pane,
            "agent_status": status, "next": "", "wartet": "", "wartet_bis": "",
            "hintergrund": False, "zustand": zustand, "seit": JETZT, "ohne_token": True}


def _rest_aktionen(sitzungen, besetzt, jetzt):
    ist = {"sitzungen": sitzungen, "besetzt": besetzt, "claims": [], "erreichbar": {}}
    return [a for a in dirigent.plan(_soll(N), ist, PLAETZE, jetzt) if a.get("pane") == "pR"]


def test_f001_rest_pane_neben_token_sitzung_meldet_nicht_steht_oder_haengt():
    spaet = JETZT + 3 * dirigent.SCHWELLE_STANDARD_MIN * MIN
    assert _rest_aktionen([_mit_token(REPO)], [_rest()], spaet) == []


def test_f001_rest_pane_neben_token_sitzung_meldet_frage_weiter():
    arten = [a["art"] for a in _rest_aktionen([_mit_token(REPO)],
                                              [_rest(zustand="wartet_auf_dich")], JETZT)]
    assert arten == ["melden_wartet"]


def test_f001_token_sitzung_anderes_repo_unterdrueckt_nicht():
    spaet = JETZT + 3 * dirigent.SCHWELLE_STANDARD_MIN * MIN
    arten = [a["art"] for a in _rest_aktionen([_mit_token("anderes-repo")], [_rest()], spaet)]
    assert arten == ["melden_haenger"]


# --- Gegenpruefung F002: Workflow abgeschlossen (Registrierung freigegeben, Phase 8) -------

def _kommentar(status, phase, erstellt):
    import issue_claim
    body = issue_claim.build_comment({"token": "abc", "status": status, "session": "w",
                                      "place": "x", "reach": "herdr", "began": "b",
                                      "phase": phase})
    return {"body": body, "authorAssociation": "OWNER", "createdAt": erstellt}


def _gh_issue_mit(monkeypatch, kommentare, state="OPEN"):
    import shutil
    import subprocess
    import lage_uebersicht as lu
    antwort = json.dumps({"title": "t", "state": state, "comments": kommentare})
    monkeypatch.setattr(shutil, "which", lambda name: "gh")
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(
        a, 0, stdout=antwort, stderr=""))
    return lu._gh_issue(N, ".")


def test_f002_freigegeben_in_phase8_heisst_fertig(monkeypatch):
    info = _gh_issue_mit(monkeypatch, [_kommentar("freigegeben", "phase3_spec", "2026-01-01"),
                                       _kommentar("freigegeben", "phase8_complete",
                                                  "2026-01-02")])
    assert info.get("fertig") is True


def test_f002_abgebrochen_oder_neu_aktiv_heisst_nicht_fertig(monkeypatch):
    assert not _gh_issue_mit(monkeypatch, [
        _kommentar("freigegeben", "phase6_implement", "2026-01-01")]).get("fertig")
    assert not _gh_issue_mit(monkeypatch, [
        _kommentar("freigegeben", "phase8_complete", "2026-01-01"),
        _kommentar("aktiv", "phase2_analyse", "2026-01-02")]).get("fertig")
    assert not _gh_issue_mit(monkeypatch, [  # noch eine aktive Registrierung: nicht fertig
        _kommentar("aktiv", "phase6_implement", "2026-01-01"),
        _kommentar("freigegeben", "phase8_complete", "2026-01-02")]).get("fertig")
    assert not _gh_issue_mit(monkeypatch, [
        _kommentar("freigegeben", "phase8_complete", "2026-01-01")], state="CLOSED").get("fertig")


def test_f002_fertige_tokenlose_sitzung_haengt_nicht_fragt_aber(tmp_path, monkeypatch):
    import lage_uebersicht as lu
    _herdr(tmp_path, monkeypatch, [_agent(PFAD, pane="p1", status="idle")])
    monkeypatch.setattr(lu, "workflow_fertig", lambda nummern, cwd: {N})
    spaet = 3 * dirigent.SCHWELLE_STANDARD_MIN * MIN
    assert _fuer(_plan(tmp_path, JETZT)) == []
    assert _fuer(_plan(tmp_path, JETZT + spaet)) == []
    _herdr(tmp_path, monkeypatch, [_agent(PFAD, tokens={"state": "du"}, pane="p1")])
    monkeypatch.setattr(lu, "workflow_fertig", lambda nummern, cwd: {N})
    assert [a["art"] for a in _fuer(_plan(tmp_path, JETZT + spaet))] == ["melden_wartet"]


# --- Gegenpruefung F003: Start-Merker mit anderer Fensterkennung ---------------------------

def test_f003_start_merker_mit_anderer_fensterkennung_gilt_nicht(tmp_path, monkeypatch):
    import lage_uebersicht as lu
    agent = dict(_agent(f"~/{REPO}", tokens={"state": "du"}, pane="p7"), terminal_id="t-neu")
    _herdr(tmp_path, monkeypatch, [agent])
    daten = tmp_path / "daten"
    daten.mkdir(parents=True, exist_ok=True)
    (daten / "fenster.json").write_text(json.dumps({"fenster": {
        f"{lu.LOCAL_MACHINE}|p7": {"repo": REPO, "n": N, "terminal": "t-alt"}}}))
    assert [a["art"] for a in _fuer(_plan(tmp_path, JETZT))] == ["starten"]


def test_f003_start_merker_mit_gleicher_fensterkennung_gilt(tmp_path, monkeypatch):
    import lage_uebersicht as lu
    agent = dict(_agent(f"~/{REPO}", tokens={"state": "du"}, pane="p7"), terminal_id="t-1")
    _herdr(tmp_path, monkeypatch, [agent])
    daten = tmp_path / "daten"
    daten.mkdir(parents=True, exist_ok=True)
    (daten / "fenster.json").write_text(json.dumps({"fenster": {
        f"{lu.LOCAL_MACHINE}|p7": {"repo": REPO, "n": N, "terminal": "t-1"}}}))
    assert [a["art"] for a in _fuer(_plan(tmp_path, JETZT))] == ["melden_wartet"]
