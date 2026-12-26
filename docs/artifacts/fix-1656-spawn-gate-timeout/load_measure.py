"""Misst agent_spawn_gate.py auf einem Kern neben N Endlosschleifen, in einem Wegwerf-Projekt."""
import json, re, subprocess, sys, tempfile, time
from pathlib import Path
ROOT, SCRATCH = Path(sys.argv[1]), sys.argv[2]
GATE, CLI = ROOT / "core/hooks/agent_spawn_gate.py", ROOT / "core/hooks/workflow.py"
CORE, WF = "3", "lastmessung"
LIMIT = next(h["timeout"] for e in json.loads((ROOT/"hooks/hooks.json").read_text())["hooks"]["PreToolUse"]
             for h in e["hooks"] if h["command"].endswith("/agent_spawn_gate.py"))
proj = Path(tempfile.mkdtemp(prefix="lastmessung-", dir=SCRATCH))
(proj / "_home").mkdir()
subprocess.run(["git", "init", "-q", str(proj)], check=True)
env = dict(PATH="/usr/local/bin:/usr/bin:/bin", HOME=str(proj / "_home"),
           CLAUDE_PROJECT_DIR=str(proj), OPENSPEC_ACTIVE_WORKFLOW=WF)
def cli(*a):
    r = subprocess.run([sys.executable, str(CLI), *a], cwd=proj, env=env, capture_output=True, text=True, timeout=60)
    if r.returncode: raise SystemExit(f"workflow.py {a}: Exit {r.returncode}\n{r.stdout}{r.stderr}")
    return r.stdout
cli("start", WF)
count = lambda: json.loads(next(proj.rglob(WF + ".json")).read_text()).get("agent_spawns", 0)  # nur lesend
payload = json.dumps({"session_id": "last", "hook_event_name": "PreToolUse", "tool_name": "Agent",
    "cwd": str(proj), "tool_input": {"subagent_type": "developer-agent", "prompt": "Beispiel", "description": "Last"}})
print(f"Hook: {GATE}\nWegwerf-Projekt: {proj}\nKern: {CORE} (taskset), Zeitgrenze laut hooks.json: {LIMIT} s")
print("Schleifen  Lauf  Laufzeit_s  Exit  gezaehlt  unter_5s_alt  unter_neuer_Grenze")
for n in (0, 8, 16, 24, 32, 48, 64):
    loops = [subprocess.Popen(["timeout", "120", "taskset", "-c", CORE, "sh", "-c", "while :; do :; done"])
             for _ in range(n)]
    try:
        time.sleep(0.5)
        for run in range(1, 4):
            before, t = count(), time.monotonic()
            try:
                rc = subprocess.run(["taskset", "-c", CORE, str(GATE)], input=payload, text=True,
                                    capture_output=True, env=env, cwd=proj, timeout=LIMIT).returncode
            except subprocess.TimeoutExpired:
                rc = "TIMEOUT"
            dt = time.monotonic() - t
            print(f"{n:9d}  {run:4d}  {dt:10.2f}  {rc!s:>7}  {'ja' if count() > before else 'nein':>5}  "
                  f"{'ja' if dt < 5 else 'NEIN':>12}  {'ja' if rc == 0 else 'NEIN':>18}", flush=True)
    finally:
        for p in loops: p.terminate()  # nur eigene PIDs; timeout reicht das Signal weiter
        for p in loops: p.wait()
