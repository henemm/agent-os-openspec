"""Basiszweig in ship.py, Commands und Abgleich (#876) — AC-1 bis AC-6.

Spec: docs/specs/fast/basiszweig-nebenstellen-876.md

* ship.py (AC-1 bis AC-3): `ship.main()` mit gestelltem `gh` (Muster
  tests/test_ship_closes_vermerk_906.py); `_shipping_workflow` liefert den Workflow-State
  mit bzw. ohne `base_branch`, Git-/Netz-Schritte sind ersetzt.
* `workflow.py base-ref` (AC-4): Subprozess in einem hermetischen Wegwerf-Repo
  (Helfer aus tests/test_direct_track_781.py, Muster tests/test_base_branch_875.py).
* Commands/Skills (AC-5): Textpruefung der Quellen und der erzeugten Skills.
* Abgleich (AC-6): `_reconcile_spec_in_main` gegen ein Wegwerf-Repo mit Remote-Refs,
  dazu `reconcile_result`, das den Basiszweig aus dem State durchreicht.
"""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent
sys.path.insert(0, str(TESTS_DIR))

from test_direct_track_781 import (  # noqa: E402
    WF as CLI_WF, _git as _cli_git, _load_workflow, _repo as _cli_repo, _workflow_cli,
)

ZWEIG = "feature-x"
BASIS = f"origin/{ZWEIG}"


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ship = _load("ship_876", "scripts/ship.py")


# --------------------------------------------------------------------- #
# Helfer ship.py (Muster #906)
# --------------------------------------------------------------------- #

def _cp(stdout: str = "", rc: int = 0) -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(args=[], returncode=rc, stdout=stdout, stderr="")


class FakeGh:
    """Simuliert `gh` mit einem PR (#42) auf Branch `feat`; protokolliert alle Aufrufe."""

    def __init__(self, exists: bool = False, body: str = "Closes #876\n"):
        self.exists = exists
        self.body = body
        self.calls: list[tuple] = []

    def __call__(self, *args: str) -> subprocess.CompletedProcess:
        self.calls.append(args)
        if args[:2] == ("pr", "list"):
            if not self.exists:
                return _cp("[]")
            return _cp(json.dumps([{"number": 42, "url": "https://x/pull/42",
                                    "isDraft": False, "baseRefName": ZWEIG}]))
        if args[:2] == ("pr", "create"):
            self.exists = True
            return _cp("https://x/pull/42\n")
        if args[:2] == ("pr", "view"):
            if "body" in args:
                return _cp(json.dumps({"body": self.body}))
            return _cp(json.dumps({"statusCheckRollup": [], "mergeable": "MERGEABLE",
                                   "isDraft": False, "headRefName": "feat",
                                   "url": "https://x/pull/42"}))
        return _cp()

    def did(self, *prefix: str) -> list[tuple]:
        return [c for c in self.calls if c[:len(prefix)] == prefix]

    def create_base(self) -> "str | None":
        creates = self.did("pr", "create")
        assert creates, "Vorbedingung: ship.py legt einen PR an"
        a = list(creates[0])
        return a[a.index("--base") + 1] if "--base" in a else None


@pytest.fixture
def env(monkeypatch):
    def setup(gh: FakeGh, wf: "dict | None"):
        monkeypatch.setattr(ship, "_gh", gh)
        monkeypatch.setattr(ship, "_shipping_workflow", lambda: wf)
        monkeypatch.setattr(ship, "_git", lambda *a: _cp())
        monkeypatch.setattr(ship, "current_branch", lambda: "feat")
        monkeypatch.setattr(ship, "default_branch", lambda: "main")
        monkeypatch.setattr(ship, "stage_dialog", lambda: None)
        trailer = []
        monkeypatch.setattr(ship, "ensure_direct_trailer",
                            lambda base, *a, **k: trailer.append(base))
        monkeypatch.setattr(ship, "push", lambda b: True)
        monkeypatch.setattr(ship.shutil, "which", lambda n: "/usr/bin/" + n)
        monkeypatch.setattr(ship, "wait_ci",
                            lambda n, t, i: ("green", [], {"mergeable": "MERGEABLE",
                                                          "isDraft": False}))
        monkeypatch.setattr(ship, "ship_status", lambda *a, **k: None)
        monkeypatch.setattr(ship, "sync_main_folder", lambda *a, **k: None)
        monkeypatch.setattr(ship, "start_plugin_refresh", lambda *a, **k: True)
        monkeypatch.setattr(ship, "pr_note_files", lambda base: ["changes/876-x.md"])
        waits = []
        monkeypatch.setattr(ship, "wait_for_release",
                            lambda notes, *a, **k: waits.append((notes, a, k)) or True)
        return {"gh": gh, "waits": waits, "trailer": trailer}
    return setup


