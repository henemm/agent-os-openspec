"""TDD RED — Issue #444: CI-Nachweis ohne override.

Spec: docs/specs/feat-444-ci-nachweis.md (AC-1 … AC-28, je AC eine benannte Testfunktion).

Teil A (Commit auf Ticket-Zweig ohne Verdict) und Riegel R (Merge ohne VERIFIED) sind mit #1712
entfernt; hier bleibt:

- Teil B: AC-Label `(nachgelagert)` — `deferred_labels`, Gerüst mit NACHGELAGERT,
  Validator (lokal und CI gleich), `workflow.py nachweis`, Phase-8-Riegel.

Alle Hook-Skripte laufen als Subprozess gegen eigene Git-Projekte in tmp_path (Muster:
test_adversary_evidence_gate_253.py, test_merge_continue_gate_355.py,
test_ci_adversary_gate.py, test_complete_recheck_337.py). Kein Netz: Fixture-Repos
haben keinen origin-Remote, der Rückstands-Check 5b überspringt deshalb still; der
Default-Branch wird nur über `refs/remotes/origin/HEAD` (symbolic-ref) gesetzt.
"""

import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
CI_GATE = REPO_ROOT / "scripts" / "ci_adversary_gate.py"

WF = "wf-444"
TICKET = "feat-444"
DEFAULT_ART = f"docs/artifacts/{WF}/adversary-dialog.md"
EXAMINED = "src/checked_module.py"
SPEC_REL = "docs/specs/s.md"
VERIFIED = "VERIFIED:Tests PASSED: 5 passed"
AMBIGUOUS = "AMBIGUOUS:Tests PASSED: 5 passed — User review recommended"
DEFERRED_MSG = "AC-3 nachgelagert, noch ohne Nachweis"
BELEG = "CI-Lauf 4711 grün: macOS-UI-Test test_login bestanden"

SPEC_DEFERRED = """---
entity_id: wf-444
type: feature
---

# Test-Spec #444

## Acceptance Criteria

- **AC-1:** Given A / When B / Then C
  - Test: tests/test_x.py::test_a
- **AC-3 (nachgelagert):** Given Merge / When Release-Lauf / Then Beleg aus der CI
  - Test: tests/test_x.py::test_b
"""

SPEC_PLAIN = """---
entity_id: wf-444
type: feature
---

# Test-Spec #444 ohne nachgelagerte ACs

## Acceptance Criteria

- **AC-1:** Given A / When B / Then C
  - Test: tests/test_x.py::test_a
- **AC-3:** Given D / When E / Then F
  - Test: tests/test_x.py::test_b
"""

# Spec für die Validator-Tests: AC-2 ist nachgelagert (Muster aus dem Brief)
SPEC_VALIDATOR = """---
entity_id: wf-444
type: feature
---

# Validator-Spec #444

## Acceptance Criteria

- **AC-1:** Given A / When B / Then C
  - Test: tests/test_x.py::test_a
- **AC-2 (nachgelagert):** Given Merge / When CI-Lauf auf main / Then Beleg
  - Test: tests/test_x.py::test_b
- **AC-4 (nachgelagert):** Given Release / When Nightly / Then Beleg
  - Test: tests/test_x.py::test_c
"""

NO_OVERRIDE_CFG = "adr_gate:\n  enabled: false\npo_briefing_gate:\n  enabled: false\n"


# --- Subprozess-Umgebung (hermetisch) ---------------------------------------

_SCRUBBED = {"CLAUDE_TOOL_INPUT", "CLAUDE_PROJECT_DIR", "CLAUDE_PLUGIN_ROOT",
             "OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK", "PYTHONPATH"}


def _base_env() -> dict:
    # GIT_* raus: ein geerbtes GIT_DIR würde Fixture-Befehle aufs echte Repo lenken
    env = {k: v for k, v in os.environ.items()
           if k not in _SCRUBBED and not k.startswith("GIT_")}
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def _env(project_dir: Path, active: str = WF) -> dict:
    env = _base_env()
    env["CLAUDE_PROJECT_DIR"] = str(project_dir)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = active
    return env


def _run(script: str, args: list, cwd: Path, env: dict, stdin: "str | None" = None):
    io = {"input": stdin} if stdin is not None else {"stdin": subprocess.DEVNULL}
    return subprocess.run(
        [sys.executable, str(HOOKS_DIR / script), *args],
        capture_output=True, text=True, cwd=str(cwd), env=env, timeout=60, **io,
    )


