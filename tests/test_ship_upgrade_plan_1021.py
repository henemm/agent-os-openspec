"""#1021: Auslieferungsstand nach `upgrade`, Plan-Zeile vor Phase 8, Fusszeilen-Rueckfall.

- AC-1/AC-2: `upgrade` (Direkt-Weg -> Fast Track) entfernt `ship_status`/`ship_at`/
  `ship_note` wie der Phasen-Ruecksprung; danach meldet die Fusszeile nicht mehr
  „ausgeliefert“ und der Plan zeigt «Ausliefern» wieder offen.
- AC-3: `ship_status: done` vor Phase 8 zeigt im Plan `✔ Ausliefern`.
- AC-4: Rueckfall in `_end_state_shipped` (Direkt-Weg mit Issue-Nummer) nennt
  `/00-intake #N`; seit #1072 im Auto-Modus als ⏳ „Claude schließt #N ab …“, der
  Befehl steht im `cmd` (nicht mehr in der Zeile).

Echter Ablauf ueber die Befehlszeile nach Vorbild tests/test_ship_endstate_1015.py;
Fake-`gh` endet immer mit Exit 1 (kein Netz). Nur erfundene Namen und Pfade unter tmp_path.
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

ISSUE = "10210"
WF = f"fix-{ISSUE}-hochstufen"
HINT = "ausgeliefert, der Workflow ist aber noch nicht abgeschlossen"
SHIP_FIELDS = ("ship_status", "ship_at", "ship_note")

GH_STUB = "#!/bin/bash\nexit 1\n"


# --- Helpers ---------------------------------------------------------------

def _data(phase: str = "phase6_implement", wf_type: str = "direct", **fields) -> dict:
    data = {"name": WF, "workflow_type": wf_type, "current_phase": phase,
            "phase_transitions": [], "phase_log": []}
    data.update(fields)
    return data


def _case(tmp_path: Path, label: str):
    root = tmp_path / label
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_archive").mkdir(parents=True)
    (proj / "_home").mkdir()
    (proj / "openspec.yaml").write_text("autonomy:\n  mode: auto\n")
    bindir = root / "bin"
    bindir.mkdir()
    stub = bindir / "gh"
    stub.write_text(GH_STUB)
    stub.chmod(stub.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "GH_", "CLAUDE_"))}
    env.update({
        "CLAUDE_PROJECT_DIR": str(proj),
        "HOME": str(proj / "_home"),
        "PATH": f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}",
        "OPENSPEC_ISSUE_CLAIM": "0",
    })
    return proj, env


def _state_path(proj: Path) -> Path:
    return proj / ".claude" / "workflows" / f"{WF}.json"


def _write_active(proj: Path, data: dict) -> None:
    _state_path(proj).write_text(json.dumps(data))
    (proj / ".claude" / "active_workflow").write_text(WF)


def _state(proj: Path) -> dict:
    return json.loads(_state_path(proj).read_text())


def _run(env, proj, *args):
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args],
                          capture_output=True, text=True, env=env, cwd=str(proj), timeout=60)


def _kv(stdout: str, key: str) -> "str | None":
    for line in stdout.splitlines():
        if line.startswith(key + "="):
            return line[len(key) + 1:]
    return None


def _endstate(env, proj) -> "tuple[str | None, str]":
    res = _run(env, proj, "endstate")
    assert res.returncode == 0, res.stderr
    return _kv(res.stdout, "ENDSTATE"), _kv(res.stdout, "FOOTER") or ""


def _plan_ship_lines(env, proj) -> list:
    res = _run(env, proj, "plan")
    assert res.returncode == 0, res.stdout + res.stderr
    return [ln.strip() for ln in res.stdout.splitlines() if "Ausliefern" in ln
            and ln.strip()[:1] in ("✔", "○", "▶", "✘")]


def _shipped_direct(tmp_path, label):
    proj, env = _case(tmp_path, label)
    _write_active(proj, _data())
    res = _run(env, proj, "ship-status", "done", "--note", "PR 4711")
    assert res.returncode == 0, res.stdout + res.stderr
    state = _state(proj)
    assert state["ship_status"] == "done" and state.get("ship_at"), state
    assert state.get("ship_note"), state
    return proj, env


def _upgraded(tmp_path, label):
    proj, env = _shipped_direct(tmp_path, label)
    res = _run(env, proj, "upgrade")
    assert res.returncode == 0, res.stdout + res.stderr
    state = _state(proj)
    assert state["workflow_type"] == "feature-fast", state
    assert state["current_phase"] == "phase3_spec", state
    return proj, env


# --- AC-1 ------------------------------------------------------------------

def test_ac1_upgrade_drops_ship_fields(tmp_path):
    proj, _env = _upgraded(tmp_path, "ac1")
    state = _state(proj)
    left = [f for f in SHIP_FIELDS if f in state]
    assert not left, f"upgrade liess Auslieferungsfelder stehen: {left} in {state}"


# --- AC-2 ------------------------------------------------------------------

def test_ac2_upgrade_footer_and_plan_not_shipped(tmp_path):
    proj, env = _upgraded(tmp_path, "ac2")
    _kind, footer = _endstate(env, proj)
    assert "ausgeliefert" not in footer, footer
    assert HINT not in footer, footer
    assert "Claude schließt" not in footer, footer
    lines = _plan_ship_lines(env, proj)
    assert lines, "Plan ohne Zeile «Ausliefern»"
    assert not any(ln.startswith("✔") for ln in lines), lines
    assert any(ln.startswith("○") for ln in lines), lines


# --- AC-3 ------------------------------------------------------------------

def test_ac3_plan_shows_done_ship_before_phase8(tmp_path):
    proj, env = _case(tmp_path, "ac3-done")
    _write_active(proj, _data(phase="phase7_validate", wf_type="bugfix",
                              spec_approved=True, green_approved=True))
    assert _run(env, proj, "ship-status", "done").returncode == 0
    lines = _plan_ship_lines(env, proj)
    assert "✔ Ausliefern" in lines, lines


def test_ac3_plan_without_or_other_ship_stays_open(tmp_path):
    for status in (None, "running", "failed"):
        proj, env = _case(tmp_path, f"ac3-{status}")
        _write_active(proj, _data(phase="phase7_validate", wf_type="bugfix",
                                  spec_approved=True, green_approved=True))
        if status:
            assert _run(env, proj, "ship-status", status).returncode == 0
        lines = _plan_ship_lines(env, proj)
        assert "○ Ausliefern" in lines, (status, lines)
        assert "✔ Ausliefern" not in lines, (status, lines)


# --- AC-4 ------------------------------------------------------------------

def test_ac4_direct_shipped_footer_names_intake(tmp_path):
    proj, env = _shipped_direct(tmp_path, "ac4")
    kind, footer = _endstate(env, proj)
    assert kind == "waiting", footer
    assert footer == (f"⏳ Läuft noch: Claude schließt #{ISSUE} ab (ausgeliefert, aber noch "
                      "nicht abgeschlossen). Du musst nichts tun, ich melde mich."), footer
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    es = workflow.end_state(_state(proj), auto_mode=True)
    assert es["cmd"] == f"/00-intake #{ISSUE}", es
