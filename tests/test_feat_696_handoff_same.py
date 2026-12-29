"""Frische Sitzung am Phasenwechsel innerhalb eines Issues (Issue #696, Epic #649).

Spec: docs/specs/feat-696-handoff-phasenwechsel.md (AC-1 bis AC-16).

Vertraege aus der Spec (Implementation Details), gegen die diese Tests pruefen:
- `workflow.py context` gibt vor der weiterhin letzten Zeile `CONTEXT_STOP=` die Zeile
  `CONTEXT_HANDOFF=on|off` aus; `on` nur bei Budget an, Messung der EIGENEN Sitzung >=
  wirksamer Schwelle, Autonomie `auto`, nicht Cloud, Herdr-Pane und `claude` im PATH.
- `workflow.py handoff --same [--start]`: `HANDOFF=herdr|none`, `NEXT=<Folgebefehl inkl. #N>|none`,
  bei `--start` `STARTED=yes|no|already` (+ `REASON=` bei no) und der Startauftrag zwischen
  `PROMPT_BEGIN`/`PROMPT_END`. cwd der neuen Sitzung ist `git rev-parse --show-toplevel`.
  Vermerk `handoff_same = {phase, next, at}` und `waiting_on` im Workflow-State nach Erfolg.
  `--same --mark` ist ein Usage-Fehler (Exit 1).

Kein Netz: `herdr` ist das Fake-Binary aus tests/test_handoff_tab_694.py, das jeden Aufruf
protokolliert. workflow.py laeuft als Subprozess aus einer Hook-Kopie im tmp-Projekt.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import (  # noqa: E402
    COMMANDS_DIR, HOOKS_DIR, REPO_ROOT, SKILLS_DIR, WF,
    _assert_iso, _auftrag_file, _calls, _env, _git, _handoff, _kv, _of, _parse, _project,
    _rest_issues,
)
from test_handoff_tab_694 import ENV_KEY, _briefs, _fake  # noqa: E402
from test_herdr_app_uebergabe_1116 import ICH, App  # noqa: E402
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)

BUDGET = "context_budget:\n  enabled: true\n  clear_threshold_tokens: 100000\n"
BUDGET_OFF = "context_budget:\n  enabled: false\n  clear_threshold_tokens: 100000\n"
OVER = 150_000
UNDER = 50_000
BASELINE = 20_000
SID = "sid-696"
NEXT = "/50-implement #547"
STATE_RED_DONE = {"current_phase": "phase5_tdd_red", "red_test_done": True}
HANDOFF_NOTE_696 = "Diese Sitzung setzt den Workflow mit frischem Kontext fort (#696)"


# --- Helpers ---------------------------------------------------------------

def _state_file(proj: Path) -> Path:
    return proj / ".claude" / "workflows" / f"{WF}.json"


def _state(proj: Path) -> dict:
    return json.loads(_state_file(proj).read_text())


def _set_state(proj: Path, **fields) -> None:
    data = _state(proj)
    data.update(fields)
    _state_file(proj).write_text(json.dumps(data))


def _wf_project(root: Path, *, auftrag: bool = False, config: "str | None" = None,
                **state) -> Path:
    """tmp-Projekt mit aktivem Workflow #547; Default: RED fertig -> Folgebefehl /50-implement."""
    proj = _project(root, auftrag=auftrag, config=config, phase="phase5_tdd_red")
    _set_state(proj, **(state or STATE_RED_DONE))
    return proj


def _ctx_env(proj: Path, *, session: "str | None" = SID, **kw) -> dict:
    env = _env(proj, **kw)
    env.pop("CLAUDE_CONFIG_DIR", None)
    if session is not None:
        env["CLAUDE_CODE_SESSION_ID"] = session
    return env


def _write_usage(proj: Path, tokens: int, session: str = SID) -> Path:
    path = proj / ".claude" / "context_usage" / f"{session}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"session_id": session, "tokens": tokens,
                                "baseline_tokens": BASELINE,
                                "at": "2026-11-26T10:00:00", "announced_bucket": 0}))
    return path


def _context(proj: Path, env: dict, cwd: "Path | None" = None):
    return subprocess.run([sys.executable, str(proj / ".claude" / "hooks" / "workflow.py"),
                           "context"], cwd=str(cwd or proj), env=env, capture_output=True,
                          text=True, timeout=60)


