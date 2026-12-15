"""#938: Dirigent startet ein Issue nicht doppelt.

Spec: docs/specs/fast/dirigent-doppelstart-938.md (AC-1 bis AC-4; AC-5 = bestehende Tests).

Vertraege, die diese Tests festlegen:
- `lage_uebersicht.parse_agents` liefert je Sitzung das Zusatzfeld `issue_ersatz` (int|None):
  Nummer aus dem Pfad (`.../issue-<N>`), ersatzweise `#<N>` am Anfang des Titels (`title`).
  `issue` bleibt unveraendert (Anzeige „Lage“ aendert sich nicht).
- `dirigent._ist` / `dirigent_dienst.ist_sammeln` machen lebende Sitzungen ohne Token ueber die
  Ersatz-Nummer fuer `dirigent.plan` sichtbar („besetzt“).
- Startsperre: dritter Start desselben Issues innerhalb der Zaehlfrist wird nicht ausgefuehrt,
  Protokollzeile mit Ergebnis `gesperrt`, Stoerung `wiederholung`.
- `dirigent._soll` prueft Vorgaenger ausserhalb des Epics per `gh api` (Attrappe hier).

Alles mit erfundenen Daten; kein echtes herdr, kein echtes gh.
"""

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_epic_916 import JETZT, MIN, Welt, _protokoll  # noqa: E402

REPO = "beispiel-repo"
PLAETZE = {"iMac": 5, "Server": 2, "MacBook Pro": 4, "MacBook Air": 0}


def _agent(cwd, tokens=None, title=None, pane="p1", status="idle"):
    a = {"agent_status": status, "pane_id": pane, "cwd": cwd, "tokens": tokens or {}}
    if title is not None:
        a["title"] = title
    return a


def _herdr(monkeypatch, agents):
    """`agent list` des lokalen Rechners als Attrappe (nur lokaler Rechner)."""
    import lage_uebersicht as lu
    text = json.dumps({"result": {"agents": agents}})
    monkeypatch.setattr(lu, "_binary", lambda: "herdr")
    monkeypatch.setattr(lu, "_machines", lambda: [])
    monkeypatch.setattr(lu, "_herdr_agents",
                        lambda binary, machine: lu.parse_agents(text, machine or lu.LOCAL_MACHINE))
    monkeypatch.setattr(lu, "_github_info", lambda numbers, cwd: ({}, set()))
    monkeypatch.delenv("HERDR_PANE_ID", raising=False)


def _soll(*nummern):
    return [{"n": n, "status": "open", "labels": [], "pr_offen": False, "vorgaenger": []}
            for n in nummern]


def _starts(aktionen):
    return [a["issue"] for a in aktionen if a["art"] == "starten"]


def _plan_ueber_ist(tmp_path, monkeypatch, agents, n=919):
    """Startvermerk vor 10 min (abgelaufen), dann Plan ueber `_ist`."""
    import dirigent
    _herdr(monkeypatch, agents)
    soll = _soll(n)
    d = {"repo": REPO, "plaetze": dict(PLAETZE),
         "gestartet_um": {str(n): {"rechner": "Server", "ts": JETZT - 10 * MIN}}}
    ist = dirigent._ist(tmp_path, d, soll, JETZT)
    return _starts(dirigent.plan(soll, ist, PLAETZE, JETZT))


# --- AC-1: Pfad issue-<N> ------------------------------------------------------------

def test_ac1_parse_agents_ersatz_nummer_aus_pfad():
    import lage_uebersicht as lu
    text = json.dumps({"result": {"agents": [
        _agent(f"~/{REPO}/.claude/worktrees/issue-919")]}})
    (s,) = lu.parse_agents(text, "Server")
    assert s["issue_ersatz"] == 919
    assert not s["issue"]  # Anzeige unveraendert: kein Token, keine Nummer
    assert s["repo"] == REPO


def test_ac1_sitzung_ohne_token_im_issue_pfad_blockiert_start(tmp_path, monkeypatch):
    agents = [_agent(f"~/{REPO}/.claude/worktrees/issue-919")]
    assert 919 not in _plan_ueber_ist(tmp_path, monkeypatch, agents)


def test_ac1_ohne_lebende_sitzung_startet_weiter(tmp_path, monkeypatch):
    assert _plan_ueber_ist(tmp_path, monkeypatch, []) == [919]


def test_ac1_dienst_ist_sammeln_reicht_besetzt_durch(tmp_path, monkeypatch):
    import dirigent
    import dirigent_dienst as dd
    _herdr(monkeypatch, [_agent(f"~/{REPO}/.claude/worktrees/issue-919")])
    monkeypatch.setattr(dd, "repo_ordner", lambda repo: str(tmp_path))
    soll = [dict(s, repo=REPO) for s in _soll(919)]
    ist = dd.ist_sammeln({"repo": REPO}, soll, JETZT)
    ist = dict(ist, gestartet={919: {"rechner": "Server", "ts": JETZT - 10 * MIN}})
    assert 919 not in _starts(dirigent.plan(soll, ist, PLAETZE, JETZT))


# --- AC-2: Titel, Token, fremdes Repo ------------------------------------------------

def test_ac2_titel_mit_nummer_blockiert_start(tmp_path, monkeypatch):
    agents = [_agent(f"~/{REPO}", title="#919 Beispielaufgabe")]
    assert 919 not in _plan_ueber_ist(tmp_path, monkeypatch, agents)


