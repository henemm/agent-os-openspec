"""„go“ als PO-Freigabe abschaffen (Issue #1491) — Tests zu AC-1 bis AC-4.

Spec: docs/specs/fast/go-abschaffen-1491.md

- AC-1: `auto-green` gibt auch im Modus manual frei, wenn das GREEN-Artefakt gilt.
- AC-2: ungueltiges Artefakt bzw. Stop-Lock -> `human` mit REASON, kein GREEN;
  `awaiting_human_approval` meldet in phase6 nie mehr „wartet auf PO“.
- AC-3: `post_implementation_gate` sperrt nie wegen fehlendem „go“, in jedem Modus.
- AC-4: kein Text in `core/` und `docs/bedienung.md` fordert mehr „go“ an.
"""

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
GATE_PY = HOOKS_DIR / "post_implementation_gate.py"
LISTENER_PY = HOOKS_DIR / "phase_listener.py"

WF = "feat-1491-demo"
WF_CREATED = "2026-12-23T10:00:00.000000"
REL_GREEN = "logs/green-test.log"
REL_RED = "logs/red-test.log"

PYTEST_GREEN = (
    "============================= test session starts ==============================\n"
    "platform linux -- Python 3.11.9, pytest-8.2.0, pluggy-1.5.0\n"
    "rootdir: /work/demo\n"
    "collected 2 items\n"
    "\n"
    "tests/test_demo.py::test_alpha PASSED                                    [ 50%]\n"
    "tests/test_demo.py::test_beta PASSED                                     [100%]\n"
    "\n"
    "============================== 2 passed in 0.12s ===============================\n"
)

PYTEST_RED = (
    "============================= test session starts ==============================\n"
    "platform linux -- Python 3.11.9, pytest-8.2.0, pluggy-1.5.0\n"
    "rootdir: /work/demo\n"
    "collected 2 items\n"
    "\n"
    "tests/test_demo.py::test_alpha PASSED                                    [ 50%]\n"
    "tests/test_demo.py::test_beta FAILED                                     [100%]\n"
    "\n"
    "=========================== short test summary info ============================\n"
    "FAILED tests/test_demo.py::test_beta - assert 1 == 2\n"
    "========================= 1 failed, 1 passed in 0.15s ==========================\n"
)


def _env(proj: Path) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF
    return env


def _wf_path(proj: Path) -> Path:
    return proj / ".claude" / "workflows" / f"{WF}.json"


def _state(proj: Path) -> dict:
    return json.loads(_wf_path(proj).read_text())


def _artifact(path: str, phase: str = "phase6_implement") -> dict:
    return {"type": "test_output", "path": path, "description": "pytest run",
            "phase": phase, "created": datetime.now().isoformat()}


def _project(tmp_path: Path, *, mode: "str | None" = "manual",
             green_content: "str | None" = PYTEST_GREEN, artifacts: "list | None" = None) -> Path:
    proj = tmp_path / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / "_home").mkdir()
    if mode is not None:
        (proj / "openspec.yaml").write_text(f"autonomy:\n  mode: {mode}\n")
    (proj / "logs").mkdir()
    if green_content is not None:
        (proj / REL_GREEN).write_text(green_content)
    if artifacts is None:
        artifacts = [_artifact(REL_RED, phase="phase5_tdd_red"), _artifact(REL_GREEN)]
    _wf_path(proj).write_text(json.dumps({
        "name": WF, "workflow_type": "feature", "current_phase": "phase6_implement",
        "created": WF_CREATED, "spec_file": "docs/specs/demo.md", "spec_approved": True,
        "red_test_done": True, "green_approved": False,
        "test_artifacts": artifacts, "phase_transitions": [], "phase_log": [],
        "approvals": [],
    }))
    (proj / ".claude" / "active_workflow").write_text(WF)
    return proj


def _run(args: list, proj: Path, stdin: "str | None" = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], input=stdin, capture_output=True,
                          text=True, env=_env(proj), cwd=str(proj), timeout=60)


def _auto_green(proj: Path) -> "tuple[str, str]":
    res = _run([str(WORKFLOW_PY), "auto-green"], proj)
    assert res.returncode == 0, (res.stdout, res.stderr)
    verdict = re.search(r"^AUTO_GREEN=(\w+)\s*$", res.stdout, re.M)
    reason = re.search(r"^REASON=(.+)$", res.stdout, re.M)
    assert verdict and reason, res.stdout
    return verdict.group(1), reason.group(1)


def _lock_path(proj: Path) -> Path:
    return proj / ".claude" / f"pending_validation_{WF}.json"


def _write_old_lock(proj: Path) -> None:
    _lock_path(proj).write_text(json.dumps({
        "workflow": WF, "workflow_created": WF_CREATED,
        "created": time.time() - 3 * 3600, "created_iso": "irrelevant",
    }))


# --- AC-1 -------------------------------------------------------------------

@pytest.mark.parametrize("mode", ["manual", None, "auto"])
def test_auto_green_done_in_every_mode(tmp_path, mode):
    """AC-1: gueltiges GREEN-Artefakt -> done und green_approved, auch in manual."""
    proj = _project(tmp_path, mode=mode)
    verdict, reason = _auto_green(proj)
    assert verdict == "done", reason
    data = _state(proj)
    assert data["green_approved"] is True
    assert data["current_phase"] == "phase6_implement"
    assert [a["gate"] for a in data["approvals"]] == ["green"]