def _ctx_lines(proj: Path, env: dict) -> "list[str]":
    res = _context(proj, env)
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert "Traceback" not in res.stderr, res.stderr
    return [l for l in res.stdout.splitlines() if l.strip()]


def _full_env(proj: Path, herdr: Path, **extra) -> dict:
    """Alle Voraussetzungen fuer den Weg herdr: auto, nicht Cloud, Pane, claude."""
    return _ctx_env(proj, claude=True, herdr=herdr, **extra)


def _app(root: Path, *, auftrag: bool = False, config: "str | None" = None, **state) -> App:
    """Wie `_wf_project`, aber mit Stub-Umgebung der neuen Herdr-App (#1385)."""
    app = App(root, auftrag=auftrag, config=config)
    _set_state(app.proj, **(state or STATE_RED_DONE))
    return app


def _app_env(app: App, me: str = ICH, **extra) -> dict:
    """Weg herdr in der neuen App: auto, nicht Cloud, Terminal `me`, claude, eigene Sitzung."""
    env = app.umwelt(me=me, CLAUDE_CODE_SESSION_ID=SID, **extra)
    env.pop("CLAUDE_CONFIG_DIR", None)
    return env


def _space_new(app: App) -> dict:
    """Argument des einzigen `herdr-app do space.new`-Aufrufs."""
    calls = app.calls("herdr-app")
    assert len(calls) == 1 and calls[0][1:3] == ["do", "space.new"], app.calls()
    return json.loads(calls[0][3])


def _same(proj: Path, *args: str, env: dict, cwd: "Path | None" = None):
    return subprocess.run(
        [sys.executable, str(proj / ".claude" / "hooks" / "workflow.py"), "handoff", "--same",
         *args], capture_output=True, text=True, env=env, cwd=str(cwd or proj), timeout=60)


def _no_start(proj: Path, label="") -> None:
    calls = _calls(proj)
    for kind in ("tab create", "pane split", "pane run"):
        assert _of(calls, kind) == [], (label, kind, calls)


# --- AC-1 -------------------------------------------------------------------

def test_context_handoff_on_when_all_conditions_hold(tmp_path):
    """AC-1: alle Bedingungen erfuellt -> CONTEXT_HANDOFF=on direkt vor CONTEXT_STOP=."""
    proj = _wf_project(tmp_path / "p", config=BUDGET)
    herdr = _fake(tmp_path / "p")
    _write_usage(proj, OVER)
    lines = _ctx_lines(proj, _full_env(proj, herdr))
    assert lines[-1].startswith("CONTEXT_STOP="), lines
    assert "CONTEXT_HANDOFF=on" in lines, lines
    assert lines[-2] == "CONTEXT_HANDOFF=on", lines
    # bisherige Zeilen unveraendert (Auto-Modus, Schnitt an, kein Halt)
    rest = [l for l in lines if not l.startswith("CONTEXT_HANDOFF=")]
    assert [l.split("=", 1)[0] for l in rest] == [
        "CONTEXT_TOKENS", "CONTEXT_CUT", "CONTEXT_THRESHOLD", "CONTEXT_REASON",
        "CONTEXT_STOP"], rest
    assert _kv(rest, "CONTEXT_TOKENS") == str(OVER), rest
    assert _kv(rest, "CONTEXT_CUT") == "on", rest
    assert re.fullmatch(r"\d+", _kv(rest, "CONTEXT_THRESHOLD") or ""), rest
    assert int(_kv(rest, "CONTEXT_THRESHOLD")) <= OVER, rest
    assert _kv(rest, "CONTEXT_REASON") == "AUTO_NO_CLEAR", rest
    assert _kv(rest, "CONTEXT_STOP") == "off", rest
    assert sum(1 for l in lines if l.startswith("CONTEXT_HANDOFF=")) == 1, lines


# --- AC-2 -------------------------------------------------------------------

