"""ship.py bringt den PR-Zweig vor dem Merge auf den Stand der Basis (#1426) — AC-1 bis AC-6.

Spec: docs/specs/fast/ship-nacheinander-1426.md

Kein Netz: `ship._gh` ist ein Fake, der die Vergleichsabfrage (`gh api .../compare/...`),
`gh pr update-branch` und `gh pr merge` simuliert und alle Aufrufe protokolliert;
`wait_ci` ist ein Fake mit vorgegebenen Ergebnissen. AC-7 wird im Betrieb belegt.
"""

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ship = _load("ship_1426", "scripts/ship.py")


def _cp(stdout: str = "", rc: int = 0, stderr: str = "") -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(args=[], returncode=rc, stdout=stdout, stderr=stderr)


class FakeGh:
    """PR #42 auf `feat`, Basis `main`. `behind` = Liste der behind_by-Antworten der Reihe nach
    (letzter Wert bleibt stehen); `None` als Wert = API-Fehler. `merge_rc` = Exit-Codes von
    `gh pr merge` der Reihe nach."""

    def __init__(self, behind=(0,), merge_rc=(0,), update_rc=0, stale=0, old_gh=False):
        self.old_gh = old_gh   # #1495: gh ohne `pr update-branch` (z. B. 2.45.0)
        self.behind = list(behind)
        self.head = 0          # Kopf-Nummer, waechst mit jedem update-branch
        self.stale = stale     # so viele Abfragen nach einem Update zeigen noch den alten Kopf
        self._stale_left = 0
        self.merge_rc = list(merge_rc)
        self.update_rc = update_rc
        self.calls: list[tuple] = []

    def _next(self, seq):
        return seq.pop(0) if len(seq) > 1 else seq[0]

    def __call__(self, *args: str) -> subprocess.CompletedProcess:
        self.calls.append(args)
        if args[:2] == ("pr", "list"):
            return _cp(json.dumps([{"number": 42, "url": "https://x/pull/42",
                                    "isDraft": False, "baseRefName": "main"}]))
        if args[:2] == ("pr", "view"):
            if "body" in args:
                return _cp(json.dumps({"body": "Closes #1426"}))
            head = self.head
            if self._stale_left:
                self._stale_left -= 1
                head -= 1
            self.calls.append(("seen-head", head))
            return _cp(json.dumps({"statusCheckRollup": [], "mergeable": "MERGEABLE",
                                   "isDraft": False, "headRefName": "feat",
                                   "headRefOid": f"sha{head}", "baseRefName": "main",
                                   "url": "https://x/pull/42"}))
        if args[:1] == ("api",) and "/compare/" in args[1]:
            assert args[1].startswith("repos/o/r/compare/main...sha")
            value = self._next(self.behind)
            if value is None:
                return _cp(rc=1, stderr="HTTP 502")
            return _cp(f"{value}\n")
        if args[:2] == ("pr", "update-branch") and self.old_gh:
            return _cp(rc=1, stderr='unknown command "update-branch" for "gh pr"')
        if args[:3] == ("api", "-X", "PUT") and args[3].endswith("/pulls/42/update-branch"):
            assert args[3] == "repos/o/r/pulls/42/update-branch"
            self.head += 1
            self._stale_left = self.stale
            return _cp(rc=self.update_rc)
        if args[:2] == ("pr", "update-branch"):
            assert args[2] == "42"
            if self.update_rc == 0:
                self.head += 1
                self._stale_left = self.stale
            return _cp(rc=self.update_rc)
        if args[:2] == ("pr", "merge"):
            rc = self._next(self.merge_rc)
            return _cp(rc=rc, stderr="" if rc == 0 else "Head branch is not up to date")
        return _cp()

    def did(self, *prefix: str) -> list[tuple]:
        return [c for c in self.calls if c[:len(prefix)] == prefix]


