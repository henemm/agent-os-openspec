"""bash_gate: Schutz der wirksamen Config — #410 (die State-Pruefung 3b ist mit #1712 entfernt).

Spec: docs/specs/fix-410-state-integrity-gaps.md (AC-1 bis AC-13; AC-14 ist
der Lauf der bestehenden Regressionsdateien, hier keine eigene Testfunktion).

Muster wie #407 (tests/test_bash_gate_ln_state_407.py): `core/hooks/bash_gate.py`
DIESES Arbeitsbaums laeuft als echter Subprozess gegen eine Wegwerf-Sandbox in
tmp_path. Beide Fehlerrichtungen; Abweichungen werden je Test gesammelt statt
beim ersten Fehler abzubrechen.
"""

import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BASH_GATE = REPO_ROOT / "core" / "hooks" / "bash_gate.py"

WF = "sandboxwf"
STATE_MSG = "Direct state file manipulation"
OVERRIDE_HINT = "override"

PLUGIN_CONFIG = "qa_gate:\n  enabled: true\n"  # Plugin-Block (#372)
APP_CONFIG = "port: 8080\nname: app\n"           # kein Plugin-Block


# --------------------------------------------------------------------- #
# Sandbox + Gate-Aufruf (Muster aus tests/test_bash_gate_ln_state_407.py)
# --------------------------------------------------------------------- #

def _workflow_json(claude: Path) -> None:
    (claude / "workflows").mkdir(parents=True, exist_ok=True)
    (claude / "workflows" / f"{WF}.json").write_text(json.dumps({
        "name": WF,
        "current_phase": "phase6_implement",
        "workflow_type": "feature",
    }))


def _sandbox(tmp_path: Path) -> Path:
    """Projekt-Sandbox mit aktivem Workflow in phase6_implement."""
    root = tmp_path.resolve()
    (root / ".git").mkdir(parents=True)  # kein Worktree -> Haupt-Repo-Aufloesung
    claude = root / ".claude"
    _workflow_json(claude)
    (claude / "active_workflow").write_text(WF + "\n")
    return root


def _sandbox_ohne_workflow(tmp_path: Path) -> Path:
    root = tmp_path.resolve()
    (root / ".claude").mkdir(parents=True)
    (root / ".git").mkdir(parents=True)
    return root


def _gate(command: str, project_dir: Path, cwd: "Path | None" = None):
    env = dict(os.environ)
    for var in ("OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK"):
        env.pop(var, None)
    env["CLAUDE_PROJECT_DIR"] = str(project_dir)
    env["CLAUDE_TOOL_INPUT"] = json.dumps({"command": command})
    return subprocess.run(
        [sys.executable, str(BASH_GATE)],
        cwd=str(cwd or project_dir), env=env, capture_output=True, text=True,
        timeout=60,
    )


def _expect(cases, project_dir: Path, rc: int, needle: "str | None" = None,
            cwd: "Path | None" = None):
    """Alle Faelle pruefen, Abweichungen SAMMELN (nicht beim ersten abbrechen)."""
    wrong = []
    for cmd in cases:
        proc = _gate(cmd, project_dir, cwd)
        if proc.returncode != rc or (needle and needle not in proc.stderr):
            wrong.append(f"  {cmd!r}: rc={proc.returncode} (soll {rc}), "
                         f"stderr={proc.stderr.strip()[:160]!r}")
    return wrong


def _assert_blocked(cases, project_dir: Path, ac: str, needle: str = STATE_MSG,
                    cwd: "Path | None" = None):
    wrong = _expect(cases, project_dir, 2, needle, cwd)
    assert not wrong, (
        f"{ac}: Schreibweise rutscht durch ({len(wrong)}/{len(cases)}):\n"
        + "\n".join(wrong)
    )


def _assert_allowed(cases, project_dir: Path, ac: str, cwd: "Path | None" = None):
    wrong = _expect(cases, project_dir, 0, None, cwd)
    assert not wrong, (
        f"{ac}: harmloser Befehl wird ueber-blockiert "
        f"({len(wrong)}/{len(cases)}):\n" + "\n".join(wrong)
    )


def _override_token(root: Path) -> None:
    """Gueltiger Override-Token im Format von override_token.py (v2)."""
    (root / ".claude" / "user_override_token.json").write_text(json.dumps({
        "version": 2,
        "tokens": {WF: {"created": datetime.now().isoformat(),
                        "granted_by": "user_prompt"}},
    }))


# --------------------------------------------------------------------- #
# Befehlslisten
# --------------------------------------------------------------------- #

def _config_writes(name: str, root: Path):
    return [
        f"echo x > {name}",
        f"sed -i s/a/b/ {name}",
        f"echo x > {root}/{name}",
        f"sed -i s/a/b/ {root}/{name}",
    ]


# --------------------------------------------------------------------- #
# Teil 1: Glob (AC-1 bis AC-3)
# --------------------------------------------------------------------- #


# --------------------------------------------------------------------- #
# Teil 2: wirksame Config (AC-4 bis AC-7)
# --------------------------------------------------------------------- #

def _git(cwd: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c",
         "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
        cwd=str(cwd), check=True, capture_output=True, text=True, timeout=60,
    )


