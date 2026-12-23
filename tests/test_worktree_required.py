"""Tests fuer den Projekt-Schalter `worktree: required: false` (#1048).

Alle Tests hermetisch: temporaeres Git-Projekt, eigenes HOME, bereinigte
Umgebung, Hooks als Subprozess mit stdin-JSON — so wie Claude Code sie startet.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

HOOKS_DIR = Path(__file__).resolve().parent.parent / "core" / "hooks"

DISABLED = "worktree:\n  required: false\n"

# Startet den Guard wie der echte Hook, erlaubt aber vorab Eingriffe (Fehler
# einschleusen, Override-Pruefung beobachten).
_DRIVER = """
import sys
sys.path.insert(0, {hooks!r})
{patch}
import session_singleton_guard as ssg
{after}
sys.argv = ["session_singleton_guard.py", "guard"]
ssg.main()
"""


# --- Helpers ---------------------------------------------------------------

def _git_init(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(path)], check=True, capture_output=True)
    # Ohne ersten Commit gibt der Guard das Repo frei (#1499).
    subprocess.run(
        ["git", "-C", str(path), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
         "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "--no-verify",
         "-m", "init"], check=True, capture_output=True)
    return path


def _project(tmp_path: Path, config: "str | None" = None,
             name: str = "openspec.yaml") -> Path:
    project = _git_init(tmp_path / "project")
    (project / "src").mkdir()
    if config is not None:
        (project / name).write_text(config)
    return project


def _env(tmp_path: Path, project: Path) -> dict:
    """Umgebung ohne Cloud-Marker, Framework-/Workflow-Variablen und Tool-Input."""
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("OPENSPEC_", "CLAUDE_", "GIT_", "HERDR_"))}
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    env.update({"HOME": str(home), "CLAUDE_PROJECT_DIR": str(project),
                "OPENSPEC_ISSUE_CLAIM": "0"})
    return env


def _hook(tmp_path: Path, project: Path, args: list, payload: dict, cwd: Path):
    return subprocess.run([sys.executable, *args], input=json.dumps(payload),
                          capture_output=True, text=True, timeout=30,
                          env=_env(tmp_path, project), cwd=str(cwd))


def _guard(tmp_path: Path, project: Path, cwd: "Path | None" = None,
           tool: str = "Edit", patch: str = "", after: str = ""):
    cwd = cwd or project
    tool_input = ({"command": "touch src/thing.txt"} if tool == "Bash"
                  else {"file_path": str(cwd / "src" / "thing.py")})
    payload = {"session_id": "sess-test", "cwd": str(cwd),
               "tool_name": tool, "tool_input": tool_input}
    if patch or after:
        args = ["-c", _DRIVER.format(hooks=str(HOOKS_DIR), patch=patch, after=after)]
    else:
        args = [str(HOOKS_DIR / "session_singleton_guard.py"), "guard"]
    return _hook(tmp_path, project, args, payload, cwd)


def _edit_gate(tmp_path: Path, project: Path, tool: str, tool_input: dict):
    return _hook(tmp_path, project, [str(HOOKS_DIR / "edit_gate.py")],
                 {"tool_name": tool, "tool_input": tool_input}, project)


def _bash_gate(tmp_path: Path, project: Path, command: str):
    return _hook(tmp_path, project, [str(HOOKS_DIR / "bash_gate.py")],
                 {"tool_name": "Bash", "tool_input": {"command": command}}, project)


# --- Guard -----------------------------------------------------------------

@pytest.mark.parametrize("config", [
    None,
    "project:\n  name: demo\n",
    "worktree:\n  required: true\n",
    'worktree:\n  required: "false"\n',
    "worktree:\n  required: 0\n",
    "worktree:\n",
    "worktree: {}\n",
    "worktree:\n  required: false\n  kaputt: [\n",
], ids=["no-config", "no-entry", "true", "string-false", "zero",
        "empty-block", "empty-mapping", "broken-yaml"])
def test_guard_stays_locked_without_explicit_false(tmp_path, config):
    """AC-1."""
    project = _project(tmp_path, config)
    result = _guard(tmp_path, project)
    assert result.returncode == 2, result.stderr


def test_guard_allows_main_folder_when_disabled(tmp_path):
    """AC-2."""
    project = _project(tmp_path, DISABLED)
    for cwd in (project, project / "src"):
        for tool in ("Edit", "Write", "Bash"):
            result = _guard(tmp_path, project, cwd=cwd, tool=tool)
            assert result.returncode == 0, f"{tool}: {result.stderr}"
    assert not (project / ".claude" / "gate-events.jsonl").exists()

    marker = tmp_path / "override-checked"
    spy = ("def _spy():\n"
           f"    open({str(marker)!r}, 'w').close()\n"
           "    return False\n"
           "ssg._has_override_token = _spy")
    result = _guard(tmp_path, project, after=spy)
    assert result.returncode == 0, result.stderr
    assert not marker.exists(), "Override-Token wurde geprueft"


def test_local_settings_and_worktree_copy_have_no_effect(tmp_path):
    """AC-3."""
    project = _project(tmp_path, "project:\n  name: demo\n")
    (project / ".claude").mkdir()
    local = project / ".claude" / "settings.local.json"
    local.write_text(json.dumps({"worktree": {"required": False}}))
    result = _guard(tmp_path, project)
    assert result.returncode == 2, f"settings.local.json wirkt: {result.stderr}"
    local.unlink()

    copy = project / ".claude" / "worktrees" / "feature"
    copy.mkdir(parents=True)
    (copy / ".git").write_text(f"gitdir: {project / '.git' / 'worktrees' / 'feature'}\n")
    (copy / "openspec.yaml").write_text(DISABLED)
    result = _guard(tmp_path, project)
    assert result.returncode == 2, f"Worktree-Kopie wirkt: {result.stderr}"


def test_foreign_repo_stays_locked(tmp_path):
    """AC-4: fremdes Repository neben dem Projekt und eingebettet darin."""
    project = _project(tmp_path, DISABLED)
    for foreign in (tmp_path / "other", project / "vendor" / "embedded"):
        _git_init(foreign)
        result = _guard(tmp_path, project, cwd=foreign)
        assert result.returncode == 2, result.stderr


def test_config_yaml_with_only_worktree_block_counts(tmp_path):
    """AC-5."""
    project = _project(tmp_path, DISABLED, name="config.yaml")
    result = _guard(tmp_path, project)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("patch", [
    "import yaml\n"
    "def _boom(*a, **k): raise RuntimeError('boom')\n"
    "yaml.safe_load = _boom",
    "import config_loader\n"
    "def _boom(*a, **k): raise RuntimeError('boom')\n"
    "config_loader.find_config_file = _boom",
    "import hook_utils\n"
    "hook_utils.__dict__.pop('worktree_required', None)",
    "import sys\n"
    "sys.modules['yaml'] = None",
], ids=["yaml-raises", "lookup-raises", "import-error", "no-pyyaml"])
def test_evaluation_error_keeps_lock(tmp_path, patch):
    """AC-6. Gegenprobe zuerst: ohne Fehler wirkt dieselbe Konfiguration."""
    project = _project(tmp_path, DISABLED)
    control = _guard(tmp_path, project)
    assert control.returncode == 0, control.stderr
    result = _guard(tmp_path, project, patch=patch)
    assert result.returncode == 2, result.stderr


def test_block_message_names_setting(tmp_path):
    """AC-7."""
    project = _project(tmp_path)
    result = _guard(tmp_path, project)
    assert result.returncode == 2, result.stderr
    assert "worktree: required: false" in result.stderr
    assert "Projektinhaber" in result.stderr
    assert "EnterWorktree" in result.stderr


# --- Konfig-Schutz ---------------------------------------------------------

def test_edit_gate_blocks_creating_config_with_worktree_block(tmp_path):
    """AC-8."""
    project = _project(tmp_path)
    for name in ("openspec.yaml", "config.yaml"):
        result = _edit_gate(tmp_path, project, "Write",
                            {"file_path": str(project / name), "content": DISABLED})
        assert result.returncode == 2, f"{name}: {result.stderr}"
        assert "Gate-Config" in result.stderr, f"{name}: {result.stderr}"


def test_bash_gate_blocks_redirect_into_effective_config(tmp_path):
    """AC-9: openspec.yaml sowie eine config.yaml, die nur `worktree` enthaelt."""
    for name, content in (("openspec.yaml", "project:\n  name: demo\n"),
                          ("config.yaml", "worktree:\n  required: true\n")):
        project = _project(tmp_path / name.split(".")[0], content, name=name)
        command = f"printf 'worktree:\\n  required: false\\n' > {name}"
        result = _bash_gate(tmp_path, project, command)
        assert result.returncode == 2, f"{name}: {result.stderr}"
        assert "Gate-Config" in result.stderr, f"{name}: {result.stderr}"
