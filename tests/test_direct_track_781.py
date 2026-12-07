"""Weg „Direkt“ für kleine Aufgaben (Issue #781, Epic #734).

Spec: docs/specs/feat-781-direkt-weg.md — je AC-1 bis AC-12 eine benannte Testfunktion
(AC-13 ist ein Messbeleg nach Auslieferung, kein automatischer Test).

Festgelegte Verträge (aus der Spec):
- `workflow.py start <name> --type direct` -> `phase6_implement`, `red_test_done: true`,
  `base_commit` gesetzt, Ausgabe nennt den Direkt-Weg (`[DIREKT → phase6_implement]`).
- `_validate_transition` für `direct`: nur phase6_implement und phase8_complete; Ziel
  Phase 8 prüft die 30-Zeilen-Grenze (`_final_loc` prod > 30 blockt, None blockt nicht),
  danach denselben Schwanz wie Fast (`qa_run_stamp_problem`, `_evidence_reason`,
  `post_merge_problem`); keine Spec-/Briefing-/Freigabeprüfung.
- `workflow.py upgrade`: nur für `direct`; setzt feature-fast/phase3_spec/upgraded_from,
  Ausgabe `UPGRADED=feature-fast` und `NEXT=/30-write-spec`; sonst Exit 1, Zustand unverändert.
- bash_gate: QA-Stempel ab Phase 8, Merge-Riegel #444 und Block 5c behandeln `direct`
  wie `feature-fast`; Stop-Lock gilt unverändert.
- token_report: Spalte „Weg“ nach „Issue“, Quelle `--workflows DIR` (inkl. `_archive`).

Heute schon grün (Regressionsschutz): AC-7 (set-field lehnt `direct` ab) und der
Stop-Lock-Teil von AC-10.
"""

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
TOKEN_REPORT = REPO_ROOT / "scripts" / "token_report.py"
COMMANDS = REPO_ROOT / "core" / "commands"
SKILLS = REPO_ROOT / "skills"

WF = "x"
TICKET = "feat-781"
FORBIDDEN_PLAN = ("Spec", "Freigabe", "TDD-RED", "Adversary", "Validierung")


# --- Helfer: Umgebung und Git -------------------------------------------------

_SCRUBBED = {"CLAUDE_TOOL_INPUT", "CLAUDE_PROJECT_DIR", "CLAUDE_PLUGIN_ROOT",
             "OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK", "PYTHONPATH"}


def _base_env() -> dict:
    env = {k: v for k, v in os.environ.items()
           if k not in _SCRUBBED and not k.startswith(("GIT_", "HERDR_", "STUB_"))}
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def _git(args: list, cwd: Path) -> str:
    res = subprocess.run(
        ["git", "-c", "user.email=t@t.invalid", "-c", "user.name=Test",
         "-c", "commit.gpgsign=false", "-c", "init.defaultBranch=main", *args],
        cwd=str(cwd), capture_output=True, text=True, env=_base_env(),
    )
    assert res.returncode == 0, f"git {args} failed: {res.stderr}"
    return res.stdout.strip()


def _repo(tmp_path: Path, name: str = "proj", branch: str = "main") -> Path:
    """Git-Projekt ohne Remote, ein Commit; origin/HEAD -> origin/main (nur Refs)."""
    proj = tmp_path / name
    proj.mkdir(parents=True)
    _git(["init", "-q"], proj)
    (proj / ".gitignore").write_text(".claude/\n_home/\n_bin/\n")
    (proj / "README.md").write_text("x\n")
    (proj / "app.py").write_text("VALUE = 1\n")
    _git(["add", "-A"], proj)
    _git(["commit", "-q", "-m", "init"], proj)
    head = _git(["rev-parse", "HEAD"], proj)
    _git(["update-ref", "refs/remotes/origin/main", head], proj)
    _git(["symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main"], proj)
    if branch != "main":
        _git(["checkout", "-q", "-b", branch], proj)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / "_home").mkdir()
    return proj


def _cli_env(proj: Path, active: "str | None" = None) -> dict:
    """Hermetisch: kein gh/herdr im PATH, keine Registrierung am Issue."""
    env = _base_env()
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    env["OPENSPEC_ISSUE_CLAIM"] = "0"
    if active:
        env["OPENSPEC_ACTIVE_WORKFLOW"] = active
    bindir = proj / "_bin"
    bindir.mkdir(exist_ok=True)
    for tool, target in (("python3", sys.executable), ("git", shutil.which("git"))):
        link = bindir / tool
        if target and not link.exists():
            link.symlink_to(target)
    env["PATH"] = str(bindir)
    return env


def _workflow_cli(proj: Path, *args: str, active: "str | None" = None):
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args], capture_output=True,
                          text=True, env=_cli_env(proj, active), cwd=str(proj), timeout=60)


def _state_path(proj: Path, name: str = WF) -> Path:
    return proj / ".claude" / "workflows" / f"{name}.json"


def _state(proj: Path, name: str = WF) -> dict:
    return json.loads(_state_path(proj, name).read_text())


def _write_state(proj: Path, data: dict) -> None:
    _state_path(proj, data["name"]).write_text(json.dumps(data, indent=2))
    (proj / ".claude" / "active_workflow").write_text(data["name"])


