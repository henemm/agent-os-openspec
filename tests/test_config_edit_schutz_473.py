"""edit_gate/bash_gate: Schutz der wirksamen Gate-Config ueber Edit/Write/MultiEdit
und das Anlegen vorrangiger Config-Dateien — Issue #473.

Spec: docs/specs/feat-473-config-edit-schutz.md (AC-1 bis AC-16).
Muster wie #410/#418/#439: `core/hooks/edit_gate.py` bzw. `bash_gate.py` DIESES
Arbeitsbaums laeuft als echter Subprozess gegen eine Wegwerf-Sandbox in
tmp_path (PreToolUse-JSON auf stdin). Abweichungen werden je Test gesammelt.

Importfehler des neuen Helfers (`protected_config_paths`) sind Test-FAIL, kein
Collection-Fehler: der Import passiert erst im Testkoerper.
"""

import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_bash_gate_state_integrity_410 import (  # noqa: E402
    OVERRIDE_HINT, PLUGIN_CONFIG, _expect, _sandbox_ohne_workflow,
    _worktree_sandbox,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"

APP_CONFIG = "port: 8080\nname: app\n"                 # kein Plugin-Block (#372)
AUTONOMY_AUTO = "autonomy:\n  mode: auto\n"            # Plugin-Block
CONFIG_MSG = "Gate-Config"                             # Marker der Config-Meldung
WF = "tokenwf"

_SCRUBBED = {"CLAUDE_TOOL_INPUT", "CLAUDE_PROJECT_DIR", "CLAUDE_PLUGIN_ROOT",
             "PYTHONPATH"}


# --------------------------------------------------------------------- #
# Sandbox + Gate-Aufruf
# --------------------------------------------------------------------- #

def _env(proj: Path, home: Path, extra: "dict | None" = None) -> dict:
    env = {k: v for k, v in os.environ.items()
           if k not in _SCRUBBED and not k.startswith("OPENSPEC_")
           and not k.startswith("GIT_")}
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(home)
    env.update(extra or {})
    return env


def _proj(tmp_path: Path, files: "dict | None" = None):
    """Sandbox ohne Workflow: tmp/project (.git, .claude, docs) + tmp/home."""
    proj = (tmp_path / "project")
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude").mkdir()
    (proj / "docs").mkdir()
    proj = proj.resolve()
    home = (tmp_path / "home").resolve()
    (home / ".claude").mkdir(parents=True)
    for rel, text in (files or {}).items():
        p = proj / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return proj, home


def _token(proj: Path, key: str = "__infra__") -> None:
    (proj / ".claude" / "user_override_token.json").write_text(json.dumps({
        "version": 2,
        "tokens": {key: {"created": datetime.now().isoformat(),
                         "granted_by": "user_prompt"}},
    }))


def _gate(proj: Path, home: Path, tool: str, tool_input: dict,
          *, script: "Path", cwd: "Path | None" = None,
          extra_env: "dict | None" = None):
    payload = json.dumps({"tool_name": tool, "tool_input": tool_input})
    return subprocess.run(
        [sys.executable, str(script)], input=payload,
        capture_output=True, text=True, env=_env(proj, home, extra_env),
        cwd=str(cwd or proj), timeout=60,
    )


def _write(path, content="x: 1\n") -> "tuple[str, dict]":
    return "Write", {"file_path": str(path), "content": content}


def _edit(path, old, new) -> "tuple[str, dict]":
    return "Edit", {"file_path": str(path), "old_string": old, "new_string": new}


def _multi(path, *pairs) -> "tuple[str, dict]":
    return "MultiEdit", {"file_path": str(path),
                         "edits": [{"old_string": o, "new_string": n}
                                   for o, n in pairs]}


def _check(label, call, proj, home, rc, needle=None, forbid=None, **kw) -> list:
    """Einen Gate-Aufruf pruefen; liefert Liste mit 0 oder 1 Abweichung."""
    tool, tin = call
    proc = _gate(proj, home, tool, tin, **kw)
    bad = proc.returncode != rc
    bad = bad or (needle is not None and needle not in proc.stderr)
    bad = bad or (forbid is not None and forbid in proc.stderr)
    if not bad:
        return []
    return [f"  {label} [{tool}]: rc={proc.returncode} (soll {rc}), "
            f"stderr={proc.stderr.strip()[:160]!r}"]


def _fail(ac: str, wrong: list) -> None:
    assert not wrong, f"{ac}: {len(wrong)} Abweichungen:\n" + "\n".join(wrong)


def _config_loader():
    """Import des Helfers erst im Test: Fehler = FAIL, nicht Collection-Error."""
    try:
        sys.path.insert(0, str(HOOKS_DIR))
        import config_loader
        return config_loader
    except Exception as exc:  # pragma: no cover
        pytest.fail(f"config_loader nicht importierbar: {exc!r}")


def _pcp(root: Path, *args):
    cl = _config_loader()
    fn = getattr(cl, "protected_config_paths", None)
    if fn is None:
        pytest.fail("config_loader.protected_config_paths fehlt (Spec #473)")
    return fn(root, *args)


# --------------------------------------------------------------------- #
# AC-1
# --------------------------------------------------------------------- #


# --------------------------------------------------------------------- #
# AC-2
# --------------------------------------------------------------------- #


# --------------------------------------------------------------------- #
# AC-3
# --------------------------------------------------------------------- #


# --------------------------------------------------------------------- #
# AC-4 / AC-5
# --------------------------------------------------------------------- #

def _app_config_proj(tmp_path):
    return _proj(tmp_path, {".claude/openspec.yaml": PLUGIN_CONFIG,
                            "config.yaml": APP_CONFIG})


def _blowup_multi(target: Path, n: int) -> "tuple[str, dict]":
    """n Loesch-Edits (leerer new_string, eindeutig, ohne \\n) + Plugin-Block."""
    edits = [{"old_string": f"tok{i:03d}x", "new_string": ""} for i in range(n)]
    edits.append({"old_string": "port: 1", "new_string": "port: 1\nautonomy: 1"})
    return "MultiEdit", {"file_path": str(target), "edits": edits}


def _big_app_multi(target: Path, n_del: int = 60, k: int = 100) -> "tuple[str, dict]":
    """Adversary-Runde 2 (f3/f4): Loesch-Edits + viele replace_all-Durchlaeufe
    auf einer grossen App-config.yaml + Plugin-Block am Ende."""
    edits = [{"old_string": f"tk{i:03d}q", "new_string": ""} for i in range(n_del)]
    edits += [{"old_string": "a", "new_string": "a", "replace_all": True}] * k
    edits.append({"old_string": "port: 1", "new_string": "port: 1\nautonomy: 1"})
    return "MultiEdit", {"file_path": str(target), "edits": edits}


# --------------------------------------------------------------------- #
# AC-6
# --------------------------------------------------------------------- #


# --------------------------------------------------------------------- #
# AC-7
# --------------------------------------------------------------------- #


# --------------------------------------------------------------------- #
# AC-8
# --------------------------------------------------------------------- #


# --------------------------------------------------------------------- #
# AC-9
# --------------------------------------------------------------------- #


# --------------------------------------------------------------------- #
# AC-10
# --------------------------------------------------------------------- #


# --------------------------------------------------------------------- #
# AC-11
# --------------------------------------------------------------------- #

def test_bash_creating_higher_priority_config_blocked(tmp_path):
    """AC-11: bash_gate blockt das Anlegen einer vorrangigen Config, nachrangige frei."""
    wrong = []
    # wirksam: .claude/openspec.yaml -> openspec.yaml ist vorrangig
    a = _sandbox_ohne_workflow(tmp_path / "a")
    (a / ".claude" / "openspec.yaml").write_text(PLUGIN_CONFIG)
    wrong += _expect(["echo x > openspec.yaml", "echo x > .claude/openspec.yaml"],
                     a, 2, OVERRIDE_HINT)
    wrong += _expect(["echo x > .openspec.yaml"], a, 0)  # nachrangig, wirkungslos
    # keine wirksame Config -> jeder Kandidat blockt
    b = _sandbox_ohne_workflow(tmp_path / "b")
    wrong += _expect(["echo x > .claude/openspec.yaml", "echo x > openspec.yaml",
                      "echo x > .claude/config.yaml"], b, 2, OVERRIDE_HINT)
    # wirksam: openspec.yaml -> .openspec.yaml nachrangig
    c = _sandbox_ohne_workflow(tmp_path / "c")
    (c / "openspec.yaml").write_text(PLUGIN_CONFIG)
    wrong += _expect(["echo x > .openspec.yaml"], c, 0)
    _fail("AC-11", wrong)


def test_bash_moving_or_removing_config_dir_blocked(tmp_path):
    """F002: `mv`/`rm -rf`/`git rm` auf einen Ordner, der die wirksame Config
    enthaelt, macht sie unwirksam -> Exit 2. Ordner ohne geschuetzte Datei,
    Verschieben IN den Ordner und die Projektwurzel selbst bleiben frei."""
    wrong = []
    a = _sandbox_ohne_workflow(tmp_path / "a")
    (a / ".claude" / "openspec.yaml").write_text(PLUGIN_CONFIG)
    (a / "sub").mkdir()
    (a / "other").mkdir()
    (a / ".claude" / "cache").mkdir()
    wrong += _expect([
        "mv .claude .claude_off", "rm -rf .claude", "rm -rf .claude/",
        "rm -r ./.claude", "mv -t /tmp .claude", "cd sub && rm -rf ../.claude",
        f"rm -rf {a}/.claude", "git rm -r .claude", "git mv .claude x",
    ], a, 2, OVERRIDE_HINT)
    wrong += _expect([
        "rm -rf other", "mv other other2", "rm -rf .claude/cache",
        "mv sub .claude", "touch .claude", "rm -rf /tmp/nonexistent-473/.claude",
    ], a, 0)
    # Wirksame Config im Root: `.claude` enthaelt keine geschuetzte Datei -> frei
    b = _sandbox_ohne_workflow(tmp_path / "b")
    (b / "openspec.yaml").write_text(PLUGIN_CONFIG)
    wrong += _expect(["rm -rf .claude", "mv .claude .claude_off"], b, 0)
    _fail("F002", wrong)


# --------------------------------------------------------------------- #
# AC-13
# --------------------------------------------------------------------- #


# --------------------------------------------------------------------- #
# AC-14
# --------------------------------------------------------------------- #

_WRAPPER = '''\
import runpy, sys
sys.path.insert(0, {hooks!r})
import config_loader
def boom(*a, **k):
    raise RuntimeError("boom (Test #473)")
for name in ("find_config_file", "_find_config_file", "protected_config_paths"):
    setattr(config_loader, name, boom)
sys.argv = [{gate!r}]
runpy.run_path({gate!r}, run_name="__main__")
'''


# --------------------------------------------------------------------- #
# AC-15
# --------------------------------------------------------------------- #

def test_protected_config_paths_set(tmp_path):
    """AC-15: protected_config_paths liefert genau die beschriebene Menge in Suchreihenfolge."""
    wrong = []

    def check(label, root, expected, new_content=None, as_set=False):
        got = [Path(p) for p in _pcp(root, new_content)]
        exp = [root / e for e in expected]
        if (set(got) != set(exp)) if as_set else (got != exp):
            wrong.append(f"  {label}: {[str(g.relative_to(root)) for g in got]} "
                         f"!= {expected}")

    # (a) keine wirksame Config: alle Kandidaten, Root-config.yaml nur mit Plugin-Inhalt
    none = _proj(tmp_path / "a")[0]
    five = ["openspec.yaml", ".claude/openspec.yaml", ".claude/config.yaml",
            ".openspec.yaml", ".claude/.openspec.yaml"]
    six = ["openspec.yaml", ".claude/openspec.yaml", "config.yaml",
           ".claude/config.yaml", ".openspec.yaml", ".claude/.openspec.yaml"]
    check("a: None", none, five)
    check("a: App-Inhalt", none, five, APP_CONFIG)
    check("a: Plugin-Inhalt", none, six, AUTONOMY_AUTO)
    # (b) wirksame .claude/openspec.yaml: davor openspec.yaml, danach nichts
    b = _proj(tmp_path / "b", {".claude/openspec.yaml": PLUGIN_CONFIG})[0]
    check("b", b, ["openspec.yaml", ".claude/openspec.yaml"])
    # (c) wirksame openspec.yaml im Root: nur sie selbst
    c = _proj(tmp_path / "c", {"openspec.yaml": PLUGIN_CONFIG})[0]
    check("c", c, ["openspec.yaml"])
    # (d) Root-config.yaml mit Plugin-Block ist wirksam: davor-Kandidaten + sie
    d = _proj(tmp_path / "d", {"config.yaml": PLUGIN_CONFIG})[0]
    check("d", d, ["openspec.yaml", ".claude/openspec.yaml", "config.yaml"])
    # (e) App-config.yaml neben wirksamer .claude/openspec.yaml (#372)
    e = _proj(tmp_path / "e", {".claude/openspec.yaml": PLUGIN_CONFIG,
                               "config.yaml": APP_CONFIG})[0]
    base = ["openspec.yaml", ".claude/openspec.yaml"]
    check("e: None", e, base)
    check("e: App-Inhalt", e, base, APP_CONFIG)
    # Plugin-Inhalt macht die App-Config schutzwuerdig (AC-5), Reihenfolge offen
    check("e: Plugin-Inhalt", e, base + ["config.yaml"], AUTONOMY_AUTO, as_set=True)
    # (f) nachrangige Kandidaten fehlen: wirksame .openspec.yaml ... nur Vorrangige
    f = _proj(tmp_path / "f", {".openspec.yaml": PLUGIN_CONFIG})[0]
    check("f", f, ["openspec.yaml", ".claude/openspec.yaml", ".claude/config.yaml",
                   ".openspec.yaml"])
    _fail("AC-15", wrong)

