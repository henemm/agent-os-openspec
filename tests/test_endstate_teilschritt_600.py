"""#600: Teilschritt eines offenen Epics/Arbeitsplans ist nicht „#N ist fertig“.

Ist das eigene Issue OPEN und weist `sub_issues_summary` offene Unter-Issues aus,
meldet `end_state` in Phase 8 „Teilschritt von #N fertig, das Issue bleibt offen (...)“.
`partial` kommt wie `suggest` aus `queue_end_args` (nur Cache), `endstate` holt die
Rohdaten bei leerem Cache einmalig per `next_suggestion.fetch`.

Nur erfundene Daten; kein Netz (fetch und Cache werden per monkeypatch ersetzt).
"""

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"

ISSUE = 6001
WF = f"fix-{ISSUE}-teilschritt"
PARTIAL = "2 Unter-Issues offen"


def _wf():
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    return workflow


def _ns():
    sys.path.insert(0, str(HOOKS_DIR))
    import next_suggestion  # noqa: PLC0415
    return next_suggestion


def _data(phase: str = "phase8_complete", **fields) -> dict:
    data = {"name": WF, "workflow_type": "bugfix", "current_phase": phase,
            "phase_transitions": [], "phase_log": []}
    data.update(fields)
    return data


def _done_issue(state: str = "open", total=5, completed=2, summary=True) -> dict:
    issue = {"number": ISSUE, "title": "Sammelaufgabe Beispiel", "state": state,
             "labels": [], "milestone": None, "body": ""}
    if summary:
        issue["sub_issues_summary"] = {"total": total, "completed": completed,
                                       "percent_completed": 40}
    return issue


def _raw(done: "dict | None" = None) -> dict:
    return {"done": done if done is not None else _done_issue(), "parent": None,
            "sub_issues": [], "issues": [], "milestones": [], "pulls": []}


@pytest.fixture
def project(tmp_path, monkeypatch):
    """Leeres Projekt im tmp-Ordner, Umgebung ohne herdr/Sitzung/aktiven Workflow."""
    proj = tmp_path / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_archive").mkdir(parents=True)
    import os
    for key in list(os.environ):
        if key.startswith(("HERDR_", "OPENSPEC_", "CLAUDE_")):
            monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proj))
    monkeypatch.setenv("OPENSPEC_ISSUE_CLAIM", "0")
    monkeypatch.chdir(proj)
    return proj


# --- AC-1 ------------------------------------------------------------------

def test_ac1_partial_replaces_ist_fertig():
    wf = _wf()
    line = wf.end_state(_data(), partial=PARTIAL)["line"]
    assert line.startswith(
        f"✅ Erledigt: Teilschritt von #{ISSUE} fertig, das Issue bleibt offen ({PARTIAL})"
    ), line
    assert "ist fertig" not in line, line


def test_ac1_partial_keeps_ausgeliefert_and_deployt():
    wf = _wf()
    line = wf.end_state(_data(ship_status="done"), partial=PARTIAL)["line"]
    assert "Teilschritt" in line and "bleibt offen" in line, line
    assert "ausgeliefert" in line and "ist fertig" not in line, line
    line = wf.end_state(_data(deploy_status="done"), deploy="configured",
                        partial=PARTIAL)["line"]
    assert "Teilschritt" in line and "bleibt offen" in line, line
    assert "deployt" in line and "ist fertig" not in line, line


# --- AC-2 ------------------------------------------------------------------

def test_ac2_without_partial_unchanged():
    wf = _wf()
    expected = wf.END_DONE.format(f"#{ISSUE} ist fertig")
    assert wf.end_state(_data())["line"] == expected
    assert wf.end_state(_data(), partial=None) == wf.end_state(_data())
    for fields, kw in (({"ship_status": "done"}, {}),
                       ({"deploy_status": "done"}, {"deploy": "configured"})):
        assert wf.end_state(_data(**fields), partial=None, **kw) == \
            wf.end_state(_data(**fields), **kw)


def test_ac2_abandoned_no_build_and_open_phase_ignore_partial():
    wf = _wf()
    for data in (_data(status="abandoned"), _data(no_build_reason="nur Doku"),
                 _data(phase="phase5_tdd_red")):
        assert wf.end_state(data, partial=PARTIAL) == wf.end_state(data), data
    assert "abgebrochen" in wf.end_state(_data(status="abandoned"), partial=PARTIAL)["line"]


# --- AC-3 ------------------------------------------------------------------

def test_ac3_partial_note_open_with_open_children():
    ns = _ns()
    from next_suggestion import partial_note  # noqa: PLC0415
    assert ns.partial_note is partial_note
    text = partial_note(_raw())
    assert isinstance(text, str) and text, text
    assert "3" in text and "offen" in text, text


