"""#1767: Ohne `Rot vorher:` und `Benutzt:` im PR-Text wird Programmcode nicht zusammengefuehrt."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS))
import config_loader  # noqa: E402

BEIDE = "Closes #5\n\nRot vorher: test_x -> assert 1 == 2\nBenutzt: ![x](https://x/y.png?raw=true)"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ship = _load("ship_abschluss_1767", ROOT / "scripts" / "ship.py")


def _cp(out="", rc=0):
    return subprocess.CompletedProcess([], rc, out, "")


def _view(body, files):
    return _cp(json.dumps({"body": body, "changedFiles": len(files),
                           "files": [{"path": p} for p in files]}))


@pytest.fixture
def run(monkeypatch, tmp_path):
    def go(body, files=("src/app.py",), config=""):
        (tmp_path / "openspec.yaml").write_text(config)
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
        config_loader.find_project_root.cache_clear()
        config_loader.load_config.cache_clear()
        calls = []

        def gh(*args):
            calls.append(args)
            if args[:2] == ("pr", "list"):
                return _cp(json.dumps([{"number": 42, "url": "https://x/pull/42",
                                        "isDraft": False, "baseRefName": "main"}]))
            if args[:2] == ("pr", "view"):
                return _view(body, list(files))
            return _cp()

        monkeypatch.setattr(ship, "_gh", gh)
        monkeypatch.setattr(ship, "_git", lambda *a: _cp())
        monkeypatch.setattr(ship, "current_branch", lambda: "feat")
        monkeypatch.setattr(ship, "default_branch", lambda: "main")
        monkeypatch.setattr(ship, "push", lambda b: True)
        monkeypatch.setattr(ship.shutil, "which", lambda n: "/usr/bin/" + n)
        monkeypatch.setattr(ship, "wait_ci", lambda n, t, i: (
            "green", [], {"mergeable": "MERGEABLE", "isDraft": False}))
        monkeypatch.setattr(ship, "update_gate", lambda *a: None)
        monkeypatch.setattr(ship, "start_plugin_refresh", lambda *a, **k: True)
        monkeypatch.setattr(ship, "sync_main_folder", lambda: None)
        rc = ship.main(["--merge", "squash"])
        return rc, any(c[:2] == ("pr", "merge") for c in calls)
    yield go
    config_loader.find_project_root.cache_clear()
    config_loader.load_config.cache_clear()


def test_ship_ohne_zeilen_kein_merge_mit_beispiel(run, capsys):
    rc, merged = run("Closes #5\n\nText")
    out = capsys.readouterr()
    assert rc == 1 and not merged
    assert "MERGED=no" in out.out
    assert "Rot vorher:" in out.err and "Benutzt:" in out.err and "entfällt, weil" in out.err


def test_ship_mit_zeilen_merged(run):
    assert run(BEIDE) == (0, True)


@pytest.mark.parametrize("body", [
    "Closes #5\nRot vorher: x",
    "Closes #5\nRot vorher:\nBenutzt: y",
    "Closes #5\n**Rot vorher:**  \nBenutzt: y",
])
def test_ship_eine_fehlende_oder_leere_zeile_haelt_an(run, body):
    assert run(body) == (1, False)


def test_fett_und_entfaellt_zaehlen(run):
    body = "Closes #5\n**Rot vorher:** entfällt, weil reiner Umbau\n- **Benutzt**: Lauf 10:00 MEZ"
    assert run(body) == (0, True)


def test_nur_doku_und_konfiguration_braucht_nichts(run):
    files = ("docs/a.md", "changes/1.md", "openspec.yaml", ".github/workflows/ci.yml",
             "CHANGELOG.md", "docs/artifacts/x/bild.png")
    assert run("Closes #5", files=files) == (0, True)


@pytest.mark.parametrize("config", ["abschluss_zeilen: false\n",
                                    "abschluss_zeilen: {enabled: false}\n"])
def test_mit_einer_zeile_abschaltbar(run, config):
    assert run("Closes #5", config=config) == (0, True)


# --- Der Weg an ship.py vorbei: `gh pr merge` im Bash-Werkzeug ----------------

def _gate(tmp_path, command, body, files=("src/app.py",)):
    """bash_gate als echter Prozess, `gh` durch eine Attrappe im PATH ersetzt."""
    proj, bindir = tmp_path / "proj", tmp_path / "bin"
    proj.mkdir(exist_ok=True)
    bindir.mkdir(exist_ok=True)
    (tmp_path / "view.json").write_text(_view(body, list(files)).stdout)
    fake = bindir / "gh"
    fake.write_text(f'#!/bin/sh\necho "$@" >> "{tmp_path}/gh.log"\ncat "{tmp_path}/view.json"\n')
    fake.chmod(0o755)
    env = {**os.environ, "PATH": f"{bindir}{os.pathsep}{os.environ['PATH']}",
           "CLAUDE_PROJECT_DIR": str(proj)}
    res = subprocess.run(
        [sys.executable, str(HOOKS / "bash_gate.py")], cwd=proj, env=env, capture_output=True,
        text=True, input=json.dumps({"tool_name": "Bash", "tool_input": {"command": command}}))
    log = tmp_path / "gh.log"
    return res, log.read_text() if log.exists() else ""


@pytest.mark.parametrize("command, aufruf", [
    ("gh pr merge 12 --squash --delete-branch 2>&1 | tail -3", "pr view 12 "),
    ("cd . && gh pr merge --squash --auto 2>&1", "pr view --json"),
    ("gh pr merge -R o/r 7 -b 'Text mit 9' > /dev/null", "pr view 7 -R o/r "),
])
def test_gh_pr_merge_ohne_zeilen_wird_angehalten(tmp_path, command, aufruf):
    res, log = _gate(tmp_path, command, "Closes #5")
    assert res.returncode == 2
    assert "Rot vorher:" in res.stderr and "Benutzt:" in res.stderr
    assert aufruf in log


def test_gh_pr_merge_mit_zeilen_laeuft(tmp_path):
    res, _ = _gate(tmp_path, "gh pr merge 12 --squash", BEIDE)
    assert res.returncode == 0, res.stderr


@pytest.mark.parametrize("command", [
    "gh pr view 12", "gh pr merge --help", "gh pr merge 12 --disable-auto",
    "echo 'gh pr merge 12'"])
def test_andere_befehle_bleiben_unberuehrt(tmp_path, command):
    res, log = _gate(tmp_path, command, "Closes #5")
    assert res.returncode == 0 and log == ""


def test_gh_nicht_lesbar_blockiert_nicht(tmp_path):
    res, _ = _gate(tmp_path, "gh pr merge 12", "")
    (tmp_path / "bin" / "gh").write_text("#!/bin/sh\nexit 1\n")
    res = subprocess.run(
        [sys.executable, str(HOOKS / "bash_gate.py")], cwd=tmp_path / "proj",
        env={**os.environ, "PATH": f"{tmp_path / 'bin'}{os.pathsep}{os.environ['PATH']}"},
        capture_output=True, text=True,
        input=json.dumps({"tool_name": "Bash", "tool_input": {"command": "gh pr merge 12"}}))
    assert res.returncode == 0, res.stderr
