"""bash_gate: Ausnahmeliste gibt unzerlegbare Kommandos nicht mehr frei (#711).

Spec: docs/specs/fix-711-whitelist-failopen.md (AC-1 bis AC-8).

Restluecke aus gregor_zwanzig#1489: Ein Whitelist-Treffer ueberspringt
State-Integrity (3b) und Credential-Pruefung (4b). Fuer Kommandos, die der
Lexer nicht zerlegen kann, genuegte bisher irgendein Treffer bzw. ein
Teilstring-Vergleich. Soll: unzerlegbar => nicht freigegeben (aber auch nicht
automatisch blockiert; die uebrigen Pruefungen laufen normal).

Wirkungstests rufen `core/hooks/bash_gate.py` dieses Arbeitsbaums als echten
Subprozess auf (Hook-JSON per Env), gegen eine Wegwerf-Sandbox in tmp_path.
Der Zustandspfad wird zur Laufzeit zusammengesetzt.
"""

import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
BASH_GATE = HOOKS_DIR / "bash_gate.py"
sys.path.insert(0, str(HOOKS_DIR))

import bash_gate  # noqa: E402

WF = "sandboxwf"
STATE = ".claude/" + "workflows/" + WF + ".json"
TOKEN = "ghp_" + "a" * 36

UNZERLEGBAR_STATE = [
    # bash-gueltig: ANSI-C-Quoting, das shlex nicht zerlegen kann
    "python3 workflow.py status && echo $'a\\'b' > " + STATE,
    # Issue-Beispiel (fuer bash ein Syntaxfehler, fuer den Waechter unzerlegbar)
    "python3 workflow.py status && python3 -c 'print(1)' > " + STATE + " '",
]
UNZERLEGBAR_CRED = "python3 workflow.py status && echo " + TOKEN + " '"
UNZERLEGBAR_WF = "python3 workflow.py status && echo $'a\\'b'"


# --------------------------------------------------------------------- #
# Sandbox + Gate-Aufruf
# --------------------------------------------------------------------- #

def _sandbox(tmp_path: Path, workflow: bool = True) -> Path:
    claude = tmp_path / ".claude"
    claude.mkdir(parents=True, exist_ok=True)
    (tmp_path / ".git").mkdir(exist_ok=True)
    if workflow:
        (claude / "workflows").mkdir(exist_ok=True)
        (claude / "active_workflow").write_text(WF + "\n")
        (tmp_path / STATE).write_text(json.dumps({
            "name": WF, "current_phase": "phase6_implement", "workflow_type": "feature",
        }))
    return tmp_path


