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


# --- AC-2 ---------------------------------------------------------------------


# --- AC-3 ---------------------------------------------------------------------


# --- AC-4 ---------------------------------------------------------------------


# --- AC-5 ---------------------------------------------------------------------


# --- AC-6 ---------------------------------------------------------------------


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


# --- AC-9 ---------------------------------------------------------------------

def _gate(proj: Path, command: str):
    env = _base_env()
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
    return subprocess.run([sys.executable, str(HOOKS_DIR / "bash_gate.py")], input=payload,
                          capture_output=True, text=True, cwd=str(proj), env=env, timeout=60)


# --- AC-10 --------------------------------------------------------------------

def test_leitplanken_bleiben_fuer_direkt(tmp_path):
    """AC-10.
    Ein aktiver Stop-Lock blockt Bash auch im Direkt-Weg. (Der Testlauf-Stempel-Block
    beim Commit ist mit #1712 entfernt.)
    """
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


# --- Nachprüfung: F007 ------------------------------------------------------------

def _altbestand_repo(tmp_path: Path) -> Path:
    """old.py mit 5 Zeilen ungetrackt VOR `start --type direct --issue 781`."""
    proj = _repo(tmp_path, branch=TICKET)
    (proj / "old.py").write_text(_lines(5))
    r = _workflow_cli(proj, "start", WF, "--type", "direct", "--issue", "781")
    assert r.returncode == 0, _out(r)
    return proj


