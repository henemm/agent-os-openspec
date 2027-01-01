"""#1806: Abbruch der Veroeffentlichung nach dem Tag (HTTP 500 beim Release).

Spielt die Schritte von release.yml ab „Veroeffentlichen“ mit echtem git gegen ein
oertliches Origin und einem nachgestellten `gh` durch, samt ihrer `if`-Bedingungen.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")
REPO = Path(__file__).resolve().parent.parent
NAME = "agent-os-openspec"
IDENT = {"GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@example.invalid",
         "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@example.invalid"}

FAKE_GH = """#!/bin/sh
# gh release view|create <tag>; Zustand: Datei je Release, Zahl der noch folgenden Fehler
echo "$*" >> "$GH_STATE/calls"
if [ "$1 $2" = "release view" ]; then
  [ -f "$GH_STATE/$3" ] && { echo '{"isDraft":false}'; exit 0; }
  echo "release not found" >&2; exit 1
fi
if [ "$1 $2" = "release create" ]; then
  left=$(cat "$GH_STATE/errors")
  if [ "$left" -gt 0 ]; then
    echo $((left - 1)) > "$GH_STATE/errors"
    echo "HTTP 500: Internal Server Error" >&2; exit 1
  fi
  [ -f "$GH_STATE/$3" ] && { echo "already exists" >&2; exit 1; }
  touch "$GH_STATE/$3"; exit 0
