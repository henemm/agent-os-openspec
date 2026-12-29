"""Herdr-Plan: Deploy-Schritt, Skip-Log, agent_status (Issue #478).

#1383: der Plan-Pane beim Sitzungsstart (AC-6/AC-7) ist entfernt, seine Tests mit ihm.

Spec: docs/specs/feat-478-plan-deploy-sessionstart.md (AC-1 bis AC-9).

Vertraege, die diese Tests festlegen (zusaetzlich zur Spec):
- Schrittzeilen des Renderers exakt `▶ Deploy  (offen)` / `✔ Deploy` / `○ Deploy`
  (zwei Leerzeichen vor `(offen)`), direkt nach der Zeile `<✔|▶|○> 8 Fertig`.
- Letzte Renderer-Zeile in Phase 8 mit offenem Deploy: `❗ Du: /70-deploy #<N> — …`
  (seit #550 einer der drei Endzustaende statt `Nächster: /70-deploy #<N>`; ohne
  vollstaendige `deploy:`-Config kein Deploy-Schritt mehr, Endzustand `✅ Erledigt`).
- `workflow.deploy_configured() -> bool` (Config aus CLAUDE_PROJECT_DIR/config.yaml);
  eine Root-config.yaml nur mit `deploy:` gilt als App-Config (#372), die Test-Configs
  enthalten deshalb zusaetzlich `herdr:`.
- Auto-/clear (#467) ist mit #663 entfernt: weder Stop-Hook noch `herdr_bridge.py
  auto-clear` schreiben `.claude/herdr_auto_clear.log` oder rufen Herdr auf (AC-8/AC-9).
- Stub-Binary: `pane split` liefert `{"result":{"pane":{"pane_id":"pane-new"}}}`,
  `agent wait` liefert Herdr-0.9.5-Format mit nur `agent_status` (Status aus
  $STUB_STATUS, Default idle; seit #506 darf der Runner es nicht mehr aufrufen),
  `agent prompt` wird bei STUB_STATUS=blocked abgelehnt; `pane send-text <pane> /clear`
  + `pane send-keys <pane> enter` schreibt den SessionStart(clear)-Marker (#506).

Importfehler/fehlende Funktionen erscheinen als Test-FAIL: Module werden erst im
Testkoerper importiert, Hooks/CLI/Runner laufen als Subprozess.
"""

import json
import os
import stat
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
BRIDGE = HOOKS_DIR / "herdr_bridge.py"

PANE = "pane-478"
WF = "feat-478-plan-deploy-sessionstart"
DEPLOY_CFG = ("herdr:\n  enabled: true\n"
              "deploy:\n  command: \"echo deploy\"\n  verify: \"echo verify\"\n")
AUTO_ON = ("herdr:\n  auto_clear:\n    enabled: true\n    grace_s: 0\n"
           "    idle_timeout_s: 5\n    announce: true\n")

STUB_SCRIPT = r"""#!/bin/bash
{ for a in "$@"; do printf '%s\0' "$a"; done; printf '\n'; } >> "$STUB_LOG"
if [ "$1 $2" = "pane process-info" ]; then printf '{"result":{"process_info":{"foreground_processes":[{"pid":%s}]}}}\n' "${STUB_FG_PID:-${CLAUDE_PID:-0}}"; exit 0; fi  # #496 R2: eigene Session = Vordergrund
if [ "$1 $2" = "pane split" ]; then
  printf '%s\n' '{"result":{"pane":{"pane_id":"pane-new"}}}'
  exit 0
fi
if [ "$1 $2" = "agent wait" ]; then
  printf '{"id":"cli:agent:wait","result":{"agent":{"terminal_id":"t1","agent_status":"%s","pane_id":"P","workspace_id":"w1","tab_id":"t","focused":true}}}\n' "${STUB_STATUS:-idle}"
  exit 0
fi
if [ "$1 $2" = "agent prompt" ] && [ "${STUB_STATUS:-idle}" = blocked ]; then
  exit 1  # Herdr 0.9.5 lehnt bei `blocked` ab (agent_blocked, #506)
fi
if [ "$1 $2" = "pane send-text" ]; then printf '%s' "$4" > "$STUB_LOG.pending"; exit 0; fi
typed=""
if [ "$1 $2" = "pane send-keys" ] && [ -f "$STUB_LOG.pending" ]; then
  typed="$(cat "$STUB_LOG.pending")"; rm -f "$STUB_LOG.pending"
fi
if [ "$1 $2 $4" = "pane send-keys enter" ] && [ "$typed" = "/clear" ]; then  # #506: SessionStart(clear)-Marker wie der Hook
  python3 - "$CLAUDE_PROJECT_DIR/.claude/herdr_signals/$3.session.json" <<'EOF'
import json, os, sys, time
os.makedirs(os.path.dirname(sys.argv[1]), exist_ok=True)
with open(sys.argv[1] + ".tmp", "w") as fh:
    json.dump({"source": "clear", "at": time.time()}, fh)
os.replace(sys.argv[1] + ".tmp", sys.argv[1])
EOF
fi
exit 0
"""

