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


def test_deferred_labels_liefert_nachgelagerte_ids(tmp_path, ad):
    """AC-14. Spec mit `- **AC-3 (nachgelagert):**` und `- **AC-1:**` -> genau {AC-3}."""
    fn = getattr(ad, "deferred_labels", None)
    assert callable(fn), "adversary_dialog.deferred_labels fehlt"
    spec = _write(tmp_path, "spec.md", SPEC_DEFERRED)

    result = fn(str(spec))

    assert set(result) == {"AC-3"}, result
    assert len(list(result)) == 1, result
    plain = _write(tmp_path, "plain.md", SPEC_PLAIN)
    assert set(fn(str(plain))) == set()


def test_geruest_markiert_nachgelagerte_punkte(tmp_path, ad):
    """AC-15. Das Gerüst schreibt nachgelagerte Punkte als `- [ ] … — NACHGELAGERT`."""
    spec = _write(tmp_path, "spec.md", SPEC_DEFERRED)

    text = ad.scaffold_dialog_artifact(WF, str(spec))

    lines = [ln for ln in text.splitlines() if ln.startswith("- [ ]")]
    ac3 = [ln for ln in lines if "AC-3" in ln]
    ac1 = [ln for ln in lines if "AC-1" in ln]
    assert len(ac3) == 1, text
    assert ac3[0].rstrip().endswith("— NACHGELAGERT"), ac3[0]
    assert len(ac1) == 1 and "NACHGELAGERT" not in ac1[0], ac1


def test_validator_nachgelagert_offen_ist_gueltig(tmp_path, ad):
    """AC-16. Dialog mit Header `Spec:`, einem bewiesenen Punkt und offenen Zeilen zu
    nachgelagerten ACs -> gültig, Meldung nennt „n nachgelagert offen“ —
    in-process (validate_dialog_artifact_ex) und über `qa_gate.py --checklist`."""
    # in-process, Datei-Hash neutralisiert
    spec = _write(tmp_path, "spec.md", SPEC_VALIDATOR)
    art = _write(tmp_path, "dialog.md",
                 _deferred_dialog(spec.name, [CHECKED_AC1, OPEN_AC2, OPEN_AC4]))
    valid, msg, kind = ad.validate_dialog_artifact_ex(str(art), file_check=_no_hash_check)
    assert valid is True, msg
    assert kind is None
    assert "2 nachgelagert offen" in msg, msg

    # Ende-zu-Ende lokal: gestempelt, qa_gate --checklist mit aktivem Workflow
    proj = _make_repo(tmp_path)
    spec_p = _write(proj, SPEC_REL, SPEC_VALIDATOR)
    _write(proj, EXAMINED, "VALUE = 1\n")
    art_p = _write(proj, DEFAULT_ART,
                   _deferred_dialog(SPEC_REL, [CHECKED_AC1, OPEN_AC2]))
    st = _run("adversary_dialog.py", ["stamp", str(art_p)], proj, _env(proj))
    assert st.returncode == 0, st.stdout + st.stderr
    _write_workflow(proj, verdict=None, phase="phase6b_adversary",
                    artifacts=[_red_artifact(), _registered(DEFAULT_ART)])
    green = _write(proj, f"docs/artifacts/{WF}/test-green-output.txt",
                   "collected 5 items\n\n"
                   "tests/test_x.py::test_a PASSED                            [ 20%]\n"
                   "tests/test_x.py::test_b PASSED                            [ 40%]\n"
                   "tests/test_x.py::test_c PASSED                            [ 60%]\n"
                   "tests/test_x.py::test_d PASSED                            [ 80%]\n"
                   "tests/test_x.py::test_e PASSED                            [100%]\n\n"
                   "========== 5 passed in 0.12s ==========\n")

    qa = _run("qa_gate.py", [str(green), "--checklist", str(art_p)], proj, _env(proj))

    out = qa.stdout + qa.stderr
    assert qa.returncode == 0, out
    assert "1 nachgelagert offen" in out, out
    assert str(_state(proj)["adversary_verdict"]).startswith("VERIFIED"), _state(proj)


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


