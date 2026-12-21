"""#1015: Ausgeliefert vor Phase 8 meldet kein dauerhaftes „Läuft noch“.

Ist `ship_status: done`, der Workflow aber noch nicht in Phase 8, meldete die
Fusszeile im Auto-Modus ⏳ „Läuft noch … ich melde mich“, obwohl keine Sitzung mehr
arbeitet. Jetzt: ❗-Zeile mit dem naechsten Befehl und dem Hinweis
„ausgeliefert, der Workflow ist aber noch nicht abgeschlossen“. Ein neuer
`waiting`-Vermerk hat weiter Vorrang.

#1072: Im Auto-Modus ist es statt ❗ die ⏳-Zeile „Claude schließt #N ab …“; der
Befehl steht nicht mehr in der Zeile, sondern als `cmd` im Token `next` (Dirigent).

Echter Ablauf ueber die Befehlszeile, Autonomie `auto` per `openspec.yaml`;
Fake-`gh` endet immer mit Exit 1 (kein Netz). Nur erfundene Namen und Pfade unter tmp_path.
"""

import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"

ISSUE = "10150"
WF = f"fix-{ISSUE}-endstand"
HINT = "ausgeliefert, der Workflow ist aber noch nicht abgeschlossen"
RUNNING = "Läuft noch"
CLOSING = (f"⏳ Läuft noch: Claude schließt #{ISSUE} ab (ausgeliefert, aber noch nicht "
           "abgeschlossen). Du musst nichts tun, ich melde mich.")

GH_STUB = "#!/bin/bash\nexit 1\n"

SIDEBAR_PY = f"""
import json, sys
sys.path.insert(0, {str(HOOKS_DIR)!r})
import herdr_bridge
data = json.loads(sys.stdin.read())
report = herdr_bridge.build_report(data)
print(json.dumps({{"state": report["tokens"]["state"] if report else None,
                  "next": report["tokens"]["next"] if report else None,
                  "waiting": herdr_bridge.STATE_TOKENS["waiting"],
                  "you": herdr_bridge.STATE_TOKENS["you"]}}))
"""


# --- Helpers ---------------------------------------------------------------

def _data(phase: str = "phase7_validate", **fields) -> dict:
    data = {"name": WF, "workflow_type": "bugfix", "current_phase": phase,
            "spec_approved": True, "green_approved": True,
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


def _run(env, proj, *args, stdin=None):
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args], input=stdin,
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


def _shipped(tmp_path, label, phase="phase7_validate"):
    proj, env = _case(tmp_path, label)
    _write_active(proj, _data(phase=phase))
    res = _run(env, proj, "ship-status", "done")
    assert res.returncode == 0, res.stderr
    state = _state(proj)
    assert state["ship_status"] == "done" and state["current_phase"] == phase, state
    return proj, env


def _sidebar(env, proj) -> dict:
    res = subprocess.run([sys.executable, "-c", SIDEBAR_PY], input=json.dumps(_state(proj)),
                         capture_output=True, text=True, env=env, cwd=str(proj), timeout=60)
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout.strip().splitlines()[-1])


# --- AC-1 ------------------------------------------------------------------

def test_ac1_phase7_shipped_names_validate(tmp_path):
    proj, env = _shipped(tmp_path, "ac1")
    kind, footer = _endstate(env, proj)
    assert kind == "waiting", footer
    assert footer == CLOSING, footer
    assert _sidebar(env, proj)["next"] == f"/60-validate #{ISSUE}"


# --- AC-2 ------------------------------------------------------------------

def test_ac2_earlier_phase_names_its_next_step(tmp_path):
    proj, env = _shipped(tmp_path, "ac2", phase="phase6_implement")
    kind, footer = _endstate(env, proj)
    assert kind == "waiting", footer
    assert footer == CLOSING, footer
    assert _sidebar(env, proj)["next"] == f"/50-implement #{ISSUE}"


# --- AC-3 ------------------------------------------------------------------

def test_ac3_new_waiting_note_wins(tmp_path):
    proj, env = _shipped(tmp_path, "ac3")
    note = "Warten auf die Prüfung"
    res = _run(env, proj, "waiting", note)
    assert res.returncode == 0, res.stderr
    kind, footer = _endstate(env, proj)
    assert kind == "waiting", footer
    assert RUNNING in footer and note in footer, footer