POSITIVE = "✅ **`/clear` ist jetzt gefahrlos** — alles auf Platte gesichert."


# --- Helpers ---------------------------------------------------------------

def _make_stub(root: Path) -> Path:
    stub = root / "herdr-stub"
    stub.write_text(STUB_SCRIPT)
    stub.chmod(stub.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return stub


def _wf_data(name: str = WF, phase: str = "phase8_complete", wtype: str = "feature",
             **fields) -> dict:
    data = {"name": name, "workflow_type": wtype, "current_phase": phase,
            "phase_transitions": [], "phase_log": []}
    data.update(fields)
    return data


def _project(root: Path, config: "str | None", data: "dict | None") -> Path:
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / "_home").mkdir()
    if config is not None:
        (proj / "config.yaml").write_text(config)
    if data is not None:
        (proj / ".claude" / "workflows" / f"{data['name']}.json").write_text(json.dumps(data))
        (proj / ".claude" / "active_workflow").write_text(data["name"])
    return proj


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


def _case(tmp_path: Path, label: str, config: "str | None", data: "dict | None",
          herdr: bool = True, **env_extra):
    root = tmp_path / label
    root.mkdir()
    proj = _project(root, config, data)
    log = root / "stub.log"
    env = _env(proj, log, _make_stub(root), herdr=herdr, **env_extra)
    return proj, log, env


def _run(argv, env, cwd, stdin=None, timeout: float = 30):
    return subprocess.run(argv, capture_output=True, text=True, env=env, cwd=str(cwd),
                          input=stdin, timeout=timeout)


def _calls(log: Path) -> list:
    if not log.exists():
        return []
    out = []
    for line in log.read_bytes().decode("utf-8", "replace").split("\n"):
        if line:
            out.append(line.split("\0")[:-1] if line.endswith("\0") else line.split("\0"))
    return out


def _render(*args, **kwargs) -> str:
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    return workflow.render_plan(*args, **kwargs)


def _step_lines(text: str) -> list:
    return [ln for ln in text.splitlines() if ln[:1] in ("✔", "▶", "○")]


# --- AC-1 -------------------------------------------------------------------


# --- AC-2 -------------------------------------------------------------------


# --- AC-3 -------------------------------------------------------------------


# --- AC-4 -------------------------------------------------------------------


# --- AC-5 -------------------------------------------------------------------


# --- AC-8 -------------------------------------------------------------------

def _hook_message(*blocks: str, du: str = "") -> str:
    parts = ["Phase abgeschlossen.", *blocks]
    if du:
        parts.append(du)
    parts.append("⚙ /40-tdd-red · agent-os-openspec 3.43.1")
    return "\n\n".join(parts)


def _skip_log(proj: Path) -> str:
    path = proj / ".claude" / "herdr_auto_clear.log"
    return path.read_text() if path.exists() else ""


# --- AC-9 -------------------------------------------------------------------

def test_removed_runner_ignores_everything(tmp_path):
    """#663 ersetzt test_runner_ignores_herdr_agent_status: der Runner ist geloescht.
    `herdr_bridge.py auto-clear` endet still mit Exit 0, egal welchen Status Herdr
    meldet; kein `agent wait`/`agent prompt`, kein Tippen, kein Log."""
    cmd = "/50-implement #478"
    at = datetime.now().isoformat()
    data = _wf_data(phase="phase6_implement",
                    auto_clear_boundary={"phase": "phase6_implement", "command": cmd,
                                         "at": at})
    for status in ("idle", "blocked"):
        proj, log, env = _case(tmp_path, status, AUTO_ON, data, STUB_STATUS=status,
                               OPENSPEC_HERDR_AUTO_CLEAR="1")
        argv = [sys.executable, str(BRIDGE), "auto-clear", "--pane", PANE, "--workflow", WF,
                "--phase", "phase6_implement", "--command", cmd, "--grace", "0",
                "--settle", "0", "--idle-timeout", "5", "--announce", "0",
                "--boundary-at", at]
        res = _run(argv, env, proj)
        assert (res.returncode, res.stdout, res.stderr) == (0, "", ""), (status, res)
        time.sleep(0.5)
        assert _calls(log) == [], (status, _calls(log))
        assert _skip_log(proj) == "", (status, _skip_log(proj))
        assert not (proj / ".claude" / "herdr_signals").exists(), status