def test_validator_ohne_bewiesenen_punkt_ist_fehler(tmp_path, ad):
    """AC-18. Alle Punkte nachgelagert offen, keiner bewiesen -> content-Fehler."""
    spec = _write(tmp_path, "spec.md", SPEC_VALIDATOR)
    art = _write(tmp_path, "dialog.md", _deferred_dialog(spec.name, [OPEN_AC2, OPEN_AC4]))

    valid, msg, kind = ad.validate_dialog_artifact_ex(str(art), file_check=_no_hash_check)

    assert valid is False, msg
    assert kind == "content", (kind, msg)


def test_marker_ohne_spec_gegenstueck_ist_fehler(tmp_path, ad):
    """AC-19. Offene Zeile mit NACHGELAGERT-Marker, deren AC in der Spec nicht
    nachgelagert ist (AC-1) bzw. in der Spec gar nicht vorkommt (AC-9) -> content-Fehler."""
    spec = _write(tmp_path, "spec.md", SPEC_VALIDATOR)
    for line in ("- [ ] **AC-1:** Given A / When B / Then C — NACHGELAGERT",
                 "- [ ] **AC-9 (nachgelagert):** frei erfunden — NACHGELAGERT"):
        art = _write(tmp_path, "dialog.md",
                     _deferred_dialog(spec.name, [CHECKED_AC1, OPEN_AC2, line]))
        valid, msg, kind = ad.validate_dialog_artifact_ex(str(art),
                                                          file_check=_no_hash_check)
        assert valid is False, f"{line!r} durchgelassen: {msg}"
        assert kind == "content", (kind, msg)


@pytest.mark.parametrize("spec_kind", ["fehlt", "verzeichnis", "kein-header"])
def test_fehlende_spec_keine_ausnahme(tmp_path, ad, spec_kind):
    """AC-20. Header verweist auf eine fehlende/unlesbare Spec (oder fehlt) ->
    keine Ausnahme, offene Zeilen sind content-Fehler wie bisher."""
    if spec_kind == "fehlt":
        spec_ref = str(tmp_path / "gibt-es-nicht.md")
    elif spec_kind == "verzeichnis":
        (tmp_path / "spec-ordner.md").mkdir()
        spec_ref = str(tmp_path / "spec-ordner.md")
    else:
        spec_ref = None
    body = _deferred_dialog(spec_ref or "x", [CHECKED_AC1, OPEN_AC2])
    if spec_ref is None:
        body = body.replace("Spec: x\n", "")
    art = _write(tmp_path, "dialog.md", body)

    valid, msg, kind = ad.validate_dialog_artifact_ex(str(art), file_check=_no_hash_check)

    assert valid is False, msg
    assert kind == "content", (kind, msg)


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


def test_nachweis_speichert_beleg(tmp_path):
    """AC-21. `workflow.py nachweis AC-3 '<beleg ≥ 10 Zeichen>'` -> Beleg unter
    `post_merge_evidence` im Workflow-State."""
    proj = _nachweis_project(tmp_path)

    r = _nachweis(proj, "AC-3", BELEG)

    assert r.returncode == 0, r.stdout + r.stderr
    evidence = _state(proj).get("post_merge_evidence")
    assert isinstance(evidence, dict), f"post_merge_evidence fehlt: {_state(proj)}"
    assert "AC-3" in evidence, evidence
    assert BELEG in json.dumps(evidence["AC-3"], ensure_ascii=False), evidence


@pytest.mark.parametrize("beleg", ["", "   ", "kurz", "neun_zchn"],
                         ids=["leer", "nur-leerzeichen", "4-zeichen", "9-zeichen"])
def test_nachweis_lehnt_leeren_und_kurzen_beleg_ab(tmp_path, beleg):
    """AC-22. Leerer oder zu kurzer Beleg (< 10 Zeichen) -> abgelehnt, State
    byte-gleich. Kontrolle: ein gültiger Beleg wird danach angenommen (der Befehl
    existiert, die Ablehnung kommt aus der Prüfung)."""
    proj = _nachweis_project(tmp_path)
    before = _state_path(proj).read_bytes()

    r = _nachweis(proj, "AC-3", beleg)

    assert r.returncode != 0, f"Beleg {beleg!r} angenommen: {r.stdout}"
    assert _state_path(proj).read_bytes() == before, "State wurde trotz Ablehnung geändert"

    ok = _nachweis(proj, "AC-3", BELEG)
    assert ok.returncode == 0, ok.stdout + ok.stderr


