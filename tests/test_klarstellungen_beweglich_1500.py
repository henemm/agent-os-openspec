"""#1500: Abschnitt "Klarstellungen" ist beweglich (haelt die Freigabe gueltig)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core" / "hooks"))
from hook_utils import frozen_spec_sha256  # noqa: E402

BASE = "# Spec\n\n## Scope\nA\n\n## Acceptance Criteria\n- **AC-1:** x\n"


def test_ac1_klarstellungen_aenderung_haelt_hash():
    a = BASE + "\n## Klarstellungen\nEins\n"
    b = BASE + "\n## Klarstellungen\nZwei, anders\n"
    assert frozen_spec_sha256(a) == frozen_spec_sha256(b)


def test_ac1_clarifications_aenderung_haelt_hash():
    a = BASE + "\n## Clarifications\nOne\n"
    b = BASE + "\n## Clarifications\nTwo\n"
    assert frozen_spec_sha256(a) == frozen_spec_sha256(b)


def test_ac2_eingefrorener_abschnitt_aendert_hash():
    a = BASE + "\n## Klarstellungen\nEins\n"
    b = a.replace("## Scope\nA", "## Scope\nB")
    assert frozen_spec_sha256(a) != frozen_spec_sha256(b)
    c = a.replace("x\n", "y\n", 1)
    assert frozen_spec_sha256(a) != frozen_spec_sha256(c)


def test_ac3_neu_angelegt_haelt_hash():
    assert frozen_spec_sha256(BASE) == frozen_spec_sha256(BASE + "\n## Klarstellungen\nNeu\n")