def test_context_handoff_off_matrix(tmp_path):
    """AC-2: je eine Abweichung -> CONTEXT_HANDOFF=off, Exit 0, CONTEXT_STOP= bleibt letzte Zeile."""
    cases = ("under", "budget_off", "manual", "remote", "no_pane", "no_claude", "measure_error")
    for name in cases:
        proj = _wf_project(tmp_path / name, config=BUDGET_OFF if name == "budget_off" else BUDGET)
        herdr = _fake(tmp_path / name)
        if name == "measure_error":
            path = _write_usage(proj, OVER)
            path.write_text("{kaputt")
        else:
            # #739: "under" heisst auch Wachstum unter 20000 (sonst Wechsel an der Grenze)
            _write_usage(proj, BASELINE + 5_000 if name == "under" else OVER)
        kw = dict(claude=name != "no_claude", herdr=None if name == "no_pane" else herdr,
                  autonomy="manual" if name == "manual" else "auto", remote=name == "remote")
        env = _ctx_env(proj, **kw)
        res = _context(proj, env)
        assert res.returncode == 0, (name, res.stdout, res.stderr)
        assert "Traceback" not in res.stderr, (name, res.stderr)
        lines = [l for l in res.stdout.splitlines() if l.strip()]
        assert lines and lines[-1].startswith("CONTEXT_STOP="), (name, lines)
        assert _kv(lines, "CONTEXT_HANDOFF") == "off", (name, lines)
        assert lines[-2] == "CONTEXT_HANDOFF=off", (name, lines)


# --- AC-3 -------------------------------------------------------------------

def test_context_handoff_off_for_foreign_measurement(tmp_path):
    """AC-3: nur die Messdatei einer fremden Sitzung ueber der Schwelle -> CONTEXT_HANDOFF=off."""
    proj = _wf_project(tmp_path / "p", config=BUDGET)
    herdr = _fake(tmp_path / "p")
    _write_usage(proj, OVER, session="fremde-sitzung")
    lines = _ctx_lines(proj, _full_env(proj, herdr))
    # Rueckfall auf die juengste Messdatei greift fuer CONTEXT_TOKENS/CUT weiterhin
    assert _kv(lines, "CONTEXT_TOKENS") == str(OVER), lines
    assert _kv(lines, "CONTEXT_CUT") == "on", lines
    assert _kv(lines, "CONTEXT_HANDOFF") == "off", lines
    assert lines[-1].startswith("CONTEXT_STOP="), lines

    # Gegenprobe: dieselbe Lage mit eigener Messdatei -> on
    _write_usage(proj, OVER)
    assert _kv(_ctx_lines(proj, _full_env(proj, herdr)), "CONTEXT_HANDOFF") == "on"


# --- AC-4 -------------------------------------------------------------------

def test_context_handoff_on_with_autark_auftrag_keeps_cut_off(tmp_path):
    """AC-4: offener autarker Auftrag -> HANDOFF=on, CUT=off und REASON=AUTARK unveraendert."""
    proj = _wf_project(tmp_path / "p", config=BUDGET, auftrag=True)
    herdr = _fake(tmp_path / "p")
    _write_usage(proj, OVER)
    lines = _ctx_lines(proj, _ctx_env(proj, claude=True, herdr=herdr))
    assert _kv(lines, "CONTEXT_CUT") == "off", lines
    assert _kv(lines, "CONTEXT_REASON") == "AUTARK", lines
    assert _kv(lines, "CONTEXT_THRESHOLD") is None, lines
    assert _kv(lines, "CONTEXT_HANDOFF") == "on", lines
    assert lines[-2] == "CONTEXT_HANDOFF=on" and lines[-1].startswith("CONTEXT_STOP="), lines


# --- AC-5 -------------------------------------------------------------------


# --- AC-6 -------------------------------------------------------------------

PLAIN_NONE = ["HANDOFF=none", "NEXT=none"]
PLAIN_NONE_START = PLAIN_NONE + ["STARTED=no", "REASON=Weg none"]