@pytest.fixture
def env(monkeypatch):
    def setup(gh: FakeGh, ci=("green",)):
        ci = list(ci)
        ci_calls: list = []

        def fake_wait_ci(n, t, i):
            ci_calls.append(n)
            gh.calls.append(("wait_ci",))
            state = ci.pop(0) if len(ci) > 1 else ci[0]
            failed = ["tests"] if state == "red" else []
            return state, failed, {"mergeable": "MERGEABLE", "isDraft": False}

        monkeypatch.setattr(ship, "_gh", gh)
        monkeypatch.setattr(ship, "_origin_repo", lambda: "o/r")
        monkeypatch.setattr(ship, "_shipping_workflow",
                            lambda: {"name": "ship-nacheinander", "issue": "1426"})
        monkeypatch.setattr(ship, "_git", lambda *a: _cp())
        monkeypatch.setattr(ship, "current_branch", lambda: "feat")
        monkeypatch.setattr(ship, "default_branch", lambda: "main")
        monkeypatch.setattr(ship, "stage_dialog", lambda: None)
        monkeypatch.setattr(ship, "ensure_direct_trailer", lambda *a, **k: None)
        monkeypatch.setattr(ship, "push", lambda b: True)
        monkeypatch.setattr(ship.shutil, "which", lambda n: "/usr/bin/" + n)
        monkeypatch.setattr(ship, "wait_ci", fake_wait_ci)
        monkeypatch.setattr(ship, "ship_status", lambda *a, **k: None)
        monkeypatch.setattr(ship, "start_plugin_refresh", lambda *a, **k: True)
        monkeypatch.setattr(ship, "sync_main_folder", lambda: None)
        monkeypatch.setattr(ship, "pr_note_files", lambda base: [])
        monkeypatch.setattr(ship.time, "sleep", lambda s: None)
        return gh, ci_calls
    return setup


def _idx(gh: FakeGh, call: tuple) -> int:
    return gh.calls.index(call)


