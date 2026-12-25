"""#938: Dirigent startet ein Issue nicht doppelt.

#1617: Der alte Dirigenten-Dienst ist geloescht; die Datei ist auf die weiterlebenden
Teile zugeschnitten. Unten genannte Vertraege alter Dienst-Module gelten nicht mehr.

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


REPO = "beispiel-repo"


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


# --- AC-1: Pfad issue-<N> ------------------------------------------------------------

def test_ac1_parse_agents_ersatz_nummer_aus_pfad():
    import lage_uebersicht as lu
    text = json.dumps({"result": {"agents": [
        _agent(f"~/{REPO}/.claude/worktrees/issue-919")]}})
    (s,) = lu.parse_agents(text, "Server")
    assert s["issue_ersatz"] == 919
    assert not s["issue"]  # Anzeige unveraendert: kein Token, keine Nummer
    assert s["repo"] == REPO


# --- AC-2: Titel, Token, fremdes Repo ------------------------------------------------


def test_ac2_titel_ersatz_in_parse_agents():
    import lage_uebersicht as lu
    text = json.dumps({"result": {"agents": [_agent(f"~/{REPO}", title="#77 Etwas"),
                                             _agent(f"~/{REPO}", title="Etwas #78")]}})
    a, b = lu.parse_agents(text, "Server")
    assert a["issue_ersatz"] == 77
    assert b["issue_ersatz"] is None


def test_ac2_lage_anzeige_unveraendert(tmp_path, monkeypatch):
    import lage_uebersicht as lu
    _herdr(monkeypatch, [_agent(f"~/{REPO}/.claude/worktrees/issue-919")])
    sessions, _ = lu.collect_sessions(REPO)
    text = lu.render_uebersicht(None, sessions, ())
    assert "919" not in text


# --- AC-3: Startsperre ---------------------------------------------------------------


# --- AC-4: Vorgaenger ausserhalb des Epics --------------------------------------------


# === Nachtrag (Spec docs/specs/fast/dirigent-doppelstart-938-nachtrag.md) ============
# Vertraege:
# - `lage_uebersicht.parse_agents(text, machine, labels=None)`: `labels` = workspace_id -> Label;
#   jede Sitzung traegt `workspace_id`; `issue_ersatz` = Pfad, dann Titel, dann Label (`#<N>`).
# - `_herdr_agents` fragt zusaetzlich `workspace list`; Fehler dort blockieren nicht.
# - `dirigent_dienst.issue_status` liefert `text` (Issue-Body); `_soll_von` (Kette) setzt
#   `vorgaenger_extern_offen`, wenn `wartet auf <Ref>` auf ein offenes Issue zeigt.

def _ws(agent, workspace_id):
    agent["workspace_id"] = workspace_id
    return agent


def _workspaces(*paare):
    return json.dumps({"result": {"workspaces": [{"workspace_id": w, "label": l}
                                                 for w, l in paare]}})


# --- Nachtrag AC-1: Label des Bereichs ------------------------------------------------

def test_n_ac1_parse_agents_ersatz_aus_label():
    import lage_uebersicht as lu
    text = json.dumps({"result": {"agents": [_ws(_agent(f"~/{REPO}"), "w6")]}})
    (s,) = lu.parse_agents(text, "iMac", labels={"w6": "#938 Doppelstart"})
    assert s["issue_ersatz"] == 938
    assert s["workspace_id"] == "w6"
    assert not s["issue"]  # Anzeige unveraendert


def test_n_ac1_label_anfang_vor_ende_und_nachrangig():
    import lage_uebersicht as lu
    text = json.dumps({"result": {"agents": [
        _ws(_agent(f"~/{REPO}"), "w1"),
        _ws(_agent(f"~/{REPO}/.claude/worktrees/issue-926", pane="p2"), "w2"),
        _ws(_agent(f"~/{REPO}", title="#55 Titel", pane="p3"), "w2"),
        _ws(_agent(f"~/{REPO}", pane="p4"), "w3")]}})
    a, b, c, d = lu.parse_agents(text, "iMac", labels={"w1": "Etwas #938", "w2": "#938 X",
                                                       "w3": "#940 Y"})
    assert a["issue_ersatz"] == 938   # #1061: `#N` am Ende zaehlt
    assert b["issue_ersatz"] == 926   # Pfad vor Label
    assert c["issue_ersatz"] == 55    # Titel vor Label
    assert d["issue_ersatz"] == 940


# --- Nachtrag AC-2: `workspace list` in `_herdr_agents` --------------------------------

class _Run:
    """Attrappe fuer `herdr agent list` / `herdr workspace list`."""

    def __init__(self, monkeypatch, agents, workspace):
        self.agents, self.workspace, self.aufrufe = agents, workspace, []
        monkeypatch.setattr(subprocess, "run", self.run)

    def run(self, argv, **kw):
        self.aufrufe.append(list(argv))
        if "workspace" in argv:
            if isinstance(self.workspace, BaseException):
                raise self.workspace
            code, out = self.workspace
            return subprocess.CompletedProcess(argv, code, out, "")
        return subprocess.CompletedProcess(
            argv, 0, json.dumps({"result": {"agents": self.agents}}), "")

    def ws_aufrufe(self):
        return [a for a in self.aufrufe if "workspace" in a and "list" in a]


def _agents_gemischt():
    return [_ws(_agent(f"~/{REPO}"), "w6"),
            _ws(_agent(f"~/{REPO}", tokens={"issue": "5"}, pane="p2"), "w6"),
            _ws(_agent(f"~/{REPO}/.claude/worktrees/issue-926", pane="p3"), "w7")]


def test_n_ac2_herdr_agents_ordnet_label_zu(monkeypatch):
    import lage_uebersicht as lu
    r = _Run(monkeypatch, _agents_gemischt(), (0, _workspaces(("w6", "#938 Doppelstart"),
                                                             ("w7", "#999 Anders"))))
    a, b, c = lu._herdr_agents("herdr", "iMac")
    assert len(r.ws_aufrufe()) == 1
    assert "--machine" in r.ws_aufrufe()[0] and "iMac" in r.ws_aufrufe()[0]
    assert a["issue_ersatz"] == 938
    assert b["issue"] == "5"
    assert c["issue_ersatz"] == 926


def _ausfall(monkeypatch, workspace):
    import lage_uebersicht as lu
    r = _Run(monkeypatch, _agents_gemischt(), workspace)
    a, b, c = lu._herdr_agents("herdr", None)
    assert r.ws_aufrufe(), "workspace list wurde nicht abgefragt"
    assert a["issue_ersatz"] is None  # ohne Label kein Ersatz
    assert b["issue"] == "5"          # Token unveraendert
    assert c["issue_ersatz"] == 926   # Pfad unveraendert


def test_n_ac2_workspace_list_exit_ungleich_null(monkeypatch):
    _ausfall(monkeypatch, (1, ""))


def test_n_ac2_workspace_list_unlesbar(monkeypatch):
    _ausfall(monkeypatch, (0, "kein json"))


def test_n_ac2_workspace_list_falsche_form(monkeypatch):
    _ausfall(monkeypatch, (0, json.dumps({"result": {"workspaces": "x"}})))


def test_n_ac2_workspace_list_timeout(monkeypatch):
    _ausfall(monkeypatch, subprocess.TimeoutExpired(["herdr"], 5))


def test_n_ac2_rechner_bleibt_erreichbar(monkeypatch):
    import lage_uebersicht as lu
    r = _Run(monkeypatch, _agents_gemischt(), (1, ""))
    monkeypatch.setattr(lu, "_binary", lambda: "herdr")
    monkeypatch.setattr(lu, "_machines", lambda: [])
    sessions, unreachable = lu.collect_sessions(REPO)
    assert unreachable == []
    assert r.ws_aufrufe()
    assert sorted(s["pane"] for s in sessions) == ["p2", "p3"]


# --- Nachtrag AC-3: Kette wertet `wartet auf` im Issue-Text aus ------------------------