def test_nachweis_lehnt_nicht_nachgelagertes_ac_ab(tmp_path):
    """AC-23. AC-1 ist in der spec_file nicht nachgelagert -> abgelehnt; AC-3 geht."""
    proj = _nachweis_project(tmp_path)
    before = _state_path(proj).read_bytes()

    r = _nachweis(proj, "AC-1", BELEG)

    assert r.returncode != 0, f"nicht nachgelagertes AC-1 angenommen: {r.stdout}"
    assert _state_path(proj).read_bytes() == before
    assert "AC-1" not in (_state(proj).get("post_merge_evidence") or {})

    ok = _nachweis(proj, "AC-3", BELEG)
    assert ok.returncode == 0, ok.stdout + ok.stderr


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


def test_phase8_blockt_ohne_nachweis(tmp_path):
    """AC-24. Nachgelagertes AC-3 ohne Beleg -> `phase phase8_complete` blockt mit
    „AC-3 nachgelagert, noch ohne Nachweis“; Phase bleibt phase7_validate."""
    proj = _phase8_project(tmp_path)

    r = _run("workflow.py", ["phase", "phase8_complete"], proj, _env(proj))

    assert r.returncode != 0, f"Phase 8 ohne Nachweis erreicht: {r.stdout}"
    assert DEFERRED_MSG in (r.stdout + r.stderr), r.stdout + r.stderr
    assert _state(proj)["current_phase"] == "phase7_validate"


@pytest.mark.parametrize("variant", ["feature-fast", "complete", "finish", "recheck-337"])
def test_phase8_feature_fast_complete_und_recheck_blocken(tmp_path, variant):
    """AC-25. Auch der feature-fast-Pfad, `complete`/`finish` und der #337-Recheck
    (State steht schon auf phase8_complete) blocken mit derselben Meldung."""
    if variant == "feature-fast":
        proj = _phase8_project(tmp_path, wf_type="feature-fast")
        cmd = ["phase", "phase8_complete"]
    elif variant == "recheck-337":
        proj = _phase8_project(tmp_path, phase="phase8_complete")
        cmd = ["complete"]
    else:
        proj = _phase8_project(tmp_path)
        cmd = [variant]

    r = _run("workflow.py", cmd, proj, _env(proj))

    assert r.returncode != 0, f"{variant}: Phase 8 ohne Nachweis erreicht: {r.stdout}"
    assert DEFERRED_MSG in (r.stdout + r.stderr), r.stdout + r.stderr
    assert not _archived(proj).exists(), f"{variant}: trotz offenem Nachweis archiviert"


def test_phase8_erlaubt_mit_nachweis_und_ohne_nachgelagerte(tmp_path):
    """AC-26. Mit Beleg für jedes nachgelagerte AC, oder ohne nachgelagerte ACs,
    ist der Übergang nach phase8 erlaubt (sonst alles erfüllt)."""
    # a) nachgelagertes AC-3 mit Beleg
    proj = _phase8_project(tmp_path, name="mit-beleg")
    nw = _nachweis(proj, "AC-3", BELEG)
    assert nw.returncode == 0, nw.stdout + nw.stderr
    r = _run("workflow.py", ["phase", "phase8_complete"], proj, _env(proj))
    assert r.returncode == 0, r.stdout + r.stderr
    assert _state(proj)["current_phase"] == "phase8_complete"

    # b) Spec ohne nachgelagerte ACs
    plain = _phase8_project(tmp_path, spec=SPEC_PLAIN, name="ohne-nachgelagert")
    r2 = _run("workflow.py", ["phase", "phase8_complete"], plain, _env(plain))
    assert r2.returncode == 0, r2.stdout + r2.stderr
    assert _state(plain)["current_phase"] == "phase8_complete"