# --- AC-4 ------------------------------------------------------------------

def test_ac4_without_ship_or_running_unchanged(tmp_path):
    for status in (None, "running"):
        proj, env = _case(tmp_path, f"ac4-{status}")
        _write_active(proj, _data())
        if status:
            assert _run(env, proj, "ship-status", status).returncode == 0
        kind, footer = _endstate(env, proj)
        assert kind == "waiting", (status, footer)
        assert RUNNING in footer, (status, footer)
        assert HINT not in footer and footer != CLOSING, (status, footer)


# --- AC-5 ------------------------------------------------------------------

def test_ac5_phase_reset_drops_shipped(tmp_path):
    proj, env = _shipped(tmp_path, "ac5")
    res = _run(env, proj, "phase", "phase6_implement")
    assert res.returncode == 0, res.stdout + res.stderr
    state = _state(proj)
    assert state["current_phase"] == "phase6_implement", state
    assert "ship_status" not in state, state
    kind, footer = _endstate(env, proj)
    assert HINT not in footer and footer != CLOSING, footer
    assert kind == "waiting" and RUNNING in footer, footer


# --- AC-6 ------------------------------------------------------------------

def test_ac6_sidebar_and_plan_say_closing(tmp_path):
    proj, env = _shipped(tmp_path, "ac6")
    side = _sidebar(env, proj)
    assert side["state"] == side["waiting"], side
    assert side["next"] == f"/60-validate #{ISSUE}", side
    res = _run(env, proj, "plan")
    assert res.returncode == 0, res.stderr
    tail = res.stdout.strip().splitlines()[-3:]
    assert not any(ln.startswith("❗") for ln in tail), res.stdout
    assert res.stdout.strip().splitlines()[-1] == CLOSING, res.stdout


# --- #1038: keine Eskalation nach der Auslieferung --------------------------

ESCALATION = "Leitstand/PO-Entscheidung nach drittem BROKEN"  # #1081: Grenze drei BROKEN
THRICE_BROKEN = [{"verdict": "VERIFIED"}, {"verdict": "BROKEN"}, {"verdict": "BROKEN"},
                 {"verdict": "BROKEN"}]


def _broken(tmp_path, label, phase="phase7_validate", ship="done"):
    proj, env = _case(tmp_path, label)
    fields = {"ship_status": ship} if ship else {}
    _write_active(proj, _data(phase=phase, adversary_results=THRICE_BROKEN, **fields))
    return proj, env


def test_1038_shipped_phase7_has_no_escalation(tmp_path):
    proj, env = _broken(tmp_path, "esc7")
    kind, footer = _endstate(env, proj)
    assert footer == CLOSING, footer
    assert ESCALATION not in footer, footer
    res = _run(env, proj, "plan")
    assert res.returncode == 0, res.stderr
    assert res.stdout.strip().splitlines()[-1] == CLOSING, res.stdout
    assert ESCALATION not in res.stdout, res.stdout


@pytest.mark.parametrize("phase", ["phase6_implement", "phase6b_adversary"])
def test_1038_shipped_earlier_phases_have_no_escalation(tmp_path, phase):
    proj, env = _broken(tmp_path, f"esc-{phase}", phase=phase)
    kind, footer = _endstate(env, proj)
    assert ESCALATION not in footer, footer
    assert kind == "waiting" and footer == CLOSING, footer


@pytest.mark.parametrize("ship", [None, "open", "running", "failed", "skipped"])
def test_1038_escalation_unchanged_before_ship(tmp_path, ship):
    proj, env = _broken(tmp_path, f"esc-before-{ship}", phase="phase6_implement", ship=ship)
    kind, footer = _endstate(env, proj)
    if ship is None:
        assert kind == "you" and ESCALATION in footer, footer
    assert HINT not in footer and footer != CLOSING, footer
    res = _run(env, proj, "plan")
    assert ESCALATION in res.stdout, res.stdout


def test_1038_phase_reset_restores_escalation(tmp_path):
    proj, env = _broken(tmp_path, "esc-reset")
    res = _run(env, proj, "phase", "phase6_implement")
    assert res.returncode == 0, res.stdout + res.stderr
    kind, footer = _endstate(env, proj)
    assert ESCALATION in footer, footer