def test_ac3_partial_note_none_cases():
    _ns()
    from next_suggestion import partial_note  # noqa: PLC0415
    cases = {
        "geschlossen": _raw(_done_issue(state="closed")),
        "alles-erledigt": _raw(_done_issue(total=5, completed=5)),
        "keine-unter-issues": _raw(_done_issue(total=0, completed=0)),
        "summary-fehlt": _raw(_done_issue(summary=False)),
        "summary-kaputt": _raw({**_done_issue(summary=False), "sub_issues_summary": "x"}),
        "total-kaputt": _raw({**_done_issue(summary=False),
                              "sub_issues_summary": {"total": "viele", "completed": 1}}),
        "done-fehlt": {"parent": None, "issues": []},
        "done-kaputt": {"done": "kaputt"},
        "raw-none": None,
        "raw-liste": [1, 2],
    }
    for label, raw in cases.items():
        assert partial_note(raw) is None, label


# --- AC-4 ------------------------------------------------------------------

def test_ac4_queue_end_args_has_partial_in_every_path(project, monkeypatch):
    wf = _wf()
    ns = _ns()
    monkeypatch.setattr(ns, "read_cache", lambda *a, **k: None)
    # ohne Auftrag
    monkeypatch.setattr(wf, "read_auftrag", lambda *a, **k: None)
    args = wf.queue_end_args(_data())
    assert "partial" in args and args["partial"] is None, args
    # mit Auftrag
    monkeypatch.setattr(wf, "read_auftrag",
                        lambda *a, **k: {"autark": False, "issues": [], "spur": None})
    monkeypatch.setattr(wf, "auftrag_open_issues", lambda a: [])
    args = wf.queue_end_args(_data())
    assert "partial" in args and args["partial"] is None, args
    # Fehlerpfad

    def boom(*a, **k):
        raise RuntimeError("kaputt")
    monkeypatch.setattr(wf, "_auto_mode_flag", boom)
    args = wf.queue_end_args(_data())
    assert "partial" in args and args["partial"] is None, args


def test_ac4_queue_end_args_partial_from_cache(project, monkeypatch):
    wf = _wf()
    ns = _ns()
    from next_suggestion import partial_note  # noqa: PLC0415
    expected = partial_note(_raw())
    assert expected
    monkeypatch.setattr(ns, "read_cache", lambda *a, **k: _raw())

    def no_net(*a, **k):
        raise AssertionError("queue_end_args darf nicht ins Netz")
    monkeypatch.setattr(ns, "fetch", no_net)
    monkeypatch.setattr(wf, "read_auftrag", lambda *a, **k: None)
    args = wf.queue_end_args(_data())
    assert args.get("partial") == expected, args
    monkeypatch.setattr(wf, "read_auftrag",
                        lambda *a, **k: {"autark": False, "issues": [], "spur": None})
    monkeypatch.setattr(wf, "auftrag_open_issues", lambda a: [])
    args = wf.queue_end_args(_data())
    assert args.get("partial") == expected, args
    line = wf.end_state(_data(), **args)["line"]
    assert "Teilschritt" in line and "bleibt offen" in line, line


# --- AC-5 ------------------------------------------------------------------

def _run_endstate(project, monkeypatch, capsys, fetch_result):
    wf = _wf()
    ns = _ns()
    (project / ".claude" / "workflows" / f"{WF}.json").write_text(json.dumps(_data()))
    (project / ".claude" / "active_workflow").write_text(WF)
    calls = []

    def fake_fetch(root, done, timeout_s=None, scope=None):
        calls.append(done)
        return fetch_result
    monkeypatch.setattr(ns, "fetch", fake_fetch)
    monkeypatch.setattr(wf, "_session_scope", lambda: None)
    monkeypatch.setattr(wf, "_in_herdr_session", lambda: False)
    monkeypatch.setattr(wf, "read_auftrag", lambda *a, **k: None)
    assert not ns.cache_path(project).exists()
    wf.cmd_endstate([])
    out = capsys.readouterr().out
    footer = next((ln[len("FOOTER="):] for ln in out.splitlines()
                   if ln.startswith("FOOTER=")), None)
    return wf, out, footer, calls


def test_ac5_endstate_fetches_and_shows_teilschritt(project, monkeypatch, capsys):
    wf, out, footer, calls = _run_endstate(project, monkeypatch, capsys, _raw())
    assert calls, "fetch wurde bei leerem Cache nicht aufgerufen"
    assert footer is not None, out
    assert "Teilschritt" in footer and "bleibt offen" in footer, out
    assert f"#{ISSUE} ist fertig" not in footer, out


def test_ac5_endstate_without_net_unchanged(project, monkeypatch, capsys):
    wf, out, footer, calls = _run_endstate(project, monkeypatch, capsys, None)
    assert footer == wf.END_DONE.format(f"#{ISSUE} ist fertig"), out