def test_ac2_titel_ersatz_in_parse_agents():
    import lage_uebersicht as lu
    text = json.dumps({"result": {"agents": [_agent(f"~/{REPO}", title="#77 Etwas"),
                                             _agent(f"~/{REPO}", title="Etwas #78")]}})
    a, b = lu.parse_agents(text, "Server")
    assert a["issue_ersatz"] == 77
    assert b["issue_ersatz"] is None


def test_ac2_token_geht_vor_pfad(tmp_path, monkeypatch):
    agents = [_agent(f"~/{REPO}/.claude/worktrees/issue-919", tokens={"issue": "5"})]
    assert _plan_ueber_ist(tmp_path, monkeypatch, agents) == [919]


def test_ac2_fremdes_repo_zaehlt_nicht(tmp_path, monkeypatch):
    agents = [_agent("~/anderes-repo/.claude/worktrees/issue-919"),
              _agent("~/anderes-repo", title="#919 Fremd", pane="p2")]
    assert _plan_ueber_ist(tmp_path, monkeypatch, agents) == [919]


def test_ac2_lage_anzeige_unveraendert(tmp_path, monkeypatch):
    import lage_uebersicht as lu
    _herdr(monkeypatch, [_agent(f"~/{REPO}/.claude/worktrees/issue-919")])
    sessions, _ = lu.collect_sessions(REPO)
    text = lu.render_uebersicht(None, sessions, ())
    assert "919" not in text


# --- AC-3: Startsperre ---------------------------------------------------------------

def test_ac3_dritter_start_gesperrt_mit_stoerung(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, status={985: "open", 986: "open"}, teile=())
    w.kette(985, 986)
    assert w.lauf(JETZT) == 0
    assert w.lauf(JETZT + 10 * MIN) == 0
    assert len(w.umsetzungen(985)) == 2
    assert w.lauf(JETZT + 20 * MIN) == 0
    assert len(w.umsetzungen(985)) == 2  # dritter Versuch nicht ausgefuehrt
    gesperrt = [z for z in _protokoll(w.ordner)
                if (z.get("aktion") or {}).get("art") == "starten"
                and (z.get("aktion") or {}).get("issue") == 985
                and z.get("ergebnis") == "gesperrt"]
    assert len(gesperrt) == 1
    assert [k for k in w.stoerungen() if "wiederholung" in k]
    assert len(w.fragen()) == 1


# --- AC-4: Vorgaenger ausserhalb des Epics --------------------------------------------

class _Gh:
    """Attrappe fuer `gh api repos/<owner>/<repo>/issues/<n>` und next_suggestion."""

    def __init__(self, monkeypatch, body, zustaende, epic_kinder=()):
        import next_suggestion as ns
        import shutil
        self.zustaende, self.aufrufe = zustaende, []
        subs = [{"number": 20, "state": "open", "labels": [], "body": body}]
        subs += [{"number": n, "state": st, "labels": [], "body": ""} for n, st in epic_kinder]
        monkeypatch.setattr(shutil, "which", lambda name: "gh")
        monkeypatch.setattr(ns, "_fetch_session",
                            lambda gh, root, deadline, scope: {"sub_issues": subs})
        monkeypatch.setattr(ns, "_gh_json", lambda gh, path, root, deadline: [])
        monkeypatch.setattr(subprocess, "run", self.run)

    def run(self, argv, **kw):
        pfad = argv[-1]
        self.aufrufe.append(pfad)
        st = self.zustaende.get(pfad)
        if st is None:
            return subprocess.CompletedProcess(argv, 1, "", "HTTP 500")
        return subprocess.CompletedProcess(argv, 0, json.dumps({"state": st}), "")


def _plan_soll(tmp_path):
    import dirigent
    soll = dirigent._soll(tmp_path / REPO, 900)
    return _starts(dirigent.plan(soll, {}, PLAETZE, JETZT))


def test_ac4_vorgaenger_im_selben_repo_ausserhalb_epic_offen(tmp_path, monkeypatch):
    _Gh(monkeypatch, "wartet auf #30", {"repos/{owner}/{repo}/issues/30": "open"})
    assert _plan_soll(tmp_path) == []


def test_ac4_vorgaenger_ausserhalb_geschlossen_startet(tmp_path, monkeypatch):
    _Gh(monkeypatch, "wartet auf #30", {"repos/{owner}/{repo}/issues/30": "closed"})
    assert _plan_soll(tmp_path) == [20]


def test_ac4_repo_ref_offen(tmp_path, monkeypatch):
    _Gh(monkeypatch, "Blocked by anderes-repo#7",
        {"repos/{owner}/anderes-repo/issues/7": "open"})
    assert _plan_soll(tmp_path) == []


def test_ac4_owner_repo_ref_offen_und_geschlossen(tmp_path, monkeypatch):
    gh = _Gh(monkeypatch, "wartet auf beispiel-owner/anderes-repo#8",
             {"repos/beispiel-owner/anderes-repo/issues/8": "open"})
    assert _plan_soll(tmp_path) == []
    gh.zustaende["repos/beispiel-owner/anderes-repo/issues/8"] = "closed"
    assert _plan_soll(tmp_path) == [20]


def test_ac4_gh_fehler_blockiert_nicht(tmp_path, monkeypatch):
    gh = _Gh(monkeypatch, "wartet auf owner-x/anderes-repo#9", {})
    assert _plan_soll(tmp_path) == [20]
    assert gh.aufrufe  # der Vorgaenger wurde abgefragt


def test_ac4_vorgaenger_im_epic_wie_bisher(tmp_path, monkeypatch):
    gh = _Gh(monkeypatch, "wartet auf #21", {}, epic_kinder=[(21, "open")])
    assert _plan_soll(tmp_path) == [21]
    assert not gh.aufrufe  # im Epic: kein gh-Aufruf noetig
