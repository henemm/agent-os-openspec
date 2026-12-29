"""#1712 Teil 2 (Epic #1709): Commit-, Merge- und CI-Sperren des Phasen-Ablaufs entfernt.

Nutzen statt Fehlen:
- ein Commit in Phase 6 ohne Adversary-Verdict geht durch (früher Sperre 5c),
- ein Merge-Befehl ohne VERIFIED geht durch (früher Merge-Riegel 4d),
- die Schutzprüfungen bleiben wirksam (Secrets, Pflicht-Dateien vor dem Commit),
- `setup.py` installiert nur noch `ship.py` und lässt vorhandene
  CI-Dateien eines Projekts stehen (Migrationspfad),
- die eigene CI hat keine Jobs mehr, die die gelöschten Skripte aufrufen.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

import setup as setup_py  # noqa: E402

BASH_GATE = REPO_ROOT / "core" / "hooks" / "bash_gate.py"
WF = "fix-1712-probe"


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True, text=True)


def _repo(tmp_path: Path, state: dict) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.email", "t@example.invalid")
    _git(repo, "config", "user.name", "T")
    (repo / "app.py").write_text("X = 1\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "init")
    (repo / "app.py").write_text("X = 2\n")
    _git(repo, "add", "app.py")
    wf_dir = repo / ".claude" / "workflows"
    wf_dir.mkdir(parents=True)
    (wf_dir / f"{WF}.json").write_text(json.dumps({"name": WF, **state}))
    (repo / ".claude" / "active_workflow").write_text(WF)
    return repo


def _gate(cwd: Path, command: str) -> "tuple[int, str]":
    env = {k: v for k, v in os.environ.items()
           if k not in ("CLAUDE_PROJECT_DIR", "CLAUDE_TOOL_INPUT", "OPENSPEC_FRAMEWORK",
                        "HC_TERMINAL_ID")}
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF
    env["CLAUDE_PROJECT_DIR"] = str(cwd)
    proc = subprocess.run([sys.executable, str(BASH_GATE)], cwd=str(cwd), env=env,
                          input=json.dumps({"tool_input": {"command": command}}),
                          capture_output=True, text=True, timeout=60)
    return proc.returncode, proc.stderr


def test_commit_in_phase6_ohne_verdict_geht_durch(tmp_path):
    repo = _repo(tmp_path, {"current_phase": "phase6_implement", "workflow_type": "feature"})
    code, err = _gate(repo, "git commit -m 'feat: x'")
    assert code == 0, err


def test_merge_ohne_verified_geht_durch(tmp_path):
    repo = _repo(tmp_path, {"current_phase": "phase6_implement", "workflow_type": "feature"})
    code, err = _gate(repo, "gh pr merge 5 --squash")
    assert code == 0, err


def test_secrets_schutz_bleibt(tmp_path):
    repo = _repo(tmp_path, {"current_phase": "phase6_implement"})
    code, err = _gate(repo, "cat server.pem")
    assert code == 2, err


def test_pflicht_datei_vor_commit_bleibt(tmp_path):
    repo = _repo(tmp_path, {"current_phase": "phase6_implement", "workflow_type": "feature"})
    (repo / "CHANGELOG.md").write_text("a\n")
    _git(repo, "add", "CHANGELOG.md")
    _git(repo, "commit", "-q", "-m", "c")
    (repo / "CHANGELOG.md").write_text("b\n")  # geändert, nicht vorgemerkt
    (repo / ".claude" / "config.yaml").write_text(
        "pre_commit:\n  required_staged_files:\n    - CHANGELOG.md\n")
    code, err = _gate(repo, "git commit -m 'feat: x'")
    assert code == 2 and "CHANGELOG.md" in err, err


def test_setup_installiert_nur_ship_und_laesst_projekt_ci_stehen(tmp_path):
    wf_dir = tmp_path / ".github" / "workflows"
    wf_dir.mkdir(parents=True)
    alt = wf_dir / "spec-gate.yml"
    alt.write_text("name: spec-gate\n")
    setup_py.install_ci_gate(tmp_path, force=True)
    scripts = sorted(p.name for p in (tmp_path / ".claude" / "scripts").iterdir())
    assert scripts == ["ship.py"]
    assert alt.read_text() == "name: spec-gate\n"
    assert sorted(p.name for p in wf_dir.iterdir()) == ["spec-gate.yml"]


def test_eigene_ci_ruft_keine_geloeschten_skripte():
    ci = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text()
    for name in ("ci_spec_gate.py", "ci_adversary_gate.py", "spec-gate:", "adversary-gate:"):
        assert name not in ci, name
    for name in ("scripts/ci_spec_gate.py", "scripts/ci_adversary_gate.py",
                 "templates/ci_spec_gate.yml", "templates/ci_adversary_gate.yml"):
        assert not (REPO_ROOT / name).exists(), name