def test_fruehere_uebergaenge_unberuehrt(tmp_path):
    """AC-27. Nachgelagertes AC ohne Beleg: Übergänge vor phase8 (nach phase7_validate)
    laufen unverändert; erst phase8 blockt."""
    proj = _phase8_project(tmp_path, phase="phase6b_adversary")

    r = _run("workflow.py", ["phase", "phase7_validate"], proj, _env(proj))

    assert r.returncode == 0, r.stdout + r.stderr
    assert DEFERRED_MSG not in (r.stdout + r.stderr)
    assert _state(proj)["current_phase"] == "phase7_validate"

    r8 = _run("workflow.py", ["phase", "phase8_complete"], proj, _env(proj))
    assert r8.returncode != 0, f"Phase 8 ohne Nachweis erreicht: {r8.stdout}"
    assert DEFERRED_MSG in (r8.stdout + r8.stderr)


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

def test_f003_absoluter_spec_pfad_keine_ausnahme(tmp_path, ad):
    """F003a. Absoluter Spec-Pfad im Header -> keine Ausnahme; relativer Pfad im
    Arbeitsverzeichnis -> Ausnahme (Kontrolle)."""
    spec = _write(tmp_path, "spec.md", SPEC_VALIDATOR)
    art = _write(tmp_path, "dialog.md",
                 _deferred_dialog(str(spec), [CHECKED_AC1, OPEN_AC2]))
    valid, msg, kind = ad.validate_dialog_artifact_ex(str(art), file_check=_no_hash_check)
    assert valid is False, f"absoluter Spec-Pfad entschuldigt offene Zeile: {msg}"
    assert kind == "content", (kind, msg)

    art.write_text(_deferred_dialog("spec.md", [CHECKED_AC1, OPEN_AC2]))
    valid2, msg2, _ = ad.validate_dialog_artifact_ex(str(art), file_check=_no_hash_check)
    assert valid2 is True, msg2


def test_f003_spec_pfad_ausbruch_keine_ausnahme(tmp_path, ad, monkeypatch):
    """F003a. `..`-Ausbruch aus der Repo-Wurzel -> keine Ausnahme."""
    _write(tmp_path, "spec.md", SPEC_VALIDATOR)
    inner = tmp_path / "inner"
    inner.mkdir()
    monkeypatch.chdir(inner)
    art = _write(inner, "dialog.md",
                 _deferred_dialog("../spec.md", [CHECKED_AC1, OPEN_AC2]))

    valid, msg, kind = ad.validate_dialog_artifact_ex(str(art), file_check=_no_hash_check)

    assert valid is False, f"`..`-Ausbruch entschuldigt offene Zeile: {msg}"
    assert kind == "content", (kind, msg)


FORGED_SPEC = """# Gefälschte Spec

## Acceptance Criteria

- **AC-1 (nachgelagert):** a
- **AC-2 (nachgelagert):** b
- **AC-5 (nachgelagert):** c
"""


def test_f003_header_muss_spec_file_des_workflows_sein(tmp_path):
    """F003a lokal. Aktiver Workflow mit spec_file: ein Header auf eine andere
    (relative, im Repo liegende) Spec gibt keine Ausnahme; Kontrolle: Header =
    spec_file -> gültig."""
    proj = _make_repo(tmp_path)
    _write(proj, SPEC_REL, SPEC_VALIDATOR)
    _write(proj, "docs/specs/forged.md", FORGED_SPEC)
    _write(proj, EXAMINED, "VALUE = 1\n")
    _write_workflow(proj, verdict=None, phase="phase6b_adversary",
                    artifacts=[_red_artifact(), _registered(DEFAULT_ART)])
    open_ac5 = "- [ ] **AC-5 (nachgelagert):** frei erfunden — NACHGELAGERT"

    def _validate(spec_ref: str, points: list):
        art = _write(proj, DEFAULT_ART, _deferred_dialog(spec_ref, points))
        st = _run("adversary_dialog.py", ["stamp", str(art)], proj, _env(proj))
        assert st.returncode == 0, st.stdout + st.stderr
        return _run("adversary_dialog.py", ["validate", str(art)], proj, _env(proj))

    bad = _validate("docs/specs/forged.md", [CHECKED_AC1, OPEN_AC2, open_ac5])
    assert bad.returncode != 0, f"fremde Spec entschuldigt offene Zeilen:\n{bad.stdout}"
    assert "noch offen" in (bad.stdout + bad.stderr), bad.stdout + bad.stderr

    good = _validate(SPEC_REL, [CHECKED_AC1, OPEN_AC2])
    assert good.returncode == 0, good.stdout + good.stderr


