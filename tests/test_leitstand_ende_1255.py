"""#1255: SessionEnd-Hook leitstand_ende.py räumt die Leitstand-Rolle bei /exit ab."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "core" / "hooks" / "leitstand_ende.py"


@pytest.fixture
def umgebung(tmp_path):
    """Wegwerf-`hc`, das seine Aufrufe protokolliert (nie das echte hc)."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log = tmp_path / "hc.log"
    hc = bin_dir / "hc"
    hc.write_text(f'#!/bin/sh\necho "$@" >> "{log}"\nexit "${{HC_FAKE_EXIT:-0}}"\n')
    hc.chmod(0o755)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("HERDR_", "HC_"))}
    env["PATH"] = f"{bin_dir}:/usr/bin:/bin"
    env["HC_TERMINAL_ID"] = "t42"
    return env, log


def lauf(env, payload):
    stdin = payload if isinstance(payload, str) else json.dumps(payload)
    return subprocess.run([sys.executable, str(HOOK)], input=stdin, env=env,
                          capture_output=True, text=True, timeout=20)


def aufrufe(log):
    return log.read_text().splitlines() if log.exists() else []


def test_exit_leert_die_rolle(umgebung):
    env, log = umgebung
    res = lauf(env, {"hook_event_name": "SessionEnd", "reason": "prompt_input_exit"})
    assert res.returncode == 0 and res.stdout == ""
    assert aufrufe(log) == ["label t42 openspec.rolle="]


@pytest.mark.parametrize("grund", ["clear", "logout", "other", "resume", ""])
def test_clear_und_andere_gruende_lassen_die_rolle(umgebung, grund):
    env, log = umgebung
    res = lauf(env, {"hook_event_name": "SessionEnd", "reason": grund})
    assert res.returncode == 0 and res.stdout == ""
    assert aufrufe(log) == []


@pytest.mark.parametrize("fall", ["ohne_hc", "ohne_terminal", "kaputte_payload", "hc_scheitert"])
def test_fehlende_voraussetzungen_enden_still(umgebung, fall):
    env, log = umgebung
    payload = {"reason": "prompt_input_exit"}
    if fall == "ohne_hc":
        env["PATH"] = "/usr/bin:/bin"
    elif fall == "ohne_terminal":
        del env["HC_TERMINAL_ID"]
    elif fall == "kaputte_payload":
        payload = "{kein json"
    else:
        env["HC_FAKE_EXIT"] = "3"
    res = lauf(env, payload)
    assert res.returncode == 0 and res.stdout == "" and res.stderr == ""


def test_hook_ist_im_session_end_block_registriert():
    data = json.loads((ROOT / "hooks" / "hooks.json").read_text())
    befehle = [h["command"] for blk in data["hooks"]["SessionEnd"] for h in blk["hooks"]]
    assert any(b.endswith("core/hooks/leitstand_ende.py") for b in befehle)
    assert len(befehle) == 5


def test_leitstand_rolle_nennt_stand_und_leeren():
    text = (ROOT / "core" / "agents" / "leitstand.md").read_text()
    assert "openspec.stand=" in text
    assert "openspec.rolle=`" in text and "Selbstbeenden" in text
    kopie = ROOT / ".claude" / "agents" / "leitstand.md"
    assert kopie.read_text().split("---", 2)[2].strip() == text.split("---", 2)[2].strip() \
        or "openspec.stand=" in kopie.read_text()
