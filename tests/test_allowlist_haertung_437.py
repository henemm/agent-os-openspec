"""RED-Tests fuer Issue #437: Restbefunde der Immer-erlaubt-Liste (aus #411).

Spec: docs/specs/fix-437-allowlist-haertung.md (AC-1 bis AC-7).

1. Relative Symlinks: `docs/lnk/x.py` mit `docs/lnk -> ../src` galt relativ als
   frei, absolut als geprueft. Soll: relativ = absolut.
2. `.gitignore` unverankert: `src/x.gitignore.py` galt als frei. Soll: nur der
   vollstaendige Dateiname `.gitignore`.

Kein Mock-Theater: echte Verzeichnisse und Symlinks auf `tmp_path`; nur die
Wurzel-Aufloesung wird injiziert (Muster: tests/test_always_allowed_worktree_409.py).
"""

import json
import os
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

import hook_utils  # noqa: E402

_WF_NAME = "wf-437"
_WF_CREATED = "2026-12-05T10:00:00.000000"


def _allowed(p) -> bool:
    return hook_utils.is_hook_always_allowed(str(p))


def _proj(tmp_path, monkeypatch) -> Path:
    proj = tmp_path.resolve() / "proj"
    (proj / "src").mkdir(parents=True)
    (proj / "docs" / "sub").mkdir(parents=True)
    (proj / ".git").mkdir()
    (proj / "docs" / "lnk").symlink_to("../src")
    (proj / "docs" / "lnk2").symlink_to("sub")
    monkeypatch.chdir(proj)
    monkeypatch.setattr(hook_utils, "_find_worktree_root", lambda: None)
    monkeypatch.setattr(hook_utils, "find_project_root", lambda: proj)
    return proj


def test_relativer_symlink_auf_code_ist_nicht_frei(tmp_path, monkeypatch):
    """AC-1.
    GIVEN `docs/lnk -> ../src`, Arbeitsverzeichnis im Projekt
    WHEN `docs/lnk/x.py` relativ geprueft wird
    THEN False und identisch mit dem absoluten Pfad.
    """
    proj = _proj(tmp_path, monkeypatch)
    absolut = _allowed(proj / "docs" / "lnk" / "x.py")
    assert absolut is False
    assert _allowed("docs/lnk/x.py") is False
    assert _allowed("./docs/lnk/x.py") is False
    assert _allowed("docs/lnk/x.py") == absolut


def test_relativer_symlink_auf_docs_bleibt_frei(tmp_path, monkeypatch):
    """AC-2.
    GIVEN `docs/lnk2 -> sub` (Ziel unter docs)
    WHEN `docs/lnk2/a.txt` bzw. `docs/lnk2/a.py` relativ geprueft wird
    THEN frei.
    """
    _proj(tmp_path, monkeypatch)
    assert _allowed("docs/lnk2/a.txt") is True
    assert _allowed("docs/lnk2/a.py") is True


def test_gitignore_mitten_im_namen_ist_nicht_frei(tmp_path, monkeypatch):
    """AC-3.
    GIVEN `src/x.gitignore.py`, `src/.gitignore.py`, `x.gitignore`
    WHEN geprueft (relativ und absolut)
    THEN jeweils False.
    """
    proj = _proj(tmp_path, monkeypatch)
    for rel in ("src/x.gitignore.py", "src/.gitignore.py", "x.gitignore"):
        assert _allowed(rel) is False, rel
        assert _allowed(proj / rel) is False, rel


def test_echte_gitignore_bleibt_frei(tmp_path, monkeypatch):
    """AC-4.
    GIVEN `.gitignore` und `sub/.gitignore`
    WHEN geprueft (relativ und absolut)
    THEN jeweils True.
    """
    proj = _proj(tmp_path, monkeypatch)
    for rel in (".gitignore", "src/.gitignore"):
        assert _allowed(rel) is True, rel
        assert _allowed(proj / rel) is True, rel


