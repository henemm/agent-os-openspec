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

    def __init__(self, exists: bool = False, body: str = "Closes #876\n",
                 pr_base: str = ZWEIG):
        self.exists = exists
        self.pr_base = pr_base
        self.body = body
        self.calls: list[tuple] = []

    def __call__(self, *args: str) -> subprocess.CompletedProcess:
        self.calls.append(args)
        if args[:2] == ("pr", "list"):
            if not self.exists:
                return _cp("[]")
            return _cp(json.dumps([{"number": 42, "url": "https://x/pull/42",
                                    "isDraft": False, "baseRefName": self.pr_base}]))
        if args[:2] == ("pr", "create"):
            self.exists = True
            a = list(args)
            self.pr_base = a[a.index("--base") + 1] if "--base" in a else "main"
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
        note_bases = []
        monkeypatch.setattr(ship, "pr_note_files",
                            lambda base: note_bases.append(base) or ["changes/876-x.md"])
        waits = []
        monkeypatch.setattr(ship, "wait_for_release",
                            lambda notes, *a, **k: waits.append((notes, a, k)) or True)
        return {"gh": gh, "waits": waits, "trailer": trailer, "note_bases": note_bases}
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
    e = env(FakeGh(exists=True, pr_base="main"), _wf(None))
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


# --------------------------------------------------------------------- #
# Gegenpruefung (BROKEN): F001 stille Basis-Abfrage, F002 echte PR-Basis,
# F003 base-ref mit archivierten Workflows
# --------------------------------------------------------------------- #

HINT = "Hinweis: kein Workflow passt zu Branch 'feat', kein Spec-Gate-Vermerk"


def _noisy_shipping_workflow(wf: "dict | None"):
    """Wie das echte `_shipping_workflow`: Hinweis auf stderr, ausser mit quiet=True."""
    def fake(quiet: bool = False):
        if wf is None and not quiet:
            ship._note(HINT)
        return wf
    return fake


def test_f001_workflow_base_lookup_is_silent(env, monkeypatch, capsys):
    """F001: die Basis-Abfrage selbst schreibt keinen Hinweis auf stderr."""
    env(FakeGh(), None)
    monkeypatch.setattr(ship, "_shipping_workflow", _noisy_shipping_workflow(None))
    assert ship._workflow_base() is None
    assert capsys.readouterr().err == "", "F001 #876: Basis-Abfrage ist nicht still"


def test_f001_hint_not_doubled_but_visible(env, monkeypatch, capsys):
    """F001: in main() erscheint der Hinweis genau einmal (nicht verdoppelt, weiter sichtbar)."""
    env(FakeGh(), None)
    monkeypatch.setattr(ship, "_shipping_workflow", _noisy_shipping_workflow(None))
    assert ship.main(["--title", "feat: x", "--no-wait"]) == 0
    err = capsys.readouterr().err
    assert err.count(HINT) == 1, f"F001 #876: Hinweis {err.count(HINT)}-mal statt einmal: {err!r}"


def test_f001_stub_without_parameters_still_works(env, capsys):
    """F001: Stubs ohne Parameter (`lambda: wf`, Muster test_ship_*) brechen nicht."""
    env(FakeGh(), _wf(BASIS))
    assert ship._workflow_base() == ZWEIG


def test_f002_real_pr_base_decides_release_wait(env, capsys):
    """F002: bestehender PR gegen feature-x, Workflow ohne Feld -> kein Warten, Notizen gegen
    origin/feature-x."""
    e = env(FakeGh(exists=True, pr_base=ZWEIG), _wf(None))
    assert ship.main(["--merge", "squash"]) == 0
    cap = capsys.readouterr()
    assert not e["waits"], f"F002 #876: wartet trotz PR-Basis {ZWEIG}: {e['waits']!r}"
    assert "RELEASE=" not in cap.out
    assert ZWEIG in cap.err
    assert e["note_bases"] == [BASIS], f"F002 #876: Notizen gegen {e['note_bases']!r}"


def test_f002_real_pr_base_main_waits_for_release(env, capsys):
    """F002: Workflow mit feature-x, bestehender PR aber gegen main -> Warten wie bisher."""
    e = env(FakeGh(exists=True, pr_base="main"), _wf(BASIS))
    assert ship.main(["--merge", "squash"]) == 0
    out = capsys.readouterr().out
    assert e["waits"], "F002 #876: PR gegen main, trotzdem kein Warten"
    assert e["waits"][0][1][2] == "main", f"F002 #876: wartet auf {e['waits'][0]!r}"
    assert "RELEASE=yes" in out
    assert e["note_bases"] == ["origin/main"]


def test_f002_base_option_strips_origin_prefix(env, capsys):
    """F002: `--base origin/feature-x` -> gh pr create --base feature-x."""
    e = env(FakeGh(), None)
    assert ship.main(["--title", "feat: x", "--no-wait", "--base", BASIS]) == 0
    capsys.readouterr()
    assert e["gh"].create_base() == ZWEIG


def _archive(proj: Path, name: str, issue: str, base: str, mtime: float) -> None:
    import os
    arch = proj / ".claude" / "workflows" / "_archive"
    arch.mkdir(parents=True, exist_ok=True)
    src = json.loads((proj / ".claude" / "workflows" / f"{CLI_WF}.json").read_text())
    f = arch / f"{name}.json"
    f.write_text(json.dumps(dict(src, name=name, issue_number=issue, base_branch=base,
                                 current_phase="phase8_complete"), indent=2))
    os.utime(f, (mtime, mtime))


def test_f003_base_ref_falls_back_to_archive(tmp_path):
    """F003: archivierte Workflows per Name/Issue-Nummer; laufende haben Vorrang;
    bei mehreren archivierten gilt der neueste."""
    proj = _proj_with_workflows(tmp_path)
    _archive(proj, "fertig-879-alt", "879", "origin/alt", 1_000_000)
    _archive(proj, "fertig-879-neu", "879", "origin/neu", 2_000_000)
    _archive(proj, "andere-877-alt", "877", "origin/archiv", 3_000_000)
    assert _base_ref(proj, "879", active=CLI_WF) == "BASE_REF=origin/neu"
    assert _base_ref(proj, "#879", active=CLI_WF) == "BASE_REF=origin/neu"
    assert _base_ref(proj, "fertig-879-alt", active=CLI_WF) == "BASE_REF=origin/alt"
    assert _base_ref(proj, "877", active=CLI_WF) == "BASE_REF=origin/feature-y", (
        "F003 #876: laufender Workflow hat Vorrang vor dem Archiv"
    )
