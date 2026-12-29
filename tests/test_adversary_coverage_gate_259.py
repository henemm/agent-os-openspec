"""TDD RED — Issue #259: Adversary-Dialog-Nachweis an die tatsächliche Änderungsmenge binden.

AC-1 … AC-14 (docs/specs/fix-259-adversary-diff-binding.md) laufen Ende-zu-Ende über die echten
Hook-Skripte in Wegwerf-Repos (echte Commits, Bare-Repo als `origin`, `git worktree add`); AC-10
in-process, AC-15 als Pfad-Tabelle, AC-16 als Doku-Prüfung. Hermetik (#265):
cwd/CLAUDE_PROJECT_DIR im tmp-Projekt, ohne Sitzungs-/GIT_*-Variablen und globale Git-Config;
den aktiven Workflow setzt nur `.claude/active_workflow` im tmp-Projekt. Neues Verhalten wird
erst im Test angesprochen. Regressionswächter (heute grün) nennen ihre rote Gegenprobe.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import types
from datetime import datetime
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

WF = "wf-259"
DIALOG = f"docs/artifacts/{WF}/adversary-dialog.md"  # Standardpfad dieses Workflows
FOREIGN = "docs/artifacts/wf-A/adversary-dialog.md"  # Protokoll von Workflow A (F001)
GENERIC = "docs/artifacts/adversary-dialog.md"  # F004: 'docs/artifacts/<leer>/…'
MOD_A, MOD_B, MOD_C = "src_A/module_a.py", "src/module_b.py", "src/module_c.py"
COVERED = {"cited": (MOD_A, MOD_B), "rel": DIALOG}  # eigenes Protokoll zitiert alles
VERIFIED = "VERIFIED:Tests PASSED: 5 passed"
CFG_OFF = ("adversary_coverage_gate:\n  enabled: false\n"
           # #444 F004: Fixture-Spec existiert; Freigabe-Gates sind nicht Teil dieses Tests
           "adr_gate:\n  enabled: false\npo_briefing_gate:\n  enabled: false\n")
# Meldungs-Kerne aus dem Spec-Abschnitt "Error Handling"
UNCOVERED, PARTIAL = "nicht zitiert", "teilweise gestagt"
GIT_ERROR, DEGRADED = "nicht ermittelbar", "nur HEAD"
OUTSIDE_RE = re.compile(r"au(ß|ss)erhalb")  # F002
NON_CODE = ("docs/helper.py", "tests/test_mod.py", "scripts/tool.py", "src/notes.md",
            "src/data.json", "src/conf.yaml")
GREEN_OUTPUT = ("============================= test session starts ==============================\n"
                "collected 5 items\n\ntests/test_gate.py .....\n\n"
                "============================= 5 passed in 0.12s ==============================\n")
_SCRUBBED = {"CLAUDE_TOOL_INPUT", "CLAUDE_TOOL_NAME", "CLAUDE_PROJECT_DIR", "CLAUDE_PLUGIN_ROOT",
             "CLAUDE_CODE_SESSION_ID", "OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK",
             "PYTHONPATH"}


def _env(project_dir=None, **extra) -> dict:
    """Hermetisch: ohne Sitzungs- und GIT_*-Variablen, ohne globale/System-Git-Config."""
    env = {k: v for k, v in os.environ.items() if k not in _SCRUBBED and not k.startswith("GIT_")}
    env.update(GIT_TERMINAL_PROMPT="0", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    if project_dir is not None:
        env["CLAUDE_PROJECT_DIR"] = str(project_dir)
    return {**env, **extra}


def _run(script, args: list, cwd: Path, env=None, stdin=None, check=False):
    """Hook-Skript aus core/hooks (bei script=None: `python -c …`), cwd im tmp-Projekt."""
    io = {"input": stdin} if stdin is not None else {"stdin": subprocess.DEVNULL}
    head = [str(HOOKS_DIR / script)] if script else []
    r = subprocess.run([sys.executable, *head, *args], capture_output=True, text=True,
                       cwd=str(cwd), env=env or _env(cwd), timeout=60, **io)
    assert not check or r.returncode == 0, f"{script} {args}: {r.stdout}{r.stderr}"
    return r


def _git(args: list, cwd: Path) -> str:
    r = subprocess.run(["git", "-c", "user.email=t@t.invalid", "-c", "user.name=Test",
                        "-c", "commit.gpgsign=false", *args],
                       cwd=str(cwd), capture_output=True, text=True, env=_env())
    assert r.returncode == 0, f"git {args}: {r.stderr}"
    return r.stdout.strip()


def _sha(cwd: Path) -> str:
    return _git(["rev-parse", "HEAD"], cwd)


def _write(root: Path, rel: str, text: "str | None" = None) -> Path:
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# {rel}\nVALUE = 1\n" if text is None else text)
    return path


def _new(root: Path, *rels: str, stage=False, commit=None):
    """Dateien mit Standardinhalt anlegen; optional stagen bzw. committen (Rückgabe: SHA)."""
    for rel in rels:
        _write(root, rel)
    if stage or commit:
        _git(["add", "--", *rels], root)
    if commit:
        _git(["commit", "-q", "-m", commit], root)
        return _sha(root)


def _version_dialog_paths(root: Path, *rels: str) -> None:
    """#325: Dialog-Pfade im Basis-Commit versionieren (Platzhalter). Commit-Gate 5c verlangt
    einen versionierten Dialog; so bleibt er versioniert, ohne in den geprüften Index zu geraten."""
    for rel in rels:
        _write(root, rel, "# Platzhalter: Adversary-Dialog folgt im Test\n")


def _make_repo(tmp_path: Path, name="proj", *, origin=False, commit=True,
               version_dialogs=True) -> Path:
    """C0 = .gitignore (.claude/), README.md, MOD_A; aktiver Workflow WF per tmp-Datei."""
    proj = tmp_path / name
    proj.mkdir(parents=True)
    _git(["init", "-q", "-b", "main"], proj)
    _write(proj, ".gitignore", ".claude/\n")
    _new(proj, "README.md", MOD_A)
    if commit and version_dialogs:
        _version_dialog_paths(proj, DIALOG, FOREIGN)
    if commit:
        _git(["add", "-A"], proj)
        _git(["commit", "-q", "-m", "init"], proj)
    if origin:
        bare = tmp_path / f"{name}-origin.git"
        _git(["init", "-q", "--bare", "-b", "main", str(bare)], tmp_path)
        _git(["remote", "add", "origin", str(bare)], proj)
        _git(["push", "-q", "origin", "main"], proj)  # legt origin/main an
    _write(proj, ".claude/active_workflow", WF)
    return proj


def _make_worktree(tmp_path: Path) -> "tuple[Path, Path]":
    """Hauptrepo + echter `git worktree` außerhalb davon; aktiver Workflow worktree-lokal."""
    main, wt = _make_repo(tmp_path, "main"), tmp_path / "worktrees" / "feat-259"
    _git(["worktree", "add", "-q", "-b", "feat-259", str(wt)], main)
    _write(wt, ".claude/active_workflow", WF)
    return main, wt


def _write_workflow(root: Path, *, phase="phase7_validate", verdict=VERIFIED, wf_type="feature",
                    artifacts=(), name=WF, **extra) -> None:
    """State wie nach Phase 5; `artifacts` = registrierte Dialog-Pfade; name=None → Feld fehlt."""
    arts = [("test_output", f"docs/artifacts/{WF}/red.txt", "phase5_tdd_red")]
    arts += [("adversary_dialog", str(a), "phase6b_adversary") for a in artifacts]
    data = {"workflow_type": wf_type, "current_phase": phase, "context_file": "docs/context.md",
            "spec_file": "docs/specs/s.md", "spec_approved": True, "red_test_done": True,
            "adversary_verdict": verdict, "phase_transitions": [], "phase_log": [],
            "test_artifacts": [{"type": t, "path": p, "description": "fixture", "phase": ph,
                                "created": "2026-09-28T10:00:00"} for t, p, ph in arts], **extra}
    if name is not None:
        data["name"] = name
    _write(root, f".claude/workflows/{WF}.json", json.dumps(data, indent=2))
    # #444 F004: Phase 8 liest die spec_file fail-closed; Freigabe-Gates (ADR,
    # PO-Briefing) gehören nicht zu diesem Test (nachrangige Config, Tests mit
    # eigener config.yaml behalten Vorrang).
    if not (root / "docs/specs/s.md").exists():
        _write(root, "docs/specs/s.md", "# Spec\n\n## Acceptance Criteria\n\n- **AC-1:** a\n")
        _write(root, ".claude/config.yaml", "adr_gate:\n  enabled: false\npo_briefing_gate:\n  enabled: false\n")


def _state(root: Path) -> dict:
    return json.loads((root / ".claude" / "workflows" / f"{WF}.json").read_text())


def _make_dialog(root: Path, cited, rel: str = DIALOG, verdict: str = "VERIFIED") -> Path:
    """Protokoll (Checkliste, 2 Runden, Verdict), per `stamp` gehasht — heute schon gültig."""
    refs = "".join(f"  Code reference: {c}:1\n" for c in cited)
    art = _write(root, rel, (
        "# Adversary Dialog\n\n## Checkliste\n- [x] AC-1: deckt die Änderung ab — Beweis: Test\n"
        f"{refs}\n## Dialog\n\n### Runde 1\n**Adversary:** A1\n**Implementierer:** B1\n\n"
        f"### Runde 2\n**Adversary:** A2\n**Implementierer:** B2\n\nVERDICT: {verdict}\n"))
    _run("adversary_dialog.py", ["stamp", str(art)], root, check=True)
    _run("adversary_dialog.py", ["validate", str(art)], root, check=True)  # Fixture-Kontrolle
    return art


def _write_override_token(root: Path) -> None:
    _write(root, ".claude/user_override_token.json", json.dumps({"version": 2, "tokens": {
        WF: {"created": datetime.now().isoformat(), "granted_by": "user_prompt"}}}))


def _failing_git_env(tmp_path: Path, proj: Path, fail="diff",
                     msg="simulierter diff-Fehler (Test-Wrapper #259)") -> dict:
    """AC-8: `git`-Wrapper vorn im PATH — der Unterbefehl `fail` scheitert (Standard: nur `git
    diff`; `*`: jeder, F102), alles andere läuft echt."""
    real = shutil.which("git")
    assert real, "git nicht im PATH"
    wrapper = _write(tmp_path, "fakebin/git", f"""#!/bin/sh