def test_symlink_nach_aussen_kein_absturz(tmp_path, monkeypatch):
    """Test-Plan 5 (Known Limitation).
    GIVEN `docs/out -> <ausserhalb>`
    WHEN der relative Pfad geprueft wird
    THEN kein Absturz, lexikalisches Ergebnis (`docs/...` frei).
    """
    proj = _proj(tmp_path, monkeypatch)
    outside = tmp_path.resolve() / "outside"
    outside.mkdir()
    (proj / "docs" / "out").symlink_to(outside)
    assert _allowed("docs/out/x.py") is True
    # Ausbruch- und NUL-Regeln bleiben vor der Aufloesung
    assert _allowed("../outside/x.md") is False
    assert _allowed("docs/lnk/a\x00.py") is False


def test_bestehende_409_tests_bleiben_gruen():
    """AC-5.
    GIVEN die Tests aus #409/#411
    WHEN sie laufen
    THEN alle gruen.
    """
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
         str(REPO_ROOT / "tests" / "test_always_allowed_worktree_409.py")],
        capture_output=True, text=True, cwd=str(REPO_ROOT), timeout=300,
    )
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-2000:]


def _make_gate_fixture(tmp_path: Path) -> "tuple[Path, Path]":
    base = tmp_path.resolve()
    main = base / "main"
    (main / ".git" / "worktrees" / "wt1").mkdir(parents=True)
    wt = main / ".claude" / "worktrees" / "wt1"
    wt.mkdir(parents=True)
    (wt / ".git").write_text(f"gitdir: {main / '.git' / 'worktrees' / 'wt1'}\n")
    for d in (wt / "src", wt / "docs", wt / ".claude"):
        d.mkdir(parents=True, exist_ok=True)
    (wt / "docs" / "lnk").symlink_to("../src")
    wf_dir = main / ".claude" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    (wf_dir / f"{_WF_NAME}.json").write_text(json.dumps({
        "name": _WF_NAME,
        "workflow_type": "feature",
        "current_phase": "phase6_implement",
        "created": _WF_CREATED,
        "test_artifacts": [],
    }))
    (wt / ".claude" / "active_workflow").write_text(_WF_NAME + "\n")
    return main, wt


def _run_hook(script: str, wt: Path, file_path: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env.pop("OPENSPEC_FRAMEWORK", None)
    env.update({"CLAUDE_PROJECT_DIR": str(wt), "OPENSPEC_ACTIVE_WORKFLOW": _WF_NAME})
    payload = {"tool_name": "Edit", "tool_input": {"file_path": file_path}}
    return subprocess.run(
        [sys.executable, str(HOOKS_DIR / script)],
        input=json.dumps(payload), capture_output=True, text=True,
        env=env, cwd=str(wt), timeout=60,
    )


def test_tdd_enforcement_blockt_relativen_symlink_subprocess(tmp_path):
    """AC-6.
    GIVEN Workflow in phase6 ohne RED-Artefakt, `docs/lnk -> ../src` im Worktree
    WHEN tdd_enforcement einen Edit an `docs/lnk/x.py` (relativ) bekommt
    THEN Exit 2. Gegenprobe: `docs/a.md` bleibt frei.
    """
    _main, wt = _make_gate_fixture(tmp_path)
    r = _run_hook("tdd_enforcement.py", wt, "docs/lnk/x.py")
    assert r.returncode == 2, f"exit={r.returncode}, stderr={r.stderr!r}"
    ok = _run_hook("tdd_enforcement.py", wt, "docs/a.md")
    assert ok.returncode == 0, ok.stderr


def test_changelog_und_version_437():
    """AC-7.
    GIVEN die Auslieferung
    WHEN CHANGELOG und Plugin-Version geprueft werden
    THEN der CHANGELOG-Abschnitt 4.32.5 nennt #437 und plugin.json steht auf
    mindestens 4.32.5 (spaetere Versionen erlaubt).
    """
    import re
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text()
    m = re.search(r"^## \[?4\.32\.5\]?.*?(?=^## |\Z)", changelog, re.M | re.S)
    assert m, "kein 4.32.5-Abschnitt im CHANGELOG"
    assert "#437" in m.group(0), m.group(0)
    version = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text())["version"]
    assert tuple(int(x) for x in version.split(".")) >= (4, 32, 5), version