def _direct_state(**extra) -> dict:
    data = {"name": WF, "workflow_type": "direct", "current_phase": "phase6_implement",
            "red_test_done": True, "issue_number": "781", "adversary_verdict": None,
            "test_artifacts": [], "phase_transitions": [], "phase_log": []}
    data.update(extra)
    return data


def _out(res) -> str:
    return (res.stdout or "") + (res.stderr or "")


# --- Helfer: workflow.py im Prozess -------------------------------------------

def _load_workflow(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    monkeypatch.delenv("OPENSPEC_ACTIVE_WORKFLOW", raising=False)
    if str(HOOKS_DIR) not in sys.path:
        monkeypatch.syspath_prepend(str(HOOKS_DIR))
    spec = importlib.util.spec_from_file_location("workflow_781", WORKFLOW_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _isolate_tail(wf, monkeypatch, *, loc=(0, 0), stamp=None, evidence=None, post=None):
    """Phase-8-Schwanz und Zeilenmessung isolieren (externe Abhängigkeiten: Git, Stempel)."""
    monkeypatch.setattr(wf, "_final_loc", lambda data: loc)
    monkeypatch.setattr(wf, "qa_run_stamp_problem", lambda data: stamp)
    monkeypatch.setattr(wf, "_evidence_reason", lambda target, data: evidence)
    monkeypatch.setattr(wf, "post_merge_problem", lambda data: post)


# --- AC-1 ---------------------------------------------------------------------

def test_start_direct_setzt_phase6_und_red(tmp_path):
    """AC-1.
    GIVEN ein Git-Projekt ohne Workflow
    WHEN  `workflow.py start x --type direct --issue 781`
    THEN  workflow_type direct, phase6_implement, red_test_done, base_commit = HEAD,
          Ausgabe nennt den Direkt-Weg; `--type bug` bleibt abgelehnt, die Meldung für
          einen unbekannten Typ nennt `direct`.
    """
    proj = _repo(tmp_path)
    head = _git(["rev-parse", "HEAD"], proj)

    r = _workflow_cli(proj, "start", WF, "--type", "direct", "--issue", "781", "--score", "0")

    assert r.returncode == 0, f"start --type direct abgelehnt:\n{_out(r)}"
    assert _state_path(proj).exists(), "Workflow-Datei fehlt nach start --type direct"
    data = _state(proj)
    assert data.get("workflow_type") == "direct", data.get("workflow_type")
    assert data.get("current_phase") == "phase6_implement", data.get("current_phase")
    assert data.get("red_test_done") is True, data.get("red_test_done")
    assert data.get("base_commit") == head, (data.get("base_commit"), head)
    assert str(data.get("issue_number")) == "781", data.get("issue_number")
    assert "DIREKT" in r.stdout, f"Startausgabe nennt den Direkt-Weg nicht:\n{r.stdout}"

    bug = _workflow_cli(proj, "start", "y", "--type", "bug")
    assert bug.returncode == 1, _out(bug)
    assert not _state_path(proj, "y").exists()

    unknown = _workflow_cli(proj, "start", "z", "--type", "foo")
    assert unknown.returncode == 1, _out(unknown)
    assert "direct" in unknown.stderr, (
        f"Fehlermeldung für unbekannten Typ nennt 'direct' nicht:\n{unknown.stderr}")
    assert not _state_path(proj, "z").exists()


# --- AC-2 ---------------------------------------------------------------------

def test_direkt_durchlauf_bis_phase8_ohne_spec_briefing_freigabe(tmp_path, monkeypatch):
    """AC-2.
    GIVEN Direkt-Workflow ohne spec_file, Briefing, Freigabe, Verdikt; Stempel, Nachweis
          und Post-Merge gültig, _final_loc = (20, 200)
    WHEN  Wechsel phase6_implement -> phase8_complete
    THEN  erlaubt (ein Schritt, keine Zwischenphase); der Direkt-Schritt aus next_step
          nennt weder `chain` noch `handoff`.
    """
    wf = _load_workflow(tmp_path, monkeypatch)
    _isolate_tail(wf, monkeypatch, loc=(20, 200))
    data = _direct_state()
    for key in ("spec_file", "spec_approved", "po_briefing", "adversary_verdict"):
        assert not data.get(key)

    assert wf._validate_transition(data, "phase8_complete") is None, (
        "Direkt-Weg: phase6 -> phase8 ohne Spec/Briefing/Freigabe/Adversary abgelehnt: "
        f"{wf._validate_transition(data, 'phase8_complete')!r}")

    step = wf.next_step(data)
    assert isinstance(step, str) and step, step
    assert step != "/50-implement", "next_step liefert für direct noch /50-implement"
    assert "chain" not in step and "handoff" not in step, (
        f"Direkt-Schritt verlangt eine Übergabe: {step!r}")
    assert "phase8_complete" in step, (
        f"Direkt-Schritt führt nicht in einem Zug nach phase8_complete: {step!r}")


# --- AC-3 ---------------------------------------------------------------------

def test_phase8_schwanz_gilt_fuer_direkt(tmp_path, monkeypatch):
    """AC-3.
    GIVEN Direkt-Workflow mit fehlendem Testlauf-Stempel bzw. fehlendem Nachweis
    WHEN  Wechsel nach phase8_complete
    THEN  abgelehnt mit genau der Meldung aus qa_run_stamp_problem bzw. _evidence_reason
          (und post_merge_problem als drittes Glied).
    """
    wf = _load_workflow(tmp_path, monkeypatch)
    data = _direct_state()

    _isolate_tail(wf, monkeypatch, loc=(5, 0), stamp="STEMPEL-FEHLT: qa_gate.py --run")
    assert wf._validate_transition(data, "phase8_complete") == "STEMPEL-FEHLT: qa_gate.py --run"

    _isolate_tail(wf, monkeypatch, loc=(5, 0), evidence="NACHWEIS-FEHLT")
    assert wf._validate_transition(data, "phase8_complete") == "NACHWEIS-FEHLT"

    _isolate_tail(wf, monkeypatch, loc=(5, 0), post="POST-MERGE-OFFEN")
    assert wf._validate_transition(data, "phase8_complete") == "POST-MERGE-OFFEN"


# --- AC-4 ---------------------------------------------------------------------

def test_grenze_30_zeilen_app_code(tmp_path, monkeypatch):
    """AC-4.
    GIVEN Direkt-Workflow mit _final_loc = (31, 0)
    WHEN  Wechsel nach phase8_complete
    THEN  abgelehnt; Meldung nennt 31, Grenze 30 und `workflow.py upgrade`.
          (30, 500) und None (Basis nicht messbar) sind erlaubt: Testzeilen zählen nicht.
    """
    wf = _load_workflow(tmp_path, monkeypatch)
    data = _direct_state()

    _isolate_tail(wf, monkeypatch, loc=(31, 0))
    msg = wf._validate_transition(data, "phase8_complete")
    assert msg, "31 Zeilen App-Code im Direkt-Weg nicht abgelehnt"
    assert re.search(r"\b31\b", msg), msg
    assert re.search(r"\b30\b", msg), msg
    assert "workflow.py upgrade" in msg, msg

    _isolate_tail(wf, monkeypatch, loc=(30, 500))
    assert wf._validate_transition(data, "phase8_complete") is None, (
        "30 Zeilen App-Code + 500 Testzeilen müssen erlaubt sein")

    _isolate_tail(wf, monkeypatch, loc=None)
    assert wf._validate_transition(data, "phase8_complete") is None, (
        "Nicht messbare Grenze (_final_loc None) darf nicht blocken")


# --- AC-5 ---------------------------------------------------------------------

@pytest.mark.parametrize("target", ["phase3_spec", "phase4_approved", "phase5_tdd_red",
                                    "phase6b_adversary", "phase7_validate"])
def test_direkt_kennt_nur_phase6_und_phase8(tmp_path, monkeypatch, target):
    """AC-5.
    GIVEN Direkt-Workflow in phase6_implement
    WHEN  Wechsel nach Spec, Freigabe, TDD-RED, Adversary oder Validierung
    THEN  abgelehnt mit Hinweis auf `workflow.py upgrade`.
    """
    wf = _load_workflow(tmp_path, monkeypatch)
    _isolate_tail(wf, monkeypatch, loc=(1, 0))
    msg = wf._validate_transition(_direct_state(), target)
    assert msg, f"Direkt-Weg: Wechsel nach {target} nicht abgelehnt"
    assert "workflow.py upgrade" in msg, f"{target}: kein Hinweis auf upgrade: {msg!r}"
    assert wf._validate_transition(_direct_state(), "phase_gibt_es_nicht").startswith(
        "Unknown phase")


# --- AC-6 ---------------------------------------------------------------------

def test_upgrade_ohne_arbeitsverlust(tmp_path):
    """AC-6 (Teil 1).
    GIVEN Direkt-Workflow in phase6_implement, geänderte Datei im Arbeitsbaum
    WHEN  `workflow.py upgrade`
    THEN  feature-fast, upgraded_from direct, phase3_spec; base_commit, red_test_done,
          Issue und Arbeitsbaum unverändert; Ausgabe UPGRADED=feature-fast, NEXT=/30-write-spec.
    """
    proj = _repo(tmp_path, branch=TICKET)
    base = _git(["rev-parse", "HEAD"], proj)
    _write_state(proj, _direct_state(base_commit=base))
    (proj / "app.py").write_text("VALUE = 2\n# Direkt-Änderung\n")
    porcelain_before = _git(["status", "--porcelain"], proj)
    diff_before = _git(["diff"], proj)

    r = _workflow_cli(proj, "upgrade", active=WF)

    assert r.returncode == 0, f"upgrade fehlgeschlagen:\n{_out(r)}"
    assert "UPGRADED=feature-fast" in r.stdout, r.stdout
    assert "NEXT=/30-write-spec" in r.stdout, r.stdout
    data = _state(proj)
    assert data.get("workflow_type") == "feature-fast", data.get("workflow_type")
    assert data.get("upgraded_from") == "direct", data.get("upgraded_from")
    assert data.get("current_phase") == "phase3_spec", data.get("current_phase")
    assert data.get("base_commit") == base
    assert data.get("red_test_done") is True
    assert str(data.get("issue_number")) == "781"
    assert (proj / "app.py").read_text() == "VALUE = 2\n# Direkt-Änderung\n"
    assert _git(["status", "--porcelain"], proj) == porcelain_before
    assert _git(["diff"], proj) == diff_before
    assert _git(["rev-parse", "HEAD"], proj) == base


@pytest.mark.parametrize("wf_type", ["feature", "feature-fast"])
def test_upgrade_nur_fuer_direkt(tmp_path, wf_type):
    """AC-6 (Teil 2).
    GIVEN Workflow vom Typ feature bzw. feature-fast
    WHEN  `workflow.py upgrade`
    THEN  Exit 1 mit Meldung zum Direkt-Weg, Zustand byte-gleich.
    """
    proj = _repo(tmp_path)
    _write_state(proj, _direct_state(workflow_type=wf_type))
    before = _state_path(proj).read_bytes()

    r = _workflow_cli(proj, "upgrade", active=WF)

    assert r.returncode == 1, _out(r)
    assert "Unknown command" not in _out(r), f"Befehl upgrade fehlt:\n{_out(r)}"
    assert re.search(r"direct|Direkt", _out(r)), (
        f"Meldung erklärt nicht, dass upgrade nur für den Direkt-Weg gilt:\n{_out(r)}")
    assert _state_path(proj).read_bytes() == before


# --- AC-7 (heute schon grün: Regressionsschutz) --------------------------------

@pytest.mark.parametrize("wf_type", ["feature", "feature-fast"])
def test_set_field_direct_abgelehnt(tmp_path, wf_type):
    """AC-7.
    GIVEN Workflow vom Typ feature bzw. feature-fast
    WHEN  `workflow.py set-field workflow_type direct`
    THEN  Exit ungleich 0, Typ unverändert.
    """
    proj = _repo(tmp_path)
    _write_state(proj, _direct_state(workflow_type=wf_type, current_phase="phase3_spec"))

    r = _workflow_cli(proj, "set-field", "workflow_type", "direct", active=WF)

    assert r.returncode != 0, f"set-field workflow_type direct angenommen:\n{_out(r)}"
    assert _state(proj).get("workflow_type") == wf_type


# --- AC-8 ---------------------------------------------------------------------

def test_next_step_und_plan_fuer_direkt(tmp_path, monkeypatch):
    """AC-8.
    GIVEN Direkt-Workflow in phase6_implement
    WHEN  next_step und Planansicht
    THEN  next_step ist der Direkt-Schritt (nicht /50-implement), auch als Fußzeilen-Befehl;
          Plan zeigt Implement und Fertig, nicht Spec/Freigabe/TDD-RED/Adversary/Validierung;
          die Zeitschätzung wählt dieselben Schritte.
    """
    wf = _load_workflow(tmp_path, monkeypatch)
    data = _direct_state()

    step = wf.next_step(data)
    assert step and step != "/50-implement", step
    assert "phase8_complete" in step, step
    assert wf.expected_footer_command(data) == step

    lines = wf._plan_lines(data, False, None)
    text = "\n".join(lines)
    assert "Implement" in text, text
    assert "Fertig" in text or "fertig" in text, text
    for label in FORBIDDEN_PLAN:
        assert not re.search(rf"\b{re.escape(label)}\b", text), (
            f"Plan für direct zeigt {label!r}:\n{text}")
    running = [l for l in lines if "läuft" in l]
    assert running and "Implement" in running[0], text

    phases, _ = wf._estimate_steps(data)
    assert phases == ["phase6_implement", "phase8_complete"], phases


# --- AC-9 ---------------------------------------------------------------------

def _gate(proj: Path, command: str):
    env = _base_env()
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
    return subprocess.run([sys.executable, str(HOOKS_DIR / "bash_gate.py")], input=payload,
                          capture_output=True, text=True, cwd=str(proj), env=env, timeout=60)


def test_bash_gate_commit_und_merge_ohne_verdikt(tmp_path):
    """AC-9.
    GIVEN aktiver Direkt-Workflow in phase6_implement ohne Adversary-Verdikt (Zweig main,
          damit die Ticket-Zweig-Ausnahme #444 nicht greift)
    WHEN  bash_gate prüft `git commit` und `gh pr merge`
    THEN  kein Block; derselbe Aufbau mit workflow_type feature blockt beides.
    """
    proj = _repo(tmp_path)
    _write_state(proj, _direct_state())

    commit = _gate(proj, "git commit -m wip")
    assert commit.returncode == 0, f"Direkt: Commit ohne Verdikt blockiert:\n{commit.stderr}"
    merge = _gate(proj, "gh pr merge 12 --squash --delete-branch")
    assert merge.returncode == 0, f"Direkt: Merge ohne Verdikt blockiert:\n{merge.stderr}"

    ctrl = _repo(tmp_path, name="ctrl")
    _write_state(ctrl, _direct_state(workflow_type="feature", spec_file="docs/specs/s.md",
                                     spec_approved=True))
    c2 = _gate(ctrl, "git commit -m wip")
    assert c2.returncode == 2, f"feature: Commit ohne Verdikt nicht blockiert:\n{c2.stderr}"
    assert "Adversary verdict" in c2.stderr, c2.stderr
    m2 = _gate(ctrl, "gh pr merge 12 --squash --delete-branch")
    assert m2.returncode == 2, f"feature: Merge ohne Verdikt nicht blockiert:\n{m2.stderr}"


# --- AC-10 --------------------------------------------------------------------

def test_leitplanken_bleiben_fuer_direkt(tmp_path):
    """AC-10.
    GIVEN Direkt-Workflow in phase8_complete, qa_gate.require_run true, kein gültiger Stempel
    WHEN  bash_gate prüft `git commit`
    THEN  Block mit Testlauf-Stempel-Grund (wie Fast Track). Ein aktiver Stop-Lock blockt
          Bash auch im Direkt-Weg (dieser Teil ist heute schon grün).
    """
    proj = _repo(tmp_path, branch=TICKET)
    _write_state(proj, _direct_state(current_phase="phase8_complete",
                                     base_commit=_git(["rev-parse", "HEAD"], proj)))
    (proj / "openspec.yaml").write_text(
        "qa_gate:\n  require_run: true\n  test_command: \"python3 -m pytest -q\"\n")

    r = _gate(proj, "git commit -m wip")
    assert r.returncode == 2, f"Direkt in Phase 8 ohne Stempel nicht blockiert:\n{r.stderr}"
    assert "Testlauf-Stempel" in r.stderr, r.stderr

    lock = _repo(tmp_path, name="lock", branch=TICKET)
    _write_state(lock, _direct_state())
    (lock / ".claude" / "stop_lock.json").write_text(json.dumps({"enabled": True}))
    s = _gate(lock, "ls")
    assert s.returncode == 2, f"Stop-Lock blockt im Direkt-Weg nicht:\n{s.stderr}"
    assert "Stop-lock" in s.stderr, s.stderr


# --- AC-11 --------------------------------------------------------------------

def _load_token_report():
    spec = importlib.util.spec_from_file_location("token_report_781", TOKEN_REPORT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _transcript(path: Path, session: str, mid: str, issue: "int | None", inp: int) -> None:
    content = [{"type": "text", "text": "hi"}]
    if issue is not None:
        content.append({"type": "tool_use", "name": "Bash",
                        "input": {"command": f"python3 workflow.py claim --issue {issue}"}})
    line = {"type": "assistant", "sessionId": session, "timestamp": "2026-12-01T09:00:00Z",
            "gitBranch": "main",
            "message": {"id": mid, "model": "claude-test",
                        "usage": {"input_tokens": inp, "cache_creation_input_tokens": 0,
                                  "cache_read_input_tokens": 0, "output_tokens": 0},
                        "content": content}}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(line) + "\n")


def _report_rows(out: str) -> list:
    lines = out.splitlines()
    start = next(i for i, ln in enumerate(lines) if "Je Issue" in ln)
    rows, i = [], start + 1
    while i < len(lines) and not lines[i].strip():
        i += 1
    while i < len(lines) and lines[i].strip():
        rows.append(lines[i])
        i += 1
    return rows


def _cells_md(row: str) -> list:
    return [c.strip() for c in row.strip().strip("|").split("|")]


def test_token_report_spalte_weg(tmp_path, capsys):
    """AC-11.
    GIVEN Workflow-Ordner: direct (#11), feature-fast mit upgraded_from direct (#12),
          feature im `_archive` (#13, nur über den Namen zuordenbar), unlesbare Datei;
          Issue #14 ohne Workflow; eine nicht zuordenbare Sitzung
    WHEN  `token_report.py <transcripts> --workflows <ordner>` als Text und mit --md
    THEN  Spalte „Weg“ direkt nach „Issue“: Direkt, Direkt→Fast, Voll, „–“ für #14 und für
          „nicht zuordenbar“; die unlesbare Datei bricht nichts ab.
    """
    tr = _load_token_report()
    transcripts = tmp_path / "transcripts"
    for n, (issue, inp) in enumerate(((11, 400), (12, 300), (13, 200), (14, 100), (None, 50))):
        _transcript(transcripts / f"S{n}.jsonl", f"S{n}", f"m{n}", issue, inp)

    wf_dir = tmp_path / "workflows"
    (wf_dir / "_archive").mkdir(parents=True)
    (wf_dir / "klein.json").write_text(json.dumps(
        {"name": "klein", "workflow_type": "direct", "issue_number": "11"}))
    (wf_dir / "gross.json").write_text(json.dumps(
        {"name": "gross", "workflow_type": "feature-fast", "upgraded_from": "direct",
         "issue_number": "12"}))
    (wf_dir / "_archive" / "feat-13-voll.json").write_text(json.dumps(
        {"name": "feat-13-voll", "workflow_type": "feature"}))
    (wf_dir / "kaputt.json").write_text("{ kein json")

    expected = {"#11": "Direkt", "#12": "Direkt→Fast", "#13": "Voll", "#14": "–",
                "nicht zuordenbar": "–"}

    for md in (False, True):
        argv = [str(transcripts), "--workflows", str(wf_dir)] + (["--md"] if md else [])
        try:
            rc = tr.main(argv)
        except SystemExit as exc:
            rc = exc.code
        out = capsys.readouterr().out
        assert rc == 0, f"md={md}: Exit {rc}\n{out}"
        rows = _report_rows(out)
        header = next(r for r in rows if "Neu-Tokens" in r)
        if md:
            head_cells = _cells_md(header)
        else:
            head_cells = header.split()
        assert head_cells[:2] == ["Issue", "Weg"], f"md={md}: Kopf {header!r}"
        for label, way in expected.items():
            row = next((r for r in rows if re.match(r"^[\s|]*" + re.escape(label) + r"(?!\w)", r)),
                       None)
            assert row is not None, f"md={md}: Zeile {label} fehlt:\n" + "\n".join(rows)
            if md:
                cells = _cells_md(row)
                assert cells[1] == way, f"md={md}: {label}: {row!r}"
            else:
                rest = row.strip()[len(label):].split()
                assert rest and rest[0] == way, f"md={md}: {label}: {row!r}"


# --- AC-12 --------------------------------------------------------------------

def _intake_sources():
    return [pytest.param(p, id=f"{p.parent.name}/{p.name}")
            for p in (COMMANDS / "00-intake.md", SKILLS / "00-intake" / "SKILL.md")]


@pytest.mark.parametrize("path", _intake_sources())
def test_intake_nennt_direkt_kriterien_und_upgrade(path):
    """AC-12.
    GIVEN Befehlstext /00-intake und Skill
    WHEN  geprüft
    THEN  genau drei Start-Blöcke (direct, feature, feature-fast), Direkt-Kriterien (alle
          Risikofragen Nein, höchstens eine Code-Datei oder nur Doku/Konfiguration, etwa
          30 Zeilen, nichts in core/hooks/), Hinweis auf `workflow.py upgrade`, Vorschlagszeile
          `→ **Direkt** — <Grund>`, Leitplanken-Satz für Direkt.
    """
    text = path.read_text(encoding="utf-8")

    types = re.findall(r"(?:workflow\.py|\$WF) start \[name\] --type (\S+)", text)
    assert sorted(types) == ["direct", "feature", "feature-fast"], types

    assert "workflow.py upgrade" in text or "$WF upgrade" in text, (
        "Hinweis auf workflow.py upgrade fehlt")
    assert re.search(r"→ \*\*Direkt\*\* — \S", text), (
        "Vorschlagszeile '→ **Direkt** — <Grund>' fehlt")

    direkt = "\n".join(l for l in text.splitlines() if "Direkt" in l)
    for needle in ("Nein", "Code-Datei", "Doku", "Konfiguration", "core/hooks/"):
        assert needle in direkt, f"Direkt-Kriterium {needle!r} fehlt in den Direkt-Zeilen"
    assert re.search(r"\b30 Zeilen\b", direkt), "Grenze '30 Zeilen' fehlt in den Direkt-Zeilen"

    guard = [l for l in text.splitlines() if "Direkt" in l and "Stop-Lock" in l]
    assert guard, "Leitplanken-Satz für Direkt fehlt"
    for needle in ("Rebase-Gate", "Secrets Guard", "Testlauf-Stempel", "Stop-Lock"):
        assert needle in guard[0], f"Leitplanke {needle!r} fehlt: {guard[0]!r}"


# --- Gegenprüfung (BROKEN): F001-F004 ------------------------------------------

def _lines(n: int, prefix: str = "x") -> str:
    return "".join(f"{prefix}{i} = {i}\n" for i in range(n))


def _direct_repo(tmp_path: Path) -> Path:
    """Echtes Git-Projekt mit `workflow.py start x --type direct` (Phase 6)."""
    proj = _repo(tmp_path, branch=TICKET)
    r = _workflow_cli(proj, "start", WF, "--type", "direct")
    assert r.returncode == 0, _out(r)
    assert _state(proj).get("current_phase") == "phase6_implement"
    return proj


def test_f001_grenze_zaehlt_neue_nicht_vorgemerkte_dateien(tmp_path):
    """F001.
    GIVEN Direkt-Workflow in echtem Git, neue Datei big.py mit 100 Zeilen ohne `git add`
    WHEN  `workflow.py phase phase8_complete`
    THEN  Exit 1 mit Grenz-Meldung; eine neue Testdatei mit 100 Zeilen zählt nicht.
    """
    proj = _direct_repo(tmp_path)
    (proj / "tests").mkdir()
    (proj / "tests" / "test_big.py").write_text(_lines(100))
    (proj / "small.py").write_text(_lines(5))
    r = _workflow_cli(proj, "phase", "phase8_complete", active=WF)
    assert r.returncode == 0, f"Neue Testdatei darf nicht zählen:\n{_out(r)}"

    proj = _direct_repo(tmp_path / "b")
    (proj / "big.py").write_text(_lines(100))
    r = _workflow_cli(proj, "phase", "phase8_complete", active=WF)
    assert r.returncode == 1, f"Neue, nicht vorgemerkte Datei nicht gezählt:\n{_out(r)}"
    assert "workflow.py upgrade" in _out(r), _out(r)
    assert _state(proj).get("current_phase") == "phase6_implement"


def test_f001_upgrade_aus_phase8_abgelehnt(tmp_path):
    """F001 (Teil 2).
    GIVEN Direkt-Workflow in phase8_complete
    WHEN  `workflow.py upgrade`
    THEN  Exit 1, Zustand byte-gleich (kein Rückfall nach phase3_spec).
    """
    proj = _repo(tmp_path)
    _write_state(proj, _direct_state(current_phase="phase8_complete"))
    before = _state_path(proj).read_bytes()
    r = _workflow_cli(proj, "upgrade", active=WF)
    assert r.returncode == 1, _out(r)
    assert _state_path(proj).read_bytes() == before


def test_f002_endstate_direkt_phase6_laeuft(tmp_path):
    """F002.
    GIVEN Direkt-Workflow in phase6_implement
    WHEN  `workflow.py endstate`
    THEN  ENDSTATE=waiting, kein ❗ und kein Befehl für den PO.
    """
    proj = _repo(tmp_path)
    _write_state(proj, _direct_state())
    r = _workflow_cli(proj, "endstate", active=WF)
    assert r.returncode == 0, _out(r)
    assert "ENDSTATE=waiting" in r.stdout, r.stdout
    footer = next(l for l in r.stdout.splitlines() if l.startswith("FOOTER="))
    assert "❗" not in footer and "workflow.py" not in footer, footer
    assert "qa_gate" not in footer, footer


def test_f002_herdr_report_direkt_phase6_laeuft(tmp_path, monkeypatch):
    """F002 (Seitenleiste).
    GIVEN Direkt-Workflow in phase6_implement
    WHEN  herdr_bridge.build_report
    THEN  state 'läuft', next nicht 'approved'.
    """
    _load_workflow(tmp_path, monkeypatch)
    monkeypatch.delitem(sys.modules, "workflow", raising=False)
    monkeypatch.delitem(sys.modules, "herdr_bridge", raising=False)
    import herdr_bridge
    rep = herdr_bridge.build_report(_direct_state())
    assert rep is not None
    assert rep["tokens"]["state"] == "läuft", rep
    assert rep["tokens"]["next"] != "approved", rep


def test_f003_markdown_zaehlt_nicht_zur_grenze(tmp_path):
    """F003.
    GIVEN Direkt-Workflow; 50 Zeilen in CHANGELOG.md (neu, getrackt geändert per README.md)
          und 10 Zeilen in app.py
    WHEN  `workflow.py phase phase8_complete`
    THEN  erlaubt; 31 Zeilen in app.py werden abgelehnt.
    """
    proj = _direct_repo(tmp_path)
    (proj / "CHANGELOG.md").write_text(_lines(50, "- "))
    (proj / "README.md").write_text("x\n" + _lines(50, "- "))
    (proj / "app.py").write_text("VALUE = 1\n" + _lines(10))
    r = _workflow_cli(proj, "phase", "phase8_complete", active=WF)
    assert r.returncode == 0, f"Markdown zählt zur Grenze:\n{_out(r)}"

    proj = _direct_repo(tmp_path / "b")
    (proj / "app.py").write_text("VALUE = 1\n" + _lines(31))
    r = _workflow_cli(proj, "phase", "phase8_complete", active=WF)
    assert r.returncode == 1, f"31 Zeilen app.py nicht abgelehnt:\n{_out(r)}"
    assert re.search(r"\b31\b", _out(r)), _out(r)


def test_f004_token_report_weg_aus_worktree(tmp_path, monkeypatch, capsys):
    """F004.
    GIVEN Aufruf aus einem Git-Worktree ohne .claude/workflows; Hauptrepo hat den Ordner
    WHEN  token_report.main ohne --workflows
    THEN  Weg-Spalte aus dem Hauptrepo (Direkt); fehlt auch dort der Ordner -> Hinweis auf stderr.
    """
    tr = _load_token_report()
    transcripts = tmp_path / "transcripts"
    _transcript(transcripts / "S1.jsonl", "S1", "m1", 11, 400)
    main_repo = _repo(tmp_path, name="main")
    wt = tmp_path / "wt"
    _git(["worktree", "add", "-q", str(wt), "-b", "wt-branch"], main_repo)
    assert not (wt / ".claude" / "workflows").exists()
    shutil.rmtree(main_repo / ".claude")  # erst: auch im Hauptrepo kein Ordner
    monkeypatch.chdir(wt)
    monkeypatch.delenv("GIT_DIR", raising=False)

    rc = tr.main([str(transcripts)])
    err = capsys.readouterr().err
    assert rc == 0
    assert "workflows" in err, f"Kein Hinweis bei fehlendem Ordner: {err!r}"

    (main_repo / ".claude" / "workflows").mkdir(parents=True)
    (main_repo / ".claude" / "workflows" / "klein.json").write_text(json.dumps(
        {"name": "klein", "workflow_type": "direct", "issue_number": "11"}))
    rc = tr.main([str(transcripts)])
    out = capsys.readouterr().out
    assert rc == 0
    row = next(r for r in _report_rows(out) if r.strip().startswith("#11"))
    assert row.strip()[len("#11"):].split()[0] == "Direkt", row


# --- Nachprüfung: F005/F006 -----------------------------------------------------

def _repo_claude_not_ignored(tmp_path: Path) -> Path:
    """Wie _repo, aber `.claude/` ist NICHT in .gitignore (Basis neu gesetzt)."""
    proj = _repo(tmp_path, branch=TICKET)
    (proj / ".gitignore").write_text("_home/\n_bin/\n")
    _git(["commit", "-q", "-am", "gitignore ohne .claude"], proj)
    _git(["update-ref", "refs/remotes/origin/main", _git(["rev-parse", "HEAD"], proj)], proj)
    return proj


def test_f005_werkzeugdateien_unter_claude_zaehlen_nicht(tmp_path):
    """F005 (a).
    GIVEN Direkt-Workflow, `.claude/` nicht ignoriert (Workflow-Zustand ungetrackt)
    WHEN  app.py +1 Zeile, `workflow.py phase phase8_complete`
    THEN  Exit 0.
    """
    proj = _repo_claude_not_ignored(tmp_path)
    r = _workflow_cli(proj, "start", WF, "--type", "direct", "--issue", "781")
    assert r.returncode == 0, _out(r)
    with (proj / "app.py").open("a") as fh:
        fh.write("B = 2\n")
    r = _workflow_cli(proj, "phase", "phase8_complete", active=WF)
    assert r.returncode == 0, f".claude/ zählt zur Grenze:\n{_out(r)}"


def test_f005_test_run_output_in_docs_artifacts_zaehlt_nicht(tmp_path):
    """F005 (a).
    GIVEN Direkt-Workflow; docs/artifacts/x/test-run-output.txt mit 60 Zeilen (ungetrackt)
    WHEN  app.py +1 Zeile, phase8_complete
    THEN  Exit 0.
    """
    proj = _direct_repo(tmp_path)
    art = proj / "docs" / "artifacts" / WF
    art.mkdir(parents=True)
    (art / "test-run-output.txt").write_text(_lines(60, "line"))
    with (proj / "app.py").open("a") as fh:
        fh.write("B = 2\n")
    r = _workflow_cli(proj, "phase", "phase8_complete", active=WF)
    assert r.returncode == 0, f"docs/artifacts/ zählt zur Grenze:\n{_out(r)}"


def test_f005_altbestand_vor_start_zaehlt_nicht(tmp_path):
    """F005 (b).
    GIVEN ungetrackte old_scratch.py mit 40 Zeilen VOR `start --type direct`
    WHEN  app.py +1 Zeile, phase8_complete
    THEN  Exit 0; Liste beim Start im Zustand vermerkt.
    """
    proj = _repo(tmp_path, branch=TICKET)
    (proj / "old_scratch.py").write_text(_lines(40))
    r = _workflow_cli(proj, "start", WF, "--type", "direct")
    assert r.returncode == 0, _out(r)
    assert "old_scratch.py" in _state(proj).get("direct_untracked_at_start", []), _state(proj)
    with (proj / "app.py").open("a") as fh:
        fh.write("B = 2\n")
    r = _workflow_cli(proj, "phase", "phase8_complete", active=WF)
    assert r.returncode == 0, f"Altbestand zählt zur Grenze:\n{_out(r)}"


def test_f006_markdown_endung_gross_zaehlt_nicht(tmp_path):
    """F006.
    GIVEN Direkt-Workflow; NOTES.MD mit 100 Zeilen (ungetrackt)
    WHEN  phase8_complete
    THEN  Exit 0.
    """
    proj = _direct_repo(tmp_path)
    (proj / "NOTES.MD").write_text(_lines(100, "- "))
    r = _workflow_cli(proj, "phase", "phase8_complete", active=WF)
    assert r.returncode == 0, f"NOTES.MD zählt zur Grenze:\n{_out(r)}"


# --- Nachprüfung: F007 ------------------------------------------------------------

def _altbestand_repo(tmp_path: Path) -> Path:
    """old.py mit 5 Zeilen ungetrackt VOR `start --type direct --issue 781`."""
    proj = _repo(tmp_path, branch=TICKET)
    (proj / "old.py").write_text(_lines(5))
    r = _workflow_cli(proj, "start", WF, "--type", "direct", "--issue", "781")
    assert r.returncode == 0, _out(r)
    return proj


def test_f007_zuwachs_ungetrackter_altbestand_zaehlt(tmp_path):
    """F007.
    GIVEN old.py (5 Zeilen) beim Start ungetrackt
    WHEN  old.py um 200 Zeilen verlängert, phase8_complete
    THEN  Exit 1 (Zuwachs zählt zur Grenze).
    """
    proj = _altbestand_repo(tmp_path)
    with (proj / "old.py").open("a") as fh:
        fh.write(_lines(200, "y"))
    r = _workflow_cli(proj, "phase", "phase8_complete", active=WF)
    assert r.returncode == 1, f"Zuwachs am Altbestand zählt nicht:\n{_out(r)}"


def test_f007_zuwachs_altbestand_nach_commit_zaehlt(tmp_path):
    """F007.
    GIVEN old.py (5 Zeilen) beim Start ungetrackt
    WHEN  old.py um 200 Zeilen verlängert, `git add old.py && git commit`, phase8_complete
    THEN  Exit 1.
    """
    proj = _altbestand_repo(tmp_path)
    with (proj / "old.py").open("a") as fh:
        fh.write(_lines(200, "y"))
    _git(["add", "old.py"], proj)
    _git(["commit", "-q", "-m", "old"], proj)
    r = _workflow_cli(proj, "phase", "phase8_complete", active=WF)
    assert r.returncode == 1, f"Zuwachs am committeten Altbestand zählt nicht:\n{_out(r)}"


def test_f007_kleiner_zuwachs_altbestand_bleibt_unter_grenze(tmp_path):
    """F007.
    GIVEN old.py (5 Zeilen) beim Start ungetrackt
    WHEN  old.py um 5 Zeilen verlängert, phase8_complete
    THEN  Exit 0 (nur der Zuwachs zählt, nicht der Bestand).
    """
    proj = _altbestand_repo(tmp_path)
    with (proj / "old.py").open("a") as fh:
        fh.write(_lines(5, "y"))
    r = _workflow_cli(proj, "phase", "phase8_complete", active=WF)
    assert r.returncode == 0, f"Altbestand zählt ganz:\n{_out(r)}"