fi
exit 1
"""


def _git(cwd, *args) -> str:
    return subprocess.run(["git", *args], cwd=cwd, env={**os.environ, **IDENT}, check=True,
                          capture_output=True, text=True).stdout.strip()


def _set_version(root: Path, version: str) -> None:
    (root / ".claude-plugin").mkdir(exist_ok=True)
    (root / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": NAME, "version": version}))
    (root / ".claude-plugin" / "marketplace.json").write_text(
        json.dumps({"plugins": [{"source": {"ref": "plugin-dist"}}]}))
    (root / "CHANGELOG.md").write_text(
        f"# Changelog\n\n## [Unreleased]\n\n## [{version}] - 2027-01-01\n\n- Stand {version}\n")


class Welt:
    def __init__(self, tmp: Path):
        self.tmp = tmp
        self.origin = tmp / "origin.git"
        self.work = tmp / "work"
        self.state = tmp / "gh"
        home, bin_dir = tmp / "home", tmp / "bin"
        for folder in (self.work, self.state, home, bin_dir):
            folder.mkdir()
        for name, text in (("gh", FAKE_GH), ("ssh-keyscan", "#!/bin/sh\n")):
            (bin_dir / name).write_text(text)
            (bin_dir / name).chmod(0o755)
        (bin_dir / "python3").write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
        (bin_dir / "python3").chmod(0o755)
        self.errors(0)
        _git(tmp, "init", "-q", "--bare", "-b", "main", str(self.origin))
        (home / ".gitconfig").write_text(
            f'[url "{self.origin}"]\n\tinsteadOf = git@github.com:o/r.git\n')
        self.umgebung = {**IDENT, "HOME": str(home), "GH_STATE": str(self.state),
                         "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
                         "RELEASE_RETRY_S": "0"}
        _git(self.work, "init", "-q", "-b", "main")
        shutil.copytree(REPO / "scripts", self.work / "scripts",
                        ignore=shutil.ignore_patterns("__pycache__"))
        (self.work / ".gitignore").write_text("__pycache__/\n")
        _set_version(self.work, "1.0.0")
        _git(self.work, "add", "-A")
        _git(self.work, "commit", "-q", "-m", "v1.0.0")
        _git(self.work, "tag", "-a", f"{NAME}--v1.0.0", "-m", "x")
        _git(self.work, "remote", "add", "origin", str(self.origin))
        _git(self.work, "push", "-q", "--tags", "origin", "main", "main:refs/heads/plugin-dist")
        (self.state / f"{NAME}--v1.0.0").touch()
        self.base = _git(self.work, "rev-parse", "HEAD")

    def errors(self, count: int) -> None:
        (self.state / "errors").write_text(str(count))

    def versions_commit(self, version: str = "1.0.1") -> None:
        _set_version(self.work, version)
        _git(self.work, "commit", "-qam", f"release: v{version}")

    def lauf(self, *, mode: str, event: str = "push", checks: str = "green",
             needed: str = "false") -> bool:
        """Veroeffentlichende Schritte beider Wege; True = Lauf gruen."""
        outputs = {"version": {"needed": needed, "tag": f"{NAME}--v1.0.1"},
                   "plan": {"mode": mode}, "proof": {"proof": "yes"},
                   "build": {"key": "yes", "base": self.base, "version": "1.0.1"}
                   if mode == "notes" else {},
                   "checks": {"state": checks}}
        job = yaml.safe_load((REPO / ".github/workflows/release.yml").read_text())
        gruen = True
        self.protokoll = ""
        for step in job["jobs"]["release"]["steps"]:
            run = step.get("run", "")
            if not any(s in run for s in ("git tag", "release-notes.md", "refs/heads/plugin-dist",
                                          "$REASON", "${REASON")):
                continue
            if not self._bedingung(str(step.get("if", "")), outputs, event, gruen):
                continue
            out_file = self.tmp / "out"
            out_file.write_text("")
            umgebung = {**os.environ, **self.umgebung, "GITHUB_OUTPUT": str(out_file)}
            for key, value in (step.get("env") or {}).items():
                umgebung[key] = self._ersetze(str(value), outputs)
            res = subprocess.run(["bash", "-e", "-c", self._ersetze(run, outputs)],
                                 cwd=self.work, env=umgebung, capture_output=True, text=True)
            self.protokoll += f"== {step.get('name')} ({res.returncode})\n{res.stdout}{res.stderr}"
            if step.get("id"):
                outputs.setdefault(step["id"], {}).update(
                    line.split("=", 1) for line in out_file.read_text().splitlines() if "=" in line)
            gruen = gruen and res.returncode == 0
        return gruen

    @staticmethod
    def _ersetze(text: str, outputs: dict) -> str:
        def wert(m):
            ausdruck = m.group(1).strip()
            teile = ausdruck.split(".")
            if teile[0] == "steps":
                return outputs.get(teile[1], {}).get(teile[3], "")
            return "o/r" if ausdruck == "github.repository" else "x"
        return re.sub(r"\$\{\{(.*?)\}\}", wert, text)

    @staticmethod
    def _bedingung(text: str, outputs: dict, event: str, gruen: bool) -> bool:
        if "always()" not in text and not gruen:
            return False
        text = text.replace("always()", "True").replace("success()", str(gruen))
        text = text.replace("github.event_name", repr(event))
        text = re.sub(r"steps\.(\w+)\.outputs\.(\w+)",
                      lambda m: repr(outputs.get(m.group(1), {}).get(m.group(2), "")), text)
        text = text.replace("&&", " and ").replace("||", " or ")
        return bool(eval(" ".join(text.split()) or "True"))  # eigene Datei, keine Fremddaten

    def ausgeliefert(self) -> str:
        return json.loads(_git(self.origin, "show",
                               "plugin-dist:.claude-plugin/plugin.json"))["version"]

    def release_da(self, version: str) -> bool:
        return (self.state / f"{NAME}--v{version}").exists()


@pytest.fixture
def welt(tmp_path):
    return Welt(tmp_path)


# --- release.yml ---------------------------------------------------------------

def test_einmaliger_http_500_wird_wiederholt(welt):
    welt.versions_commit()
    welt.errors(1)
    assert welt.lauf(mode="notes"), welt.protokoll
    assert welt.release_da("1.0.1")
    assert welt.ausgeliefert() == "1.0.1"


def test_alter_weg_wiederholt_ebenso(welt):
    welt.versions_commit()
    _git(welt.work, "push", "-q", "origin", "main")
    welt.errors(1)
    assert welt.lauf(mode="none", needed="true"), welt.protokoll
    assert welt.release_da("1.0.1")
    assert welt.ausgeliefert() == "1.0.1"


def test_dauerhafter_fehler_rot_und_naechster_lauf_traegt_nach(welt):
    welt.versions_commit()
    welt.errors(99)
    assert not welt.lauf(mode="notes")
    assert not welt.release_da("1.0.1")
    welt.errors(0)
    # naechster gewoehnlicher Lauf: Version hat ihren Tag schon, nichts zu veroeffentlichen
    assert welt.lauf(mode="none"), welt.protokoll
    assert welt.release_da("1.0.1")
    assert welt.ausgeliefert() == "1.0.1"


def test_nachtrag_auch_wenn_die_naechste_version_scheitert(welt):
    """Der Arbeitsbaum nennt schon 1.0.2; nachzutragen ist die Version auf main."""
    welt.versions_commit()
    welt.errors(99)
    assert not welt.lauf(mode="notes")
    welt.errors(0)
    welt.versions_commit("1.0.2")
    assert not welt.lauf(mode="notes", checks="red")
    assert welt.release_da("1.0.1"), welt.protokoll
    assert welt.ausgeliefert() == "1.0.1"
    assert not welt.release_da("1.0.2")


def test_erneuter_lauf_ist_gefahrlos(welt):
    welt.versions_commit()
    assert welt.lauf(mode="notes"), welt.protokoll
    stand = _git(welt.origin, "rev-parse", "plugin-dist")
    for event in ("push", "workflow_dispatch"):
        assert welt.lauf(mode="none", event=event), welt.protokoll
    assert _git(welt.origin, "rev-parse", "plugin-dist") == stand
    assert (welt.state / "calls").read_text().count("release create") == 1


def test_rote_pruefung_veroeffentlicht_nichts(welt):
    welt.versions_commit()
    assert not welt.lauf(mode="notes", checks="red")
    assert not welt.release_da("1.0.1")
    assert welt.ausgeliefert() == "1.0.0"
    assert _git(welt.origin, "rev-parse", "main") == welt.base


# --- ship.py -------------------------------------------------------------------

def _ship():
    spec = importlib.util.spec_from_file_location("ship_1806", REPO / "scripts" / "ship.py")
    ship = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ship)
    return ship


def _warten(ship) -> bool:
    return ship.wait_for_release(["changes/7-x.md"], timeout_s=0, interval_s=0)


def test_ship_meldet_erst_mit_release_und_auslieferung(welt, monkeypatch):
    ship = _ship()
    monkeypatch.chdir(welt.work)
    for key, value in welt.umgebung.items():
        monkeypatch.setenv(key, value)
    welt.versions_commit()
    _git(welt.work, "push", "-q", "origin", "main")
    release = welt.state / f"{NAME}--v1.0.1"

    assert _warten(ship) is False, "nur der Versionsstand steht (Abbruch nach dem Tag)"
    release.touch()
    assert _warten(ship) is False, "plugin-dist noch alt"
    release.unlink()
    _git(welt.work, "push", "-q", "origin", "main:refs/heads/plugin-dist")
    assert _warten(ship) is False, "Release fehlt"
    release.touch()
    assert _warten(ship) is True

    # Ausgeliefert ist auch, was in einer neueren Version steckt.
    assert ship.is_delivered("1.0.0") is True
    assert ship.is_delivered("1.0.2") is False


def test_ship_ohne_auslieferungszweig_wie_bisher(welt, monkeypatch):
    """Projekte ohne plugin-dist: die verschwundene Notiz genuegt weiterhin."""
    ship = _ship()
    monkeypatch.chdir(welt.work)
    (welt.work / ".claude-plugin" / "marketplace.json").unlink()
    _git(welt.work, "commit", "-qam", "ohne Marktplatz")
    _git(welt.work, "push", "-q", "origin", "main")
    assert _warten(ship) is True
