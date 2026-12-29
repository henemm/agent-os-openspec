"""ship.py stellt den Schließ-Vermerk `Closes #N` sicher (#906) — AC-1 bis AC-5.

Spec: docs/specs/fast/ship-closes-vermerk.md

Kein Netz: `ship._gh` ist durch einen Fake mit PR-Zustand ersetzt, der alle Aufrufe
protokolliert; `_shipping_workflow` liefert den Workflow (bzw. None). Git-/Netz-Schritte
von main() (push, Branch, Trailer, CI-Warten, Status) sind ersetzt.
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
    def setup(gh: FakeGh, issue="906"):
        monkeypatch.setattr(ship, "_gh", gh)
        wf = None if issue is None else {"name": "ship-closes-vermerk", "issue": issue}
        monkeypatch.setattr(ship, "_shipping_workflow", lambda: wf)
        monkeypatch.setattr(ship, "_git", lambda *a: _cp())
        monkeypatch.setattr(ship, "current_branch", lambda: "feat")
        monkeypatch.setattr(ship, "default_branch", lambda: "main")
        monkeypatch.setattr(ship, "push", lambda b: True)
        monkeypatch.setattr(ship.shutil, "which", lambda n: "/usr/bin/" + n)
        monkeypatch.setattr(ship, "wait_ci",
                            lambda n, t, i: ("green", [], {"mergeable": "MERGEABLE",
                                                          "isDraft": False}))
        monkeypatch.setattr(ship, "ship_status", lambda *a, **k: None)
        monkeypatch.setattr(ship, "start_plugin_refresh", lambda *a, **k: True)
        return gh
    return setup


def test_ac1_merge_with_vermerk(env, capsys):
    gh = env(FakeGh(body="Beschreibung\n\nCloses #906\n"))
    assert ship._issue_number() == 906
    rc = ship.main(["--merge", "squash"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "MERGED=yes" in out
    assert gh.did("pr", "merge"), "PR mit Vermerk wird gemergt"
    assert not gh.did(*PATCH), "Vermerk vorhanden: kein Edit"
    # Groß/Klein egal, auch Fixes/Resolves zählen
    assert ship.ensure_closes(42, 906) is True
    gh.body = "fixes #906"
    assert ship.ensure_closes(42, 906) is True
    gh.body = "RESOLVES #906"
    assert ship.ensure_closes(42, 906) is True
    assert not gh.did(*PATCH)


def test_ac2_missing_vermerk_is_added_before_merge(env, capsys):
    gh = env(FakeGh(body="Nur Beschreibung, siehe #9061"))
    rc = ship.main(["--merge", "squash"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "MERGED=yes" in out
    edits = gh.did(*PATCH)
    assert edits, "fehlender Vermerk wird per REST-Aufruf ergänzt"
    assert "Closes #906" in gh.body
    assert gh.body.startswith("Nur Beschreibung, siehe #9061")
    merge_idx = gh.calls.index(gh.did("pr", "merge")[0])
    assert gh.calls.index(edits[0]) < merge_idx, "Edit vor dem Merge"
    # #9061 zählt nicht als Vermerk für #906
    gh.body = "Closes #9061"
    assert ship.ensure_closes(42, 906) is True
    assert gh.body == "Closes #9061\n\nCloses #906"


def test_ac2_edit_fails_no_merge(env, capsys):
    gh = env(FakeGh(body="ohne", edit_works=False))
    rc = ship.main(["--merge", "squash"])
    out = capsys.readouterr().out
    assert rc == 1
    assert "MERGED=no" in out
    assert not gh.did("pr", "merge")
    assert ship.ensure_closes(42, 906) is False


@pytest.mark.parametrize("body", ["Text\n\nCloses #1300", "fixes #7", "RESOLVED #12."])
def test_1304_ohne_workflow_zaehlt_vermerk_im_pr_text(env, capsys, body):
    gh = env(FakeGh(body=body), issue=None)
    assert ship._issue_number() is None
    assert ship.main(["--merge", "squash"]) == 0
    assert "MERGED=yes" in capsys.readouterr().out
    assert gh.did("pr", "merge")
    assert not gh.did(*PATCH), "PR-Text bleibt unverändert"


@pytest.mark.parametrize("body", ["", "siehe #1300", "Closes #<N>", "Closes #0", "encloses #5"])
def test_1304_ohne_workflow_ohne_vermerk_kein_merge(env, monkeypatch, capsys, body):
    gh = env(FakeGh(body=body), issue=None)
    monkeypatch.setattr(ship, "current_branch", lambda: "fix/1300-entscheidungskarte")
    assert ship.main(["--merge", "squash"]) == 1
    captured = capsys.readouterr()
    assert "MERGED=no" in captured.out
    assert "im PR-Text steht keiner" in captured.err
    assert not gh.did("pr", "merge")
    assert not gh.did(*PATCH), "nichts aus dem Branch-Namen raten (#912)"


def test_1304_pr_text_nicht_lesbar_nennt_grund(env, monkeypatch, capsys):
    gh = env(FakeGh(body="Closes #1300"), issue=None)
    monkeypatch.setattr(ship, "_pr_body", lambda n: None)
    assert ship.main(["--merge", "squash"]) == 1
    captured = capsys.readouterr()
    assert "MERGED=no" in captured.out
    assert "PR-Text nicht lesbar" in captured.err
    assert not gh.did("pr", "merge")


def test_ac3_non_numeric_issue_is_unknown(env):
    env(FakeGh(), issue="abc")
    assert ship._issue_number() is None


def test_ac4_without_merge_adds_vermerk_no_abort(env, capsys):
    gh = env(FakeGh(body="Beschreibung"))
    rc = ship.main([])
    out = capsys.readouterr().out
    assert rc == 0
    assert "MERGED=skipped" in out
    assert not gh.did("pr", "merge")
    assert gh.did(*PATCH), "Vermerk wird auch ohne --merge ergänzt"
    assert "Closes #906" in gh.body


def test_ac4_without_merge_no_issue_no_abort(env, capsys):
    gh = env(FakeGh(body="Beschreibung"), issue=None)
    rc = ship.main([])
    out = capsys.readouterr().out
    assert rc == 0
    assert "MERGED=skipped" in out
    assert not gh.did(*PATCH)
    assert not gh.did("pr", "merge")


def test_ac5_new_pr_title_only_gets_vermerk(env, capsys):
    gh = env(FakeGh(exists=False))
    rc = ship.main(["--title", "fix: etwas"])
    capsys.readouterr()
    assert rc == 0
    assert gh.did("pr", "create")
    assert "Closes #906" in gh.body


def test_ac5_new_pr_body_file_without_vermerk(env, capsys, tmp_path):
    bf = tmp_path / "body.md"
    bf.write_text("Text ohne Vermerk\n")
    gh = env(FakeGh(exists=False))
    rc = ship.main(["--title", "fix: etwas", "--body-file", str(bf)])
    capsys.readouterr()
    assert rc == 0
    assert gh.did("pr", "create")
    assert "Text ohne Vermerk" in gh.body
    assert "Closes #906" in gh.body


@pytest.mark.parametrize("state", [
    {"issue_number": "912"},
    {"issue_number": 912, "issue": None},
    {"issue_number": "#912", "issue": "7"},
    {"issue_number": None, "issue": "912"},
    {"issue_claim": {"issue": "912"}},
])
def test_912_issue_number_aus_state(env, monkeypatch, capsys, state):
    gh = env(FakeGh(body="Beschreibung\n\nCloses #912"))
    monkeypatch.setattr(ship, "_shipping_workflow", lambda: {"name": "ship-x", **state})
    assert ship._issue_number() == 912
    assert ship.main(["--merge", "squash"]) == 0
    assert "MERGED=yes" in capsys.readouterr().out
    assert gh.did("pr", "merge")


@pytest.mark.parametrize("state", [
    {}, {"issue_number": "abc"}, {"issue_number": "0"}, {"issue_number": True},
    {"issue_claim": "kaputt"}, {"name": "fix-404-seite"},
])
def test_912_unbekannt_bleibt_unbekannt(env, monkeypatch, state):
    env(FakeGh())
    monkeypatch.setattr(ship, "_shipping_workflow", lambda: {"name": "ship-x", **state})
    assert ship._issue_number() is None, "nie aus dem Namen raten: schlösse ein fremdes Issue"


def test_912_branch_match_ueber_issue_number():
    wf = {"name": "ship-x", "issue_number": "912"}
    assert ship._branch_match(wf, "worktree-issue-912") == 1
    assert ship._branch_match(wf, "worktree-issue-9120") == 0


@pytest.mark.parametrize("body", ["Teil von #1712.\n\nRefs #1712", "refs #7"])
def test_1712_teilauslieferung_ohne_workflow_mit_refs(env, capsys, body):
    """#1712: ohne Workflow darf ein Teil-PR mit `Refs #N` gemergt werden."""
    gh = env(FakeGh(body=body), issue=None)
    assert ship.main(["--merge", "squash"]) == 0
    assert "MERGED=yes" in capsys.readouterr().out
    assert gh.did("pr", "merge")
    assert not gh.did(*PATCH)