def _git(args: list, cwd: Path) -> str:
    res = subprocess.run(
        ["git", "-c", "user.email=t@t.invalid", "-c", "user.name=Test",
         "-c", "commit.gpgsign=false", "-c", "init.defaultBranch=main", *args],
        cwd=str(cwd), capture_output=True, text=True, env=_base_env(),
    )
    assert res.returncode == 0, f"git {args} failed: {res.stderr}"
    return res.stdout.strip()


def _gate(cwd: Path, env: dict, command: str = "git commit -m wip"):
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
    return _run("bash_gate.py", [], cwd, env, stdin=payload)


def _write(root: Path, rel: str, content: str) -> Path:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)
    return p


# --- Fixtures: Git-Projekt mit Zweig und Default-Branch -----------------------

def _set_origin_head(repo: Path, default: "str | None") -> None:
    """`refs/remotes/origin/HEAD` -> `refs/remotes/origin/<default>` (kein echter Remote)."""
    head = _git(["rev-parse", "HEAD"], repo)
    _git(["update-ref", "refs/remotes/origin/main", head], repo)
    if default is None:
        return
    _git(["update-ref", f"refs/remotes/origin/{default}", head], repo)
    _git(["symbolic-ref", "refs/remotes/origin/HEAD", f"refs/remotes/origin/{default}"], repo)


def _make_repo(tmp_path: Path, branch: "str | None" = TICKET,
               origin_head: "str | None" = "main", name: str = "proj") -> Path:
    """Git-Projekt ohne Remote; `branch=None` = detached HEAD."""
    proj = tmp_path / name
    proj.mkdir()
    _git(["init", "-q"], proj)
    (proj / "README.md").write_text("x\n")
    _git(["add", "-A"], proj)
    _git(["commit", "-q", "-m", "init"], proj)
    _set_origin_head(proj, origin_head)
    if branch is None:
        _git(["checkout", "-q", "--detach"], proj)
    elif branch != "main":
        _git(["checkout", "-q", "-b", branch], proj)
    (proj / ".claude" / "workflows").mkdir(parents=True)
    return proj


def _registered(path: str, art_type: str = "adversary_dialog",
                phase: str = "phase6b_adversary",
                created: str = "2026-12-05T10:00:00") -> dict:
    return {"type": art_type, "path": path, "description": f"{art_type} fixture",
            "phase": phase, "created": created}


def _red_artifact() -> dict:
    return _registered(f"docs/artifacts/{WF}/test-red-output.txt", "test_output",
                       "phase5_tdd_red", "2026-12-05T09:00:00")


def _write_workflow(root: Path, *, verdict=None, phase="phase6_implement",
                    wf_type="feature", artifacts=(), ambiguous_override=False,
                    **extra) -> Path:
    data = {
        "name": WF,
        "workflow_type": wf_type,
        "current_phase": phase,
        "context_file": "docs/context.md",
        "spec_file": SPEC_REL,
        "spec_approved": True,
        "red_test_done": True,
        "test_artifacts": [dict(a) for a in artifacts] or [_red_artifact()],
        "adversary_verdict": verdict,
        "phase_transitions": [],
        "phase_log": [],
    }
    if ambiguous_override:
        data["adversary_ambiguous_override"] = {"reason": "User-Review ok",
                                                "at": "2026-12-05T11:00:00"}
    data.update(extra)
    path = root / ".claude" / "workflows" / f"{WF}.json"
    path.write_text(json.dumps(data, indent=2))
    return path


def _state_path(root: Path) -> Path:
    return root / ".claude" / "workflows" / f"{WF}.json"


def _state(root: Path) -> dict:
    return json.loads(_state_path(root).read_text())


def _write_override_token(root: Path, name: str = WF) -> None:
    (root / ".claude" / "user_override_token.json").write_text(json.dumps({
        "version": 2,
        "tokens": {name: {"created": datetime.now().isoformat(),
                          "granted_by": "user_prompt"}},
    }))


