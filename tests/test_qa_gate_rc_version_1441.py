"""Issue #1441: Versionsangaben wie `rc.39` sind kein Exit-Code."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core" / "hooks"))

import pytest  # noqa: E402
from qa_gate import _EXIT_LINE_RE  # noqa: E402


@pytest.mark.parametrize("text", ["Hinweis rc.39", "wild 1.0.0-rc.39 installiert"])
def test_rc_version_ist_kein_exit_code(text):
    assert _EXIT_LINE_RE.findall(text) == []


@pytest.mark.parametrize("text,erwartet", [
    ("exit code 1", "1"), ("returncode=2", "2"), ("rc=3", "3"), ("rc: 4", "4"), ("exit 5", "5"),
])
def test_echte_exit_formen_bleiben(text, erwartet):
    assert _EXIT_LINE_RE.findall(text) == [erwartet]
