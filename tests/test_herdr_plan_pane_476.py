"""Herdr Plan-Pane (Issue #476) — Renderer und `plan`-CLI.

Spec: docs/specs/feat-476-herdr-plan-pane.md (AC-1 bis AC-14).

Das verzweigende Stub-Binary (bash) protokolliert jeden Aufruf NUL-getrennt in
STUB_LOG und verzweigt nach Unterbefehl:
- `pane get`: Exit ${STUB_GET_EXIT:-0}.
- `pane split`: Exit ${STUB_SPLIT_EXIT:-0}; stdout ${STUB_SPLIT_OUT}, Default
  `{"result":{"pane":{"pane_id":"pane-new"}}}`.
- alles andere (`pane rename`, `pane run`, `pane report-metadata` ...): Exit 0.

Vertraege, die diese Tests festlegen (die Spec nennt sie nicht exakt):
- Zeilenformat des Renderers: Schrittzeilen exakt `<✔|▶|○> <Nr> <Label>`, der
  laufende Schritt mit Suffix `  (läuft)` (zwei Leerzeichen); Labels laut
  Schrittliste der Spec (Kontext, Analyse, Spec, Freigabe, TDD-RED, Implement,
  Adversary, Validierung, Fertig). Kopfzeile `Workflow #<N>`, zweite Zeile der Name.
- `render_plan(data, archived=False, width=None) -> str` (pure); `data=None`
  -> `Kein aktiver Workflow`.
- #1383: Plan-Pane-Runner, `plan --watch`/`--open` und die Pane-Schalter sind
  entfernt; geprueft bleiben Renderer und die einmalige `plan`-Ausgabe.

Importfehler/fehlende Funktionen erscheinen als Test-FAIL: Module werden erst im
Testkoerper importiert, Runner und CLI laufen als Subprozess.
"""

import json
import os
import stat
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
BRIDGE = HOOKS_DIR / "herdr_bridge.py"

PANE = "pane-476"
WF = "feat-476-herdr-plan-pane"

STUB_SCRIPT = r"""#!/bin/bash
{ for a in "$@"; do printf '%s\0' "$a"; done; printf '\n'; } >> "$STUB_LOG"
if [ "$1 $2" = "pane process-info" ]; then printf '{"result":{"process_info":{"foreground_processes":[{"pid":%s}]}}}\n' "${STUB_FG_PID:-${CLAUDE_PID:-0}}"; exit 0; fi  # #496 R2: eigene Session = Vordergrund
if [ "$1 $2" = "pane get" ]; then exit "${STUB_GET_EXIT:-0}"; fi
if [ "$1 $2" = "pane list" ] && [ -n "$STUB_LIST_OUT" ]; then printf '%s\n' "$STUB_LIST_OUT"; exit 0; fi
if [ "$1 $2" = "pane split" ]; then
  if [ -n "$STUB_SPLIT_OUT" ]; then
    printf '%s\n' "$STUB_SPLIT_OUT"
  else
    printf '%s\n' '{"result":{"pane":{"pane_id":"pane-new"}}}'
  fi
  exit "${STUB_SPLIT_EXIT:-0}"
fi
exit 0
"""


# --- Helpers ---------------------------------------------------------------

def _make_stub(root: Path) -> Path:
    stub = root / "herdr-stub"
    stub.write_text(STUB_SCRIPT)
    stub.chmod(stub.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return stub


def _project(root: Path, config: "str | None" = None) -> Path:
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / "_home").mkdir()
    if config is not None:
        (proj / "config.yaml").write_text(config)
    return proj


def _wf_data(name: str = WF, phase: str = "phase5_tdd_red",
             wtype: str = "feature", **fields) -> dict:
    data = {"name": name, "workflow_type": wtype, "current_phase": phase,
            "phase_transitions": [], "phase_log": []}
    data.update(fields)
    return data


def _write_wf(proj: Path, data: dict, active: bool = True) -> Path:
    wf = proj / ".claude" / "workflows" / f"{data['name']}.json"
    wf.write_text(json.dumps(data))
    if active:
        (proj / ".claude" / "active_workflow").write_text(data["name"])
    return wf


def _env(proj: Path, log: Path, stub, *, herdr: bool = True, **extra) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "STUB_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    if herdr:
        env.update({"HERDR_ENV": "1", "HERDR_PANE_ID": PANE,
                    "HERDR_BIN_PATH": str(stub), "STUB_LOG": str(log),
                    "CLAUDE_PID": "4242"})  # #496 R2: Stub meldet sie als Vordergrund
    env.update(extra)
    return env


