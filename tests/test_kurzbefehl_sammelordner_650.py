"""Tests fuer Issue #650: Kurzbefehl findet den Befehlstext auch im Sammelordner.

Spec: docs/specs/fast/kurzbefehl-sammelordner-650.md (AC-1 bis AC-5).

Aufbau: ein Sammelordner unter tmp_path ist Projektordner und Arbeitsverzeichnis,
darin liegen Framework-Checkouts bzw. Konsumenten-Repos als direkte Unterordner.
Der von `alias_sync.alias_content` erzeugte Kurzbefehl laeuft als echter
Subprozess (Vorbild: tests/test_cache_finder_562.py, `_run_alias`). HOME zeigt
auf ein Wegwerf-Verzeichnis ohne Plugin-Registry, der Pin-Cache liegt per
`AGENT_OS_CLOUD_CACHE` im tmp_path.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))

from alias_sync import alias_content  # noqa: E402

ALIAS = "10-context"
TAG_A = "agent-os-openspec--v9.9.9"
TAG_B = "agent-os-openspec--v9.9.8"
SHA_A = "a" * 40
SHA_B = "b" * 40
FEHLT = "BEFEHLSTEXT FEHLT"
NOT_READY = "Cache noch nicht bereit"


def _clean_env() -> dict:
    drop = ("CLAUDE_", "GIT_", "AGENT_OS_", "OPENSPEC_", "PYTHON")
    return {k: v for k, v in os.environ.items() if not k.startswith(drop)}


def _alias_line() -> str:
    skill = (REPO_ROOT / "skills" / ALIAS / "SKILL.md").read_text(encoding="utf-8")
    lines = alias_content(ALIAS, skill).split("\n")
    return lines[lines.index("```!") + 1]


def _skill(root: Path, mark: str) -> None:
    (root / "skills" / ALIAS).mkdir(parents=True)
    (root / "skills" / ALIAS / "SKILL.md").write_text(
        f"---\ndescription: x\n---\n\n# {mark}\n", encoding="utf-8")
    (root / "core" / "hooks").mkdir(parents=True)


def _framework(root: Path, mark: str) -> Path:
    _skill(root, mark)
    (root / ".claude-plugin").mkdir(parents=True)
    (root / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": "agent-os-openspec", "version": "9.9.9"}), encoding="utf-8")
    return root


def _consumer(root: Path, ref: str, sha: str) -> Path:
    (root / ".claude").mkdir(parents=True)
    data = {"framework_version": None, "plugin_mode": True, "cloud_ref": ref, "cloud_sha": sha}
    (root / ".claude" / ("framework_version" + ".json")).write_text(
        json.dumps(data), encoding="utf-8")
    return root


def _cache(base: Path, ref: str, sha: str, mark: str) -> Path:
    cache = base / ref
    _skill(cache, mark)
    (cache / ".ok").write_text(sha + "\n", encoding="utf-8")
    return cache


class Ctx:
    def __init__(self, tmp_path: Path):
        self.root = tmp_path / "sammel"
        self.root.mkdir()
        self.base = tmp_path / "cache-base"
        self.home = tmp_path / "home"
        self.home.mkdir()

    def run(self):
        env = _clean_env()
        env.update(HOME=str(self.home), CLAUDE_PROJECT_DIR=str(self.root),
                   AGENT_OS_CLOUD_CACHE=str(self.base))
        r = subprocess.run(_alias_line(), shell=True, executable="/bin/bash",
                           cwd=str(self.root), env=env, capture_output=True, text=True,
                           timeout=60)
        assert r.returncode == 0, r.stderr
        assert not any(line.startswith("\u2699 ") for line in r.stdout.splitlines()), r.stdout
        return r.stdout


@pytest.fixture
def ctx(tmp_path):
    return Ctx(tmp_path)


def test_framework_subfolder_supplies_command_text(ctx):
    """AC-1 — GIVEN Sammelordner mit Framework-Unterordner und einem Nachbar-Repo
    WHEN der Kurzbefehl laeuft
    THEN gibt er dessen Befehlstext samt `export CLAUDE_PLUGIN_ROOT=<checkout>` aus."""
    fw = _framework(ctx.root / "agent-os-openspec", "TEXT-FW-650")
    (ctx.root / "anderes-repo").mkdir()
    out = ctx.run()
    assert FEHLT not in out, out
    assert "TEXT-FW-650" in out, out
    assert f"export CLAUDE_PLUGIN_ROOT={fw}" in out.splitlines(), out


def test_framework_checkout_wins_over_neighbour_pins(ctx):
    """AC-1 / Known Limitations — Framework-Checkout hat Vorrang vor Pin-Staenden."""
    fw = _framework(ctx.root / "agent-os-openspec", "TEXT-FW-650")
    _consumer(ctx.root / "app-a", TAG_A, SHA_A)
    _consumer(ctx.root / "app-b", TAG_B, SHA_B)
    _cache(ctx.base, TAG_A, SHA_A, "TEXT-PIN-A")
    _cache(ctx.base, TAG_B, SHA_B, "TEXT-PIN-B")
    out = ctx.run()
    assert "TEXT-FW-650" in out, out
    assert f"export CLAUDE_PLUGIN_ROOT={fw}" in out.splitlines(), out
    assert "TEXT-PIN" not in out, out


@pytest.mark.parametrize("repos", [1, 2])
def test_consumer_pin_cache_supplies_command_text(ctx, repos):
    """AC-2 — GIVEN Sammelordner ohne Framework-Checkout, Konsumenten-Repos mit gueltigem
    Pin-Cache desselben Stands
    WHEN der Kurzbefehl laeuft
    THEN gibt er den Befehlstext aus dem Pin-Cache aus."""
    for i in range(repos):
        _consumer(ctx.root / f"app-{i}", TAG_A, SHA_A)
    (ctx.root / "notizen").mkdir()
    cache = _cache(ctx.base, TAG_A, SHA_A, "TEXT-PIN-A")
    out = ctx.run()
    assert FEHLT not in out, out
    assert "TEXT-PIN-A" in out, out
    assert f"export CLAUDE_PLUGIN_ROOT={cache}" in out.splitlines(), out


def test_two_framework_checkouts_are_ambiguous(ctx):
    """AC-3 — GIVEN zwei Framework-Checkouts
    THEN `BEFEHLSTEXT FEHLT` nennt beide Kandidaten, kein Befehlstext."""
    a = _framework(ctx.root / "fw-a", "TEXT-FW-A")
    b = _framework(ctx.root / "fw-b", "TEXT-FW-B")
    out = ctx.run()
    assert out.lstrip().startswith(FEHLT), out
    assert str(a) in out and str(b) in out, out
    assert "TEXT-FW" not in out, out


def test_pin_caches_of_different_states_are_ambiguous(ctx):
    """AC-3 — GIVEN zwei Konsumenten-Repos mit gueltigen Pin-Caches verschiedener Staende
    THEN `BEFEHLSTEXT FEHLT` nennt beide Kandidaten, kein Befehlstext."""
    _consumer(ctx.root / "app-a", TAG_A, SHA_A)
    _consumer(ctx.root / "app-b", TAG_B, SHA_B)
    ca = _cache(ctx.base, TAG_A, SHA_A, "TEXT-PIN-A")
    cb = _cache(ctx.base, TAG_B, SHA_B, "TEXT-PIN-B")
    out = ctx.run()
    assert out.lstrip().startswith(FEHLT), out
    assert str(ca) in out and str(cb) in out, out
    assert "TEXT-PIN" not in out, out


def test_no_hit_without_bootstrap_has_no_bootstrap_hint(ctx, tmp_path):
    """AC-4 — GIVEN Sammelordner ohne Treffer und ohne Bootstrap (Framework nur in
    verstecktem Ordner bzw. hinter Symlink)
    THEN `BEFEHLSTEXT FEHLT` ohne jeden Hinweis auf `cloud_bootstrap.py`."""
    (ctx.root / "app").mkdir()
    _framework(ctx.root / ".versteckt", "TEXT-HIDDEN")
    outside = _framework(tmp_path / "draussen", "TEXT-LINK")
    os.symlink(str(outside), str(ctx.root / "verlinkt"))
    out = ctx.run()
    assert out.lstrip().startswith(FEHLT), out
    assert "cloud_bootstrap" not in out, out
    assert NOT_READY not in out, out
    assert "TEXT-HIDDEN" not in out and "TEXT-LINK" not in out, out


def test_bootstrap_hint_names_existing_path(ctx):
    """AC-5 — GIVEN ein Unterordner mit `.claude/cloud_bootstrap.py`, Cache nicht bereit
    THEN nennt die Meldung „Cache noch nicht bereit“ und den existierenden Pfad."""
    app = _consumer(ctx.root / "app", TAG_A, SHA_A)
    boot = app / ".claude" / "cloud_bootstrap.py"
    boot.write_text("# bootstrap\n", encoding="utf-8")
    out = ctx.run()
    assert out.lstrip().startswith(FEHLT), out
    assert NOT_READY in out, out
    assert str(boot) in out, out