def _wf(base: "str | None" = BASIS) -> dict:
    wf = {"name": "basiszweig-nebenstellen-876", "issue": "876"}
    if base is not None:
        wf["base_branch"] = base
    return wf


# --------------------------------------------------------------------- #
# AC-1: base_branch des Workflows -> gh pr create --base <zweig>
# --------------------------------------------------------------------- #

def test_ac1_workflow_base_branch_becomes_pr_base(env, capsys):
    """AC-1: Workflow mit base_branch=origin/feature-x, ohne --base -> --base feature-x."""
    e = env(FakeGh(), _wf(BASIS))
    rc = ship.main(["--title", "feat: x", "--no-wait"])
    capsys.readouterr()
    assert rc == 0
    got = e["gh"].create_base()
    assert got == ZWEIG, (
        f"AC-1 #876: gh pr create --base {got!r}, erwartet {ZWEIG!r} aus base_branch={BASIS}"
    )
    assert e["trailer"] == [ZWEIG], (
        f"AC-1 #876: ensure_direct_trailer bekommt nicht den Basiszweig: {e['trailer']!r}"
    )


def test_ac1_dry_run_names_workflow_base(env, capsys):
    """AC-1: auch der Trockenlauf nennt den Basiszweig des Workflows."""
    env(FakeGh(), _wf(BASIS))
    rc = ship.main(["--dry-run"])
    err = capsys.readouterr().err
    assert rc == 0
    assert f"--base {ZWEIG}" in err, f"AC-1 #876: dry-run nennt nicht --base {ZWEIG}: {err!r}"


# --------------------------------------------------------------------- #
# AC-2: ohne base_branch / ohne Workflow -> Default-Branch; --base hat Vorrang
# --------------------------------------------------------------------- #

@pytest.mark.parametrize("wf", [_wf(None), None, {"name": "x", "base_branch": ""}],
                         ids=["ohne-feld", "ohne-workflow", "leeres-feld"])
def test_ac2_without_base_branch_uses_default_branch(env, capsys, wf):
    """AC-2: ohne base_branch bzw. ohne passenden Workflow -> Default-Branch (main)."""
    e = env(FakeGh(), wf)
    rc = ship.main(["--title", "feat: x", "--no-wait"])
    capsys.readouterr()
    assert rc == 0
    assert e["gh"].create_base() == "main", "AC-2 #876: ohne base_branch nicht der Default-Branch"


@pytest.mark.parametrize("wf", [_wf(BASIS), _wf(None), None],
                         ids=["mit-feld", "ohne-feld", "ohne-workflow"])
def test_ac2_explicit_base_always_wins(env, capsys, wf):
    """AC-2: --base hat immer Vorrang, auch vor base_branch des Workflows."""
    e = env(FakeGh(), wf)
    rc = ship.main(["--title", "feat: x", "--no-wait", "--base", "release-1"])
    capsys.readouterr()
    assert rc == 0
    assert e["gh"].create_base() == "release-1", "AC-2 #876: --base hat keinen Vorrang"


# --------------------------------------------------------------------- #
# AC-3: Basis != Default-Branch -> kein Warten auf Veroeffentlichung, Hinweis
# --------------------------------------------------------------------- #

@pytest.mark.parametrize("wf,argv", [
    (_wf(BASIS), []),
    (None, ["--base", ZWEIG]),
], ids=["base_branch", "--base"])
def test_ac3_no_release_wait_on_non_default_base(env, capsys, wf, argv):
    """AC-3: nach dem Merge in eine Nicht-Default-Basis kein wait_for_release, kein RELEASE=,
    Hinweis auf stderr nennt die Basis."""
    e = env(FakeGh(exists=True), wf)
    rc = ship.main(["--merge", "squash", *argv])
    cap = capsys.readouterr()
    assert rc == 0
    assert "MERGED=yes" in cap.out
    assert not e["waits"], (
        f"AC-3 #876: ship.py wartet bei Basis {ZWEIG} auf eine Veroeffentlichung: {e['waits']!r}"
    )
    assert "RELEASE=" not in cap.out, f"AC-3 #876: RELEASE-Zeile trotz Basis {ZWEIG}: {cap.out!r}"
    assert ZWEIG in cap.err, f"AC-3 #876: kein Hinweis mit der Basis {ZWEIG} auf stderr: {cap.err!r}"


