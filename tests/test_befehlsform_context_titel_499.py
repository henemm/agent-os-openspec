"""/10-context mit context_file und robuster Issue-Titel (Issues #499, #500, #492);
die Auto-/clear-Befehlsform (#499 AC-1 bis AC-4) ist mit #663 entfallen.

Spec: docs/specs/fix-499-befehlsform-context-titel.md (AC-5 bis AC-11; AC-12 =
E2E-Skript, AC-13 = Regressionslauf).

#663 (docs/specs/chore-663-rueckbau-autoclear.md): Der Runner (`herdr_bridge.py
auto-clear`) samt `resolve_command_form` ist geloescht. Die Runner-Tests zu AC-1 bis
AC-4 sind ersetzt durch `test_command_form_and_runner_are_gone`; AC-5 prueft nur noch
den Stop-Hook. Stub-Herdr und Hook-Helfer sind lokal (keine Importe aus anderen
Testdateien), Stub-`gh`-Muster aus tests/test_plan_issue_titel_490.py. Jeder Fall laeuft
in einem isolierten Projekt mit `HOME` auf einem Wegwerf-Verzeichnis.

Vertraege, die diese Tests festlegen (die Spec nennt sie nicht exakt):
- Die Cache-Sperre ist eine `fcntl.flock`-Sperre auf `<cache>.lock`
  (Muster `herdr_bridge._pp_flock`).
"""

import fcntl
import json
import os
import stat
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
BRIDGE = HOOKS_DIR / "herdr_bridge.py"

# Auto-/clear nach altem Massstab EIN (frueher aus tests/test_herdr_auto_clear_467.py)
AUTO_ON = ("herdr:\n  auto_clear:\n    enabled: true\n    grace_s: 0\n"
           "    idle_timeout_s: 5\n    announce: true\n")

# Stub-Herdr: protokolliert jeden Aufruf NUL-getrennt in STUB_LOG, Exit 0
STUB_SCRIPT = r"""#!/bin/bash
{ for a in "$@"; do printf '%s\0' "$a"; done; printf '\n'; } >> "$STUB_LOG"
exit 0
"""

PANE = "pane-499"
WF = "fix-999-befehlsform"
PHASE = "phase2_analyse"
SHORT = "/20-analyse #999"
RESET = "/99-reset #999"
AC_LOG = Path(".claude") / "herdr_auto_clear.log"
TITLE_LOG = Path(".claude") / "issue_titles.log"
PLAIN = "Phase sauber abgeschlossen, Stand gesichert."

# Stub-gh: antwortet auf `api repos/.../issues/N` UND `issue view N` (damit AC-9
# am Cache-Verlust scheitert, nicht an der Aufrufform). Titel: ${GH_TITLE} oder
# "Titel <N>". GH_WAIT_UNTIL (epoch) synchronisiert parallele Aufrufe.
GH_STUB = r"""#!/bin/bash
printf '%s\n' "$*" >> "$GH_LOG"
if [ -n "$GH_WAIT_UNTIL" ]; then
  while [ "$(date +%s%N)" -lt "$GH_WAIT_UNTIL" ]; do :; done
fi
if [ -n "$GH_SLEEP" ]; then sleep "$GH_SLEEP"; fi
num=""
for a in "$@"; do
  case "$a" in
    repos/*/issues/*) num="${a##*/}" ;;
    [0-9]*) [ -z "$num" ] && num="$a" ;;
  esac
done
if [ -n "${GH_TITLE+x}" ]; then
  printf '%s\n' "$GH_TITLE"
else
  printf 'Titel %s\n' "$num"
fi
exit "${GH_EXIT:-0}"
"""


# --- Helfer: Projekt, Stub, Hook ----------------------------------------------

def _make_stub(root: Path) -> Path:
    stub = root / "herdr-stub"
    stub.write_text(STUB_SCRIPT)
    stub.chmod(stub.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return stub


def _calls(log: Path) -> list:
    if not log.exists():
        return []
    return [ln.rstrip("\0").split("\0")
            for ln in log.read_bytes().decode("utf-8", "replace").split("\n") if ln]


def _project(root: Path, phase: str = PHASE, **fields) -> Path:
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / "_home").mkdir()
    data = {"name": WF, "workflow_type": "bugfix", "current_phase": phase,
            "phase_transitions": [], "phase_log": []}
    data.update(fields)
    (proj / ".claude" / "workflows" / f"{WF}.json").write_text(json.dumps(data))
    (proj / ".claude" / "active_workflow").write_text(WF)
    (proj / "config.yaml").write_text(AUTO_ON)
    return proj


def _env(proj: Path, log: Path, stub: Path, **extra) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "STUB_", "GH_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF
    env["OPENSPEC_AUTONOMY"] = "auto"
    env["OPENSPEC_HERDR_AUTO_CLEAR"] = "1"
    env.update({"HERDR_ENV": "1", "HERDR_PANE_ID": PANE,
                "HERDR_BIN_PATH": str(stub), "STUB_LOG": str(log)})
    env.update(extra)
    return env


