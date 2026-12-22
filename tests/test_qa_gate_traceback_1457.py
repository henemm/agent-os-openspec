"""Issue #1457: verirrter Traceback kippt keinen gruenen pytest-Lauf (Exit 0)."""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))

from qa_gate import _judge_run, validate_test_output  # noqa: E402

TB = (
    "tests/test_a.py ..Exception occurred during processing of request\n"
    "Traceback (most recent call last):\n"
    '  File "/usr/lib/python3/socketserver.py", line 692, in process_request_thread\n'
    "BrokenPipeError: [Errno 32] Broken pipe\n"
    "...\n"
)


def _out(tmp_path, tail, text=TB):
    p = tmp_path / "out.txt"
    p.write_text("Lauf gestartet\n" * 10 + text + tail)
    return p


def test_ac1_traceback_mit_gruener_schlusszeile_trusted(tmp_path):
    valid, msg = validate_test_output(str(_out(tmp_path, "\n===== 5 passed in 1.00s =====\n")), trusted=True)
    assert valid, msg


def test_ac2_failed_bleibt_rot(tmp_path):
    p = _out(tmp_path, "\n===== 1 failed, 4 passed in 1.00s =====\n")
    assert not validate_test_output(str(p), trusted=True)[0]


def test_ac3_ohne_schlusszeile_oder_untrusted_bleibt_rot(tmp_path):
    p = _out(tmp_path, "\nFertig.\n")
    assert not validate_test_output(str(p), trusted=True)[0]
    p2 = _out(tmp_path, "\n===== 5 passed in 1.00s =====\n")
    assert not validate_test_output(str(p2), trusted=False)[0]


def test_ac4_exit_1_bleibt_broken(tmp_path):
    p = _out(tmp_path, "\n===== 5 passed in 1.00s =====\n")
    verdict, _ = _judge_run(1, False, 60, p)
    assert verdict == "BROKEN"


def test_ac4b_exit_0_verified(tmp_path):
    p = _out(tmp_path, "\n===== 5 passed in 1.00s =====\n")
    verdict, msg = _judge_run(0, False, 60, p)
    assert verdict == "VERIFIED", msg