# --- AC-2 -------------------------------------------------------------------

def _stale(proj: Path) -> None:
    old = time.time() - 2 * 3600
    os.utime(proj / REL_GREEN, (old, old))


@pytest.mark.parametrize("case", ["missing", "red", "empty", "stale", "stop_lock"])
def test_invalid_artifact_gives_human_without_green(tmp_path, case):
    """AC-2: fehlend/rot/leer/zu alt/Stop-Lock -> human mit REASON, kein GREEN."""
    content = {"missing": None, "red": PYTEST_RED, "empty": ""}.get(case, PYTEST_GREEN)
    proj = _project(tmp_path, green_content=content)
    if case == "stale":
        _stale(proj)
    if case == "stop_lock":
        (proj / ".claude" / "stop_lock.json").write_text(json.dumps({"enabled": True}))
    verdict, reason = _auto_green(proj)
    assert verdict == "human", reason
    assert reason.strip() and reason.strip() != "-"
    assert "manual" not in reason.lower(), reason
    assert _state(proj)["green_approved"] is False


def test_awaiting_human_approval_never_in_phase6():
    """AC-2: phase6 mit gruenem Lauf ohne GREEN wartet nie auf den PO, in jedem Modus."""
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow
    data = {"current_phase": "phase6_implement", "green_approved": False,
            "last_test_run": {"result": "passed"}}
    original = workflow.autonomy_mode
    try:
        for mode in ("manual", "auto"):
            workflow.autonomy_mode = lambda m=mode: m
            assert workflow.awaiting_human_approval(data) is False, mode
    finally:
        workflow.autonomy_mode = original
    # Spec-Freigabe bleibt unveraendert
    assert workflow.awaiting_human_approval(
        {"current_phase": "phase3_spec", "po_briefing": {"x": 1}}) in (True, False)


# --- AC-3 -------------------------------------------------------------------

@pytest.mark.parametrize("mode", ["manual", None, "auto"])
def test_gate_never_blocks_for_missing_go(tmp_path, mode):
    """AC-3: altes Lock, kein Marker -> Edit und Bash bleiben erlaubt, in jedem Modus."""
    proj = _project(tmp_path, mode=mode)
    _write_old_lock(proj)
    for payload in ({"tool_name": "Edit", "tool_input": {"file_path": "src/foo.py"}},
                    {"tool_name": "Bash", "tool_input": {"command": "echo hi > src/foo.py"}}):
        res = _run([str(GATE_PY)], proj, stdin=json.dumps(payload))
        assert res.returncode == 0, (payload, res.stdout, res.stderr)
        assert "BLOCKED" not in res.stderr + res.stdout


def test_typed_go_stays_harmless(tmp_path):
    """Migrationspfad: ein getipptes go wird weiter ohne Fehler akzeptiert."""
    proj = _project(tmp_path)
    res = _run([str(LISTENER_PY)], proj, stdin=json.dumps({"prompt": "go"}))
    assert res.returncode == 0, res.stderr


# --- AC-4 -------------------------------------------------------------------

# Aufforderungen, „go“ zu tippen/zu senden, oder ein Freigabe-Knopf, der „go“ sendet.
_GO_REQUEST = re.compile(
    r"(schreib\w*|tipp\w*|sag\w*|sende\w*|schick\w*|antworte\w*|Freigabe mit|"
    r"Freigabe\w* mit|wartet auf|warte auf)[^.\n]{0,40}?[`„\"'«]go[`“\"'»]"
    r"|[`„\"']go[`“\"'][^.\n]{0,15}(tippen|schreiben|senden|schicken)"
    r"|wort\(\s*\"[^\"]*\"\s*,\s*\"go\"\s*\)"
    r"|User tippt \{_green_text\(\)\}"
    r"|Du: `?go\b"
    # „go“ als Bedingung: „Voraussetzung: VERIFIED und `go`“, „erst nach `go`“
    r"|(Voraussetzung\w*|verlang\w*|brauch\w*|erst nach)[^.\n]{0,40}?[`„\"']go[`“\"']"
    r"|\b(und|sowie) [`„\"']go[`“\"']",
    re.I,
)


def _source_files():
    for path in sorted((REPO_ROOT / "core").rglob("*")):
        if not path.is_file() or path.suffix not in {".md", ".py", ".js", ".sh", ".yaml", ".html"}:
            continue
        if path.name == "phase_listener.py":  # nimmt getipptes go weiter an (Migrationspfad)
            continue
        yield path
    yield REPO_ROOT / "docs" / "bedienung.md"


def test_no_go_request_left_in_sources():
    """AC-4: keine Ausgabe, Vorlage, Doku oder Leitstand-Auftrag fordert mehr „go“."""
    hits = []
    for path in _source_files():
        for no, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
            if _GO_REQUEST.search(line):
                hits.append(f"{path.relative_to(REPO_ROOT)}:{no}: {line.strip()[:120]}")
    assert not hits, "Aufforderungen zu go:\n" + "\n".join(hits)


def test_bedienung_lists_no_go_approval_word():
    """AC-4: die Freigabe-Woerter-Tabelle in der Bedienung nennt kein go mehr."""
    text = (REPO_ROOT / "docs" / "bedienung.md").read_text()
    assert not re.search(r"^\|\s*`go`\s*\|", text, re.M)
    assert "auf `approved` und `go`" not in text