def _case(tmp_path: Path, label: str, phase: str = PHASE, **fields):
    root = tmp_path / label
    root.mkdir(parents=True)
    proj = _project(root, phase=phase, **fields)
    log = root / "stub.log"
    stub = _make_stub(root)
    return proj, log, _env(proj, log, stub), root


def _ac_log(proj: Path) -> str:
    path = proj / AC_LOG
    return path.read_text() if path.exists() else ""


def _du(command: str) -> str:
    return f"❗ Du: `{command}` — der naechste Pflicht-Schritt"


def _message(du: str) -> str:
    return "\n\n".join(["Phase abgeschlossen.", PLAIN, du,
                        "⚙ /20-analyse · agent-os-openspec 4.4.7"])


def _py(code: str, env: dict, cwd: Path, timeout: float = 30):
    full = f"import sys; sys.path.insert(0, {str(HOOKS_DIR)!r})\n{code}"
    return subprocess.run([sys.executable, "-c", full], capture_output=True, text=True,
                          env=env, cwd=str(cwd), timeout=timeout)

# --- Helfer: Issue-Titel ------------------------------------------------------

def _gh_case(tmp_path: Path, label: str, *, gh: bool = True, **extra):
    root = tmp_path / label
    root.mkdir(parents=True)
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / "_home").mkdir()
    log = root / "gh.log"
    bindir = root / "bin"
    bindir.mkdir()
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "GH_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    env["GH_LOG"] = str(log)
    if gh:
        stub = bindir / "gh"
        stub.write_text(GH_STUB)
        stub.chmod(stub.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        env["PATH"] = f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}"
    else:
        (bindir / "python3").symlink_to(sys.executable)
        env["PATH"] = str(bindir)
    env.update(extra)
    return proj, log, env


def _cache(proj: Path) -> Path:
    return proj / ".claude" / "issue_titles.json"


def _gh_calls(log: Path) -> list:
    return [ln for ln in log.read_text().splitlines() if ln] if log.exists() else []


def _fetch(proj: Path, env: dict, issue: str = "999", timeout: float = 8):
    code = ("import workflow\n"
            f"print('RESULT=' + repr(workflow.fetch_issue_title({issue!r}, timeout={timeout})))")
    return _py(code, env, proj, timeout=timeout + 30)


def _result(res) -> str:
    lines = [ln for ln in res.stdout.splitlines() if ln.startswith("RESULT=")]
    assert lines, f"Keine Ergebniszeile: stdout={res.stdout!r} stderr={res.stderr!r}"
    return lines[-1][len("RESULT="):]


# --- AC-1 bis AC-4 (#663: Runner und Befehlsform entfallen) ----------------------

def test_command_form_and_runner_are_gone(tmp_path):
    """#663 ersetzt die Runner-Tests zu AC-1 bis AC-4: es gibt keine Befehlsform-Wahl
    mehr, und `herdr_bridge.py auto-clear` tippt weder `/clear` noch den Folgebefehl."""
    proj, log, env, _ = _case(tmp_path, "gone",
                              auto_clear_boundary={"phase": PHASE, "command": SHORT,
                                                   "at": datetime.now().isoformat()})
    code = ("import herdr_bridge as h\n"
            "print('RESULT=' + repr(sorted(n for n in ('resolve_command_form',"
            " 'PLUGIN_NAMESPACE', 'MANUAL_COMMANDS', '_command_name', 'run_auto_clear')"
            " if hasattr(h, n))))")
    res = _py(code, env, proj)
    assert res.returncode == 0, res.stderr
    lines = [ln for ln in res.stdout.splitlines() if ln.startswith("RESULT=")]
    assert lines == ["RESULT=[]"], f"Befehlsform-/Runner-Symbole stehen noch: {res.stdout}"

    argv = [sys.executable, str(BRIDGE), "auto-clear",
            "--pane", PANE, "--workflow", WF, "--phase", PHASE, "--command", SHORT,
            "--grace", "0", "--settle", "0", "--idle-timeout", "5", "--announce", "1"]
    res = subprocess.run(argv, capture_output=True, text=True, env=env, cwd=str(proj),
                         timeout=60)
    assert (res.returncode, res.stdout, res.stderr) == (0, "", ""), res
    time.sleep(0.5)
    assert _calls(log) == [], f"Herdr-Stub aufgerufen: {_calls(log)}"
    assert _ac_log(proj) == "", _ac_log(proj)


# --- AC-5 ---------------------------------------------------------------------


# --- AC-7 ---------------------------------------------------------------------

def _clean(text: str) -> bool:
    return not any(ord(ch) < 0x20 or ord(ch) == 0x7f for ch in text) and "\x1b" not in text


# --- AC-8 ---------------------------------------------------------------------


# --- AC-9 ---------------------------------------------------------------------


# --- AC-10 --------------------------------------------------------------------


# --- AC-11 --------------------------------------------------------------------

def _title_log(proj: Path) -> str:
    path = proj / TITLE_LOG
    return path.read_text() if path.is_file() else ""