def _dialog_text(verdict: str) -> str:
    return (
        f"# Adversary Dialog — {WF}\nSpec: {SPEC_REL}\n\n"
        "## Checkliste\n"
        "- [x] AC-1: Verhalten belegt — Beweis: Testlauf\n"
        f"  Code reference: {EXAMINED}:1\n\n"
        "## Dialog\n\n"
        "### Runde 1\n**Adversary:** Angriff 1\n**Implementierer:** Beweis 1\n\n"
        "### Runde 2\n**Adversary:** Angriff 2\n**Implementierer:** Beweis 2\n\n"
        f"VERDICT: {verdict}\n"
    )


def _make_dialog(root: Path, verdict: str = "VERIFIED") -> Path:
    """Gestempelter, gültiger, committeter Dialog am Standardpfad (Muster #253/#325)."""
    examined = root / EXAMINED
    if not examined.exists():
        _write(root, EXAMINED, "VALUE = 1\n")
    art = _write(root, DEFAULT_ART, _dialog_text(verdict))
    r = _run("adversary_dialog.py", ["stamp", str(art)], root, _env(root))
    assert r.returncode == 0, r.stdout + r.stderr
    v = _run("adversary_dialog.py", ["validate", str(art)], root, _env(root))
    assert v.returncode == 0, v.stdout + v.stderr
    _git(["add", "-f", "--", EXAMINED, DEFAULT_ART], root)
    _git(["commit", "-q", "-m", "Adversary-Nachweis"], root)
    return art


def _assert_blocked(r, what: str) -> None:
    assert r.returncode == 2, f"{what}: erwartet Exit 2 (Block), bekam {r.returncode}\n{r.stderr}"


# ============================================================================
# Teil A — Commit ohne Verdict auf Ticket-Zweig (bash_gate 5c)
# ============================================================================


# ============================================================================
# Riegel R — Merge ohne VERIFIED
# ============================================================================

MERGE_CMDS = [
    pytest.param("gh pr merge 12 --squash --delete-branch", id="gh-pr-merge"),
    pytest.param("python3 scripts/ship.py --title 'x' --merge squash", id="ship-merge"),
]
RIEGEL_PHASES = ("phase6_implement", "phase6b_adversary", "phase7_validate")


# ============================================================================
# Teil B — nachgelagerte ACs: deferred_labels, Gerüst, Validator
# ============================================================================

def _adversary_dialog():
    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    import adversary_dialog  # noqa: PLC0415
    return adversary_dialog


