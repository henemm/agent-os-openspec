"""#741 — Sperren-Messung vervollständigen, Worktree-Pflicht entschärfen.

Spec: docs/specs/fast/fix-741-sperren-messung.md
"""
import contextlib
import importlib.util
import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tests"))

import hook_utils  # noqa: E402
import session_singleton_guard as ssg  # noqa: E402

LOG_REL = Path(".claude") / "gate-events.jsonl"
WORKFLOW_PY = str(HOOKS_DIR / "workflow.py")


def _git(args, cwd):
    subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True, text=True)


def _lines(path):
    if not path.exists():
        return []
    return [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


@pytest.fixture
def repo_and_worktree(tmp_path, monkeypatch):
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    monkeypatch.delenv("CLAUDE_TOOL_INPUT", raising=False)
    main = tmp_path / "main_repo"
    main.mkdir()
    _git(["init", "-b", "main"], main)
    _git(["config", "user.email", "t@example.invalid"], main)
    _git(["config", "user.name", "T"], main)
    _git(["config", "commit.gpgsign", "false"], main)
    (main / "README.md").write_text("base\n")
    _git(["add", "-A"], main)
    _git(["commit", "-m", "init"], main)
    wt = tmp_path / "worktrees" / "fix-741"
    _git(["worktree", "add", str(wt), "-b", "fix-741"], main)
    return main, wt


def _real_block(reason):
    with contextlib.redirect_stderr(io.StringIO()):
        with pytest.raises(SystemExit) as exc:
            hook_utils.block(reason, hook="test_741_gate", tool="Edit",
                             command_excerpt="src/app.py")
    return int(exc.value.code or 0)


# --- Teil 1: Messdaten überleben den Worktree --------------------------------

def test_worktree_block_is_also_written_to_main_log(repo_and_worktree, monkeypatch):
    main, wt = repo_and_worktree
    monkeypatch.chdir(wt)
    assert _real_block("BLOCKED: 741 probe") == 2
    assert len(_lines(wt / LOG_REL)) == 1
    main_lines = _lines(main / LOG_REL)
    assert len(main_lines) == 1
    assert json.loads(main_lines[0])["reason"] == "BLOCKED: 741 probe"


def test_main_repo_session_logs_exactly_once(repo_and_worktree, monkeypatch):
    main, _wt = repo_and_worktree
    monkeypatch.chdir(main)
    assert _real_block("BLOCKED: 741 main") == 2
    assert len(_lines(main / LOG_REL)) == 1


def test_foreign_project_does_not_reach_main_log(repo_and_worktree, tmp_path, monkeypatch):
    main, wt = repo_and_worktree
    other = tmp_path / "other"
    other.mkdir()
    monkeypatch.chdir(wt)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(other))
    assert _real_block("BLOCKED: 741 foreign") == 2
    assert _lines(main / LOG_REL) == []
    assert _lines(wt / LOG_REL) == []
    assert len(_lines(other / LOG_REL)) == 1



# --- Teil 3: Worktree-Pflicht lässt workflow.py-Verwaltung durch -------------

@pytest.fixture
def main_guard(tmp_path, monkeypatch):
    monkeypatch.setattr(ssg, "_has_override_token", lambda: False)
    monkeypatch.setattr(ssg, "_locks_dir", lambda: tmp_path / "locks")
    monkeypatch.setattr(hook_utils, "find_project_root", lambda: tmp_path)
    monkeypatch.setattr(hook_utils, "find_worktree_root", lambda: None)
    (tmp_path / ".git").mkdir()
    return tmp_path


def _guard(tool, cwd, command=None, file_path=None):
    ti = {}
    if command is not None:
        ti["command"] = command
    if file_path is not None:
        ti["file_path"] = file_path
    payload = {"session_id": "s1", "cwd": str(cwd), "tool_name": tool, "tool_input": ti}
    try:
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            ssg._do_guard(payload)
    except SystemExit as e:
        return int(e.code or 0)
    return 0


@pytest.mark.parametrize("sub", ["queue add 1", "queue add 741 --autark --note 'x y'",
                                 "claim status", "status", "context", "resume fix-1",
                                 "waiting --clear", "handoff --same --start", "endstate",
                                 "chain 50-implement"])
def test_workflow_admin_commands_allowed_in_main(main_guard, sub):
    assert _guard("Bash", main_guard, f"python3 {WORKFLOW_PY} {sub}") == 0


@pytest.mark.parametrize("cmd", [
    f"python3 {WORKFLOW_PY} queue add 1; rm x",
    f"python3 {WORKFLOW_PY} status && ls",
    f"python3 {WORKFLOW_PY} status $(id)",
    f"python3 {WORKFLOW_PY} set-field spec_approved true",
    f"python3 {WORKFLOW_PY} phase phase6_implement",
    f"python3 {WORKFLOW_PY}",
    "python3 /tmp/evil/workflow.py status",
    "python3 evil.py status",
    "bash workflow.py status",
])
def test_other_commands_still_blocked_in_main(main_guard, cmd):
    assert _guard("Bash", main_guard, cmd) == 2


# --- #1726: Sitzung im Hauptordner schliesst sich selbst und meldet sich ab ---

