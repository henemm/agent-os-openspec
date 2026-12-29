"""RED-Tests fuer Issue #250, Teil B: Aufwandsbremse.

Spec: docs/specs/feat-250-teil-b-aufwandsbremse.md (AC-1 bis AC-9).

Ueberschreitet ein Workflow sein Stufen-Budget (Fix-Loops, Phasen-Wiedereintritte),
wird der PO gefragt statt still weitergearbeitet. Es wird nie ein Phasenwechsel
verweigert. Die 15-Minuten-Bremse des post_implementation_gate wird stufenabhaengig,
und der Abschluss erfasst die tatsaechliche Aenderungsgroesse (`loc_delta_final`).

Alle Tests sind hermetisch: eigenes tmp-Projekt, Subprozesse, eigene config.yaml.

Zur Zaehlweise (AC-6): "Wiedereintritt" = Betreten einer Phase nach dem ersten Mal
(Eintraege in `phase_transitions` mit `to == Phase`, minus 1). "Ueberschritten" heisst
strikt groesser als die Grenze. Bei Grenze 2 meldet daher erst das vierte Betreten
(3 Wiedereintritte); das dritte Betreten (2 Wiedereintritte) liegt genau auf der Grenze.
"""

import json
import os
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"

WF = "wf-250b"
WF_CREATED = "2026-10-03T10:00:00.000000"

BUDGET_CONFIG = textwrap.dedent("""\
    effort_budget:
      enabled: true
      feature-fast: {max_fix_loops: 1, max_phase_reentries: 1, batch_window_min: 30}
      feature:      {max_fix_loops: 2, max_phase_reentries: 2, batch_window_min: 15}
    """)

KILL_SWITCH_CONFIG = BUDGET_CONFIG.replace("enabled: true", "enabled: false")


# --- Hilfen ---------------------------------------------------------------


def _env(project: Path) -> dict:
    env = dict(os.environ)
    env["CLAUDE_PROJECT_DIR"] = str(project)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF
    return env


def _project(tmp_path: Path, config: "str | None", workflow: dict) -> Path:
    """Main-Repo (.git als DIR) mit optionaler config.yaml und aktivem Workflow."""
    (tmp_path / ".git").mkdir(exist_ok=True)
    wf_dir = tmp_path / ".claude" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    base = {
        "name": WF,
        "workflow_type": "feature",
        "current_phase": "phase6b_adversary",
        "created": WF_CREATED,
        "phase_transitions": [],
        "phase_log": [],
        "fix_loop_iterations": 0,
        "test_artifacts": [],
    }
    base.update(workflow)
    (wf_dir / f"{WF}.json").write_text(json.dumps(base))
    if config is not None:
        (tmp_path / "config.yaml").write_text(config)
    return tmp_path


def _py(project: Path, code: str) -> subprocess.CompletedProcess:
    """Python-Schnipsel mit den Hooks im Importpfad, im Kontext des tmp-Projekts."""
    prelude = f"import sys, json; sys.path.insert(0, {str(HOOKS_DIR)!r})\n"
    return subprocess.run(
        [sys.executable, "-c", prelude + textwrap.dedent(code)],
        capture_output=True, text=True, env=_env(project), cwd=str(project),
    )


def _cli(project: Path, args: list) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(HOOKS_DIR / "workflow.py")] + args,
        capture_output=True, text=True, env=_env(project), cwd=str(project),
    )


def _state(project: Path) -> dict:
    return json.loads((project / ".claude" / "workflows" / f"{WF}.json").read_text())


def _gate_events(project: Path) -> list:
    path = project / ".claude" / "gate-events.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _budget_events_of(project: Path, hook: str = "effort_budget") -> list:
    return [e for e in _gate_events(project) if e.get("hook") == hook]


# --- AC-1: Konfiguration --------------------------------------------------