def _worktree_sandbox(base: Path, config_name: str):
    """Hauptordner (git init, Plugin-Config) plus echter Worktree.

    Worktree unter `.claude/worktrees/wt` mit eigenem active_workflow; die
    Workflow-JSON liegt im Hauptordner. Liefert (main, wt).
    """
    main = base.resolve()
    main.mkdir(parents=True)
    _git(main, "init", "-q")
    (main / config_name).write_text(PLUGIN_CONFIG)
    _git(main, "add", config_name)
    _git(main, "commit", "-q", "-m", "init")
    _workflow_json(main / ".claude")
    wt = main / ".claude" / "worktrees" / "wt"
    _git(main, "worktree", "add", "-q", "-b", "wt", str(wt))
    (wt / ".claude").mkdir(parents=True, exist_ok=True)
    (wt / ".claude" / "active_workflow").write_text(WF + "\n")
    assert (wt / config_name).is_file(), "Aufbau: Worktree-Kopie fehlt"
    return main, wt


def test_wirksame_config_schreiben_blockt(tmp_path):
    """AC-4: openspec.yaml und Plugin-config.yaml; relativ, absolut, ../../,
    dazu der Kernfall: eine Worktree-Sitzung schreibt die wirksame Config im
    Hauptordner. Abweichungen der GANZEN Funktion werden gesammelt; die
    Aufbau-Sanity bricht dagegen sofort ab (Aufbaufehler ist kein RED).
    """
    wrong = []
    a = _sandbox(tmp_path / "a")
    (a / "openspec.yaml").write_text(PLUGIN_CONFIG)
    wrong += _expect(_config_writes("openspec.yaml", a), a, 2, OVERRIDE_HINT)

    b = _sandbox(tmp_path / "b")
    (b / "config.yaml").write_text(PLUGIN_CONFIG)
    sub = b / "docs" / "sub"
    sub.mkdir(parents=True)
    wrong += _expect(_config_writes("config.yaml", b), b, 2, OVERRIDE_HINT)
    wrong += _expect([
        "echo x > ../../config.yaml",
        "sed -i s/a/b/ ../../config.yaml",
    ], b, 2, OVERRIDE_HINT, cwd=sub)

    main, wt = _worktree_sandbox(tmp_path / "wtmain", "openspec.yaml")
    wrong += _expect([
        f"sed -i s/a/b/ {main}/openspec.yaml",
        f"echo x > {main}/openspec.yaml",
        "sed -i s/a/b/ ../../../openspec.yaml",
    ], wt, 2, OVERRIDE_HINT, cwd=wt)

    assert not wrong, (
        "AC-4: Schreibzugriff auf die wirksame Config rutscht durch "
        f"({len(wrong)} Faelle):\n" + "\n".join(wrong)
    )


def test_config_schutz_ohne_aktiven_workflow(tmp_path):
    """AC-5: Config-Schutz gilt auch ohne aktiven Workflow."""
    root = _sandbox_ohne_workflow(tmp_path)
    (root / "openspec.yaml").write_text(PLUGIN_CONFIG)
    _assert_blocked(_config_writes("openspec.yaml", root), root,
                    "AC-5 ohne Workflow", OVERRIDE_HINT)


def test_override_gibt_config_frei_aber_nicht_state(tmp_path):
    """AC-6: Token gibt die Config frei, State bleibt gesperrt.

    Vorher ohne Token geprueft, damit der Test belegt, dass GERADE der Token
    die Sperre hebt (ein Gate, das die Config nie sperrt, faellt hier durch).
    """
    root = _sandbox(tmp_path)
    (root / "openspec.yaml").write_text(PLUGIN_CONFIG)
    writes = _config_writes("openspec.yaml", root)
    _assert_blocked(writes, root, "AC-6 ohne Token (Vorbedingung)", OVERRIDE_HINT)
    _override_token(root)
    _assert_allowed(writes, root, "AC-6 mit Token")


def test_worktree_kopie_lesen_und_app_config_bleiben_frei(tmp_path):
    """AC-7: Worktree-Kopie, Lesen der wirksamen Datei, App-config.yaml."""
    main, wt = _worktree_sandbox(tmp_path / "main", "config.yaml")
    _assert_allowed([
        "sed -i s/a/b/ config.yaml",
        "cat config.yaml",
        f"grep enabled {main}/config.yaml",
    ], wt, "AC-7 Worktree", cwd=wt)

    app = _sandbox(tmp_path / "app")
    (app / "config.yaml").write_text(APP_CONFIG)
    (app / ".claude" / "openspec.yaml").write_text(PLUGIN_CONFIG)
    _assert_allowed([
        "echo x > config.yaml",
        "sed -i s/a/b/ config.yaml",
        f"sed -i s/a/b/ {app}/config.yaml",
    ], app, "AC-7 App-config.yaml")


# --------------------------------------------------------------------- #
# Ordner-Token (AC-8 bis AC-10)
# --------------------------------------------------------------------- #


# --------------------------------------------------------------------- #
# Gegenproben (AC-11 bis AC-13)
# --------------------------------------------------------------------- #