def test_ac3_default_base_still_waits_for_release(env, capsys):
    """AC-3 (Gegenprobe): Basis = Default-Branch -> wie bisher Warten und RELEASE=-Zeile."""
    e = env(FakeGh(exists=True), _wf(None))
    rc = ship.main(["--merge", "squash"])
    out = capsys.readouterr().out
    assert rc == 0
    assert e["waits"], "AC-3: auf dem Default-Branch wird nicht mehr auf die Veroeffentlichung gewartet"
    assert "RELEASE=yes" in out


# --------------------------------------------------------------------- #
# AC-4: workflow.py base-ref [<issue-nr|name>]
# --------------------------------------------------------------------- #

def _snapshot(proj: Path) -> dict:
    root = proj / ".claude"
    return {str(p.relative_to(root)): p.read_bytes()
            for p in sorted(root.rglob("*")) if p.is_file() and "_log" not in p.parts}


def _proj_with_workflows(tmp_path: Path) -> Path:
    """Projekt mit aktivem Workflow CLI_WF (base_branch=origin/feature-x) und einem
    zweiten Workflow `andere-877` (issue 877, origin/feature-y)."""
    proj = _cli_repo(tmp_path)
    head = _cli_git(["rev-parse", "HEAD"], proj)
    for zweig in (ZWEIG, "feature-y"):
        _cli_git(["update-ref", f"refs/remotes/origin/{zweig}", head], proj)
    r = _workflow_cli(proj, "start", CLI_WF, "--base", ZWEIG)
    assert r.returncode == 0, f"Vorbedingung: start scheitert: {r.stdout}{r.stderr}"
    wf_dir = proj / ".claude" / "workflows"
    data = json.loads((wf_dir / f"{CLI_WF}.json").read_text())
    assert data.get("base_branch") == BASIS, "Vorbedingung: base_branch gesetzt (#875)"
    other = dict(data, name="andere-877", issue_number="877", base_branch="origin/feature-y")
    (wf_dir / "andere-877.json").write_text(json.dumps(other, indent=2))
    plain = dict(data, name="ohne-feld-878", issue_number="878")
    plain.pop("base_branch", None)
    (wf_dir / "ohne-feld-878.json").write_text(json.dumps(plain, indent=2))
    return proj


def _base_ref(proj: Path, *args: str, active: "str | None" = None) -> str:
    before = _snapshot(proj)
    r = _workflow_cli(proj, "base-ref", *args, active=active)
    assert r.returncode == 0, (
        f"AC-4 #876: `workflow.py base-ref {' '.join(args)}` scheitert: "
        f"rc={r.returncode} stdout={r.stdout!r} stderr={r.stderr!r}"
    )
    assert _snapshot(proj) == before, f"AC-4 #876: base-ref {args!r} veraendert den State"
    return r.stdout.strip()


def test_ac4_base_ref_active_workflow(tmp_path):
    """AC-4: ohne Argument -> Basiszweig des aktiven Workflows."""
    proj = _proj_with_workflows(tmp_path)
    assert _base_ref(proj, active=CLI_WF) == f"BASE_REF={BASIS}"


def test_ac4_base_ref_by_issue_number_and_name(tmp_path):
    """AC-4: per Issue-Nummer (auch mit #) oder Name gewaehlter Workflow."""
    proj = _proj_with_workflows(tmp_path)
    assert _base_ref(proj, "877", active=CLI_WF) == "BASE_REF=origin/feature-y"
    assert _base_ref(proj, "#877", active=CLI_WF) == "BASE_REF=origin/feature-y"
    assert _base_ref(proj, "andere-877", active=CLI_WF) == "BASE_REF=origin/feature-y"


def test_ac4_base_ref_defaults_to_origin_main(tmp_path):
    """AC-4: Workflow ohne Feld, unbekannte Nummer, kein Workflow -> origin/main."""
    proj = _proj_with_workflows(tmp_path)
    assert _base_ref(proj, "878", active=CLI_WF) == "BASE_REF=origin/main"
    assert _base_ref(proj, "999", active=CLI_WF) == "BASE_REF=origin/main"

    leer = _cli_repo(tmp_path, name="leer")
    assert _base_ref(leer) == "BASE_REF=origin/main"