def test_ac1_behind_updates_and_waits_ci_again(env, capsys):
    gh, ci_calls = env(FakeGh(behind=(2, 0)))
    rc = ship.main(["--merge", "squash"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "MERGED=yes" in out
    updates = gh.did("pr", "update-branch")
    assert len(updates) == 1
    assert _idx(gh, updates[0]) < _idx(gh, gh.did("pr", "merge")[0]), "Update vor dem Merge"
    assert len(ci_calls) == 2, "nach dem Update wird die CI erneut abgewartet"


def test_ac2_not_behind_no_update_no_extra_wait(env, capsys):
    gh, ci_calls = env(FakeGh(behind=(0,)))
    rc = ship.main(["--merge", "squash"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "MERGED=yes" in out
    assert not gh.did("pr", "update-branch")
    assert len(ci_calls) == 1
    assert "UPDATED=" not in out


@pytest.mark.parametrize("state", ["red", "timeout"])
def test_ac3_ci_after_update_not_green_no_merge(env, capsys, state):
    gh, _ = env(FakeGh(behind=(1, 0)), ci=("green", state))
    rc = ship.main(["--merge", "squash"])
    out = capsys.readouterr().out
    assert rc == 1
    assert "MERGED=no" in out
    assert f"CI={state}" in out
    assert gh.did("pr", "update-branch")
    assert not gh.did("pr", "merge")


def test_ac4_still_behind_after_three_rounds_no_merge(env, capsys):
    gh, ci_calls = env(FakeGh(behind=(1,)))
    rc = ship.main(["--merge", "squash"])
    captured = capsys.readouterr()
    assert rc == 1
    assert "MERGED=no" in captured.out
    assert len(gh.did("pr", "update-branch")) == 3
    assert not gh.did("pr", "merge")
    assert "Basis" in captured.err and "3" in captured.err, "verständliche Meldung"
    assert "UPDATED=3" in captured.out


def test_ac5_behind_unknown_merges_as_before(env, capsys):
    gh, ci_calls = env(FakeGh(behind=(None,)))
    assert ship.behind_by(42) is None
    rc = ship.main(["--merge", "squash"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "MERGED=yes" in out
    assert not gh.did("pr", "update-branch")
    assert len(ci_calls) == 1


def test_ac5_garbage_answer_is_unknown(env):
    gh, _ = env(FakeGh(behind=("kaputt",)))
    assert ship.behind_by(42) is None


def test_ac6_updated_rounds_in_output(env, capsys):
    env(FakeGh(behind=(3, 1, 0)))
    rc = ship.main(["--merge", "squash"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "UPDATED=2" in out
    assert "MERGED=yes" in out


def test_merge_rejected_behind_retries_once(env, capsys):
    # Vorab aktuell, Merge wird abgelehnt (Basis zog weiter), danach einmal aktualisieren
    gh, ci_calls = env(FakeGh(behind=(0, 1, 1, 0), merge_rc=(1, 0)))
    rc = ship.main(["--merge", "squash"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "MERGED=yes" in out
    assert len(gh.did("pr", "merge")) == 2
    assert len(gh.did("pr", "update-branch")) == 1
    assert len(ci_calls) == 2


def test_merge_rejected_not_behind_no_retry(env, capsys):
    gh, _ = env(FakeGh(behind=(0,), merge_rc=(1,)))
    rc = ship.main(["--merge", "squash"])
    out = capsys.readouterr().out
    assert rc == 1
    assert "MERGED=no" in out
    assert len(gh.did("pr", "merge")) == 1
    assert not gh.did("pr", "update-branch")


def test_wait_ci_only_after_new_head(env, capsys):
    # Gleich nach update-branch zeigt GitHub noch zweimal den alten Kopf
    gh, ci_calls = env(FakeGh(behind=(1, 0), stale=2))
    rc = ship.main(["--merge", "squash"])
    assert "MERGED=yes" in capsys.readouterr().out
    assert rc == 0
    upd = _idx(gh, gh.did("pr", "update-branch")[0])
    second_wait = [i for i, c in enumerate(gh.calls) if c == ("wait_ci",)][1]
    seen = [c[1] for c in gh.calls[upd:second_wait] if c[0] == "seen-head"]
    assert seen[:2] == [0, 0], "alter Kopf wird abgewartet"
    assert seen[-1] == 1, "wait_ci erst nach dem neuen Kopf"


def test_head_never_changes_no_merge(env, monkeypatch, capsys):
    monkeypatch.setattr(ship, "HEAD_WAIT_S", 0)
    gh, ci_calls = env(FakeGh(behind=(1, 0), stale=10**6))
    rc = ship.main(["--merge", "squash"])
    captured = capsys.readouterr()
    assert rc == 1
    assert "MERGED=no" in captured.out
    assert "kein neuer Stand" in captured.err
    assert len(ci_calls) == 1, "keine CI des alten Stands als Beleg"
    assert not gh.did("pr", "merge")


def test_ac8_update_branch_fails_no_merge(env, capsys):
    gh, ci_calls = env(FakeGh(behind=(1,), update_rc=1))
    rc = ship.main(["--merge", "squash"])
    captured = capsys.readouterr()
    assert rc == 1
    assert "MERGED=no" in captured.out
    assert "update-branch fehlgeschlagen" in captured.err
    assert gh.did("pr", "update-branch")
    assert not gh.did("pr", "merge")
    assert len(ci_calls) == 1


def test_ac8_update_branch_fails_in_retry_no_second_merge(env, capsys):
    gh, ci_calls = env(FakeGh(behind=(0, 1, 1), merge_rc=(1,), update_rc=1))
    rc = ship.main(["--merge", "squash"])
    captured = capsys.readouterr()
    assert rc == 1
    assert "MERGED=no" in captured.out
    assert "MERGED=yes" not in captured.out
    assert len(gh.did("pr", "update-branch")) == 1
    assert len(gh.did("pr", "merge")) == 1, "nach gescheitertem Update kein zweiter Merge"


def test_1495_old_gh_falls_back_to_api(env, capsys):
    gh, ci_calls = env(FakeGh(behind=(1, 0), old_gh=True))
    rc = ship.main(["--merge", "squash"])
    captured = capsys.readouterr()
    assert rc == 0
    assert "MERGED=yes" in captured.out
    assert gh.did("api", "-X", "PUT")
    assert gh.did("pr", "merge")


def test_1495_api_fallback_failure_no_merge(env, capsys):
    gh, _ = env(FakeGh(behind=(1,), old_gh=True, update_rc=1))
    rc = ship.main(["--merge", "squash"])
    captured = capsys.readouterr()
    assert rc == 1
    assert "update-branch fehlgeschlagen" in captured.err
    assert not gh.did("pr", "merge")
