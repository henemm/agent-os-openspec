"""#1643: fällige Nachprüfung nach VERIFIED bleibt erlaubt, auch nach früheren BROKEN."""
import sys
from pathlib import Path

HOOKS = Path(__file__).resolve().parent.parent / "core" / "hooks"
sys.path.insert(0, str(HOOKS))
import agent_spawn_gate as gate  # noqa: E402


def _r(*verdicts):
    return [{"verdict": v} for v in verdicts]


def test_vier_broken_dann_verified_mit_faelliger_nachpruefung_erlaubt():
    assert gate.limit_reached(_r(*["BROKEN:x"] * 4, "VERIFIED"), lambda: True) is None


def test_drei_broken_dann_verified_mit_faelliger_nachpruefung_erlaubt():
    assert gate.limit_reached(_r(*["BROKEN:x"] * 3, "VERIFIED"), lambda: True) is None


def test_verified_ohne_faellige_nachpruefung_bleibt_gesperrt():
    assert gate.limit_reached(_r(*["BROKEN:x"] * 4, "VERIFIED"), lambda: False)
    assert gate.limit_reached(_r(*["BROKEN:x"] * 4, "VERIFIED"), None)


def test_nach_verified_der_nachpruefung_wieder_gesperrt():
    res = _r(*["BROKEN:x"] * 4, "VERIFIED", "VERIFIED")
    assert gate.limit_reached(res, lambda: False)


def test_drei_broken_zuletzt_broken_bleibt_gesperrt():
    assert gate.limit_reached(_r(*["BROKEN:x"] * 3), lambda: True)
