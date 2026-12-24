"""#785: Mindestversion Python 3.10, klare Meldung statt Importfehler."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / "core" / "hooks"
MODULES = ["hook_utils", "config_loader", "herdr_resume", "plugin_refresh",
           "process_watchdog", "dirigent_sitzung"]


def _import_fake(mod, version):
    code = ("import sys, collections\n"
            "V = collections.namedtuple('V','major minor micro releaselevel serial')\n"
            f"sys.version_info = V({version[0]},{version[1]},0,'final',0)\n"
            f"sys.path.insert(0, {str(HOOKS)!r})\n"
            f"import {mod}\n")
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)


def test_ac1_alt_python_meldet_klar():
    for mod in MODULES:
        r = _import_fake(mod, (3, 9))
        assert r.returncode == 1, (mod, r.returncode, r.stderr[-300:])
        assert "3.10" in r.stderr and "3.9" in r.stderr, (mod, r.stderr[-300:])
        assert "TypeError" not in r.stderr, mod


def test_ac2_neues_python_still():
    r = _import_fake("hook_utils", (3, 12))
    assert "3.10" not in r.stderr


def test_ac3_docstring():
    s = (HOOKS / "qa_gate.py").read_text()
    i = s.index("def _leader_exited_kqueue")
    doc = s[i:i + 900]
    assert "Zombie oder bereits abgeholte PID" in doc
    assert "fremder PID" not in doc


def test_ac4_doku_nennt_mindestversion():
    assert "3.10" in (ROOT / "README.md").read_text()
    assert "3.10" in (ROOT / "CLAUDE.md").read_text()
