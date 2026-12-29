"""Vorgängerin schließen: Pflichtschritt und beharrliches Aufräumen (Issue #706).

Spec: docs/specs/fast/fix-706-vorgaengerin-schliessen.md (AC-1 bis AC-9).

#1386: geprüft wird nur noch der Weg der neuen App; `hc` ist der Stub mit Terminal-Welt aus
tests/test_herdr_app_uebergabe_1116.py (`hc get`/`hc read` lesen sie, `hc kill` beendet).
"""

import json
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import _handoff, _parse  # noqa: E402
from test_handoff_ort_585 import HOOKS_DIR  # noqa: E402
from test_handoff_tab_694 import WAIT, YOU  # noqa: E402
from test_herdr_app_uebergabe_1116 import CLAUDE, ENV_KEY, SHELL, App  # noqa: E402

# #1386: Weg der neuen App. `hc` ist der Stub aus tests/test_herdr_app_uebergabe_1116.py mit
# Terminal-Welt (`hc get`/`hc read` lesen sie, `hc kill` beendet ein Terminal); die Varianten
# des alten herdr (`agent wait`, `pane get`, `workspace close`) sind entfernt.
PREV, ME = "t4", "t77"


def _world(tmp_path: Path, name: str, *, evidence: "str | None" = None, status="idle",
           text: str = f"x\n{YOU}\n", me: bool = True) -> "tuple[App, dict]":
    """App-Welt + Umgebung der Nachfolgerin `ME`; `evidence`: None|state|archive|auftrag|env."""
    app = App(tmp_path / name, auftrag=evidence == "auftrag")
    welt = {PREV: dict(CLAUDE, status={"state": status} if status else None, text=text)}
    if me:
        welt[ME] = CLAUDE
    app.welt(welt)
    env = app.umwelt(ME)
    claude = app.proj / ".claude"
    if evidence in ("state", "archive"):
        base = claude / "workflows" / ("_archive" if evidence == "archive" else "")
        (base / "feat-913.json").write_text(json.dumps(
            {"name": "feat-913", "current_phase": "phase8_complete",
             "handed_over_panes": ["t8", PREV]}))
    elif evidence == "auftrag":
        data = json.loads((claude / "auftrag.json").read_text())
        data["handoff"] = {"issue": 548, "mode": "herdr", "at": "2026-12-11T10:00:00Z",
                           "pane": PREV}
        (claude / "auftrag.json").write_text(json.dumps(data))
    elif evidence == "env":
        env[ENV_KEY] = PREV
    return app, env


def _cmd(app: App, timeout_ms: str) -> list:
    return [sys.executable, str(app.proj / ".claude/hooks/herdr_bridge.py"), "handoff-cleanup",
            PREV, "--grace", "0", "--retry", "0.05", "--timeout-ms", timeout_ms]


def _runner(app: App, env: dict, timeout_ms="8000"):
    t0 = time.monotonic()
    res = subprocess.run(_cmd(app, timeout_ms), capture_output=True, text=True, env=env,
                         cwd=str(app.proj), timeout=60)
    assert (res.returncode, res.stdout, res.stderr) == (0, "", "")
    return time.monotonic() - t0


def _kills(app: App) -> list:
    return [c[2] for c in app.calls("hc", "kill")]


def _log(app: App) -> str:
    path = app.proj / ".claude" / "herdr_plan_pane.log"
    return path.read_text(encoding="utf-8") if path.exists() else ""


# --- AC-5 / AC-6: letzte Marke ❗ (Protokoll w70:p1, w8D:p1) -------------------

@pytest.mark.parametrize("evidence", ["state", "archive", "auftrag", "env"])
def test_alarm_mark_with_evidence_closes(tmp_path, evidence):
    """AC-5: `letzte Marke '❗', nichts geschlossen` darf es mit belegter Übergabe nicht geben."""
    app, env = _world(tmp_path, "p", evidence=evidence)
    _runner(app, env)
    assert _kills(app) == [PREV], _log(app)


def test_alarm_mark_without_evidence_keeps_watching(tmp_path):
    """AC-6: ohne Beleg nicht schließen, aber weiter beobachten; der Log wächst nicht je
    Runde; mit ⏳ als letzter Marke wird geschlossen."""
    app, env = _world(tmp_path, "never")
    _runner(app, env, timeout_ms="1500")
    assert _kills(app) == []
    assert len(app.calls("hc", "read")) >= 2, "nur einmal geprüft"
    assert _log(app).count("letzte Marke") <= 2, "Log wird je Runde vollgeschrieben"

    app, env = _world(tmp_path, "wait", text=f"x\n{WAIT}\n")
    _runner(app, env)
    assert _kills(app) == [PREV], _log(app)


# --- AC-7: working, beendetes Claude, blocked --------------------------------------

