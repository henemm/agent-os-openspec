"""ship.py prüft den Schließ-Vermerk nur im PR-Text (#906, #1304, #1712).

Kein Netz: `ship._gh` ist durch einen Fake mit PR-Zustand ersetzt, der alle Aufrufe
protokolliert. Git-/Netz-Schritte von main() (push, Branch, CI-Warten) sind ersetzt.
Ergänzt wird nichts mehr: fehlt `Closes #<N>` und `Refs #<N>`, wird nicht gemergt.
"""

import importlib.util
import subprocess
from pathlib import Path

import json

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ship = _load("ship_906", "scripts/ship.py")


def _cp(stdout: str = "", rc: int = 0) -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(args=[], returncode=rc, stdout=stdout, stderr="")


PATCH = ("api", "-X", "PATCH")


class FakeGh:
    """Simuliert `gh` mit einem einzigen PR (#42) auf Branch `feat`."""

    def __init__(self, exists: bool = True, body: str = "", edit_works: bool = True):
        self.exists = exists
        self.body = body
        self.edit_works = edit_works
        self.calls: list[tuple] = []

    def __call__(self, *args: str) -> subprocess.CompletedProcess:
        self.calls.append(args)
        if args[:2] == ("auth", "status"):
            return _cp()
        if args[:2] == ("pr", "list"):
            if not self.exists:
                return _cp("[]")
            return _cp(json.dumps([{"number": 42, "url": "https://x/pull/42",
                                    "isDraft": False, "baseRefName": "main"}]))
        if args[:2] == ("pr", "create"):
            self.exists = True
            a = list(args)
            if "--body" in a:
                self.body = a[a.index("--body") + 1]
            elif "--body-file" in a:
                self.body = Path(a[a.index("--body-file") + 1]).read_text()
            else:
                self.body = ""
            return _cp("https://x/pull/42\n")
        if args[:2] == ("pr", "view"):
            if "body" in args:
                return _cp(json.dumps({"body": self.body}))
            return _cp(json.dumps({"statusCheckRollup": [], "mergeable": "MERGEABLE",
                                   "isDraft": False, "headRefName": "feat",
                                   "url": "https://x/pull/42"}))
        if args[:2] == ("pr", "edit"):  # gh 2.45: scheitert an projectCards (#912)
            return _cp(rc=1)
        if args[:3] == PATCH:
            if self.edit_works:
                assert args[3] == "repos/{owner}/{repo}/pulls/42"
                field = args[args.index("-f") + 1]
                assert field.startswith("body=")
                self.body = field[len("body="):]
            return _cp()
        if args[:2] in {("pr", "merge"), ("pr", "ready")}:
            return _cp()
        return _cp()

    def did(self, *prefix: str) -> list[tuple]:
        return [c for c in self.calls if c[:len(prefix)] == prefix]


@pytest.fixture
def env(monkeypatch):
    def setup(gh: FakeGh):
        monkeypatch.setattr(ship, "_gh", gh)
        monkeypatch.setattr(ship, "_git", lambda *a: _cp())
        monkeypatch.setattr(ship, "current_branch", lambda: "feat")
        monkeypatch.setattr(ship, "default_branch", lambda: "main")
        monkeypatch.setattr(ship, "push", lambda b: True)
        monkeypatch.setattr(ship.shutil, "which", lambda n: "/usr/bin/" + n)
        monkeypatch.setattr(ship, "wait_ci",
                            lambda n, t, i: ("green", [], {"mergeable": "MERGEABLE",
                                                          "isDraft": False}))
        monkeypatch.setattr(ship, "start_plugin_refresh", lambda *a, **k: True)
        return gh
    return setup


def test_merge_mit_vermerk(env, capsys):
    gh = env(FakeGh(body="Beschreibung\n\nCloses #906\n"))
    assert ship.main(["--merge", "squash"]) == 0
    assert "MERGED=yes" in capsys.readouterr().out
    assert gh.did("pr", "merge"), "PR mit Vermerk wird gemergt"
    assert not gh.did(*PATCH), "der PR-Text wird nie verändert"


@pytest.mark.parametrize("body", ["Text\n\nCloses #1300", "fixes #7", "RESOLVED #12.",
                                  "Teil von #1712.\n\nRefs #1712", "refs #7"])
def test_vermerk_im_pr_text_erlaubt_merge(env, capsys, body):
    gh = env(FakeGh(body=body))
    assert ship.main(["--merge", "squash"]) == 0
    assert "MERGED=yes" in capsys.readouterr().out
    assert gh.did("pr", "merge")
    assert not gh.did(*PATCH), "PR-Text bleibt unverändert"


@pytest.mark.parametrize("body", ["", "siehe #1300", "Closes #<N>", "Closes #0", "encloses #5",
                                  "Refs #<N>"])
def test_ohne_vermerk_kein_merge(env, monkeypatch, capsys, body):
    gh = env(FakeGh(body=body))
    monkeypatch.setattr(ship, "current_branch", lambda: "fix/1300-entscheidungskarte")
    assert ship.main(["--merge", "squash"]) == 1
    captured = capsys.readouterr()
    assert "MERGED=no" in captured.out
    assert "weder `Closes #<N>` noch `Refs #<N>`" in captured.err
    assert not gh.did("pr", "merge")
    assert not gh.did(*PATCH), "nichts aus dem Branch-Namen raten (#912)"


def test_pr_text_nicht_lesbar_nennt_grund(env, monkeypatch, capsys):
    gh = env(FakeGh(body="Closes #1300"))
    monkeypatch.setattr(ship, "_pr_body", lambda n: None)
    assert ship.main(["--merge", "squash"]) == 1
    captured = capsys.readouterr()
    assert "MERGED=no" in captured.out
    assert "PR-Text nicht lesbar" in captured.err
    assert not gh.did("pr", "merge")


def test_ohne_merge_aendert_nichts_am_pr_text(env, capsys):
    gh = env(FakeGh(body="Beschreibung"))
    assert ship.main([]) == 0
    assert "MERGED=skipped" in capsys.readouterr().out
    assert not gh.did(*PATCH)
    assert not gh.did("pr", "merge")


def test_neuer_pr_bekommt_keinen_vermerk_dazu(env, capsys):
    gh = env(FakeGh(exists=False))
    assert ship.main(["--title", "fix: etwas"]) == 0
    capsys.readouterr()
    assert gh.did("pr", "create")
    assert "Closes" not in gh.body
    assert not gh.did(*PATCH)