@pytest.mark.parametrize("sub", [
    "close-self", "close-self --same --delay 20", "close-self 2>&1", "close-self 2>&1 | tail -2",
    "close-self | tail -n 3", "claim status 2>&1 | head -5",
    "melden mbp/t1 'fertig; A & B > C, kostet 5 $ (Rest)'",
    'melden mbp/t1 "#1 fertig; Zeile 1\nZeile 2" 2>&1 | tail -1',
])
def test_close_self_and_melden_allowed_in_main_1726(main_guard, sub):
    assert _guard("Bash", main_guard, f"python3 {WORKFLOW_PY} {sub}") == 0


@pytest.mark.parametrize("rel", [
    "cache/henemm-private/agent-os-openspec/4.1.0/core/hooks",
    "marketplaces/henemm-private/core/hooks",
])
def test_installed_plugin_copy_allowed_with_tilde_1726(main_guard, monkeypatch, rel):
    monkeypatch.setenv("HOME", str(main_guard))
    hooks = main_guard / ".claude" / "plugins" / rel
    hooks.mkdir(parents=True)
    (hooks / "workflow.py").write_text("")
    assert _guard("Bash", main_guard,
                  f"python3 ~/.claude/plugins/{rel}/workflow.py close-self 2>&1 | tail -2") == 0
    assert _guard("Bash", main_guard, f"python3 {hooks}/workflow.py close-self") == 0
    assert _guard("Bash", main_guard, f"python3 {hooks}/andere.py close-self") == 2


@pytest.mark.parametrize("sub", [
    "close-self; rm x", "close-self && rm x", "close-self\nrm x", "close-self > datei",
    "close-self | sh", "close-self | tail -2; rm x", "close-self | tail -2 datei",
    'melden t1 "$(rm x)"', 'melden t1 "`rm x`"', "melden t1 \\'; rm x; \\'",
])
def test_close_self_with_extra_commands_blocked_1726(main_guard, sub):
    assert _guard("Bash", main_guard, f"python3 {WORKFLOW_PY} {sub}") == 2


@pytest.mark.parametrize("cmd", [
    "hc send t1 'fertig; A & B'", 'hc send mbp/t1 "fertig"', "hc send --force t1 'x' 2>&1 | tail -2",
    f"python3 {WORKFLOW_PY} aufraeumen --dry-run",
])
def test_hc_send_and_aufraeumen_allowed_in_main_1734(main_guard, cmd):
    assert _guard("Bash", main_guard, cmd) == 0


@pytest.mark.parametrize("cmd", [
    "hc send t1 'x'; rm x", 'hc send t1 "$(rm x)"', "hc send t1 x > datei", "hc send", "hc kill t2",
    "hc exec --on mbp rm x", "hc send --file x t1 y", "hc sendx t1 y", "hc send t1 x y",
])
def test_other_hc_commands_blocked_in_main_1734(main_guard, cmd):
    assert _guard("Bash", main_guard, cmd) == 2


def test_block_names_the_working_close_command_1726(main_guard, capsys):
    cmd = f"(sleep 15; python3 {WORKFLOW_PY} close-self) >/dev/null 2>&1 &"
    with pytest.raises(SystemExit) as exc:
        ssg._do_guard({"session_id": "s1", "cwd": str(main_guard), "tool_name": "Bash",
                       "tool_input": {"command": cmd}})
    assert exc.value.code == 2
    hint = f"python3 {WORKFLOW_PY} close-self"
    assert hint in capsys.readouterr().err
    assert _guard("Bash", main_guard, hint) == 0


@pytest.mark.parametrize("tool", ["Edit", "Write", "Task", "Agent"])
def test_other_tools_still_blocked_in_main(main_guard, tool):
    assert _guard(tool, main_guard, command=f"python3 {WORKFLOW_PY} status",
                  file_path="x.py") == 2


# --- Teil 4: gate_audit ------------------------------------------------------

_spec = importlib.util.spec_from_file_location(
    "gate_audit", REPO_ROOT / "scripts" / "gate_audit.py")
gate_audit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate_audit)


def _ev(minute, hook="bash_gate", reason="Direct state file manipulation", sid="s1"):
    return {"ts": f"2026-12-05T10:{minute:02d}:00+00:00", "hook": hook, "tool": "Bash",
            "reason": reason, "command_excerpt": "x", "session_id": sid}


def _write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")


def test_load_deduplicates_events_in_main_and_worktree_log(tmp_path):
    rows = [_ev(1), _ev(2)]
    _write(tmp_path / "main" / LOG_REL, rows)
    _write(tmp_path / "wt" / LOG_REL, rows + [_ev(3)])
    events, _ = gate_audit.load(gate_audit.find_logs([str(tmp_path)]), None)
    assert len(events) == 3


def test_report_contains_candidate_table(tmp_path):
    rows = [_ev(i) for i in range(5)] + [_ev(6, hook="session_singleton_guard",
                                            reason="Haupt-Repo-Schreibzugriff blockiert", sid="s2")]
    _write(tmp_path / "p" / LOG_REL, rows)
    events, broken = gate_audit.load(gate_audit.find_logs([str(tmp_path)]), None)
    text = gate_audit.report(events, broken, 15, 10, 3)
    assert "Rückbau-Kandidaten" in text
    line = next(ln for ln in text.splitlines()
                if ln.startswith("|") and "bash_gate" in ln and "Direct state" in ln
                and "| 5 |" in ln)
    assert line