def test_config_block_and_stage_lookup(tmp_path):
    """AC-1: config.yaml hat den Block; get_effort_budget liefert die Werte je Stufe."""
    block = yaml.safe_load((REPO_ROOT / "config.yaml").read_text()).get("effort_budget")
    assert isinstance(block, dict), "config.yaml enthaelt keinen Block `effort_budget`"
    assert "enabled" in block
    for stage in ("feature-fast", "feature"):
        for key in ("max_fix_loops", "max_phase_reentries", "batch_window_min"):
            assert key in block[stage], f"effort_budget.{stage}.{key} fehlt"

    project = _project(tmp_path, BUDGET_CONFIG, {})
    result = _py(project, """
        import config_loader
        out = {s: config_loader.get_effort_budget(s)
               for s in ("feature-fast", "feature", "bug", "express")}
        print(json.dumps(out))
    """)
    assert result.returncode == 0, result.stderr
    got = json.loads(result.stdout)
    assert got["feature-fast"] == {"max_fix_loops": 1, "max_phase_reentries": 1, "batch_window_min": 30}
    assert got["feature"] == {"max_fix_loops": 2, "max_phase_reentries": 2, "batch_window_min": 15}
    # Altbestand-Typen fallen auf `feature`
    assert got["bug"] == got["feature"]
    assert got["express"] == got["feature"]


# --- AC-2: Eintrag und Gate-Event-Log ------------------------------------


def test_exceeding_fix_loops_is_recorded_and_logged(tmp_path):
    """AC-2: 2 Fix-Loops bei Grenze 1 -> budget_events und Gate-Event-Log."""
    project = _project(tmp_path, BUDGET_CONFIG, {})
    result = _py(project, """
        import workflow
        data = {"workflow_type": "feature-fast", "current_phase": "phase6b_adversary",
                "fix_loop_iterations": 2, "phase_transitions": [], "phase_log": []}
        returned = workflow.record_transition(data, "phase6_implement")
        print(json.dumps({"returned": returned, "events": data.get("budget_events")}))
    """)
    assert result.returncode == 0, result.stderr
    out = json.loads(result.stdout)
    metrics = [(e["metric"], e["value"], e["limit"]) for e in out["returned"]]
    assert ("fix_loops", 2, 1) in metrics
    assert out["events"], "budget_events fehlt im State"

    events = _budget_events_of(project)
    assert events, "kein Gate-Event mit hook=effort_budget"
    assert "fix_loops" in events[0]["reason"] or "Fix" in events[0]["reason"]


# --- AC-3: Ausgabe von `workflow.py phase` --------------------------------


# --- AC-4: milder Fall ----------------------------------------------------


# --- AC-5: nie blockieren -------------------------------------------------


def _adversary_evidence(project: Path) -> None:
    """Gueltiger Dialog-Nachweis + VERIFIED (Vorbild: test_adversary_evidence_gate_253)."""
    examined = project / "src" / "checked_module.py"
    examined.parent.mkdir(parents=True, exist_ok=True)
    examined.write_text("VALUE = 1\n")
    rel = f"docs/artifacts/{WF}/adversary-dialog.md"
    art = project / rel
    art.parent.mkdir(parents=True, exist_ok=True)
    art.write_text(
        f"# Adversary Dialog — {WF}\n\n## Checkliste\n"
        "- [x] AC-1: Budget blockt nicht — Beweis: Testlauf\n"
        "  Code reference: src/checked_module.py:1\n\n## Dialog\n\n"
        "### Runde 1\n**Adversary:** A1\n**Implementierer:** B1\n\n"
        "### Runde 2\n**Adversary:** A2\n**Implementierer:** B2\n\nVERDICT: VERIFIED\n")
    env = _env(project)
    stamp = subprocess.run([sys.executable, str(HOOKS_DIR / "adversary_dialog.py"), "stamp",
                            str(art)], capture_output=True, text=True, env=env,
                           cwd=str(project))
    assert stamp.returncode == 0, stamp.stdout + stamp.stderr
    add = _cli(project, ["add-artifact", "adversary_dialog", rel, "dialog", "phase6b_adversary"])
    assert add.returncode == 0, add.stdout + add.stderr
    green = project / "docs" / "artifacts" / WF / "test-green-output.txt"
    green.write_text("collected 5 items\n\ntests/test_x.py .....\n\n"
                     "============================== 5 passed in 0.12s "
                     "===============================\n")
    qa = subprocess.run([sys.executable, str(HOOKS_DIR / "qa_gate.py"), str(green),
                         "--checklist", str(art)], capture_output=True, text=True, env=env,
                        cwd=str(project))
    assert qa.returncode == 0, qa.stdout + qa.stderr


