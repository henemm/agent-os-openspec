"""Basiszweig je Workflow (Issue #875, Schritt 1 von Variante D).

Spec: docs/specs/feat-875-basiszweig.md (AC-1 bis AC-12).

* Pruefbasis ohne Feld (AC-3): `adversary_dialog._phase8_base` in einem Wegwerf-Repo
  (Helfer aus tests/test_bash_gate_erkennung_299.py). Gate 5b (Rebase-Pflicht) ist
  entfernt (#1712).
* `start --base`, `set-base`, `set-field` (AC-6 bis AC-10): `core/hooks/workflow.py` als
  Subprozess in einem hermetischen Scratch-Repo (Helfer aus tests/test_direct_track_781.py).
* Helfer und Pruefbasis (AC-11, AC-12): `hook_utils.workflow_base_ref` bzw.
  `adversary_dialog._review_base` / `_phase8_base` direkt (Muster
  tests/test_adversary_rebase_289.py). Neue Namen werden IM Test importiert, damit die
  uebrigen Tests einzeln scheitern.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(TESTS_DIR))
sys.path.insert(0, str(HOOKS_DIR))

import adversary_dialog  # noqa: E402
from test_bash_gate_erkennung_299 import (  # noqa: E402
    _configure, _git,
)
from test_direct_track_781 import (  # noqa: E402
    WF as CLI_WF, _git as _cli_git, _repo as _cli_repo, _state, _state_path,
    _workflow_cli, _write_state,
)

ZWEIG = "feature-x"
BASIS = f"origin/{ZWEIG}"
TIME_RE = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}")


# --------------------------------------------------------------------- #
# AC-3: Pruefbasis ohne base_branch
# --------------------------------------------------------------------- #

def test_default_without_base_uses_origin_main(tmp_path):
    """AC-3: ohne base_branch ist die Pruefbasis merge-base(origin/main, HEAD)."""
    repo = tmp_path / "pb"
    repo.mkdir()
    _git(["init", "-q", "-b", "main"], repo)
    _configure(repo)
    (repo / "a.py").write_text("A = 1\n")
    _git(["add", "a.py"], repo)
    _git(["commit", "-q", "-m", "base"], repo)
    main_sha = _git(["rev-parse", "HEAD"], repo).stdout.strip()
    _git(["update-ref", "refs/remotes/origin/main", main_sha], repo)
    (repo / "a.py").write_text("A = 2\n")
    _git(["commit", "-q", "-am", "own"], repo)
    base, info = adversary_dialog._phase8_base({"name": "alt"}, str(repo))
    assert base == main_sha and "origin/main" in info, (
        f"AC-3: Pruefbasis ohne base_branch weicht von origin/main ab: {base!r} {info!r}"
    )


# --------------------------------------------------------------------- #
# AC-6 bis AC-10: workflow.py start --base / set-base / set-field
# --------------------------------------------------------------------- #

INVALID = ["a..b", "x//y", "x@{1}", "x/", "x.", "x.lock", "a" * 201, "a b"]


def _started(tmp_path: Path, name: str = "proj") -> Path:
    proj = _cli_repo(tmp_path, name=name)
    head = _cli_git(["rev-parse", "HEAD"], proj)
    for zweig in (ZWEIG, "feature-y"):
        _cli_git(["update-ref", f"refs/remotes/origin/{zweig}", head], proj)
    r = _workflow_cli(proj, "start", CLI_WF)
    assert r.returncode == 0, f"Vorbedingung: start scheitert: {r.stdout}{r.stderr}"
    return proj


def test_base_input_validation_rejects_invalid(tmp_path):
    """AC-6: ungueltige Eingaben fuer start --base und set-base werden abgelehnt, State unveraendert."""
    wrong = []
    for i, bad in enumerate(INVALID):
        proj = _cli_repo(tmp_path, name=f"s{i}")
        r = _workflow_cli(proj, "start", CLI_WF, "--base", bad)
        if r.returncode == 0 or _state_path(proj).exists():
            wrong.append(f"  start --base {bad[:30]!r}: rc={r.returncode}, "
                         f"State angelegt={_state_path(proj).exists()}")

    proj = _started(tmp_path, name="setbase")
    before = _state_path(proj).read_text()
    for bad in INVALID:
        r = _workflow_cli(proj, "set-base", f"origin/{bad}", active=CLI_WF)
        if r.returncode == 0 or _state_path(proj).read_text() != before:
            wrong.append(f"  set-base origin/{bad[:30]!r}: rc={r.returncode}, "
                         f"State veraendert={_state_path(proj).read_text() != before}")
    assert not wrong, "AC-6 #875: ungueltige Basiszweig-Eingabe angenommen:\n" + "\n".join(wrong)


def test_start_base_normalizes_to_origin_prefix(tmp_path):
    """AC-7: start --base feature-x -> base_branch = origin/feature-x."""
    proj = _cli_repo(tmp_path)
    head = _cli_git(["rev-parse", "HEAD"], proj)
    _cli_git(["update-ref", f"refs/remotes/origin/{ZWEIG}", head], proj)
    r = _workflow_cli(proj, "start", CLI_WF, "--base", ZWEIG)
    assert r.returncode == 0, f"AC-7: start --base scheitert: {r.stdout}{r.stderr}"
    data = _state(proj)
    assert data.get("name") == CLI_WF, (
        f"AC-7 #875: `--base {ZWEIG}` wurde als Teil des Namens gelesen: {data.get('name')!r}"
    )
    assert data.get("base_branch") == BASIS, (
        f"AC-7 #875: base_branch = {data.get('base_branch')!r}, erwartet {BASIS!r}"
    )


def test_set_base_checks_existence_and_logs_phase_log(tmp_path):
    """AC-8: set-base prueft Existenz, setzt das Feld, protokolliert alt/neu/Zeit im phase_log."""
    proj = _started(tmp_path)
    log_before = list(_state(proj).get("phase_log") or [])
    phase_before = _state(proj).get("current_phase")

    r = _workflow_cli(proj, "set-base", BASIS, active=CLI_WF)
    assert r.returncode == 0, f"AC-8 #875: set-base {BASIS} scheitert: {r.stdout}{r.stderr}"
    data = _state(proj)
    assert data.get("base_branch") == BASIS, f"AC-8: base_branch = {data.get('base_branch')!r}"
    assert data.get("current_phase") == phase_before, "AC-8: set-base darf die Phase nicht aendern"

    r = _workflow_cli(proj, "set-base", "origin/feature-y", active=CLI_WF)
    assert r.returncode == 0, f"AC-8: zweites set-base scheitert: {r.stdout}{r.stderr}"
    data = _state(proj)
    assert data.get("base_branch") == "origin/feature-y"
    new_entries = (data.get("phase_log") or [])[len(log_before):]
    hit = [e for e in new_entries if BASIS in json.dumps(e) and "origin/feature-y" in json.dumps(e)]
    assert hit, (
        f"AC-8 #875: kein phase_log-Eintrag mit altem ({BASIS}) und neuem Wert: {new_entries!r}"
    )
    assert TIME_RE.search(json.dumps(hit[-1])), f"AC-8: phase_log-Eintrag ohne Zeit: {hit[-1]!r}"

    snapshot = _state_path(proj).read_text()
    r = _workflow_cli(proj, "set-base", "origin/gibt-es-nicht", active=CLI_WF)
    assert r.returncode != 0, f"AC-8 #875: set-base auf fehlenden Zweig angenommen: {r.stdout}"
    assert _state_path(proj).read_text() == snapshot, "AC-8: State nach Ablehnung veraendert"


def test_set_base_refused_after_adversary_stamp_unless_force(tmp_path):
    """AC-9: mit Adversary-Stempel nur per --force <grund>; Grund im phase_log."""
    proj = _started(tmp_path)
    data = _state(proj)
    data["adversary_verdict"] = "VERIFIED"
    data["adversary_spawns"] = 1
    data["adversary_results"] = [{"at": "2026-12-11T10:00:00", "verdict": "VERIFIED",
                                  "source": "qa_gate", "spawn": 1}]
    _write_state(proj, data)
    snapshot = _state_path(proj).read_text()

    r = _workflow_cli(proj, "set-base", BASIS, active=CLI_WF)
    assert r.returncode != 0, (
        f"AC-9 #875: set-base nach Adversary-Stempel ohne --force angenommen: {r.stdout}{r.stderr}"
    )
    assert _state_path(proj).read_text() == snapshot, "AC-9: State nach Ablehnung veraendert"

    grund = "Integrationszweig nachgezogen 875"
    r = _workflow_cli(proj, "set-base", BASIS, "--force", grund, active=CLI_WF)
    assert r.returncode == 0, f"AC-9 #875: set-base --force scheitert: {r.stdout}{r.stderr}"
    data = _state(proj)
    assert data.get("base_branch") == BASIS, f"AC-9: base_branch = {data.get('base_branch')!r}"
    assert grund in json.dumps(data.get("phase_log") or []), (
        f"AC-9 #875: Grund steht nicht im phase_log: {data.get('phase_log')!r}"
    )


def test_set_field_protects_base_branch(tmp_path):
    """AC-10: set-field base_branch wird abgewiesen."""
    proj = _started(tmp_path)
    snapshot = _state_path(proj).read_text()
    r = _workflow_cli(proj, "set-field", "base_branch", BASIS, active=CLI_WF)
    assert r.returncode == 1 and "BLOCKED" in r.stderr, (
        f"AC-10 #875: set-field base_branch nicht gesperrt: rc={r.returncode} "
        f"stdout={r.stdout!r} stderr={r.stderr!r}"
    )
    assert _state_path(proj).read_text() == snapshot, "AC-10: State trotz Sperre veraendert"


# --------------------------------------------------------------------- #
# AC-11, AC-12: Helfer und Pruefbasis
# --------------------------------------------------------------------- #

def test_old_state_without_field_defaults_to_origin_main():
    """AC-11: workflow_base_ref(wf) ohne Feld -> origin/main, ohne Migration."""
    try:
        from hook_utils import workflow_base_ref
    except ImportError as exc:
        pytest.fail(f"AC-11 #875: hook_utils.workflow_base_ref fehlt: {exc}")
    alt = {"name": "alt", "current_phase": "phase2_analyse", "workflow_type": "feature"}
    copy = dict(alt)
    assert workflow_base_ref(alt) == "origin/main"
    assert alt == copy, "AC-11: workflow_base_ref darf den State nicht migrieren"
    assert workflow_base_ref({}) == "origin/main"
    assert workflow_base_ref({**alt, "base_branch": BASIS}) == BASIS


def _pb_repo(tmp_path: Path) -> "tuple[Path, str, str]":
    """main-Basis (origin/main), darauf Zweig feature-x (origin/feature-x), darauf eigener Commit."""
    r = tmp_path / "repo"
    r.mkdir()
    _git(["init", "-q", "-b", "main"], r)
    _configure(r)
    (r / "gate.py").write_text("A = 1\n")
    _git(["add", "gate.py"], r)
    _git(["commit", "-q", "-m", "base"], r)
    main_sha = _git(["rev-parse", "HEAD"], r).stdout.strip()
    _git(["update-ref", "refs/remotes/origin/main", main_sha], r)
    _git(["checkout", "-q", "-b", ZWEIG], r)
    (r / "zweig.py").write_text("Z = 1\n")
    _git(["add", "zweig.py"], r)
    _git(["commit", "-q", "-m", "zweig"], r)
    fx_sha = _git(["rev-parse", "HEAD"], r).stdout.strip()
    _git(["update-ref", f"refs/remotes/{BASIS}", fx_sha], r)
    _git(["checkout", "-q", "-b", "arbeit"], r)
    (r / "gate.py").write_text("A = 2\n")
    _git(["commit", "-q", "-am", "eigene"], r)
    return r, main_sha, fx_sha


def test_adversary_review_base_uses_workflow_base(tmp_path):
    """AC-12: _review_base(top, wf) und _phase8_base(wf, top) nutzen origin/<zweig>;
    _review_base ohne wf bleibt bei origin/main."""
    repo, main_sha, fx_sha = _pb_repo(tmp_path)
    top = str(repo)
    wf = {"name": "wf", "base_branch": BASIS}

    assert adversary_dialog._review_base(top) == main_sha, "AC-12: ohne wf nicht origin/main"
    try:
        got = adversary_dialog._review_base(top, wf)
    except TypeError as exc:
        pytest.fail(f"AC-12 #875: _review_base nimmt kein wf an: {exc}")
    assert got == fx_sha, f"AC-12 #875: _review_base(top, wf) = {got!r}, erwartet merge-base mit {BASIS}"

    base, info = adversary_dialog._phase8_base(wf, top)
    assert base == fx_sha, (
        f"AC-12 #875: _phase8_base nutzt nicht {BASIS}: {base!r} ({info!r}), erwartet {fx_sha}"
    )
    assert BASIS in info, f"AC-12 #875: Basis-Info nennt {BASIS} nicht: {info!r}"