@pytest.fixture
def ad(tmp_path, monkeypatch):
    """adversary_dialog in-process, hermetisch: kein echter Workflow-State."""
    for var in ("OPENSPEC_ACTIVE_WORKFLOW", "CLAUDE_PROJECT_DIR"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.chdir(tmp_path)
    mod = _adversary_dialog()
    monkeypatch.setattr(mod, "_persist_adversary_metrics", lambda scan: "")
    return mod


def _no_hash_check(scan: str):
    """file_check-Ersatz: Schritt 5 (Datei-Hash) neutralisieren, Schritt 2 bleibt."""
    return True, ""


def _rounds_and_verdict(verdict: str = "VERIFIED") -> str:
    return ("\n## Dialog\n\n"
            "### Runde 1\n**Adversary:** Angriff 1\n**Implementierer:** Beweis 1\n\n"
            "### Runde 2\n**Adversary:** Angriff 2\n**Implementierer:** Beweis 2\n\n"
            f"VERDICT: {verdict}\n")


def _deferred_dialog(spec_ref: str, checklist: "list[str]", code_ref: str = EXAMINED) -> str:
    lines = [f"# Adversary Dialog — {WF}", f"Spec: {spec_ref}", "", "## Checkliste"]
    for item in checklist:
        lines.append(item)
        if item.startswith("- [x]"):
            lines.append(f"  Code reference: {code_ref}:1")
    return "\n".join(lines) + "\n" + _rounds_and_verdict()


CHECKED_AC1 = "- [x] **AC-1:** Given A / When B / Then C — Beweis: Testlauf"
OPEN_AC2 = ("- [ ] **AC-2 (nachgelagert):** Given Merge / When CI-Lauf auf main / "
            "Then Beleg — NACHGELAGERT")
OPEN_AC4 = ("- [ ] **AC-4 (nachgelagert):** Given Release / When Nightly / Then Beleg "
            "— NACHGELAGERT")


# --- CI-Gleichlauf (scripts/ci_adversary_gate.py mit file_check) -------------

CI_CODE = "src/app.py"
CI_LINES = [f"line_{i} = {i}" for i in range(1, 41)]
CI_CFG_ON = "ci_adversary_gate:\n  enabled: true\n"
CI_SPEC_REL = "docs/specs/feat-x.md"
FP_STRIP_PREFIXES = (
    "diff --git", "index ", "--- ", "+++ ", "@@", "new file mode",
    "deleted file mode", "old mode", "new mode", "similarity", "rename",
)


def _ci_commit(repo: Path, msg: str) -> str:
    _git(["add", "-A"], repo)
    _git(["commit", "-q", "--allow-empty", "-m", msg], repo)
    return _git(["rev-parse", "HEAD"], repo)


def _fp(repo: Path, rel: str, base: str) -> str:
    """Änderungs-Fingerabdruck nach der #325-Formel (unabhängig nachgerechnet)."""
    res = subprocess.run(
        ["git", "diff", "--no-color", "--no-ext-diff", "--no-renames",
         "--diff-algorithm=myers", "-U0", base, "--", rel],
        cwd=str(repo), capture_output=True, env=_base_env(),
    )
    assert res.returncode == 0, res.stderr
    kept, in_hunk = [], False
    for line in res.stdout.splitlines(keepends=True):
        text = line.decode("utf-8", "replace")
        if text.startswith("diff --git"):
            in_hunk = False
        elif text.startswith("@@"):
            in_hunk = True
        elif in_hunk or not text.startswith(FP_STRIP_PREFIXES):
            kept.append(line)
    return hashlib.sha256(b"".join(kept)).hexdigest()


def _ci_stamp_block(repo: Path) -> str:
    base = _git(["merge-base", "origin/main", "HEAD"], repo)
    sha = hashlib.sha256((repo / CI_CODE).read_bytes()).hexdigest()
    return "\n".join([
        "## Geprüfte Dateien", "", f"- sha256:{sha}  {CI_CODE}", "",
        "## Prüfbasis", "", f"- base: {base}", f"- fp:{_fp(repo, CI_CODE, base)}  {CI_CODE}",
        "",
    ])


def _ci_pr_repo(root: Path, checklist: "list[str]", spec: "str | None" = SPEC_VALIDATOR) -> Path:
    """main (= origin/main) mit Code + Config; Zweig `feature` mit Änderung, Spec, Dialog."""
    root.mkdir(parents=True)
    _git(["init", "-q", "-b", "main"], root)
    _write(root, CI_CODE, "\n".join(CI_LINES) + "\n")
    _write(root, "README.md", "# Projekt\n")
    _write(root, "openspec.yaml", CI_CFG_ON)
    base = _ci_commit(root, "base")
    _git(["update-ref", "refs/remotes/origin/main", base], root)
    _git(["checkout", "-q", "-b", "feature"], root)
    own = list(CI_LINES)
    own[29] = "line_30 = 'eigene Aenderung'"
    _write(root, CI_CODE, "\n".join(own) + "\n")
    if spec is not None:
        _write(root, CI_SPEC_REL, spec)
    _ci_commit(root, "eigene Aenderung")
    body = _deferred_dialog(CI_SPEC_REL, checklist, code_ref=f"{CI_CODE}:30")
    _write(root, DEFAULT_ART, body + "\n" + _ci_stamp_block(root))
    _ci_commit(root, "Adversary-Nachweis")
    return root


def _ci_gate(repo: Path) -> "tuple[int, str]":
    res = subprocess.run(
        [sys.executable, str(CI_GATE), "--base", "origin/main"],
        cwd=str(repo), capture_output=True, text=True, env=_base_env(), timeout=120,
    )
    return res.returncode, res.stdout + res.stderr


# ============================================================================
# Teil B — workflow.py nachweis
# ============================================================================

def _nachweis_project(tmp_path: Path, spec: str = SPEC_DEFERRED,
                      phase: str = "phase7_validate", **kw) -> Path:
    proj = _make_repo(tmp_path)
    _write(proj, SPEC_REL, spec)
    _write(proj, "openspec.yaml", NO_OVERRIDE_CFG)
    _write_workflow(proj, phase=phase, **kw)
    return proj


def _nachweis(proj: Path, *args: str):
    return _run("workflow.py", ["nachweis", *args], proj, _env(proj))


# ============================================================================
# Teil B — Phase-8-Riegel für nachgelagerte ACs
# ============================================================================

def _phase8_project(tmp_path: Path, *, spec: str = SPEC_DEFERRED,
                    phase: str = "phase7_validate", wf_type: str = "feature",
                    name: str = "proj") -> Path:
    """Alles für Phase 8 erfüllt (VERIFIED, gültiger Dialog, Log) — bis auf den Nachweis."""
    proj = _make_repo(tmp_path, name=name)
    _write(proj, SPEC_REL, spec)
    _write(proj, "openspec.yaml", NO_OVERRIDE_CFG)
    _git(["add", "-A"], proj)
    _git(["commit", "-q", "-m", "spec"], proj)
    _make_dialog(proj)
    _write_workflow(proj, verdict=VERIFIED, phase=phase, wf_type=wf_type,
                    artifacts=[_red_artifact(), _registered(DEFAULT_ART)])
    log_dir = proj / ".claude" / "workflows" / "_log"
    log_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d%H%M%S")
    (log_dir / f"{ts}_{WF}.yaml").write_text(f"workflow_id: {WF}\noutcome: success\n")
    return proj


def _archived(proj: Path) -> Path:
    return proj / ".claude" / "workflows" / "_archive" / f"{WF}.json"


# ============================================================================
# AC-28 — Doku, CHANGELOG, Version
# ============================================================================

def test_doku_changelog_und_version_444():
    """AC-28. arbeitsweise.md nennt den Befehl `workflow.py nachweis`; CHANGELOG nennt #444
    (Version zentral, #817; #823: nur das Befehls-Token, keine Prosawoerter)."""
    doc = (REPO_ROOT / "docs" / "arbeitsweise.md").read_text()
    assert "workflow.py nachweis" in doc, "arbeitsweise.md: Befehl `workflow.py nachweis` fehlt"

    assert_changelog_mentions(444)


# ============================================================================
# Adversary-Runde 1 — Befunde F001–F004 (je Befund zuerst rot, dann Fix)
# ============================================================================

# --- F001: Merge-Riegel textuell über den ganzen Befehl (fail-closed) --------

F001_BYPASS = [
    pytest.param('bash -c "gh pr merge 3"', id="bash-c"),
    pytest.param("sh -c 'gh pr merge 1'", id="sh-c"),
    pytest.param("eval 'gh pr merge 1'", id="eval"),
    pytest.param("gh pr -R o/r merge 4", id="flag-vor-merge"),
    pytest.param("G=gh; $G pr merge 1", id="variable"),
    pytest.param("gh api -X PUT repos/o/r/pulls/1/merge", id="api-pulls-merge"),
    pytest.param('bash -c "python3 scripts/ship.py --title x --merge squash"', id="ship-in-bash-c"),
    pytest.param('git commit -m "wip" && gh pr merge 5', id="commit-dann-merge"),
]


COMMIT_HEREDOC = (
    "git commit -m \"$(cat <<'EOF'\n"
    "fix: kein gh pr merge mehr ohne Verdict\n\n"
    "Co-Authored-By: Test <t@t.invalid>\n"
    "EOF\n"
    ")\""
)


# --- F002: Commit-Ausnahme nur im Repo des Arbeitsverzeichnisses -------------

def _worktree_setup(tmp_path: Path) -> "tuple[Path, Path]":
    """Haupt-Checkout auf main, echter Worktree auf dem Ticket-Zweig."""
    main = _make_repo(tmp_path, branch="main", name="haupt")
    wt = tmp_path / "worktrees" / TICKET
    _git(["worktree", "add", "-q", "-b", TICKET, str(wt)], main)
    (wt / ".claude").mkdir()
    (wt / ".claude" / "active_workflow").write_text(WF)
    _write_workflow(main, verdict=None, phase="phase6_implement")
    return main, wt


# --- F003: Dialog-Ausnahme nicht fälschbar -----------------------------------


FORGED_SPEC = """# Gefälschte Spec

## Acceptance Criteria

- **AC-1 (nachgelagert):** a
- **AC-2 (nachgelagert):** b
- **AC-5 (nachgelagert):** c
"""


# --- F004: Phase 8 fail-closed bei unlesbarer spec_file ----------------------

def _workflow_module():
    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    return workflow


# ============================================================================
# Adversary-Runde 2 — Befunde F101–F103 (Merge-Erkennung per Shell-Zerlegung)
# ============================================================================