# --- AC-6: Wiedereintritte ------------------------------------------------


def test_reentries_counted_and_not_repeated(tmp_path):
    """AC-6: phase_reentries wird gemeldet, ein gleicher Stand nicht erneut."""
    project = _project(tmp_path, BUDGET_CONFIG, {})
    result = _py(project, """
        import workflow
        def entry(frm, to):
            return {"from": frm, "to": to, "at": "2026-10-03T10:00:00", "trigger": "command"}
        # zweimal betreten (1 Wiedereintritt), jetzt das dritte Mal -> 2 = genau auf der Grenze
        data = {"workflow_type": "feature", "current_phase": "phase6b_adversary",
                "fix_loop_iterations": 0, "phase_log": [],
                "phase_transitions": [entry("phase5_tdd_red", "phase6_implement"),
                                      entry("phase6b_adversary", "phase6_implement")]}
        at_limit = workflow.record_transition(data, "phase6_implement")
        data["current_phase"] = "phase6_implement"
        # viertes Betreten -> 3 Wiedereintritte, Grenze 2 -> gemeldet
        data["current_phase"] = "phase6b_adversary"
        over = workflow.record_transition(data, "phase6_implement")
        data["current_phase"] = "phase6_implement"
        # derselbe Stand bei einem Wechsel, der phase6 nicht betritt -> nicht erneut
        again = workflow.record_transition(data, "phase6b_adversary")
        print(json.dumps({"at_limit": at_limit, "over": over, "again": again}))
    """)
    assert result.returncode == 0, result.stderr
    out = json.loads(result.stdout)
    assert out["at_limit"] == [], "genau auf der Grenze ist noch keine Ueberschreitung"
    assert [(e["metric"], e["value"], e["limit"]) for e in out["over"]] == [("phase_reentries", 3, 2)]
    assert out["again"] == [], "derselbe Stand darf nicht erneut gemeldet werden"


# --- AC-7: Kill-Switch ----------------------------------------------------


# --- AC-8: Batch-Fenster je Stufe ----------------------------------------


# --- AC-9: Abschluss-LoC --------------------------------------------------


def _git(cwd: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-c", "user.email=t@example.org", "-c", "user.name=T", *args],
        cwd=str(cwd), capture_output=True, text=True, check=True,
    )
    return result.stdout.strip()


def _complete(project: Path) -> subprocess.CompletedProcess:
    """`finish`; neutralisiert Adversary-Nachweis und Phasen-Vorbedingungen (hier nicht Gegenstand der Pruefung; geprueft wird die LoC-Messung beim Abschluss)."""
    return _py(project, """
        import adversary_dialog as ad
        ad.check_dialog_evidence = lambda *a, **k: None
        ad.coverage_gate_enabled = lambda: False
        import workflow
        workflow._validate_transition = lambda *a, **k: None
        sys.argv = ["workflow.py", "finish"]
        workflow.main()
    """)


# ===========================================================================
# Issue #341: Randfaelle der Abschluss-Zeilenzaehlung und der Rueckfrage
# Spec: docs/specs/feat-341-aufwandsbremse-randfaelle.md (AC-1 bis AC-7)
# ===========================================================================


def _lines(prefix: str, n: int) -> str:
    return "".join(f"{prefix}{i} = {i}\n" for i in range(n))


def _repo(root: Path) -> str:
    """Echtes Git-Repo auf Zweig main mit einem Basis-Commit; liefert dessen SHA."""
    root.mkdir(parents=True, exist_ok=True)
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "core.quotePath", "true")  # Git-Standard, explizit gegen globale Abweichung
    (root / "README.md").write_text("start\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    return _git(root, "rev-parse", "HEAD")


def _measure(project: Path, data: dict):
    """`workflow._final_loc(data)` im Kontext des Repos; Ergebnis als Liste oder None."""
    _project(project, None, {})
    result = _py(project, f"""
        import workflow
        res = workflow._final_loc({data!r})
        print(json.dumps(list(res) if res is not None else None))
    """)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout.strip().splitlines()[-1])


# --- AC-1: Rebase ----------------------------------------------------------


# --- AC-2: Umbenennung -----------------------------------------------------


# --- AC-3: Umlaut-Pfad -----------------------------------------------------