skip=0; sub=""
for a in "$@"; do
  if [ "$skip" = 1 ]; then skip=0; continue; fi
  case "$a" in -C|-c|--git-dir|--work-tree) skip=1 ;; -*) ;; *) sub="$a"; break ;; esac
done
case "$sub" in {fail}) echo "fatal: {msg}" >&2; exit 128 ;; esac
exec "{real}" "$@"
""")
    wrapper.chmod(0o755)
    return _env(proj, PATH=f"{wrapper.parent}{os.pathsep}{os.environ.get('PATH', '')}")


def _plain_project(tmp_path: Path, dot_git=False) -> "tuple[Path, dict]":
    """Kein Git-Arbeitsbaum (evtl. leeres .git); MOD_B geändert, der Dialog zitiert nur MOD_A."""
    proj = tmp_path / "proj"
    _write(proj, ".claude/active_workflow", WF)
    if dot_git:
        (proj / ".git").mkdir()
    env = _env(proj, GIT_CEILING_DIRECTORIES=str(tmp_path))  # git sucht nicht oberhalb
    assert subprocess.run(["git", "rev-parse", "--git-dir"], cwd=proj, env=env,
                          capture_output=True).returncode != 0, "unerwartet ein Git-Repo"
    _new(proj, MOD_A, MOD_B)
    _make_dialog(proj, [MOD_A])
    _write_workflow(proj, artifacts=[DIALOG])
    return proj, env


def _gate(cwd: Path, gate="commit", env=None, command="git commit -m wip",
          cmd=("phase", "phase8_complete")):
    """Commit-Gate (bash_gate.py mit Hook-JSON) bzw. Phase-8-Übergang (workflow.py)."""
    if gate == "commit":
        payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
        return _run("bash_gate.py", [], cwd, env, stdin=payload)
    return _run("workflow.py", list(cmd), cwd, env)


def _blocked(r, gate: str) -> bool:
    return r.returncode == 2 if gate == "commit" else r.returncode != 0


def _staged_b(tmp_path: Path, cited=(MOD_A,), rel=FOREIGN, **wf) -> Path:
    """F001 (#259): fremdes Protokoll (nur MOD_A), MOD_B gestagt; **COVERED: alles zitiert."""
    proj = _make_repo(tmp_path)
    _new(proj, MOD_B, stage=True)
    _make_dialog(proj, cited, rel)
    _write_workflow(proj, artifacts=[rel], base_commit=_sha(proj), **wf)
    return proj


def _partial_repo(tmp_path: Path) -> Path:
    """MOD_B gestagt, danach im Arbeitsbaum weiter geändert; der Dialog hasht den Arbeitsbaum."""
    proj = _make_repo(tmp_path)
    _write(proj, MOD_B, "B = 1\n")
    _git(["add", MOD_B], proj)
    _write(proj, MOD_B, "B = 2  # nach dem Stagen geändert\n")
    _make_dialog(proj, [MOD_B])
    _write_workflow(proj, phase="phase6_implement", artifacts=[DIALOG])
    return proj


def _rebased_repo(tmp_path: Path) -> "tuple[Path, str]":
    """(b): S = C0, eigener Commit MOD_B, MOD_C neu; upstream_mod.py per Rebase hereingezogen."""
    proj = _make_repo(tmp_path, origin=True)
    start = _sha(proj)
    _git(["checkout", "-q", "-b", "feat"], proj)
    _new(proj, MOD_B, commit="eigene Änderung")
    _new(proj, MOD_C)
    up = tmp_path / "upstream"
    _git(["clone", "-q", str(tmp_path / "proj-origin.git"), str(up)], tmp_path)
    _new(up, "src/upstream_mod.py", commit="upstream")
    _git(["push", "-q", "origin", "main"], up)
    _git(["fetch", "-q", "origin"], proj)
    _git(["rebase", "-q", "origin/main"], proj)
    return proj, start


def _scenario(tmp_path: Path, name: str):
    """AC-7 (b)–(g) → (cwd, State-Root, Felder, eigene Dateien, Ziele, Fremdes, Hinweis)."""
    if name == "b-rebase":
        proj, start = _rebased_repo(tmp_path)
        return proj, proj, {"base_commit": start}, [MOD_B, MOD_C], [MOD_B], ["upstream_mod"], None
    if name == "e-no-head":  # Index UND Unversioniertes zählen
        proj = _make_repo(tmp_path, commit=False)
        _new(proj, "src/staged_mod.py", stage=True)
        _new(proj, "src/untracked_mod.py")
        both = ["src/staged_mod.py", "src/untracked_mod.py"]
        return proj, proj, {"base_commit": None}, both, both, [], None
    if name == "g-worktree":
        main, wt = _make_worktree(tmp_path)
        wf = {"base_commit": _sha(wt)}
        _new(wt, MOD_B, stage=True)
        _new(main, "src/main_only.py")  # Änderung im Hauptrepo — gehört nicht zur Sitzung
        return wt, main, wf, [MOD_B], [MOD_B], ["main_only"], None
    proj = _make_repo(tmp_path, origin=name == "c-second-workflow")
    if name == "c-second-workflow":  # erster Workflow auf demselben Branch, nicht gemergt
        _git(["checkout", "-q", "-b", "feat"], proj)
    earlier = {"c-second-workflow": "src/first_wf.py", "d-no-origin": "src/old_work.py",
               "f-degraded": "src/committed_mod.py"}[name]
    start = _new(proj, earlier, commit=f"{earlier} committet")
    if name == "f-degraded":  # alter Workflow: kein base_commit, kein origin/main
        _new(proj, MOD_B)
        return proj, proj, {}, [MOD_B], [MOD_B], [earlier], DEGRADED
    _new(proj, MOD_B, commit="eigene Änderung seit dem Start")
    return proj, proj, {"base_commit": start}, [MOD_B], [MOD_B], [earlier], None


NO_REPO_MSG = "not a git repository (or any of the parent directories): .git"  # F102: gefälscht
AC8_FAILURES = [pytest.param("diff", "simulierter diff-Fehler (Test-Wrapper #259)", "diff",
                             id="diff-fails"),
                pytest.param("*", "simulierter Totalausfall (Test-Wrapper #259)", "rev-parse",
                             id="all-fail"),  # F102
                pytest.param("*", NO_REPO_MSG, "rev-parse", id="forged-no-repo")]  # F102


@pytest.fixture
def inproc(tmp_path, monkeypatch):
    """In-process: cwd und CLAUDE_PROJECT_DIR im tmp-Projekt, Sitzungs-Variablen entfernt."""
    proj = _make_repo(tmp_path)
    for key in _SCRUBBED:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proj))
    monkeypatch.chdir(proj)
    return proj


