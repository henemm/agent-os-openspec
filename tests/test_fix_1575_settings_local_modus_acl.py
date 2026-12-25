"""#1575: settings.local.json behält beim Ersetzen Modus und ACL.

Spec: docs/specs/fast/settings-local-modus-acl.md
"""
import inspect
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parent.parent / "core" / "hooks"
sys.path.insert(0, str(HOOKS))

import hook_utils  # noqa: E402


def _mode(p):
    return os.stat(p).st_mode & 0o777


def test_ac1_keep_perms_haelt_modus(tmp_path):
    f = tmp_path / "s.json"
    f.write_text("{}")
    os.chmod(f, 0o660)
    hook_utils.atomic_write_text(f, "{\"a\": 1}", keep_perms=True)
    assert _mode(f) == 0o660
    assert json.loads(f.read_text()) == {"a": 1}


def test_ac1_keep_perms_mit_root(tmp_path):
    (tmp_path / ".claude").mkdir()
    f = tmp_path / ".claude" / "s.json"
    f.write_text("{}")
    os.chmod(f, 0o664)
    hook_utils.atomic_write_text(f, "{}", root=tmp_path, keep_perms=True)
    assert _mode(f) == 0o664


def test_ac2_standard_bleibt_0600(tmp_path):
    f = tmp_path / "s.json"
    f.write_text("{}")
    os.chmod(f, 0o660)
    hook_utils.atomic_write_text(f, "{}")
    assert _mode(f) == 0o600
    hook_utils.atomic_write_json(f, {})
    assert _mode(f) == 0o600


def test_ac3_neue_datei_0600(tmp_path):
    f = tmp_path / "neu.json"
    hook_utils.atomic_write_text(f, "{}", keep_perms=True)
    assert _mode(f) == 0o600


@pytest.mark.skipif(not (shutil.which("setfacl") and shutil.which("getfacl")),
                    reason="keine POSIX-ACL-Werkzeuge")
def test_ac4_acl_bleibt(tmp_path):
    f = tmp_path / "s.json"
    f.write_text("{}")
    uid = os.getuid() + 1
    r = subprocess.run(["setfacl", "-m", f"u:{uid}:rw", str(f)], capture_output=True)
    if r.returncode != 0:
        pytest.skip("Dateisystem ohne ACL")
    hook_utils.atomic_write_text(f, "{}", keep_perms=True)
    out = subprocess.run(["getfacl", "-n", "-p", str(f)], capture_output=True, text=True).stdout
    assert f"user:{uid}:rw" in out


def test_ac4_acl_fehler_bricht_nicht_ab(tmp_path, monkeypatch):
    f = tmp_path / "s.json"
    f.write_text("{}")
    monkeypatch.setattr(os, "getxattr", lambda *a, **k: (_ for _ in ()).throw(OSError(95, "x")),
                        raising=False)
    hook_utils.atomic_write_text(f, "{\"b\": 2}", keep_perms=True)
    assert json.loads(f.read_text()) == {"b": 2}


def test_ac5_schreiber_setzen_keep_perms():
    wf = (HOOKS / "workflow.py").read_text()
    hb = (HOOKS / "herdr_bridge.py").read_text()
    assert "keep_perms=True" in inspect.getsource(
        __import__("workflow")._persist_env) or "keep_perms=True" in wf.split("def _persist_env")[1].split("\ndef ")[0]
    assert "keep_perms=True" in wf.split("def _clear_shared_env")[1].split("\ndef ")[0]
    assert "keep_perms=True" in hb.split("local = target")[1].split("\ndef ")[0]