def _run(argv, env, cwd, timeout: float = 30):
    return subprocess.run(argv, capture_output=True, text=True, env=env,
                          cwd=str(cwd), timeout=timeout)


def _workflow(args, env, cwd, **kw):
    return _run([sys.executable, str(WORKFLOW_PY), *args], env, cwd, **kw)


def _case(tmp_path: Path, label: str, config: "str | None" = "herdr:\n  enabled: true\n",
          herdr: bool = True, **env_extra):
    root = tmp_path / label
    root.mkdir()
    proj = _project(root, config)
    log = root / "stub.log"
    env = _env(proj, log, _make_stub(root), herdr=herdr, **env_extra)
    return proj, log, env


def _render(*args, **kwargs) -> str:
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    return workflow.render_plan(*args, **kwargs)


def _step_lines(text: str) -> list:
    return [ln for ln in text.splitlines() if ln[:1] in ("✔", "▶", "○")]


# --- AC-1 -------------------------------------------------------------------

def test_render_full_workflow_marks_done_running_open():
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    data = _wf_data()
    out = workflow.render_plan(data)
    lines = out.splitlines()
    assert lines[0] == "Workflow #476", lines
    assert lines[1] == WF, lines
    assert _step_lines(out) == [
        "✔ 1 Kontext", "✔ 2 Analyse", "✔ 3 Spec", "✔ 4 Freigabe",
        "▶ 5 TDD-RED  (läuft)",
        "○ 6 Implement", "○ 6b Adversary", "○ 7 Validierung", "○ 8 Code fertig",
        "○ Ausliefern",  # #612: Auslieferung als eigener Schritt
    ]
    # #550: Schlusszeile ist der Endzustand (❗ mit Befehl) statt „Nächster: …“
    assert lines[-1] == workflow.end_state(data)["line"], lines
    assert lines[-1].startswith("❗ Du: " + workflow.expected_footer_command(data) + " — ")


# --- AC-2 -------------------------------------------------------------------

def test_render_fast_track_steps():
    data = _wf_data("fix-12-quick", "phase6_implement", "feature-fast")
    out = _render(data)
    assert _step_lines(out) == [
        "✔ 3 Spec", "✔ 4 Freigabe", "▶ 6 Implement  (läuft)",
        "○ 7 Validierung", "○ 8 Code fertig", "○ Ausliefern",
    ]
    for absent in ("Kontext", "Analyse", "TDD-RED", "Adversary"):
        assert absent not in out


# --- AC-3 -------------------------------------------------------------------

def test_render_fast_track_off_list_phase():
    data = _wf_data("fix-12-quick", "phase5_tdd_red", "feature-fast")
    out = _render(data)
    assert _step_lines(out) == [
        "✔ 3 Spec", "▶ 4 Freigabe  (läuft)",
        "○ 6 Implement", "○ 7 Validierung", "○ 8 Code fertig", "○ Ausliefern",
    ]


# --- AC-4 -------------------------------------------------------------------

def test_render_complete_and_archived():
    for data, kwargs in ((_wf_data(phase="phase8_complete"), {}),
                         (_wf_data(phase="phase5_tdd_red"), {"archived": True})):
        out = _render(data, **kwargs)
        steps = _step_lines(out)
        assert len(steps) == 9, steps
        assert all(s.startswith("✔") for s in steps), steps
        assert "▶" not in out
        assert out.splitlines()[-1].startswith("✅ Erledigt: "), out  # #550


# --- AC-5 -------------------------------------------------------------------

def test_render_no_workflow_and_width():
    assert _render(None).strip() == "Kein aktiver Workflow"
    out = _render(_wf_data(), width=12)
    assert out.strip()
    for line in out.splitlines():
        assert len(line) <= 12, repr(line)


# --- AC-6 -------------------------------------------------------------------

def test_cli_plan_prints_once(tmp_path):
    proj, log, env = _case(tmp_path, "with", herdr=False)
    _write_wf(proj, _wf_data())
    res = _workflow(["plan"], env, proj)
    assert res.returncode == 0, res.stderr
    assert "Workflow #476" in res.stdout, res.stdout
    assert "▶ 5 TDD-RED  (läuft)" in res.stdout, res.stdout

    proj2, log2, env2 = _case(tmp_path, "without", herdr=False)
    res = _workflow(["plan"], env2, proj2)
    assert res.returncode == 0, res.stderr
    assert "Kein aktiver Workflow" in res.stdout, res.stdout