def _patch_message(monkeypatch, message: str, *modules) -> None:
    """validate_dialog_artifact_ex meldet `message`; Gültigkeit und Fehlerart bleiben echt."""
    import adversary_dialog
    original = adversary_dialog.validate_dialog_artifact_ex

    def fake(path):
        valid, _msg, kind = original(path)
        return valid, message, kind

    for module in (adversary_dialog, *modules):
        monkeypatch.setattr(module, "validate_dialog_artifact_ex", fake, raising=False)


AC10 = [pytest.param("AMBIGUOUS", "Dialog valid: 1 Punkte bewiesen, 2 Runden.", "AMBIGUOUS",
                     id="ambiguous-artifact-plain-message"),
        pytest.param("VERIFIED", "Dialog valid (AMBIGUOUS erwähnt): 1 Punkte, 2 Runden.",
                     "VERIFIED", id="verified-artifact-ambiguous-word")]


PATH_TABLE = [  # (Pfad, strict_code_gate-Überschreibung, Code?)
    ("src/app.py", {}, True),  # Code-Endung
    ("lib/View.SWIFT", {}, True),  # Endung wird kleingeschrieben verglichen
    ("src/test/helper.py", {}, False),  # freigestellter Ordner als Pfad-Komponente
    ("src/latest/helper.py", {}, True),  # 'test' nur als Teilstring → keine Komponente
    ("docs/gen.py", {}, False),
    ("src/README_tools.py", {}, False),  # freigestelltes Muster
    ("src/changelog_writer.py", {}, False),  # Muster ohne Groß-/Kleinschreibung
    ("config/app.yaml", {}, False),
    ("src/style.css", {}, False),  # Nicht-Code-Endung
    ("db/schema.sql", {"code_extensions": [".sql"]}, True),  # Override erweitert …
    ("src/app.py", {"code_extensions": [".sql"]}, False),  # … und ersetzt die Liste
    ("legacy/old.py", {"always_allowed_dirs": ["legacy/"]}, False),
    ("tests/helper.py", {"always_allowed_dirs": ["legacy/"]}, True),  # Defaults ersetzt
    # #335/#1519: Testdatei-Namensmuster (Go/JS/TS/Python) gelten zusaetzlich zur Projekt-Liste
    ("tests/test_x.py", {"always_allowed_dirs": ["legacy/"]}, False),
    ("src/app.test.ts", {"always_allowed_patterns": [r"\.md$"]}, False),
    ("pkg/notified_test.go", {}, False),
    ("pkg/test_helpers.go", {}, True),
    ("src/gen_api.py", {"always_allowed_patterns": [r"gen_\w+\.py$"]}, False),
]


@pytest.mark.parametrize("path,override,is_code", PATH_TABLE)
def test_ac15_is_gated_code_path_matches_table(path, override, is_code):
    from hook_utils import is_gated_code_path
    assert is_gated_code_path(path, config={"strict_code_gate": override}) is is_code


# #823: nur Schnittstellen-Token je Datei, keine Abschnittsanker, keine Prosa-Alternativen.


def test_ac16_changelog_has_migration_note_for_259():
    """CHANGELOG nennt #259 samt Migrationshinweis fuer laufende Workflows
    (tragende Aussage; ohne Versionsabschnitt, #817)."""
    assert_changelog_mentions(259, "migration", "laufende workflows")