def test_same_none_matrix_and_plain_handoff_unchanged(tmp_path):
    """AC-6: Freitext-Folgebefehl, kein Workflow, manual, Cloud, kein Pane, kein claude
    -> `--same --start` meldet HANDOFF=none ohne Start; `handoff` ohne --same wie bisher."""
    cases = ("approval", "no_workflow", "manual", "remote", "no_pane", "no_claude")
    for name in cases:
        if name == "approval":
            proj = _wf_project(tmp_path / name, current_phase="phase3_spec",
                               spec_file="docs/specs/feat-547-x.md")
        else:
            proj = _wf_project(tmp_path / name)
        if name == "no_workflow":
            (proj / ".claude" / "active_workflow").unlink()
        herdr = _fake(tmp_path / name)
        kw = dict(claude=name != "no_claude", herdr=None if name == "no_pane" else herdr,
                  autonomy="manual" if name == "manual" else "auto", remote=name == "remote")
        env = _ctx_env(proj, **kw)
        before = _state_file(proj).read_bytes()

        res = _same(proj, "--start", env=env)
        assert res.returncode == 0, (name, res.stdout, res.stderr)
        lines, _ = _parse(res.stdout)
        assert _kv(lines, "HANDOFF") == "none", (name, res.stdout, res.stderr)
        assert _kv(lines, "STARTED") in ("no", None), (name, res.stdout)
        _no_start(proj, name)
        assert _state_file(proj).read_bytes() == before, (name, "kein Vermerk ohne Start")

        # Ohne --same: Verhalten wie vor der Aenderung (kein Auftrag -> none)
        plain = _handoff(proj, env=env)
        assert plain.returncode == 0, (name, plain.stdout, plain.stderr)
        assert [l for l in plain.stdout.splitlines() if l.strip()] == PLAIN_NONE, (
            name, plain.stdout)
        plain = _handoff(proj, "--start", env=env)
        assert plain.returncode == 0, (name, plain.stdout, plain.stderr)
        assert [l for l in plain.stdout.splitlines() if l.strip()] == PLAIN_NONE_START, (
            name, plain.stdout)
        _no_start(proj, name)


# --- AC-7 -------------------------------------------------------------------

def test_same_with_mark_is_usage_error(tmp_path):
    """AC-7: `--same --mark` -> Exit 1, Usage, kein Start, keine Zustandsaenderung;
    Gegenprobe: `--same` allein ist gueltig."""
    proj = _wf_project(tmp_path / "p", auftrag=True)
    herdr = _fake(tmp_path / "p")
    env = _full_env(proj, herdr)
    ok = _same(proj, env=env)
    assert ok.returncode == 0, ("`--same` allein muss gueltig sein", ok.stdout, ok.stderr)

    state_before = _state_file(proj).read_bytes()
    auftrag_before = _auftrag_file(proj).read_bytes()
    for args in (("--mark", "herdr"), ("--start", "--mark", "herdr"), ("--mark", "cloud")):
        res = _same(proj, *args, env=env)
        assert res.returncode == 1, (args, res.stdout, res.stderr)
        assert "usage" in res.stderr.lower(), (args, res.stderr)
        assert "STARTED=" not in res.stdout and "MARKED=" not in res.stdout, (args, res.stdout)
    _no_start(proj)
    assert _state_file(proj).read_bytes() == state_before
    assert _auftrag_file(proj).read_bytes() == auftrag_before


# --- AC-8 -------------------------------------------------------------------

def _git_commit(repo: Path) -> None:
    _git(repo, "-c", "user.email=t@example.invalid", "-c", "user.name=t",
         "commit", "-q", "--allow-empty", "-m", "init")


# --- AC-9 -------------------------------------------------------------------


# --- AC-10 ------------------------------------------------------------------


# --- AC-11 ------------------------------------------------------------------


# --- AC-12 ------------------------------------------------------------------


# --- AC-13 ------------------------------------------------------------------


# --- AC-14 ------------------------------------------------------------------


# --- AC-15 ------------------------------------------------------------------

def test_skills_and_cloud_agents_in_sync():
    """AC-15 (#1711: Wortlaut der Phasenbefehle entfallen, Rest: keine Drift)."""
    for script in ("sync_skills.py", "sync_cloud_agents.py"):
        res = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / script), "--check"],
                             capture_output=True, text=True, cwd=str(REPO_ROOT), timeout=60)
        assert res.returncode == 0, (script, res.stdout, res.stderr)


# --- AC-16 ------------------------------------------------------------------

def test_docs_changelog_and_version_consistent():
    """AC-16: 80-workflow-Doku beschreibt `handoff --same [--start]` mit HANDOFF/NEXT/STARTED;
    CHANGELOG nennt #696 (#817: Versionen prueft zentral tests/test_readme_version_195.py)."""
    for path in (COMMANDS_DIR / "80-workflow.md", REPO_ROOT / "docs" / "befehle" / "80-workflow.md"):
        text = path.read_text(encoding="utf-8")
        assert "handoff --same" in text, str(path)
        block = "\n".join(p for p in text.split("\n\n") if "--same" in p)
        assert "--start" in block, (str(path), block)
        for key in ("HANDOFF", "NEXT", "STARTED"):
            assert key in block, (str(path), key, block)

    assert_changelog_mentions(696)
