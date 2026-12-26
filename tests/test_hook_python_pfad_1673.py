"""#1673: Hooks unter Python 3.9 mit kurzem PATH suchen selbst ein neueres Python."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / "core" / "hooks"
OLD = "/usr/bin/python3"


def _alt_ok():
    if not os.path.exists(OLD):
        return False
    r = subprocess.run([OLD, "-c", "import sys;print(sys.version_info[:2]<(3,10))"],
                       capture_output=True, text=True)
    return r.stdout.strip() == "True"


pytestmark = pytest.mark.skipif(not _alt_ok(), reason="kein altes /usr/bin/python3 (<3.10)")

SCRIPT = (
    "import sys\n"
    f"sys.path.insert(0, {str(HOOKS)!r})\n"
    "import py_version_guard\n"
    "print('ok', sys.version_info[:2] >= (3, 10))\n"
)


def _run(tmp_path, stdin, candidates):
    script = tmp_path / "hook_probe.py"
    script.write_text(SCRIPT)
    env = {"PATH": "/usr/bin:/bin", "OPENSPEC_PY_CANDIDATES": candidates}
    return subprocess.run([OLD, str(script)], input=stdin, capture_output=True,
                          text=True, env=env, timeout=60)


def test_ac1_sucht_neueres_python_und_startet_neu(tmp_path):
    r = _run(tmp_path, "{}", sys.executable)
    assert r.returncode == 0, r.stderr
    assert "ok True" in r.stdout


def test_ac2_ohne_python_schreibende_aktion_gesperrt(tmp_path):
    for tool in ("Edit", "Write", "Bash"):
        r = _run(tmp_path, json.dumps({"tool_name": tool}), "")
        assert r.returncode == 2, (tool, r.returncode, r.stderr)
        assert "3.10" in r.stderr and "gesperrt" in r.stderr


def test_ac3_ohne_python_lesen_bleibt_frei(tmp_path):
    for stdin in (json.dumps({"tool_name": "Read"}), ""):
        r = _run(tmp_path, stdin, "")
        assert r.returncode == 1, (stdin, r.returncode, r.stderr)
        assert "gesperrt" not in r.stderr


def test_ac4_startbefehl_hat_pfad_und_label():
    sys.path.insert(0, str(HOOKS))
    import leitstand_start
    cmd = leitstand_start.startbefehl("p", "/x", "auftrag", "sp1")
    assert "/opt/homebrew/bin" in cmd and "herdr.space=sp1" in cmd
    assert "claude" in cmd