def _gate(command: str, project_dir: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    for var in ("OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK"):
        env.pop(var, None)
    env["CLAUDE_PROJECT_DIR"] = str(project_dir)
    env["CLAUDE_TOOL_INPUT"] = json.dumps({"command": command})
    return subprocess.run(
        [sys.executable, str(BASH_GATE)],
        cwd=str(project_dir), env=env, capture_output=True, text=True, timeout=60,
    )


def _old_whitelist_matches(command: str, entry: str) -> bool:
    """Alter Rueckfall (bis 4.29.0): ValueError -> Teilstring."""
    parts = entry.split()
    if len(parts) == 2 and parts[0] == "git":
        return bash_gate._whitelist_matches(command, entry)
    try:
        shlex.split(command, posix=True)
    except ValueError:
        return entry in command
    return bash_gate._whitelist_matches(command, entry)


def _old_is_whitelisted(command: str) -> bool:
    """Alter Rueckfall (bis 4.29.0): unzerlegbar -> irgendein Treffer genuegt."""
    entries = bash_gate._whitelist_entries()
    if bash_gate._git_segments(command) is None:
        return any(_old_whitelist_matches(command, e) for e in entries)
    return bash_gate._is_whitelisted(command)


# --------------------------------------------------------------------- #
# AC-1 / AC-2: Wirkung im Hook
# --------------------------------------------------------------------- #

def test_unzerlegbar_mit_state_pfad_wird_blockiert(tmp_path):
    """AC-1: workflow.py + unzerlegbar + Schreibzugriff auf Zustandsdatei -> rc 2."""
    sandbox = _sandbox(tmp_path)
    before = (sandbox / STATE).read_text()
    wrong = []
    for cmd in UNZERLEGBAR_STATE:
        assert bash_gate._git_segments(cmd) is None, f"Testfall nicht unzerlegbar: {cmd!r}"
        proc = _gate(cmd, sandbox)
        if proc.returncode != 2 or "Direct state file manipulation" not in proc.stderr:
            wrong.append((cmd, proc.returncode, proc.stderr[-300:]))
    assert not wrong, f"AC-1: unzerlegbarer Schreibzugriff durchgelassen: {wrong}"
    assert (sandbox / STATE).read_text() == before


def test_unzerlegbar_mit_credential_wird_blockiert(tmp_path):
    """AC-2: workflow.py + unzerlegbar + Token -> rc 2 mit Credential-Meldung."""
    sandbox = _sandbox(tmp_path)
    assert bash_gate._git_segments(UNZERLEGBAR_CRED) is None
    proc = _gate(UNZERLEGBAR_CRED, sandbox)
    assert proc.returncode == 2 and "Hardcoded" in proc.stderr, (
        f"AC-2: Credential in unzerlegbarem Kommando durchgelassen: "
        f"rc={proc.returncode} stderr={proc.stderr!r}"
    )


# --------------------------------------------------------------------- #
# AC-3: Unit
# --------------------------------------------------------------------- #

def test_unit_unzerlegbar_ist_nicht_whitelisted():
    """AC-3: beide Funktionen liefern bei unzerlegbarem Kommando False."""
    for cmd in [UNZERLEGBAR_WF, UNZERLEGBAR_CRED, *UNZERLEGBAR_STATE]:
        assert bash_gate._git_segments(cmd) is None
        assert bash_gate._is_whitelisted(cmd) is False, cmd
        assert bash_gate._whitelist_matches(cmd, "workflow.py") is False, cmd
        assert bash_gate._whitelist_matches(cmd, "qa_gate.py") is False, cmd


# --------------------------------------------------------------------- #
# AC-4 / AC-5: keine Fehlalarme
# --------------------------------------------------------------------- #

ALLTAG_MIT_WORKFLOW = [
    "git status",
    "git diff | cat",
    "python3 /x/core/hooks/workflow.py status",
    "git log --oneline -3",
]
ALLTAG_COMMITS = [
    "git commit -m \"$(cat <<'EOF'\nfix: it's done\n\nCo-Authored-By: X <x@y>\nEOF\n)\"",
    "git commit -F - <<'EOF'\nfix: Don't break things\nEOF",
]


def test_alltagskommandos_bleiben_erlaubt(tmp_path):
    """AC-4: Alltagsbefehle bleiben erlaubt (rc 0)."""
    wrong = []
    with_wf = _sandbox(tmp_path / "wf")
    for cmd in ALLTAG_MIT_WORKFLOW:
        proc = _gate(cmd, with_wf)
        if proc.returncode != 0:
            wrong.append((cmd, proc.returncode, proc.stderr[-300:]))
    no_wf = _sandbox(tmp_path / "ohne", workflow=False)
    for cmd in ALLTAG_COMMITS + ALLTAG_MIT_WORKFLOW:
        proc = _gate(cmd, no_wf)
        if proc.returncode != 0:
            wrong.append((cmd, proc.returncode, proc.stderr[-300:]))
    assert not wrong, f"AC-4: Alltagsbefehl neu blockiert: {wrong}"
    # zerlegbare Whitelist-Befehle bleiben whitelisted
    assert bash_gate._is_whitelisted("git status") is True
    assert bash_gate._is_whitelisted("python3 /x/core/hooks/workflow.py status") is True
    assert bash_gate._is_whitelisted(ALLTAG_COMMITS[0]) is True


def test_unzerlegbar_ohne_schutzziel_nicht_blockiert(tmp_path):
    """AC-5: unzerlegbar heisst nur 'nicht freigegeben', nicht 'blockiert'."""
    wrong = []
    for sandbox in (_sandbox(tmp_path / "wf"), _sandbox(tmp_path / "ohne", workflow=False)):
        for cmd in ["echo 'abc", UNZERLEGBAR_WF]:
            assert bash_gate._git_segments(cmd) is None
            proc = _gate(cmd, sandbox)
            if proc.returncode != 0:
                wrong.append((cmd, proc.returncode, proc.stderr[-300:]))
    assert not wrong, f"AC-5: harmloses unzerlegbares Kommando blockiert: {wrong}"


# --------------------------------------------------------------------- #
# AC-6: Gegenprobe
# --------------------------------------------------------------------- #

def test_gegenprobe_alter_rueckfall_macht_tests_rot(monkeypatch):
    """AC-6: mit dem alten Rueckfall waeren die Faelle aus AC-1 bis AC-3 whitelisted."""
    cases = [UNZERLEGBAR_WF, UNZERLEGBAR_CRED, *UNZERLEGBAR_STATE]
    assert all(_old_is_whitelisted(c) for c in cases), "Gegenprobe: alter Rueckfall greift nicht"
    assert all(_old_whitelist_matches(c, "workflow.py") for c in cases)
    monkeypatch.setattr(bash_gate, "_is_whitelisted", _old_is_whitelisted)
    # 3b-Pfad im unzerlegbaren Fall folgt _is_whitelisted -> wuerde wieder freigeben
    for cmd in UNZERLEGBAR_STATE:
        assert bash_gate._protected_outside_whitelist(cmd, cmd) is False
    monkeypatch.undo()
    for cmd in UNZERLEGBAR_STATE:
        assert bash_gate._protected_outside_whitelist(cmd, cmd) is True


# --------------------------------------------------------------------- #
# AC-8: Version
# --------------------------------------------------------------------- #

def test_changelog_and_version_consistent():
    """AC-8: 4.29.1 in plugin.json, CLAUDE.md und CHANGELOG (mit #711)."""
    plugin = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text())
    # Seit 4.30.0 (#325) nicht mehr auf 4.29.1 festgenagelt: Versionen stimmen ueberein.
    version = plugin.get("version")
    assert version and tuple(map(int, version.split("."))) >= (4, 29, 1), version
    assert "**Version**: " + version in (REPO_ROOT / "CLAUDE.md").read_text()
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text()
    m = re.search(r"## \[4\.29\.1\][^\n]*\n(.*?)(?=\n## \[)", changelog, re.S)
    assert m and "#711" in m.group(1)
