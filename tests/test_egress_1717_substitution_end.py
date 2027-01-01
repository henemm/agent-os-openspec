"""#1717: `2>/dev/null` endet an der Klammer der Befehlsersetzung; der Rest
gehoert zum Wert und ist kein Schreibziel. Echte Schreibziele bleiben gesperrt."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

GUARD = Path(__file__).resolve().parent.parent / "core" / "hooks" / "secret_egress_guard.py"


def _run(project: Path, command: str) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_TOOL_")}
    env.update(CLAUDE_PROJECT_DIR=str(project), OPENSPEC_ACTIVE_WORKFLOW="",
               HOME=str(project / "home"))
    payload = {"tool_name": "Bash", "tool_input": {"command": command}}
    return subprocess.run([sys.executable, str(GUARD)], input=json.dumps(payload),
                          capture_output=True, text=True, env=env, cwd=project)


@pytest.mark.parametrize("command", [
    "G=$(ls -d ~/.claude/plugins/cache/x/4.129.2 2>/dev/null)/core/hooks/guard.py",
    "G=$(ls -d ~/x 2> /dev/null)/core/hooks/guard.py",
    "G=$(ls -d ~/x 2>/dev/null)/core/guard.py; python3 $G",
    "python3 $(ls -d ~/x 2>/dev/null)/core/guard.py --help",
    "python3 $(dirname $(ls ~/x 2>/dev/null)/core)/guard.py",
    "echo $(printf x 2>/dev/stderr)/y",
    "G=`ls -d ~/x 2>/dev/null`/core/guard.py",
    "G=$(ls ~/x 2>/dev/null)/a H=$(ls ~/y 2>/dev/null)/b",
    "echo x > log.txt; G=$(ls ~/x 2>/dev/null)/core/guard.py",
    "echo x > log.txt $(ls ~/x 2>/dev/null)/core",
    "G=$(ls ~/x 2>/dev/null)/a 2>&1",
    "echo $(ls ~/x 2>/dev/null)/a>log.txt",
])
def test_rest_after_substitution_is_no_target(tmp_path, command):
    result = _run(tmp_path, command)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("command", [
    "echo x > /etc/foo",
    "G=$(ls ~/x 2>/dev/null)/core/guard.py; echo x > /etc/foo",
    "G=$(ls ~/x 2>/etc/foo)/core/guard.py",
    "echo $(ls ~/x 2>/dev/null)>/etc/foo",
    "echo $(ls ~/x 2>/dev/null)/a>>/etc/foo",
    "echo $(ls ~/x 2>/dev/null)> /etc/foo",
    "echo $(ls ~/x 2> /dev/null)/a> /etc/foo",
    "(ls ~/x 2>/dev/null)|tee /etc/foo",
    "(ls ~/x 2>/dev/null)|tee -a /etc/foo",
    "(ls ~/x 2>/dev/null);ls>/etc/foo",
    "echo $(a 2>/dev/null)$(b 2>/dev/null)>/etc/foo",
    "echo `ls ~/x 2>/dev/null`>/etc/foo",
    # Die Ersetzung ist selbst das Schreibziel: Ort unbekannt, bleibt gesperrt.
    "echo x > $(ls -d ~/x 2>/dev/null)/foo",
    "echo x >> $(ls -d ~/x 2>/dev/null)/foo",
    "echo x>$(ls -d ~/x 2>/dev/null)/foo",
    "echo x > ~/$(ls ~/x 2>/dev/null)/foo",
    "echo x > $(dirname $(ls ~/x 2>/dev/null)/y)/foo",
    "echo x > `ls -d ~/x 2>/dev/null`/foo",
    "echo x | tee $(ls -d ~/x 2>/dev/null)/foo",
    "echo x | tee -a $(ls -d ~/x 2>/dev/null)/foo",
    # Kein Geraet, nur aehnlich geschrieben.
    "echo x > /dev/nullx/foo",
    "echo x > '/dev/null)/foo'",
])
def test_real_targets_stay_blocked(tmp_path, command):
    result = _run(tmp_path, command)
    assert result.returncode == 2, command
    assert "BLOCKED [secret_egress_guard]" in result.stderr