@pytest.mark.parametrize("line", [
    pytest.param("- [ ] **Output:** Merge ok, siehe AC-2 (nachgelagert) — NACHGELAGERT",
                 id="nicht-ac-zeile"),
    pytest.param("- [ ] **AC-2 (nachgelagert):** Given Merge / When CI / Then Beleg",
                 id="ohne-marker"),
    pytest.param("- [ ] Siehe **AC-2** weiter unten — NACHGELAGERT", id="id-nicht-am-anfang"),
])
def test_f003_offene_zeile_braucht_label_und_marker(tmp_path, ad, line):
    """F003b. Nur `- [ ] AC-N …`/`- [ ] **AC-N …` mit `— NACHGELAGERT` zählt."""
    _write(tmp_path, "spec.md", SPEC_VALIDATOR)
    art = _write(tmp_path, "dialog.md", _deferred_dialog("spec.md", [CHECKED_AC1, line]))

    valid, msg, kind = ad.validate_dialog_artifact_ex(str(art), file_check=_no_hash_check)

    assert valid is False, f"{line!r} entschuldigt: {msg}"
    assert kind == "content", (kind, msg)


def test_f003_label_ohne_sterne_zaehlt(tmp_path, ad):
    """F003b Kontrolle. `- [ ] AC-2 (nachgelagert): … — NACHGELAGERT` (ohne **) zählt."""
    _write(tmp_path, "spec.md", SPEC_VALIDATOR)
    line = "- [ ] AC-2 (nachgelagert): Given Merge / When CI / Then Beleg — NACHGELAGERT"
    art = _write(tmp_path, "dialog.md", _deferred_dialog("spec.md", [CHECKED_AC1, line]))

    valid, msg, _ = ad.validate_dialog_artifact_ex(str(art), file_check=_no_hash_check)

    assert valid is True, msg


# --- F004: Phase 8 fail-closed bei unlesbarer spec_file ----------------------

def _workflow_module():
    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    return workflow


@pytest.mark.parametrize("kind", ["fehlt", "verzeichnis", "binaer"])
def test_f004_unlesbare_spec_blockt_phase8(tmp_path, kind):
    """F004. spec_file gesetzt, aber fehlt/Verzeichnis/nicht dekodierbar ->
    post_merge_problem meldet „Nachgelagerte ACs nicht prüfbar: …“ (Block)."""
    w = _workflow_module()
    if kind == "fehlt":
        spec = tmp_path / "gibt-es-nicht.md"
    elif kind == "verzeichnis":
        spec = tmp_path / "ordner.md"
        spec.mkdir()
    else:
        spec = tmp_path / "binaer.md"
        spec.write_bytes(b"\xff\xfe## Acceptance Criteria\n\x00\x81")

    problem = w.post_merge_problem({"spec_file": str(spec)})

    assert problem and problem.startswith("Nachgelagerte ACs nicht prüfbar:"), problem


def test_f004_ohne_spec_file_keine_sperre_und_validator_unveraendert(tmp_path, ad):
    """F004 Gegenprobe. Ohne spec_file keine Sperre; deferred_labels (Validator-
    Pfad) liefert für eine fehlende Spec weiterhin eine leere Menge, nur mit
    strict=True wirft es."""
    w = _workflow_module()
    assert w.post_merge_problem({}) is None
    assert w.post_merge_problem({"spec_file": ""}) is None
    assert ad.deferred_labels(str(tmp_path / "fehlt.md")) == set()
    with pytest.raises(OSError):
        ad.deferred_labels(str(tmp_path / "fehlt.md"), strict=True)


# ============================================================================
# Adversary-Runde 2 — Befunde F101–F103 (Merge-Erkennung per Shell-Zerlegung)
# ============================================================================