def test_cleanup_survives_protocol_cases(tmp_path):
    """Erst arbeitet sie, dann ruht sie: weiter beobachten, dann schließen; ein beendetes
    Claude (nur noch die Shell) wird ebenfalls geschlossen."""
    app, env = _world(tmp_path, "working", evidence="state", status="working")
    with subprocess.Popen(_cmd(app, "20000"), env=env, cwd=str(app.proj)) as run:
        try:
            time.sleep(1.0)
            assert _kills(app) == [], app.calls()
            app.welt({PREV: dict(CLAUDE, status={"state": "idle"}, text=f"{YOU}\n"),
                      ME: CLAUDE})
            run.wait(timeout=30)
        finally:
            run.kill()
    assert _kills(app) == [PREV], _log(app)

    app, env = _world(tmp_path, "ended", evidence="state")
    app.welt({PREV: dict(SHELL, text=f"{YOU}\n"), ME: CLAUDE})
    _runner(app, env)
    assert _kills(app) == [PREV], _log(app)


@pytest.mark.parametrize("status", ["blocked", "working", None])
def test_busy_or_asking_predecessor_is_never_closed(tmp_path, status):
    app, env = _world(tmp_path, str(status), evidence="env", status=status, text=f"{WAIT}\n")
    _runner(app, env, timeout_ms="1200")
    assert _kills(app) == []
    assert "Frist" in _log(app), _log(app)


# --- AC-8: Ende ohne Schließen ---------------------------------------------------

def test_watch_ends_when_a_side_is_gone(tmp_path):
    app, env = _world(tmp_path, "prev_gone", evidence="state")
    app.welt({ME: CLAUDE})
    assert _runner(app, env, timeout_ms="30000") < 15 and _kills(app) == []
    assert "existiert nicht mehr" in _log(app) and PREV in _log(app), _log(app)

    app, env = _world(tmp_path, "me_gone", evidence="state", me=False)
    assert _runner(app, env, timeout_ms="30000") < 15 and _kills(app) == []
    assert "Nachfolgerin" in _log(app) and "existiert nicht mehr" in _log(app), _log(app)
    assert not list((app.proj / ".claude").glob("herdr_handoff_cleanup_*.lock"))


# --- AC-3 / AC-4: `handoff --close-prev` ---------------------------------------------
# Schliessen, Nachpruefung und Verweigerung (working, blocked, kein Beleg, eigene Sitzung)
# pruefen tests/test_herdr_app_uebergabe_1116.py, den Aufruf per ssh ohne eigene Sitzung
# tests/test_issue_1382_schliessen_ssh.py.

def test_close_prev_refuses_without_target(tmp_path):
    app, env = _world(tmp_path, "no_target")
    res = _handoff(app.proj, "--close-prev", "--timeout-ms", "700", "--grace", "0",
                   "--retry", "0.05", env=env)
    assert "Traceback" not in res.stderr, res.stderr
    lines = res.stdout.splitlines()
    assert lines[:1] == ["CLOSED=no"] and res.returncode == 1, (res.stdout, res.stderr)
    assert lines[1].startswith("REASON=") and "Pane" in lines[1], lines
    assert _kills(app) == []


# --- AC-1 / AC-2: Pflichtschritt im Starttext ------------------------------------------

def _step_one(prompt: str) -> str:
    steps = [l for l in prompt.splitlines() if re.match(r"\d+\. ", l)]
    assert len(steps) >= 2 and steps[0].startswith("1. "), prompt
    assert "Vorgänger" in steps[0] and "schlie" in steps[0].lower(), steps[0]
    assert "CLOSED=yes" in steps[0], steps[0]
    assert "Rückfall" not in prompt and "bleibt sie offen" not in prompt, prompt
    return steps[0]


def test_next_issue_prompt_has_mandatory_first_step(tmp_path):
    app, env = _world(tmp_path, "next", evidence="auftrag")  # autarker Auftrag: Weg herdr
    _, prompt = _parse(_handoff(app.proj, env=env).stdout)
    step = _step_one(prompt)
    m = re.search(r"`python3 (\S+)/workflow\.py handoff --close-prev (\S+)`", step)
    assert m and m.group(2) == ME, step
    # absoluter Pfad: nur so erlaubt ihn der Sitzungsschutz im Haupt-Ordner
    assert Path(m.group(1)).is_absolute(), step


def test_same_prompt_has_mandatory_first_step():
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow
    for auftrag in (None, {"issues": [{"n": 706, "status": "open"}], "autark": True}):
        prompt = workflow.handoff_same_prompt("fix-706", 706, "/50-implement #706", auftrag,
                                              "core/hooks", PREV)
        step = _step_one(prompt)
        assert f"`python3 core/hooks/workflow.py handoff --close-prev {PREV}`" in step, step
        assert prompt.index("1. ") < prompt.index("Lies den Stand am Issue #706")
        assert "waiting --clear" not in prompt and "workflow.py resume" not in prompt, prompt


def test_source_host_from_config(monkeypatch):
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow
    ort = {"starter": "/x", "projekt": "p", "quelle": "henemm"}
    monkeypatch.setattr(workflow, "trusted_config", lambda: {"autonomy": {"handoff_ort": ort}})
    assert workflow._handoff_ort_cfg()["quelle"] == "henemm"
    for bad in ("-oProxyCommand=x", "a b", "", 7, None):
        ort["quelle"] = bad
        quelle = workflow._handoff_ort_cfg()["quelle"]
        assert quelle and quelle != bad and re.fullmatch(r"[a-z0-9][a-z0-9._-]*", quelle)