# --- AC-4 / AC-5: Rueckfrage bei der Freigabe ------------------------------


APPROVAL_CONFIG = BUDGET_CONFIG + "po_briefing_gate: {enabled: false}\n"


def _spec_phase_project(root: Path, prior_approvals: int) -> Path:
    """phase3_spec ohne spec_file (ADR-/Briefing-Gate greifen nicht), mit frueheren Freigaben."""
    root.mkdir(parents=True, exist_ok=True)
    transitions = [
        {"from": "phase3_spec", "to": "phase4_approved", "at": "2026-10-03T10:00:00", "trigger": "approval"}
        for _ in range(prior_approvals)
    ]
    return _project(root, APPROVAL_CONFIG, {
        "workflow_type": "feature",
        "current_phase": "phase3_spec",
        "spec_approved": False,
        "phase_transitions": transitions,
    })


def _listener(project: Path, wrapper: "str | None" = None) -> subprocess.CompletedProcess:
    """Echter Listener per Subprozess, stdin `{"prompt": "approved"}`."""
    if wrapper is None:
        cmd = [sys.executable, str(HOOKS_DIR / "phase_listener.py")]
    else:
        prelude = f"import sys; sys.path.insert(0, {str(HOOKS_DIR)!r})\n"
        cmd = [sys.executable, "-c", prelude + textwrap.dedent(wrapper)]
    return subprocess.run(
        cmd, input=json.dumps({"prompt": "approved"}),
        capture_output=True, text=True, env=_env(project), cwd=str(project),
    )


def _additional_context(stdout: str) -> str:
    for line in stdout.splitlines():
        line = line.strip()
        if line.startswith("{"):
            out = json.loads(line)
            return (out.get("hookSpecificOutput") or {}).get("additionalContext") or ""
    return ""


def _assert_approved(project: Path, run: subprocess.CompletedProcess) -> None:
    state = _state(project)
    assert state.get("spec_approved") is True, f"{state}\nstdout={run.stdout!r}\nstderr={run.stderr!r}"
    assert state.get("current_phase") == "phase4_approved", state


def test_approval_prints_budget_question(tmp_path):
    """AC-4: Freigabe, deren Betreten von phase4_approved das Budget reisst -> Rueckfrage im Kontext."""
    # 3 fruehere + diese Freigabe = 4 Betreten -> phase_reentries 3 > Grenze 2
    project = _spec_phase_project(tmp_path, prior_approvals=3)
    run = _listener(project)
    assert run.returncode == 0, run.stderr
    _assert_approved(project, run)
    # Gegenprobe: das Budget IST ueberschritten und protokolliert
    assert [(e["metric"], e["value"]) for e in _state(project).get("budget_events", [])] == [
        ("phase_reentries", 3)
    ]
    context = _additional_context(run.stdout)
    assert "RÜCKFRAGE AN DEN PO" in context, f"stdout={run.stdout!r}"


def test_approval_within_budget_silent_and_never_blocked(tmp_path):
    """AC-5: Innerhalb Budget still; wirft die Rueckfragen-Ausgabe, gilt die Freigabe trotzdem."""
    # (a) innerhalb des Budgets: erste Freigabe
    quiet = _spec_phase_project(tmp_path / "quiet", prior_approvals=0)
    run = _listener(quiet)
    assert run.returncode == 0, run.stderr
    _assert_approved(quiet, run)
    assert "RÜCKFRAGE AN DEN PO" not in run.stdout + run.stderr
    assert not _state(quiet).get("budget_events")

    # (b) Ueberschreitung, aber die Formatierung der Rueckfrage wirft
    broken = _spec_phase_project(tmp_path / "broken", prior_approvals=3)
    run = _listener(broken, wrapper="""
        import workflow
        if not hasattr(workflow, "format_budget_question"):
            raise SystemExit("workflow.format_budget_question fehlt")
        def _boom(*args, **kwargs):
            raise RuntimeError("Ausgabe der Rueckfrage kaputt")
        workflow.format_budget_question = _boom
        import phase_listener
        phase_listener.main()
    """)
    _assert_approved(broken, run)
    assert run.returncode == 0, run.stderr


# --- AC-7: Messfehler ------------------------------------------------------