# --------------------------------------------------------------------- #
# AC-5: /60-validate und /70-deploy lesen den Basiszweig ueber base-ref
# --------------------------------------------------------------------- #

AC5_FILES = ["core/commands/60-validate.md", "core/commands/70-deploy.md",
             "skills/60-validate/SKILL.md", "skills/70-deploy/SKILL.md"]
FIXED_MAIN = ["origin/main...HEAD", "HEAD..origin/main", "git fetch origin main"]


@pytest.mark.parametrize("rel", AC5_FILES)
def test_ac5_commands_use_base_ref(rel):
    """AC-5: Commands und erzeugte Skills nutzen `workflow.py base-ref` statt fest origin/main."""
    text = (REPO_ROOT / rel).read_text()
    assert "base-ref" in text, f"AC-5 #876: {rel} liest den Basiszweig nicht ueber base-ref"
    fixed = [s for s in FIXED_MAIN if s in text]
    assert not fixed, f"AC-5 #876: {rel} nutzt weiter fest origin/main: {fixed!r}"


def test_ac5_skills_regenerated():
    """AC-5: die Skills sind aus den Commands neu erzeugt (kein Drift)."""
    r = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"), "--check"],
                       cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, f"AC-5 #876: Skills nicht neu erzeugt: {r.stdout}{r.stderr}"


# --------------------------------------------------------------------- #
# AC-6: _reconcile_spec_in_main prueft gegen den Basiszweig
# --------------------------------------------------------------------- #

SPEC = "docs/specs/fast/x-876.md"


def _reconcile_repo(tmp_path: Path) -> Path:
    """origin/main ohne Spec, origin/feature-x mit Spec (nur Refs, kein Remote)."""
    proj = _cli_repo(tmp_path, name="rec")
    (proj / "docs" / "specs" / "fast").mkdir(parents=True)
    (proj / SPEC).write_text("# Spec\n")
    _cli_git(["add", SPEC], proj)
    _cli_git(["commit", "-q", "-m", "spec"], proj)
    _cli_git(["update-ref", f"refs/remotes/{BASIS}", _cli_git(["rev-parse", "HEAD"], proj)], proj)
    assert subprocess.run(["git", "-C", str(proj), "cat-file", "-e", f"origin/main:{SPEC}"],
                          capture_output=True).returncode != 0, "Vorbedingung: Spec fehlt in origin/main"
    return proj


def test_ac6_reconcile_spec_in_base_branch(tmp_path, monkeypatch):
    """AC-6: Spec nur im Basiszweig -> `ja` mit base_ref; Default bleibt origin/main (`nein`)."""
    proj = _reconcile_repo(tmp_path)
    wf = _load_workflow(tmp_path, monkeypatch)
    assert wf._reconcile_spec_in_main(proj, SPEC) == "nein", "AC-6: Default nicht mehr origin/main"
    try:
        got = wf._reconcile_spec_in_main(proj, SPEC, base_ref=BASIS)
    except TypeError as exc:
        pytest.fail(f"AC-6 #876: _reconcile_spec_in_main nimmt kein base_ref an: {exc}")
    assert got == "ja", f"AC-6 #876: Spec im Basiszweig {BASIS} nicht erkannt: {got!r}"


def test_ac6_reconcile_result_passes_state_base_branch(tmp_path, monkeypatch):
    """AC-6: reconcile_result reicht base_branch aus dem State durch -> spec_in_main = ja."""
    proj = _reconcile_repo(tmp_path)
    wf = _load_workflow(tmp_path, monkeypatch)
    monkeypatch.setattr(wf, "find_project_root", lambda *a, **k: proj)
    monkeypatch.setattr(wf, "_reconcile_pr_merged", lambda *a, **k: "nein")
    monkeypatch.setattr(wf, "_reconcile_issue_closed", lambda *a, **k: "nein")
    data = {"name": "x", "current_phase": "phase5_tdd_red", "spec_file": SPEC,
            "base_branch": BASIS, "test_artifacts": []}
    res = wf.reconcile_result(data)
    assert res["spec_in_main"] == "ja", (
        f"AC-6 #876: reconcile_result prueft nicht gegen base_branch={BASIS}: {res!r}"
    )

    plain = {k: v for k, v in data.items() if k != "base_branch"}
    assert wf.reconcile_result(plain)["spec_in_main"] == "nein", (
        "AC-6: ohne base_branch weiter gegen origin/main"
    )
